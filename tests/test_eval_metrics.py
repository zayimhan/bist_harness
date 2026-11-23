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


def test_compact_view_drops_sources_and_params():
    envelope = {"tool": "t", "params": {"a": 1}, "sources": [], "result": {"x": 1}}
    assert ev.compact(envelope) == {"tool": "t", "result": {"x": 1}}
