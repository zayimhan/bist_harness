"""1. ADIM (devam): İndirilen fiyat verisinin kalite kontrolü.

Kullanım:
    python -m data_pipeline.check_market_quality

Rapor: data/processed/market_quality_report.csv
Kontroller:
  - eksik işlem günü (XU100 takvimine göre)
  - NaN değer, sıfır hacim
  - OHLC tutarsızlığı (high < low, close bandın dışında)
  - |günlük getiri| > BIST ±%10 marjı  -> bölünme/bedelsiz/veri hatası şüphesi
  - son tarih analiz tarihine eşit mi
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from data_pipeline.market_data import load_prices, trading_calendar  # noqa: E402


def check_ticker(ticker: str, cal: pd.DatetimeIndex) -> dict:
    df = load_prices(ticker)
    issues: list[str] = []
    missing = cal.difference(df.index)
    extra = df.index.difference(cal)
    nan_rows = int(df[["open", "high", "low", "close", "adj_close"]].isna().any(axis=1).sum())
    zero_vol = int((df["volume"] == 0).sum())
    bad_ohlc = int(((df["high"] < df["low"]) |
                    (df["close"] > df["high"] * 1.001) |
                    (df["close"] < df["low"] * 0.999)).sum())
    ret = df["adj_close"].pct_change()
    jumps = ret[ret.abs() > config.BIST_DAILY_LIMIT + 0.005]

    if len(missing):
        issues.append(f"{len(missing)} eksik gün")
    if nan_rows:
        issues.append(f"{nan_rows} NaN satır")
    if zero_vol:
        issues.append(f"{zero_vol} sıfır hacim")
    if bad_ohlc:
        issues.append(f"{bad_ohlc} OHLC tutarsız")
    if len(jumps):
        issues.append("marj üstü hareket: " + ", ".join(
            f"{d:%Y-%m-%d}({r:+.1%})" for d, r in jumps.items()))
    last = df.index.max()
    if last != pd.Timestamp(config.ANALYSIS_DATE):
        issues.append(f"son tarih {last:%Y-%m-%d} != analiz tarihi")

    hard = bool(len(missing) > 20 or bad_ohlc > 0)
    status = "HARD_BLOCK" if hard else ("PASS_WITH_WARNINGS" if issues else "PASS")
    return {
        "ticker": ticker, "status": status, "rows": len(df),
        "first": f"{df.index.min():%Y-%m-%d}", "last": f"{last:%Y-%m-%d}",
        "missing_days": len(missing), "extra_days": len(extra),
        "nan_rows": nan_rows, "zero_volume": zero_vol, "bad_ohlc": bad_ohlc,
        "limit_breaches": len(jumps), "issues": "; ".join(issues),
    }


def main() -> None:
    cal = trading_calendar()
    rows = []
    for t in list(config.UNIVERSE) + list(config.INDICES):
        try:
            rows.append(check_ticker(t, cal))
        except FileNotFoundError as e:
            rows.append({"ticker": t, "status": "HARD_BLOCK", "issues": str(e)})
    rep = pd.DataFrame(rows)
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out = config.PROCESSED_DIR / "market_quality_report.csv"
    rep.to_csv(out, index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 200, "display.max_colwidth", 90)
    print(rep[["ticker", "status", "rows", "missing_days", "limit_breaches", "issues"]].to_string(index=False))
    print(f"\nİşlem günü sayısı (XU100): {len(cal)}  |  Rapor: {out}")


if __name__ == "__main__":
    main()
