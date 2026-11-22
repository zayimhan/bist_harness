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


def _write_actions(rows: dict[str, tuple[float, float]]) -> None:
    frame = pd.DataFrame.from_dict(rows, orient="index", columns=["dividend", "split"])
    frame.index = pd.to_datetime(frame.index)
    frame.to_parquet(config.ACTIONS_DIR / "THYAO.parquet")


@pytest.fixture
def yahoo_adjusted_after_analysis(price_dir):
    """Yahoo'nun analiz tarihinden sonraki 1'e 2 bölünmeyi ve temettüyü geçmişe uyguladığı seri."""
    frame = make_prices("2026-08-01", config.ANALYSIS_DATE)
    true_close = frame["close"].copy()
    frame[["open", "high", "low", "close", "adj_close"]] /= 2  # sonradan gelen bölünme
    frame["adj_close"] *= 0.98  # sonradan gelen temettü
    frame.to_parquet(price_dir / "THYAO.parquet")
    _write_actions({"2026-10-01": (0.0, 2.0), "2026-10-15": (1.5, 0.0)})
    return true_close


def test_post_analysis_split_and_dividend_are_undone(yahoo_adjusted_after_analysis):
    frame = load_prices("THYAO")
    pd.testing.assert_series_equal(
        frame["close"], yahoo_adjusted_after_analysis, check_names=False, check_freq=False
    )
    assert frame["adj_close"].iloc[-1] == pytest.approx(frame["close"].iloc[-1])
    fixes = correction_log("THYAO")
    assert fixes.post_analysis_split_factor == 2.0
    assert fixes.adj_rebase_factor == pytest.approx(1 / 0.98)


def test_missing_actions_file_is_reported(frozen_prices):
    assert correction_log("THYAO").actions_available is False
