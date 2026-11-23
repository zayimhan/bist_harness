"""Çevrimdışı veri katmanı.

Dondurulmuş dosyaları okur, belgelenmiş düzeltmeleri uygular ve analiz
tarihinden sonrasına erişimi engeller. Araçlar (tools) ve harness veriye
YALNIZCA bu paket üzerinden ulaşır. Bu paket internete çıkan hiçbir kodu
(bist.pipeline, yfinance, requests) import edemez; kural
tests/test_architecture.py ile denetlenir.
"""

from bist.datastore import fundamentals, macro, prices, sources
from bist.datastore.fundamentals import fundamental_metrics
from bist.datastore.guard import LookAheadError, check_as_of
from bist.datastore.macro import (
    cpi_index,
    cpi_inflation,
    fed_target_range,
    load_macro_series,
    policy_rate_decisions,
)
from bist.datastore.prices import (
    correction_log,
    load_close_panel,
    load_prices,
    load_raw_prices,
    trading_calendar,
)


def clear_cache() -> None:
    """Tüm okuma önbelleklerini temizler (veri yeniden indirildiğinde veya testlerde)."""
    prices.clear_cache()
    macro.clear_cache()
    fundamentals.clear_cache()
    sources.clear_cache()


__all__ = [
    "LookAheadError",
    "check_as_of",
    "clear_cache",
    "correction_log",
    "cpi_index",
    "cpi_inflation",
    "fed_target_range",
    "fundamental_metrics",
    "load_close_panel",
    "load_macro_series",
    "load_prices",
    "load_raw_prices",
    "policy_rate_decisions",
    "trading_calendar",
]
