"""A4 doğrulayıcı anlam denetimleri (docs/harness.md "A4"): p sayısı, yön sözcüğü (olumsuzluk
kalıplarıyla), korelasyon adı, sorulan ufuk. Sentetik zarflar; tarama turu cevapları değildir."""

from __future__ import annotations

import pytest

from bist.harness.validator import semantic_checks

EVENTS = {"tool": "detect_reversal_events", "gate": "PASS", "warnings": [],
          "result": {"summary": {"5": {"p_value": 0.3419, "diff_pp": 15.8, "n": 10}}}}  # fmt: skip
REACTION = {"tool": "calculate_fundamental_change", "gate": "PASS", "warnings": [],
            "result": {"improving": {"mean_pp": -1.11}, "other": {"mean_pp": 3.81}}}  # fmt: skip
MACRO = {"tool": "get_macro_context", "gate": "PASS", "warnings": [],
         "result": {"relation": {"correlation": {"stock_lag0": -0.1131, "xu100_lag0": -0.3578,
                                                 "excess_vs_xu100_lag0": 0.1545}}}}  # fmt: skip


def check(answer: str, envelopes, lang: str, horizons=None):
    return semantic_checks(answer, envelopes, "", lang, horizons)[:2]


def test_horizon_is_info_when_not_soft():
    answer = "Kısa cevap: 20 günde ortalama 1,2 puan.\nKanıt:\n- x\nUyarılar: —"
    hard, soft, info = semantic_checks(answer, [], "", "tr", [5], horizon_soft=False)
    assert not hard and not soft and info == ["Sorulan ufuk cevapta yok: 5 gün"]


# --- p sayısı (sert) ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("answer", "lang", "caught"),
    [
        ("Kanıt: 1 günde başarı %70,0, p 15,8 puan.", "tr", True),
        ("Kanıt: 5 günde başarı %70,0, p 0,3419.", "tr", False),
        ("Evidence: success 70.0%, p 15.8 pp.", "en", True),
        ("Evidence: success 70.0%, p-value 0.3419.", "en", False),
    ],
)
def test_p_number_must_come_from_a_p_field(answer, lang, caught):
    hard, _ = check(answer, [EVENTS], lang)
    assert bool(hard) is caught, hard


def test_correction_text_does_not_exempt_the_same_error():
    # [DÜZELT] mesajı izinli metne eklenir ve işaretlenen sayıyı içerir; düzeltilmiş cevapta aynı
    # hata yine yakalanır.
    allowed = "[DÜZELT]\n- p diye yazılan sayı bir p alanı değil: 15,8 (success_rate_diff_pct)"
    hard, _, _ = semantic_checks("Kanıt: başarı %70,0, p 15,8 puan.", [EVENTS], allowed, "tr")
    assert hard


# --- yön sözcüğü (sert; olumsuzluk kalıpları doğru) ---------------------------------------------
@pytest.mark.parametrize(
    ("answer", "lang", "caught"),
    [
        ("Improving quarters beat the sector by an average of −1.11 pp.", "en", True),
        ("Improving quarters beat the sector by 1.11 pp.", "en", True),  # işaret düşürülmüş
        ("Improving quarters did not beat the sector (−1.11 pp).", "en", False),
        ("Improving quarters lagged the sector by −1.11 pp.", "en", False),
        ("Non-improving quarters beat the sector by 3.81 pp.", "en", False),
        ("İyileşen çeyrekler sektörü ortalama −1,11 puan yendi.", "tr", True),
        ("İyileşen çeyrekler sektörü yenemedi (−1,11 puan).", "tr", False),
        ("İyileşen çeyrekler sektörün −1,11 puan geride kaldı.", "tr", False),
        ("İyileşmeyen çeyrekler sektörü 3,81 puan geçti.", "tr", False),
    ],
)
def test_direction_word_and_sign(answer, lang, caught):
    hard, _ = check(answer, [REACTION], lang)
    assert bool(hard) is caught, hard


# --- korelasyon adı (yumuşak) ----------------------------------------------------------------
@pytest.mark.parametrize(
    ("answer", "lang", "caught"),
    [
        ("Evidence: correlation stock–XU100 −0.3578.", "en", True),
        ("Evidence: XU100–USD/TRY correlation −0.3578.", "en", False),
        ("Evidence: TUPRS–USD/TRY correlation −0.1131.", "en", False),
        ("Evidence: excess return–USD/TRY correlation 0.1545.", "en", False),
        ("Kanıt: hisse–XU100 korelasyonu −0,3578.", "tr", True),
        ("Kanıt: TUPRS'un kur korelasyonu −0,1131, XU100'ün −0,3578.", "tr", False),
    ],
)
def test_correlation_name_matches_field(answer, lang, caught):
    hard, soft = check(answer, [MACRO], lang)
    assert not hard and bool(soft) is caught, soft


# --- sorulan ufuk (yumuşak) --------------------------------------------------------------------
def test_asked_horizon_in_answer_body():
    tr = "Kısa cevap: 13 olayda 5 günde 11 yükseliş.\nKanıt:\n- 3 günde 9.\nUyarılar: 10 gün"
    assert check(tr, [EVENTS], "tr", [10])[1] == [
        "Sorulan ufuk cevapta yok: 10 gün"
    ]  # Uyarılar sayılmaz
    assert check(tr, [EVENTS], "tr", [3, 5])[1] == []  # Kanıt'ta geçen ufuk da sayılır
    en = "Short answer: within 10 days the price rose in 12 of 13 events.\nEvidence:\n- x"
    assert check(en, [EVENTS], "en", [10])[1] == []
    assert check(en, [EVENTS], "en", [3, 10])[1] == [
        "Asked horizon missing from the answer: 3 days"
    ]
