"""bist-ft2 öğretmen üreticisi (docs/finetune_v2_design.md §1, §1b): kalıplar, soru denetimi,
alt tür konuşmaları, hata varyantları ve kalıp sızıntısı. Model çağrılmaz."""

from __future__ import annotations

import json
import re
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from bist import config

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval" / "teacher"))

import answers as v1  # noqa: E402
import generator_v2 as g2  # noqa: E402
import lang_check  # noqa: E402
import templates_v2 as tv2  # noqa: E402

from bist.harness.completeness import evidence_completeness  # noqa: E402

NEEDED = [config.PRICE_DIR / "AKBNK.parquet", config.MACRO_DIR / "usdtry.parquet"]
needs_data = pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")


@pytest.mark.parametrize("lang", ["tr", "en"])
def test_every_subtype_has_at_least_eight_templates(lang):
    for key, pool in tv2.TEMPLATES_V2[lang].items():
        assert len(pool) >= 8, (lang, key)


@needs_data
@pytest.mark.parametrize("subtype", sorted(g2.EXAMPLES))
def test_example_question_passes_router_and_extraction(subtype):
    assert g2.question_problems(g2.EXAMPLES[subtype]) == []


@needs_data
@pytest.mark.parametrize("subtype", sorted(g2.EXAMPLES))
def test_example_conversation_is_valid_and_complete(subtype):
    p = g2.EXAMPLES[subtype]
    conv = g2.run(p, f"t-{subtype}")
    assert conv["failed_states"] == [] and conv["invalid_calls"] == []
    assert conv["validations"][-1]["ok"], conv["validations"][-1]
    golden = v1.golden_like(conv["_spec"], p.lang)
    envelopes = [env for _, env in conv["_store"]]
    comp = evidence_completeness(golden, envelopes, conv["messages"][-1]["content"], p.lang)
    assert comp["completeness"] == 1.0, comp["missing"]
    evidence = [ln for ln in conv["messages"][-1]["content"].splitlines() if ln.startswith("- ")]
    assert len(evidence) <= 6  # B8
    assert conv["format"] == "harness_fmt_v3"


@needs_data
@pytest.mark.parametrize("subtype", sorted(g2.EXAMPLES))
@pytest.mark.parametrize("lang", ["tr", "en"])
def test_example_answer_language_is_clean(subtype, lang):
    """Öğretilen cevapta dil karışması ve sayı-ad uyumsuzluğu yok (lang_check)."""
    p = replace(g2.EXAMPLES[subtype], lang=lang)
    conv = g2.run(p, f"l-{subtype}-{lang}")
    assert lang_check.problems(conv["messages"][-1]["content"], lang) == []


@pytest.mark.parametrize(
    ("text", "lang", "expected"),
    [
        ("At 1 days success 50%.", "en", ["çoğul: 1 days"]),
        ("high_volume 4 trough.", "en", ["tekil: 4 trough"]),
        ("condition (Pzt) outcome (Sal)", "en", ["Türkçe gün: Pzt", "Türkçe gün: Sal"]),
        ("fark 0,1 puan", "en", ["Türkçe sözcük: fark", "Türkçe sözcük: puan"]),
        ("At 1 day, 5 days, 2 successes; LOW_SAMPLE; [E3 detect_reversal_events] RSI.", "en", []),
        ("koşul (Mon) 5 günler", "tr", ["İngilizce gün: Mon", "sayıdan sonra çoğul: günler"]),
        ("28 haftanın 6'sında", "tr", ["sayıya kesmeli ek: 6'sında"]),
        (
            "Benchmark XU100; kararlılık stable",
            "tr",
            ["İngilizce sözcük: Benchmark", "İngilizce sözcük: stable"],
        ),  # fmt: skip
        ("1 günde başarı %50; high_volume; XU100 PASS_WITH_WARNINGS", "tr", []),
    ],
)
def test_lang_check_rules(text, lang, expected):
    assert lang_check.problems(text, lang) == expected


