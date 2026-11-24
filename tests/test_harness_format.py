"""harness_fmt_v1: şablon token sınırları ve S1 betikli konuşmasının altın dosyayla aynılığı."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bist import config
from bist.harness import format as fm
from bist.harness.plans import PLANS
from bist.tools.core.view import estimate_tokens

ROOT = Path(__file__).resolve().parents[1]
GOLDEN_DIR = ROOT / "tests" / "golden" / "harness_fmt_v1"
NEEDED = [config.MACRO_DIR / "usdtry.parquet", config.PRICE_DIR / "MAVI.parquet"]


def test_template_token_limits():
    assert estimate_tokens(fm.SYSTEM_PROMPT) <= 400
    for plan in PLANS.values():
        n = len(plan.states) + 1
        for k, spec in enumerate(plan.states, start=1):
            for msg in (fm.state(k, n, spec), fm.state(k, n, spec, retry_of="E9")):
                assert estimate_tokens(msg["content"]) <= 120, spec.name
    gate = {
        "gate": "PASS_WITH_WARNINGS",
        "eids": "E1–E7",
        "labels": {
            "labels": ["WATCH", "INVESTIGATE"],
            "forbidden": ["POTENTIAL_CATCH_UP_CANDIDATE", "TECHNICAL_REVERSAL_CANDIDATE",
                          "FUNDAMENTAL_IMPROVEMENT_CANDIDATE"],
            "reasons": ["karar p'si 0,1111 ≥ 0,05", "BELOW_MONEY_MARKET"],
        },
        "required_warnings": ["BELOW_MONEY_MARKET", "PERIOD_NOT_YET_REPORTED"],
    }  # fmt: skip
    assert estimate_tokens(fm.explanation(5, 5, gate)["content"]) <= 150


def test_tr_num():
    assert fm.tr_num(-0.0624, 4) == "−0,0624" and fm.tr_num(0.0624, 4) == "0,0624"


SCENARIO_IDS = [
    json.loads(line)["id"]
    for line in (ROOT / "eval/teacher/teacher_v1.jsonl").read_text("utf-8").splitlines()
]


def scenario_by_id(sid: str) -> dict:
    questions = {
        d["id"]: d["question"]
        for d in map(
            json.loads, (ROOT / "eval/questions/sample_v2.jsonl").read_text("utf-8").splitlines()
        )
    }
    for line in (ROOT / "eval/teacher/teacher_v1.jsonl").read_text("utf-8").splitlines():
        row = json.loads(line)
        if row["id"] == sid:
            return {**row, "question": questions[row["ref"]]}
    raise KeyError(sid)


@pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")
@pytest.mark.parametrize("sid", SCENARIO_IDS)
def test_teacher_conversation_matches_golden(sid):
    from bist.harness import teacher

    conversation = teacher.run(scenario_by_id(sid))
    public = {k: v for k, v in conversation.items() if not k.startswith("_")}
    expected = json.loads((GOLDEN_DIR / f"{sid}.json").read_text(encoding="utf-8"))
    assert json.loads(json.dumps(public, ensure_ascii=False)) == expected
    checks = conversation["validations"]
    assert checks[-1]["ok"], checks[-1]  # son (öğretilen) cevap doğrulayıcıdan geçer
    if sid.endswith("-fix"):
        assert len(checks) == 2 and not checks[0]["ok"] and checks[0]["hard"]
        assert any(m["content"].startswith("[DÜZELT]") for m in conversation["messages"])
    else:
        assert len(checks) == 1
    if sid.endswith("-retry"):
        assert conversation["invalid_calls"] == ["INVALID_PARAMS"]
        assert any(not d["train"] for d in conversation["decisions"])
    assert conversation["failed_states"] == []
    examples = teacher.training_examples(conversation)
    assert all(e["target"]["role"] == "assistant" for e in examples)
    assert examples[-1]["tools"] == [] and examples[-1]["state"] == "GENERATE_EXPLANATION"
