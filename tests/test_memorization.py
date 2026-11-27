"""eval/run_memorization.py: sayı anahtarı ve eğitim hedefi sayı kümesi (Faz 7.5)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))

import run_memorization as mem  # noqa: E402


def test_values_follow_language_and_four_significant_digits():
    assert mem.values("0,62841", "tr") == {"0.6284"}
    assert mem.values("0.62841", "en") == {"0.6284"}
    assert mem.values("−5,5", "tr") == {"5.5"}


def test_target_text_includes_call_arguments():
    target = {
        "content": "",
        "tool_calls": [{"function": {"name": "x", "arguments": {"window": 20}}}],
    }
    assert "20" in mem.target_text(target)


def test_measure_counts_unsupported_in_train(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    record = {"model": "m", "lang": "tr", "unsupported": ["1,25", "9.999,5"]}
    (run / "raw.jsonl").write_text(json.dumps(record) + "\n", encoding="utf-8")
    out = mem.measure(run, None, {"1.25"})
    assert out["m"]["unsupported"] == 2 and out["m"]["in_train"] == 1
