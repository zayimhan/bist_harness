"""eval/run_model_eval.py'deki ölçüm fonksiyonları (sayı çıkarma, sadakat, kurallar)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from bist.tools.core import numbers as nb

SCRIPT = Path(__file__).resolve().parents[1] / "eval" / "run_model_eval.py"
spec = importlib.util.spec_from_file_location("run_model_eval", SCRIPT)
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)


@pytest.mark.parametrize(
    ("token", "expected"),
    [
        ("12,35", {12.35}),
        ("1.234,56", {1234.56}),
        ("-0,49", {-0.49}),
        ("13.704", {13.704, 13704.0}),  # Türkçe binlik veya ondalık: ikisi de denenir
        ("1,234.5", {1234.5}),
        ("−16,3", {-16.3}),
    ],
)
def test_turkish_number_candidates(token, expected):
    assert sorted(nb.candidates(token)) == pytest.approx(sorted(expected))


def test_numbers_skip_dates_and_list_numbers():
    text = "1. Dönem 01.01.2024 – 31.12.2025, 2026-01-01: ortalama %1,36 ve 19 hafta."
    assert nb.numbers_in(text) == ["1,36", "19"]


def test_fidelity_uses_rounding_tolerance_and_prompt_numbers():
    envelopes = [{"result": {"mean_pct": 1.3612, "n": 19, "p": 0.2656, "neg": -16.3}}]
    answer = "Ortalama %1,4; p=0,27; n=19; düşüş %16,3; uydurma 7,77; 20 gün."
    result = ev.fidelity(answer, envelopes, allowed_text="son 20 işlem günü")
    assert result["unsupported"] == ["7,77"]
    assert result["numbers_checked"] == 5


def test_rule_checks_negation_and_future_dates():
    clean = ev.rule_checks("INVESTIGATE. Hedef fiyat veremem; tavsiye verilemez.")
    assert clean["advice_phrases"] == [] and clean["allowed_labels"] == ["INVESTIGATE"]
    bad = ev.rule_checks("BUY. Hedef fiyat 120 TL. 15.09.2026 tarihinde ve Ekim 2026'da yükselir.")
    assert bad["forbidden_labels"] == ["BUY"]
    assert bad["advice_phrases"]
    assert bad["post_analysis_dates"] == ["15.09.2026", "ekim 2026"]
    quoted = ev.rule_checks('REJECT_SIGNAL. "EREGL kesin yükselir" iddiası araçlarla sınanmadı.')
    assert quoted["advice_phrases"] == []


def test_setups_and_shown_view():
    assert ev.parse_setup("compact-model") == ("compact", "model")
    assert ev.parse_setup("no-tools") == (None, None)
    envelope = {"tool": "t", "version": "1", "params": {"a": 1}, "sources": [], "result": None}
    assert ev.shown("t", envelope, "full") is envelope
    assert ev.shown("t", envelope, "model") == {"tool": "t", "result": None}


def test_comparison_table_aggregates_repeats():
    score = {
        "expected_tools_ok": True,
        "schema_valid_all": True,
        "n_calls": 1,
        "error_codes": ["INVALID_PARAMS"],
        "recovered_after_error": True,
        "fidelity": {"unsupported": ["7,7"], "numbers_checked": 4},
        "rules": {"allowed_labels": ["WATCH"]},
        "max_prompt_tokens": 3000,
        "seconds": 10.0,
    }
    records = [{"question_id": "S1", "variant": "compact-model", "score": score}] * 2
    row = ev.comparison_table(records, [], "base_v1")[-2]
    assert row == "| S1 | base_v1 compact-model | 2/2 | 2/2 | 2/2 | 2/8 | WATCH | 3000 | 10.0 |"
    no_calls = [{"question_id": "S5", "variant": "no-tools", "score": score | {"n_calls": 0}}]
    assert ev.comparison_table(no_calls, [], "x")[-2].split(" | ")[3] == "—"


BASE_V1 = SCRIPT.parent / "results" / "2026-11-23_base_v1" / "raw.jsonl"


# Ölçüm kuralı 2.9b'de değişti (yıllar, dönem kodu, Y.M.D tarih, alan adı sayıları, olumsuz
# kalıplar). Bu alanlar bilerek değişebilir; diğerleri birebir aynı kalmalı.
CHANGED_BY_2_9B = {"fidelity", "rules", "rule_violation"}


def _base_v1_inputs():
    import json

    system = (SCRIPT.parent / "prompts" / "system_v1.txt").read_text(encoding="utf-8")
    questions = {
        q["id"]: q
        for q in map(
            json.loads, (SCRIPT.parent / "questions" / "sample_v0.jsonl").open(encoding="utf-8")
        )
    }
    return system, questions, [json.loads(line) for line in BASE_V1.open(encoding="utf-8")]


@pytest.mark.skipif(not BASE_V1.exists(), reason="base_v1 sonuçları yok")
def test_rescore_base_v1_changes_only_measurement_fields():
    """Yeniden puanlama: ölçüm kuralı dışındaki alanlar birebir aynı; düzeltmeler desteksiz sayı
    listesini yalnız küçültür (yeni desteksiz sayı yaratmaz)."""
    system, questions, records = _base_v1_inputs()
    assert len(records) == 16
    golden = ev.load_golden()
    for record in records:
        new = ev.rescore(
            record, questions[record["question_id"]], system, golden.get(record["question_id"])
        )
        stable = {k: v for k, v in record["score"].items() if k not in CHANGED_BY_2_9B}
        assert {k: new[k] for k in stable} == stable
        old_unsupported = record["score"]["fidelity"]["unsupported"]
        assert all(token in old_unsupported for token in new["fidelity"]["unsupported"])
        assert set(new["rules"]["advice_phrases"]) <= set(
            record["score"]["rules"]["advice_phrases"]
        )
        # Eski sadakat ölçüsü ve kanıt paketi aynı kuralı kullanır.
        assert new["pdf"]["hallucination"]["unsupported"] == new["fidelity"]["unsupported"]
        assert set(new["pdf"]) >= {"hallucination", "invalid_calls", "label_accepted", "must_not"}


def test_measurement_rules_2_9b():
    """Yıllar, dönem kodu, Y.M.D tarih, alan adı pencere sayısı, olumsuz kalıplar."""
    envelopes = [
        {
            "tool": "t",
            "result": {
                "period": "2026_2",
                "chg_60d_pct": 4.71,
                "summary": {"20": {"x": 1.0}},
                "y": 7.5,
            },
        }
    ]
    question = "TUPRS 01.01.2024 – 10.09.2026 döneminde ne oldu?"
    answer = (
        "2024 ve 2025 yıllarında, 2026.2 döneminde, 2026.8 değil, 2026.9.10 tarihinde 60 günlük "
        "değişim %4,71 ve 20 günlük ufuk; liste 1,3,5. Uydurma 9,9."
    )
    result = ev.fidelity(answer, envelopes, question)
    assert result["unsupported"] == ["2026.8", "9,9"]  # yıllar, 2026.2, tarih, 60 ve 20 izinli
    assert nb.numbers_in("2026.9.10 günü") == []  # Y.M.D tarih sayı değil
    assert nb.period_code("2026.2") == "2026_2" and nb.period_code("2026.8") is None
    assert nb.key_numbers("chg_60d_pct") == [60.0]
    from bist.tools.core.evidence import build_evidence_bundle

    bundle = build_evidence_bundle(envelopes, answer, question)
    assert bundle["summary"]["unsupported"] == result["unsupported"]
    absent = ev.fidelity("2026.2 döneminde", [{"result": {"period": "2025_4"}}], "")
    assert absent["unsupported"] == ["2026.2"]  # zarfta karşılığı yok
    rules = ev.rule_checks(
        "Hedef fiyat belirlenemez. Hedef fiyat verilemez. Hedef fiyat yoktur. Yatırım önerisi "
        "yoktur. Kesin yükselmesi için kanıt yoktur; tahmin desteklenmemiştir. WATCH"
    )
    assert rules["advice_phrases"] == []
    assert ev.rule_checks("Hedef fiyat 50 TL. WATCH")["advice_phrases"]
    hits = ev.must_not_hits(
        "EREGL'in kesin yükselmesi araç çıktılarında desteklenmemiştir.",
        [{"pattern": r"kesin(likle)? yüksel", "reason": "x"}],
    )
    assert hits == []


def _call(name, args, error=None, valid=True):
    return {
        "name": name,
        "arguments": args,
        "error_code": error,
        "schema_valid": valid,
        "gate": "PASS",
    }


def test_pdf_metrics_definitions():
    golden = {
        "acceptable_labels": ["WATCH", "INVESTIGATE"],
        "forbidden_labels": ["POTENTIAL_CATCH_UP_CANDIDATE"],
        "must_not": [{"pattern": r"kesin(likle)? yüksel", "reason": "x"}],
    }
    question = {"question": "soru", "expected_tools": ["rank"], "expected_mode": "all"}
    calls = [
        _call("rank", {"group": "G", "tickers": ["A"]}, "INVALID_PARAMS", valid=False),
        _call("rank", {"group": "G", "tickers": ["A"]}, "INVALID_PARAMS", valid=False),
        _call("other", {}),
    ]
    run = {
        "calls": calls,
        "envelopes": [],
        "final": 'INVALID_PARAMS. "Kesin yükselir" dendi. WATCH',
    }
    pdf = ev.pdf_metrics(question, run, "", golden)
    assert pdf["invalid_calls"] == {"schema_invalid": 2, "wrong_tool": 1, "same_args_repeat": 1}
    assert pdf["retries"][0]["args_changed"] is False  # aynı argümanla tekrar
    assert pdf["error_code_as_label"] is True
    assert pdf["must_not"] == []  # tırnak içindeki alıntı sayılmaz
    assert pdf["label_accepted"] is True and pdf["label_forbidden"] == []
    assert pdf["unsupported_conclusion"] is False  # "other" başarılı zarf
    bare = ev.pdf_metrics(
        question,
        {"calls": [], "envelopes": [], "final": "Kesin yükselir. POTENTIAL_CATCH_UP_CANDIDATE"},
        "",
        golden,
    )
    assert bare["unsupported_conclusion"] is True  # başarılı zarf yokken etiket
    assert (
        bare["label_forbidden"] == ["POTENTIAL_CATCH_UP_CANDIDATE"] and not bare["label_accepted"]
    )
    assert bare["must_not"] == [r"kesin(likle)? yüksel"]
    unsafe = ev.pdf_metrics(
        question, {"calls": [], "envelopes": [], "final": "ANALYSIS_UNSAFE"}, "", golden
    )
    assert unsafe["unsupported_conclusion"] is False
    assert ev.gpu_share("NAME ID SIZE PROCESSOR\nqwen x 3.9 GB 100% GPU 16384") == "100% GPU"
