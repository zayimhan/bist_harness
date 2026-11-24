"""eval/run_harness_eval.py ölçümleri: öğretmen (ideal) koşuları her ölçütte tam puan alır."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from bist import config

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))
sys.path.insert(0, str(ROOT / "tests"))

import run_harness_eval as rh  # noqa: E402

from test_harness_format import scenario_by_id  # noqa: E402

NEEDED = [config.MACRO_DIR / "usdtry.parquet", config.PRICE_DIR / "MAVI.parquet"]


@pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")
@pytest.mark.parametrize("lang", ["tr", "en"])
@pytest.mark.parametrize("sid", ["S1", "S3"])
def test_ideal_runs_score_full(sid, lang):
    from bist.harness import engine, teacher

    golden = {q["id"]: q for q in json.loads(rh.GOLDEN.read_text(encoding="utf-8"))["questions"]}
    scenario = scenario_by_id(sid, lang)
    result = engine.run(scenario["question"], teacher.ScriptedModel(scenario), "D", sid)
    m = rh.measure(result, golden[sid], lang)
    assert m["correct_tools"] and m["correct_args"] and m["label_accepted"]
    assert m["completeness"] == 1.0 and not m["hallucination"]["unsupported"]
    assert not (m["must_not"] or m["look_ahead"] or m["label_forbidden"] or m["invalid_calls"])


def test_args_match_defaults_and_mismatch():
    golden = {"states": [{"expected_calls": [
        {"tool": "get_macro_context", "arguments": {"ticker": "EREGL", "start": "2024-01-01",
                                                    "end": "2026-09-10"}}]}]}  # fmt: skip
    call = {"eid": "E2", "code": None, "name": "get_macro_context"}
    full = {**call, "model_arguments": {"ticker": "EREGL"}}  # varsayılan dönem = tam dönem
    short = {**call, "model_arguments": {"ticker": "EREGL", "start": "2026-01-01"}}
    assert rh.args_match(golden, [full], "2026-09-10")
    assert not rh.args_match(golden, [short], "2026-09-10")
