"""Faz 5 (b): soru kalıpları — tür ve dil başına ≥ 8 router'dan geçen kalıp; değerlendirme
sorularıyla (router setleri, hocanın soruları) aynı veya 8-gram örtüşmeli kalıp yok."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval" / "teacher"))

import generator as gen  # noqa: E402
import templates as fz5  # noqa: E402

KEYS = list(fz5.TEMPLATES["tr"])


@pytest.mark.parametrize("lang", ["tr", "en"])
@pytest.mark.parametrize("key", KEYS)
def test_at_least_eight_router_valid_templates(lang, key):
    assert len(gen.valid_templates(lang, key)) >= 8, (lang, key)


def _grams(text: str, n: int = 8) -> set[tuple[str, ...]]:
    words = re.findall(r"\w+", text.lower())
    return {tuple(words[i : i + n]) for i in range(len(words) - n + 1)}


# Eğitimden sonra yazılan bağımsız final seti (router_set_v3, 2026-11-28): kalıplar artık
# değiştirilemez (eğitim bitti); 8-gram örtüşmesi olan sorular kayıt altındadır ve raporlanır
# (docs/evaluation.md "router_set_v3"). Yeni örtüşme testi düşürür.
# param_set_v2 (2026-11-28, bist-ft2 kabul ölçümü) bist-ft kalıplarından sonra yazıldı: Q14'ün
# örtüşmesi bu kalıplarla; bist-ft2'nin yeni kalıpları kümeyi büyütemez.
POST_TRAINING_SETS = {"router_set_v3.jsonl": {"W19", "W21"}, "param_set_v2.jsonl": {"Q14"}}


def _template_questions() -> list[str]:
    out = []
    for lang in ("tr", "en"):
        for key in KEYS:
            kind = "macro_relation" if key == "macro_relation_advice" else key
            ent = gen.CHECK_ENTITIES.get(kind, gen.CHECK_ENTITIES["default"])[0]
            for i in range(len(fz5.TEMPLATES[lang][key])):
                params = gen.Params(kind, **ent, end="2025-12-31", split="2025-07-01",
                                    lang=lang, pool="fz5", variant=i,
                                    advice=key.endswith("advice"))  # fmt: skip
                out.append(gen.question(params))
    return out


def test_templates_do_not_overlap_evaluation_questions():
    evaluation = []
    # test_v1*: Faz 7.4 ayrılmış test soruları bilerek eğitim kalıplarıyla üretildi (hisse/tarih
    # genellemesi; docs/evaluation.md "Faz 7"); ifade genellemesi ölçen setler denetlenir.
    questions = [p for p in ROOT.glob("eval/questions/*.jsonl") if not p.name.startswith("test_")]
    sets = [p for p in ROOT.glob("eval/router_set_*.jsonl") if p.name not in POST_TRAINING_SETS]
    # param_set_*: yalnız değerlendirme (2026-11-28); öğretmen kalıpları bu sorularla örtüşmez.
    sets += [p for p in ROOT.glob("eval/param_set_*.jsonl") if p.name not in POST_TRAINING_SETS]
    for path in [*sets, *questions]:
        evaluation += [
            json.loads(line)["question"] for line in path.read_text("utf-8").splitlines()
        ]
    eval_grams = set().union(*(_grams(q) for q in evaluation))
    eval_set = {q.strip().lower() for q in evaluation}
    for q in _template_questions():
        assert q.strip().lower() not in eval_set, q
        assert not (_grams(q) & eval_grams), (q, sorted(_grams(q) & eval_grams)[:2])


def test_post_training_set_overlap_is_recorded():
    template_grams = set().union(*(_grams(q) for q in _template_questions()))
    templates = {q.strip().lower() for q in _template_questions()}
    for name, known in POST_TRAINING_SETS.items():
        rows = [json.loads(x) for x in (ROOT / "eval" / name).read_text("utf-8").splitlines()]
        assert not any(r["question"].strip().lower() in templates for r in rows)
        overlap = {r["id"] for r in rows if _grams(r["question"]) & template_grams}
        assert overlap == known, overlap
