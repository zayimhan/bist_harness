"""Veri kalite kuralları (Faz 1): fiyat kalitesi ve makro tazelik, as_of'a göre.

Kurallar tek yerdedir: kalite raporu (bist.pipeline.quality, bist.pipeline.checks) ve
check_data_quality aracı aynı fonksiyonları çağırır. Bu modül yalnız datastore okur.

Fiyat durum kuralları:
    HARD_BLOCK         > MAX_MISSING_DAYS eksik gün veya tutarsız OHLC
    INVESTIGATE        düzeltme sonrası hâlâ marj üstü hareket var
    PASS_WITH_WARNINGS diğer uyarılar
    PASS               sorun yok
Makro tazelik: günlük seride bilinen son gözlem as_of'tan STALE_DAILY_DAYS günden, aylık
seride (TÜFE zinciri) STALE_MONTHS aydan eskiyse "stale".
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from bist import config
from bist.datastore.guard import check_as_of
from bist.datastore.macro import cpi_index, load_macro_series
from bist.datastore.prices import correction_log, load_prices

STALE_DAILY_DAYS = 7  # Bilinen son günlük gözlem bundan eskiyse uyarı.
STALE_MONTHS = 2  # Aylık seride bilinen son ay bundan eskiyse uyarı.

MAX_MISSING_DAYS = 20  # Bunun üstü veriyi kullanılamaz kılar.
LIMIT_TOLERANCE = 0.005  # Marj kontrolünde yuvarlama payı.
MAX_LISTED_DATES = 5  # Raporda tek tek yazılacak en fazla tarih.
REBASE_REPORT_THRESHOLD = 1e-6  # Bundan küçük yeniden bazlama raporlanmaz.


@dataclass(frozen=True)
class PriceQuality:
    symbol: str
    status: str
    rows: int
    first_date: str
    last_date: str
    missing_days: int
    extra_days: int
    missing_volume_days: int
    bad_ohlc_rows: int
    limit_breaches: int
    issues: str
    corrections: str


def _format_dates(dates: pd.DatetimeIndex) -> str:
    shown = ", ".join(f"{d:%Y-%m-%d}" for d in dates[:MAX_LISTED_DATES])
    return shown + (" ..." if len(dates) > MAX_LISTED_DATES else "")


def assess_prices(
    symbol: str, calendar: pd.DatetimeIndex, as_of: str | None = None
) -> PriceQuality:
    """Tek sembolün temizlenmiş fiyat serisini as_of'a kadar denetler (Faz 1 kuralları).

    calendar as_of'ta kesilir. Son gözlem as_of olmalıdır.
    """
    as_of_ts = check_as_of(as_of or config.ANALYSIS_DATE)
    calendar = calendar[calendar <= as_of_ts]
    frame = load_prices(symbol, end=as_of_ts.strftime("%Y-%m-%d"))
    fixes = correction_log(symbol)
    issues: list[str] = []

    missing = calendar.difference(frame.index)
    extra = frame.index.difference(calendar)
    missing_volume = int(frame["volume"].isna().sum())
    bad_ohlc = int(
        (
            (frame["high"] < frame["low"])
            | (frame["close"] > frame["high"] * 1.001)
            | (frame["close"] < frame["low"] * 0.999)
        ).sum()
    )
    returns = frame["adj_close"].pct_change()
    breaches = returns[returns.abs() > config.BIST_DAILY_LIMIT + LIMIT_TOLERANCE]
    last = frame.index.max()

    if len(missing):
        issues.append(f"eksik gün: {_format_dates(missing)}")
    if len(extra):
        issues.append(f"takvim dışı gün: {_format_dates(extra)}")
    if missing_volume > config.VOLUME_UNRELIABLE_DAYS:
        issues.append(f"hacim güvenilmez ({missing_volume} gün eksik)")
    elif missing_volume:
        issues.append(f"{missing_volume} gün hacim eksik")
    if bad_ohlc:
        issues.append(f"{bad_ohlc} tutarsız OHLC satırı")
    if len(breaches):
        moves = ", ".join(f"{d:%Y-%m-%d} ({r:+.1%})" for d, r in breaches.items())
        issues.append(f"marj üstü hareket: {moves}")
    if last != as_of_ts:
        issues.append(f"son tarih {last:%Y-%m-%d}, as_of ({as_of_ts:%Y-%m-%d}) değil")
    if symbol not in config.INDICES and not fixes.actions_available:
        issues.append("temettü/bölünme listesi yok: python -m bist.pipeline.actions")

    corrections = list(fixes.corporate_actions)
    if fixes.post_analysis_split_factor != 1.0:
        corrections.append(
            f"analiz sonrası bölünme geri alındı (x{fixes.post_analysis_split_factor:g})"
        )
    if abs(fixes.adj_rebase_factor - 1) > REBASE_REPORT_THRESHOLD:
        corrections.append(f"adj_close yeniden bazlandı (x{fixes.adj_rebase_factor:.4f})")
    if fixes.placeholder_rows_dropped:
        dropped = pd.DatetimeIndex(fixes.placeholder_rows_dropped)
        corrections.append(f"yer tutucu satır atıldı: {_format_dates(dropped)}")

    if len(missing) > MAX_MISSING_DAYS or bad_ohlc:
        status = config.Gate.HARD_BLOCK
    elif len(breaches):
        status = config.Gate.INVESTIGATE
    elif issues:
        status = config.Gate.PASS_WITH_WARNINGS
    else:
        status = config.Gate.PASS

    return PriceQuality(
        symbol=symbol,
        status=str(status),
        rows=len(frame),
        first_date=f"{frame.index.min():%Y-%m-%d}",
        last_date=f"{last:%Y-%m-%d}",
        missing_days=len(missing),
        extra_days=len(extra),
        missing_volume_days=missing_volume,
        bad_ohlc_rows=bad_ohlc,
        limit_breaches=len(breaches),
        issues="; ".join(issues),
        corrections="; ".join(corrections),
    )


def macro_freshness(name: str, as_of: str | None = None) -> dict:
    """Makro serinin as_of'ta bilinen son gözlemi ve tazeliği (stale)."""
    as_of_ts = check_as_of(as_of or config.ANALYSIS_DATE)
    iso = as_of_ts.strftime("%Y-%m-%d")
    known = load_macro_series(name, iso)
    last_known = known.index.max()
    if config.MACRO_SERIES[name].publication is config.Publication.MONTHLY_CPI:
        # TÜFE iki baz yılıyla zincirlenir (eski seri 2025 sonunda biter): zincire bakılır.
        last_cpi = cpi_index(iso).index.max()
        stale = (as_of_ts.to_period("M") - last_cpi.to_period("M")).n > STALE_MONTHS
    else:
        stale = (as_of_ts - last_known).days > STALE_DAILY_DAYS
    return {
        "last_known": last_known,
        "available_from": known["available_from"].max(),
        "rows_known": len(known),
        "stale": bool(stale),
    }
