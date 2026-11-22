from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from bist import config
from bist.datastore import correction_log, load_prices, load_raw_prices
from tests.factories import make_prices


@pytest.fixture
def messy_prices(price_dir):
    """Yahoo'da gördüğümüz üç sorunu içeren sentetik THYAO serisi."""
    frame = make_prices("2024-01-01", "2024-03-29")
    # 1) Yer tutucu satır: hacim 0, OHLC önceki kapanışa eşit
    frame.loc["2024-01-10", ["open", "high", "low", "close", "adj_close"]] = 100.0
    frame.loc["2024-01-10", "volume"] = 0
    # 2) Gerçek fiyatlı ama hacmi 0 yazılmış gün
    frame.loc["2024-01-11", "volume"] = 0
    # 3) Düzeltilmemiş 1'e 11 bölünme: 2024-02-01 öncesi 11 kat yüksek
    before = frame.index < "2024-02-01"
    frame.loc[before, ["open", "high", "low", "close", "adj_close"]] *= 11
    frame.loc[before, "volume"] /= 11
    frame.to_parquet(price_dir / "THYAO.parquet")

    (config.REFERENCE_DIR / "corporate_actions.csv").write_text(
        "symbol,apply_before,ratio,event,official_date,note,source\n"
        "THYAO,2024-02-01,11,test bölünmesi,2024-02-05,,\n",
        encoding="utf-8",
    )
    return frame


def test_placeholder_rows_are_dropped(messy_prices):
    assert pd.Timestamp("2024-01-10") in load_raw_prices("THYAO").index
    assert pd.Timestamp("2024-01-10") not in load_prices("THYAO").index


def test_zero_volume_becomes_missing(messy_prices):
    assert np.isnan(load_prices("THYAO").loc["2024-01-11", "volume"])


def test_corporate_action_removes_the_jump(messy_prices):
    returns = load_prices("THYAO")["adj_close"].pct_change().abs()
    assert returns.max() < config.BIST_DAILY_LIMIT
    raw_returns = load_raw_prices("THYAO")["adj_close"].pct_change().abs()
    assert raw_returns.max() > 0.8


def test_correction_log_reports_what_was_done(messy_prices):
    fixes = correction_log("THYAO")
    assert fixes.placeholder_rows_dropped == [pd.Timestamp("2024-01-10")]
    assert fixes.volume_set_missing == 1
    assert len(fixes.corporate_actions) == 1
