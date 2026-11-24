"""04 Çeyreklik temel veri ve açıklama sonrası fiyat tepkisi raporu (PDF §36)."""

from __future__ import annotations

from common import Doc, Run, get, num, p, yesno
from holm_table import adjust, family_note

from bist.tools.core.labels import labels_for

SLUG = "04_fundamentals"
TITLE = "Çeyreklik temel veri ve açıklama sonrası fiyat tepkisi raporu"
CASE = "TUPRS (Soru 4)"
PERIOD = {"start": "2024-01-01", "end": "2026-09-10"}
HORIZONS = ["1", "5", "20"]
H = "20"
# Bankalar ve sigortada FAVÖK yoktur: iyileşme ölçüsü net kâr büyümesi (docs/fundamental_change.md).
GROWTH_TEMPLATES = ("banks", "insurance")


def metric_for(template: str | None) -> str:
    return "net_income_growth" if template in GROWTH_TEMPLATES else "ebitda_margin"


def build(u: dict) -> tuple[Run, Doc, dict]:
    run, doc = Run(SLUG), Doc()
    metrics = run.call(
        "get_fundamental_metrics",
        {
            "ticker": "TUPRS",
            **PERIOD,
            "metrics": ["ebitda_margin", "net_debt", "net_debt_to_ebitda"],
        },
    )
    case = run.call("calculate_fundamental_change", {"ticker": "TUPRS", **PERIOD})
    label = labels_for("fundamental_reaction", [metrics.envelope, case.envelope])

    rows = []
    for ticker in u["universe"]:
        info = run.call(
            "get_fundamental_metrics",
            {"ticker": ticker, **PERIOD, "metrics": ["net_income_growth"]},
        )
        template = get(info.envelope, "result.template")
        metric = metric_for(template)
        c = run.call(
            "calculate_fundamental_change", {"ticker": ticker, **PERIOD, "improvement": metric}
        )
        cell = get(c.envelope, f"result.summary.{H}", {})
        rows.append(
            {
                "ticker": ticker,
                "eid": c.eid,
                "template": template,
                "metric": metric,
                "n_improved": cell.get("n_improved"),
                "n_not": cell.get("n_not_improved"),
                "imp": get(cell, "xu100.improved_mean_pp"),
                "not": get(cell, "xu100.not_improved_mean_pp"),
                "welch_p": get(cell, "xu100.welch_p"),
                "codes": sorted({w["code"] for w in c.envelope["warnings"]}),
            }
        )
    rows = adjust(run, f"temel iyileşme h={H} Welch (XU100)", rows, ["welch_p"])
    n_sig = sum(bool(r["welch_p_significant"]) for r in rows)

    doc.h(2, "Özet")
    doc.text(
        f"Vaka: {CASE}. Etiket kuraldan gelir (docs/labels.md); yatırım tavsiyesi değildir. "
        'Korelasyon nedensellik değildir: "iyi bilanço = fiyat artar" iddiası bu testlerle '
        "kanıtlanmaz."
    )
    doc.data(
        f"Vaka etiketi: **{label['primary']}** (izin verilen: {', '.join(label['labels'])}; "
        f"yasak: {', '.join(label['forbidden'])}). Gerekçe: {'; '.join(label['reasons'])}."
    )
    doc.data(
        f"Evren: {len(rows)} hisse; iyileşen ve iyileşmeyen çeyreklerin h={H} XU100'e göre "
        f"anormal getiri farkı (Welch). Hisseler arası Holm'a göre anlamlı hisse sayısı: {n_sig}."
    )

    doc.h(2, "Yöntem")
    doc.text(
        "Olay günü çeyrek sonu değil KAP açıklamasının piyasada bilindiği ilk işlem günüdür "
        "(`available_from`: 10:00'dan önce o gün, değilse sonraki işlem günü). Getiri "
        "kapanış[t0+h−1]/kapanış[t0−1] − 1; anormal getiri = hisse − XU100 (basit fark, beta yok). "
        "İyileşme ölçüsü şablona göre: banka ve sigorta için net kâr yıllık büyümesi > 0 "
        "(1–3Ç çeyrek, 4Ç yıllık), diğerleri için FAVÖK marjı geçen yılın aynı döneminden yüksek. "
        "Ufku as_of'ta tamamlanmayan olaylar istatistiğe girmez (END_CLIPPED)."
    )

    doc.h(2, f"Vaka: {CASE}")
    table = [
        [
            r.get("period"), r.get("announced"), num(r.get("ebitda_margin_pct")),
            num(r.get("ebitda_margin_prev_year_pct")), num(r.get("net_debt_bn_try")),
            num(r.get("net_debt_to_ebitda"), 4),
        ]
        for r in get(metrics.envelope, "result.periods", [])
    ]  # fmt: skip
    doc.data(f"{metrics.eid}: çeyreklik metrikler (milyar TL).")
    doc.table(
        ["Dönem", "Açıklama", "FAVÖK marjı %", "Geçen yıl aynı dönem %", "Net borç (mlr TL)",
         "Net borç / FAVÖK"],
        table,
    )  # fmt: skip
    events = []
    for ev in get(case.envelope, "result.events", []):
        h = ev.get("horizons", {})
        events.append(
            [ev.get("period"), ev.get("announced"), yesno(get(ev, "improvement.improved"))]
            + [num(get(h, f"{x}.xu100_pp")) for x in HORIZONS]
            + [yesno(get(h, f"{H}.complete"))]
        )
    doc.data(f"{case.eid}: açıklama sonrası anormal getiri (XU100'e göre, puan).")
    doc.table(["Dönem", "Açıklama", "İyileşti", "1 gün", "5 gün", "20 gün", "20 gün tamam"], events)
    s = get(case.envelope, f"result.summary.{H}", {})
    doc.data(
        f"h={H}: iyileşen {num(s.get('n_improved'))} çeyrek ortalama "
        f"{num(get(s, 'xu100.improved_mean_pp'))} puan, iyileşmeyen {num(s.get('n_not_improved'))} "
        f"çeyrek {num(get(s, 'xu100.not_improved_mean_pp'))} puan; Welch p = "
        f"{p(get(s, 'xu100.welch_p'))}."
    )

    doc.h(2, f"Evren tablosu (30 hisse, h={H}, XU100'e göre)")
    doc.text(
        family_note({"welch_p": f"Welch p (h={H})"})
        + " Ölçü sütunu: banka/sigorta net_income_growth, diğerleri ebitda_margin. Grubun tek "
        "tarafında 2'den az olay varsa Welch hesaplanmaz (p yok, aileye girmez)."
    )
    doc.table(
        ["Hisse", "Zarf", "Şablon", "Ölçü", "İyileşen", "İyileşmeyen", "İyileşen ort. (puan)",
         "İyileşmeyen ort. (puan)", "Welch p (ham)", "Holm p", "Anlamlı (Holm)", "Uyarılar"],
        [
            [
                r["ticker"], r["eid"], str(r["template"]), f"`{r['metric']}`", num(r["n_improved"]),
                num(r["n_not"]), num(r["imp"]), num(r["not"]), p(r["welch_p"]),
                p(r["welch_p_holm"]), yesno(r["welch_p_significant"]), ", ".join(r["codes"]),
            ]
            for r in rows
        ],
    )  # fmt: skip

    doc.h(2, "Sınırlamalar")
    doc.text(
        "Hisse başına 10–11 çeyrek vardır; testler düşük güçlüdür (LOW_SAMPLE). UMS 29 durumu "
        "belirsiz hissede (GUBRF) TTM metrikleri hesaplanmaz. Holding şablonunda konsolide FAVÖK "
        "farklı sektörleri içerir (HOLDING_EBITDA_LIMITED). Grubu olmayan hissede yalnız XU100 "
        "karşılaştırması vardır (NO_PEER_GROUP)."
    )
    summary = {
        "case": CASE,
        "label": label,
        "family": f"iyileşme tepkisi h={H} Welch",
        "n_significant": n_sig,
    }
    return run, doc, summary
