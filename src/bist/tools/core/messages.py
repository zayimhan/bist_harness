"""Uyarı ve hata kodlarının İngilizce metinleri (docs/harness_design.md §11, `message_tr` kararı c).

Tam zarf her uyarıda iki dili taşır (`message_tr`, `message_en`); model görünümü yalnız sorunun
dilindekini gösterir. Çağrı yeri ayrıntılı İngilizce metin vermezse kodun genel metni kullanılır;
tabloda olmayan kod KeyError verir (tests/test_tools_messages.py kaynaktaki tüm kodları dener).
"""

from __future__ import annotations

import re

WARNING_EN = {
    # Araç ve parametre hataları
    "INVALID_PARAMS": "Invalid parameter; fix the arguments as described and call again.",
    "UNKNOWN_TOOL": "Unknown tool.",
    "UNKNOWN_SYMBOL": "Symbol is not in the universe.",
    "WRONG_SYMBOL_TYPE": "Wrong symbol type for this tool (stock vs. index).",
    "INVALID_RANGE": "Invalid date range (start after end or after the analysis date).",
    "INSUFFICIENT_DATA": "Not enough data in the requested window.",
    "LOOK_AHEAD": "Data after the analysis date cannot be requested.",
    "NO_PEER_GROUP": "The stock has no peer group; no sector-relative analysis.",
    "NO_UNIVERSE_MEMBER": "The selection has no universe stock; signals are generated only for "
    "universe stocks.",
    # Pencere ve evren
    "END_CLIPPED": "Data after the analysis date is not used; the window was cut at the "
    "analysis date.",
    "PEER_ONLY_STOCK": "Basket stock outside the analysis universe; used only for sector "
    "comparison.",
    "PEER_ONLY_IN_GROUP": "The group contains basket stocks used only for the group median.",
    "PEER_GROUP_SMALL": "The peer group is small; the median rests on few stocks and is weak "
    "evidence.",
    "SHORT_HISTORY": "Too few historical lag observations; percentile and z-score not computed.",
    "RETURN_BASIS_MISMATCH": "Stock returns include dividends, index returns are price returns "
    "(dividends excluded).",
    # Veri kalitesi
    "MISSING_DAYS": "Some trading-calendar days are missing in the series (previous close used).",
    "VOLUME_UNRELIABLE": "Volume data is unreliable; volume-based measures are not computed.",
    "VOLUME_MISSING_DAYS": "Volume is missing on some days; volume averages exclude them.",
    "CORPORATE_ACTION_ADJUSTED": "Prices before a corporate action were adjusted.",
    "PLACEHOLDER_ROWS_DROPPED": "Placeholder rows without trading data were dropped.",
    "POST_ANALYSIS_SPLIT_REVERSED": "The effect of a split after the analysis date was reversed.",
    "ADJ_REBASED": "adj_close was rebased to remove a dividend after the analysis date.",
    "NO_VISIBLE_REPORT": "No financial statement disclosed as of the analysis date; no "
    "fundamental analysis.",
    "MACRO_STALE": "The latest known observation of a macro series is old.",
    "PERIOD_NOT_YET_REPORTED": "Some periods had ended but were not yet reported as of the "
    "analysis date; they are not used.",
    # Temel veriler
    "IAS29_UNCERTAIN": "IAS 29 status is uncertain; TTM metrics are not computed.",
    "IAS29_NOMINAL": "Values are nominal TRY (no IAS 29); growth includes inflation.",
    "HOLDING_EBITDA_LIMITED": "Holding template: consolidated EBITDA mixes sectors; do not "
    "compare with sector companies.",
    "Q4_APPROX": "Q4 values computed as annual minus 9-month (approximate).",
    "NET_CASH": "Negative net debt is a net cash position, not low leverage.",
    "EBITDA_NON_POSITIVE": "Net debt/EBITDA not computed where TTM EBITDA ≤ 0.",
    "LEASES_NOT_REPORTED": "Lease liabilities are not reported separately; net debt includes "
    "leases.",
    "IMPROVEMENT_UNDEFINED": "Improvement could not be computed for some periods; they are "
    "excluded from the comparison.",
    # İstatistik
    "LOW_SAMPLE": "Small sample; the comparison and p-value are not reliable.",
    "INCOMPLETE_TRADES": "Some signals/trades did not complete their horizon by the analysis "
    "date; they are excluded from the statistics.",
    "INCOMPLETE_FORWARD": "Forward returns of the latest events are not complete yet; they are "
    "excluded from the statistics.",
    "OVERLAPPING_SIGNALS": "Some signals overlap earlier ones in the same stock; observations "
    "are not independent.",
    "FEW_SIGNALS_HIGH_RETURN": "High return from few trades; treat with caution.",
    "BELOW_MONEY_MARKET": "The strategy stayed below the policy-rate (money market) return.",
    "NOT_APPLICABLE_SHORT": "Downside event: the long-only portfolio section was not applied.",
    "WALK_FORWARD_SHORT": "The window is too short for walk-forward folds.",
    "COST_ERASES_EDGE": "After round-trip costs the sign of the mean return changes.",
    "PARTIAL_WEEKS_EXCLUDED": "Weeks without 5 trading days were excluded.",
    "NO_EVENTS": "No events of this type in the window.",
    "CORRELATION_NOT_CAUSATION": "Correlation is not causation.",
    "EXPORTER_ASSUMPTION": "The exporter view is an assumption; the tool does not verify "
    "revenue currency.",
    # İndikatör ve seviyeler
    "WARMUP_INSUFFICIENT": "Some indicators have no value at the window start (warm-up from "
    "the data start).",
    "INDICATOR_UNAVAILABLE": "Some indicators could not be computed on the end date.",
    "WINDOW_TRUNCATED": "The window was shortened by the data start.",
}


