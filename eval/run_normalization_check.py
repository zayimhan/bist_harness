"""Teknik pencere normalizasyonu canlı kontrolü (docs/harness.md, 2026-11-28 kararı).

    python eval/run_normalization_check.py --out eval/results/2026-11-28_normalization_check

technical_reversal soruları varsayılan modelle (bist-ft) D kurulumunda uçtan uca, birden çok analiz
tarihinde koşulur (varsayılan: kullanıcının istediği 2025-06-30; eğitimde olmayan 2025-05-15 ve
ayrılmış test tarihi 2026-06-30). Faz 7'de FT CALCULATE_TECHNICALS'ta eğitimdeki başlangıçları
kopyalıyordu (as_of'tan sonraki bir başlangıç INVALID_RANGE verir). Ölçüt: calculate_indicators
çağrısı hatasız (kod yok) ve teknik durum başarısız değil. Modelin ve çalıştırılan başlangıç ile
`harness_normalized` kaydı rapora yazılır; koşular `logs/<analysis_id>` karar günlüğündedir.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from bist.harness import engine
from bist.harness import log as hlog
from bist.harness.llm import DEFAULT_MODEL, OllamaModel
from bist.harness.models import resolve_format

AS_OFS = ("2025-06-30", "2025-05-15", "2026-06-30")
# {end}: as_of, GG.AA.YYYY (soru dönemi analiz tarihinde biter).
QUESTIONS = (
    ("N1", "tr", "AKBNK hissesinin 01.01.2024 – {end} arasında alt Bollinger bandı "
                 "dokunuşlarını incele: toplam olay sayısı ve 5 günlük başarı."),
    ("N2", "tr", "FROTO'da 01.01.2024 – {end} arasında RSI dipleri dönüşle sonuçlandı mı?"),
    ("N3", "en", "How many times did ENKAI touch the lower Bollinger Band between 01.01.2024 "
                 "and {end}, and how often did it rebound within 5 days?"),
    ("N4", "en", "Did RSI troughs in TCELL lead to reversals between 01.01.2024 and {end}?"),
)  # fmt: skip


def technicals_call(result: dict) -> dict | None:
    return next(
        (c for c in result["calls"]
         if c["state"] == "CALCULATE_TECHNICALS" and c["name"] == "calculate_indicators"),
        None,
    )  # fmt: skip


def run(model: OllamaModel, as_of: str, out_name: str, fmt: str) -> list[dict]:
    end = f"{as_of[8:10]}.{as_of[5:7]}.{as_of[:4]}"
    rows = []
    for qid, lang, template in QUESTIONS:
        result = engine.run(template.format(end=end), model, "D", f"{qid}-{lang}", as_of=as_of,
                            fmt=fmt)  # fmt: skip
        aid = hlog.write(result, {"eval": out_name, "model": model.model, "question_id": qid})
        call = technicals_call(result)
        rows.append({
            "as_of": as_of, "id": qid, "lang": lang, "analysis_id": aid,
            "route": result["route"]["question_type"], "model": result["model"],
            "model_start": call and call["model_arguments"].get("start"),
            "run_start": call and call["arguments"].get("start"),
            "code": call and call["code"],
            "harness_normalized": call and call["harness_normalized"],
            "technicals_failed": "CALCULATE_TECHNICALS" in result["failed_states"],
            "failed_states": result["failed_states"], "gate": result["gate"]["gate"],
            "label": result["validations"][-1]["label"] if result["validations"] else None,
        })  # fmt: skip
        print(json.dumps(rows[-1], ensure_ascii=False), flush=True)
    return rows


def report(rows: list[dict], out_name: str, model: str) -> str:
    ok = all(r["code"] is None and not r["technicals_failed"] for r in rows)
    lines = [
        f"# {out_name}: teknik pencere normalizasyonu, model {model}",
        "",
        "D kurulumu, uçtan uca; ölçüt: CALCULATE_TECHNICALS'taki calculate_indicators hatasız "
        '(INVALID_RANGE yok) ve durum başarısız değil. Tanım: docs/harness.md "Bağlam çağrısında '
        'teknik pencere normalizasyonu". 2025-06-30 eğitim verisinin analiz tarihlerinden biridir; '
        "2025-05-15 ve 2026-06-30 (ayrılmış test) eğitimde yoktur.",
        "",
        f"Sonuç: **{'GEÇTİ' if ok else 'KALDI'}**",
        "",
        "| as_of | Soru | Dil | Tür | Modelin start'ı | Çalıştırılan start | Kod | Normalize "
        "edildi | Teknik durum başarısız | Gate | Etiket | analysis_id |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(f"| {r['as_of']} | {r['id']} | {r['lang']} | {r['route']} | "
                     f"{r['model_start']} | {r['run_start']} | {r['code'] or '—'} | "
                     f"{'evet' if r['harness_normalized'] else 'hayır'} | "
                     f"{'evet' if r['technicals_failed'] else 'hayır'} | {r['gate']} | "
                     f"{r['label']} | `{r['analysis_id']}` |")  # fmt: skip
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--as-of", nargs="+", default=list(AS_OFS))
    parser.add_argument("--format", dest="fmt", default=None,
                        help="harness biçimi (varsayılan: modelin biçimi)")  # fmt: skip
    args = parser.parse_args()
    fmt = resolve_format(args.model, args.fmt)
    model = OllamaModel(args.model)
    rows = [r for as_of in args.as_of for r in run(model, as_of, args.out.name, fmt)]
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "report.md").write_text(report(rows, args.out.name, args.model), encoding="utf-8",
                                        newline="\n")  # fmt: skip
    with (args.out / "raw.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"Rapor: {args.out / 'report.md'}")
    return 0 if all(r["code"] is None and not r["technicals_failed"] for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
