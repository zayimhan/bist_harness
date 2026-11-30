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
import lang_check  # noqa: E402

DATA = ROOT / "finetune" / "data_v2"
has_data = pytest.mark.skipif(not (DATA / "train.jsonl").exists(), reason="veri üretilmedi")


def test_quotas_sum_to_scenarios():
    assert sum(b2.SUBTYPE_QUOTAS.values()) == b2.SCENARIOS["train"]
    for total in b2.SCENARIOS.values():
        assert sum(b2.quotas(total).values()) == total
    assert b2.quotas(b2.SCENARIOS["train"]) == b2.SUBTYPE_QUOTAS


def test_every_subtype_in_every_split():
    """Oransal küçültme hiçbir alt türü 0'a yuvarlamaz; en yakın analiz eğitimde en az 6."""
    for total in b2.SCENARIOS.values():
        assert min(b2.quotas(total).values()) >= 1
    for sub in ("nearest_valuation", "nearest_ma_cross", "nearest_rate", "nearest_inflation"):
        assert b2.SUBTYPE_QUOTAS[sub] >= 6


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


# bist-ft2 eğitiminden sonra yazılan setler -> bilinen örtüşme (2026-11-30: param_set_v3 R12, 8-gram
# "işlem gününde grubun en gerisinde kalan hisse hangisi"; set değiştirilmedi, rapora yazılır).
POST_TRAINING_SETS = {"param_set_v3.jsonl": {"R12"}}


@has_data
def test_post_training_sets_known_overlap():
    data = [r for name in ("train", "val", "test") for r in _rows(name)]
    questions = {r["question"].strip().lower() for r in data}
    grams = set().union(*(_grams(r["question"]) for r in data))
    for name, known in POST_TRAINING_SETS.items():
        rows = [json.loads(x) for x in (ROOT / "eval" / name).read_text("utf-8").splitlines()]
        assert not any(r["question"].strip().lower() in questions for r in rows), name
        assert {r["id"] for r in rows if _grams(r["question"]) & grams} == known, name


@has_data
def test_questions_do_not_overlap_evaluation_sets():
    paths = [p for p in ROOT.glob("eval/questions/*.jsonl") if not p.name.startswith("test_")]
    paths += list(ROOT.glob("eval/router_set_*.jsonl"))
    paths += [p for p in ROOT.glob("eval/param_set_*.jsonl") if p.name not in POST_TRAINING_SETS]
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


@has_data
def test_taught_answers_language_is_clean():
    """EN cevapta Türkçe gün/karakter/sözcük yok, TR cevapta İngilizce yok; sayı-ad uyumu
    (lang_check; kodlar ve alan adları hariç)."""
    bad = {}
    for name in ("train", "val", "test"):
        for row in _rows(name):
            if row["state"] == "GENERATE_EXPLANATION":
                found = lang_check.problems(row["target"]["content"], row["lang"])
                if found:
                    bad[row["id"]] = found
    assert bad == {}, list(bad.items())[:5]


@has_data
def test_every_subtype_present_in_every_split():
    for name in ("train", "val", "test"):
        subs = {row["subtype"] for row in _rows(name)}
        assert subs == set(b2.SUBTYPE_QUOTAS), (name, set(b2.SUBTYPE_QUOTAS) - subs)
