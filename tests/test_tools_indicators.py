from __future__ import annotations

import pandas as pd
import pytest

from bist import config
from bist.analytics import indicators as ind
from bist.datastore import LookAheadError, clear_cache
from bist.tools import calculate_indicators, call_tool
from tests.factories import make_prices


@pytest.fixture
def prices(price_dir):
    frame = make_prices(config.DATA_START, config.ANALYSIS_DATE, seed=3)
    # 2025-06-02 hak kullanımı: öncesi adj_close = close x 0.95 (analiz tarihinde adj = close)
    frame["adj_close"] = frame["close"].where(frame.index >= "2025-06-02", frame["close"] * 0.95)
    frame.to_parquet(price_dir / "THYAO.parquet")
    make_prices(config.DATA_START, config.ANALYSIS_DATE).to_parquet(price_dir / "XU100.parquet")
    clear_cache()
    return frame


def test_envelope_and_state_fields(prices):
    env = calculate_indicators("thyao", "2026-06-01", "2026-09-10")
    assert env["tool"] == "calculate_indicators"
    assert env["gate"] == "PASS" and env["warnings"] == []
    assert env["params"]["indicators"] == list(ind.INDICATORS)
    assert env["params"]["params"]["rsi_period"] == 14  # kullanılan parametreler görünür
    result = env["result"]
    assert result["price_basis"] == "adjusted_ohlc"
    assert result["close"] == result["close_unadjusted"] == round(prices["close"].iloc[-1], 2)
    states = result["indicators"]
    assert set(states) == set(ind.INDICATORS)
    assert states["rsi"]["zone"] in {"oversold", "neutral", "overbought"}
    assert states["bollinger"]["position"] in {"below_lower", "inside", "above_upper"}
    assert states["supertrend"]["direction"] in {"up", "down"}
    assert states["ichimoku"]["price_vs_cloud"] in {"above", "inside", "below"}
    assert set(states["sma"]) == {"sma_20", "sma_50"}
    assert len(result["series_tail"]) == 5
    assert result["series_tail"][-1]["date"] == "2026-09-10"
    assert "warmup" not in result


def test_values_match_analytics_on_adjusted_prices(prices):
    env = calculate_indicators("THYAO", "2026-06-01", indicators=["rsi", "atr"])
    adjusted = ind.adjusted_ohlc(prices)
    assert env["result"]["indicators"]["rsi"]["value"] == round(
        ind.rsi(adjusted["close"]).iloc[-1], 2
    )
    assert env["result"]["indicators"]["atr"]["value"] == round(ind.atr(adjusted).iloc[-1], 2)
    assert set(env["result"]["indicators"]) == {"rsi", "atr"}
    assert set(env["result"]["series_tail"][0]) == {"date", "close", "rsi"}


def test_adjusted_base_differs_before_dividend(prices):
    env = calculate_indicators("THYAO", "2025-03-03", "2025-03-31", indicators=["sma"])
    assert env["result"]["close"] == round(prices.loc["2025-03-31", "close"] * 0.95, 2)
    assert env["result"]["close_unadjusted"] == round(prices.loc["2025-03-31", "close"], 2)


def test_history_before_start_is_used_for_warmup(prices):
    env = calculate_indicators("THYAO", "2024-08-01", "2024-08-30")
    assert env["warnings"] == []
    assert env["result"]["indicators"]["ichimoku"]["senkou_b"] is not None


def test_warmup_limited_by_data_start(prices):
    env = calculate_indicators("THYAO", "2024-01-02", "2024-03-01")
    codes = [w["code"] for w in env["warnings"]]
    assert codes == ["WARMUP_INSUFFICIENT", "INDICATOR_UNAVAILABLE"]
    warmup = env["result"]["warmup"]
    assert warmup["ichimoku"]["first_valid_date"] is None
    assert warmup["ichimoku"]["bars_required"] == 78
    assert warmup["rsi"]["nan_in_window"] == 13  # 15. gözlemden itibaren; 1 Ocak pencere dışında
    assert env["result"]["indicators"]["sma"]["sma_50"]["value"] is None
    assert env["gate"] == "INVESTIGATE"


