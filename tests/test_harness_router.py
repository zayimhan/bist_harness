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
    assert set(pl.PLANS) == set(pl.QUESTION_TYPES)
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
