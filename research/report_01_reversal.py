"""01 Teknik dönüş olayı raporu (PDF §36 "Technical reversal-event report")."""

from __future__ import annotations

from common import Doc, Run, get, num, p, yesno
from holm_table import adjust, family_note

from bist.tools.core.labels import labels_for

SLUG = "01_reversal"
TITLE = "Teknik dönüş olayı raporu"
CASE = "ASELS (Soru 3)"
PERIOD = {"start": "2024-01-01", "end": "2026-09-10"}
HORIZONS = [1, 3, 5, 10]
CONDITION_SETS = (["rsi_low", "high_volume"], ["supertrend_down", "below_cloud"])


def build(u: dict) -> tuple[Run, Doc, dict]:
    run, doc = Run(SLUG), Doc()
    ind = run.call(
        "calculate_indicators", {"ticker": "ASELS", "start": "2026-06-01", "end": PERIOD["end"]}
    )
    cases = [
        run.call(
            "detect_reversal_events",
            {
                "ticker": "ASELS",
                **PERIOD,
                "event_type": "bb_lower_touch",
                "horizons": HORIZONS,
                "conditions": conditions,
            },
        )
        for conditions in CONDITION_SETS
    ]
    label = labels_for("technical_reversal", [ind.envelope, *[c.envelope for c in cases]])

    universe = []
    for ticker in u["universe"]:
        c = run.call(
            "detect_reversal_events", {"ticker": ticker, **PERIOD, "event_type": "bb_lower_touch"}
        )
        cell = get(c.envelope, "result.summary.5", {})
        universe.append(
            {
                "ticker": ticker,
                "eid": c.eid,
                "n_events": get(c.envelope, "result.n_events"),
                "n": cell.get("n"),
                "success": cell.get("success_rate_ret_pct"),
                "base": cell.get("base_rate_pct"),
                "p_value": cell.get("p_value"),
                "codes": sorted({w["code"] for w in c.envelope["warnings"]}),
            }
        )
    universe = adjust(run, "bb_lower_touch h=5", universe, ["p_value"])
    n_sig = sum(bool(r["p_value_significant"]) for r in universe)

    doc.h(2, "Özet")
    doc.text(
        f"Vaka: {CASE}. Etiket kuraldan gelir (`tools.core.labels`, docs/labels.md); yatırım "
        "tavsiyesi değildir."
    )
    doc.data(
        f"Vaka etiketi: **{label['primary']}** (izin verilen: {', '.join(label['labels'])}; "
        f"yasak: {', '.join(label['forbidden'])}). Gerekçe: {'; '.join(label['reasons'])}."
    )
    doc.data(
        f"Evren: {len(universe)} hissede bb_lower_touch h=5 başarı oranı tabana karşı; "
        f"hisseler arası Holm'a göre anlamlı hisse sayısı: {n_sig}."
    )

    doc.h(2, "Yöntem")
    doc.text(
        "Olay: alt Bollinger bandına dokunuş (`bb_lower_touch`, BB(20, 2), ardışık dokunuşlarda "
        "ilk gün; docs/events.md). Başarı: t kapanışından t+h kapanışına getiri > 0. Taban oran: "
        "aynı hissenin tüm günleri. p: h=5'te tek taraflı binom (tabana karşı). Ufku as_of'ta "
        "tamamlanmayan olaylar istatistiğe girmez (`n_incomplete`)."
    )

    doc.h(2, f"Vaka: {CASE}")
    first = cases[0].envelope
    doc.data(
        f"{cases[0].eid}: {num(get(first, 'result.n_events'))} dokunuş "
        f"({num(get(first, 'result.n_overlapping'))} örtüşen)."
    )
    rows = []
    for h in HORIZONS:
        cell = get(first, f"result.summary.{h}", {})
        rows.append(
            [
                str(h),
                num(cell.get("n")),
                num(cell.get("n_incomplete")),
                num(cell.get("success_rate_ret_pct")),
                num(cell.get("mean_return_pct")),
                num(cell.get("mean_strength"), 4),
                num(get(first, f"result.baseline.{h}.success_rate_ret_pct")),
            ]
        )
    doc.table(
        ["Ufuk (gün)", "n", "Tamamlanmamış", "Başarı %", "Ort. getiri %", "Ort. güç", "Taban %"],
        rows,
    )
    cell5 = get(first, "result.summary.5", {})
    doc.data(
        f"h=5: başarı %{num(cell5.get('success_rate_ret_pct'))}, taban "
        f"%{num(cell5.get('base_rate_pct'))}, p = {p(cell5.get('p_value'))}."
    )
    doc.h(3, "Koşullu alt kümeler (h=5)")
    rows = []
    for c, conditions in zip(cases, CONDITION_SETS, strict=True):
        for name in [*conditions, "all"]:
            cell = get(c.envelope, f"result.by_condition.{name}.5", {})
            label_name = " + ".join(conditions) if name == "all" else name
            rows.append(
                [
                    c.eid,
                    label_name,
                    num(cell.get("n")),
                    num(cell.get("success_rate_ret_pct")),
                    num(cell.get("mean_return_pct")),
                    p(cell.get("p_value")),
                ]
            )
    doc.table(["Zarf", "Koşul", "n", "Başarı %", "Ort. getiri %", "p (ham)"], rows)
    doc.text(
        "Alt kümeler çoklu karşılaştırmadır ve küçük örneklemlidir; tek bir alt kümedeki "
        "anlamlılık aday etiketi taşımaz (docs/labels.md)."
    )

    doc.h(2, "Evren tablosu (bb_lower_touch, h=5)")
    doc.text(family_note({"p_value": "p (h=5)"}))
    doc.table(
        ["Hisse", "Zarf", "Olay", "n (h=5)", "Başarı %", "Taban %", "p (ham)", "Holm p",
         "Anlamlı (Holm)", "Uyarılar"],
        [
            [
                r["ticker"], r["eid"], num(r["n_events"]), num(r["n"]), num(r["success"]),
                num(r["base"]), p(r["p_value"]), p(r["p_value_holm"]),
                yesno(r["p_value_significant"]), ", ".join(r["codes"]),
            ]
            for r in universe
        ],
    )  # fmt: skip

    doc.h(2, "Sınırlamalar")
    doc.text(
        "Olaylar aynı hissede örtüşebilir (p iyimser olabilir). Tek olay ailesi ve tek ufuk "
        "evren tablosuna alındı; diğer aileler `detect_reversal_events` ile aynı biçimde "
        "incelenebilir. Destek/direnç seviyeleri bu raporda kullanılmadı "
        "(`find_support_resistance`, docs/levels.md)."
    )
    summary = {"case": CASE, "label": label, "family": "bb_lower_touch h=5", "n_significant": n_sig}
    return run, doc, summary
