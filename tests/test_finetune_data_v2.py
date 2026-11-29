"""bist-ft2 verisi (finetune/data_v2): kotalar, biçim, B8 bütçesi, değerlendirme
sorularıyla örtüşme."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "finetune"))
sys.path.insert(0, str(ROOT / "eval" / "teacher"))

import build_data_v2 as b2  # noqa: E402

DATA = ROOT / "finetune" / "data_v2"
has_data = pytest.mark.skipif(not (DATA / "train.jsonl").exists(), reason="veri üretilmedi")


def test_quotas_sum_to_scenarios():
    assert sum(b2.SUBTYPE_QUOTAS.values()) == b2.SCENARIOS["train"]
    for total in b2.SCENARIOS.values():
        assert sum(b2.quotas(total).values()) == total
    assert b2.quotas(180) == b2.SUBTYPE_QUOTAS


def _rows(name: str) -> list[dict]:
    return [json.loads(x) for x in (DATA / f"{name}.jsonl").read_text("utf-8").splitlines()]


@has_data
def test_format_and_answer_budget():
    for name in ("train", "val", "test"):
        for row in _rows(name):
            assert row["format"] == "harness_fmt_v3", row["id"]
            assert row["tokens"] <= b2.MAX_TOKENS
            if row["state"] == "GENERATE_EXPLANATION":
                assert row["tokens"] - row["prompt_tokens"] <= b2.MAX_ANSWER_TOKENS + 8, row["id"]


def _grams(text: str, n: int = 8) -> set[tuple[str, ...]]:
    words = re.findall(r"\w+", text.lower())
    return {tuple(words[i : i + n]) for i in range(len(words) - n + 1)}


@has_data
def test_questions_do_not_overlap_evaluation_sets():
    paths = [p for p in ROOT.glob("eval/questions/*.jsonl") if not p.name.startswith("test_")]
    paths += list(ROOT.glob("eval/router_set_*.jsonl")) + list(ROOT.glob("eval/param_set_*.jsonl"))
    paths += [ROOT / "eval" / "scan_set_v1.jsonl"]
    evaluation = [json.loads(line)["question"] for path in paths
                  for line in path.read_text("utf-8").splitlines() if line]  # fmt: skip
    grams = set().union(*(_grams(q) for q in evaluation))
    questions = {q.strip().lower() for q in evaluation}
    hits = set()
    for name in ("train", "val", "test"):
        for row in _rows(name):
            q = row["question"]
            if q.strip().lower() in questions or _grams(q) & grams:
                hits.add(row["id"])
    assert hits == set(), sorted(hits)[:5]
