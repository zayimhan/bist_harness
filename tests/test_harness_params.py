"""harness.params: sorudan parametre çıkarımı (docs/harness.md; tutucu, TR/EN).

Örnekler router_set_v3 ve param_set_v1 cümleleri değildir (değerlendirme setleri ayrı kalır).
"""

from __future__ import annotations

import pytest

from bist.harness import policy as po
from bist.harness.params import extract_params
from bist.harness.plans import PLANS

WP, TR, SC, FR = "weekday_pattern", "technical_reversal", "sector_catch_up", "fundamental_reaction"


@pytest.mark.parametrize(
    ("question", "pattern"),
    [
        ("EREGL'de perşembe günleri diğer günlerden farklı mı?", {"type": "weekday_effect"}),
        ("Is there a day-of-the-week effect in TCELL?", {"type": "weekday_effect"}),
        ("BIMAS cuma günleri ortalamanın üstünde mi kapanıyor, ortalamadan fazla mı?",
         {"type": "weekday_effect"}),
        ("MGROS pazartesi ve salı düşüp çarşamba–cuma yükseliyor mu?",
         {"type": "week_sequence", "signs": "DDUUU"}),
        ("Does TTKOM fall on Thursday and rise on Friday?",
         {"type": "week_sequence", "signs": "AAADU", "condition_days": 4}),
        ("Does ASELS rise Monday to Wednesday and fall Thursday–Friday?",
         {"type": "week_sequence", "signs": "UUUDD"}),
        ("THYAO üst üste dört gün düştükten sonraki üç günde toparlanıyor mu?",
         {"type": "streak_reversal", "n": 4, "m": 3}),
        ("After two consecutive down days in BIMAS, does the next day bounce?",
         {"type": "streak_reversal", "n": 2, "m": 1}),  # H1: next day -> m = 1
        ("TUPRS'ın %4'ten fazla düştüğü günlerden sonra 3 ve 10 günde ne oldu?",
         {"type": "large_move_reversal", "threshold_pct": 4.0, "horizons": [3, 10]}),
        ("What happened after ASELS dropped more than 7% in a day?",
         {"type": "large_move_reversal", "threshold_pct": 7.0}),
    ],
)  # fmt: skip
def test_weekday_patterns(question, pattern):
    assert extract_params(question, WP).get("pattern") == pattern


@pytest.mark.parametrize(
    "question",
    ["THYAO'da haftalık getiriler nasıl?", "Pazartesi THYAO ne yaptı?"],
)
def test_no_pattern_when_unclear(question):
    assert "pattern" not in extract_params(question, WP)


@pytest.mark.parametrize(
    ("question", "event"),
    [
        ("ASELS üst Bollinger bandına değdiğinde ne oluyor?", "bb_upper_touch"),
        ("When the Supertrend in EREGL flipped down, what happened next?", "supertrend_flip_down"),
        ("TCELL KAMA'yı yukarı kestiğinde getiri nasıl?", "kama_cross_up"),
        ("After BIMAS broke below the Ichimoku cloud, did it keep falling?", "cloud_breakout_down"),
        ("THYAO'da RSI zirve yaptıktan sonra 5 gün içinde düştü mü?", "rsi_peak"),
        # BB olayı varken RSI dibi koşuldur (hocanın S3 kalıbı)
        ("MAVI alt Bollinger bandına RSI dibi ve yüksek hacimle değdiğinde ne oldu?",
         "bb_lower_touch"),
    ],
)  # fmt: skip
def test_events(question, event):
    assert extract_params(question, TR).get("event_type") == event


def test_conditions_horizons_and_unsupported_are_measured_only():
    out = extract_params(
        "MAVI alt Bollinger bandına RSI dibi ve yüksek hacimle, Supertrend düşüş yönündeyken "
        "değdiğinde 1, 3 ve 10 günde ne oldu? MACD de kesişti mi?",
        TR,
    )
    assert out["conditions"] == ["high_volume", "rsi_low", "supertrend_down"]
    assert out["horizons"] == [1, 3, 10] and out["unsupported_conditions"] == ["macd"]


def test_two_events_are_ambiguous():
    q = "EREGL alt Bollinger bandına değdiğinde ve Supertrend yükselişe döndüğünde ne oldu?"
    assert "event_type" not in extract_params(q, TR)


def test_strategy_hold_and_window_not_horizon():
    out = extract_params("Backtest a strategy buying ARCLK on RSI troughs, hold 15 days.", TR)
    assert out["strategy"] == "reversal_event" and out["event_type"] == "rsi_trough"
    assert "horizons" not in out  # tutma süresi ufuk değildir
    assert extract_params("Varyant B stratejisini AKBNK için sına.", TR)["strategy"] == "variant_b"
    sector = extract_params("Son 20 işlem gününde geride kalan banka 5 ve 10 günde kapandı mı?", SC)
    assert sector == {"strategy": "sector_catch_up", "horizons": [5, 10]}


@pytest.mark.parametrize(
    ("question", "improvement"),
    [
        ("FAVÖK marjı iyileşen çeyreklerde EREGL'in tepkisi daha iyi mi?", "ebitda_margin"),
        ("Did TUPRS react better after quarters with rising net income growth?",
         "net_income_growth"),
        ("Hasılat büyümesi güçlü çeyreklerde BIMAS nasıl tepki verdi?", "revenue_growth"),
        ("FAVÖK marjı ve net borç/FAVÖK nasıl değişti, iyileşen çeyrekler?", None),
        ("Marj ve borçluluk nasıl seyretti?", None),
    ],
)  # fmt: skip
def test_improvement(question, improvement):
    assert extract_params(question, FR).get("improvement") == improvement


def test_pattern_mismatch_hint_and_defaults():
    spec = PLANS[WP].states[0]
    want = {"ticker": "EREGL", "pattern": {"type": "weekday_effect"}}
    copied = {"ticker": "EREGL", "pattern": {"type": "week_sequence", "signs": "DDDUU"}}
    hint = po.entity_mismatch(spec, "test_weekday_pattern", copied, want)
    assert hint == ('Sorudaki varlıkla çelişiyor. test_weekday_pattern: '
                    'pattern={"type": "weekday_effect"} ver.')  # fmt: skip
    ok = {"ticker": "EREGL", "pattern": {"type": "weekday_effect"}}
    assert po.entity_mismatch(spec, "test_weekday_pattern", ok, want) is None
    # condition_days varsayılan bloğa eşitse verilmesi gerekmez
    seq = {"ticker": "X", "pattern": {"type": "week_sequence", "signs": "dddUU"}}
    exp = {"ticker": "X", "pattern": {"type": "week_sequence", "signs": "DDDUU"}}
    assert po.entity_mismatch(spec, "test_weekday_pattern", seq, exp) is None
    fr = PLANS[FR].states[1]
    margin = {"ticker": "X", "improvement": "ebitda_margin"}
    assert po.entity_mismatch(fr, "calculate_fundamental_change", {"ticker": "X"}, margin) is None
