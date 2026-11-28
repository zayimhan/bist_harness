from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from bist.analytics import events as ev
from bist.analytics import indicators as ind


def _days(n):
    return pd.bdate_range("2026-01-01", periods=n)


def _ohlc(close, high=None, low=None):
    close = np.asarray(close, dtype=float)
    return pd.DataFrame(
        {
            "open": close,
            "high": close if high is None else np.asarray(high, dtype=float),
            "low": close if low is None else np.asarray(low, dtype=float),
            "close": close,
            "volume": 1000.0,
        },
        index=_days(len(close)),
    )


def _values(index, **columns):
    return pd.DataFrame({k: np.asarray(v, dtype=float) for k, v in columns.items()}, index=index)


def _random_ohlc(seed=0, n=260):
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.02, n)))
    return pd.DataFrame(
        {
            "open": close,
            "high": close * (1 + rng.uniform(0, 0.02, n)),
            "low": close * (1 - rng.uniform(0, 0.02, n)),
            "close": close,
            "volume": rng.uniform(500, 1500, n),
        },
        index=_days(n),
    )


def test_consecutive_band_touches_are_one_event():
    low = [10, 9, 9, 10, 9, 10]
    ohlc = _ohlc([10] * 6, low=low)
    values = _values(ohlc.index, bb_lower=[9.5] * 6)
    events = ev.detect_events(ohlc, values, "bb_lower_touch")
    assert list(events.index) == [ohlc.index[1], ohlc.index[4]]
    assert set(events) == {1}


def test_upper_touch_uses_high_and_is_bearish():
    ohlc = _ohlc([10] * 4, high=[10, 12, 10, 10])
    values = _values(ohlc.index, bb_upper=[11] * 4)
    events = ev.detect_events(ohlc, values, "bb_upper_touch")
    assert list(events.index) == [ohlc.index[1]] and events.iloc[0] == -1


def test_middle_test_direction_comes_from_prior_closes():
    close = [12, 12, 12, 12, 12, 10, 8, 8, 8, 8, 8, 10]
    ohlc = _ohlc(close, high=np.array(close) + 1.5, low=np.array(close) - 1.5)
    values = _values(ohlc.index, bb_middle=[10] * 12)
    events = ev.detect_events(ohlc, values, "bb_middle_test")
    # 5. gün: önceki 5 kapanış üstte -> destek testi (+1); son gün: önceki 5 kapanış altta (-1)
    assert events.to_dict() == {ohlc.index[5]: 1, ohlc.index[11]: -1}


def test_rsi_trough_is_confirmed_the_next_day():
    rsi = [50, 45, 40, 33, 30, 32, 40, 50]
    ohlc = _ohlc([10] * len(rsi))
    values = _values(ohlc.index, rsi=rsi)
    trough = ev.detect_events(ohlc, values, "rsi_trough")
    assert list(trough.index) == [ohlc.index[5]]  # dip 4. gün (30), teyit 5. gün
    peak = ev.detect_events(ohlc, _values(ohlc.index, rsi=100 - np.array(rsi)), "rsi_peak")
    assert list(peak.index) == [ohlc.index[5]] and peak.iloc[0] == -1


def test_trend_flips_and_crosses():
    ohlc = _ohlc([10, 10, 12, 12, 9])
    values = _values(
        ohlc.index,
        supertrend_direction=[-1, -1, 1, 1, -1],
        kama=[11, 11, 11, 11, 11],
        ichimoku_senkou_a=[11.5] * 5,
        ichimoku_senkou_b=[10.5] * 5,
    )
    assert list(ev.detect_events(ohlc, values, "supertrend_flip_up").index) == [ohlc.index[2]]
    assert list(ev.detect_events(ohlc, values, "supertrend_flip_down").index) == [ohlc.index[4]]
    assert list(ev.detect_events(ohlc, values, "kama_cross_up").index) == [ohlc.index[2]]
    assert list(ev.detect_events(ohlc, values, "kama_cross_down").index) == [ohlc.index[4]]
    assert list(ev.detect_events(ohlc, values, "cloud_breakout_up").index) == [ohlc.index[2]]
    assert list(ev.detect_events(ohlc, values, "cloud_breakout_down").index) == [ohlc.index[4]]
    with pytest.raises(ValueError):
        ev.detect_events(ohlc, values, "foo")


