from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from bist import config
from bist.analytics import relative as rel
from bist.datastore import LookAheadError, clear_cache
from bist.tools import call_tool, rank_sector_relative_strength, to_json

DAYS = pd.bdate_range(config.DATA_START, config.ANALYSIS_DATE, name="date")
GROWTH = {
    "AAA": 0.002,
    "BBB": 0.001,
    "CCC": -0.001,
    "DDD": 0.0005,
    "PPP": -0.003,
    "TIE": 0.001,
    "XU100": 0.0008,
    "XBANK": 0.0015,
}


def _frame(growth, seed):
    rng = np.random.default_rng(seed)
    close = 100 * np.cumprod(np.full(len(DAYS), 1 + growth) * (1 + rng.normal(0, 0.003, len(DAYS))))
    close[-25:] = close[-26] * (1 + growth) ** np.arange(1, 26)  # son 25 gün sabit büyüme
    return pd.DataFrame(
        {
            "open": close,
            "high": close,
            "low": close,
            "close": close,
            "adj_close": close,
            "volume": 1e6,
        },
        index=DAYS,
    )


@pytest.fixture
def group(price_dir, monkeypatch):
    monkeypatch.setattr(config, "UNIVERSE", {s: "" for s in ["AAA", "BBB", "CCC", "DDD", "TIE"]})
    monkeypatch.setattr(config, "PEER_ONLY", {"PPP": "Banking"})
    monkeypatch.setattr(config, "INDICES", {"XU100": "XU100.IS", "XBANK": "XBANK.IS"})
    monkeypatch.setattr(
        config,
        "PEER_GROUPS",
        {"G3": ["AAA", "BBB", "CCC"], "BANKS": ["DDD", "PPP"], "PAIR": ["TIE", "BBB"]},
    )
    monkeypatch.setattr(config, "GROUP_BENCHMARKS", {"BANKS": "XBANK"})
    for i, (symbol, growth) in enumerate(GROWTH.items()):
        frame = _frame(growth, i)
        if symbol == "TIE":
            frame = _frame(GROWTH["BBB"], list(GROWTH).index("BBB"))  # BBB ile aynı seri
        frame.to_parquet(price_dir / f"{symbol}.parquet")
    clear_cache()
    return price_dir


def test_lag_rank_and_benchmark(group):
    env = rank_sector_relative_strength(group="G3", window=20)
    result = env["result"]
    ret = {t: (1 + GROWTH[t]) ** 20 - 1 for t in ["AAA", "BBB", "CCC"]}
    rows = {r["ticker"]: r for r in result["members"]}
    assert [r["ticker"] for r in result["members"]] == ["AAA", "BBB", "CCC"]
    assert rows["AAA"]["returns_pct"]["20"] == round(ret["AAA"] * 100, 2)
    # kendini dışlama: AAA'nın lag'i diğer ikisinin medyanına göre
    expected = ret["AAA"] - np.median([ret["BBB"], ret["CCC"]])
    assert rows["AAA"]["lags_pp"]["20"] == round(expected * 100, 2)
    assert result["group_median_pct"]["20"] == round(ret["BBB"] * 100, 2)
    assert result["sector_benchmark"]["symbol"] == "XU100"
    assert result["sector_return"]["source"] == "group_median"  # sektör endeksi yok
    bench = (1 + GROWTH["XU100"]) ** 20 - 1
    assert result["market"]["returns_pct"]["20"] == round(bench * 100, 2)
    assert result["sector_vs_market_pp"]["20"] == round((ret["BBB"] - bench) * 100, 2)
    assert result["sector_strong"] is True
    assert result["leader"]["ticker"] == "AAA" and result["laggard"]["ticker"] == "CCC"
    assert result["gap_pp"] == round((ret["AAA"] - ret["CCC"]) * 100, 2)
    assert env["params"]["windows"] == [5, 10, 20, 60]
    assert env["gate"] == "PASS_WITH_WARNINGS"  # yalnız getiri esası uyarısı
    assert [w["code"] for w in env["warnings"]] == ["RETURN_BASIS_MISMATCH"]


def test_percentile_matches_analytics(group):
    env = rank_sector_relative_strength(group="G3", window=20)
    closes = {
        s: pd.read_parquet(group / f"{s}.parquet")["adj_close"] for s in ["AAA", "BBB", "CCC"]
    }
    aligned = rel.aligned_closes(closes, DAYS)
    lags = rel.lag_vs_others(rel.window_returns(aligned, 20))
    position = rel.history_position(lags["CCC"], lags["CCC"].iloc[-1])
    laggard = env["result"]["laggard"]
    assert laggard["lag_percentile_pct"] == round(position["percentile"] * 100, 2)
    assert laggard["lag_zscore"] == round(position["zscore"], 4)
    assert laggard["history_n"] == position["n"]


