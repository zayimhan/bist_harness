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
GOLDEN = ROOT / "tests" / "golden" / "harness_fmt_v1_s1.json"
NEEDED = [config.MACRO_DIR / "usdtry.parquet", config.PRICE_DIR / "MAVI.parquet"]


def scenario(sid: str) -> dict:
    """eval/teacher/teacher_v1.jsonl senaryosu; soru sample_v2'den."""
    questions = {
        d["id"]: d["question"]
        for d in map(
            json.loads, (ROOT / "eval/questions/sample_v2.jsonl").read_text("utf-8").splitlines()
        )
    }
    for line in (ROOT / "eval/teacher/teacher_v1.jsonl").read_text("utf-8").splitlines():
        row = json.loads(line)
        if row["id"] == sid:
            return {**row, "question": questions[sid]}
    raise KeyError(sid)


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


@pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")
def test_s1_teacher_conversation_matches_golden():
    from bist.harness import teacher

    conversation = teacher.run(scenario("S1"))
    public = {k: v for k, v in conversation.items() if not k.startswith("_")}
    expected = json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert json.loads(json.dumps(public, ensure_ascii=False)) == expected
    examples = teacher.training_examples(conversation)
    assert [e["state"] for e in examples] == [
        "RUN_SECTOR_RELATIVE_ANALYSIS",
        "LOAD_FUNDAMENTALS",
        "LOAD_MACRO_CONTEXT",
        "RUN_BACKTEST",
        "GENERATE_EXPLANATION",
    ]
    assert all(e["target"]["role"] == "assistant" for e in examples)
    assert examples[-1]["tools"] == []
