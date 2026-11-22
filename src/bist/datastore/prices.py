"""Dondurulmuş günlük fiyat verisini okur (OHLCV)."""

from __future__ import annotations

from functools import lru_cache

import pandas as pd

from bist import config
from bist.datastore.guard import check_as_of

PRICE_COLUMNS = ("open", "high", "low", "close", "adj_close", "volume")


def _normalize_symbol(symbol: str) -> str:
    symbol = symbol.upper().removesuffix(".IS")
    if symbol not in config.UNIVERSE and symbol not in config.INDICES:
        raise KeyError(f"{symbol} çalışma evreninde değil")
    return symbol


@lru_cache(maxsize=64)
def _read_frozen(symbol: str) -> pd.DataFrame:
    path = config.PRICE_DIR / f"{symbol}.parquet"
    if not path.exists():
        raise FileNotFoundError(
            f"{symbol} fiyat verisi yok: {path}. Önce: python -m bist.pipeline.prices"
        )
    frame = pd.read_parquet(path)
    frame.index = pd.to_datetime(frame.index)
    return frame.loc[: config.ANALYSIS_DATE]


def load_prices(symbol: str, start: str | None = None, end: str | None = None) -> pd.DataFrame:
    """[start, end] aralığındaki (iki uç dahil) günlük OHLCV tablosu.

    Args:
        symbol: Hisse veya endeks kısa adı (ör. "THYAO", "XU100").
        start: Başlangıç tarihi; verilmezse config.DATA_START.
        end: Bitiş tarihi; verilmezse config.ANALYSIS_DATE.

    Raises:
        KeyError: Sembol evrende değilse.
        LookAheadError: end analiz tarihinden sonraysa.
    """
    symbol = _normalize_symbol(symbol)
    start_ts = pd.Timestamp(start or config.DATA_START)
    end_ts = check_as_of(end or config.ANALYSIS_DATE)
    return _read_frozen(symbol).loc[start_ts:end_ts].copy()


def load_close_panel(
    symbols: list[str],
    start: str | None = None,
    end: str | None = None,
    column: str = "adj_close",
) -> pd.DataFrame:
    """Birden çok sembolün tek bir fiyat kolonunu tarih x sembol tablosu olarak verir."""
    return pd.DataFrame({s: load_prices(s, start, end)[column] for s in symbols})


def trading_calendar() -> pd.DatetimeIndex:
    """İşlem günleri takvimi: XU100'ün işlem gördüğü günler."""
    return load_prices("XU100").index


def clear_cache() -> None:
    """Okuma önbelleğini temizler (veri yeniden indirildiğinde veya testlerde)."""
    _read_frozen.cache_clear()