def english(code: str, message_en: str | None = None) -> str:
    """Çağrı yerinin İngilizce metni, yoksa kodun genel metni (eksik kod KeyError)."""
    return message_en if message_en is not None else WARNING_EN[code]


# Sonuç alanlarındaki sabit Türkçe metinlerin İngilizcesi (model görünümünde görünen biçimleriyle:
# kısaltılmış ilk cümle). Tam zarf Türkçe kalır; çeviri yalnız İngilizce model görünümündedir.
DAYS_EN = {"Pzt": "Mon", "Sal": "Tue", "Çar": "Wed", "Per": "Thu", "Cum": "Fri"}
RESULT_EN = {
    "milyar TL (_bn_try), yüzde (_pct)": "billion TRY (_bn_try), percent (_pct)",
    "FAVÖK marjı: 1Ç çeyreklik, 2Ç–3Ç yıl başından kümülatif, 4Ç yıllık, "
    "ebitda_margin_prev_year aynı raporun önceki yılı.": (
        "EBITDA margin: Q1 quarterly, Q2–Q3 year-to-date cumulative, Q4 annual; "
        "ebitda_margin_prev_year is the prior-year column of the same report."
    ),
    "Geçen yılın aynı dönemi": "Same period of the previous year",
    "Geçen yılın aynı dönem raporundaki oran; düşüş iyileşmedir.": (
        "Ratio in the previous year's same-period report; a decrease is an improvement."
    ),
    "Yıllık büyüme > 0: 1-3Ç çeyrek (aynı rapor)": (
        "Annual growth > 0: Q1-Q3 quarterly (same report)"
    ),
    "Olay çalışmasıdır, nedensellik değildir.": "This is an event study, not causation.",
    "Korelasyon ve koşullu oranlar nedensellik değildir.": (
        "Correlation and conditional rates are not causation."
    ),
    "Grup benchmark'ı XU100; sektör karşılaştırması grup medyanıdır.": (
        "Group benchmark is XU100; the sector comparison is the group median."
    ),
    "Tek hipotez test edildi.": "A single hypothesis was tested.",
    "5 hafta günü ayrı ayrı test edildi; Holm düzeltmeli p-değerleri (welch_p_holm) raporlandı.": (
        "The 5 weekdays were tested separately; Holm-adjusted p-values (welch_p_holm) reported."
    ),
    "5 hafta günü ayrı ayrı test edildi.": "The 5 weekdays were tested separately.",
}
RESULT_EN_PATTERNS = [
    (
        re.compile(r"(\d+) ufuk test edildi; Holm düzeltmeli p-değerleri raporlandı\."),
        lambda m: f"{m[1]} horizons were tested; Holm-adjusted p-values reported.",
    ),
]
TURKISH = re.compile(r"[çğıöşüÇĞİÖŞÜ]")


def _text_en(text: str) -> str:
    if text in DAYS_EN:
        return DAYS_EN[text]
    if text in RESULT_EN:
        return RESULT_EN[text]
    for pattern, render in RESULT_EN_PATTERNS:
        m = pattern.fullmatch(text)
        if m:
            return render(m)
    return text


def localize(value, lang: str):
    """İngilizce görünümde sabit Türkçe sonuç metinleri ve gün adları (anahtarlar dahil)."""
    if lang != "en":
        return value
    if isinstance(value, dict):
        return {DAYS_EN.get(k, k): localize(v, lang) for k, v in value.items()}
    if isinstance(value, list):
        return [localize(v, lang) for v in value]
    if isinstance(value, str):
        return _text_en(value)
    return value
