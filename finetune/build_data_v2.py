"""bist-ft2 eğitim verisi (docs/finetune_v2_design.md §1–§2, §1b; harness_fmt_v3; seed 42).

    python finetune/build_data_v2.py                  # finetune/data_v2/ altına yazar
    python finetune/build_data_v2.py --limit 2        # duman testi (alt tür başına 2 senaryo)

v1 (`build_data.py`, bist-ft verisi) ile aynı kabul ölçütleri ve bölümler (`splits`); farklar:
alt tür kotaları (`SUBTYPE_QUOTAS`, eğitim 192 senaryo; doğrulama/test oransal, her alt türden en
az 1), v2 öğretmeni
(`eval/teacher/generator_v2.py`, `answers_v2.py`), hata varyantları (v1 çağrı/cevap hataları +
ENTITY_MISMATCH B7 + A4 karşıt örnekleri B2) ve iki ek kabul ölçütü: soru denetimi
(`question_problems`: router + parametre çıkarımı) ve B8 cevap bütçesi (öğretilen cevap
≤ 600 token).
Bir senaryo ancak TR ve EN konuşmalarının ikisi de kabul edilirse sayılır (dil dengesi).
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval" / "teacher"))
sys.path.insert(0, str(ROOT / "finetune"))

import answers as v1  # noqa: E402
import build_data as bd  # noqa: E402
import generator_v2 as g2  # noqa: E402
import splits as sp  # noqa: E402

from bist.harness.completeness import evidence_completeness  # noqa: E402
from bist.harness.engine import training_examples  # noqa: E402

SEED = 42
OUT = ROOT / "finetune" / "data_v2"
MAX_TOKENS = bd.MAX_TOKENS
MAX_ANSWER_TOKENS = 600  # B8
MAX_ATTEMPTS_PER_QUOTA = 8
# Eğitim bölümü alt tür kotaları (senaryo; her senaryo TR + EN). Toplam 192. En yakın analiz
# alt türleri en az 6; örnek toplamı ~1.200 kalsın diye en çok örnek üreten dört alt tür
# birer eksik.
SUBTYPE_QUOTAS = {
    "event": 15, "event_cond": 15, "backtest_event": 8,  # teknik 38
    "weekday_effect": 8, "weekday_effect_all": 6, "week_sequence": 8, "streak_down": 5,
    "streak_up": 5, "large_move": 4,  # takvim 36
    "sector": 29,
    "fundamental": 29,
    "macro": 12, "macro_advice": 6,  # makro 18
    "nearest_valuation": 6, "nearest_ma_cross": 6, "nearest_rate": 6, "nearest_inflation": 6,
    "general": 5,
    "comparison": 8,
    "out_of_scope": 5,
}  # fmt: skip
SCENARIOS = {"train": 192, "val": 28, "test": 28}
# Her bölümde her alt türden en az 1 senaryo (oransal küçültme hiçbir alt türü 0'a yuvarlamaz).
MIN_QUOTAS = dict.fromkeys(SUBTYPE_QUOTAS, 1)
# Hata varyantı olasılıkları (geri kalan: ideal).
P_ENTITY, P_A4, P_CALL, P_ANSWER = 0.10, 0.08, 0.10, 0.10
ENTITY_SUBTYPES = ("weekday_effect", "weekday_effect_all", "week_sequence", "streak_down",
                   "streak_up", "large_move", "event", "event_cond", "fundamental", "macro",
                   "macro_advice")  # fmt: skip
A4_OF = {
    "wrong_p": ("event", "event_cond", "weekday_effect", "weekday_effect_all", "week_sequence",
                "streak_down", "streak_up", "backtest_event"),
    "wrong_direction": ("fundamental", "sector"),
    "wrong_correlation": ("macro", "macro_advice"),
}  # fmt: skip
CALL_ERRORS_OF = {
    "sector": ("both_selectors", "too_many_metrics"),
    "event": ("bad_enum",), "event_cond": ("bad_enum",),
    "fundamental": ("too_many_metrics",),
}  # fmt: skip


def quotas(total: int) -> dict[str, int]:
    """Alt tür kotası: `MIN_QUOTAS` alt sınırları önce ayrılır, kalan senaryolar diğer alt türlere
    eğitim kotalarıyla orantılı dağıtılır (en büyük kalanla `total`'a tamlanır). Oransal pay alt
    sınırın altında kalan alt tür alt sınırda sabitlenir; `quotas(eğitim toplamı)` eğitim
    kotalarıdır."""
    order = list(SUBTYPE_QUOTAS)
    fixed: dict[str, int] = {}
    while True:
        free = [k for k in order if k not in fixed]
        left = total - sum(fixed.values())
        base = sum(SUBTYPE_QUOTAS[k] for k in free)
        raw = {k: SUBTYPE_QUOTAS[k] * left / base for k in free}
        low = [k for k in free if raw[k] < MIN_QUOTAS.get(k, 0)]
        if not low:
            break
        fixed.update({k: MIN_QUOTAS[k] for k in low})
    out = {k: int(v) for k, v in raw.items()}
    rest = sorted(free, key=lambda k: (-(raw[k] - out[k]), order.index(k)))
    for k in rest[: left - sum(out.values())]:
        out[k] += 1
    return {k: fixed.get(k, out.get(k, 0)) for k in order}


def variant_of(subtype: str, rng: random.Random, base: g2.ParamsV2) -> dict:
    r = rng.random()
    # makroda ENTITY_MISMATCH varyantı yalnız euro sorusunda (yanlış alan: fx verilmemesi)
    entity_ok = subtype in ENTITY_SUBTYPES and not (
        subtype.startswith("macro") and base.fx != "eurtry"
    )
    if r < P_ENTITY and entity_ok:
        return {"call_error": "entity_mismatch"}
    r -= P_ENTITY
    a4 = [k for k, subs in A4_OF.items() if subtype in subs]
    if r < P_A4 and a4:
        return {"answer_error": rng.choice(a4)}
    r -= P_A4
    calls = CALL_ERRORS_OF.get(subtype, ())
    if r < P_CALL and calls:
        return {"call_error": rng.choice(calls)}
    r -= P_CALL
    if r < P_ANSWER and subtype != "out_of_scope":
        return {"answer_error": rng.choice(sorted(g2_answer_v1()))}
    return {}


def g2_answer_v1() -> list[str]:
    import generator as gen  # noqa: PLC0415

    return list(gen.ANSWER_ERRORS)


def variant_name(p: g2.ParamsV2) -> str:
    if p.call_error:
        return f"call:{p.call_error}"
    if p.answer_error:
        return f"answer:{p.answer_error}"
    return "ideal"


def check(conv: dict, p: g2.ParamsV2, split: sp.Split, tokens: bd.Tokens) -> str | None:
    """Kabul ölçütleri (v1 + soru denetimi + B8); ilk başarısız ölçütün nedeni."""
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
    golden = v1.golden_like(conv["_spec"], p.lang)
    answer = conv["messages"][-1]["content"]
    comp = evidence_completeness(golden, envelopes, answer, p.lang)
    if comp["completeness"] != 1.0:
        return f"tamlık {comp['completeness']} eksik {comp['missing'][:2]}"
    problems = g2.question_problems(p)
    if problems:
        return f"soru {problems[:2]}"
    leak = sp.leaks(conv, split)
    if leak:
        return f"sızıntı {leak}"
    n_answer = len(tokens.tok(answer, add_special_tokens=False)["input_ids"])
    if n_answer > MAX_ANSWER_TOKENS:
        return f"cevap {n_answer} token > {MAX_ANSWER_TOKENS} (B8)"
    return None


def conversation_rows(p: g2.ParamsV2, sid: str, name: str, split: sp.Split, tokens: bd.Tokens,
                      keep: dict | None = None) -> tuple[list[dict], dict | None]:  # fmt: skip
    try:
        conv = g2.run(p, sid)
        reason = check(conv, p, split, tokens)
    except v1.RejectedExampleError as error:
        conv, reason = None, f"uygun değil: {error}"
    rows = []
    if reason is None:
        for ex in training_examples(conv):
            ctx, total = tokens.count(ex)
            if total > MAX_TOKENS:
                reason = f"uzunluk {total} > {MAX_TOKENS}"
                break
            meta = {"split": name, "kind": p.kind or g2.SUBTYPES[p.subtype][1],
                    "subtype": p.subtype, "variant": variant_name(p),
                    "question": conv["messages"][1]["content"], "as_of": p.end,
                    "prompt_tokens": ctx, "tokens": total}  # fmt: skip
            rows.append({**ex, **meta})
    if reason is None:
        if keep is not None:  # kabul edilen konuşma (değerlendirme: senaryo ve parametreleri)
            keep[sid] = {**conv, "_params": p}
        return rows, None
    return [], {"id": sid, "split": name, "subtype": p.subtype, "lang": p.lang,
                "variant": variant_name(p), "entity": p.group or p.ticker, "as_of": p.end,
                "reason": reason}  # fmt: skip


def build_split(name: str, split: sp.Split, total: int, tokens: bd.Tokens,
                limit: int | None = None,
                keep: dict | None = None) -> tuple[list[dict], list[dict], dict]:  # fmt: skip
    """`keep` verilirse kabul edilen senaryoların iki dil konuşması da oraya konur (yalnız eş dil
    kabul edildiyse; satırlarla aynı küme)."""
    rows, rejected, shortfall, index = [], [], {}, 0
    plan = {k: limit for k in SUBTYPE_QUOTAS} if limit else quotas(total)
    for subtype, quota in plan.items():
        if not quota:
            continue
        rng = random.Random(f"{SEED}:{name}:{subtype}")
        accepted = attempts = 0
        seen = set()
        while accepted < quota and attempts < quota * MAX_ATTEMPTS_PER_QUOTA:
            base = g2.sample(subtype, split, rng, "tr")
            base = replace(base, **variant_of(subtype, rng, base))
            key = json.dumps([str(base)], sort_keys=True)
            if key in seen:
                attempts += 1
                continue
            seen.add(key)
            attempts += 1
            sid = f"{name}-{index:03d}"
            index += 1
            en_variant = rng.randrange(8)
            kept: dict = {}
            results = {
                "tr": conversation_rows(base, f"{sid}-tr", name, split, tokens, kept),
                "en": conversation_rows(replace(base, lang="en", variant=en_variant),
                                        f"{sid}-en", name, split, tokens, kept),
            }  # fmt: skip
            failed = [r for _, r in results.values() if r is not None]
            if not failed:
                if keep is not None:
                    keep.update(kept)
                rows += results["tr"][0] + results["en"][0]
                accepted += 1
                continue
            rejected += failed
            for lang, (_, r) in results.items():
                if r is None:
                    other = results["en" if lang == "tr" else "tr"][1]
                    rejected.append({**other, "id": f"{sid}-{lang}", "lang": lang,
                                     "reason": f"eş dil elendi: {other['reason']}"})  # fmt: skip
        if accepted < quota:
            shortfall[subtype] = quota - accepted
    return rows, rejected, shortfall


def build(limit: int | None = None, out: Path = OUT) -> dict:
    tokens = bd.Tokens()
    out.mkdir(parents=True, exist_ok=True)
    rejected, counts, shortfall = [], {}, {}
    for name, split in sp.SPLITS.items():
        rows, failed, short = build_split(name, split, SCENARIOS[name], tokens, limit)
        rejected += failed
        if short:
            shortfall[name] = short
        path = out / f"{name}.jsonl"
        with path.open("w", encoding="utf-8", newline="\n") as f:
            for row in rows:
                f.write(bd.serialize(row) + "\n")
        bd.check_roundtrip(path, tokens)
        counts[name] = len(rows)
    with (out / "rejected.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for row in rejected:
            f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    manifest = bd.write_manifest(out, counts, limit, shortfall)
    manifest |= {"format": g2.FMT, "generator": "generator_v2",
                 "quotas": {k: ({s: limit for s in SUBTYPE_QUOTAS} if limit else quotas(v))
                            for k, v in SCENARIOS.items()},
                 "variants": {"entity_mismatch": P_ENTITY, "a4": P_A4, "call": P_CALL,
                              "answer": P_ANSWER},
                 "max_answer_tokens": MAX_ANSWER_TOKENS}  # fmt: skip
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n",
                                       encoding="utf-8")  # fmt: skip
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, help="alt tür başına senaryo (duman testi)")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    manifest = build(args.limit, args.out)
    print(json.dumps({"examples": manifest["examples"], "shortfall": manifest["shortfall"]},
                     ensure_ascii=False))  # fmt: skip
    lines = (args.out / "rejected.jsonl").read_text("utf-8").splitlines()
    print(Counter(json.loads(line)["reason"].split(":")[0] for line in lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
