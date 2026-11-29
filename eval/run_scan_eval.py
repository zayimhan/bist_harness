"""Tarama turu önce/sonra (docs/harness.md "A1–A4"; docs/evaluation.md "Tarama turu").

    python eval/run_scan_eval.py --out eval/results/2026-11-28_scan_a              # bist-ft, D
    python eval/run_scan_eval.py --out eval/results/2026-11-28_scan_a --rebuild    # yalnız rapor

Her soru A1–A4 sonrası harness ile yeniden koşulur (D, 1 tekrar, analiz tarihi satırdan). "Önce":
tarama turunun karar günlüğü (`before` analysis_id); kayıtlı cevap yeni doğrulayıcıdan da geçirilir
(A4 denetimlerinin eski cevaplarda kaç yakalama yaptığı). Model yalnız "sonra" koşusunda çağrılır.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))

from bist.harness import engine  # noqa: E402
from bist.harness import log as hlog  # noqa: E402
from bist.harness.llm import DEFAULT_MODEL, OllamaModel  # noqa: E402
from bist.harness.models import resolve_format  # noqa: E402
from bist.harness.params import extract_params  # noqa: E402
from bist.harness.router import route  # noqa: E402
from bist.harness.validator import SEMANTIC_PROBLEMS, validate  # noqa: E402

# A4 denetim adı -> sorun metninin başı (iki dil).
A4 = {name: tuple(SEMANTIC_PROBLEMS[lang][name].split("{")[0] for lang in ("tr", "en"))
      for name in ("p", "direction", "corr", "horizon")}  # fmt: skip


def a4_hits(problems: list[str]) -> list[str]:
    return [name for p in problems for name, heads in A4.items() if p.startswith(heads)]


def _label(answer: str) -> str | None:
    lines = [ln for ln in answer.splitlines() if ln.startswith(("Etiket:", "Label:"))]
    return lines[-1].split(":", 1)[1].strip() if lines else None


def _call(c: dict) -> str:
    code = f"[{c['code']}]" if c.get("code") else ""
    return f"{c.get('name') or 'metin'}{'' if c.get('eid') else '×'}{code}"


def _calls(calls: list[dict]) -> str:
    return ", ".join(_call(c) for c in calls) or "—"


def before(row: dict) -> dict | None:
    if not row.get("before"):
        return None
    log, messages, records = hlog.load(row["before"], hlog.LOGS)
    allowed = "\n".join(m["content"] for m in messages if m["role"] == "user")
    r = route(log["question"], log["as_of"])
    asked = extract_params(log["question"], r.question_type).get("horizons")
    answer = log["answers"][0] if log["answers"] else ""
    check = validate(answer, records, log["gate"], allowed, log["as_of"], log["lang"], asked,
                     r.question_type != "fundamental_reaction")  # fmt: skip
    return {
        "analysis_id": row["before"],
        "type": log["route"]["question_type"],
        "calls": _calls(log["calls"]),
        "failed": log["failed_states"],
        "label": _label(log["delivered"]),
        "delivered_by": "model",
        "a4": a4_hits([*check["hard"], *check["soft"], *check["info"]]),
        "a4_problems": [
            p for p in [*check["hard"], *check["soft"], *check["info"]] if a4_hits([p])
        ],  # fmt: skip
    }


def after(row: dict, model, fmt: str) -> dict:
    started = time.perf_counter()
    result = engine.run(row["question"], model, "D", row["id"], row["as_of"], fmt=fmt)
    aid = hlog.write(result, {"source": "run_scan_eval", "model": model.model}, root=hlog.LOGS)
    problems = [p for v in result["validations"]
                for p in [*v["hard"], *v["soft"], *v.get("info", [])]]  # fmt: skip
    return {
        "analysis_id": aid,
        "type": result["route"]["question_type"],
        "plan": result["route"].get("plan"),
        "unsupported": result["route"].get("unsupported_requests"),
        "calls": _calls(result["calls"]),
        "failed": result["failed_states"],
        "label": _label(result["delivered"]),
        "delivered_by": result["delivered_by"],
        "truncated": result["truncated"],
        "validations": result["validations"],
        "a4": a4_hits(problems),
        "a4_problems": [p for p in problems if a4_hits([p])],
        "seconds": round(time.perf_counter() - started, 1),
        "delivered": result["delivered"],
    }


def report(records: list[dict], model: str) -> str:
    lines = [f"# Tarama turu önce/sonra ({model}, D, 1 tekrar)", "",
             "Önce: tarama turu günlüğü (A1–A4 öncesi harness); sonra: A1–A4 sonrası. × "
             "çalıştırılmayan çağrı. A4 önce: kayıtlı eski cevabın yeni doğrulayıcıdaki "
             "yakalamaları; A4 sonra: yeni koşunun doğrulama turlarındaki yakalamalar.", "",
             "| Soru | Önce: tür / çağrılar / etiket | Sonra: tür (plan) / desteklenmeyen / "
             "çağrılar / teslim / etiket | A4 önce | A4 sonra |",
             "|---|---|---|---|---|"]  # fmt: skip
    for r in records:
        b, a = r["before"], r["after"]
        old = f"{b['type']} / {b['calls']} / {b['label']}" if b else "— (günlük yok: kesildi)"
        new = (f"{a['type']}{' (' + a['plan'] + ')' if a['plan'] else ''} / "
               f"{', '.join(a['unsupported']) or '—'} / {a['calls']} / {a['delivered_by']}"
               f"{' TRUNCATED' if a['truncated'] else ''} / {a['label']}")  # fmt: skip
        lines.append(f"| {r['id']} | {old} | {new} | {', '.join(b['a4']) if b else '—'} | "
                     f"{', '.join(a['a4']) or '—'} |")  # fmt: skip
    old = Counter(x for r in records if r["before"] for x in r["before"]["a4"])
    new = Counter(x for r in records for x in r["after"]["a4"])
    lines += ["", "## A4 yakalamaları (denetim başına)", "",
              "| Denetim | Eski cevaplar | Yeni koşu |", "|---|---|---|"]  # fmt: skip
    lines += [f"| {k} | {old.get(k, 0)} | {new.get(k, 0)} |" for k in A4]
    lines += ["", "## Ayrıntı", ""]
    for r in records:
        lines.append(f"### {r['id']}: {r['question']}")
        if r["before"]:
            lines.append(f"- önce `{r['before']['analysis_id']}`; A4: "
                         f"{'; '.join(r['before']['a4_problems']) or '—'}")  # fmt: skip
        a = r["after"]
        lines.append(f"- sonra `{a['analysis_id']}` ({a['seconds']} sn); A4: "
                     f"{'; '.join(a['a4_problems']) or '—'}")  # fmt: skip
        lines += ["", "```", a["delivered"], "```", ""]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", type=Path, default=HERE / "scan_set_v1.jsonl")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--rebuild", action="store_true")
    parser.add_argument("--format", dest="fmt", default=None,
                        help="harness biçimi (varsayılan: modelin biçimi)")  # fmt: skip
    args = parser.parse_args()
    args.fmt = resolve_format(args.model, args.fmt)
    args.out.mkdir(parents=True, exist_ok=True)
    raw = args.out / "raw.jsonl"
    if args.rebuild:
        records = [json.loads(x) for x in raw.read_text(encoding="utf-8").splitlines() if x]
    else:
        rows = [json.loads(x) for x in args.set.read_text(encoding="utf-8").splitlines() if x]
        model = OllamaModel(args.model)
        records = []
        with raw.open("w", encoding="utf-8", newline="\n") as f:
            for row in rows:
                record = {"id": row["id"], "question": row["question"], "before": before(row),
                          "after": after(row, model, args.fmt)}  # fmt: skip
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
                f.flush()
                records.append(record)
                print(row["id"], record["after"]["delivered_by"], record["after"]["label"])
    (args.out / "report.md").write_text(report(records, args.model), encoding="utf-8",
                                        newline="\n")  # fmt: skip
    print(f"Rapor: {args.out / 'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
