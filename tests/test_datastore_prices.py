from __future__ import annotations

import pandas as pd
import pytest

from bist import config
from bist.datastore import LookAheadError, load_close_panel, load_prices, trading_calendar


def test_data_never_extends_past_analysis_date(frozen_prices):
    frame = load_prices("THYAO")
    assert frame.index.max() <= pd.Timestamp(config.ANALYSIS_DATE)


def test_requesting_future_end_date_raises(frozen_prices):
    with pytest.raises(LookAheadError):
        load_prices("THYAO", end="2026-09-11")


def test_range_is_inclusive_and_accepts_yahoo_suffix(frozen_prices):
    frame = load_prices("thyao.IS", start="2024-01-02", end="2024-01-05")
    assert list(frame.index.strftime("%Y-%m-%d")) == [
        "2024-01-02",
        "2024-01-03",
        "2024-01-04",
        "2024-01-05",
    ]


def test_unknown_symbol_is_rejected(frozen_prices):
    with pytest.raises(KeyError):
        load_prices("AAPL")


def test_missing_file_gives_actionable_error(price_dir):
    with pytest.raises(FileNotFoundError, match="bist.pipeline.prices"):
        load_prices("THYAO")


def test_close_panel_and_calendar(frozen_prices):
    panel = load_close_panel(["THYAO", "XU100"], end="2024-03-29")
    assert list(panel.columns) == ["THYAO", "XU100"]
    assert panel.index.equals(trading_calendar()[: len(panel)])
