"""Dondurulmuş fiyat verisini okuyan tek giriş noktası.

Bütün araçlar (indikatörler, sektör sıralaması, backtest...) fiyatı
SADECE buradan alır. Böylece look-ahead koruması tek yerde uygulanır.
"""
from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402

PRICE_DIR = config.RAW_DIR / "prices"


class LookAheadError(ValueError):
    """Analiz tarihinden sonrasına ait veri istendi."""


@lru_cache(maxsize=64)
def _load_full(ticker: str) -> pd.DataFrame:
    path = PRICE_DIR / f"{ticker}.parquet"
    if not path.exists():
        raise FileNotFoundError(
            f"{ticker} verisi yok ({path}). Önce: python -m data_pipeline.fetch_market")
    df = pd.read_parquet(path)
    df.index = pd.to_datetime(df.index)
    return df.loc[: config.ANALYSIS_DATE]


def load_prices(ticker: str, start: str | None = None, end: str | None = None,
                strict: bool = True) -> pd.DataFrame:
    """[start, end] aralığında OHLCV döndürür (her iki uç dahil).

    strict=True iken end > ANALYSIS_DATE ise LookAheadError fırlatır;
    False ise sessizce ANALYSIS_DATE'e kırpar.
    """
    ticker = ticker.upper().replace(".IS", "")
    if ticker not in config.UNIVERSE and ticker not in config.INDICES:
        raise KeyError(f"{ticker} çalışma evreninde değil")
    start = start or config.DATA_START
    end = end or config.ANALYSIS_DATE
    if pd.Timestamp(end) > pd.Timestamp(config.ANALYSIS_DATE):
        if strict:
            raise LookAheadError(f"end={end} > analiz tarihi {config.ANALYSIS_DATE}")
        end = config.ANALYSIS_DATE
    return _load_full(ticker).loc[start:end].copy()


def load_close_panel(tickers: list[str], start: str | None = None, end: str | None = None,
                     price_col: str = "adj_close") -> pd.DataFrame:
    """Birden çok hissenin kapanışlarını tek tabloda (tarih x ticker) verir."""
    return pd.DataFrame({t: load_prices(t, start, end)[price_col] for t in tickers})


def trading_calendar() -> pd.DatetimeIndex:
    """İşlem günleri takvimi = XU100'ün işlem gördüğü günler."""
    return load_prices("XU100").index
