"""analytics.strategies: varyant koşulları, iç içelik, point-in-time ve sayım (getiri yok)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from bist.analytics import events as ev
from bist.analytics import indicators as ind
from bist.analytics import strategies as st

DAYS = pd.bdate_range("2024-01-01", periods=400, name="date")


def _ohlc(seed: int = 3) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    t = np.arange(len(DAYS))
    close = 100 + 6 * np.sin(t / 8) + 0.03 * t + rng.normal(0, 0.8, len(t))
    return pd.DataFrame(
        {
            "open": close,
            "high": close + 1.2,
            "low": close - 1.2,
            "close": close,
            "volume": rng.uniform(5e5, 2e6, len(t)),
        },
        index=DAYS,
    )


def test_variant_masks_are_nested_and_nan_is_false():
    rng = np.random.default_rng(0)
    a = pd.Series(rng.random(len(DAYS)) < 0.3, index=DAYS)
    lag = pd.Series(rng.normal(-0.03, 0.04, len(DAYS)), index=DAYS)
    lag.iloc[::7] = np.nan  # belirsiz -> sağlanmadı
    fundamental = pd.Series(rng.random(len(DAYS)) < 0.5, index=DAYS).astype(object)
    fundamental.iloc[::5] = None
    macro = pd.Series(rng.random(len(DAYS)) < 0.9, index=DAYS)
    masks = st.variant_masks(a, lag, fundamental, macro)
    for wide, narrow in [
        ("variant_a", "variant_b"),
        ("variant_b", "variant_c"),
        ("variant_c", "variant_d"),
    ]:
        assert not (masks[narrow] & ~masks[wide]).any()  # narrow ⊆ wide
    assert not masks["variant_b"].iloc[::7].any()
    assert not masks["variant_c"].iloc[::5].any()
    relaxed = st.variant_masks(a, lag, fundamental, macro, st.VariantParams(lag_threshold=0.03))
    assert masks["variant_b"].sum() <= relaxed["variant_b"].sum()


def test_technical_flags_follow_definitions():
    ohlc = _ohlc()
    values = ind.compute(ohlc)
    state = ev.states(ohlc, values, None)
    flags = st.technical_flags(ohlc, values, state)
    sma = ohlc["close"].rolling(50).mean()
    assert not flags.loc[sma.isna(), "trend"].any()  # ısınma -> sağlanmadı
    expected = (
        flags["bb_lower_touch"]
        & flags["trend"]
        & flags["volume_ok"]
        & (flags["rsi_low"] | flags["macd_up"] | flags["near_support"])
    )
    assert flags["variant_a"].equals(expected)
    no_volume = ohlc.assign(volume=np.nan)
    state_nv = ev.states(no_volume, ind.compute(no_volume), None)
    assert not st.technical_flags(no_volume, values, state_nv)["variant_a"].any()  # hacim NaN


def test_near_support_uses_only_known_pivots():
    """t'deki destek yakınlığı, t'de kesilmiş seriyle aynıdır (gelecek pivot kullanılmaz)."""
    ohlc = _ohlc(5)
    atr = ind.atr(ohlc)
    full = st.near_support(ohlc, atr)
    for cut in (120, 200, 333, 399):
        part = ohlc.iloc[: cut + 1]
        assert st.near_support(part, ind.atr(part)).equals(full.iloc[: cut + 1])
    wider = st.near_support(ohlc, atr, st.VariantParams(support_atr=1.0))
    assert not (full & ~wider).any()  # gevşetme yalnız genişletir


def test_macro_filter_fx_and_hike_window():
    days = pd.bdate_range("2025-01-01", periods=40)
    fx = pd.Series(30.0, index=days)
    fx.iloc[10:] = 30.0 * 1.03  # 10. günde %3 sıçrama
    ok = st.macro_ok(fx, [pd.Timestamp(days[25])], days)  # karar 14:00: aynı gün geçerli
    assert not ok.iloc[:5].any()  # t-5 değeri yok -> sağlanmadı
    assert not ok.iloc[10:15].any() and ok.iloc[15:25].all()  # 5 günlük değişim > %2
    assert not ok.iloc[25:].any()  # artırım günü ve sonraki 19 işlem günü (seri 40 gün)


def test_count_signals_counts_only_in_window():
    frame = pd.DataFrame(False, index=DAYS, columns=list(st.VARIANTS))
    frame.loc[DAYS[[5, 50, 300]], "variant_a"] = True
    frame.loc[DAYS[[50]], "variant_b"] = True
    counts = st.count_signals({"X": frame}, DAYS[0], DAYS[100])
    assert counts == {"variant_a": 2, "variant_b": 1, "variant_c": 0, "variant_d": 0}


def test_relaxation_order_is_fixed():
    assert st.RELAXATION_STEPS == (("support_atr", 1.0), ("lag_threshold", 0.03))
    assert st.DEFAULT_VARIANT_PARAMS.support_atr == pytest.approx(0.5)
    assert st.DEFAULT_VARIANT_PARAMS.lag_threshold == pytest.approx(0.05)


def test_relax_applies_steps_in_order_only_when_needed():
    seen = []

    def counter(counts_by_step):
        def count(p):
            seen.append((p.support_atr, p.lag_threshold))
            return counts_by_step[len(seen) - 1]

        return count

    ok = {v: 40 for v in st.VARIANTS}
    low = ok | {"variant_d": 10}
    out = st.relax(counter([ok]))
    assert out["applied"] == [] and seen == [(0.5, 0.05)]
    seen.clear()
    out = st.relax(counter([low, ok]))
    assert out["applied"] == [{"support_atr": 1.0}] and seen == [(0.5, 0.05), (1.0, 0.05)]
    seen.clear()
    out = st.relax(counter([low, low, low]))
    assert seen == [(0.5, 0.05), (1.0, 0.05), (1.0, 0.03)]
    assert out["below_min"] == ["variant_d"] and out["final"].lag_threshold == 0.03


def test_net_return_charges_both_sides():
    assert st.net_return(0.0, 0.0025) == pytest.approx(0.9975**2 - 1)
    assert st.net_return(0.10, 0.0) == pytest.approx(0.10)
