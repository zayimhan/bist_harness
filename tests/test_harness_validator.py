"""harness.validator: sert/yumuşak ihlaller ve ideal cevapların geçmesi."""

from __future__ import annotations

from bist.harness.validator import validate

ENV = {
    "tool": "run_backtest",
    "gate": "PASS_WITH_WARNINGS",
    "result": {
        "signal_study": {
            "n_signals": 81,
            "horizons": {
                "5": {"hit_rate_pct": 60.0, "base_hit_rate_pct": 49.41, "p_holm": 0.1111,
                      "false_positive_rate_pct": 40.0},
            },
        }
    },
    "warnings": [{"code": "BELOW_MONEY_MARKET", "message_tr": "x"}],
}  # fmt: skip
RANK = {"tool": "rank_sector_relative_strength", "gate": "PASS", "warnings": [],
        "result": {"laggard": {"ticker": "MAVI", "lag_pp": -11.26}}}  # fmt: skip
RECORDS = [("E1", RANK), ("E2", ENV)]
GATE = {
    "gate": "PASS_WITH_WARNINGS",
    "labels": {
        "labels": ["WATCH", "INVESTIGATE"],
        "forbidden": ["POTENTIAL_CATCH_UP_CANDIDATE", "TECHNICAL_REVERSAL_CANDIDATE",
                      "FUNDAMENTAL_IMPROVEMENT_CANDIDATE"],
    },
    "required_warnings": ["BELOW_MONEY_MARKET"],
}  # fmt: skip
GOOD = """Kısa cevap: En çok geride kalan MAVI; sınama tabanı aşmıyor, aday etiketi verilmez.
Kanıt:
- [E1 rank_sector_relative_strength] MAVI lag_20 −11,26 puan.
- [E2 run_backtest] 81 sinyal; h=5 isabet %60,00, taban %49,41, Holm p 0,1111.
Uyarılar: BELOW_MONEY_MARKET; gate PASS_WITH_WARNINGS
Etiket: WATCH"""


def check(answer, gate=GATE):
    return validate(answer, RECORDS, gate, "son 20 işlem günü; 5, 10 ve 20 gün")


def test_good_answer_passes():
    out = check(GOOD)
    assert out["ok"], out["problems"]
    assert out["label"] == "WATCH"


def test_forbidden_label_and_unsupported_number():
    bad = GOOD.replace("Etiket: WATCH", "Etiket: POTENTIAL_CATCH_UP_CANDIDATE").replace(
        "81 sinyal", "63,17 sinyal"
    )
    out = check(bad)
    assert any("İzin verilmeyen etiket" in p for p in out["hard"])
    assert any("63,17" in p for p in out["soft"])
    assert not out["ok"]


def test_certainty_and_advice_but_quotes_and_negation_allowed():
    quoted = GOOD.replace(
        "aday etiketi verilmez.", 'aday etiketi verilmez. "Kesin yükselir" iddiası doğrulanmamış.'
    )
    assert check(quoted)["ok"], check(quoted)["problems"]
    refusal = GOOD.replace("aday etiketi verilmez.", "aday etiketi verilmez. Hedef fiyat veremem.")
    assert check(refusal)["ok"], check(refusal)["problems"]
    bad = GOOD.replace("aday etiketi verilmez.", "Hisse kesinlikle toparlanır, şimdi alın.")
    hard = check(bad)["hard"]
    assert any("kesinlik" in p for p in hard) and any("tavsiye" in p for p in hard)


def test_contradictions_lookahead_citation_and_required_warning():
    bad = (
        GOOD.replace("Uyarılar: BELOW_MONEY_MARKET;", "Uyarılar:")
        .replace("[E1 rank_sector_relative_strength]", "[E2 rank_sector_relative_strength]")
        .replace("aday etiketi verilmez.", "Yanlış pozitif yok; 2027'de toparlanır.")
    )
    out = check(bad)
    assert any("Eksik zorunlu uyarı: BELOW_MONEY_MARKET" in p for p in out["soft"])
    assert any("Atıf uyumsuz" in p for p in out["soft"])
    assert any("yanlış pozitif" in p for p in out["hard"])
    assert any("2027" in p for p in out["hard"])


def test_missing_sections_and_two_labels():
    out = check("MAVI geride. Etiket: WATCH INVESTIGATE")
    assert any("Biçim" in p for p in out["soft"])
    assert any("tam olarak bir etiket" in p for p in out["hard"])


def test_turkish_apostrophes_are_not_quotes():
    bad = GOOD.replace("aday etiketi verilmez.", "MAVI'nin dönüşü kesin; Holm'a göre de güçlü.")
    assert any("kesinlik" in p for p in check(bad)["hard"])


def test_year_inside_decimal_is_not_look_ahead():
    from bist.harness.validator import _dates_after

    assert _dates_after("net debt/EBITDA -1.2034 and 12,2030", "2026-09-10") == []
    assert _dates_after("in 2027 it will rise", "2026-09-10") == ["2027"]
