"""tools.strategies: fizibilite yalnız sayar; varyant girdileri point-in-time (gerçek veri).

Gerçek fiyat, KAP ve makro verisi yoksa atlanır.
"""

from __future__ import annotations

import pandas as pd
import pytest

from bist import config
from bist.analytics import backtest as bt
from bist.analytics import events as ev
from bist.analytics import strategies as st
from bist.datastore import trading_calendar
from bist.datastore.fundamentals import load_statements
from bist.tools import strategies as ts

NEEDED = [
    config.MACRO_DIR / "usdtry.parquet",
    *(config.PRICE_DIR / f"{s}.parquet" for s in ["TUPRS", "AKBNK", "XU100"]),
]
pytestmark = pytest.mark.skipif(
    not all(p.exists() for p in NEEDED), reason="gerçek fiyat/makro verisi yok"
)


def _forbid(*_args, **_kwargs):
    raise AssertionError("fizibilite getiri/isabet/p hesaplamamalı")


def test_feasibility_never_computes_returns(monkeypatch):
    for name in (
        "forward_returns",
        "attach_outcomes",
        "all_days_table",
        "peer_median",
        "study_stats",
        "simulate_portfolio",
        "buy_and_hold",
        "performance",
    ):
        monkeypatch.setattr(bt, name, _forbid)
    monkeypatch.setattr(ev, "binomial_p_value", _forbid)
    out = ts.feasibility()
    assert out["period"] == list(st.DEV_PERIOD)
    assert out["final"] == st.V1_PARAMS  # dokümandaki fizibilite sonucu
    assert [r["counts"] for r in out["rounds"]] == [
        {"variant_a": 28, "variant_b": 13, "variant_c": 6, "variant_d": 6},
        {"variant_a": 39, "variant_b": 20, "variant_c": 10, "variant_d": 10},
        {"variant_a": 39, "variant_b": 23, "variant_c": 12, "variant_d": 12},
    ]
    for counts in (r["counts"] for r in out["rounds"]):
        assert set(counts) == set(st.VARIANTS)
        assert counts["variant_a"] >= counts["variant_b"] >= counts["variant_c"]
        assert counts["variant_c"] >= counts["variant_d"]


def test_feasibility_reads_nothing_after_dev_period(monkeypatch):
    """as_of = geliştirme sonu: datastore'a daha geç bir tarih istenmez."""
    end = pd.Timestamp(st.DEV_PERIOD[1])
    seen = []
    real_metrics, real_macro = ts.fundamental_metrics, ts.load_macro_series
    real_prices, real_policy = ts.load_prices, ts.policy_rate_decisions

    def metrics(symbol, as_of=None):
        seen.append(pd.Timestamp(as_of))
        return real_metrics(symbol, as_of=as_of)

    def prices(symbol, start=None, end=None, rebase_at=None):
        seen.append(pd.Timestamp(end))
        return real_prices(symbol, start=start, end=end, rebase_at=rebase_at)

    def macro(name, as_of=None):
        seen.append(pd.Timestamp(as_of))
        return real_macro(name, as_of)

    def policy(as_of=None):
        seen.append(pd.Timestamp(as_of))
        return real_policy(as_of)

    monkeypatch.setattr(ts, "fundamental_metrics", metrics)
    monkeypatch.setattr(ts, "load_prices", prices)
    monkeypatch.setattr(ts, "load_macro_series", macro)
    monkeypatch.setattr(ts, "policy_rate_decisions", policy)
    ts.feasibility()
    assert seen and max(seen) <= end


@pytest.mark.parametrize("symbol", ["TUPRS", "AKBNK"])
def test_fundamental_ok_is_point_in_time(symbol):
    """t'deki C.6 değeri, as_of=t ile kurulan seriyle aynıdır (sonraki raporlar etkilemez)."""
    statements = load_statements()
    if statements[statements["symbol"] == symbol].empty:
        pytest.skip("KAP verisi yok")
    calendar = trading_calendar()
    as_of = pd.Timestamp(config.ANALYSIS_DATE)
    days = calendar[calendar <= as_of]
    full = ts.fundamental_ok(symbol, days, as_of)
    for cut in ("2024-08-15", "2025-03-03", "2025-06-30"):
        cut_ts = pd.Timestamp(cut)
        part = ts.fundamental_ok(symbol, days[days <= cut_ts], cut_ts)
        assert part.equals(full.loc[:cut_ts])


def test_macro_ok_is_point_in_time():
    calendar = trading_calendar()
    as_of = pd.Timestamp(config.ANALYSIS_DATE)
    days = calendar[calendar <= as_of]
    full = ts.macro_ok(days, as_of, st.DEFAULT_VARIANT_PARAMS)
    for cut in ("2025-03-21", "2025-06-30"):
        cut_ts = pd.Timestamp(cut)
        part = ts.macro_ok(days[days <= cut_ts], cut_ts, st.DEFAULT_VARIANT_PARAMS)
        assert part.equals(full.loc[:cut_ts])


def test_report_ok_rules():
    base = {"period": "2025_2", "quality_flags": "", "template": "industrial"}
    assert ts.report_ok(pd.Series(base | {"ebitda_margin": 0.2, "ebitda_margin_prev_year": 0.1}))
    assert not ts.report_ok(
        pd.Series(base | {"ebitda_margin": 0.2, "ebitda_margin_prev_year": float("nan")})
    )
    flagged = base | {"quality_flags": "ias29_uncertain", "ebitda_margin": 0.2}
    assert not ts.report_ok(pd.Series(flagged | {"ebitda_margin_prev_year": 0.1}))
    bank = {"template": "banks", "quality_flags": "", "net_income_growth_q": -0.1}
    assert not ts.report_ok(pd.Series(bank | {"period": "2025_2", "net_income_growth_ytd": 0.3}))
    assert ts.report_ok(pd.Series(bank | {"period": "2025_4", "net_income_growth_ytd": 0.3}))
