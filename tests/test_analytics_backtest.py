from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from bist.analytics import backtest as bt

DAYS = pd.bdate_range("2026-01-05", periods=8)


def _frame(values, columns=("A",)):
    return pd.DataFrame(
        np.asarray(values, dtype=float).reshape(len(DAYS), -1), index=DAYS, columns=list(columns)
    )


def test_zone_entries_rearm_after_leaving():
    condition = pd.DataFrame({"A": [False, True, True, False, True, np.nan]})
    assert bt.zone_entries(condition)["A"].tolist() == [False, True, False, False, True, False]


def test_forward_return_timing_open_next_day_close_after_h():
    open_ = _frame([10, 11, 12, 13, 14, 15, 16, 17])
    close = _frame([10.5, 11.5, 12.5, 13.5, 14.5, 15.5, 16.5, 17.5])
    gross = bt.forward_returns(open_, close, 2)["A"]
    assert gross.iloc[0] == pytest.approx(12.5 / 11 - 1)  # giriş t+1 açılış, çıkış t+2 kapanış
    assert np.isnan(gross.iloc[-2])


def test_outcomes_relative_to_peers_and_closing():
    open_ = _frame(np.ones((8, 3)) * 100, ["A", "B", "C"])
    close = open_.copy()
    close.loc[DAYS[2], ["A", "B", "C"]] = [110, 101, 103]  # 2 günlük ufuk: t=0 -> t+2
    signals = pd.DataFrame(
        {
            "date": [DAYS[0], DAYS[6]],
            "symbol": ["A", "A"],
            "direction": [1, 1],
            "signal_value": [-0.06, -0.05],
        }
    )
    peers = {"A": ["B", "C"]}
    table = bt.attach_outcomes(signals, open_, close, peers, [2])
    assert table.loc[0, "abs_2"] == pytest.approx(0.10)
    assert table.loc[0, "rel_2"] == pytest.approx(0.10 - 0.02)  # B,C medyanı %2
    assert not table.loc[1, "complete_2"] and np.isnan(table.loc[1, "rel_2"])
    stats = bt.study_stats(table, 2, "relative")
    assert stats["n"] == 1 and stats["hits"] == 1 and stats["n_incomplete"] == 1
    assert stats["closed"] == 1  # göreli %8 >= |lag| %6
    assert stats["mean_closed_share"] == pytest.approx(0.08 / 0.06)
    assert bt.overlapping_count(table, 10) == 1


def test_risk_free_is_point_in_time_step():
    rates = pd.Series([40.0, 50.0], index=pd.to_datetime(["2026-01-01", "2026-01-07"]))
    rf = bt.daily_risk_free(rates, DAYS)
    assert rf.loc["2026-01-06"] == pytest.approx(1.4 ** (1 / 252) - 1)
    assert rf.loc["2026-01-07"] == pytest.approx(1.5 ** (1 / 252) - 1)


def test_portfolio_simulation_costs_cash_and_skipped_signals():
    open_ = _frame([100, 100, 100, 100, 100, 100, 100, 100])
    close = _frame([100, 110, 121, 100, 100, 100, 100, 100])
    rf = pd.Series(0.001, index=DAYS)
    signals = pd.DataFrame({"date": [DAYS[0], DAYS[1], DAYS[5]], "symbol": ["A"] * 3})
    result = bt.simulate_portfolio(signals, open_, close, rf, DAYS, ["A"], hold=2, cost=0.01)
    daily = result["daily"]
    assert daily.iloc[0] == pytest.approx(0.001)  # sinyal günü nakit
    assert daily.iloc[1] == pytest.approx(0.99 * 110 / 100 - 1)  # giriş: açılış -> kapanış
    assert daily.iloc[2] == pytest.approx(121 / 110 * 0.99 - 1)  # çıkış günü maliyet
    assert result["skipped_signals"] == 1  # DAYS[1] sinyali pozisyon açıkken
    trades = result["trades"]
    assert len(trades) == 2 and trades.loc[0, "net_return"] == pytest.approx(0.99 * 1.21 * 0.99 - 1)
    assert bool(trades.loc[1, "complete"])  # t=5 sinyali: giriş 6, çıkış 7 (son gün)
    assert result["exposure"].sum() == 4  # iki işlem x 2 gün
    short = bt.simulate_portfolio(signals.iloc[[2]], open_, close, rf, DAYS[:7], ["A"], 2, 0.01)
    assert not bool(short["trades"].loc[0, "complete"])  # dönem sonunda açık kaldı
    total = result["position_part"] + result["cash_part"]
    pd.testing.assert_series_equal(total, daily, check_names=False)


def test_buy_and_hold_and_performance():
    open_ = _frame([100] * 8)
    close = _frame([100, 105, 95, 100, 110, 99, 100, 120])
    series = bt.buy_and_hold(open_, close, DAYS, ["A"], cost=0.0)
    assert (1 + series).prod() - 1 == pytest.approx(0.20)
    perf = bt.performance(series, pd.Series(0.0, index=DAYS))
    assert perf["cumulative"] == pytest.approx(0.20)
    assert perf["max_drawdown"] == pytest.approx(99 / 110 - 1)
    assert perf["annual"] == pytest.approx(1.2 ** (252 / 8) - 1)
    assert perf["sharpe"] == pytest.approx(series.mean() / series.std() * np.sqrt(252))


def test_median_closed_share_and_false_positive_rate():
    table = pd.DataFrame(
        {
            "complete_5": [True] * 4,
            "rel_5": [0.06, 0.03, -0.02, 0.0],
            "abs_5": [0.05, 0.02, -0.03, 0.01],
            "signal_value": [-0.06, -0.06, -0.04, -0.05],
            "direction": [1] * 4,
        }
    )
    stats = bt.study_stats(table, 5, "relative")
    # Kapanan pay: 1, 0,5, -0,5, 0 -> medyan 0,25; FP = göreli getiri <= 0 olanlar (2/4).
    assert stats["median_closed_share"] == pytest.approx(0.25)
    assert stats["false_positive_rate"] == pytest.approx(0.5) == 1 - stats["hit_rate"]
    directional = bt.study_stats(table, 5, "directional")
    assert directional["median_closed_share"] is None
    assert directional["false_positive_rate"] == pytest.approx(0.25)  # yalnız -%3 yanlış yönde


def test_walk_forward_folds_built_from_the_end():
    days = pd.bdate_range("2024-01-01", periods=300)
    folds = bt.walk_forward_folds(days, length=126)
    assert [len(days[(days >= a) & (days <= b)]) for a, b, _ in folds] == [48, 126, 126]
    assert [partial for *_, partial in folds] == [True, False, False]
    assert folds[-1][1] == days[-1]  # en yeni dilim son günde biter, tam uzunlukta
    assert folds[0][0] == days[0] and all(folds[i][1] < folds[i + 1][0] for i in range(2))
    exact = bt.walk_forward_folds(days[:252], length=126)
    assert [partial for *_, partial in exact] == [False, False]
