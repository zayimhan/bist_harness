"""eval/run_step_eval.py: karar noktası sınıflaması ve tekrar turu tespiti (Faz 7.3)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))

step = pytest.importorskip("run_step_eval")


@pytest.fixture(scope="module")
def rows() -> list[dict]:
    return step.load_jsonl(step.DATA)


def test_every_row_has_a_target_type(rows):
    types = {step.target_type(r) for r in rows}
    assert types <= {"call", "stop", "answer"}
    answers = [r for r in rows if step.target_type(r) == "answer"]
    assert all(r["state"] == "GENERATE_EXPLANATION" for r in answers)


def test_retry_turn_once_per_call_error_conversation(rows):
    """Bilinçli çağrı hatası olan her konuşmada tam bir tekrar turu; ideal konuşmada hiç yok."""
    retry = [r for r in rows if step.target_type(r) == "call" and step.failed_call(r["messages"])]
    with_error = {r["id"].split("#")[0] for r in rows if r["variant"].startswith("call:")}
    assert sorted(r["id"].split("#")[0] for r in retry) == sorted(with_error)
    for r in retry:  # hedef düzeltilmiş çağrıdır: başarısız argümanlardan farklı
        target = dict(r["target"]["tool_calls"][0]["function"]["arguments"])
        assert target != step.failed_call(r["messages"])
