from __future__ import annotations

import json
import math

import numpy as np
import pandas as pd
import pytest
from pydantic import BaseModel, ConfigDict

from bist import config
from bist.datastore import check_as_of
from bist.tools.core import envelope, registry
from bist.tools.core.envelope import ToolError, make_envelope, pct, price, ratio, to_json


def test_rounding_policy():
    assert pct(0.123456) == 12.35
    assert price(291.4999) == 291.5
    assert ratio(1.234567) == 1.2346
    assert envelope.integer(48692450.4) == 48692450
    for func in (pct, price, ratio, envelope.integer):
        assert func(float("nan")) is None
        assert func(None) is None


def test_jsonable_converts_dates_numpy_and_nan():
    value = envelope.to_jsonable(
        {
            "d": pd.Timestamp("2026-09-10"),
            "n": np.int64(3),
            "x": np.float64("nan"),
            "b": np.bool_(True),
            "t": pd.Timestamp("2026-09-10 18:29:38"),
        }
    )
    assert value == {"d": "2026-09-10", "n": 3, "x": None, "b": True, "t": "2026-09-10T18:29:38"}


def _envelope(**overrides):
    fields = dict(
        tool="t",
        version="1.0",
        as_of=pd.Timestamp("2026-09-10"),
        params={"ticker": "ŞİŞE"},
        window=(pd.Timestamp("2026-06-01"), pd.Timestamp("2026-09-10")),
        result={"total_return_pct": 1.5},
        n_observations=2,
        gate=config.Gate.PASS,
    )
    return make_envelope(**(fields | overrides))


def test_envelope_schema():
    env = _envelope()
    assert set(env) == {
        "tool",
        "version",
        "as_of",
        "params",
        "data_window",
        "result",
        "n_observations",
        "incomplete",
        "warnings",
        "gate",
        "sources",
    }
    assert env["data_window"] == {"start": "2026-06-01", "end": "2026-09-10"}
    assert env["incomplete"] == {"count": 0, "reason": None}
    assert env["gate"] == "PASS"


def test_to_json_is_deterministic_sorted_and_keeps_turkish():
    text = to_json(_envelope())
    assert text == to_json(_envelope())
    assert "ŞİŞE" in text
    assert ", " not in text and ": " not in text  # sabit, boşluksuz ayırıcılar
    assert list(json.loads(text)) == sorted(json.loads(text))
    assert math.isnan(float("nan")) and "NaN" not in to_json(_envelope(result={"x": float("nan")}))


class _EchoParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    value: int
    as_of: str | None = None


def _echo(params: _EchoParams) -> dict:
    check_as_of(params.as_of or config.ANALYSIS_DATE)
    if params.value < 0:
        raise ToolError("INVALID_RANGE", "negatif olamaz")
    return _envelope(result={"value": params.value})


@pytest.fixture
def echo_tool(monkeypatch):
    monkeypatch.setattr(registry, "_REGISTRY", {})
    registry.register("echo", "1.0", "Deneme aracı.", _EchoParams)(_echo)
    return registry


def test_schema_exports_for_ollama_and_mcp(echo_tool):
    ollama = echo_tool.to_ollama_tools()
    assert ollama[0]["type"] == "function"
    function = ollama[0]["function"]
    assert function["name"] == "echo" and function["description"] == "Deneme aracı."
    assert function["parameters"]["type"] == "object"
    assert function["parameters"]["required"] == ["value"]
    mcp = echo_tool.to_mcp_tools()[0]
    assert mcp == {
        "name": "echo",
        "description": "Deneme aracı.",
        "inputSchema": function["parameters"],
    }
    json.dumps(ollama)  # JSON'a çevrilebilir


def test_call_tool_turns_errors_into_envelopes(echo_tool):
    assert echo_tool.call_tool("echo", {"value": 3})["result"] == {"value": 3}

    unknown = echo_tool.call_tool("yok", {})
    assert unknown["gate"] == "ANALYSIS_UNSAFE"
    assert unknown["warnings"][0]["code"] == "UNKNOWN_TOOL"

    invalid = echo_tool.call_tool("echo", {"value": "abc", "extra": 1})
    assert invalid["gate"] == "ANALYSIS_UNSAFE"
    assert invalid["warnings"][0]["code"] == "INVALID_PARAMS"

    failed = echo_tool.call_tool("echo", {"value": -1})
    assert failed["warnings"][0] == {
        "code": "INVALID_RANGE",
        "message_tr": "negatif olamaz",
        "message_en": "Invalid date range (start after end or after the analysis date).",
    }

    future = echo_tool.call_tool("echo", {"value": 1, "as_of": "2026-09-11"})
    assert future["gate"] == "HARD_BLOCK"
    assert future["warnings"][0]["code"] == "LOOK_AHEAD"
    assert future["result"] is None


def test_duplicate_registration_is_rejected(echo_tool):
    with pytest.raises(ValueError):
        echo_tool.register("echo", "1.0", "x", _EchoParams)(_echo)
