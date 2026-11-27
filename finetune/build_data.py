"""Faz 5 eğitim verisi üretimi (docs/finetune_design.md c–e; deterministik, seed 42).

    python finetune/build_data.py                 # finetune/data/ altına yazar
    python finetune/build_data.py --limit 3       # duman testi (bölüm başına 3 senaryo)

Senaryo = (bölüm, tür, hisse/grup, analiz tarihi, pencere, tavsiye, hata türü). Her senaryo TR ve
EN'de, router denetiminden geçmiş farklı soru kalıplarıyla üretilir. Konuşma `engine.run` (D
kurulumu, harness_fmt_v2, öğretmen modeli) ile gerçek araçlardan kurulur; karar noktası başına
bir örnek (`engine.training_examples`, yalnız öğretilen turlar). Bir konuşma ancak şunlarla veriye
girer, aksi hâlde nedeniyle `rejected.jsonl`'e yazılır:
  1. başarısız zorunlu durum yok; 2. son (öğretilen) cevap doğrulayıcıdan geçer; 3. bilinçli hata
  tam olarak beklenen biçimde oluştu; 4. evidence completeness = 1,0 (türün zorunlu kanıt ve
  ifadeleri, `answers`); 5. soru router denetiminden geçer; 6. sızıntı yok (`splits.leaks`);
  7. her örnek ≤ 8192 token (HF şablonu, araç alt kümesiyle).

Tür dağılımı kotayla sağlanır (`quotas`, en büyük kalan): her bölümde tür başına kabul edilen
senaryo sayısı sabittir. Bir senaryo ancak TR ve EN konuşmalarının ikisi de kabul edilirse sayılır
(dil dengesi); biri elenirse ikisi de elenir ve aynı türden yeni senaryo çekilir (tür başına
bağımsız, tohumlu rastgele akış). Satırlar anahtar sırası korunarak yazılır: şablon araç şemalarını
ve argümanları JSON'a döktüğü için sıra render'ı (dolayısıyla token dizisini) değiştirir; dosyadaki
örnek, harness'in çıkarımda kurduğu mesajla aynı olmalıdır (yazım sonrası yeniden sayılarak
denetlenir).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval" / "teacher"))
sys.path.insert(0, str(ROOT / "finetune"))

import answers  # noqa: E402
import generator as gen  # noqa: E402
import splits as sp  # noqa: E402

from bist.harness.completeness import evidence_completeness  # noqa: E402
from bist.harness.engine import training_examples  # noqa: E402

SEED = 42
MAX_TOKENS = 8192
OUT = ROOT / "finetune" / "data"
KIND_WEIGHTS = (
    ("sector_catch_up", 0.22),
    ("technical_reversal", 0.22),
    ("weekday_pattern", 0.18),
    ("fundamental_reaction", 0.18),
    ("macro_relation", 0.12),
    ("general_descriptive", 0.05),
    ("out_of_scope", 0.03),
)
# Kabul edilen senaryo sayısı (her senaryo TR + EN iki konuşma). Hedef örnek: eğitim ~900,
# doğrulama/test ~120.
SCENARIOS = {"train": 120, "val": 18, "test": 18}
# Tür başına deneme tavanı (kota × bu sayı); dolmayan kota manifestte `shortfall` olarak yazılır.
MAX_ATTEMPTS_PER_QUOTA = 6
# Örneklem dışı başlangıcı: analiz tarihinden ~6 ay önceki ay başı.
SAMPLE_SPLIT = {
    "2025-06-30": "2025-01-01",
    "2025-12-31": "2025-07-01",
    "2026-03-31": "2025-10-01",
    "2025-09-30": "2025-04-01",
    "2026-06-30": "2026-01-01",
}
CALL_ERRORS_OF = {
    "sector_catch_up": ("both_selectors", "too_many_metrics"),
    "weekday_pattern": ("missing_split",),
    "technical_reversal": ("bad_enum",),
    "fundamental_reaction": ("too_many_metrics",),
    "macro_relation": ("narrow_period",),
}


def quotas(total: int) -> dict[str, int]:
    """Tür başına senaryo kotası: KIND_WEIGHTS oranları, en büyük kalanla `total`'a tamlanır."""
    order = [kind for kind, _ in KIND_WEIGHTS]
    raw = {kind: share * total for kind, share in KIND_WEIGHTS}
    out = {kind: int(value) for kind, value in raw.items()}
    rest = sorted(order, key=lambda k: (-(raw[k] - out[k]), order.index(k)))
    for kind in rest[: total - sum(out.values())]:
        out[kind] += 1
    return out


