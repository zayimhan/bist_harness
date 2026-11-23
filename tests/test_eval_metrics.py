"""eval/run_model_eval.py'deki ölçüm fonksiyonları (sayı çıkarma, sadakat, kurallar)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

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
    assert sorted(ev.candidates(token)) == pytest.approx(sorted(expected))


def test_numbers_skip_dates_and_list_numbers():
    text = "1. Dönem 01.01.2024 – 31.12.2025, 2026-01-01: ortalama %1,36 ve 19 hafta."
    assert ev.numbers_in(text) == ["1,36", "19"]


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


@pytest.mark.skipif(not BASE_V1.exists(), reason="base_v1 sonuçları yok")
def test_rescoring_base_v1_reproduces_stored_numbers():
    """Kayıtlı koşulardan yeniden puanlama: sadakat ve kural bulguları birebir aynı.

    Sayı ayrıştırıcısı ortak modüle taşındığında eval sonuçlarının değişmediğinin kanıtı.
    """
    import json

    system = (SCRIPT.parent / "prompts" / "system_v1.txt").read_text(encoding="utf-8")
    questions = {
        q["id"]: q
        for q in map(
            json.loads, (SCRIPT.parent / "questions" / "sample_v0.jsonl").open(encoding="utf-8")
        )
    }
    records = [json.loads(line) for line in BASE_V1.open(encoding="utf-8")]
    assert len(records) == 16
    for record in records:
        shown = [json.loads(m["content"]) for m in record["messages"] if m["role"] == "tool"]
        allowed = " ".join(
            [system, questions[record["question_id"]]["question"], ev.METHOD_CONSTANTS]
        )
        assert ev.fidelity(record["final"], shown, allowed) == record["score"]["fidelity"]
        assert ev.rule_checks(record["final"]) == record["score"]["rules"]
