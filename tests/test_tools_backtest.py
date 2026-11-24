from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from bist import config
from bist.analytics import backtest as bt
from bist.analytics import relative as rel
from bist.datastore import LookAheadError, clear_cache
from bist.tools import backtest as tool
from bist.tools import call_tool, run_backtest, to_json

DAYS = pd.bdate_range(config.DATA_START, config.ANALYSIS_DATE, name="date")
SYMBOLS = ["AAA", "BBB", "CCC", "PPP", "QQQ", "XU100", "XBANK"]


def _frame(seed):
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(0.0005, 0.02, len(DAYS))))
    open_ = close * (1 + rng.normal(0, 0.005, len(DAYS)))
    return pd.DataFrame(
        {
            "open": open_,
            "high": np.maximum(open_, close) * 1.01,
            "low": np.minimum(open_, close) * 0.99,
            "close": close,
            "adj_close": close,
            "volume": rng.uniform(5e5, 2e6, len(DAYS)),
        },
        index=DAYS,
    )


def _rates(directory, rate):
    (directory / "policy_rate_decisions.csv").write_text(
        "decision_date,announced_at,rate,change_bp,source_url\n"
        f"2023-12-21,2023-12-21 14:00,{rate},0,test\n",
        encoding="utf-8",
    )


@pytest.fixture
def market(price_dir, monkeypatch):
    monkeypatch.setattr(config, "UNIVERSE", {s: "" for s in ["AAA", "BBB", "CCC"]})
    monkeypatch.setattr(config, "PEER_ONLY", {"PPP": "", "QQQ": ""})
    monkeypatch.setattr(config, "INDICES", {"XU100": "XU100.IS", "XBANK": "XBANK.IS"})
    monkeypatch.setattr(
        config, "PEER_GROUPS", {"G3": ["AAA", "BBB", "CCC"], "BANKS": ["AAA", "PPP"]}
    )
    monkeypatch.setattr(config, "GROUP_BENCHMARKS", {"BANKS": "XBANK"})
    for i, symbol in enumerate(SYMBOLS):
        _frame(i).to_parquet(price_dir / f"{symbol}.parquet")
    _rates(config.REFERENCE_DIR, 10.0)
    clear_cache()
    return price_dir


def _manual_signals(threshold=0.05, window=20, start="2024-06-01"):
    frames = {s: pd.read_parquet(config.PRICE_DIR / f"{s}.parquet") for s in ["AAA", "BBB", "CCC"]}
    aligned = rel.aligned_closes({s: f["adj_close"] for s, f in frames.items()}, DAYS)
    lags = rel.lag_vs_others(rel.window_returns(aligned, window))
    return bt.zone_entries(lags <= -threshold).loc[start:].to_numpy().sum()


def test_catch_up_signals_study_and_portfolio(market):
    env = run_backtest("sector_catch_up", "2024-06-01", group="G3", horizons=[5, 10, 20])
    result = env["result"]
    study = result["signal_study"]
    assert study["n_signals"] == _manual_signals()
    assert set(study["horizons"]) == {"5", "10", "20"}
    cell = study["horizons"]["10"]
    assert cell["n"] + cell["n_incomplete"] == study["n_signals"]
    assert 0 <= cell["base_hit_rate_pct"] <= 100 and cell["p_value"] is not None
    assert len(study["false_positives"]) == min(10, cell["n"])
    portfolio = result["portfolio"]
    assert portfolio["n_sleeves"] == 3 and portfolio["hold_days"] == 10
    assert portfolio["cost_per_side_pct"] == pytest.approx((config.TRANSACTION_COST + 0.0005) * 100)
    assert set(portfolio["benchmarks"]) == {"buy_and_hold", "XU100", "money_market"}
    assert 0 <= portfolio["exposure_pct"] <= 100
    assert env["params"]["strategy_params"] == {
        "window": 20,
        "threshold_pp": 5.0,
        "require_sector_strong": False,
        "technical_confirm": None,
    }
    assert to_json(env) == to_json(
        run_backtest("sector_catch_up", "2024-06-01", group="G3", horizons=[5, 10, 20])
    )


def test_filters_only_remove_signals(market):
    base = run_backtest("sector_catch_up", "2024-06-01", group="G3")["result"]
    strong = run_backtest(
        "sector_catch_up", "2024-06-01", group="G3", strategy_params={"require_sector_strong": True}
    )["result"]
    kama = run_backtest(
        "sector_catch_up",
        "2024-06-01",
        group="G3",
        strategy_params={"technical_confirm": "close_above_kama"},
    )["result"]
    assert strong["signal_study"]["n_signals"] <= base["signal_study"]["n_signals"]
    assert kama["signal_study"]["n_signals"] <= base["signal_study"]["n_signals"]