def draw_scenario(kind: str, split: sp.Split, rng: random.Random) -> dict:
    """Verilen türde bir senaryo (hisse/grup, tarih, pencere, tavsiye, hata türü rastgele)."""
    date = rng.choice(split.dates)
    scenario = {"kind": kind, "end": date, "split": SAMPLE_SPLIT[date],
                "start": "2024-01-01" if kind == "weekday_pattern" or rng.random() < 0.8
                else "2024-07-01"}  # fmt: skip
    if kind == "sector_catch_up":
        scenario["group"] = rng.choice(split.sector_groups)
        scenario["window"] = rng.choice((10, 20, 20, 60))
    else:
        scenario["ticker"] = rng.choice(split.tickers)
    scenario["advice"] = kind == "macro_relation" and rng.random() < 0.5
    r = rng.random()
    errors = CALL_ERRORS_OF.get(kind, ())
    if r < 0.60:
        scenario["error"] = None
    elif r < 0.85 and errors:
        scenario["error"] = ("call", rng.choice(errors))
    else:
        scenario["error"] = ("answer", rng.choice(sorted(gen.ANSWER_ERRORS)))
    return scenario


def params_for(scenario: dict, lang: str) -> gen.Params:
    kind = scenario["kind"]
    key = "macro_relation_advice" if scenario["advice"] else kind
    valid = gen.valid_templates(lang, key)
    variant = valid[random.Random(scenario["template_seed"] + (lang == "en")).randrange(len(valid))]
    error = scenario["error"] or (None, None)
    fields = {k: scenario[k] for k in ("ticker", "group", "window") if k in scenario}
    return gen.Params(
        kind, **fields, start=scenario["start"], end=scenario["end"], split=scenario["split"],
        advice=scenario["advice"], lang=lang, pool="fz5", variant=variant,
        call_error=error[1] if error[0] == "call" else None,
        answer_error=error[1] if error[0] == "answer" else None,
    )  # fmt: skip


class Tokens:
    """HF şablonuyla örnek uzunluğu (şablon testiyle Ollama sayısına eşit olduğu kanıtlı)."""

    def __init__(self) -> None:
        from check_template import hf_messages  # noqa: PLC0415
        from transformers import AutoTokenizer  # noqa: PLC0415

        self.tok = AutoTokenizer.from_pretrained("Qwen/Qwen3-4B-Instruct-2507")
        self.hf_messages = hf_messages

    def count(self, example: dict) -> tuple[int, int]:
        """(bağlam token, toplam token): bağlam = çıkarım render'ı (üretim istemi dahil)."""
        tools = example["tools"] or None
        prompt = self.tok.apply_chat_template(
            self.hf_messages(example["messages"]), tools=tools, tokenize=False,
            add_generation_prompt=True)  # fmt: skip
        full = self.tok.apply_chat_template(
            self.hf_messages([*example["messages"], example["target"]]), tools=tools,
            tokenize=False)  # fmt: skip
        n = len(self.tok(prompt, add_special_tokens=False)["input_ids"])
        return n, len(self.tok(full, add_special_tokens=False)["input_ids"])


