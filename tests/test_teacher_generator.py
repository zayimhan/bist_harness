"""eval/teacher/generator.py: parametreli üretici (yapı). S1–S5 karşılıkları ve hata varyantları."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from bist import config
from bist.harness.router import route

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval" / "teacher"))

import generator as gen  # noqa: E402

NEEDED = [config.MACRO_DIR / "usdtry.parquet", config.PRICE_DIR / "MAVI.parquet"]
real = pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")


@pytest.mark.parametrize(
    "params",
    [
        gen.Params("sector_catch_up", group="BANKA", window=60),
        gen.Params("sector_catch_up", group="OTOMOTIV_DAYANIKLI", variant=1, end="2026-03-31"),
        gen.Params("weekday_pattern", ticker="AKBNK"),
        gen.Params("technical_reversal", ticker="PGSUS", start="2025-01-01"),
        gen.Params("fundamental_reaction", ticker="BIMAS"),
        gen.Params("macro_relation", ticker="THYAO"),
        gen.Params("macro_relation", ticker="FROTO", variant=1, advice=True),
    ],
)
def test_question_templates_route_to_kind_and_entities(params):
    r = route(gen.question(params))
    assert r.question_type == params.kind
    assert r.advice_requested == params.advice
    if params.group:
        assert r.group == params.group
        assert r.window == params.window
    if params.ticker:
        assert params.ticker in r.tickers
    assert r.end == params.end


@real
def test_golden_params_reproduce_teacher_v1_ideal_calls():
    scenarios = {
        s["id"]: s
        for s in map(
            json.loads, (ROOT / "eval/teacher/teacher_v1.jsonl").read_text("utf-8").splitlines()
        )
    }
    for sid, params in gen.GOLDEN_PARAMS.items():
        assert gen.ideal_states(params) == scenarios[sid]["states"], sid


@real
@pytest.mark.parametrize("sid", list(gen.GOLDEN_PARAMS))
def test_generated_answers_and_error_variants(sid):
    base = gen.GOLDEN_PARAMS[sid]
    for params in gen.variants(base):
        conv = gen.run(params, sid)
        checks = conv["validations"]
        assert checks[-1]["ok"], (params, checks[-1])
        assert conv["failed_states"] == []
        if params.answer_error:
            assert not checks[0]["ok"] and len(checks) == 2
        if params.call_error:
            assert len(conv["invalid_calls"]) == 1  # dar dönem: INSUFFICIENT_DATA
            assert conv["invalid_calls"][0] in ("INVALID_PARAMS", "INSUFFICIENT_DATA")
            assert any(not d["train"] for d in conv["decisions"])


@real
def test_s1_flow_with_other_as_of_end_to_end():
    """Sabit tarih yok: as_of sorudan gelir (2025-12-31 itibarıyla) ve tüm akışa yayılır."""
    params = gen.Params("sector_catch_up", group="PERAKENDE", end="2025-12-31", variant=1)
    q = gen.question(params)
    assert "31.12.2025 itibarıyla" in q
    conv = gen.run(params, "S1-as-of")
    assert conv["route"]["as_of"] == "2025-12-31"
    assert "Analiz tarihi 31.12.2025" in conv["messages"][0]["content"]
    for _, env in conv["_store"]:
        if env.get("tool") != "compare_strategies":
            assert env["as_of"] == "2025-12-31", env["tool"]
    assert conv["validations"][-1]["ok"], conv["validations"][-1]
    assert conv["failed_states"] == []


@real
@pytest.mark.parametrize("lang", ["tr", "en"])
@pytest.mark.parametrize(
    "params",
    [
        gen.Params("sector_catch_up", group="BANKA", end="2025-12-31", split="2025-07-01"),
        gen.Params("fundamental_reaction", ticker="AKBNK", end="2025-12-31"),
        gen.Params("fundamental_reaction", ticker="TURSG", end="2026-03-31"),
    ],
)
def test_no_ebitda_templates_produce_valid_complete_examples(params, lang):
    """Faz 5 (a): FAVÖK'süz şablon (banka, sigorta) net kâr büyümesiyle; doğrulayıcı, tamlık 1,0."""
    from dataclasses import replace

    import answers

    from bist.harness.completeness import evidence_completeness

    conv = gen.run(replace(params, lang=lang), "x")
    assert conv["validations"][-1]["ok"] and conv["failed_states"] == []
    envelopes = [env for _, env in conv["_store"]]
    golden = answers.golden_like(conv["_spec"], lang)
    answer = conv["messages"][-1]["content"]
    assert evidence_completeness(golden, envelopes, answer, lang)["completeness"] == 1.0
    fund = [env for env in envelopes if env.get("tool") == "get_fundamental_metrics"]
    assert fund and "ebitda_margin" not in json.dumps(fund[-1]["params"])