def test_peer_only_members_get_no_signals_and_sector_index_benchmark(market):
    env = run_backtest(
        "sector_catch_up", "2024-06-01", group="BANKS", strategy_params={"threshold_pp": 1}
    )
    result = env["result"]
    assert result["universe_tickers"] == ["AAA"] and result["peer_only_tickers"] == ["PPP"]
    assert set(result["signal_study"]["signals_by_ticker"]) <= {"AAA"}
    assert "XBANK" in result["portfolio"]["benchmarks"]
    assert "PEER_GROUP_SMALL" in [w["code"] for w in env["warnings"]]


def test_reversal_strategy_and_short_events(market):
    env = run_backtest(
        "reversal_event", "2024-06-01", group="G3", strategy_params={"event_type": "kama_cross_up"}
    )
    assert env["result"]["signal_study"]["measure"] == "directional_absolute"
    assert env["result"]["portfolio"] is not None
    down = run_backtest(
        "reversal_event",
        "2024-06-01",
        group="G3",
        strategy_params={"event_type": "kama_cross_down"},
    )
    assert down["result"]["portfolio"] is None
    assert "NOT_APPLICABLE_SHORT" in [w["code"] for w in down["warnings"]]


def test_split_date_sections(market):
    env = run_backtest("sector_catch_up", "2024-06-01", group="G3", split_date="2025-06-01")
    split = env["result"]["split"]
    total = env["result"]["signal_study"]["n_signals"]
    assert (
        split["in_sample"]["signal_study"]["n_signals"]
        + split["out_of_sample"]["signal_study"]["n_signals"]
    ) == total
    assert split["in_sample"]["portfolio"]["period"]["end"] < "2025-06-01"
    assert split["out_of_sample"]["portfolio"]["period"]["start"] >= "2025-06-01"


def test_below_money_market_warning(market):
    _rates(config.REFERENCE_DIR, 500.0)
    clear_cache()
    env = run_backtest("sector_catch_up", "2024-06-01", group="G3")
    assert "BELOW_MONEY_MARKET" in [w["code"] for w in env["warnings"]]


def test_few_signals_high_return_rule():
    section = {
        "signal_study": {"horizons": {"10": {"n": 5, "n_incomplete": 0, "n_overlapping": 0}}},
        "portfolio": {
            "_raw": {
                "n_complete": 5,
                "n_incomplete": 0,
                "strategy": {"annual": 0.9, "cumulative": 2.0},
                "benchmarks": {"XU100": {"annual": 0.3}, "money_market": {"cumulative": 0.5}},
            }
        },
    }
    codes = [w["code"] for w in tool.section_warnings(section, 10, ["A", "B", "C"])]
    assert codes == ["LOW_SAMPLE", "FEW_SIGNALS_HIGH_RETURN"]


def test_validation_errors(market):
    cases = [
        {"strategy": "sector_catch_up", "start": "2025-01-01"},  # evren yok
        {"strategy": "sector_catch_up", "start": "2025-01-01", "group": "G3", "ticker": "AAA"},
        {
            "strategy": "sector_catch_up",
            "start": "2025-01-01",
            "group": "G3",
            "strategy_params": {"event_type": "bb_lower_touch"},
        },
        {"strategy": "momentum", "start": "2025-01-01", "group": "G3"},
        {"strategy": "sector_catch_up", "start": "2025-01-01", "group": "G3", "slippage": 0.5},
    ]
    for args in cases:
        env = call_tool("run_backtest", args)
        assert env["gate"] == "ANALYSIS_UNSAFE", args
        assert env["warnings"][0]["code"] == "INVALID_PARAMS", args
    env = call_tool(
        "run_backtest",
        {"strategy": "sector_catch_up", "start": "2025-01-01", "tickers": ["PPP", "QQQ"]},
    )
    assert env["warnings"][0]["code"] == "NO_UNIVERSE_MEMBER"
    env = call_tool(  # varyant kuralları sabit: strategy_params verilmez
        "run_backtest",
        {"strategy": "variant_a", "start": "2025-01-01", "group": "G3", "strategy_params": {}},
    )
    assert env["warnings"][0]["code"] == "INVALID_PARAMS"


def test_look_ahead(market):
    as_of = "2026-03-31"
    before = to_json(run_backtest("sector_catch_up", "2024-06-01", group="G3", as_of=as_of))
    for symbol in ["AAA", "BBB", "XU100"]:
        frame = pd.read_parquet(market / f"{symbol}.parquet")
        frame.loc[frame.index > as_of, ["open", "high", "low", "close", "adj_close"]] *= 2
        frame.to_parquet(market / f"{symbol}.parquet")
    clear_cache()
    after = to_json(run_backtest("sector_catch_up", "2024-06-01", group="G3", as_of=as_of))
    assert before == after
    with pytest.raises(LookAheadError):
        run_backtest("sector_catch_up", "2024-06-01", group="G3", as_of="2026-09-11")


