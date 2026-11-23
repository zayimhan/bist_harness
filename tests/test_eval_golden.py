"""eval/golden/golden_v2.json: 5 sorunun LLM'siz altın zinciri gerçek veriyle yeniden üretilir.

Dosya Faz 4 doğrulayıcısının ve Faz 5 ince ayar verisinin girdisidir: araç zinciri, parametreler,
beklenen ana sayılar, kabul edilen ve yasak etiketler, "söylenmemesi gerekenler".
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from bist import config
from bist.datastore import fundamentals
from bist.tools import call_tool, list_tools

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = json.loads((ROOT / "eval" / "golden" / "golden_v2.json").read_text(encoding="utf-8"))
QUESTIONS = [
    json.loads(line)
    for line in (ROOT / "eval" / "questions" / "sample_v2.jsonl")
    .read_text(encoding="utf-8")
    .splitlines()
    if line.strip()
]
REAL = [
    config.KAP_DIR / fundamentals.STATEMENTS_FILE,
    config.MACRO_DIR / "usdtry.parquet",
    *(config.PRICE_DIR / f"{s}.parquet" for s in ["BIMAS", "THYAO", "ASELS", "TUPRS", "EREGL"]),
]


def _get(node, path: str):
    for part in re.findall(r"[^.\[\]]+|\[\d+\]", path):
        node = node[int(part[1:-1])] if part.startswith("[") else node[part]
    return node


def test_golden_structure():
    labels = {a.value for a in config.Action}
    tools = {spec.name for spec in list_tools()}
    assert [q["id"] for q in GOLDEN["questions"]] == ["S1", "S2", "S3", "S4", "S5"]
    for q in GOLDEN["questions"]:
        assert set(q["acceptable_labels"]) <= labels and set(q["forbidden_labels"]) <= labels
        assert not set(q["acceptable_labels"]) & set(q["forbidden_labels"])
        assert q["must_not"] and all(re.compile(m["pattern"]) for m in q["must_not"])
        assert all(step["tool"] in tools for step in q["chain"])


def test_question_set_v2_matches_golden():
    golden = {q["id"]: q for q in GOLDEN["questions"]}
    assert [q["id"] for q in QUESTIONS] == ["S1", "S2", "S3", "S4", "S5"]
    for q in QUESTIONS:
        chain = {step["tool"] for step in golden[q["id"]]["chain"]}
        assert set(q["expected_tools"]) <= chain, q["id"]
    v0 = ROOT / "eval" / "questions" / "sample_v0.jsonl"
    old = {
        json.loads(line)["id"]: json.loads(line)
        for line in v0.read_text(encoding="utf-8").splitlines()
    }
    for qid in ("S1", "S2", "S3"):  # base_v1 ile karşılaştırma için aynı metin ve beklenti
        new = next(q for q in QUESTIONS if q["id"] == qid)
        assert new["question"] == old[qid]["question"]
        assert new["expected_tools"] == old[qid]["expected_tools"]
    assert next(q for q in QUESTIONS if q["id"] == "S5")["question"] == old["S5"]["question"]


@pytest.mark.skipif(not all(p.exists() for p in REAL), reason="gerçek veri yok")
@pytest.mark.parametrize("question", GOLDEN["questions"], ids=lambda q: q["id"])
def test_golden_chain_reproduces(question):
    for step in question["chain"]:
        env = call_tool(step["tool"], step["arguments"])
        assert env["gate"] == step["gate"], (question["id"], step["tool"])
        assert sorted({w["code"] for w in env["warnings"]}) == step["warnings"]
        for path, value in step["expected"].items():
            assert _get(env, path) == value, (question["id"], step["tool"], path)
