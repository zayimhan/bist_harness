"""Look-ahead koruması: analiz tarihinden sonrasına ait veri istenemez."""

from __future__ import annotations

import pandas as pd

from bist import config


class LookAheadError(ValueError):
    """Analiz tarihinden (config.ANALYSIS_DATE) sonraki bir tarih istendi."""


def check_as_of(date: str | pd.Timestamp) -> pd.Timestamp:
    """Tarihi doğrular ve Timestamp olarak döndürür.

    Raises:
        LookAheadError: Tarih analiz tarihinden sonraysa.
    """
    ts = pd.Timestamp(date)
    if ts > pd.Timestamp(config.ANALYSIS_DATE):
        raise LookAheadError(f"{ts.date()} analiz tarihinden ({config.ANALYSIS_DATE}) sonra")
    return ts
