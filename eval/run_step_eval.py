"""Faz 7.3: ayrılmış test, adım düzeyi (docs/evaluation.md "Faz 7", K7).

    python eval/run_step_eval.py --out eval/results/2026-11-27_step_v1
    python eval/run_step_eval.py --out … --limit 6          # duman testi (ilk 6 karar noktası)
    python eval/run_step_eval.py --out … --rebuild          # koşmadan raporu raw.jsonl'den üret
    python eval/run_step_eval.py --out … --resume           # yarıda kalan koşuyu sürdür

Test konuşmaları veri üreticisiyle yeniden kurulur (`finetune/build_data.build_split`,
deterministik); satırlar `finetune/data/test.jsonl` ile birebir aynı olmalıdır, değilse koşu
durur. Her karar noktasında modele öğretmenin bağlamı (mesajlar + o durumun araç alt kümesi)
harness ile aynı yoldan (`OllamaModel.act`, aynı seçenekler) verilir ve yalnız sonraki tur
üretilir. Hedefle karşılaştırma:
- **çağrı** hedefi: çağrı yaptı mı, araç adı aynı mı, anahtar argümanlar (`KEY_ARGS`, verilmeyen
  start/end aracın varsayılanı) aynı mı, tüm argümanlar aynı mı. **Tekrar** turunda (bağlamdaki
  son araç sonucu hata zarfı) ayrıca başarısız argümanların aynen tekrarlanıp tekrarlanmadığı;
- **durma** hedefi (TAMAM/DONE): çağrı yapmadan aynı metin;
- **cevap** hedefi: doğrulayıcı (motorla aynı girdiler: zarflar, gate, soru + harness metni,
  as_of, dil) geçti mi, etiket hedefinkiyle aynı mı, kanıt tamlığı (türün zorunlu kanıt ve
  ifadeleri), desteksiz sayılar.
Doğrulama bölümü en iyi checkpoint'in seçiminde kullanıldığı için yalnız test bölümü ölçülür.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "finetune"))

import build_data as bd  # noqa: E402
from run_harness_eval import _normalized  # noqa: E402
from run_model_eval import ERROR_AS_LABEL  # noqa: E402

from bist.harness import policy as po  # noqa: E402
from bist.harness.completeness import evidence_completeness  # noqa: E402
from bist.harness.llm import BASE_MODEL, DEFAULT_MODEL, DEFAULT_OPTIONS, OllamaModel  # noqa: E402
from bist.harness.models import format_for  # noqa: E402
from bist.harness.plans import PLANS  # noqa: E402
from bist.harness.validator import validate  # noqa: E402
from bist.tools.core.evidence import build_evidence_bundle  # noqa: E402

SPLIT = "test"
DATA = ROOT / "finetune" / "data" / f"{SPLIT}.jsonl"
MODELS = (BASE_MODEL, DEFAULT_MODEL)


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def rebuild_conversations() -> tuple[list[dict], dict]:
    """(test satırları, konuşma kimliği -> tam konuşma); satırlar dosyayla birebir aynı olmalı."""
    keep: dict = {}
    rows, _, _ = bd.build_split(SPLIT, bd.sp.SPLITS[SPLIT], bd.SCENARIOS[SPLIT], bd.Tokens(), keep)
    stored = DATA.read_text(encoding="utf-8").splitlines()
    if [bd.serialize(r) for r in rows] != stored:
        raise RuntimeError(f"yeniden kurulan {SPLIT} satırları {DATA} ile aynı değil")
    return rows, keep


def target_type(row: dict) -> str:
    target = row["target"]
    if target.get("tool_calls"):
        return "call"
    return "answer" if row["state"] == "GENERATE_EXPLANATION" else "stop"


def failed_call(messages: list[dict]) -> dict | None:
    """Bağlamın sonundaki araç sonucu hata zarfıysa o çağrının argümanları (tekrar turu)."""
    tools = [i for i, m in enumerate(messages) if m["role"] == "tool"]
    if not tools or tools[-1] < len(messages) - 2:
        return None
    try:
        envelope = json.loads(messages[tools[-1]]["content"])
    except (json.JSONDecodeError, TypeError):
        return None
    if po.retry_code(envelope) is None:
        return None
    calls = messages[tools[-1] - 1].get("tool_calls") or []
    return dict(calls[0]["function"]["arguments"]) if calls else None


def answer_measures(text: str, row: dict, conv: dict) -> dict:
    """Motorun doğrulayıcı girdileriyle (zarflar, gate, izinli metin, as_of, dil)."""
    lang, as_of = row["lang"], row["as_of"]
    records = conv["_store"]
    envelopes = [env for _, env in records]
    allowed = "\n".join(m["content"] for m in row["messages"] if m["role"] == "user")
    check = validate(text, records, conv["gate"], allowed, as_of, lang)
    golden = bd.answers.golden_like(conv["_spec"], lang)
    comp = evidence_completeness(golden, envelopes, text, lang)
    bundle = build_evidence_bundle(envelopes, text, allowed, lang)["summary"]
    return {
        "validator_ok": check["ok"],
        "hard": check["hard"],
        "soft": check["soft"],
        "label": check["label"],
        "completeness": comp["completeness"],
        "completeness_missing": comp["missing"],
        "numbers": bundle["numbers"],
        "unsupported": bundle["unsupported"],
        "error_code_as_label": bool(ERROR_AS_LABEL.search(text)),
    }


def measure(row: dict, turn, conv: dict) -> dict:
    kind = target_type(row)
    target = row["target"]
    out = {"type": kind, "made_call": bool(turn.tool), "text": turn.text, "tool": turn.tool,
           "arguments": turn.arguments, "llm_error": turn.metrics.get("llm_error"),
           "prompt_eval_count": turn.metrics.get("prompt_eval_count"),
           "wall_s": turn.metrics.get("wall_s")}  # fmt: skip
    if kind == "call":
        want = target["tool_calls"][0]["function"]
        got = turn.arguments or {}
        out["same_tool"] = turn.tool == want["name"]
        out["key_args"] = out["same_tool"] and _normalized(got, row["as_of"]) == _normalized(
            want["arguments"], row["as_of"]
        )
        out["exact_args"] = out["same_tool"] and got == dict(want["arguments"])
        # Harness'in çalıştıracağı argümanlar (bağlam çağrısı normalizasyonu, docs/harness.md).
        spec = next(st for st in PLANS[row["kind"]].states if st.name == row["state"])
        run_args, normalized = (
            po.normalize_context(spec, turn.tool, got, row["as_of"]) if turn.tool else (got, None)
        )
        out["harness_normalized"] = normalized
        out["key_args_harness"] = out["same_tool"] and _normalized(
            run_args, row["as_of"]
        ) == _normalized(want["arguments"], row["as_of"])
        failed = failed_call(row["messages"])
        out["retry"] = failed is not None
        out["repeated_failed"] = failed is not None and bool(turn.tool) and got == failed
    elif kind == "stop":
        out["stop_ok"] = not turn.tool and (turn.text or "").strip() == target["content"].strip()
    else:
        out.update(answer_measures(turn.text or "", row, conv))
        out["target_label"] = answer_measures(target["content"], row, conv)["label"]
        out["label_same"] = out["label"] == out["target_label"]
    return out


def check_formats(models: list[str], rows: list[dict]) -> None:
    """Karar noktaları sabit veriden (finetune/data, fmt_v2); her model kendi biçimiyle ölçülmeli
    (harness.models). Uyuşmazlıkta koşu başlamaz."""
    data_formats = {r["format"] for r in rows}
    for name in models:
        if format_for(name) not in data_formats:
            raise SystemExit(f"{name} biçimi {format_for(name)}, karar noktası verisi "
                             f"{sorted(data_formats)}; bu model bu veriyle ölçülmez")  # fmt: skip


def run_all(args: argparse.Namespace) -> list[dict]:
    rows, convs = rebuild_conversations()
    check_formats(args.models, rows)
    rows = rows[: args.limit] if args.limit else rows
    raw = args.out / "raw.jsonl"
    # --resume: yarıda kalan koşuda tamamlanan (model, karar noktası) kayıtları korunur, atlanır.
    records = load_jsonl(raw) if args.resume and raw.exists() else []
    done = {(r["model"], r["id"]) for r in records}
    with raw.open("a" if args.resume else "w", encoding="utf-8", newline="\n") as f:
        for name in args.models:
            model = OllamaModel(name, options={"num_ctx": args.num_ctx})
            for row in rows:
                if (name, row["id"]) in done:
                    continue
                conv = convs[row["id"].split("#")[0]]
                names = [t["function"]["name"] for t in row["tools"] or []]
                started = time.perf_counter()
                turn = model.act(row["messages"], names, row["state"], None)
                rec = {"model": name, "id": row["id"], "state": row["state"], "kind": row["kind"],
                       "variant": row["variant"], "lang": row["lang"],
                       **measure(row, turn, conv)}  # fmt: skip
                records.append(rec)
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()
                print(f"{name} {row['id']} {rec['type']}: {summary_line(rec)} "
                      f"({time.perf_counter() - started:.0f}s)", flush=True)  # fmt: skip
    return records


def summary_line(rec: dict) -> str:
    if rec["type"] == "call":
        return f"araç {rec['same_tool']} anahtar {rec['key_args']}"
    if rec["type"] == "stop":
        return f"durma {rec['stop_ok']}"
    return (f"doğrulayıcı {rec['validator_ok']} etiket {rec['label_same']} tamlık "
            f"{rec['completeness']} desteksiz {len(rec['unsupported'])}")  # fmt: skip


def frac(values) -> str:
    values = list(values)
    return f"{sum(bool(v) for v in values)}/{len(values)}" if values else "—"


def mean(values) -> str:
    values = [v for v in values if v is not None]
    return f"{sum(values) / len(values):.2f}" if values else "—"


COLUMNS = ("Çağrı: araç", "Çağrı: anahtar argüman", "Çağrı: anahtar argüman (normalize)",
           "Çağrı: tüm argüman", "Tekrar: doğru",
           "Tekrar: aynı hatalı argüman", "Durma", "Cevap: doğrulayıcı", "Cevap: etiket",
           "Cevap: tamlık (ort.)", "Cevap: desteksiz sayı", "Hata kodu etiket")  # fmt: skip


def cells(recs: list[dict]) -> list[str]:
    calls = [r for r in recs if r["type"] == "call"]
    retries = [r for r in calls if r["retry"]]
    stops = [r for r in recs if r["type"] == "stop"]
    ans = [r for r in recs if r["type"] == "answer"]
    return [
        frac(r["same_tool"] for r in calls),
        frac(r["key_args"] for r in calls),
        frac(r["key_args_harness"] for r in calls if "key_args_harness" in r),
        frac(r["exact_args"] for r in calls),
        frac(r["key_args"] for r in retries),
        frac(r["repeated_failed"] for r in retries),
        frac(r["stop_ok"] for r in stops),
        frac(r["validator_ok"] for r in ans),
        frac(r["label_same"] for r in ans),
        mean(r["completeness"] for r in ans),
        f"{sum(len(r['unsupported']) for r in ans)}/{sum(r['numbers'] for r in ans)}",
        frac(r["error_code_as_label"] for r in ans),
    ]


def table(title: str, groups: dict[tuple, list[dict]], keys: tuple[str, ...]) -> list[str]:
    lines = [f"## {title}", "", "| " + " | ".join((*keys, *COLUMNS)) + " |",
             "|" + "---|" * (len(keys) + len(COLUMNS))]  # fmt: skip
    for key, recs in groups.items():
        lines.append("| " + " | ".join((*map(str, key), *cells(recs))) + " |")
    return [*lines, ""]


def report(records: list[dict], out: Path, models: list[str]) -> str:
    by = defaultdict(list)
    for r in records:
        by[r["model"]].append(r)
    order = [m for m in models if m in by] + [m for m in by if m not in models]
    lines = [
        f"# {out.name}: ayrılmış test, adım düzeyi ({SPLIT}, {len(by[order[0]])} karar noktası)",
        "",
        f"Veri: `finetune/data/{SPLIT}.jsonl` (yeniden kurulan konuşmalarla birebir aynı). Ollama "
        f"seçenekleri: `{json.dumps(DEFAULT_OPTIONS, sort_keys=True)}`. Tanımlar: "
        '`eval/run_step_eval.py` ve docs/evaluation.md "Faz 7" (K7: anahtar argüman oranı ve '
        "doğrulayıcı oranı, FT ≥ base).",
        "",
    ]
    lines += table("Özet (model)", {(m,): by[m] for m in order}, ("Model",))
    langs = {(m, x): [r for r in by[m] if r["lang"] == x] for m in order for x in ("tr", "en")}
    lines += table("Dile göre", langs, ("Model", "Dil"))
    kinds = sorted({r["kind"] for r in records})
    groups = {(m, k): [r for r in by[m] if r["kind"] == k] for k in kinds for m in order}
    lines += table("Soru türüne göre", groups, ("Model", "Tür"))
    variants = sorted({r["variant"] for r in records})
    groups = {(m, v): [r for r in by[m] if r["variant"] == v] for v in variants for m in order}
    lines += table("İdeal / hata türüne göre", groups, ("Model", "Tür"))
    lines += ["## Ayrıntı (yanlışlar)", ""]
    for r in records:
        wrong = (r["type"] == "call" and not r["key_args"]) or (
            r["type"] == "stop" and not r["stop_ok"]) or (
            r["type"] == "answer" and not (r["validator_ok"] and r["label_same"]))  # fmt: skip
        if not wrong:
            continue
        if r["type"] == "answer":
            detail = (f"etiket {r['label']} (hedef {r['target_label']}); sert {r['hard'][:2]}; "
                      f"yumuşak {r['soft'][:2]}; desteksiz {r['unsupported'][:5]}")  # fmt: skip
        elif r["type"] == "call":
            detail = f"{r['tool']} {json.dumps(r['arguments'], ensure_ascii=False)[:200]}"
        else:
            detail = f"metin {(r['text'] or '')[:80]!r}, çağrı {r['tool']}"
        lines.append(f"- {r['model']} `{r['id']}` {r['state']} ({r['variant']}): {detail}")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--models", nargs="+", default=list(MODELS))
    parser.add_argument("--num-ctx", type=int, default=DEFAULT_OPTIONS["num_ctx"])
    parser.add_argument("--limit", type=int, help="ilk N karar noktası (duman testi)")
    parser.add_argument("--rebuild", action="store_true")
    parser.add_argument("--resume", action="store_true", help="raw.jsonl'deki kayıtları atla")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    records = load_jsonl(args.out / "raw.jsonl") if args.rebuild else run_all(args)
    (args.out / "report.md").write_text(report(records, args.out, args.models), encoding="utf-8",
                                        newline="\n")  # fmt: skip
    print(f"Rapor: {args.out / 'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
