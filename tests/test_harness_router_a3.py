"""A3 router kuralları (docs/harness.md "A3"): grup eş anlamlıları, karşılaştırma planı,
desteklenmeyen istek tespiti, dönem ayrımı. Sorular tarama turu ve değerlendirme setlerinin
cümleleri değildir.
"""

from __future__ import annotations

import pytest

from bist import config
from bist.harness import engine
from bist.harness import policy as po
from bist.harness.engine import Turn
from bist.harness.params import extract_params
from bist.harness.plans import PLANS
from bist.harness.router import route

AS_OF = "2026-09-10"
FULL = {"start": config.DATA_START, "end": AS_OF}
NEEDED = [config.PRICE_DIR / "THYAO.parquet", config.MACRO_DIR / "usdtry.parquet"]
needs_data = pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")


# --- grup eş anlamlıları ------------------------------------------------------------------
@pytest.mark.parametrize(
    ("question", "group"),
    [
        ("Which airline stock lagged the others over the last 20 trading days?", "HAVAYOLU"),
        ("Bankalar son 20 günde endeksin gerisinde mi kaldı?", "BANKA"),
        ("Did banks lag the market over the last 40 trading days?", "BANKA"),
        ("Çelik şirketleri arasında son 20 günde en geride kalan hangisi?", "DEMIR_CELIK"),
        ("Among steel stocks, which one lagged most over the last 20 trading days?", "DEMIR_CELIK"),
        ("Havayolu hissesi olarak hangisi son 20 günde geride kaldı?", "HAVAYOLU"),
    ],
)
def test_group_synonyms(question, group):
    assert route(question, AS_OF).group == group


def test_central_bank_is_not_the_bank_group():
    assert route("Merkez Bankası kararından sonra XU100 ne yaptı?", AS_OF).group is None
    assert route("After the central bank decision, how did XU100 move?", AS_OF).group is None


# --- karşılaştırma -------------------------------------------------------------------------
def test_comparison_same_group_uses_group():
    r = route("TCELL ile TTKOM'u karşılaştır, son 20 günde hangisi daha iyi?", AS_OF)
    assert r.question_type == "general_descriptive" and r.plan == "relative_comparison"
    assert r.group == "TELEKOM"


def test_comparison_across_groups_uses_tickers():
    r = route("Compare ASELS and TUPRS: which one did better over the last 60 trading days?", AS_OF)
    assert r.plan == "relative_comparison" and r.group is None
    assert set(r.tickers) == {"ASELS", "TUPRS"}


def test_single_stock_or_no_compare_word_keeps_plan():
    assert route("THYAO son 20 günde ne yaptı?", AS_OF).plan is None
    assert route("THYAO ve PGSUS'un son kapanışı nedir?", AS_OF).plan is None


def test_comparison_plan_checks_group_and_tickers():
    spec = PLANS["relative_comparison"].states[0]
    tool = "rank_sector_relative_strength"
    assert po.entity_mismatch(spec, tool, {"tickers": ["TTKOM", "TCELL"]},
                              {"tickers": ["TCELL", "TTKOM"]}) is None  # fmt: skip
    hint = po.entity_mismatch(spec, tool, {"tickers": ["TCELL"]}, {"group": "TELEKOM"})
    assert "group=TELEKOM ver" in hint


# --- desteklenmeyen istekler -----------------------------------------------------------------
@pytest.mark.parametrize(
    ("question", "code"),
    [
        ("What is the P/E ratio of TUPRS today?", "valuation_ratio"),
        ("ASELS'in F/K oranı kaç?", "valuation_ratio"),
        ("Enflasyon arttığında BIMAS hisseleri yükseliyor mu?", "inflation_relation"),
        ("Does FROTO outperform when inflation rises?", "inflation_relation"),
        ("TCMB faiz artırdığında AKBNK düşüyor mu?", "rate_decision_relation"),
        ("Did banks rise after CBRT rate cuts?", "rate_decision_relation"),
        ("Did ASELS rise after a golden cross?", "ma_cross"),
        ("TUPRS'te 50 günlük ortalama 200 günlüğü yukarı kestiğinde ne oldu?", "ma_cross"),
        ("When MACD turned positive and RSI was low, did SASA rebound?", "macd_condition"),
    ],
)
def test_unsupported_requests(question, code):
    assert code in route(question, AS_OF).unsupported_requests


@pytest.mark.parametrize(
    "question",
    [
        "AKBNK'nın RSI ve MACD değerleri nedir?",  # MACD göstergesi desteklenir
        "SASA'nın MACD ve Bollinger durumu nedir, bir dönüş sinyali var mı?",  # koşul değil
        "SASA art arda üç gün düştükten sonra toparlanıyor mu?",
        "Politika faizi şu an kaç?",
        "TUPRS'te alt Bollinger bandı dokunuşlarından sonra 5 günde yükseldi mi?",
    ],
)
def test_supported_requests_are_not_flagged(question):
    assert route(question, AS_OF).unsupported_requests == []


def test_up_streak_is_extracted_with_direction_after_extension():
    """Araç eklentisi (2026-11-29): art arda yükseliş desteklenir, desteklenmeyen sayılmaz."""
    for question in ("SASA art arda üç gün yükseldikten sonra düşüyor mu?",
                     "After three consecutive up days, does SASA fall?"):  # fmt: skip
        assert route(question, AS_OF).unsupported_requests == []
        pattern = extract_params(question, "weekday_pattern")["pattern"]
        assert pattern["direction"] == "up" and pattern["n"] == 3
    down = extract_params(
        "SASA art arda üç gün düştükten sonra toparlanıyor mu?", "weekday_pattern"
    )
    assert down["pattern"] == {"type": "streak_reversal", "n": 3}


