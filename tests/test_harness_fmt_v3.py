"""harness_fmt_v3 (bist-ft2, docs/finetune_v2_design.md §4): "Sorudan" bölümünde sorudan
çıkarılan araç parametreleri; yalnız durumun aracına ait alanlar. Sorular değerlendirme
setlerinden değildir."""

from __future__ import annotations

import pytest

from bist import config
from bist.harness import engine
from bist.harness import format as fm
from bist.harness.engine import Turn
from bist.harness.params import extract_params
from bist.harness.plans import PLANS
from bist.tools.core.view import estimate_tokens

AS_OF = "2026-09-10"
NEEDED = [config.PRICE_DIR / "THYAO.parquet", config.MACRO_DIR / "usdtry.parquet"]
needs_data = pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")


def test_lines_only_for_the_states_tools():
    expected = {"event_type": "rsi_trough", "conditions": ["high_volume"], "horizons": [3, 10],
                "pattern": {"type": "weekday_effect"}, "fx": "eurtry"}  # fmt: skip
    events = fm.question_lines(expected, ("detect_reversal_events", "run_backtest"), "tr")
    assert events == ["Olay: rsi_trough", "Koşullar: high_volume", "Ufuklar: 3, 10"]
    assert fm.question_lines(expected, ("calculate_indicators",), "tr") == []
    assert fm.question_lines(expected, ("get_macro_context",), "en") == ["Currency: eurtry"]
    weekday = fm.question_lines(expected, ("test_weekday_pattern",), "en")
    assert weekday == ['Pattern: {"type": "weekday_effect"}']


def test_strategy_line_carries_event_and_hold():
    expected = extract_params(
        "Backtest a strategy that buys ASELS after an RSI trough and holds for 5 days.",
        "technical_reversal",
    )
    lines = fm.question_lines(expected, ("detect_reversal_events", "run_backtest"), "en")
    assert "Strategy: reversal_event (event_type=rsi_trough, hold 5)" in lines


def test_macro_context_only_says_do_not_give_ticker():
    lines = fm.question_lines({"ticker": {}, "fx": {}}, ("get_macro_context",), "tr")
    assert lines == ["ticker ve fx verme (kur ilişkisi sınanmaz)."]


def test_state_message_stays_short():
    spec = PLANS["technical_reversal"].states[1]
    context = ["Sorudan (argümanlarda kullan):", "Hisse: ASELS", "Dönem: 2024-01-01 – 2026-09-10",
               *fm.question_lines({"event_type": "supertrend_flip_down",
                                   "conditions": ["below_cloud", "high_volume"],
                                   "horizons": [1, 5, 10]}, spec.tools, "tr"),
               "Analiz tarihi: 2026-09-10"]  # fmt: skip
    assert estimate_tokens(fm.state(2, 3, spec, context=context)["content"]) <= 200


class Scripted:
    def __init__(self, turns) -> None:
        self.turns, self.model = iter(turns), "scripted"

    def act(self, messages, tools, state, ctx):
        return next(self.turns, None)


@needs_data
def test_engine_v3_adds_lines_and_v2_does_not():
    question = "THYAO'da salı günleri diğer günlerden farklı mı?"
    v3 = engine.run(question, Scripted([]), "D", "t", AS_OF, fmt=fm.FORMAT_V3)
    v2 = engine.run(question, Scripted([]), "D", "t", AS_OF, fmt=fm.FORMAT_V2)
    state = lambda r: next(m["content"] for m in r["messages"] if "[DURUM 1/" in m["content"])  # noqa: E731
    assert 'Örüntü: {"type": "weekday_effect"}' in state(v3)
    assert "Örüntü:" not in state(v2)
    assert v3["format"] == fm.FORMAT_V3
    _ = Turn
