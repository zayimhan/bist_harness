"""Çevrimdışı veri katmanı.

Dondurulmuş dosyaları okur, belgelenmiş düzeltmeleri uygular ve analiz
tarihinden sonrasına erişimi engeller. Araçlar (tools) ve harness veriye
YALNIZCA bu paket üzerinden ulaşır. Bu paket internete çıkan hiçbir kodu
(bist.pipeline, yfinance, requests) import edemez; kural
tests/test_architecture.py ile denetlenir.
"""

from bist.datastore.guard import LookAheadError, check_as_of
from bist.datastore.prices import (
    clear_cache,
    correction_log,
    load_close_panel,
    load_prices,
    load_raw_prices,
    trading_calendar,
)

__all__ = [
    "LookAheadError",
    "check_as_of",
    "clear_cache",
    "correction_log",
    "load_close_panel",
    "load_prices",
    "load_raw_prices",
    "trading_calendar",
]