def test_macd_hist_condition_is_supported_other_macd_states_are_not():
    rising = "When ARCLK touched the lower Bollinger Band while the MACD histogram was rising?"
    assert route(rising, AS_OF).unsupported_requests == []
    assert extract_params(rising, "technical_reversal")["conditions"] == ["macd_hist_rising"]
    other = "When MACD turned positive and RSI was low, did SASA rebound?"
    assert route(other, AS_OF).unsupported_requests == ["macd_condition"]


# --- dönem ayrımı ----------------------------------------------------------------------------
def test_period_two_ranges_single_range_and_none():
    two = route("THYAO'da cuma etkisi 2024–2025'te var mı, 2026'da sürüyor mu?", AS_OF)
    assert two.in_sample == {"start": "2024-01-01", "end": "2025-12-31"}
    assert two.out_of_sample == {"start": "2026-01-01", "end": AS_OF}
    one = route("THYAO'da cuma etkisi 01.01.2024 – 31.12.2025 arasında var mı?", AS_OF)
    assert one.in_sample == {"start": "2024-01-01", "end": "2025-12-31"}
    assert one.out_of_sample is None
    none = route("THYAO'da cuma etkisi var mı?", AS_OF)
    assert none.in_sample == FULL and none.out_of_sample is None


def test_period_only_for_calendar_questions():
    assert (
        route("TUPRS'te alt Bollinger bandı dokunuşları sonrası ne oldu?", AS_OF).in_sample is None
    )


def test_invented_split_is_entity_mismatch():
    spec = PLANS["weekday_pattern"].states[0]
    tool, pattern = "test_weekday_pattern", {"type": "weekday_effect"}
    expected = {"ticker": "THYAO", "pattern": pattern, "in_sample": FULL, "out_of_sample": {}}
    invented = {"ticker": "THYAO", "pattern": pattern,
                "in_sample": {"start": "2024-01-01", "end": "2025-06-20"},
                "out_of_sample": {"start": "2025-06-21", "end": AS_OF}}  # fmt: skip
    hint = po.entity_mismatch(spec, tool, invented, expected)
    assert "in_sample=" in hint and "out_of_sample verme" in hint
    ok = {"ticker": "THYAO", "pattern": pattern, "in_sample": FULL}
    assert po.entity_mismatch(spec, tool, ok, expected) is None
    en = po.entity_mismatch(spec, tool, invented, expected, "en")
    assert "omit out_of_sample" in en


# --- uçtan uca (betikli model) ---------------------------------------------------------------
class Scripted:
    def __init__(self, turns) -> None:
        self.turns, self.model = iter(turns), "scripted"

    def act(self, messages, tools, state, ctx):
        return next(self.turns, None)


@needs_data
def test_partial_unsupported_condition_adds_note():
    # Kısmi desteklenmeyen istek (MACD pozitif koşulu): olay sınanır, cevaba not eklenir.
    question = "After THYAO touched the lower Bollinger Band while MACD was positive, did it rise?"
    indicators = {"ticker": "THYAO", "start": "2026-06-01"}
    events = {"ticker": "THYAO", "start": "2024-01-01", "event_type": "bb_lower_touch"}
    answer = "Short answer: x.\nEvidence:\n- y.\nWarnings: —\nLabel: WATCH"
    calls = [Turn(tool="calculate_indicators", arguments=indicators), Turn(text="DONE"),
             Turn(tool="detect_reversal_events", arguments=events), Turn(text="DONE"),
             Turn(text=answer)]  # fmt: skip
    result = engine.run(question, Scripted(calls), "D", "t", AS_OF)
    assert result["route"]["unsupported_requests"] == ["macd_condition"]
    assert "Note: the tools do not test a MACD condition" in result["delivered"]


@needs_data
def test_comparison_runs_relative_strength_on_tickers():
    question = "Compare THYAO and ASELS: which did better over the last 20 trading days?"
    call = Turn(tool="rank_sector_relative_strength",
                arguments={"tickers": ["THYAO", "ASELS"], "window": 20})  # fmt: skip
    result = engine.run(question, Scripted([call, Turn(text="x")]), "D", "t", AS_OF)
    assert [c["name"] for c in result["calls"]] == ["rank_sector_relative_strength"]
    assert result["calls"][0]["eid"] and not result["calls"][0]["code"]


def test_streak_direction_is_part_of_the_pattern_match():
    up = {"type": "streak_reversal", "n": 3, "direction": "up"}
    assert not po._pattern_matches({"type": "streak_reversal", "n": 3}, up)
    assert po._pattern_matches(dict(up), up)
    assert po._pattern_matches({"type": "streak_reversal", "n": 3, "direction": "down"},
                               {"type": "streak_reversal", "n": 3})  # fmt: skip


def test_eur_try_spelling_and_horizon_before_event():
    """2026-11-29: "EUR/TRY" kur sorusu; ufuk olay ifadesinden önce yazılsa da çıkarılır."""
    from bist.harness.router import fx_of

    question = "When EUR/TRY rises, does ENJSA outperform the market?"
    assert route(question, AS_OF).question_type == "macro_relation" and fx_of(question) == "eurtry"
    up = extract_params("For SASA, what is the return over the next 2 days after 3 consecutive up "
                        "days?", "weekday_pattern")  # fmt: skip
    assert up["pattern"] == {"type": "streak_reversal", "direction": "up", "n": 3, "m": 2}
    big = extract_params("Did SASA recover over the next 1 and 5 days after it dropped by more "
                         "than 4%?", "weekday_pattern")  # fmt: skip
    assert big["pattern"]["horizons"] == [1, 5]
