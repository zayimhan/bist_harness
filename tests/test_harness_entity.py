"""Sınama çağrısında varlık uyuşmazlığı ENTITY_MISMATCH (docs/harness.md; 2026-11-28 kararı).

Betikli model; sorular router_set_v3 cümleleri değildir.
"""

from __future__ import annotations

from bist.harness import engine
from bist.harness import policy as po
from bist.harness.engine import Turn
from bist.harness.plans import PLANS
from bist.harness.router import fx_of

AS_OF = "2026-09-10"
MACRO = PLANS["macro_relation"].states[0]
SECTOR_MACRO = PLANS["sector_catch_up"].states[2]  # LOAD_MACRO_CONTEXT: bağlam çağrısı


class Scripted:
    def __init__(self, turns: list[Turn]) -> None:
        self.turns = iter(turns)
        self.model = "scripted"

    def act(self, messages, tools, state, ctx):
        return next(self.turns, None)


def macro(**arguments) -> Turn:
    return Turn(tool="get_macro_context", arguments={"start": "2024-01-01", **arguments})


def test_fx_of_single_currency_only():
    assert fx_of("Euro/TL yükselince TOASO kazanır mı?") == "eurtry"
    assert fx_of("Dolar yükselince FROTO piyasayı yener mi?") == "usdtry"
    assert fx_of("When the lira weakens, does EREGL outperform?") is None
    assert fx_of("Dolar ve euro birlikte yükselirse ARCLK ne yapar?") is None


def test_entity_mismatch_hint_and_scope():
    hint = po.entity_mismatch(MACRO, "get_macro_context", {}, {"ticker": "TOASO", "fx": "eurtry"})
    assert (
        hint
        == "Sorudaki varlıkla çelişiyor. get_macro_context: ticker=TOASO ver; fx=eurtry kullan."
    )
    en = po.entity_mismatch(
        MACRO, "get_macro_context", {"ticker": "TOASO"}, {"ticker": "TOASO", "fx": "eurtry"}, "en"
    )
    assert en == "Conflicts with the entity in the question. get_macro_context: use fx=eurtry."
    ok = {"ticker": "TOASO", "fx": "eurtry"}
    assert (
        po.entity_mismatch(MACRO, "get_macro_context", ok, {"ticker": "TOASO", "fx": "eurtry"})
        is None
    )
    # usdtry aracın varsayılanı: fx verilmemesi dolar sorusunda çelişki değildir
    assert (
        po.entity_mismatch(
            MACRO, "get_macro_context", {"ticker": "X"}, {"ticker": "X", "fx": "usdtry"}
        )
        is None
    )
    # router varlığı yoksa / bağlam çağrısında tetiklenmez
    assert po.entity_mismatch(MACRO, "get_macro_context", {}, {}) is None
    assert (
        po.entity_mismatch(
            SECTOR_MACRO, "get_macro_context", {}, {"ticker": "TOASO", "fx": "eurtry"}
        )
        is None
    )


def test_engine_mismatch_is_not_run_and_gets_one_corrected_retry():
    question = "Euro/TL yükseldiğinde TOASO hissesi piyasayı yeniyor mu?"
    model = Scripted([macro(ticker="TOASO"), macro(ticker="TOASO", fx="eurtry")])
    result = engine.run(question, model, "D", "entity-1", AS_OF)
    first, second = result["calls"][:2]
    assert first["code"] == po.ENTITY_MISMATCH and "eid" not in first  # çalıştırılmadı
    assert second["code"] is None and second["eid"]
    assert second["model_arguments"]["fx"] == "eurtry"  # argüman harness'çe değiştirilmedi
    texts = [m["content"] for m in result["messages"]]
    assert any("ENTITY_MISMATCH" in t and "fx=eurtry kullan" in t for t in texts)
    assert "LOAD_MACRO_CONTEXT" not in result["failed_states"]
    assert result["invalid_calls"] == [po.ENTITY_MISMATCH]


def test_engine_same_arguments_again_fails_the_state():
    question = "Dolar yükselince FROTO piyasayı yener mi?"
    model = Scripted([macro(), macro()])  # hisse yok, aynen tekrar
    result = engine.run(question, model, "D", "entity-2", AS_OF)
    codes = [c["code"] for c in result["calls"]]
    assert codes == [po.ENTITY_MISMATCH, po.REPEATED_ARGUMENTS]
    assert "LOAD_MACRO_CONTEXT" in result["failed_states"]


def test_engine_no_trigger_without_single_router_entity():
    """'lira' tek başına kur belirtmez; doğru hisseyle çağrı çalışır."""
    question = "When the lira weakens, does EREGL beat the market?"
    result = engine.run(question, Scripted([macro(ticker="EREGL")]), "D", "entity-3", AS_OF)
    assert result["calls"][0]["code"] is None and result["calls"][0]["eid"]


def test_engine_group_word_does_not_hide_single_ticker():
    """'steel stocks … EREGL': router grubu da bulur; tek hisse yine açıktır."""
    question = "People claim steel stocks rally when the dollar rises. Is that true for EREGL?"
    model = Scripted([macro(), macro(ticker="EREGL")])
    result = engine.run(question, model, "D", "entity-4", AS_OF)
    assert [c["code"] for c in result["calls"][:2]] == [po.ENTITY_MISMATCH, None]


def test_engine_pattern_mismatch_for_single_day_question():
    """Cuma sorusunda DDDUU kopyası çalıştırılmaz; weekday_effect ile düzeltilmiş çağrı çalışır."""
    question = (
        "EREGL'de 01.01.2024 – 31.12.2025 döneminde cuma günleri ortalamadan fazla yükseliş var mı?"
    )
    period = {"in_sample": {"start": "2024-01-01", "end": "2025-12-31"}}
    copied = {"ticker": "EREGL", "pattern": {"type": "week_sequence", "signs": "DDDUU"}, **period}
    fixed = {"ticker": "EREGL", "pattern": {"type": "weekday_effect"}, **period}
    model = Scripted([Turn(tool="test_weekday_pattern", arguments=copied),
                      Turn(tool="test_weekday_pattern", arguments=fixed)])  # fmt: skip
    result = engine.run(question, model, "D", "entity-5", AS_OF)
    first, second = result["calls"][:2]
    assert first["code"] == po.ENTITY_MISMATCH and "eid" not in first
    assert second["code"] is None and second["eid"]
    import json

    notes = [json.loads(m["content"]).get("message_tr", "")
             for m in result["messages"] if m["role"] == "tool"]  # fmt: skip
    assert any('pattern={"type": "weekday_effect"} ver' in n for n in notes)
