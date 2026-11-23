from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from bist.analytics import indicators as ind

DAYS = pd.bdate_range("2026-01-01", periods=200, name="date")


def _series(values):
    return pd.Series(values, index=pd.bdate_range("2026-01-01", periods=len(values)), dtype=float)


def _ohlc(close, spread=0.01):
    close = np.asarray(close, dtype=float)
    index = pd.bdate_range("2026-01-01", periods=len(close), name="date")
    return pd.DataFrame(
        {
            "open": close,
            "high": close * (1 + spread),
            "low": close * (1 - spread),
            "close": close,
            "volume": 1000.0,
        },
        index=index,
    )


def _random_ohlc(seed=0, n=200):
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.02, n)))
    high = close * (1 + rng.uniform(0, 0.02, n))
    low = close * (1 - rng.uniform(0, 0.02, n))
    return pd.DataFrame(
        {"open": close, "high": high, "low": low, "close": close, "volume": 1000.0},
        index=pd.bdate_range("2026-01-01", periods=n, name="date"),
    )


def test_sma_and_seeded_ema():
    values = _series([1, 2, 3, 4, 5])
    assert ind.sma(values, 3).tolist()[2:] == [2, 3, 4]
    ema = ind.ema(values, 3)  # tohum ilk 3'ün ortalaması, alpha = 0.5
    assert np.isnan(ema.iloc[1])
    assert ema.tolist()[2:] == [2.0, 3.0, 4.0]


def test_rsi_wilder_by_hand():
    rsi = ind.rsi(_series([1, 2, 1, 2, 3]), period=2)
    # kazanç/kayıp tohumu (1+0)/2, (0+1)/2 -> 50; sonra Wilder: (0.75, 0.25) -> 75; (0.875, 0.125)
    assert np.isnan(rsi.iloc[1])
    assert rsi.tolist()[2:] == pytest.approx([50.0, 75.0, 87.5])


def test_rsi_is_100_without_losses():
    assert ind.rsi(_series(range(1, 20)), 14).iloc[-1] == 100


def test_bollinger_population_std():
    bands = ind.bollinger(_series([1, 2, 3]), period=3, n_std=2)
    std = np.sqrt(2 / 3)
    last = bands.iloc[-1]
    assert last["bb_middle"] == 2
    assert last["bb_upper"] == pytest.approx(2 + 2 * std)
    assert last["bb_percent_b"] == pytest.approx((3 - (2 - 2 * std)) / (4 * std))
    assert last["bb_bandwidth"] == pytest.approx(4 * std / 2)


def test_atr_wilder_by_hand():
    ohlc = pd.DataFrame(
        {"high": [10, 12, 11], "low": [8, 9, 10], "close": [9, 11, 10]},
        index=pd.bdate_range("2026-01-01", periods=3),
    )
    assert ind.true_range(ohlc).tolist() == [2, 3, 1]
    atr = ind.atr(ohlc, period=2)
    assert np.isnan(atr.iloc[0])
    assert atr.tolist()[1:] == [2.5, 1.75]


def test_kama_follows_a_clean_trend_faster_than_noise():
    trend = ind.kama(_series(np.arange(1.0, 61.0)), 10, 2, 30)
    assert trend.iloc[9] == 10  # tohum
    assert trend.iloc[-1] == pytest.approx(60 - (60 - trend.iloc[-2]) * (1 - (2 / 3) ** 2), 1e-9)
    assert trend.diff().dropna().gt(0).all()


def test_supertrend_flips_on_trend_break():
    close = np.r_[np.linspace(100, 150, 60), np.linspace(150, 90, 40)]
    result = ind.supertrend(_ohlc(close), period=10, multiplier=3)
    direction = result["supertrend_direction"]
    assert direction.iloc[59] == 1
    assert direction.iloc[-1] == -1
    flip = ind.last_change_date(direction)
    assert flip is not None and flip > direction.index[59]
    assert result["supertrend"].iloc[-1] > close[-1]  # aşağı trendde çizgi fiyatın üstünde


def test_ichimoku_on_a_known_line():
    close = np.arange(1.0, 101.0)  # high = low = close
    ohlc = pd.DataFrame(
        {"high": close, "low": close, "close": close},
        index=pd.bdate_range("2026-01-01", periods=100),
    )
    last = ind.ichimoku(ohlc, 9, 26, 52).iloc[-1]
    assert last["ichimoku_tenkan"] == 96  # (100 + 92) / 2
    assert last["ichimoku_kijun"] == 87.5  # (100 + 75) / 2
    # t gününün bulutu t-26 (değer 74) verisiyle: A = (70 + 61.5) / 2, B = (74 + 23) / 2
    assert last["ichimoku_senkou_a"] == 65.75
    assert last["ichimoku_senkou_b"] == 48.5
    assert "ichimoku_chikou" not in ind.ichimoku(ohlc).columns


@pytest.mark.parametrize("cut", [80, 120, 170])
def test_no_indicator_uses_future_prices(cut):
    ohlc = _random_ohlc()
    base = ind.compute(ohlc)
    changed = ohlc.copy()
    rng = np.random.default_rng(cut)
    future = changed.index[cut + 1 :]
    changed.loc[future, ["open", "high", "low", "close"]] *= rng.uniform(0.5, 1.5, (len(future), 1))
    after = ind.compute(changed)
    pd.testing.assert_frame_equal(base.iloc[: cut + 1], after.iloc[: cut + 1])


def test_warmup_matches_first_valid_value():
    computed = ind.compute(_random_ohlc())
    first_valid = {
        "sma": "sma_50",
        "ema": "ema_20",
        "rsi": "rsi",
        "macd": "macd_signal",
        "bollinger": "bb_middle",
        "atr": "atr",
        "kama": "kama",
        "supertrend": "supertrend",
        "ichimoku": "ichimoku_senkou_b",
    }
    for name, column in first_valid.items():
        first = computed.index.get_loc(computed[column].first_valid_index())
        assert first + 1 == ind.warmup_bars(name), name


def test_dividend_gap_does_not_touch_band_on_adjusted_prices():
    n, ex_day, dividend = 40, 30, 10.0
    rng = np.random.default_rng(1)
    close = 100 + rng.normal(0, 0.3, n)
    close[ex_day:] -= dividend  # hak kullanım günü fiyat temettü kadar düşer
    factor = np.where(np.arange(n) < ex_day, 1 - dividend / close[ex_day - 1], 1.0)
    frame = pd.DataFrame(
        {
            "open": close,
            "high": close + 0.5,
            "low": close - 0.5,
            "close": close,
            "adj_close": close * factor,
            "volume": 1000.0,
        },
        index=pd.bdate_range("2026-01-01", periods=n),
    )
    raw = ind.bollinger(frame["close"], 20, 2)["bb_percent_b"].iloc[ex_day]
    adjusted = ind.bollinger(ind.adjusted_ohlc(frame)["close"], 20, 2)["bb_percent_b"].iloc[ex_day]
    assert raw < 0  # ham fiyatla sahte alt bant kırılımı
    assert adjusted > 0.5  # düzeltilmiş tabanda boşluk yok: alt banda yaklaşmaz


def test_unknown_indicator_is_rejected():
    with pytest.raises(ValueError):
        ind.compute(_random_ohlc(), ("foo",))
