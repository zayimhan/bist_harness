"""H1–H3 (docs/harness.md "Harness düzeltmesi H1–H3"): örüntü ve kur çıkarımı, sorudan örüntü
yokken geçersiz örüntüde açık düzeltme turu. Sorular param_set_v2 Q03/Q04/Q05/Q20 ve kural başına
sentetik cümleler; param_set_v3 cümlesi kullanılmaz."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bist.harness import engine
from bist.harness import format as fm
from bist.harness.params import extract_params
from bist.harness.router import fx_of, route

ROOT = Path(__file__).resolve().parents[1]
V2 = {
    d["id"]: d
    for d in map(json.loads, (ROOT / "eval/param_set_v2.jsonl").read_text("utf-8").splitlines())
}


def pattern_of(question: str) -> dict | None:
    return extract_params(question, "weekday_pattern").get("pattern")


@pytest.mark.parametrize("qid", ["Q03", "Q04", "Q05"])
def test_param_set_v2_patterns(qid):
    row = V2[qid]
    assert pattern_of(row["question"]) == row["tool_mapping"]["pattern"]


@pytest.mark.parametrize(
    ("question", "signs"),
    [
        (
            "EREGL'de hafta başı üç gün yükselip haftanın son iki günü düşen haftalar var mı?",
            "UUUDD",
        ),
        (
            "Did TUPRS rise in the first three days of the week and fall in the last two days of "
            "the week?",
            "UUUDD",
        ),  # fmt: skip
        ("Hafta sonu THYAO yükselir mi?", None),  # sayısız "hafta sonu" blok değil
        ("When KCHOL gains on Monday, does it pull back on Tuesday?", "UDAAA"),
        ("ASELS pazartesi yükselince salı kazancını geri veriyor mu?", "UDAAA"),
    ],
)
def test_blocks_directions_and_boundaries(question, signs):
    got = pattern_of(question)
    if signs is None:
        assert got is None or got.get("type") != "week_sequence"
    else:
        assert got["type"] == "week_sequence" and got["signs"] == signs


@pytest.mark.parametrize(
    ("question", "m"),
    [
        ("FROTO üç gün üst üste düştükten sonra ertesi gün yükseliyor mu?", 1),
        ("FROTO art arda üç gün düşünce takip eden iki günde ne oluyor?", 2),
        ("After 3 consecutive down days, what does FROTO do the following day?", 1),
        ("After FROTO fell 3 days in a row, how did it do over the subsequent 4 sessions?", 4),
    ],
)
def test_following_days(question, m):
    assert pattern_of(question)["m"] == m


@pytest.mark.parametrize(
    ("question", "fx"),
    [
        (V2["Q20"]["question"], "eurtry"),
        ("EUR/TL yükselirken THYAO ne yaptı?", "eurtry"),
        ("EUR-TRY ile TUPRS ilişkisi var mı?", "eurtry"),
        ("Avronun yükseldiği haftalarda FROTO", "eurtry"),
        ("When the € strengthens, how does FROTO react?", "eurtry"),
        ("How did European markets and the dollar affect FROTO?", "usdtry"),  # Europe EUR değil
        ("USD-TRY ve EUR/TRY birlikte", None),  # iki kur: tek kur yok
    ],
)
def test_fx_spellings(question, fx):
    assert fx_of(question) == fx


def test_fx_spelling_is_macro_signal():
    assert route("Avro yükselirken FROTO piyasayı geçiyor mu?").question_type == "macro_relation"


class InvalidThenValid:
    """Önce şemada geçersiz örüntü, sonra geçerli örüntü çağıran betikli model."""

    model = "scripted"

    def __init__(self, second: dict) -> None:
        self.calls = [{"type": "weekday_effect", "day": "Mon"}, second]

    def act(self, messages, tools, state, ctx):
        if tools and self.calls:
            pattern = self.calls.pop(0)
            args = {"ticker": "THYAO", "pattern": pattern,
                    "in_sample": {"start": "2024-01-01", "end": "2026-09-10"}}  # fmt: skip
            return engine.Turn(tool="test_weekday_pattern", arguments=args)
        if tools:
            return engine.Turn(text=fm.WORDS["en"].done)
        return engine.Turn(
            text="Short answer: see E2.\nEvidence:\n- E2\nWarnings: NONE\nLabel: WATCH"
        )


@pytest.mark.skipif(not (ROOT / "data/raw/prices").exists(), reason="veri yok")
def test_invalid_pattern_without_question_pattern_gets_explicit_fix():
    question = "Is there anything unusual about THYAO's Mondays?"
    assert pattern_of(question) is None  # Sorudan örüntü yok: ENTITY_MISMATCH denetlenemez
    result = engine.run(question, InvalidThenValid({"type": "weekday_effect"}), "D", "t",
                        fmt=fm.FORMAT_V3)  # fmt: skip
    retry = next(m["content"] for m in result["messages"]
                 if m["role"] == "user" and "retries left" in m["content"])  # fmt: skip
    assert "Valid pattern forms" in retry and "Extra inputs" in retry
    assert "with the fix in the error message" not in retry  # genel satırın yerine
    assert [c["code"] for c in result["calls"]] == ["INVALID_PARAMS", None]


@pytest.mark.skipif(not (ROOT / "data/raw/prices").exists(), reason="veri yok")
def test_invalid_pattern_twice_gives_template():
    question = "Is there anything unusual about THYAO's Mondays?"
    model = InvalidThenValid({"type": "weekday_effect", "day": "Tue"})
    result = engine.run(question, model, "D", "t", fmt=fm.FORMAT_V3)
    assert result["failed_states"] and result["delivered_reason"] == "template"
