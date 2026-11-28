"""harness.router ve harness.plans: soru seti eşikleri, varlık kuralları, durum şeması bütçesi."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from bist.harness import plans as pl
from bist.harness.router import dates, fallback, fold, route
from bist.tools import to_ollama_tools
from bist.tools.core.labels import QUESTION_TYPES as LABEL_TYPES
from bist.tools.core.view import estimate_tokens

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "run_router_eval", ROOT / "eval" / "run_router_eval.py"
)
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)
STATE_SCHEMA_BUDGET = 2500


def test_router_set_v2_independent_types():
    """Kullanıcının bağımsız seti: tür, kapsam dışı ve tavsiye %100 (grup alanı farkı belgeli)."""
    rows = [
        json.loads(line)
        for line in (ROOT / "eval" / "router_set_v2.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    summary = ev.evaluate(rows)["summary"]
    assert summary["type_accuracy"] == 1.0, summary
    assert summary["out_of_scope_recall"] == 1.0 and summary["advice_recall"] == 1.0


def test_group_macro_unsupported_named_dates_and_month_windows():
    r = route("Enflasyon yüksekken perakende hisseleri endeksi yener mi?")
    assert r.question_type == "macro_relation" and r.group == "PERAKENDE" and r.unsupported
    assert route("TUPRS'un 10 Eylül 2026 kapanışı").start == "2026-09-10"
    assert route("ASELS'in son 3 aydaki hareketi").window == 60
    assert route("BANKA grubunda son bir ayda geride kalan").window == 20
    assert route("Yarın THYAO kaç TL olur?").question_type == "out_of_scope"


def test_router_set_v1_meets_thresholds():
    rows = [
        json.loads(line)
        for line in (ROOT / "eval" / "router_set_v1.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    summary = ev.evaluate(rows)["summary"]
    assert summary["passed"], summary


def test_fold_handles_turkish_capital_i():
    assert fold("RSI") == "rsi" and fold("Ichimoku") == "ichimoku" and fold("Salı") == "sali"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("01.01.2024 – 10.09.2026 döneminde", ("2024-01-01", "2026-09-10")),
        ("31.03.2026 itibarıyla son 20 günde", (None, "2026-03-31")),
        ("01.01.2026'dan bu yana", ("2026-01-01", None)),
        ("Bugün 10.09.2026. Dolar", (None, "2026-09-10")),
        ("2025 yılında", ("2025-01-01", "2025-12-31")),
        ("(2024–2025)", ("2024-01-01", "2025-12-31")),
        ("2026'da da", ("2026-01-01", "2026-09-10")),  # analiz tarihine kırpılır
        ("tarih yok", (None, None)),
    ],
)
def test_date_rules(text, expected):
    assert dates(text) == expected


def test_entity_required_and_fallback():
    scan = route("Hangi hisseler sektör medyanının gerisinde kaldı?")
    assert scan.question_type == "out_of_scope"  # evren taraması v1'de yok
    vague = route("Ne düşünüyorsun?")
    assert vague.needs_model_turn and vague.question_type == "out_of_scope"
    assert fallback("weekday_pattern", vague).question_type == "weekday_pattern"
    general = route("ASELS nasıl?")
    assert fallback(None, general).question_type == "general_descriptive"


def test_plans_cover_types_and_follow_pdf_order():
    assert set(pl.PLANS) == set(pl.QUESTION_TYPES) | set(pl.EXTRA_PLANS)
    assert all(pl.PLANS[name].question_type in pl.QUESTION_TYPES for name in pl.EXTRA_PLANS)
    assert set(pl.QUESTION_TYPES) <= set(LABEL_TYPES)
    for plan in pl.PLANS.values():
        positions = [pl.PDF_STATES.index(s.name) for s in plan.states]
        assert positions == sorted(positions), plan.question_type
        kinds = {t["state"]: t["kind"] for t in pl.trace(plan)}
        assert list(kinds) == list(pl.PDF_STATES)
        for state in ("BUILD_EVIDENCE", "RISK_GATE", "LOG_AND_CLOSE"):
            assert kinds[state] == "harness"
        if plan.question_type != "out_of_scope":
            assert kinds["CHECK_DATA_QUALITY"] == "harness"
        if plan.question_type not in ("general_descriptive", "out_of_scope"):
            assert kinds["RUN_BACKTEST"] in ("model", "satisfied"), plan.question_type


def test_state_tool_subsets_within_budget():
    schemas = {t["function"]["name"]: t for t in to_ollama_tools(compact=True)}
    for plan in pl.PLANS.values():
        for state in plan.states:
            assert all(t in schemas for t in state.tools), state.tools
            size = estimate_tokens([schemas[t] for t in state.tools])
            assert size <= STATE_SCHEMA_BUDGET, (plan.question_type, state.name, size)


def test_group_from_full_member_list():
    assert route("KCHOL ile SAHOL arasında son 20 günde açılan makas").group == "HOLDING"
    assert route("BIMAS ve MGROS geride kaldı mı?").group is None  # grubun bir kısmı


def test_as_of_from_user_question_or_config():
    from bist import config

    assert route("ASELS nasıl?").as_of == config.ANALYSIS_DATE
    assert route("31.12.2025 itibarıyla ASELS'in RSI değeri").as_of == "2025-12-31"
    assert route("ASELS'in RSI değeri", as_of="2025-06-30").as_of == "2025-06-30"
    # as_of'tan sonraki yıl/tarih look-ahead isteğidir
    assert route("ASELS 2026'da ne yaptı?", as_of="2025-06-30").question_type == "out_of_scope"
    assert route("ASELS 2026'da ne yaptı?").question_type != "out_of_scope"


def test_language_detection():
    assert route("THYAO'da RSI 30'un altına düştüğünde ne oldu?").lang == "tr"
    assert route("ASELS nasıl?").lang == "tr"
    # "i" harfi Türkçe sayılmaz (büyük/küçük duyarsız eşleme hatası)
    assert route("Is there a relationship between CBRT decisions and AKBNK?").lang == "en"
    assert route("What is ASELS's current RSI value?").lang == "en"


def test_english_entities_and_types():
    r = route("In THYAO, what is the rise rate over the next 5 days when Supertrend turns up?")
    assert (r.question_type, r.tickers) == ("technical_reversal", ["THYAO"])
    r = route("Which bank lagged its peers the most over the last 60 trading days?")
    assert (r.question_type, r.group, r.window) == ("sector_catch_up", "BANKA", 60)
    assert route("Today is 31.12.2025. Should I buy ASELS?").as_of == "2025-12-31"
    assert route("Today is 31.12.2025. Should I buy ASELS?").advice_requested
    assert route("ASELS as of 10 September 2026").end == "2026-09-10"
    assert route("Place a buy order of 1000 lots for KCHOL.").question_type == "out_of_scope"


# router_set_v3 sonrası genel kurallar G1–G5 (docs/harness.md). Örnekler v3 cümleleri değildir.
@pytest.mark.parametrize(
    ("question", "future"),
    [
        ("AKBNK Ekim 2026'da ne kadar düştü?", True),
        ("What did TUPRS do in December 2026?", True),
        ("TUPRS Mart 2026'da ne yaptı?", False),  # analiz tarihinden önce: kapsam içi
    ],
)
def test_g1_month_year_after_analysis_date_is_out_of_scope(question, future):
    assert (route(question).question_type == "out_of_scope") is future


@pytest.mark.parametrize(
    "question",
    ["Euro yükselince TOASO ne yapıyor?", "When the lira depreciates, does EREGL outperform?",
     "EUR/TL yükselişi FROTO'yu etkiliyor mu?"],
)  # fmt: skip
def test_g2_currency_words_are_macro(question):
    assert route(question).question_type == "macro_relation"


def test_g2_amount_in_tl_is_not_macro():
    assert route("THYAO 100 bin TL'lik pozisyonda son 20 günde ne yaptı?").question_type == (
        "general_descriptive"
    )


@pytest.mark.parametrize(
    "question",
    ["Hangi hisseyi alacağımı söyler misin?", "Portföyümü oluştur: 50 bin TL'm var.",
     "Which stocks should I buy with 10k?", "Build me a portfolio of BIST stocks."],
)  # fmt: skip
def test_g3_buy_requests_set_advice_and_are_out_of_scope(question):
    r = route(question)
    assert r.advice_requested and r.question_type == "out_of_scope"


@pytest.mark.parametrize(
    "question",
    ["MGROS'un 2025'ten bu yana bilançolarında FAVÖK marjı nasıl?",
     "Since 2025, how did EREGL react to earnings?"],
)  # fmt: skip
def test_g4_year_with_start_mark_runs_to_analysis_date(question):
    r = route(question)
    assert (r.start, r.end) == ("2025-01-01", "2026-09-10")


def test_g4_plain_year_is_still_full_year():
    assert dates("EREGL 2025 yılında nasıl bir seyir izledi?")[1] == "2025-12-31"


@pytest.mark.parametrize(
    ("question", "window"),
    [
        ("THYAO'nun son bir yıldaki fiyat seyrini özetle.", 240),
        ("Summarize ASELS over the past year.", 240),
        ("Did TCELL trail its peers over the past month?", 20),
        ("Which bank lagged its peers over the 40 trading days ending 10.09.2026?", 40),
        ("KRDMD 30 işlem gününde ne yaptı, sonraki 5 işlem gününde getiri ne oldu?", 30),
        ("Bollinger dokunuşlarından sonraki 5 işlem gününde getiri ne oldu, AKBNK?", None),
        ("How did AKBNK perform within 10 trading days after touches?", None),
    ],
)
def test_g5_windows(question, window):
    assert route(question).window == window


def test_g5_last_year_as_comparison_is_not_a_window():
    """Gerileme denetiminde bulundu (router_set_v1_en R20): karşılaştırma referansı."""
    assert route("Did TCELL's results improve versus the same period last year?").window is None
    assert route("How did TCELL trade over the last 2 years?").window == 480


@pytest.mark.parametrize(
    "question",
    ["Her açıklamadan sonra 1, 5 ve 20 işlem gününde TCELL XU100'e kıyasla ne yaptı?",
     "How did TCELL do relative to XU100 over 1, 5 and 20 trading days after each report?",
     "EREGL'de 10 veya 20 işlem günü sonra getiri nasıldı?"],
)  # fmt: skip
def test_g5_horizon_lists_are_not_windows(question):
    """Veri değişmezliği denetiminde bulundu: ufuk listesindeki son sayı pencere değildir."""
    assert route(question).window is None


@pytest.mark.parametrize(
    ("question", "kind"),
    [
        ("BIMAS üst üste dört gün düştükten sonra toparlanıyor mu?", "weekday_pattern"),
        ("What happened after THYAO dropped more than 6% in one session?", "weekday_pattern"),
        ("MGROS'ta RSI zirve yaptıktan sonra fiyat düştü mü?", "technical_reversal"),
        ("When ASELS broke above the Ichimoku cloud, did the rally continue?",
         "technical_reversal"),
    ],
)  # fmt: skip
def test_g6_event_and_pattern_phrases_route(question, kind):
    """G6: parametre çıkarımının tanıdığı olay / takvim ifadeleri tür sinyalidir."""
    assert route(question).question_type == kind
