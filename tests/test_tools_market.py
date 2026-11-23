from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from bist import config
from bist.datastore import LookAheadError, clear_cache
from bist.tools import call_tool, get_index_history, get_stock_history, to_json, to_ollama_tools
from bist.tools.core import ToolError

DAYS = pd.bdate_range("2026-09-01", config.ANALYSIS_DATE, name="date")  # 8 işlem günü
CLOSES = [100.0, 110.0, 99.0, 105.0, 120.0, 90.0, 95.0, 100.0]


def _frame(closes=CLOSES, days=DAYS, volume=None):
    closes = np.asarray(closes, dtype=float)
    return pd.DataFrame(
        {
            "open": closes,
            "high": closes * 1.01,
            "low": closes * 0.99,
            "close": closes,
            "adj_close": closes,
            "volume": volume if volume is not None else np.arange(1, len(closes) + 1) * 1000.0,
        },
        index=days,
    )


def _write(symbol, frame):
    frame.to_parquet(config.PRICE_DIR / f"{symbol}.parquet")
    clear_cache()


@pytest.fixture
def market(price_dir):
    _write("THYAO", _frame())
    _write("XU100", _frame([1000.0 + i for i in range(len(DAYS))]))
    return price_dir


def test_summary_statistics(market):
    env = get_stock_history("THYAO", "2026-09-01", "2026-09-10")
    result = env["result"]
    returns = pd.Series(CLOSES).pct_change().dropna()
    assert result["currency"] == "TRY"
    assert result["first"] == {"date": "2026-09-01", "close": 100.0, "adj_close": 100.0}
    assert result["last"] == {"date": "2026-09-10", "close": 100.0, "adj_close": 100.0}
    assert result["total_return_pct"] == 0.0
    assert result["volatility_ann_pct"] == round(returns.std() * np.sqrt(252) * 100, 2)
    assert result["high_close"] == {"date": "2026-09-07", "close": 120.0}
    assert result["low_close"] == {"date": "2026-09-08", "close": 90.0}
    assert result["drawdown"] == {
        "max_drawdown_pct": -25.0,
        "peak_date": "2026-09-07",
        "trough_date": "2026-09-08",
    }
    assert result["avg_volume"] == 4500 and result["median_volume"] == 4500
    assert result["trading_days"] == env["n_observations"] == 8
    assert [d["date"] for d in result["last_days"]] == [f"{d:%Y-%m-%d}" for d in DAYS[-5:]]
    assert result["return_basis"] == "adj_close"
    assert env["gate"] == "PASS" and env["warnings"] == []
    assert env["params"]["as_of"] == config.ANALYSIS_DATE


def test_same_call_gives_identical_json(market):
    first = to_json(get_stock_history("THYAO", "2026-09-01"))
    assert first == to_json(get_stock_history("THYAO", "2026-09-01"))


def test_end_after_as_of_is_clipped(market):
    env = get_stock_history("THYAO", "2026-09-01", end="2026-12-01")
    assert env["data_window"]["end"] == "2026-09-10"
    clipped = env["warnings"][0]
    assert clipped["code"] == "END_CLIPPED"
    assert "2026-09-10 tarihinde kesildi" in clipped["message_tr"]
    assert env["gate"] == "PASS_WITH_WARNINGS"


def test_as_of_limits_the_window(market):
    env = get_stock_history("THYAO", "2026-09-01", as_of="2026-09-04")
    assert env["data_window"]["end"] == "2026-09-04"
    assert env["n_observations"] == 4


def test_look_ahead_is_rejected(market):
    with pytest.raises(LookAheadError):
        get_stock_history("THYAO", "2026-09-01", as_of="2026-09-11")
    env = call_tool(
        "get_stock_history", {"ticker": "THYAO", "start": "2026-09-01", "as_of": "2026-09-11"}
    )
    assert env["gate"] == "HARD_BLOCK" and env["warnings"][0]["code"] == "LOOK_AHEAD"


def test_unknown_and_wrong_type_symbols(market):
    with pytest.raises(ToolError) as error:
        get_stock_history("AAPL", "2026-09-01")
    assert error.value.code == "UNKNOWN_SYMBOL"
    env = call_tool("get_stock_history", {"ticker": "XU100", "start": "2026-09-01"})
    assert env["gate"] == "ANALYSIS_UNSAFE"
    assert env["warnings"][0]["code"] == "WRONG_SYMBOL_TYPE"
    env = call_tool("get_index_history", {"index": "thyao.is", "start": "2026-09-01"})
    assert env["warnings"][0]["code"] == "WRONG_SYMBOL_TYPE"


def test_invalid_range_and_insufficient_data(market):
    with pytest.raises(ToolError) as error:
        get_stock_history("THYAO", "2026-09-10", end="2026-09-01")
    assert error.value.code == "INVALID_RANGE"
    with pytest.raises(ToolError) as error:
        get_stock_history("THYAO", "2026-09-10")
    assert error.value.code == "INSUFFICIENT_DATA"
    env = call_tool("get_stock_history", {"ticker": "THYAO", "start": "dün"})
    assert env["warnings"][0]["code"] == "INVALID_PARAMS"


def test_peer_only_stock_is_accepted_with_warning(market, monkeypatch):
    monkeypatch.setattr(config, "PEER_ONLY", {"GARAN": "Banking"})
    _write("GARAN", _frame())
    env = get_stock_history("GARAN", "2026-09-01")
    assert env["warnings"][0]["code"] == "PEER_ONLY_STOCK"
    assert "analiz evreni dışındadır" in env["warnings"][0]["message_tr"]


def test_unreliable_volume_warning(market, monkeypatch):
    monkeypatch.setattr(config, "UNIVERSE", {"THYAO": "", "SASA": ""})
    days = pd.bdate_range("2026-07-01", config.ANALYSIS_DATE, name="date")
    volume = np.where(np.arange(len(days)) < 25, 0.0, 1000.0)
    _write("SASA", _frame(np.linspace(50, 60, len(days)), days, volume))
    _write("THYAO", _frame(np.linspace(50, 60, len(days)), days))
    env = get_stock_history("SASA", "2026-07-01")
    codes = [w["code"] for w in env["warnings"]]
    assert codes == ["VOLUME_UNRELIABLE"]
    assert env["result"]["volume_days"] == len(days) - 25


def test_missing_days_are_reported_and_can_require_investigation(market, monkeypatch):
    monkeypatch.setattr(config, "UNIVERSE", {"THYAO": "", "AAA": ""})
    _write("AAA", _frame())
    _write("THYAO", _frame().drop(pd.Timestamp("2026-09-03")))
    env = get_stock_history("THYAO", "2026-09-01")
    assert env["incomplete"]["count"] == 1
    assert env["warnings"][0]["code"] == "MISSING_DAYS"
    assert env["gate"] == "INVESTIGATE"  # 1/8 > %10


def test_index_history(market):
    env = get_index_history("xu100", "2026-09-01")
    assert env["tool"] == "get_index_history"
    assert env["params"]["index"] == "XU100"
    assert env["result"]["return_basis"] == "price_index"
    assert env["result"]["total_return_pct"] == round((1007 / 1000 - 1) * 100, 2)
    assert env["sources"] == [{"dataset": "prices", "key": "XU100", "manifest_sha256": None}]


def test_registered_tools_are_exported():
    names = [tool["function"]["name"] for tool in to_ollama_tools()]
    assert {"get_stock_history", "get_index_history"} <= set(names)
    stock = next(t for t in to_ollama_tools() if t["function"]["name"] == "get_stock_history")
    assert set(stock["function"]["parameters"]["required"]) == {"ticker", "start"}
