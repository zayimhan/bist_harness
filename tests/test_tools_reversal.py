from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from bist import config
from bist.analytics import events as ev
from bist.analytics import indicators as ind
from bist.datastore import LookAheadError, clear_cache, load_prices
from bist.tools import call_tool, detect_reversal_events, to_json


def _prices(seed, start=config.DATA_START, end=config.ANALYSIS_DATE, volume=None):
    index = pd.bdate_range(start, end, name="date")
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.02, len(index))))
    return pd.DataFrame(
        {
            "open": close,
            "high": close * (1 + rng.uniform(0, 0.02, len(index))),
            "low": close * (1 - rng.uniform(0, 0.02, len(index))),
            "close": close,
            "adj_close": close,
            "volume": rng.uniform(5e5, 2e6, len(index)) if volume is None else volume,
        },
        index=index,
    )


@pytest.fixture
def data(price_dir):
    _prices(1).to_parquet(price_dir / "THYAO.parquet")
    _prices(2).to_parquet(price_dir / "XU100.parquet")
    clear_cache()
    return price_dir


def _expected_events(event_type, start, end, as_of=config.ANALYSIS_DATE):
    history = load_prices("THYAO", end=as_of)
    ohlc = ind.adjusted_ohlc(history)
    return ev.detect_events(ohlc, ind.compute(ohlc), event_type).loc[start:end]


def test_envelope_summary_and_baseline(data):
    env = detect_reversal_events(
        "THYAO", "2024-06-01", "2026-09-10", event_type="kama_cross_up", horizons=[1, 3, 10]
    )
    assert env["tool"] == "detect_reversal_events"
    assert env["params"]["horizons"] == [1, 3, 5, 10]  # 5 her zaman eklenir
    assert env["params"]["horizons_computed"] == [1, 3, 5, 10]
    assert env["params"]["event_params"]["kama_flat_slope"] == 0.005
    assert env["params"]["event_params"]["rsi_low"] == 35.0
    result = env["result"]
    expected = _expected_events("kama_cross_up", "2024-06-01", "2026-09-10")
    assert result["n_events"] == len(expected) and result["n_events_up"] == len(expected)
    five = result["summary"]["5"]
    assert five["n"] + five["n_incomplete"] == len(expected)
    assert 0 <= five["p_value"] <= 1
    assert five["base_rate_pct"] == result["baseline"]["5"]["success_rate_ret_pct"]
    window_days = len(load_prices("THYAO", start="2024-06-01"))
    assert result["baseline"]["5"]["n_days"] == window_days - 5  # son 5 günün ufku yok
    assert result["baseline"]["5"]["success_rate_diff_pct"] == pytest.approx(
        five["success_rate_ret_pct"] - result["baseline"]["5"]["success_rate_ret_pct"], abs=0.011
    )
    assert set(result["by_regime"]) == {"market_up", "market_down", "high_vol", "low_vol"}
    assert len(result["events"]) == min(10, len(expected))
    assert to_json(env) == to_json(
        detect_reversal_events(
            "THYAO", "2024-06-01", "2026-09-10", event_type="kama_cross_up", horizons=[1, 3, 10]
        )
    )


def test_conditions_alone_and_combined(data):
    env = detect_reversal_events(
        "THYAO",
        "2024-06-01",
        event_type="kama_cross_up",
        conditions=["supertrend_down", "below_cloud"],
    )
    by_condition = env["result"]["by_condition"]
    assert set(by_condition) == {"supertrend_down", "below_cloud", "all", "not_all"}
    total = by_condition["all"]["5"]["n"] + by_condition["not_all"]["5"]["n"]
    assert total <= env["result"]["summary"]["5"]["n"]
    assert by_condition["all"]["5"]["n"] <= by_condition["supertrend_down"]["5"]["n"]


