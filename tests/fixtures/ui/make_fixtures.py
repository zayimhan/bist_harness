"""bist-ui sözleşme fixture'ları (docs/ui_design.md §9).

    python tests/fixtures/ui/make_fixtures.py

logs_fmt_v2/: bist-ft (ve temel model) gerçek karar günlüklerinden seçilmiş analizler (logs/ Git
dışıdır; seçim aşağıda, kopyalanır): model / şablon / doğrulayıcı yedeği cevabı, ENTITY_MISMATCH +
REPEATED_ARGUMENTS, [DÜZELT] turu, TR/EN, alanı eksik eski günlük, fmt_v1, arayüzden başlatılmış
koşu (reviews.jsonl ile).

logs_fmt_v3/: bist-ft2'nin biçimi (harness_fmt_v3) — v2 öğretmeninin (eval/teacher/generator_v2)
konuşmaları: 20 alt türün örnek senaryoları TR ve EN + ENTITY_MISMATCH ve A4 karşıt örnek
varyantları; aynı motorla koşulur ve `harness.log.write` ile günlüğe yazılır (model adı bist-ft2).
"""

from __future__ import annotations

import shutil
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "eval" / "teacher"))

V2_SELECTED = {
    "20261128-eb7da032": "bist-ft, cevabı model verdi",
    "20261128-6d166e03": "bist-ft, harness şablon cevabı",
    "20261128-e1287273": "bist-ft, doğrulayıcı yedeği (validator_fallback)",
    "20261128-0a185f23": "bist-ft, ENTITY_MISMATCH ve REPEATED_ARGUMENTS",
    "20261128-a762d8db": "bist-ft, [FIX] düzeltme turu (EN)",
    "20261128-7c6293f2": "bist-ft, EN",
    "20261128-028d4d89": "temel model, delivered_by/interrupted alanları olmayan eski günlük",
    "20261124-6a5e9d92": "harness_fmt_v1 günlüğü",
    "20261129-15050772": "bist-ui'dan başlatılan koşu, reviews.jsonl (yalnız not)",
}
V3_VARIANTS = (("event", "call_error", "entity_mismatch"),
               ("weekday_effect", "answer_error", "wrong_p"),
               ("fundamental", "answer_error", "wrong_direction"),
               ("macro_advice", "answer_error", "wrong_correlation"))  # fmt: skip


def copy_v2() -> None:
    out = HERE / "logs_fmt_v2"
    shutil.rmtree(out, ignore_errors=True)
    for aid in V2_SELECTED:
        shutil.copytree(ROOT / "logs" / aid, out / aid)


def make_v3() -> None:
    import generator_v2 as g2

    from bist.harness import engine, teacher
    from bist.harness import log as hlog

    out = HERE / "logs_fmt_v3"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    params = [replace(p, lang=lang) for p in g2.EXAMPLES.values() for lang in ("tr", "en")]
    params += [replace(g2.EXAMPLES[sub], **{field: value}) for sub, field, value in V3_VARIANTS]
    for i, p in enumerate(params):
        sink: dict = {}
        scenario = g2.build(p, f"fx-{i}")
        model = teacher.ScriptedModel(scenario, g2.answer_fn(p, sink))
        model.model = "bist-ft2"
        result = engine.run(scenario["question"], model, "D", f"fx-{i}", scenario.get("as_of"),
                            fmt=g2.FMT)  # fmt: skip
        variant = p.call_error or p.answer_error or "ideal"
        meta = {"source": "fixture_v3", "model": "bist-ft2", "subtype": p.subtype}
        meta["variant"] = variant
        hlog.write(result, meta, root=out)


if __name__ == "__main__":
    copy_v2()
    make_v3()
    print("ok")
