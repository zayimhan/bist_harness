"""Dondurulmuş fiyat verisinin kalite raporu.

Kullanım:
    python -m bist.pipeline.quality

Çıktı: data/processed/price_quality_report.csv

Kontroller (sembol başına):
    - Eksik işlem günü (XU100 takvimine göre)
    - NaN değer, sıfır hacim, OHLC tutarsızlığı
    - |günlük getiri| > BIST ±%10 marjı (bölünme/bedelsiz/veri hatası şüphesi)
    - Son tarihin analiz tarihine eşitliği
"""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass

import pandas as pd

from bist import config
from bist.datastore import load_prices, trading_calendar

log = logging.getLogger(__name__)

# Bu kadar eksik günden fazlası veriyi kullanılamaz kılar.
MAX_MISSING_DAYS = 20
# Marj kontrolünde yuvarlama payı.
LIMIT_TOLERANCE = 0.005


@dataclass(frozen=True)
class PriceQuality:
    symbol: str
    status: str
    rows: int
    first_date: str
    last_date: str
    missing_days: int
    nan_rows: int
    zero_volume_days: int
    bad_ohlc_rows: int
    limit_breaches: int
    issues: str


def assess(symbol: str, calendar: pd.DatetimeIndex) -> PriceQuality:
    """Tek sembolün fiyat serisini denetler."""
    frame = load_prices(symbol)
    issues: list[str] = []

    missing = calendar.difference(frame.index)
    nan_rows = int(frame[["open", "high", "low", "close", "adj_close"]].isna().any(axis=1).sum())
    zero_volume = int((frame["volume"] == 0).sum())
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
        issues.append(f"{len(missing)} eksik gün")
    if nan_rows:
        issues.append(f"{nan_rows} NaN satır")
    if zero_volume:
        issues.append(f"{zero_volume} sıfır hacimli gün")
    if bad_ohlc:
        issues.append(f"{bad_ohlc} tutarsız OHLC satırı")
    if len(breaches):
        moves = ", ".join(f"{d:%Y-%m-%d} ({r:+.1%})" for d, r in breaches.items())
        issues.append(f"marj üstü hareket: {moves}")
    if last != pd.Timestamp(config.ANALYSIS_DATE):
        issues.append(f"son tarih {last:%Y-%m-%d}, analiz tarihi değil")

    if len(missing) > MAX_MISSING_DAYS or bad_ohlc:
        status = "HARD_BLOCK"
    elif issues:
        status = "PASS_WITH_WARNINGS"
    else:
        status = "PASS"

    return PriceQuality(
        symbol=symbol,
        status=status,
        rows=len(frame),
        first_date=f"{frame.index.min():%Y-%m-%d}",
        last_date=f"{last:%Y-%m-%d}",
        missing_days=len(missing),
        nan_rows=nan_rows,
        zero_volume_days=zero_volume,
        bad_ohlc_rows=bad_ohlc,
        limit_breaches=len(breaches),
        issues="; ".join(issues),
    )


def build_report() -> pd.DataFrame:
    calendar = trading_calendar()
    return pd.DataFrame([asdict(assess(s, calendar)) for s in config.all_symbols()])


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    report = build_report()
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out = config.PROCESSED_DIR / "price_quality_report.csv"
    report.to_csv(out, index=False, encoding="utf-8-sig")
    with pd.option_context("display.width", 200, "display.max_colwidth", 80):
        print(
            report[
                ["symbol", "status", "rows", "missing_days", "limit_breaches", "issues"]
            ].to_string(index=False)
        )
    log.info("Rapor: %s", out)


if __name__ == "__main__":
    main()
