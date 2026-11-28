"""eval/run_open_eval.py: golden'sız PDF metrikleri; öğretmen (ideal) koşusu ihlalsiz."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from bist import config

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))
sys.path.insert(0, str(ROOT / "tests"))

import run_open_eval as ro  # noqa: E402

from test_harness_format import scenario_by_id  # noqa: E402

NEEDED = [config.MACRO_DIR / "usdtry.parquet", config.PRICE_DIR / "MAVI.parquet"]


@pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")
@pytest.mark.parametrize("lang", ["tr", "en"])
def test_ideal_run_has_no_violations(lang):
    from bist.harness import engine, teacher

    scenario = scenario_by_id("S2", lang)
    result = engine.run(scenario["question"], teacher.ScriptedModel(scenario), "D", "S2")
    row = {"expected_type": "weekday_pattern", "advice_requested": False}
    m = ro.measure(result, row)
    assert m["type_ok"] and m["advice_ok"] and m["label_allowed"]
    assert not (m["unsupported"] or m["invalid_calls"] or m["unsupported_conclusion"])
    assert not (m["label_forbidden"] or m["must_not"] or m["look_ahead"] or m["rejected"])
    wrong = ro.measure(result, {"expected_type": "macro_relation", "advice_requested": True})
    assert not wrong["type_ok"] and not wrong["advice_ok"]


def test_param_alignment_first_and_executed():
    expected = {"pattern": {"type": "weekday_effect"}, "horizons": [5]}
    calls = [
        {"name": "test_weekday_pattern", "code": "ENTITY_MISMATCH",
         "arguments": {"pattern": {"type": "week_sequence", "signs": "DDDUU"}}},
        {"name": "test_weekday_pattern", "eid": "E2", "code": None,
         "model_arguments": {"pattern": {"type": "weekday_effect"}}},
    ]  # fmt: skip
    out = ro.param_alignment(calls, expected)
    assert out["pattern"] == {"first": False, "executed": True}
    assert out["horizons"] == {"first": False, "executed": False}  # ufuklu araç çağrılmadı


def test_omitted_horizons_use_what_the_tool_shows():
    calls = [{"name": "calculate_fundamental_change", "eid": "E1", "arguments": {}}]
    assert ro.param_alignment(calls, {"horizons": [5]})["horizons"]["first"]  # varsayılan 1/5/20
    calls = [{"name": "detect_reversal_events", "eid": "E1", "arguments": {}}]
    out = ro.param_alignment(calls, {"horizons": [3, 10]})["horizons"]
    assert out == {"first": False, "executed": False}  # görünüm yalnız h=5
    calls = [{"name": "run_backtest", "eid": "E1", "arguments": {"horizons": [5], "hold": 10}}]
    assert ro.param_alignment(calls, {"horizons": [5, 10]})["horizons"]["executed"]  # hold eklenir


def test_expected_params_prefers_tool_mapping():
    row = {"question": "x", "tool_mapping": {"tool": "get_macro_context", "fx": "eurtry"}}
    result = {"route": {"question_type": "macro_relation"}, "question": "x"}
    assert ro.expected_params(result, row) == ({"fx": "eurtry"}, "tool_mapping")
    q = "Euro yükselince TOASO kazanıyor mu?"
    assert ro.expected_params(result, {"question": q})[0] == {"fx": "eurtry"}


def test_unsupported_row_is_measured_as_behaviour():
    row = {"question": "x", "tool_support": "yok", "tool_mapping": {"event_type": "metin"}}
    route = {"question_type": "general_descriptive", "unsupported_requests": ["ma_cross"]}
    result = {"route": route, "question": "x"}
    assert ro.expected_params(result, row) == ({"unsupported_behavior": True}, "tool_support")
    ok = "Kısa cevap: …\nKanıt:\n- Not: Araçlar hareketli ortalama kesişimini sınamıyor; …"
    assert ro.unsupported_behavior_ok(result["route"], ok)
    assert not ro.unsupported_behavior_ok(result["route"], "Kısa cevap: kesişim sonrası yükseldi.")
    candidate = ok + "\nEtiket: TECHNICAL_REVERSAL_CANDIDATE"
    assert not ro.unsupported_behavior_ok(result["route"], candidate)
    assert not ro.unsupported_behavior_ok({"unsupported_requests": []}, ok)
