"""harness.policy: tek düzeltme hakkı, aynı argüman ve izin dışı araç; RISK_GATE başarısız durum."""

from __future__ import annotations

from bist.harness import policy as po
from bist.harness.plans import PLANS
from bist.harness.risk_gate import risk_gate

RANK = PLANS["sector_catch_up"].states[0]
BAD = {"code": "INVALID_PARAMS", "message_tr": "x"}


def test_invalid_params_then_corrected_retry():
    s = po.StateAttempts(RANK)
    args = {"group": "PERAKENDE", "tickers": ["BIMAS", "MGROS", "MAVI"]}
    assert s.precheck("rank_sector_relative_strength", args) is None
    assert s.result("rank_sector_relative_strength", args, {"warnings": [BAD]}) == po.RETRY
    good = {"group": "PERAKENDE", "window": 20}
    assert s.precheck("rank_sector_relative_strength", good) is None
    assert s.result("rank_sector_relative_strength", good, {"warnings": []}) == po.OK
    assert s.status == "done" and s.invalid == ["INVALID_PARAMS"]


def test_repeated_arguments_not_run_and_fail():
    s = po.StateAttempts(RANK)
    args = {"tickers": ["BIMAS", "MAVI"], "group": "PERAKENDE", "window": None}
    s.result("rank_sector_relative_strength", args, {"warnings": [BAD]})
    same = {"group": "PERAKENDE", "tickers": ["BIMAS", "MAVI"]}  # sıra ve None farkı yok sayılır
    code = s.precheck("rank_sector_relative_strength", same)
    assert code == po.REPEATED_ARGUMENTS
    assert s.invalid_call(code) == po.FAILED and s.status == "failed"


def test_tool_not_allowed_uses_the_single_retry():
    s = po.StateAttempts(RANK)
    code = s.precheck("run_backtest", {"group": "PERAKENDE"})
    assert code == po.TOOL_NOT_ALLOWED
    assert s.invalid_call(code) == po.RETRY
    assert s.invalid_call(po.TEXT_INSTEAD_OF_CALL) == po.FAILED


def test_max_calls_and_finish():
    s = po.StateAttempts(PLANS["technical_reversal"].states[1])  # max_calls=2
    assert s.result("detect_reversal_events", {"a": 1}, {"warnings": []}) == po.OK
    assert s.status == "open"
    s.finish()
    assert s.status == "done"


def test_risk_gate_failed_mandatory_state():
    records = [("E1", {"tool": "rank_sector_relative_strength", "gate": "PASS", "warnings": [],
                       "result": {}})]  # fmt: skip
    out = risk_gate("sector_catch_up", records, False, failed_states=["RUN_BACKTEST"])
    assert out["gate"] == "ANALYSIS_UNSAFE"
    assert out["labels"]["labels"] == ["ANALYSIS_UNSAFE"]
    assert "RUN_BACKTEST" in out["labels"]["reasons"][0]


def test_range_and_data_errors_get_one_corrected_retry():
    """INVALID_RANGE ve INSUFFICIENT_DATA da tek düzeltilmiş tekrar hakkı alır; LOOK_AHEAD almaz."""
    macro = PLANS["macro_relation"].states[0]
    for code in ("INVALID_RANGE", "INSUFFICIENT_DATA"):
        s = po.StateAttempts(macro)
        narrow = {"ticker": "EREGL", "start": "2026-09-01"}
        error = {"result": None, "warnings": [{"code": code, "message_tr": "x"}]}
        assert s.result("get_macro_context", narrow, error) == po.RETRY
        assert s.precheck("get_macro_context", narrow) == po.REPEATED_ARGUMENTS
        assert s.result("get_macro_context", {"ticker": "EREGL"}, {"warnings": []}) == po.OK
        assert s.invalid == [code]
    other = {"result": None, "warnings": [{"code": "LOOK_AHEAD", "message_tr": "x"}]}
    assert po.retry_code(other) is None
    # düzeltilen denemenin zarfı gate'e girmez
    failed = {"code": "INSUFFICIENT_DATA", "message_tr": "x"}
    records = [("E1", {"tool": "get_macro_context", "result": None, "gate": "ANALYSIS_UNSAFE",
                       "warnings": [failed]})]  # fmt: skip
    assert risk_gate("macro_relation", records, False)["gate"] != "ANALYSIS_UNSAFE"
