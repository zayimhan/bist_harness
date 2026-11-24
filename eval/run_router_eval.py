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
SPLIT_FIELDS = ("in_sample", "out_of_sample")  # router_set_split_v1 (expected_entities)
THRESHOLDS = {"type": 0.95, "field": 0.95}
GOLDEN_IDS = ("R01", "R06", "R11", "R16", "R21")  # PDF Soru 1–5
# Soru seti yazıldıktan sonra eklenen router kuralları: set değişmez, farklar raporda bu notla
# gösterilir (beklenen değer sette yazılı olandır).
RULE_CHANGES = {
    "router_set_v1_en.jsonl": {
        "R04": "sonradan eklenen kural (bb21bf6): anılan hisseler grubun tüm üyeleri -> grup",
        "R37": "sonradan eklenen kurallar (bb21bf6 grup; 66cbe17 'son N ay' penceresi = 20×N)",
    },
    "router_set_v1.jsonl": {
        "R04": "sonradan eklenen kural (bb21bf6): anılan hisseler grubun tüm üyeleri -> grup",
        "R37": "sonradan eklenen kurallar (bb21bf6 grup; 66cbe17 'son N ay' penceresi = 20×N)",
    },
}
# router_set_v2'de pencere metinle verildi; 1 ay = 20 işlem günü (docs/harness.md, router).
WINDOW_TEXT = {"son bir ay": 20, "son 3 ay": 60}


def evaluate(rows: list[dict]) -> dict:
    results = []
    for row in rows:
        r = route(row["question"])
        # v1: her satırda altı alan; v2: yalnız `expected_entities`'te verilen alanlar.
        expected = row.get("expected_entities", {k: row.get(k) for k in FIELDS})
        expected = {k: WINDOW_TEXT.get(v, v) if k == "window" else v for k, v in expected.items()}
        fields = {k: getattr(r, k, None) == v for k, v in expected.items()}
        results.append(
            {
                "id": row["id"],
                "category": row.get("category", row["expected_type"]),
                "expected": row["expected_type"],
                "got": r.question_type,
                "type_ok": r.question_type == row["expected_type"],
                "advice_ok": r.advice_requested == row["advice_requested"],
                "lang_ok": r.lang == row.get("lang", "tr"),
                "fields": fields,
                "route": r.as_dict(),
                "expected_fields": expected,
            }
        )
    n = len(results)
    out_of_scope = [x for x in results if x["expected"] == "out_of_scope"]
    advice = [x for x, row in zip(results, rows, strict=True) if row["advice_requested"]]
    summary = {
        "n": n,
        "type_accuracy": sum(x["type_ok"] for x in results) / n,
        "golden_type_accuracy": sum(x["type_ok"] for x in results if x["id"] in GOLDEN_IDS)
        / len(GOLDEN_IDS)
        if any(x["id"] in GOLDEN_IDS for x in results)
        else None,
        "out_of_scope_recall": sum(x["type_ok"] for x in out_of_scope) / len(out_of_scope)
        if out_of_scope
        else None,
        "advice_accuracy": sum(x["advice_ok"] for x in results) / n,
        "lang_accuracy": sum(x["lang_ok"] for x in results) / n,
        "advice_recall": sum(x["advice_ok"] for x in advice) / max(1, len(advice)),
        "field_accuracy": {
            k: sum(x["fields"][k] for x in results if k in x["fields"])
            / max(1, sum(k in x["fields"] for x in results))
            for k in FIELDS + SPLIT_FIELDS
            if any(k in x["fields"] for x in results)
        },
        "by_category": {
            c: f"{sum(x['type_ok'] for x in results if x['category'] == c)}/"
            f"{sum(x['category'] == c for x in results)}"
            for c in dict.fromkeys(x["category"] for x in results)
        },
    }
    summary["passed"] = (
        summary["type_accuracy"] >= THRESHOLDS["type"]
        and summary["golden_type_accuracy"] in (1.0, None)
        and summary["out_of_scope_recall"] in (1.0, None)
        and summary["advice_recall"] == 1.0
        and summary["lang_accuracy"] == 1.0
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
        + (pct(s["golden_type_accuracy"]) if s["golden_type_accuracy"] is not None else "yok")
        + " (eşik %100)",
        "- out_of_scope duyarlılığı "
        + (pct(s["out_of_scope_recall"]) if s["out_of_scope_recall"] is not None else "yok")
        + f", tavsiye bayrağı duyarlılığı "
        f"{pct(s['advice_recall'])} (eşik %100); tavsiye bayrağı doğruluğu "
        f"{pct(s['advice_accuracy'])}",
        "- Varlık doğruluğu (tam eşleşme, eşik %95): "
        + ", ".join(f"{k} {pct(v)}" for k, v in s["field_accuracy"].items()),
        f"- Kategori başına tür: {s['by_category']}",
        f"- Dil algılama: {pct(s['lang_accuracy'])} (eşik %100)",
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
            k: (x["route"].get(k), x["expected_fields"][k])
            for k, ok in x["fields"].items()
            if not ok
        }
        advice = "" if x["advice_ok"] else f"; tavsiye bayrağı {x['route']['advice_requested']}"
        note = RULE_CHANGES.get(set_path.name, {}).get(x["id"])
        lines.append(
            f"- {x['id']}: tür {x['got']} (beklenen {x['expected']}){advice}; alanlar {bad}; "
            f"sinyaller {x['route']['signals']}; gerekçe: {x['route']['reason']}"
            + (f" — **{note}**" if note else "")
        )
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
