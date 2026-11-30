"""H4 (docs/harness.md): ENTITY_MISMATCH sonrası tekrar mesajında tam düzeltilmiş çağrı JSON'u."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bist.harness import engine
from bist.harness import format as fm
from bist.harness import policy as po
from bist.harness.plans import PLANS

ROOT = Path(__file__).resolve().parents[1]
QUESTION = (
    "EREGL'de 01.01.2024 – 31.12.2025 döneminde pazartesi ve salı düşüş, ardından çarşamba, "
    "perşembe ve cuma yükseliş örüntüsü var mı? 01.01.2026 – 10.09.2026'da da sürüyor mu?"
)
WRONG = {"ticker": "EREGL", "pattern": {"type": "weekday_effect", "days": ["Monday"]},
         "in_sample": {"start": "2024-01-01", "end": "2025-12-31"},
         "out_of_sample": {"start": "2026-01-01", "end": "2026-09-10"},
         "as_of": "2026-09-10"}  # fmt: skip


def test_corrected_call_merges_model_arguments():
    spec = next(s for s in PLANS["weekday_pattern"].states if s.name == "RUN_BACKTEST")
    expected = {"ticker": "EREGL", "pattern": {"type": "week_sequence", "signs": "DDUUU"}}
    call = po.corrected_call(spec, "test_weekday_pattern", WRONG, expected)
    assert call == {**{k: v for k, v in WRONG.items() if k != "as_of"},
                    "pattern": {"type": "week_sequence", "signs": "DDUUU"}}  # fmt: skip
    # soruda olmayan örneklem dışı dönem çıkarılır; çelişki yoksa None
    no_oos = {**expected, "in_sample": WRONG["in_sample"], "out_of_sample": {}}
    fixed = po.corrected_call(spec, "test_weekday_pattern", WRONG, no_oos)
    assert "out_of_sample" not in fixed
    assert po.corrected_call(spec, "test_weekday_pattern", {**WRONG, **call}, expected) is None


class Scripted:
    model = "scripted"

    def __init__(self, calls):
        self.calls = list(calls)

    def act(self, messages, tools, state, ctx):
        if tools and self.calls:
            return engine.Turn(tool="test_weekday_pattern", arguments=self.calls.pop(0))
        if tools:
            return engine.Turn(text=fm.WORDS["tr"].done)
        return engine.Turn(text="Kısa cevap: E2.\nKanıt:\n- E2\nUyarılar: YOK\nEtiket: WATCH")


def _retry(result):
    return next(m["content"] for m in result["messages"]
                if m["role"] == "user" and "tekrar hakkı: 1" in m["content"])  # fmt: skip


@pytest.mark.skipif(not (ROOT / "data/raw/prices").exists(), reason="veri yok")
@pytest.mark.parametrize("fmt", [fm.FORMAT_VERSION, fm.FORMAT_V3])
def test_retry_message_has_full_corrected_call_and_it_runs(fmt):
    args = {k: v for k, v in WRONG.items() if k != "as_of"}
    first = engine.run(QUESTION, Scripted([args, args]), "D", "t", fmt=fmt)
    head = "Düzeltilmiş çağrı (aynen kullan): test_weekday_pattern "
    line = next(x for x in _retry(first).splitlines() if x.startswith(head))
    corrected = json.loads(line.split("test_weekday_pattern ", 1)[1])
    assert corrected["pattern"] == {"type": "week_sequence", "signs": "DDUUU"}
    assert corrected["in_sample"] == args["in_sample"] and "as_of" not in corrected
    assert first["delivered_reason"] == "template"  # aynı argüman: yine A2
    second = engine.run(QUESTION, Scripted([args, corrected]), "D", "t", fmt=fmt)
    assert [c["code"] for c in second["calls"]] == [po.ENTITY_MISMATCH, None]
    assert second["calls"][1]["eid"]
