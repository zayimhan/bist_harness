"""B3: desteklenmeyen istekte en yakın desteklenen analiz (docs/harness.md "B3").

Betikli model; sorular tarama turu ve param setlerinin cümleleri değildir.
"""

from __future__ import annotations

import pytest

from bist import config
from bist.harness import engine
from bist.harness import policy as po
from bist.harness import templates as tpl
from bist.harness.engine import Turn
from bist.harness.plans import PLANS
from bist.harness.router import route

AS_OF = "2026-09-10"
NEEDED = [config.PRICE_DIR / "THYAO.parquet", config.MACRO_DIR / "usdtry.parquet"]
needs_data = pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")


class Scripted:
    def __init__(self, turns) -> None:
        self.turns, self.model = iter(turns), "scripted"

    def act(self, messages, tools, state, ctx):
        return next(self.turns, None)


@pytest.mark.parametrize(
    ("question", "plan", "code"),
    [
        ("THYAO'nun F/K oranı kaç?", "nearest_fundamentals", "valuation_ratio"),
        ("Did ASELS rise after its golden cross?", "nearest_indicators", "ma_cross"),
        ("TCMB faiz artırdığında FROTO düşer mi?", "nearest_macro", "rate_decision_relation"),
        ("Does BIMAS outperform when inflation rises?", "nearest_macro", "inflation_relation"),
        ("TCMB faiz indirince bankalar yükselir mi?", "nearest_macro", "rate_decision_relation"),
    ],
)
def test_choose_plan_for_unsupported_requests(question, plan, code):
    assert tpl.choose_plan(route(question, AS_OF)) == (plan, code)


def test_supported_question_keeps_its_plan():
    r = route("THYAO'da cuma etkisi var mı?", AS_OF)
    assert tpl.choose_plan(r) == ("weekday_pattern", None)


def test_macro_context_must_not_get_ticker_or_fx():
    spec = PLANS["nearest_macro"].states[0]
    expected = {"ticker": {}, "fx": {}}
    hint = po.entity_mismatch(spec, "get_macro_context", {"ticker": "FROTO"}, expected)
    assert hint == "Sorudaki varlıkla çelişiyor. get_macro_context: ticker verme."
    en = po.entity_mismatch(spec, "get_macro_context", {"fx": "eurtry"}, expected, "en")
    assert en == "Conflicts with the entity in the question. get_macro_context: omit fx."
    assert po.entity_mismatch(spec, "get_macro_context", {"start": "2024-01-01"}, expected) is None


def test_note_goes_under_evidence_head():
    answer = "Kısa cevap: x.\nKanıt:\n- [E2 get_macro_context] y.\nUyarılar: —\nEtiket: WATCH"
    note = tpl.nearest_note("inflation_relation", "tr")
    assert note == ("- Not: Araçlar enflasyon ile hisse ilişkisini sınamıyor; aşağıdaki yalnız "
                    "makro bağlamdır (TÜFE, reel faiz), iddianın kanıtı değildir.")  # fmt: skip
    lines = tpl.insert_after_evidence_head(answer, note, "tr").splitlines()
    assert lines[1] == "Kanıt:" and lines[2] == note


@needs_data
def test_valuation_question_runs_fundamentals_and_adds_note():
    call = Turn(tool="get_fundamental_metrics", arguments={"ticker": "THYAO"})
    answer = "Kısa cevap: x.\nKanıt:\n- y.\nUyarılar: —\nEtiket: WATCH"
    result = engine.run("THYAO'nun F/K oranı kaç?", Scripted([call, Turn(text=answer)]), "D", "t",
                        AS_OF)  # fmt: skip
    assert [c["name"] for c in result["calls"]] == ["get_fundamental_metrics"]
    assert result["delivered_by"] == "model"
    assert "- Not: Araçlar değerleme oranlarını" in result["delivered"]
    # 1b: harness notu modelin çıktısından ayrı tutulur
    assert result["model_output"] == answer and "Not:" not in result["model_output"]
    assert len(result["harness_notes"]) == 1 and "değerleme" in result["harness_notes"][0]
    from bist.harness import cli

    shown = cli.report(result, "x", 1.0, False)
    assert cli.NOTE_LABEL in shown and cli.HARNESS_LABEL not in shown
    assert "POTENTIAL" not in " ".join(result["gate"]["labels"]["labels"])  # aday etiket yok


@needs_data
def test_macro_plan_rejects_ticker_then_runs_context_only():
    turns = [Turn(tool="get_macro_context", arguments={"ticker": "FROTO"}),
             Turn(tool="get_macro_context", arguments={}),
             Turn(text="Kısa cevap: x.\nKanıt:\n- y.\nUyarılar: —\nEtiket: WATCH")]  # fmt: skip
    result = engine.run("TCMB faiz artırdığında FROTO düşer mi?", Scripted(turns), "D", "t", AS_OF)
    assert result["calls"][0]["code"] == "ENTITY_MISMATCH"
    assert result["calls"][1]["eid"] and not result["calls"][1]["code"]
    assert "- Not: Araçlar faiz kararı ile hisse ilişkisini sınamıyor" in result["delivered"]
