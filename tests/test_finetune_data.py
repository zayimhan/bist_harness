"""Faz 5 (d): üretilen veri — determinizm, bölüm/sızıntı kuralları, örnek kurgusu.

Veri dosyası yoksa (finetune/data/*.jsonl üretilmemiş) veri testleri atlanır; determinizm testi
küçük bir üretimi iki kez koşar.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

from bist import config

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "finetune"))
sys.path.insert(0, str(ROOT / "eval" / "teacher"))

import splits as sp  # noqa: E402

DATA = ROOT / "finetune" / "data"
NEEDED = [config.MACRO_DIR / "usdtry.parquet", config.PRICE_DIR / "AKBNK.parquet"]
real = pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")
has_data = pytest.mark.skipif(not (DATA / "train.jsonl").exists(), reason="veri üretilmedi")


def _rows(name: str) -> list[dict]:
    return [json.loads(line) for line in (DATA / f"{name}.jsonl").read_text("utf-8").splitlines()]


@real
def test_generation_is_deterministic(tmp_path):
    import build_data

    a = build_data.build(limit=1, out=tmp_path / "a")
    b = build_data.build(limit=1, out=tmp_path / "b")
    assert a["files"] == b["files"] and a["examples"] == b["examples"]


@has_data
@pytest.mark.parametrize("name", list(sp.SPLITS))
def test_examples_respect_split_and_leak_rules(name):
    split = sp.SPLITS[name]
    rows = _rows(name)
    assert rows
    for row in rows:
        assert row["split"] == name and row["as_of"] in split.dates
        found = sp.symbols_in([row["messages"], row["target"]])
        assert not found & sp.EVAL_ONLY, (row["id"], found & sp.EVAL_ONLY)
        assert found <= split.allowed_symbols(), (row["id"], found - split.allowed_symbols())
        if row["kind"] == "sector_catch_up":
            assert row["question"]  # sektör sorusu yalnız izinli gruplarda (split.sector_groups)
        assert row["format"] == "harness_fmt_v2" and row["tokens"] <= 8192
        assert row["target"]["role"] == "assistant"


@has_data
def test_splits_are_disjoint_and_questions_unseen():
    stocks = {}
    for name in sp.SPLITS:
        found = set()
        for row in _rows(name):
            found |= sp.symbols_in([row["messages"], row["target"]]) - set(config.INDICES)
        stocks[name] = found
    assert not stocks["train"] & stocks["val"]
    assert not stocks["train"] & stocks["test"]
    assert not stocks["val"] & stocks["test"]

    def questions(paths) -> set[str]:
        return {json.loads(x)["question"].strip().lower()
                for path in paths for x in path.read_text("utf-8").splitlines()}  # fmt: skip

    # test_v1*: test bölümünün kendi soruları (Faz 7.4); yalnız eğitim/doğrulamada olmamalı.
    held = questions(ROOT.glob("eval/questions/test_*.jsonl"))
    evaluation = questions([*ROOT.glob("eval/router_set_*.jsonl"),
                            *(p for p in ROOT.glob("eval/questions/*.jsonl")
                              if not p.name.startswith("test_"))])  # fmt: skip
    for name in sp.SPLITS:
        for row in _rows(name):
            assert row["question"].strip().lower() not in evaluation
            if name != "test":
                assert row["question"].strip().lower() not in held


@has_data
def test_manifest_hashes_match_files():
    import hashlib

    manifest = json.loads((DATA / "manifest.json").read_text("utf-8"))
    for name, info in manifest["files"].items():
        assert hashlib.sha256((DATA / name).read_bytes()).hexdigest() == info["sha256"], name
    assert re.fullmatch(r"[0-9a-f]{40}", manifest["commit"] or "")


def test_quotas_follow_kind_weights():
    import build_data

    for total in (1, 18, 120):
        q = build_data.quotas(total)
        assert sum(q.values()) == total
        for kind, share in build_data.KIND_WEIGHTS:
            assert abs(q[kind] - share * total) < 1, (total, kind)


@has_data
def test_kind_quotas_are_met_in_both_languages():
    manifest = json.loads((DATA / "manifest.json").read_text("utf-8"))
    assert manifest["shortfall"] == {}
    for name in sp.SPLITS:
        conversations = {}
        for row in _rows(name):
            conversations.setdefault(row["id"].split("#")[0], row["kind"])
        for kind, quota in manifest["quotas"][name].items():
            for lang in ("tr", "en"):
                got = sum(k == kind and c.endswith(f"-{lang}") for c, k in conversations.items())
                assert got == quota, (name, kind, lang, got, quota)


@has_data
def test_file_rows_render_to_stored_token_counts():
    """Dosyadaki örnek = sayılan örnek (anahtar sırası korunmalı; Colab aynı denetimi yapar)."""
    pytest.importorskip("transformers")
    import build_data

    tokens = build_data.Tokens()
    for name in sp.SPLITS:
        for row in _rows(name)[:40]:
            assert tokens.count(row) == (row["prompt_tokens"], row["tokens"]), row["id"]


# param_set_* (yalnız değerlendirme): eğitim/doğrulama/test sorularıyla aynı soru yok; 8-gram
# örtüşmesi yalnız kayıtlı olanlar (v1 P14: "over the last 10 trading days and did", genel ifade,
# set mevcut veriden sonra yazıldı). param_set_v2 (2026-11-28, bist-ft2 kabul ölçümü) de
# denetlenir; v2 Q14 ("over the last 20 trading days, and did", genel ifade) bist-ft verisiyle
# örtüşüyor, set veriden sonra yazıldı. Yeni veri (bist-ft2) bu kümeleri büyütemez.
PARAM_SET_KNOWN_OVERLAP = {"param_set_v1.jsonl": {"P14"}, "param_set_v2.jsonl": {"Q14"},
                           "param_set_v3.jsonl": set()}  # fmt: skip


def _grams8(text: str) -> set[tuple[str, ...]]:
    import re

    words = re.findall(r"\w+", text.lower())
    return {tuple(words[i : i + 8]) for i in range(len(words) - 7)}


@has_data
def test_param_set_questions_not_in_training_data():
    data = [r for name in sp.SPLITS for r in _rows(name)]
    questions = {r["question"].strip().lower() for r in data}
    grams = set().union(*(_grams8(r["question"]) for r in data))
    paths = sorted((ROOT / "eval").glob("param_set_*.jsonl"))
    assert {p.name for p in paths} == set(PARAM_SET_KNOWN_OVERLAP)  # yeni set kayda girer
    for path in paths:
        rows = [json.loads(x) for x in path.read_text("utf-8").splitlines()]
        assert not any(r["question"].strip().lower() in questions for r in rows), path.name
        overlap = {r["id"] for r in rows if _grams8(r["question"]) & grams}
        assert overlap <= PARAM_SET_KNOWN_OVERLAP[path.name], (path.name, overlap)