def test_ties_are_broken_alphabetically_and_small_group_warns(group):
    env = rank_sector_relative_strength(group="PAIR")
    assert [r["ticker"] for r in env["result"]["members"]] == ["BBB", "TIE"]
    assert env["result"]["laggard"]["ticker"] == "BBB"
    assert [w["code"] for w in env["warnings"]] == ["RETURN_BASIS_MISMATCH", "PEER_GROUP_SMALL"]


def test_peer_only_member_and_group_benchmark(group):
    env = rank_sector_relative_strength(ticker="DDD")
    result = env["result"]
    assert result["group"] == "BANKS" and result["mode"] == "ticker"
    assert result["sector_benchmark"]["symbol"] == "XBANK"
    # sektör endeksi var: sektör getirisi XBANK, piyasa XU100
    assert result["sector_return"] == {
        "source": "sector_index",
        "symbol": "XBANK",
        "returns_pct": result["sector_benchmark"]["returns_pct"],
    }
    sector_vs_market = (1 + GROWTH["XBANK"]) ** 20 - (1 + GROWTH["XU100"]) ** 20
    assert result["sector_vs_market_pp"]["20"] == round(sector_vs_market * 100, 2)
    assert result["sector_strong"] is True
    assert result["laggard"]["ticker"] == "PPP" and result["laggard"]["peer_only"]
    codes = {w["code"]: w["message_tr"] for w in env["warnings"]}
    assert "En geride kalan (PPP) bir sepet hissesidir" in codes["PEER_ONLY_IN_GROUP"]


def test_custom_list_benchmark_rule(group):
    same = rank_sector_relative_strength(tickers=["DDD", "PPP"])["result"]["sector_benchmark"]
    assert same["symbol"] == "XBANK" and "BANKS grubunda" in same["rule"]
    mixed = rank_sector_relative_strength(tickers=["AAA", "DDD"])["result"]["sector_benchmark"]
    assert mixed["symbol"] == "XU100" and "aynı grupta değil" in mixed["rule"]


def test_missing_day_is_reported_and_previous_close_used(group):
    frame = pd.read_parquet(group / "BBB.parquet")
    frame.drop(frame.index[-3]).to_parquet(group / "BBB.parquet")
    clear_cache()
    env = rank_sector_relative_strength(group="G3", window=2)
    assert "MISSING_DAYS" in [w["code"] for w in env["warnings"]]
    bbb = next(r for r in env["result"]["members"] if r["ticker"] == "BBB")
    assert bbb["returns_pct"]["2"] == round(
        (frame["close"].iloc[-1] / frame["close"].iloc[-4] - 1) * 100, 2
    )


def test_parameter_errors(group):
    for args in (
        {},
        {"group": "G3", "ticker": "AAA"},
        {"group": "XYZ"},
        {"tickers": ["AAA"]},
        {"group": "G3", "window": 0},
    ):
        env = call_tool("rank_sector_relative_strength", args)
        assert env["gate"] == "ANALYSIS_UNSAFE"
        assert env["warnings"][0]["code"] == "INVALID_PARAMS"
    env = call_tool("rank_sector_relative_strength", {"tickers": ["AAA", "ZZZ"]})
    assert env["warnings"][0]["code"] == "UNKNOWN_SYMBOL"


def test_exclusive_error_gives_concrete_fix(group):
    args = {"group": "G3", "tickers": ["AAA", "BBB"]}
    env = call_tool("rank_sector_relative_strength", args, view="model")
    message = env["warnings"][0]["message_tr"]
    assert "yalnız group='G3' kullan, tickers çıkar" in message
    assert "özel hisse listesi ise yalnız tickers=['AAA', 'BBB'] kullan, group çıkar" in message
    assert "Value error" not in message
    empty = call_tool("rank_sector_relative_strength", {})["warnings"][0]["message_tr"]
    assert "Grup sorusu ise group" in empty and "G3" in empty


def test_no_peer_group(group, monkeypatch):
    monkeypatch.setattr(config, "UNIVERSE", {**config.UNIVERSE, "SOLO": ""})
    group_dir = group
    _frame(0.001, 99).to_parquet(group_dir / "SOLO.parquet")
    clear_cache()
    env = call_tool("rank_sector_relative_strength", {"ticker": "SOLO"})
    assert env["warnings"][0]["code"] == "NO_PEER_GROUP"
    assert "get_stock_history" in env["warnings"][0]["message_tr"]


def test_look_ahead(group):
    as_of = "2026-06-30"
    before = to_json(rank_sector_relative_strength(group="G3", as_of=as_of))
    for symbol in ["AAA", "CCC", "XU100"]:
        frame = pd.read_parquet(group / f"{symbol}.parquet")
        frame.loc[frame.index > as_of, ["open", "high", "low", "close", "adj_close"]] *= 3
        frame.to_parquet(group / f"{symbol}.parquet")
    clear_cache()
    assert to_json(rank_sector_relative_strength(group="G3", as_of=as_of)) == before
    with pytest.raises(LookAheadError):
        rank_sector_relative_strength(group="G3", as_of="2026-09-11")