def test_incomplete_forward_returns_are_excluded(data):
    as_of = "2026-06-30"
    env = detect_reversal_events("THYAO", "2025-01-01", as_of=as_of, event_type="kama_cross_up")
    events = _expected_events("kama_cross_up", "2025-01-01", as_of, as_of)
    dates = load_prices("THYAO", end=as_of).index
    last_ten = events.index[events.index > dates[-11]]
    ten = env["result"]["summary"]["10"]
    assert ten["n_incomplete"] == len(last_ten)
    assert ten["n"] == len(events) - len(last_ten)
    if len(last_ten):
        assert "INCOMPLETE_FORWARD" in [w["code"] for w in env["warnings"]]
        assert env["result"]["events"][-1]["returns"]["10"]["complete"] is False


def test_low_sample_and_middle_test_directions(data):
    env = detect_reversal_events("THYAO", "2026-06-01", event_type="bb_middle_test")
    result = env["result"]
    assert result["expected_direction"] == "per_event"
    assert result["n_events_up"] + result["n_events_down"] == result["n_events"]
    assert "LOW_SAMPLE" in [w["code"] for w in env["warnings"]]
    assert env["gate"] == "INVESTIGATE"  # özet hücresinde n < 10


def test_unreliable_volume_nulls_volume_condition(data, monkeypatch):
    monkeypatch.setattr(config, "UNIVERSE", {"THYAO": "", "SASA": ""})
    frame = _prices(3)
    frame.iloc[:30, frame.columns.get_loc("volume")] = 0.0
    frame.to_parquet(data / "SASA.parquet")
    clear_cache()
    env = detect_reversal_events(
        "SASA", "2024-06-01", event_type="kama_cross_up", conditions=["high_volume"]
    )
    assert env["result"]["by_condition"]["high_volume"] is None
    assert "VOLUME_UNRELIABLE" in [w["code"] for w in env["warnings"]]
    assert env["result"]["events"][0]["state"]["volume_ratio"] is None


def test_validation_and_look_ahead(data):
    for bad in ({"event_type": "golden_cross"}, {"conditions": ["rsi_trough"]}, {"horizons": [30]}):
        env = call_tool("detect_reversal_events", {"ticker": "THYAO", "start": "2025-01-01"} | bad)
        assert env["gate"] == "ANALYSIS_UNSAFE"
        assert env["warnings"][0]["code"] == "INVALID_PARAMS"
    with pytest.raises(LookAheadError):
        detect_reversal_events("THYAO", "2025-01-01", as_of="2026-09-11")
    env = call_tool(
        "detect_reversal_events", {"ticker": "THYAO", "start": "2025-01-01", "as_of": "2026-09-11"}
    )
    assert env["gate"] == "HARD_BLOCK"


def test_model_view_shows_requested_horizons(data):
    """Ufuk verilmezse görünümde yalnız h=5; 1/3/5/10 açıkça istenirse dördü (Soru 3)."""
    from bist.tools import call_tool

    args = {"ticker": "THYAO", "start": "2024-06-01", "event_type": "kama_cross_up"}
    default = call_tool("detect_reversal_events", args, view="model")
    assert list(default["result"]["summary"]) == ["5"]
    full = call_tool("detect_reversal_events", args)
    assert list(full["result"]["summary"]) == ["1", "3", "5", "10"]  # hesap aynı
    assert full["params"]["horizons"] is None
    asked = call_tool("detect_reversal_events", args | {"horizons": [1, 3, 5, 10]}, view="model")
    assert list(asked["result"]["summary"]) == ["1", "3", "5", "10"]


def test_macd_hist_conditions_are_accepted(data):
    """bist-ft2 (2026-11-29): macd_hist_rising/falling koşulları (docs/events.md)."""
    env = detect_reversal_events(
        "THYAO", "2024-06-01", event_type="kama_cross_up",
        conditions=["macd_hist_rising", "macd_hist_falling"],
    )  # fmt: skip
    by_condition = env["result"]["by_condition"]
    assert {"macd_hist_rising", "macd_hist_falling"} <= set(by_condition)
    rising, falling = (
        by_condition["macd_hist_rising"]["5"]["n"],
        by_condition["macd_hist_falling"]["5"]["n"],
    )
    assert rising + falling <= env["result"]["summary"]["5"]["n"]
    assert by_condition["all"]["5"]["n"] == 0  # aynı gün ikisi birden olamaz
