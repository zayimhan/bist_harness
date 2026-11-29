from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from bist.analytics import calendar_patterns as cp

CALENDAR = pd.bdate_range("2025-01-06", "2025-12-26")  # Pzt ile başlar, Cum ile biter


def _returns(seed=0, monday=0.0):
    rng = np.random.default_rng(seed)
    values = rng.normal(0, 0.01, len(CALENDAR))
    values[CALENDAR.day_of_week == 0] += monday
    return pd.Series(values, index=CALENDAR)


def test_daily_returns_missing_day_is_nan():
    close = pd.Series([100.0, 101, 103, 104], index=CALENDAR[[0, 1, 3, 4]])
    returns = cp.daily_returns(close, CALENDAR[:5])
    assert returns.iloc[1] == pytest.approx(0.01)
    assert np.isnan(returns.iloc[2]) and np.isnan(returns.iloc[3])  # eksik gün ve ertesi
    assert returns.iloc[4] == pytest.approx(104 / 103 - 1)


def test_holm_adjustment():
    assert cp.holm([0.01, 0.04, 0.03, None]) == pytest.approx([0.03, 0.06, 0.06, None])


def test_weekday_effect_finds_monday():
    result = cp.weekday_effect(_returns(monday=0.01))
    monday = result["days"]["Pzt"]
    assert monday["mean"] > max(result["days"][d]["mean"] for d in cp.WEEKDAYS[1:])
    assert monday["welch_p"] < 0.001
    assert monday["welch_p_holm"] >= monday["welch_p"]
    assert result["kruskal_p"] < 0.01 and result["n_tests"] == 5


def test_full_weeks_excludes_holiday_and_missing_data_weeks():
    calendar = CALENDAR.drop(pd.Timestamp("2025-04-23"))  # tatil: o hafta 4 gün
    returns = _returns().reindex(calendar)
    returns.loc["2025-06-11"] = np.nan  # veri eksik
    weeks, partial = cp.full_weeks(returns, calendar)
    assert partial == 2
    assert len(weeks) == 51 - 2
    assert list(weeks.columns) == list(cp.WEEKDAYS)


def test_week_sequence_conditional_vs_unconditional():
    weeks = pd.DataFrame(
        [[-0.01, -0.01, -0.01, 0.02, 0.01]] * 6
        + [[0.01, -0.01, 0.01, -0.01, 0.0]] * 6
        + [[-0.01, -0.01, -0.01, -0.02, 0.01]] * 2,
        columns=cp.WEEKDAYS,
    )
    assert cp.default_condition_days("DDDUU") == 3
    result = cp.week_sequence(weeks, "DDDUU", 3)
    assert result["n_weeks"] == 14 and result["n_condition"] == 8
    assert result["n_full_pattern"] == 6
    outcome = 1.02 * 1.01 - 1
    assert result["conditional"]["mean"] == pytest.approx((6 * outcome + 2 * (0.98 * 1.01 - 1)) / 8)
    assert result["conditional"]["up_rate"] == pytest.approx(6 / 8)
    assert result["unconditional"]["n"] == 14
    assert result["expected_direction"] == 1 and result["binomial_alternative"] == "greater"
    assert result["mean_diff"] == pytest.approx(
        result["conditional"]["mean"] - result["unconditional"]["mean"]
    )


def test_streak_events_once_per_streak_and_forward_window_limited():
    returns = pd.Series([-0.01, -0.01, -0.01, -0.01, 0.02, -0.01, 0.01, 0.01], index=CALENDAR[:8])
    events = cp.streak_events(returns, 3)
    assert list(events[events].index) == [CALENDAR[2]]
    study = cp.event_study(returns, events, 2, CALENDAR[0], CALENDAR[7])
    assert study["n_events"] == 1
    assert study["conditional"]["mean"] == pytest.approx(0.99 * 1.02 - 1)
    limited = cp.forward_compound(returns, 2, CALENDAR[3])
    assert np.isnan(limited.iloc[2])  # ufuk dönem sonunu aşıyor


def test_stability_rule():
    assert cp.stability((0.01, 0.2), (0.01, 0.01)) == "not_significant"
    assert cp.stability((0.01, 0.01), (0.02, 0.03)) == "stable"
    assert cp.stability((0.01, 0.01), (0.02, 0.30)) == "weakened"
    assert cp.stability((0.01, 0.01), (-0.02, 0.01)) == "reversed"
    assert cp.stability((0.01, 0.01), None) is None


def test_up_streak_events_and_expected_fall():
    """bist-ft2 (2026-11-29): direction="up" -> n. ardışık yükseliş günü, beklenen yön düşüş."""
    returns = pd.Series([0.01, 0.01, 0.01, 0.01, -0.02, 0.01, -0.01, 0.01], index=CALENDAR[:8])
    events = cp.streak_events(returns, 3, "up")
    assert list(events[events].index) == [CALENDAR[2]]
    assert cp.streak_events(returns, 3).sum() == 0  # varsayılan düşüş serisi
    study = cp.event_study(returns, events, 2, CALENDAR[0], CALENDAR[7], direction=-1)
    assert study["binomial_alternative"] == "less"
    assert study["conditional"]["mean"] == pytest.approx(1.01 * 0.98 - 1)
    with pytest.raises(ValueError):
        cp.streak_events(returns, 3, "sideways")


def test_week_sequence_outcome_excludes_a_days():
    weeks = pd.DataFrame(
        [[0.01, -0.02, 0.05, 0.05, 0.05]] * 4 + [[-0.01, 0.01, -0.03, 0.0, 0.0]] * 4,
        columns=cp.WEEKDAYS,
    )
    assert cp.outcome_columns("UDAAA", 1) == [1] and cp.outcome_columns("DDDUU", 3) == [3, 4]
    result = cp.week_sequence(weeks, "UDAAA", 1)
    assert result["n_condition"] == 4 and result["n_full_pattern"] == 4
    assert result["conditional"]["mean"] == pytest.approx(-0.02)  # yalnız Salı, A günleri yok
    assert result["unconditional"]["mean"] == pytest.approx((4 * -0.02 + 4 * 0.01) / 8)
    assert result["expected_direction"] == -1
