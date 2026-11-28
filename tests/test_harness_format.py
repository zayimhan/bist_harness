"""harness_fmt_v1: şablon token sınırları ve S1 betikli konuşmasının altın dosyayla aynılığı."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bist import config
from bist.harness import format as fm
from bist.harness.plans import PLANS
from bist.tools.core.view import estimate_tokens

ROOT = Path(__file__).resolve().parents[1]
GOLDEN_V1 = ROOT / "tests" / "golden" / "harness_fmt_v1"  # donmuş (2026-11-24)
GOLDEN_DIR = ROOT / "tests" / "golden" / "harness_fmt_v2"
NEEDED = [config.MACRO_DIR / "usdtry.parquet", config.PRICE_DIR / "MAVI.parquet"]


def test_template_token_limits():
    assert estimate_tokens(fm.SYSTEM_PROMPT) <= 400
    for plan in PLANS.values():
        n = len(plan.states) + 1
        for k, spec in enumerate(plan.states, start=1):
            for msg in (fm.state(k, n, spec), fm.state(k, n, spec, retry_of="E9")):
                assert estimate_tokens(msg["content"]) <= 120, spec.name
    gate = {
        "gate": "PASS_WITH_WARNINGS",
        "eids": "E1–E7",
        "labels": {
            "labels": ["WATCH", "INVESTIGATE"],
            "forbidden": ["POTENTIAL_CATCH_UP_CANDIDATE", "TECHNICAL_REVERSAL_CANDIDATE",
                          "FUNDAMENTAL_IMPROVEMENT_CANDIDATE"],
            "reasons": ["karar p'si 0,1111 ≥ 0,05", "BELOW_MONEY_MARKET"],
        },
        "required_warnings": ["BELOW_MONEY_MARKET", "PERIOD_NOT_YET_REPORTED"],
    }  # fmt: skip
    assert estimate_tokens(fm.explanation(5, 5, gate)["content"]) <= 150


def test_tr_num():
    assert fm.tr_num(-0.0624, 4) == "−0,0624" and fm.tr_num(0.0624, 4) == "0,0624"


SCENARIO_IDS = [
    json.loads(line)["id"]
    for line in (ROOT / "eval/teacher/teacher_v1.jsonl").read_text("utf-8").splitlines()
]
SOURCES = {
    "tr": ("eval/teacher/teacher_v1.jsonl", "eval/questions/sample_v2.jsonl", GOLDEN_DIR),
    "en": ("eval/teacher/teacher_v1_en.jsonl", "eval/questions/sample_v2_en.jsonl",
           ROOT / "tests" / "golden" / "harness_fmt_v2_en"),
}  # fmt: skip
V1_DIRS = {"tr": GOLDEN_V1, "en": ROOT / "tests" / "golden" / "harness_fmt_v1_en"}


@pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")
@pytest.mark.parametrize("lang", ["tr", "en"])
@pytest.mark.parametrize("sid", ["S1", "S2", "S3-fix", "S4-retry", "S5"])
def test_frozen_v1_conversations_still_reproduce(sid, lang):
    """harness_fmt_v1 donmuş: v1 ile üretilen konuşmanın mesajları ve kararları bayt bayt aynı.

    route meta verisine v2'de eklenen alanlar (in_sample, out_of_sample) modele görünmez;
    karşılaştırma v1 dosyasındaki route alanlarıyla yapılır.
    """
    from bist.harness import teacher

    conversation = teacher.run(scenario_by_id(sid, lang), fmt=fm.FORMAT_V1)
    expected = json.loads((V1_DIRS[lang] / f"{sid}.json").read_text(encoding="utf-8"))
    public = {k: v for k, v in conversation.items() if not k.startswith("_")}
    public["route"] = {k: public["route"][k] for k in expected["route"]}
    # Karar noktasının schema_tokens'ı araç şemasının boyutudur, konuşmanın değil: şema değişince
    # (2026-11-29, örneklerin kaldırılması ve B1 alanları) donmuş dosyalar değiştirilmez, bu alan
    # karşılaştırma dışında; mesajlar ve kararların geri kalanı bayt bayt aynı kalır.
    actual = json.loads(json.dumps(public, ensure_ascii=False))
    for record in (actual, expected):
        for decision in record["decisions"]:
            decision.pop("schema_tokens", None)
    assert actual == expected


def test_v2_state_message_carries_question_values():
    from bist.harness.router import route

    spec = PLANS["weekday_pattern"].states[0]
    r = route("THYAO'da 01.01.2024 – 31.12.2025 döneminde 'Pazartesi düşüş' örüntüsü var mı? "
              "01.01.2026 – 10.09.2026 döneminde de devam ediyor mu?")  # fmt: skip
    text = fm.state(1, 2, spec, context=fm.context_lines(r, "2026-09-10"))["content"]
    assert "Hisse: THYAO" in text and "Dönem: 2024-01-01 – 2026-09-10" in text
    assert "Örneklem içi: 2024-01-01 – 2025-12-31 / Örneklem dışı: 2026-01-01 – 2026-09-10" in text
    r5 = route("Today is 10.09.2026. Should I buy EREGL tomorrow?")
    text = fm.state(1, 2, PLANS["macro_relation"].states[0], lang="en",
                    context=fm.context_lines(r5, "2026-09-10", "en"))["content"]  # fmt: skip
    assert "Period: 2024-01-01 – 2026-09-10" in text and "Analysis date: 2026-09-10" in text
    assert estimate_tokens(text) <= 160


def scenario_by_id(sid: str, lang: str = "tr") -> dict:
    teacher_path, questions_path, _ = SOURCES[lang]
    questions = {
        d["id"]: d["question"]
        for d in map(json.loads, (ROOT / questions_path).read_text("utf-8").splitlines())
    }
    for line in (ROOT / teacher_path).read_text("utf-8").splitlines():
        row = json.loads(line)
        if row["id"] == sid:
            return {**row, "question": questions[row["ref"]]}
    raise KeyError(sid)


@pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")
@pytest.mark.parametrize("lang", ["tr", "en"])
@pytest.mark.parametrize("sid", SCENARIO_IDS)
def test_teacher_conversation_matches_golden(sid, lang):
    from bist.harness import teacher

    conversation = teacher.run(scenario_by_id(sid, lang))
    assert conversation["route"]["lang"] == lang
    public = {k: v for k, v in conversation.items() if not k.startswith("_")}
    expected = json.loads((SOURCES[lang][2] / f"{sid}.json").read_text(encoding="utf-8"))
    assert json.loads(json.dumps(public, ensure_ascii=False)) == expected
    checks = conversation["validations"]
    assert checks[-1]["ok"], checks[-1]  # son (öğretilen) cevap doğrulayıcıdan geçer
    if sid.endswith("-fix"):
        assert len(checks) == 2 and not checks[0]["ok"] and checks[0]["hard"]
        tag = f"[{fm.WORDS[lang].fix}]"
        assert any(m["content"].startswith(tag) for m in conversation["messages"])
    else:
        assert len(checks) == 1
    if sid.endswith("-retry"):
        assert conversation["invalid_calls"] == ["INVALID_PARAMS"]
        assert any(not d["train"] for d in conversation["decisions"])
    assert conversation["failed_states"] == []
    examples = teacher.training_examples(conversation)
    assert all(e["target"]["role"] == "assistant" and e["lang"] == lang for e in examples)
    assert examples[-1]["tools"] == [] and examples[-1]["state"] == "GENERATE_EXPLANATION"


@pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")
def test_max_calls_protocol_has_continue_and_done_examples():
    """max_calls > 1 durumları için öğretmen verisinde hem ikinci çağrı hem TAMAM var (S3)."""
    CONTINUE = "Devam: başka çağrı gerekmiyorsa TAMAM yaz."  # noqa: N806
    conv = json.loads((GOLDEN_DIR / "S3.json").read_text(encoding="utf-8"))
    msgs = conv["messages"]
    after_continue = [
        msgs[i + 1] for i, m in enumerate(msgs[:-1])
        if m["role"] == "user" and m["content"].endswith(CONTINUE)
    ]  # fmt: skip
    assert any(m.get("tool_calls") for m in after_continue)  # devam: ikinci çağrı
    assert any(m.get("content") == "TAMAM" for m in after_continue)  # TAMAM
    multi = {s.name for p in PLANS.values() for s in p.states if s.max_calls > 1}
    assert multi >= {"CALCULATE_TECHNICALS", "RUN_PATTERN_AND_REVERSAL_ANALYSIS"}


def test_golden_v3_required_statements_in_ideal_answers():
    import re

    golden = json.loads((ROOT / "eval/golden/golden_v3.json").read_text(encoding="utf-8"))
    for lang, (_, _, folder) in SOURCES.items():
        for q in golden["questions"]:
            answer = json.loads((folder / f"{q['id']}.json").read_text("utf-8"))["messages"][-1]
            for item in q["required_statements"][lang]:
                assert re.search(item["pattern"], answer["content"], re.IGNORECASE), (lang, item)
    by_id = {q["id"]: q for q in golden["questions"]}
    assert all(by_id[s]["required_statements"]["en"] for s in by_id)  # her soruda en az bir ifade
    assert by_id["S3"]["required_evidence"] and any(
        e["path"] == "result.summary.10.n_incomplete" for e in by_id["S3"]["required_evidence"]
    )


@pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")
@pytest.mark.parametrize("lang", ["tr", "en"])
def test_ideal_answers_complete(lang):
    """Evidence completeness: ideal TR ve EN cevaplar tüm zorunlu kanıt ve ifadeleri karşılar."""
    from bist.harness import teacher
    from bist.harness.completeness import evidence_completeness

    golden = json.loads((ROOT / "eval/golden/golden_v3.json").read_text(encoding="utf-8"))
    for q in golden["questions"]:
        conv = teacher.run(scenario_by_id(q["id"], lang))
        envelopes = [env for _, env in conv["_store"]]
        check = evidence_completeness(q, envelopes, conv["messages"][-1]["content"], lang)
        assert check["completeness"] == 1.0, (lang, q["id"], check["missing"])
        bare = conv["messages"][-1]["content"].split("\n")[0]  # yalnız kısa cevap: eksik kalır
        assert evidence_completeness(q, envelopes, bare, lang)["completeness"] < 1.0


def test_v2_group_line_has_only_group_name():
    """base_v4 S1-tr: üye listesi group + tickers hatasına itiyordu; yalnız grup adı."""
    from bist.harness.router import route

    r = route(
        "Perakende sektöründe (BIMAS, MGROS, MAVI) son 20 işlem gününde geride kalan hangisi?"
    )
    lines = fm.context_lines(r, "2026-09-10")
    assert "Grup: PERAKENDE" in lines and not any("BIMAS" in ln for ln in lines)
    assert "Group: PERAKENDE" in fm.context_lines(r, "2026-09-10", "en")


@pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")
def test_preview_before_strategy_test_period():
    """as_of test döneminden önce: look-ahead yok, önizleme satırı bunu söyler (çökme yok)."""
    from bist.tools.compare import compare_strategies

    c = compare_strategies(as_of="2025-06-30")
    assert c["test"] is None and c["selection"]["best"] is None
    assert "önizleme yok" in fm.preview_line("E5", c)
    assert "no preview" in fm.preview_line("E5", c, "en")
