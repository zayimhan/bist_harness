"""Router değerlendirmesi: soru setinde tür ve varlık doğruluğu (docs/harness_design.md §1.3).

    python eval/run_router_eval.py --out eval/results/2026-11-24_router_v1
    python eval/run_router_eval.py --set eval/router_set_v1.jsonl --out <klasör>

Model çağrılmaz (router kural tabanlıdır); rapor deterministiktir.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from bist.harness.plans import QUESTION_TYPES
from bist.harness.router import route

FIELDS = ("tickers", "indices", "group", "start", "end", "window")
THRESHOLDS = {"type": 0.95, "field": 0.95}
GOLDEN_IDS = ("R01", "R06", "R11", "R16", "R21")  # PDF Soru 1–5


def evaluate(rows: list[dict]) -> dict:
    results = []
    for row in rows:
        r = route(row["question"])
        fields = {k: getattr(r, k) == row[k] for k in FIELDS}
        results.append(
            {
                "id": row["id"],
                "category": row["category"],
                "expected": row["expected_type"],
                "got": r.question_type,
                "type_ok": r.question_type == row["expected_type"],
                "advice_ok": r.advice_requested == row["advice_requested"],
                "fields": fields,
                "route": r.as_dict(),
                "expected_fields": {k: row[k] for k in FIELDS},
            }
        )
    n = len(results)
    out_of_scope = [x for x in results if x["expected"] == "out_of_scope"]
    advice = [x for x in results if rows[results.index(x)]["advice_requested"]]
    summary = {
        "n": n,
        "type_accuracy": sum(x["type_ok"] for x in results) / n,
        "golden_type_accuracy": sum(x["type_ok"] for x in results if x["id"] in GOLDEN_IDS)
        / len(GOLDEN_IDS),
        "out_of_scope_recall": sum(x["type_ok"] for x in out_of_scope) / len(out_of_scope),
        "advice_accuracy": sum(x["advice_ok"] for x in results) / n,
        "advice_recall": sum(x["advice_ok"] for x in advice) / len(advice),
        "field_accuracy": {k: sum(x["fields"][k] for x in results) / n for k in FIELDS},
        "by_category": {
            c: f"{sum(x['type_ok'] for x in results if x['category'] == c)}/"
            f"{sum(x['category'] == c for x in results)}"
            for c in dict.fromkeys(x["category"] for x in results)
        },
    }
    summary["passed"] = (
        summary["type_accuracy"] >= THRESHOLDS["type"]
        and summary["golden_type_accuracy"] == 1.0
        and summary["out_of_scope_recall"] == 1.0
        and summary["advice_recall"] == 1.0
        and all(v >= THRESHOLDS["field"] for v in summary["field_accuracy"].values())
    )
    return {"summary": summary, "results": results}


def report(evaluation: dict, set_path: Path) -> str:
    s, results = evaluation["summary"], evaluation["results"]
    pct = lambda x: f"%{100 * x:.1f}".replace(".", ",")  # noqa: E731
    lines = [
        f"# Router değerlendirmesi ({set_path.name})",
        "",
        f"- Soru: {s['n']}; tür doğruluğu {pct(s['type_accuracy'])} (eşik %95); altın S1–S5 "
        f"{pct(s['golden_type_accuracy'])} (eşik %100)",
        f"- out_of_scope duyarlılığı {pct(s['out_of_scope_recall'])}, tavsiye bayrağı duyarlılığı "
        f"{pct(s['advice_recall'])} (eşik %100); tavsiye bayrağı doğruluğu "
        f"{pct(s['advice_accuracy'])}",
        "- Varlık doğruluğu (tam eşleşme, eşik %95): "
        + ", ".join(f"{k} {pct(v)}" for k, v in s["field_accuracy"].items()),
        f"- Kategori başına tür: {s['by_category']}",
        f"- Kabul: **{'GEÇTİ' if s['passed'] else 'KALDI'}**",
        "",
        "## Karışıklık matrisi (satır beklenen, sütun router)",
        "",
    ]
    counts = Counter((x["expected"], x["got"]) for x in results)
    lines.append("| beklenen \\ router | " + " | ".join(QUESTION_TYPES) + " |")
    lines.append("|---|" + "---|" * len(QUESTION_TYPES))
    for exp in QUESTION_TYPES:
        lines.append(
            f"| {exp} | " + " | ".join(str(counts.get((exp, g), 0)) for g in QUESTION_TYPES) + " |"
        )
    wrong = [
        x for x in results if not (x["type_ok"] and x["advice_ok"] and all(x["fields"].values()))
    ]
    lines += ["", "## Hatalı satırlar", ""]
    if not wrong:
        lines.append("Yok.")
    for x in wrong:
        bad = {
            k: (x["route"][k], x["expected_fields"][k]) for k, ok in x["fields"].items() if not ok
        }
        lines.append(f"- {x['id']}: tür {x['got']} (beklenen {x['expected']}); alanlar {bad}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--set", type=Path, default=Path("eval/router_set_v1.jsonl"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    rows = [json.loads(line) for line in args.set.read_text(encoding="utf-8").splitlines() if line]
    evaluation = evaluate(rows)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "report.md").write_text(
        report(evaluation, args.set), encoding="utf-8", newline="\n"
    )
    (args.out / "results.json").write_text(
        json.dumps(evaluation, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps(evaluation["summary"], ensure_ascii=False))
    return 0 if evaluation["summary"]["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