def test_parameter_overrides_and_validation(prices):
    env = calculate_indicators("THYAO", "2026-06-01", params={"rsi_period": 7}, tail_days=3)
    assert env["params"]["params"]["rsi_period"] == 7
    assert env["params"]["params"]["macd_slow"] == 26
    assert len(env["result"]["series_tail"]) == 3
    for bad in ({"macd_fast": 30}, {"rsi_period": 1}, {"unknown": 3}):
        result = call_tool(
            "calculate_indicators", {"ticker": "THYAO", "start": "2026-06-01", "params": bad}
        )
        assert result["gate"] == "ANALYSIS_UNSAFE"
        assert result["warnings"][0]["code"] == "INVALID_PARAMS"
    too_long = call_tool(
        "calculate_indicators", {"ticker": "THYAO", "start": "2026-06-01", "tail_days": 25}
    )
    assert too_long["warnings"][0]["code"] == "INVALID_PARAMS"
    unknown = call_tool(
        "calculate_indicators",
        {"ticker": "THYAO", "start": "2026-06-01", "indicators": ["stochastic"]},
    )
    assert unknown["warnings"][0]["code"] == "INVALID_PARAMS"


def test_look_ahead_and_symbol_checks(prices):
    with pytest.raises(LookAheadError):
        calculate_indicators("THYAO", "2026-06-01", as_of="2026-09-11")
    env = call_tool(
        "calculate_indicators", {"ticker": "THYAO", "start": "2026-06-01", "as_of": "2026-09-11"}
    )
    assert env["gate"] == "HARD_BLOCK"
    env = call_tool("calculate_indicators", {"ticker": "XU100", "start": "2026-06-01"})
    assert env["warnings"][0]["code"] == "WRONG_SYMBOL_TYPE"


def test_end_clipped_and_as_of_cut(prices):
    env = calculate_indicators("THYAO", "2026-06-01", end="2026-10-01")
    assert env["warnings"][0]["code"] == "END_CLIPPED"
    earlier = calculate_indicators("THYAO", "2026-06-01", as_of="2026-08-03")
    assert earlier["result"]["date"] == "2026-08-03"
    cut = prices.loc[:"2026-08-03"]
    expected = ind.rsi(ind.adjusted_ohlc(cut)["close"]).iloc[-1]
    assert earlier["result"]["indicators"]["rsi"]["value"] == round(expected, 2)


def test_registered_with_schema():
    from bist.tools import to_ollama_tools

    tool = next(t for t in to_ollama_tools() if t["function"]["name"] == "calculate_indicators")
    properties = tool["function"]["parameters"]["properties"]
    assert {"ticker", "start", "end", "as_of", "indicators", "params", "tail_days"} <= set(
        properties
    )
    assert pd.notna(tool["function"]["description"])


def test_series_tail_columns(prices):
    env = calculate_indicators("THYAO", "2026-06-01")
    row = env["result"]["series_tail"][-1]
    assert set(row) == {"date", "close", "rsi", "macd_hist", "bb_percent_b", "supertrend_direction"}
    assert row["supertrend_direction"] in {"up", "down"}
    custom = calculate_indicators("THYAO", "2026-06-01", tail_columns=["kama", "bb_bandwidth_pct"])
    assert set(custom["result"]["series_tail"][-1]) == {"date", "close", "kama", "bb_bandwidth_pct"}
    bad = call_tool(
        "calculate_indicators",
        {"ticker": "THYAO", "start": "2026-06-01", "indicators": ["rsi"], "tail_columns": ["kama"]},
    )
    assert bad["gate"] == "ANALYSIS_UNSAFE"
    assert bad["warnings"][0]["code"] == "INVALID_PARAMS"