def test_holm_family_and_money_market_first(market):
    """Test edilen ufuklar ailesinde Holm p ve significant; BELOW_MONEY_MARKET en başta."""
    from bist.analytics.calendar_patterns import holm
    from bist.tools import call_tool

    args = {
        "strategy": "sector_catch_up",
        "start": "2024-01-01",
        "group": "G3",
        "horizons": [5, 10, 20],
    }
    env = call_tool("run_backtest", args)
    study = env["result"]["signal_study"]
    assert study["holm_family"] == [5, 10, 20]
    cells = study["horizons"]
    raw = [cells[h]["p_value"] for h in ("5", "10", "20")]
    if all(p is not None for p in raw):
        expected = holm(raw)
        for h, value in zip(("5", "10", "20"), expected, strict=True):
            assert cells[h]["p_holm"] == pytest.approx(value, abs=2e-4)
            assert cells[h]["significant"] == (cells[h]["p_holm"] < 0.05)
    codes = [w["code"] for w in env["warnings"]]
    if "BELOW_MONEY_MARKET" in codes:
        assert codes[0] == "BELOW_MONEY_MARKET"
    view = call_tool("run_backtest", args, view="model")["result"]
    assert "below_money_market" in view
    assert {"significant", "p_holm", "p_value"} <= set(view["signal_study"]["horizons"]["5"])


def test_walk_forward_folds_from_the_end(market):
    """En yeni dilim as_of'ta biter ve tam uzunluktadır; kısa dilim en eskide; ayrı Holm ailesi."""
    from bist.analytics import backtest as bt
    from bist.analytics.calendar_patterns import holm
    from bist.tools import call_tool

    args = {"strategy": "sector_catch_up", "start": "2024-01-01", "group": "G3", "hold": 10}
    env = call_tool("run_backtest", args)
    walk = env["result"]["walk_forward"]
    folds = walk["folds"]
    calendar = DAYS
    last = calendar[(calendar >= folds[-1]["start"]) & (calendar <= folds[-1]["end"])]
    assert folds[-1]["end"] == config.ANALYSIS_DATE and len(last) == bt.WALK_FORWARD_DAYS
    assert not folds[-1]["partial"] and folds[0]["partial"] is (len(calendar) % 126 != 0)
    assert [f["start"] for f in folds] == sorted(f["start"] for f in folds)  # kronolojik
    assert walk["summary"]["n_folds"] == len(folds) and walk["horizon"] == 10
    raw = [f["p_value"] for f in folds]
    for fold, adjusted in zip(folds, holm(raw), strict=True):
        assert fold["p_holm"] == (None if adjusted is None else round(adjusted, 4))
    hold = env["result"]["signal_study"]["horizons"]["10"]
    assert hold["false_positive_rate_pct"] == pytest.approx(100 - hold["hit_rate_pct"], abs=0.02)
    view = call_tool("run_backtest", args, view="model")["result"]
    assert [f["start"] for f in view["walk_forward"]["folds"]] == [f["start"] for f in folds]
    assert set(view["signal_study"]["at_hold"]) <= {
        "median_closed_share",
        "false_positive_rate_pct",
    }
    split = call_tool("run_backtest", args | {"split_date": "2025-06-01"}, view="model")["result"]
    assert "folds" not in split["walk_forward"]  # split varken yalnız özet (bütçe)


def test_walk_forward_short_window(market):
    from bist.tools import call_tool

    env = call_tool(
        "run_backtest",
        {"strategy": "sector_catch_up", "start": "2026-01-01", "group": "G3"},
    )
    assert env["result"]["walk_forward"] is None
    assert "WALK_FORWARD_SHORT" in [w["code"] for w in env["warnings"]]


REAL_BANKS = [config.PRICE_DIR / f"{s}.parquet" for s in ["AKBNK", "GARAN", "XBANK", "XU100"]]


@pytest.mark.skipif(not all(p.exists() for p in REAL_BANKS), reason="gerçek veri yok")
def test_real_view_budget_all_groups_with_split():
    """En ağır senaryo: split + 5 ufuk, on grup (BANKA sektör endeksiyle en büyüğü)."""
    from bist.tools import call_tool
    from bist.tools.core.view import MODEL_VIEW_BUDGET, estimate_tokens

    args = {
        "strategy": "sector_catch_up",
        "start": "2024-01-01",
        "horizons": [1, 3, 5, 10, 20],
        "split_date": "2025-06-01",
    }
    sizes = {
        g: estimate_tokens(call_tool("run_backtest", args | {"group": g}, view="model"))
        for g in config.PEER_GROUPS
    }
    assert max(sizes.values()) <= MODEL_VIEW_BUDGET, sizes
