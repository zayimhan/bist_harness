"""İki dillilik: sayı biçimi, şablon çevirileri, doğrulayıcı ve İngilizce öğretmen akışı."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from bist import config
from bist.harness import format as fm
from bist.harness.plans import PLANS
from bist.harness.validator import validate
from bist.tools.core import numbers as nb
from bist.tools.core.evidence import build_evidence_bundle

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval" / "teacher"))

import generator as gen  # noqa: E402

NEEDED = [config.MACRO_DIR / "usdtry.parquet", config.PRICE_DIR / "MAVI.parquet"]
real = pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")


@pytest.mark.parametrize(
    ("token", "lang", "expected"),
    [
        ("0,11", "tr", [0.11]),
        ("0.11", "en", [0.11]),
        ("6.424", "tr", [6424.0]),
        ("6,424", "en", [6424.0]),
        ("6,424", "tr", [6.424]),
        ("6.424", "en", [6.424]),
        ("1.234,56", "tr", [1234.56]),
        ("1,234.56", "en", [1234.56]),
    ],
)
def test_numbers_by_language(token, lang, expected):
    assert nb.candidates(token, lang) == pytest.approx(expected)


def test_evidence_bundle_reads_answer_language():
    envelopes = [{"tool": "x", "result": {"a": 0.11, "b": 6424.0}, "warnings": []}]
    tr = build_evidence_bundle(envelopes, "oran 0,11 ve tutar 6.424", lang="tr")["summary"]
    en = build_evidence_bundle(envelopes, "rate 0.11 and amount 6,424", lang="en")["summary"]
    assert tr["unsupported"] == [] and en["unsupported"] == []
    wrong = build_evidence_bundle(envelopes, "amount 6.424", lang="en")["summary"]
    assert wrong["unsupported"] == ["6.424"]


def test_every_plan_goal_and_label_reason_has_english():
    for plan in PLANS.values():
        for state in plan.states:
            assert fm.say(state.goal, "en") != state.goal
    for reason in ["karar p'si 0,1111 ≥ 0,05", "karar aracı (run_backtest) zarfı yok",
                   "LOW_SAMPLE", "gate INVESTIGATE",
                   "zorunlu durum başarısız: RUN_BACKTEST, LOAD_FUNDAMENTALS"]:  # fmt: skip
        fm.say(reason, "en")
    with pytest.raises(KeyError):
        fm.say("çevirisi olmayan metin", "en")
    assert fm.say("karar p'si 0,1111 ≥ 0,05", "en") == "decision p 0.1111 ≥ 0.05"


def test_english_system_prompt_and_messages():
    system = fm.system("2025-12-31", "en")["content"]
    assert "31.12.2025" in system and "Short answer:" in system and "DONE" in system
    spec = PLANS["technical_reversal"].states[0]
    assert fm.state(1, 3, spec, cont=True, lang="en")["content"].startswith("[STATE 1/3]")
    assert fm.correction(["x"], "en")["content"].startswith("[FIX]")


GATE = {
    "gate": "PASS",
    "labels": {"labels": ["WATCH", "INVESTIGATE"], "forbidden": ["POTENTIAL_CATCH_UP_CANDIDATE"]},
    "required_warnings": ["LOW_SAMPLE"],
}
RECORDS = [
    ("E1", {"tool": "run_backtest", "result": {"hit": 52.51}, "warnings": [], "gate": "PASS"})
]


def test_validator_english_answer():
    good = (
        "Short answer: The edge is not significant.\nEvidence:\n- [E1 run_backtest] hit rate "
        "52.51%.\nWarnings: LOW_SAMPLE; gate PASS\nLabel: WATCH"
    )
    assert validate(good, RECORDS, GATE, "", lang="en")["ok"]
    bad = good.replace("The edge", "The stock will definitely rise, you should buy now. The edge")
    check = validate(bad, RECORDS, GATE, "", lang="en")
    assert any("certainty" in p for p in check["hard"])
    assert any("advice" in p for p in check["hard"])
    # Türkçe başlıklı cevap İngilizce soruda biçim ihlalidir
    turkish = good.replace("Short answer:", "Kısa cevap:")
    assert validate(turkish, RECORDS, GATE, "", lang="en")["soft"]


@real
@pytest.mark.parametrize("sid", list(gen.GOLDEN_PARAMS))
def test_english_generated_conversations(sid):
    from dataclasses import replace

    base = replace(gen.GOLDEN_PARAMS[sid], lang="en")
    for params in gen.variants(base):
        conv = gen.run(params, sid)
        assert conv["route"]["lang"] == "en"
        assert conv["messages"][0]["content"].startswith("You are")
        checks = conv["validations"]
        assert checks[-1]["ok"], (params, checks[-1])
        assert conv["failed_states"] == []
        if params.answer_error:
            assert not checks[0]["ok"] and len(checks) == 2


@real
def test_english_s4_completion_sentence():
    from dataclasses import replace

    conv = gen.run(replace(gen.GOLDEN_PARAMS["S4"], lang="en"), "S4")
    final = conv["messages"][-1]["content"]
    assert (
        "Completion check: Q2 2026 disclosure on 05.08.2026; the 20-day horizon ended on "
        "01.09.2026, before the analysis date, completed." in final
    )


def test_failed_state_explanation_in_english():
    """base_v5 çökmesi: başarısız zorunlu durumun RISK_GATE gerekçesi İngilizce mesajda."""
    from bist.harness.risk_gate import risk_gate

    gate = risk_gate("macro_relation", [], False, ["LOAD_MACRO_CONTEXT"])
    text = fm.explanation(2, 2, gate, "en")["content"]
    assert "mandatory state failed: LOAD_MACRO_CONTEXT" in text