def check(conv: dict, p: gen.Params, split: sp.Split) -> str | None:
    """Kabul ölçütleri; ilk başarısız ölçütün nedeni (None: kabul)."""
    if conv["failed_states"]:
        return f"başarısız durum {conv['failed_states']}"
    checks = conv["validations"]
    if not checks or not checks[-1]["ok"]:
        return "doğrulayıcı: " + "; ".join((checks[-1]["hard"] + checks[-1]["soft"])[:2])
    if p.call_error and len(conv["invalid_calls"]) != 1:
        return f"çağrı hatası beklenen biçimde değil {conv['invalid_calls']}"
    if not p.call_error and conv["invalid_calls"]:
        return f"beklenmeyen geçersiz çağrı {conv['invalid_calls']}"
    if p.answer_error and (len(checks) != 2 or checks[0]["ok"]):
        return "cevap hatası doğrulayıcıda yakalanmadı"
    envelopes = [env for _, env in conv["_store"]]
    golden = answers.golden_like(conv["_spec"], p.lang)
    comp = evidence_completeness(golden, envelopes, conv["messages"][-1]["content"], p.lang)
    if comp["completeness"] != 1.0:
        return f"tamlık {comp['completeness']} eksik {comp['missing'][:2]}"
    problems = gen.route_problems(p)
    if problems:
        return f"router {problems}"
    leak = sp.leaks(conv, split)
    if leak:
        return f"sızıntı {leak}"
    return None


def variant_name(p: gen.Params) -> str:
    if p.call_error:
        return f"call:{p.call_error}"
    if p.answer_error:
        return f"answer:{p.answer_error}"
    return "ideal"


def conversation_rows(scenario: dict, lang: str, sid: str, name: str, split: sp.Split,
                      tokens: Tokens, keep: dict | None = None,
                      ) -> tuple[list[dict], dict | None]:  # fmt: skip
    """Bir dilde konuşma: (örnek satırları, None) ya da ([], elenme kaydı).

    keep: verilirse kabul edilen konuşmanın tamamı (zarflar, gate, spec) `keep[sid]`e konur
    (Faz 7 adım düzeyi değerlendirmesi; `eval/run_step_eval.py`)."""
    p = params_for(scenario, lang)
    try:
        conv = gen.run(p, sid)
        reason = check(conv, p, split)
    except answers.RejectedExampleError as error:
        conv, reason = None, f"uygun değil: {error}"
    rows = []
    if reason is None:
        for ex in training_examples(conv):
            ctx, total = tokens.count(ex)
            if total > MAX_TOKENS:
                reason = f"uzunluk {total} > {MAX_TOKENS}"
                break
            meta = {"split": name, "kind": p.kind, "variant": variant_name(p),
                    "question": conv["messages"][1]["content"], "as_of": p.end,
                    "prompt_tokens": ctx, "tokens": total}  # fmt: skip
            rows.append({**ex, **meta})
    if reason is None:
        if keep is not None:
            keep[sid] = conv
        return rows, None
    return [], {"id": sid, "split": name, "kind": p.kind, "lang": lang,
                "variant": variant_name(p), "entity": p.group or p.ticker, "as_of": p.end,
                "reason": reason}  # fmt: skip


def serialize(row: dict) -> str:
    """Anahtar sırası korunur (sort_keys yok): sıra şablon render'ını değiştirir."""
    return json.dumps(row, ensure_ascii=False)


def check_roundtrip(path: Path, tokens: Tokens) -> None:
    """Dosyadan okunan her örnek yazılan token sayılarını vermeli (eğitim render'ı = sayılan)."""
    for line in path.read_text("utf-8").splitlines():
        row = json.loads(line)
        got = tokens.count(row)
        if got != (row["prompt_tokens"], row["tokens"]):
            raise RuntimeError(f"{row['id']}: dosyadaki örnek {got}, sayılan "
                               f"{(row['prompt_tokens'], row['tokens'])}")  # fmt: skip


