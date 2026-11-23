from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from bist.analytics import relative as rel

DAYS = pd.bdate_range("2026-01-05", periods=6)


def test_lag_excludes_the_stock_itself():
    returns = pd.DataFrame({"A": [0.10], "B": [0.0], "C": [-0.10]})
    lags = rel.lag_vs_others(returns).iloc[0]
    assert lags["A"] == pytest.approx(0.10 - (-0.05))
    assert lags["B"] == pytest.approx(0.0)
    assert lags["C"] == pytest.approx(-0.10 - 0.05)
    assert rel.group_median(returns).iloc[0] == 0.0


def test_two_member_group_lag_is_difference():
    lags = rel.lag_vs_others(pd.DataFrame({"A": [0.05], "B": [0.02]})).iloc[0]
    assert lags["A"] == pytest.approx(0.03) and lags["B"] == pytest.approx(-0.03)


def test_ranking_and_laggard_break_ties_alphabetically():
    lags = pd.Series({"MGROS": 0.01, "BIMAS": 0.01, "MAVI": -0.02, "XXX": np.nan})
    assert rel.ranking(lags) == ["BIMAS", "MGROS", "MAVI", "XXX"]
    assert rel.laggard(pd.Series({"B": -0.01, "A": -0.01, "C": 0.0})) == "A"
    assert rel.laggard(pd.Series({"A": np.nan})) is None


def test_missing_day_uses_previous_close_and_window_counts_calendar_days():
    closes = {
        "A": pd.Series([100, 101, 102, 103, 104, 105.0], index=DAYS),
        "B": pd.Series([10, 11, 12, 14, 15.0], index=DAYS.delete(3)),  # 4. gün eksik
    }
    aligned = rel.aligned_closes(closes, DAYS)
    assert aligned.loc[DAYS[3], "B"] == 12  # önceki kapanış
    returns = rel.window_returns(aligned, 2)
    assert returns.loc[DAYS[5], "A"] == pytest.approx(105 / 103 - 1)
    assert returns.loc[DAYS[5], "B"] == pytest.approx(15 / 12 - 1)  # t-2 = eksik gün -> 12
    assert np.isnan(returns.iloc[1]["A"])
    assert rel.missing_days(closes, DAYS) == {"A": [], "B": [DAYS[3]]}


def test_history_position():
    history = pd.Series(np.arange(100, dtype=float))
    position = rel.history_position(history, 9.0)
    assert position["percentile"] == pytest.approx(0.10)
    assert position["zscore"] == pytest.approx((9 - 49.5) / history.std())
    short = rel.history_position(history.iloc[:10], 5.0)
    assert short["percentile"] is None and short["n"] == 10
