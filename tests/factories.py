"""Testlerde kullanılan sentetik veri üreticileri."""

from __future__ import annotations

import numpy as np
import pandas as pd


def make_prices(start: str, end: str, seed: int = 0) -> pd.DataFrame:
    """İş günleri için rastgele yürüyüşlü, tutarlı bir OHLCV tablosu üretir."""
    index = pd.bdate_range(start, end, name="date")
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(index))))
    return pd.DataFrame(
        {
            "open": close,
            "high": close * 1.01,
            "low": close * 0.99,
            "close": close,
            "adj_close": close,
            "volume": 1_000_000.0,
        },
        index=index,
    )
