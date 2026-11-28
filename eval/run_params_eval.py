"""Sorudan parametre çıkarımı değerlendirmesi (docs/harness.md "Sorudan parametre çıkarımı").

    python eval/run_params_eval.py --set eval/param_set_v1.jsonl --out eval/results/<klasör>
    python eval/run_params_eval.py --set eval/router_set_v3.jsonl --out eval/results/<klasör>

Model çağrılmaz. Router türü + `extract_params` + `fx_of`. Satırda `tool_mapping` varsa (param_set)
alan alan karşılaştırılır: örüntü, olay türü, strateji, iyileşme ölçüsü, kur (denetlenen alanlar) ve
ufuklar, koşullar (yalnız ölçülen); yoksa (router setleri) çıkarım dökülür.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from bist.harness import policy as po
from bist.harness.params import extract_params
from bist.harness.router import fx_of, route

CHECKED = ("pattern", "event_type", "strategy", "improvement", "fx")
MEASURED = ("horizons",)


def expected_of(mapping: dict) -> dict:
    """tool_mapping'ten karşılaştırılabilir beklentiler (sözel alanlar atlanır)."""
    out = {}
    if isinstance(mapping.get("pattern"), dict):
        out["pattern"] = mapping["pattern"]
    if "event_type" in mapping:
        out["event_type"] = mapping["event_type"]
    if "strategy" in mapping:
        out["strategy"] = mapping["strategy"]
    if "improvement" in mapping:
        out["improvement"] = mapping["improvement"]
    if "fx" in mapping:
        out["fx"] = mapping["fx"]
    if isinstance(mapping.get("horizons"), list):
        out["horizons"] = mapping["horizons"]
    return out


def same(field: str, got, want) -> bool:
    if field == "pattern":
        return got is not None and po._pattern_matches(got, want)
    if field == "fx":
        return (got or po.DEFAULT_FX) == want
    return got == want


def evaluate(rows: list[dict]) -> list[dict]:
    out = []
    for row in rows:
        r = route(row["question"], row.get("as_of"))
        got = {**extract_params(row["question"], r.question_type), "fx": fx_of(row["question"])}
        rec = {"id": row["id"], "lang": row.get("lang", "tr"), "spec": row.get("spec", ""),
               "expected_type": row["expected_type"], "route_type": r.question_type,
               "type_ok": r.question_type == row["expected_type"],
               "extracted": {k: v for k, v in got.items() if v is not None}}  # fmt: skip
        if "tool_mapping" in row:
            want = expected_of(row["tool_mapping"])
            rec["expected"] = want
            rec["fields"] = {k: same(k, got.get(k), v) for k, v in want.items()}
        out.append(rec)
    return out


def report(records: list[dict], set_path: Path) -> str:
    scored = [r for r in records if "fields" in r]
    lines = [f"# Parametre çıkarımı ({set_path.name})", "",
             f"Router türü: {sum(r['type_ok'] for r in records)}/{len(records)}."]  # fmt: skip
    if scored:
        for field in (*CHECKED, *MEASURED):
            rows = [r for r in scored if field in r["fields"]]
            if rows:
                kind = "denetlenen" if field in CHECKED else "yalnız ölçülen"
                lines.append(f"- {field} ({kind}): {sum(r['fields'][field] for r in rows)}/"
                             f"{len(rows)}")  # fmt: skip
        full = [r for r in scored if r["type_ok"] and all(r["fields"].values())]
        lines.append(f"- tür ve tüm alanlar doğru: {len(full)}/{len(scored)}")
    lines += [
        "",
        "| Soru | Beklenen tür | Router | Çıkarım | Beklenen | Uyum |",
        "|---|---|---|---|---|---|",
    ]
    for r in records:
        fields = r.get("fields")
        ok = (
            "—"
            if fields is None
            else ", ".join(f"{k} {'✓' if v else '✗'}" for k, v in fields.items())
        )
        got = json.dumps(r["extracted"], ensure_ascii=False)
        want = json.dumps(r.get("expected", {}), ensure_ascii=False)
        mark = "" if r["type_ok"] else " ✗"
        lines.append(
            f"| {r['id']} | {r['expected_type']} | {r['route_type']}{mark} | `{got}` | `{want}` "
            f"| {ok or '—'} |"
        )
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rows = [json.loads(x) for x in args.set.read_text(encoding="utf-8").splitlines() if x]
    records = evaluate(rows)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "results.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    (args.out / "report.md").write_text(report(records, args.set), encoding="utf-8", newline="\n")
    print((args.out / "report.md").read_text(encoding="utf-8").split("\n\n|")[0])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
