"""Bağlam çağrısında teknik pencere normalizasyonu (Faz 7 sonrası karar; docs/harness.md)."""

from __future__ import annotations

from bist.harness import engine
from bist.harness import policy as po
from bist.harness.engine import Turn
from bist.harness.plans import PLANS, TECHNICAL_CONTEXT_DAYS
from bist.tools import call_tool

TECHNICALS = PLANS["technical_reversal"].states[0]
EVENTS = PLANS["technical_reversal"].states[1]
AS_OF = "2025-06-30"
# FT'nin Faz 7'de kopyaladığı eğitim başlangıcı (as_of'tan sonra -> INVALID_RANGE).
COPIED_START = "2025-12-20"


class Scripted:
    def __init__(self, turns: list[Turn]) -> None:
        self.turns = iter(turns)
        self.model = "scripted"

    def act(self, messages, tools, state, ctx):
        return next(self.turns, None)


def test_context_call_start_is_as_of_minus_days():
    args = {"ticker": "AKBNK", "start": COPIED_START, "end": AS_OF}
    run, record = po.normalize_context(TECHNICALS, "calculate_indicators", args, AS_OF)
    assert TECHNICAL_CONTEXT_DAYS == 101
    assert run == {**args, "start": "2025-03-21"}
    assert record["start"]["model"] == COPIED_START and record["start"]["harness"] == "2025-03-21"


def test_already_normalized_or_testing_calls_are_untouched():
    good = {"ticker": "AKBNK", "start": "2025-03-21", "end": AS_OF}
    assert po.normalize_context(TECHNICALS, "calculate_indicators", good, AS_OF) == (good, None)
    other = {"ticker": "AKBNK", "start": COPIED_START}
    assert po.normalize_context(TECHNICALS, "find_support_resistance", other, AS_OF) == (
        other,
        None,
    )
    events = {"ticker": "AKBNK", "start": "2024-01-01", "event_type": "bb_lower_touch"}
    assert po.normalize_context(EVENTS, "detect_reversal_events", events, AS_OF) == (events, None)
    general = PLANS["general_descriptive"].states[0]  # çağrı sorunun cevabıdır: dokunulmaz
    assert po.normalize_context(general, "calculate_indicators", other, AS_OF) == (other, None)


def test_engine_runs_copied_start_without_invalid_range():
    """as_of 2025-06-30: kopyalanan başlangıç normalize edilmeden INVALID_RANGE verirdi."""
    copied = {"ticker": "AKBNK", "start": COPIED_START, "end": AS_OF}
    raw = call_tool("calculate_indicators", {**copied, "as_of": AS_OF})
    assert [w["code"] for w in raw["warnings"]] == ["INVALID_RANGE"]
    question = (
        "AKBNK hissesinin 01.01.2024 – 30.06.2025 arasında alt Bollinger bandı dokunuşlarını "
        "incele: toplam olay sayısı ve 5 günlük başarı."
    )
    model = Scripted([Turn(tool="calculate_indicators", arguments=copied), Turn(text="TAMAM")])
    result = engine.run(question, model, "D", "normalize-test", as_of=AS_OF)
    call = result["calls"][0]
    assert call["name"] == "calculate_indicators" and call["code"] is None
    assert call["model_arguments"]["start"] == COPIED_START
    assert call["arguments"]["start"] == "2025-03-21"
    assert call["harness_normalized"]["start"]["harness"] == "2025-03-21"
    assert "CALCULATE_TECHNICALS" not in result["failed_states"]  # durum tamamlandı


def test_default_model_is_fine_tuned_and_run_records_model():
    from bist.harness import llm

    assert llm.DEFAULT_MODEL == "bist-ft"
    assert llm.BASE_MODEL == "qwen3:4b-instruct-2507-q4_K_M"
    model = Scripted([])
    result = engine.run("AKBNK hissesinin son 20 günlük RSI değeri nedir?", model, "D", "m", AS_OF)
    assert result["model"] == "scripted"