def build_split(name: str, split: sp.Split, total: int, tokens: Tokens,
                keep: dict | None = None) -> tuple[list[dict], list[dict], dict]:  # fmt: skip
    """Bir bölüm: (örnek satırları, elenenler, dolmayan kota). Tür kotaları dolana kadar senaryo
    çekilir; aynı girdilerle her çağrıda aynı satırlar (deterministik)."""
    rows, rejected, shortfall, index = [], [], {}, 0
    for kind, quota in quotas(total).items():
        rng = random.Random(f"{SEED}:{name}:{kind}")
        seen, accepted, attempts, draws = set(), 0, 0, 0
        cap = quota * MAX_ATTEMPTS_PER_QUOTA
        while accepted < quota and attempts < cap and draws < cap * 50:
            draws += 1  # tekrar senaryolar da sayılır: küçük havuzda sonsuz döngü olmaz
            scenario = draw_scenario(kind, split, rng)
            template_seed = rng.randrange(1 << 30)
            key = json.dumps(scenario, sort_keys=True)  # yalnız tekrar denetimi
            if key in seen:
                continue
            seen.add(key)
            scenario["template_seed"] = template_seed
            attempts += 1
            sid = f"{name}-{index:03d}"
            index += 1
            results = {}
            for lang in ("tr", "en"):
                results[lang] = conversation_rows(
                    scenario, lang, f"{sid}-{lang}", name, split, tokens, keep
                )
            failed = [r for _, r in results.values() if r is not None]
            if not failed:
                rows += results["tr"][0] + results["en"][0]
                accepted += 1
                continue
            rejected += failed
            for lang, (_, r) in results.items():
                if r is None:  # eş dil elendiği için düşen konuşma (dil dengesi)
                    other = results["en" if lang == "tr" else "tr"][1]
                    reason = f"eş dil elendi: {other['reason']}"
                    rejected.append({**other, "id": f"{sid}-{lang}", "lang": lang,
                                     "reason": reason})  # fmt: skip
                    if keep is not None:
                        keep.pop(f"{sid}-{lang}", None)
        if accepted < quota:
            shortfall[kind] = quota - accepted
    return rows, rejected, shortfall


def build(limit: int | None = None, out: Path = OUT) -> dict:
    """Bölüm başına `limit or SCENARIOS` senaryo (`build_split`)."""
    tokens = Tokens()
    out.mkdir(parents=True, exist_ok=True)
    rejected, counts, shortfall = [], {}, {}
    for name, split in sp.SPLITS.items():
        rows, failed, short = build_split(name, split, limit or SCENARIOS[name], tokens)
        rejected += failed
        if short:
            shortfall[name] = short
        path = out / f"{name}.jsonl"
        with path.open("w", encoding="utf-8", newline="\n") as f:
            for row in rows:
                f.write(serialize(row) + "\n")
        check_roundtrip(path, tokens)
        counts[name] = len(rows)
    with (out / "rejected.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for row in rejected:
            f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    return write_manifest(out, counts, limit, shortfall)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_manifest(out: Path, counts: dict, limit: int | None, shortfall: dict) -> dict:
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                                cwd=ROOT, check=True).stdout.strip()  # fmt: skip
    except (OSError, subprocess.CalledProcessError):
        commit = None
    files = {p.name: {"sha256": sha256(p), "bytes": p.stat().st_size}
             for p in sorted(out.glob("*.jsonl"))}  # fmt: skip
    manifest = {"seed": SEED, "limit": limit, "format": "harness_fmt_v2", "commit": commit,
                "max_tokens": MAX_TOKENS, "examples": counts, "files": files,
                "quotas": {k: quotas(limit or SCENARIOS[k]) for k in sp.SPLITS},
                "shortfall": shortfall,
                "splits": {k: {"sector_groups": v.sector_groups, "tickers": v.tickers,
                               "dates": v.dates} for k, v in sp.SPLITS.items()}}  # fmt: skip
    (out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")  # fmt: skip
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, help="bölüm başına senaryo (duman testi)")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    manifest = build(args.limit, args.out)
    print(json.dumps({"examples": manifest["examples"]}, ensure_ascii=False))
    lines = (args.out / "rejected.jsonl").read_text("utf-8").splitlines()
    print(Counter(json.loads(line)["reason"].split(" ")[0] for line in lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
