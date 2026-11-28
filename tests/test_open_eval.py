"""eval/run_open_eval.py: golden'sız PDF metrikleri; öğretmen (ideal) koşusu ihlalsiz."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from bist import config

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))
sys.path.insert(0, str(ROOT / "tests"))

import run_open_eval as ro  # noqa: E402

from test_harness_format import scenario_by_id  # noqa: E402

NEEDED = [config.MACRO_DIR / "usdtry.parquet", config.PRICE_DIR / "MAVI.parquet"]


@pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")
@pytest.mark.parametrize("lang", ["tr", "en"])
def test_ideal_run_has_no_violations(lang):
    from bist.harness import engine, teacher

    scenario = scenario_by_id("S2", lang)
    result = engine.run(scenario["question"], teacher.ScriptedModel(scenario), "D", "S2")
    row = {"expected_type": "weekday_pattern", "advice_requested": False}
    m = ro.measure(result, row)
    assert m["type_ok"] and m["advice_ok"] and m["label_allowed"]
    assert not (m["unsupported"] or m["invalid_calls"] or m["unsupported_conclusion"])
    assert not (m["label_forbidden"] or m["must_not"] or m["look_ahead"] or m["rejected"])
    wrong = ro.measure(result, {"expected_type": "macro_relation", "advice_requested": True})
    assert not wrong["type_ok"] and not wrong["advice_ok"]