@needs_data
@pytest.mark.parametrize(
    ("subtype", "field", "value"),
    [
        ("weekday_effect", "call_error", "entity_mismatch"),
        ("event", "call_error", "entity_mismatch"),
        ("fundamental", "call_error", "entity_mismatch"),
        ("weekday_effect", "answer_error", "wrong_p"),
        ("fundamental", "answer_error", "wrong_direction"),
        ("macro_advice", "answer_error", "wrong_correlation"),
    ],
)
def test_error_variants_are_caught_and_corrected(subtype, field, value):
    conv = g2.run(replace(g2.EXAMPLES[subtype], **{field: value}), f"v-{subtype}")
    assert conv["failed_states"] == [] and conv["validations"][-1]["ok"]
    if field == "call_error":
        assert conv["invalid_calls"] == ["ENTITY_MISMATCH"]
    else:
        assert len(conv["validations"]) == 2 and not conv["validations"][0]["ok"]
    assert any(not d["train"] for d in conv["decisions"])  # bilinçli hata öğretilmez


def _grams(text: str, n: int = 8) -> set[tuple[str, ...]]:
    words = re.findall(r"\w+", text.lower())
    return {tuple(words[i : i + n]) for i in range(len(words) - n + 1)}


# Yuvaların veri üretiminde aldığı değerler (örtüşme yuva değeriyle de oluşabilir: pencere, ufuk).
WINDOWS = (10, 20, 40, 60)
HORIZON_SETS = ((5,), (10,), (20,), (5, 10), (5, 20), (10, 20), (1, 5), (1, 5, 20), (3, 10))


def _v2_questions() -> list[str]:
    """Her kalıp, alt türün örnek parametreleri ve yuvaların üretim değerleriyle (TR ve EN)."""
    out = []
    for p in g2.EXAMPLES.values():
        key = g2.template_key(p)
        if key is None:
            continue
        variants = [p]
        if p.subtype in ("sector", "comparison"):
            variants = [replace(p, window=w, horizons=h) for w in WINDOWS
                        for h in (HORIZON_SETS if p.subtype == "sector" else ((),))]  # fmt: skip
        elif p.subtype == "backtest_event":
            variants = [replace(p, hold=h) for h in (5, 10, 15)]
        elif p.horizons:
            variants = [replace(p, horizons=h) for h in HORIZON_SETS]
        for lang in ("tr", "en"):
            for i in range(len(tv2.TEMPLATES_V2[lang][key])):
                out += [g2.question(replace(v, lang=lang, variant=i)) for v in variants]
    return out


def test_v2_templates_do_not_overlap_evaluation_questions():
    """Değerlendirme setleri (router setleri, param_set_v1/v2, tarama seti, hocanın soruları)
    ile aynı soru ya da 8-gram örtüşmesi yok."""
    paths = [p for p in ROOT.glob("eval/questions/*.jsonl") if not p.name.startswith("test_")]
    paths += list(ROOT.glob("eval/router_set_*.jsonl"))
    paths += [p for p in ROOT.glob("eval/param_set_*.jsonl") if p.name not in POST_TRAINING_SETS]
    paths += [ROOT / "eval" / "scan_set_v1.jsonl"]
    evaluation = [json.loads(line)["question"] for path in paths
                  for line in path.read_text("utf-8").splitlines() if line]  # fmt: skip
    eval_grams = set().union(*(_grams(q) for q in evaluation))
    eval_set = {q.strip().lower() for q in evaluation}
    hits = []
    for q in _v2_questions():
        if q.strip().lower() in eval_set or _grams(q) & eval_grams:
            hits.append((q, sorted(_grams(q) & eval_grams)[:1]))
    assert hits == [], hits[:5]


# bist-ft2 eğitiminden sonra yazılan setler: kalıplarla bilinen örtüşme (docs/evaluation.md).
POST_TRAINING_SETS = {"param_set_v3.jsonl": {"R12"}}


def test_v2_templates_known_overlap_with_post_training_sets():
    template_grams = set().union(*(_grams(q) for q in _v2_questions()))
    templates = {q.strip().lower() for q in _v2_questions()}
    for name, known in POST_TRAINING_SETS.items():
        rows = [json.loads(x) for x in (ROOT / "eval" / name).read_text("utf-8").splitlines()]
        assert not any(r["question"].strip().lower() in templates for r in rows), name
        assert {r["id"] for r in rows if _grams(r["question"]) & template_grams} == known, name
