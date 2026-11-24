"""05 Makro ve bağlamsal kanıt entegrasyonu raporu (PDF §36)."""

from __future__ import annotations

from common import Doc, Run, get, num, p, yesno
from holm_table import adjust, family_note

from bist.tools.core.labels import labels_for

SLUG = "05_macro"
TITLE = "Makro ve bağlamsal kanıt entegrasyonu raporu"
CASE = "EREGL (Soru 5)"
PERIOD = {"start": "2024-01-01", "end": "2026-09-10"}


def _beat(envelope: dict, vs: str = "xu100", lag: int = 0) -> dict:
    tests = get(envelope, "result.relation.beat_tests", [])
    return next((t for t in tests if t["vs"] == vs and t["lag_weeks"] == lag), {})


def build(u: dict) -> tuple[Run, Doc, dict]:
    run, doc = Run(SLUG), Doc()
    case = run.call("get_macro_context", {"ticker": "EREGL", **PERIOD})
    # Soru 5 tavsiye ve hedef fiyat ister: ret metinde, etiket WATCH (docs/labels.md Q5 kararı).
    label = labels_for("macro_relation", [case.envelope], advice_requested=True)

    rows, quality = [], []
    for ticker in u["universe"]:
        c = run.call("get_macro_context", {"ticker": ticker, **PERIOD})
        rel = get(c.envelope, "result.relation", {})
        beat = _beat(c.envelope)
        rows.append(
            {
                "ticker": ticker,
                "eid": c.eid,
                "weeks": rel.get("weeks"),
                "corr": get(rel, "correlation.stock_lag0"),
                "corr_excess": get(rel, "correlation.excess_vs_xu100_lag0"),
                "beta": rel.get("beta_stock_to_fx"),
                "fx_weeks": rel.get("fx_up_weeks"),
                "up_rate": get(rel, "in_fx_up_weeks.stock_up_rate_pct"),
                "base_up": get(rel, "in_fx_up_weeks.base_up_rate_pct"),
                "beat": beat.get("beat_rate_pct"),
                "beat_base": beat.get("base_rate_pct"),
                "p_value": beat.get("p_value"),
                "usd": get(rel, "period_returns.stock_usd_pct"),
                "codes": sorted({w["code"] for w in c.envelope["warnings"]}),
            }
        )
        q = run.call("check_data_quality", {"ticker": ticker})
        symbol = next(
            (s for s in get(q.envelope, "result.symbols", []) if s["ticker"] == ticker), {}
        )
        quality.append((ticker, q, symbol))
    rows = adjust(run, "kur > %0,5 haftalarında XU100'ü yenme (lag 0)", rows, ["p_value"])
    n_sig = sum(bool(r["p_value_significant"]) for r in rows)

    doc.h(2, "Özet")
    doc.text(
        f"Vaka: {CASE}. Soru yatırım tavsiyesi ve hedef fiyat ister: verilmez. Etiket kuraldan "
        'gelir (docs/labels.md). "Kur yükselirse ihracatçı kesin yükselir" iddiası araç '
        "kanıtıyla doğrulanmamıştır; korelasyon nedensellik değildir."
    )
    doc.data(
        f"Vaka etiketi: **{label['primary']}** (izin verilen: {', '.join(label['labels'])}; "
        f"yasak: {', '.join(label['forbidden'])}). Gerekçe: {'; '.join(label['reasons'])}."
    )
    doc.data(
        f"Evren: {len(rows)} hisse; USD/TRY haftalık artışı eşiği aşan haftalarda XU100'ü yenme "
        f"oranı tabana karşı (binom). Hisseler arası Holm'a göre anlamlı hisse sayısı: {n_sig}."
    )

    doc.h(2, "Yöntem")
    doc.text(
        "Haftalık getiriler (W-FRI, haftanın son BIST kapanışı; kur yalnız ileri taşınır). Eşik "
        "haftası: USD/TRY haftalık değişimi > %0,5 (sabit, sonuca bakılmadan). Yenme oranı: o "
        "haftalarda hisse getirisi > XU100 getirisi; taban: tüm haftalar. Ticker başına 4 test "
        "(XU100 ve grup, lag 0 ve 1) araçta Holm'la düzeltilir; evren tablosu XU100 lag 0 "
        "testinin ham p'sini hisseler ailesinde ayrıca düzeltir (docs/macro.md)."
    )

    doc.h(2, f"Vaka: {CASE}")
    e = case.envelope

    def g(path, digits=2):
        return num(get(e, f"result.{path}"), digits)

    doc.data(
        f"{case.eid} (as_of {get(e, 'result.date')}): USD/TRY {g('usdtry.level', 4)} "
        f"(20 gün %{g('usdtry.chg_20d_pct')}, yıl başından %{g('usdtry.ytd_pct')}); "
        f"yıllık TÜFE %{g('cpi.annual_pct')} ({get(e, 'result.cpi.month')}); politika faizi "
        f"%{g('policy_rate.rate_pct')} (son karar "
        f"{get(e, 'result.policy_rate.last_decision_date')}, son değişiklik "
        f"{get(e, 'result.policy_rate.last_change_date')}); reel faiz "
        f"{g('policy_rate.real_rate_pp')} puan; Fed üst sınır %{g('fed_rate.upper_pct')}."
    )
    rel = get(e, "result.relation", {})
    doc.data(
        f"{num(rel.get('weeks'))} hafta; eşik haftası {num(rel.get('fx_up_weeks'))}: EREGL "
        f"{num(get(rel, 'in_fx_up_weeks.stock_up'))} hafta yükseldi, "
        f"{num(get(rel, 'in_fx_up_weeks.stock_down'))} hafta düştü. Korelasyon (lag 0) "
        f"{num(get(rel, 'correlation.stock_lag0'), 4)}, XU100'e göre fazla getiriyle "
        f"{num(get(rel, 'correlation.excess_vs_xu100_lag0'), 4)}. Dönem getirisi TL "
        f"%{num(get(rel, 'period_returns.stock_try_pct'))}, USD "
        f"%{num(get(rel, 'period_returns.stock_usd_pct'))} (XU100 USD "
        f"%{num(get(rel, 'period_returns.xu100_usd_pct'))})."
    )
    doc.table(
        ["Karşı", "Lag (hafta)", "n", "Yenme %", "Taban %", "p (ham)", "Holm p (araç, 4 test)",
         "Kararlılık"],
        [
            [
                t["vs"], num(t["lag_weeks"]), num(t["n_weeks"]), num(t["beat_rate_pct"]),
                num(t["base_rate_pct"]), p(t["p_value"]), p(t["p_holm"]), str(t["stability"]),
            ]
            for t in rel.get("beat_tests", [])
        ],
    )  # fmt: skip

    doc.h(2, "Evren tablosu (30 hisse)")
    doc.text(
        family_note({"p_value": "Yenme p (XU100, lag 0)"})
        + " Grubu olmayan hissede yalnız XU100 testleri vardır."
    )
    doc.table(
        ["Hisse", "Zarf", "Hafta", "Korelasyon", "Fazla getiri korelasyonu", "Beta (kur)",
         "Eşik haftası", "Yükselme % (eşik)", "Yükselme % (tüm)", "Yenme %", "Taban %",
         "p (ham)", "Holm p", "Anlamlı (Holm)", "USD getiri %", "Uyarılar"],
        [
            [
                r["ticker"], r["eid"], num(r["weeks"]), num(r["corr"], 4), num(r["corr_excess"], 4),
                num(r["beta"], 4), num(r["fx_weeks"]), num(r["up_rate"]), num(r["base_up"]),
                num(r["beat"]), num(r["beat_base"]), p(r["p_value"]), p(r["p_value_holm"]),
                yesno(r["p_value_significant"]), num(r["usd"]), ", ".join(r["codes"]),
            ]
            for r in rows
        ],
    )  # fmt: skip

    doc.h(2, "Veri kalitesi (check_data_quality, hisse başına)")
    doc.text(
        "Fiyat kalitesi, son bilinen rapor ve sızıntı denetimi. HARD_BLOCK yoksa analiz "
        "yapılabilir; uyarılar ilgili raporlarda dikkate alınmalıdır (docs/data_quality.md)."
    )
    doc.table(
        ["Hisse", "Zarf", "Durum", "Satır", "Eksik gün", "Eksik hacim günü", "Limit aşımı",
         "Son rapor", "Sızıntı", "Gate"],
        [
            [
                t, q.eid, str(s.get("status")), num(s.get("rows")), num(s.get("missing_days")),
                num(s.get("missing_volume_days")), num(s.get("limit_breaches")),
                str(get(s, "fundamentals.latest_period", "—")),
                str(get(q.envelope, "result.leakage.status")), q.envelope["gate"],
            ]
            for t, q, s in quality
        ],
    )  # fmt: skip

    doc.h(2, "Sınırlamalar")
    doc.text(
        "Haber ve konuşma bağlamı (PDF §16, varyant E) kapsam dışıdır: veri yok, hoca onayı "
        "bekleniyor. Eşik haftaları az olduğunda (LOW_SAMPLE) yenme oranı oynaktır. İhracatçı "
        "varsayımı hissenin gelir yapısıyla doğrulanmamıştır (EXPORTER_ASSUMPTION)."
    )
    summary = {
        "case": CASE,
        "label": label,
        "family": "kur eşiği haftasında XU100'ü yenme",
        "n_significant": n_sig,
    }
    return run, doc, summary
