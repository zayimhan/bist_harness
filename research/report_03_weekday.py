"""03 Haftanın günü ve çok günlü örüntü raporu (PDF §36 "Weekday and multi-day pattern")."""

from __future__ import annotations

from common import Doc, Run, get, num, p, yesno
from holm_table import adjust, family_note

from bist.tools.core.labels import labels_for

SLUG = "03_weekday"
TITLE = "Haftanın günü ve çok günlü örüntü raporu"
CASE = "THYAO (Soru 2)"
SPLIT = {
    "in_sample": {"start": "2024-01-01", "end": "2025-12-31"},
    "out_of_sample": {"start": "2026-01-01", "end": "2026-09-10"},
}
SEQUENCE = {"type": "week_sequence", "signs": "DDDUU"}
WEEKDAY = {"type": "weekday_effect"}


def build(u: dict) -> tuple[Run, Doc, dict]:
    run, doc = Run(SLUG), Doc()
    case = run.call("test_weekday_pattern", {"ticker": "THYAO", "pattern": SEQUENCE, **SPLIT})
    label = labels_for("weekday_pattern", [case.envelope])

    rows = []
    for ticker in u["universe"]:
        wd = run.call("test_weekday_pattern", {"ticker": ticker, "pattern": WEEKDAY, **SPLIT})
        seq = run.call("test_weekday_pattern", {"ticker": ticker, "pattern": SEQUENCE, **SPLIT})
        stability = get(wd.envelope, "result.stability", {})
        rows.append(
            {
                "ticker": ticker,
                "eid": wd.eid,
                "seq_eid": seq.eid,
                "kruskal_in": get(wd.envelope, "result.in_sample.kruskal_p"),
                "kruskal_out": get(wd.envelope, "result.out_of_sample.kruskal_p"),
                "stable_days": sorted(d for d, s in stability.items() if s == "stable"),
                "seq_n": get(seq.envelope, "result.in_sample.n_condition"),
                "seq_diff": get(seq.envelope, "result.in_sample.mean_diff_pp"),
                "seq_welch": get(seq.envelope, "result.in_sample.welch_p"),
                "seq_stability": get(seq.envelope, "result.stability"),
                "codes": sorted({w["code"] for e in (wd, seq) for w in e.envelope["warnings"]}),
            }
        )
    rows = adjust(run, "weekday_effect Kruskal ve DDDUU Welch", rows, ["kruskal_in", "seq_welch"])
    n_kruskal = sum(bool(r["kruskal_in_significant"]) for r in rows)
    n_seq = sum(bool(r["seq_welch_significant"]) for r in rows)

    doc.h(2, "Özet")
    doc.text(
        f"Vaka: {CASE}, örüntü Pzt–Sal–Çar düşüş ardından Per–Cum yükseliş (DDDUU). Örneklem "
        "içi 2024-01-01 – 2025-12-31, örneklem dışı 2026-01-01 – 2026-09-10. Etiket kuraldan gelir "
        "(docs/labels.md); bu soru türünün aday etiketi yoktur."
    )
    doc.data(
        f"Vaka etiketi: **{label['primary']}** (izin verilen: {', '.join(label['labels'])}). "
        f"Gerekçe: {'; '.join(label['reasons'])}."
    )
    doc.data(
        f"Evren: {len(rows)} hisse. Hisseler arası Holm'a göre örneklem içi hafta günü etkisi "
        f"(Kruskal-Wallis) anlamlı hisse sayısı: {n_kruskal}; DDDUU (Welch) anlamlı hisse "
        f"sayısı: {n_seq}."
    )

    doc.h(2, "Yöntem")
    doc.text(
        "Getiri: adj_close kapanıştan kapanışa. Hafta günü etkisi: her gün diğer günlere karşı "
        "Welch (5 gün tek aile, Holm) ve tüm günler Kruskal-Wallis. Hafta dizisi: yalnız tam "
        "haftalar; koşul (ilk günler) sağlanan haftalarda sonuç günlerinin bileşik getirisi, "
        "koşulsuz haftalarla Welch ve binom. Maliyet gidiş-dönüş %0,5. Kararlılık: örneklem içi "
        "anlamlı ve örneklem dışında aynı yönde mi (docs/patterns.md)."
    )

    doc.h(2, f"Vaka: {CASE}")
    e = case.envelope
    table = []
    for part, name in (("in_sample", "Örneklem içi"), ("out_of_sample", "Örneklem dışı")):
        r = get(e, f"result.{part}", {})
        table.append(
            [
                name, num(r.get("n_full_weeks")), num(r.get("n_condition")),
                num(r.get("n_full_pattern")), num(get(r, "conditional.mean_pct")),
                num(get(r, "conditional.median_pct")), num(get(r, "unconditional.mean_pct")),
                num(r.get("mean_diff_pp")), p(r.get("welch_p")), p(r.get("binomial_p")),
                num(r.get("cost_adjusted_mean_pct")),
            ]
        )  # fmt: skip
    doc.table(
        ["Dönem", "Tam hafta", "Koşul haftası", "Tam örüntü", "Koşullu ort. %",
         "Koşullu medyan %", "Koşulsuz ort. %", "Fark (puan)", "Welch p", "Binom p",
         "Maliyet sonrası ort. %"],
        table,
    )  # fmt: skip
    doc.data(
        f"{case.eid}: kararlılık `{get(e, 'result.stability')}`; gidiş-dönüş maliyet "
        f"%{num(get(e, 'result.cost_round_trip_pct'))}."
    )
    doc.text(
        "Tek hipotez test edildi; örüntü veriye bakılarak seçildiyse p iyimserdir ve belirleyici "
        "olan örneklem dışı sonuçtur."
    )

    doc.h(2, "Evren tablosu (30 hisse)")
    doc.text(
        family_note({"kruskal_in": "Kruskal p (örneklem içi)", "seq_welch": "DDDUU Welch p"})
        + " Kararlı günler: örneklem içi Holm'a göre anlamlı ve örneklem dışında aynı yönde."
    )
    doc.table(
        ["Hisse", "Zarf", "Kruskal p içi (ham)", "Holm p", "Anlamlı (Holm)", "Kruskal p dışı",
         "Kararlı günler", "DDDUU zarf", "Koşul haftası", "Fark (puan)", "Welch p (ham)",
         "Holm p", "Anlamlı (Holm)", "Kararlılık", "Uyarılar"],
        [
            [
                r["ticker"], r["eid"], p(r["kruskal_in"]), p(r["kruskal_in_holm"]),
                yesno(r["kruskal_in_significant"]), p(r["kruskal_out"]),
                ", ".join(r["stable_days"]) or "—", r["seq_eid"], num(r["seq_n"]),
                num(r["seq_diff"]), p(r["seq_welch"]), p(r["seq_welch_holm"]),
                yesno(r["seq_welch_significant"]), str(r["seq_stability"]), ", ".join(r["codes"]),
            ]
            for r in rows
        ],
    )  # fmt: skip

    doc.h(2, "Sınırlamalar")
    doc.text(
        "Örneklem dışı dönem kısadır (2026'nın ilk 8 ayı); koşul haftası sayısı düşüktür. Maliyet "
        "küçük günlük farkları siler (COST_ERASES_EDGE). Hafta günü testleri gün bazında ayrı "
        "Holm ailesidir; burada ayrıca hisseler arasında düzeltme yapıldı. Fiyat verisinde "
        "eksik gün veya kalite uyarısı olan hisselerde (MISSING_DAYS vb.; 05 raporu veri "
        "kalitesi bölümü) hafta günü sonucu veri kusurundan etkilenebilir."
    )
    summary = {
        "case": CASE,
        "label": label,
        "family": "weekday_effect Kruskal (örneklem içi)",
        "n_significant": n_kruskal,
    }
    return run, doc, summary