def test_forward_outcomes_and_incomplete_horizons():
    close = pd.Series([100, 102, 99, 105, 101.0], index=_days(5))
    events = pd.Series([1, -1], index=[close.index[0], close.index[3]])
    atr_pct = pd.Series(0.02, index=close.index)
    out = ev.forward_outcomes(close, events, atr_pct, horizons=(1, 3))
    first, last = out.iloc[0], out.iloc[1]
    assert first["ret_1"] == pytest.approx(0.02)
    assert first["ret_3"] == pytest.approx(0.05)
    assert first["mfe_3"] == pytest.approx(0.05)  # en yüksek kapanış 105
    assert first["strength_3"] == pytest.approx(0.05 / 0.02)
    assert last["ret_1"] == pytest.approx(101 / 105 - 1)
    assert last["mfe_1"] == pytest.approx(1 - 101 / 105)  # düşüş olayı: lehte pozitif
    assert last["strength_1"] == pytest.approx(-(101 / 105 - 1) / 0.02)
    assert bool(last["complete_1"]) and not bool(last["complete_3"])
    stats = ev.horizon_stats(out, 3)
    assert stats["n"] == 1 and stats["n_incomplete"] == 1
    assert stats["success_rate_ret"] == 1


def test_baseline_weights_by_event_direction_and_p_value():
    close = pd.Series([100, 101, 102, 101, 103, 104, 105.0], index=_days(7))
    atr_pct = pd.Series(0.02, index=close.index)
    days = close.index[:6]
    baselines = {d: ev.all_days_outcomes(close, atr_pct, days, d, (1,)) for d in (1, -1)}
    up_rate = ev.horizon_stats(baselines[1], 1)["success_rate_ret"]
    assert up_rate == pytest.approx(5 / 6)
    events = pd.Series([1, -1], index=close.index[[0, 2]])
    outcomes = ev.forward_outcomes(close, events, atr_pct, (1,))
    base = ev.baseline_rate(baselines, outcomes, 1)
    assert base["success_rate_ret"] == pytest.approx(0.5 * 5 / 6 + 0.5 * 1 / 6)
    assert ev.binomial_p_value(9, 10, 0.5) == pytest.approx(11 / 1024)
    assert ev.binomial_p_value(0, 0, 0.5) is None
    assert ev.overlapping_count(outcomes, 5) == 1


def test_condition_flags_and_combination():
    ohlc = _random_ohlc()
    values = ind.compute(ohlc)
    state = ev.states(ohlc, values, ohlc["close"] * 10)
    flags = ev.condition_flags(state)
    assert list(flags.columns) == list(ev.CONDITIONS)
    rsi = values["rsi"]
    expected = (rsi == rsi.rolling(5).min()) & (rsi <= 35)
    known = rsi.notna()
    assert (flags.loc[known, "rsi_low"].astype(bool) == expected[known]).all()
    assert flags["rsi_low"].isna().sum() == rsi.isna().sum()
    combined = ev.condition_mask(flags, ["supertrend_down", "below_cloud"])
    both = flags["supertrend_down"] & flags["below_cloud"]
    assert combined.equals(both)
    ratio = state["volume_ratio"]
    prior = ohlc["volume"].shift(1).rolling(20).median()
    assert ratio.iloc[-1] == pytest.approx(ohlc["volume"].iloc[-1] / prior.iloc[-1])


@pytest.mark.parametrize("cut", [120, 200])
def test_events_and_states_do_not_use_future_prices(cut):
    ohlc = _random_ohlc(seed=4)
    market = ohlc["close"] * 50

    def snapshot(frame, market_close):
        values = ind.compute(frame)
        state = ev.states(frame, values, market_close)
        events = {name: ev.detect_events(frame, values, name) for name in ev.EVENT_DIRECTIONS}
        return state, ev.condition_flags(state), events

    base = snapshot(ohlc, market)
    changed = ohlc.copy()
    future = changed.index[cut + 1 :]
    rng = np.random.default_rng(cut)
    factor = rng.uniform(0.6, 1.4, (len(future), 1))
    changed.loc[future, ["open", "high", "low", "close"]] *= factor
    changed.loc[future, "volume"] *= factor[:, 0]
    moved_market = market.copy()
    moved_market.loc[future] *= factor[:, 0]
    after = snapshot(changed, moved_market)
    limit = ohlc.index[cut]
    pd.testing.assert_frame_equal(base[0].loc[:limit], after[0].loc[:limit])
    pd.testing.assert_frame_equal(base[1].loc[:limit], after[1].loc[:limit])
    for name in ev.EVENT_DIRECTIONS:
        pd.testing.assert_series_equal(base[2][name].loc[:limit], after[2][name].loc[:limit])


def test_macd_hist_conditions_follow_one_day_change():
    """bist-ft2 (2026-11-29): macd_hist_rising/falling = hist_t > / < hist_{t-1}."""
    ohlc = _random_ohlc(seed=7)
    values = ind.compute(ohlc)
    flags = ev.condition_flags(ev.states(ohlc, values, None))
    change = values["macd_hist"].diff()
    known = change.notna()
    assert (flags.loc[known, "macd_hist_rising"].astype(bool) == (change[known] > 0)).all()
    assert (flags.loc[known, "macd_hist_falling"].astype(bool) == (change[known] < 0)).all()
    assert flags.loc[~known, "macd_hist_rising"].isna().all()
    assert not (
        flags["macd_hist_rising"].fillna(False) & flags["macd_hist_falling"].fillna(False)
    ).any()
