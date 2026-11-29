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


def test_golden_test_matches_held_out_data(rows):
    """7.4 soru seti: test konuşmalarının sorusu ve as_of'u; beklenenler aynı kimlikle."""
    import json

    golden = json.loads((ROOT / "eval/golden/golden_test_v1.json").read_text(encoding="utf-8"))
    ids = {q["id"] for q in golden["questions"]}
    for lang, name in (("tr", "test_v1.jsonl"), ("en", "test_v1_en.jsonl")):
        questions = step.load_jsonl(ROOT / "eval/questions" / name)
        assert {q["id"] for q in questions} == ids
        first = {r["id"].split("#")[0]: r for r in rows if r["lang"] == lang}
        for q in questions:
            row = first[f"{q['id']}-{lang}"]
            assert (q["question"], q["as_of"]) == (row["question"], row["as_of"])
    for q in golden["questions"]:  # her zorunlu araç durumunda öğretmenin başarılı çağrısı var
        for st in q["states"]:
            if st["mandatory"] and st["allowed_tools"]:
                assert st["expected_calls"], (q["id"], st["state"])


def test_golden_test_v2_matches_held_out_data_v2():
    """bist-ft2 kabulü 7.4 soru seti (test_v2): data_v2 test konuşmalarının sorusu ve as_of'u."""
    import json

    rows = step.load_jsonl(step.DATA_V2)
    golden = json.loads((ROOT / "eval/golden/golden_test_v2.json").read_text(encoding="utf-8"))
    assert golden["format"] == "harness_fmt_v3"
    ids = {q["id"] for q in golden["questions"]}
    assert len(ids) == 28
    for lang, name in (("tr", "test_v2.jsonl"), ("en", "test_v2_en.jsonl")):
        questions = step.load_jsonl(ROOT / "eval/questions" / name)
        assert {q["id"] for q in questions} == ids
        first = {r["id"].split("#")[0]: r for r in rows if r["lang"] == lang}
        for q in questions:
            row = first[f"{q['id']}-{lang}"]
            assert (q["question"], q["as_of"]) == (row["question"], row["as_of"])


def test_same_scenario_in_fmt_v2_has_same_decisions_and_targets():
    """7.3 v2 bölümünde bist-ft (fmt_v2) aynı senaryoların fmt_v2 işlenişini görür: karar
    noktaları ve hedefler biçimden bağımsız (`rows_in_format` bunu her satırda denetler)."""
    from bist import config

    if not (config.PRICE_DIR / "THYAO.parquet").exists():
        pytest.skip("gerçek veri yok")
    sys.path.insert(0, str(ROOT / "eval" / "teacher"))
    import generator_v2 as g2

    from bist.harness import format as fm
    from bist.harness.engine import training_examples

    for sub in ("weekday_effect", "event", "fundamental"):
        p = g2.EXAMPLES[sub]
        v3 = training_examples(g2.run(p, "x"))
        v2 = training_examples(g2.run(p, "x", fmt=fm.FORMAT_V2))
        assert [(e["id"], e["state"], e["target"]) for e in v3] == [
            (e["id"], e["state"], e["target"]) for e in v2
        ]
        assert {e["format"] for e in v2} == {fm.FORMAT_V2}
