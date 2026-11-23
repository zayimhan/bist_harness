"""find_support_resistance ve analytics.levels: tanımlar, point-in-time fiyat esası, bütçe."""

from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd
import pytest

from bist import config
from bist.analytics import indicators as ind
from bist.analytics import levels as lv
from bist.datastore import clear_cache, load_prices, prices
from bist.tools import call_tool
from bist.tools.core.view import MODEL_VIEW_BUDGET, estimate_tokens

DAYS = pd.bdate_range(config.DATA_START, config.ANALYSIS_DATE, name="date")
AS_OF = "2025-06-30"
DIVIDEND = pd.Timestamp("2025-09-01")  # as_of'tan sonra: geçmiş adj_close'u x0,95 ölçekler


@pytest.fixture
def stock(price_dir, monkeypatch):
    """Dalgalı sentetik hisse; as_of'tan sonra temettü (adj_close öncesi 0,95 x close)."""
    monkeypatch.setattr(config, "UNIVERSE", {"AAA": ""})
    t = np.arange(len(DAYS))
    close = (
        100
        + 8 * np.sin(t / 9)
        + 3 * np.sin(t / 2.3)
        + np.random.default_rng(1).normal(0, 0.6, len(t))
    )
    factor = np.where(DAYS < DIVIDEND, 0.95, 1.0)
    pd.DataFrame(
        {"open": close, "high": close + 1.0, "low": close - 1.0, "close": close,
         "adj_close": close * factor, "volume": 1e6},
        index=DAYS,
    ).to_parquet(config.PRICE_DIR / "AAA.parquet")  # fmt: skip
    clear_cache()


def test_pivot_right_window_is_cut_at_series_end():
    days = pd.bdate_range("2024-01-01", periods=30)
    low = pd.Series(np.full(30, 10.0), index=days)
    low.iloc[12] = 8.0  # onaylı dip (sağda 5 gün var)
    low.iloc[27] = 7.0  # son 5 gün içinde: henüz pivot değil
    ohlc = pd.DataFrame({"high": low + 1, "low": low, "close": low + 0.5})
    found = lv.pivots(ohlc)
    lows = found[found["kind"] == "low"]
    assert days[12] in set(lows["date"]) and days[27] not in set(lows["date"])
    # Gelecek eklenince bile geçmiş pivotlar değişmez (yalnız yenileri onaylanır).
    assert set(lv.pivots(ohlc.iloc[:20])["date"]) <= set(found["date"])


def test_cluster_joins_by_mean_not_chain():
    points = pd.DataFrame(
        {"date": pd.bdate_range("2024-01-01", periods=4), "price": [10.0, 10.4, 10.8, 11.2],
         "kind": "low", "direction": 1}
    )  # fmt: skip
    groups = lv.cluster(points, tolerance=0.5)
    assert [list(g["price"]) for g in groups] == [[10.0, 10.4], [10.8, 11.2]]


def test_strength_is_signed():
    days = pd.bdate_range("2024-01-01", periods=12)
    close = pd.Series([10, 10, 10, 10, 10, 10, 11, 11, 11, 11, 11, 11.0], index=days)
    touches = pd.DataFrame({"date": [days[5], days[5]], "direction": [1, -1]})
    atr_pct = pd.Series(0.01, index=days)
    strength = lv.touch_strength(close, touches, atr_pct)
    assert list(strength.round(4)) == [0.1, -0.1]  # destekte +, dirençte - (yükseliş)


def test_levels_use_close_at_as_of_and_ignore_later_dividend(stock):
    env = call_tool("find_support_resistance", {"ticker": "AAA", "as_of": AS_OF, "window": "2y"})
    result = env["result"]
    raw = pd.read_parquet(config.PRICE_DIR / "AAA.parquet").loc[:AS_OF]
    assert result["close"] == round(raw["close"].iloc[-1], 2)  # as_of günkü gerçek kapanış
    # Temettü öncesi seri as_of'ta bazlanınca ham OHLC ile aynıdır: seviyeler ham seriden.
    ohlc = raw[["open", "high", "low", "close"]]
    atr = ind.atr(ohlc)
    expected = lv.levels(ohlc.iloc[-504:], 0.5 * atr.iloc[-1], atr / ohlc["close"])
    assert [r["level"] for r in result["all_levels"]] == [round(x["level"], 2) for x in expected]
    assert result["atr"] == round(atr.iloc[-1], 2)
    # Bazlama olmasaydı (adj_close analiz tarihinde bazlı) seviyeler x0,95 kayardı.
    naive = load_prices("AAA", end=AS_OF)
    assert naive["adj_close"].iloc[-1] == pytest.approx(0.95 * raw["close"].iloc[-1])
    supports = result["supports"]
    assert all(r["level"] < result["close"] for r in supports)
    assert all(r["distance_pct"] < 0 for r in supports)


def test_rows_after_as_of_do_not_change_levels(stock, monkeypatch):
    args = {"ticker": "AAA", "as_of": AS_OF, "window": "1y"}
    full = call_tool("find_support_resistance", args)
    raw = prices._read_raw("AAA")
    monkeypatch.setattr(prices, "_read_raw", lru_cache(maxsize=64)(lambda s: raw.loc[:AS_OF]))
    clear_cache()
    assert call_tool("find_support_resistance", args)["result"] == full["result"]


def test_view_budget_and_low_sample(stock):
    view = call_tool("find_support_resistance", {"ticker": "AAA", "window": "2y"}, view="model")
    assert estimate_tokens(view) <= MODEL_VIEW_BUDGET
    assert "touch_dates" not in view["result"]["supports"][0]
    env = call_tool("find_support_resistance", {"ticker": "AAA", "window": "6m"})
    shown = env["result"]["supports"] + env["result"]["resistances"]
    if any(r["strength_n"] < 3 for r in shown):
        assert "LOW_SAMPLE" in [w["code"] for w in env["warnings"]]


TUPRS = config.PRICE_DIR / "TUPRS.parquet"


@pytest.mark.skipif(not TUPRS.exists(), reason="gerçek fiyat verisi yok")
def test_real_tuprs_dividend_after_as_of(monkeypatch):
    """TUPRS 16.03.2026'da 10,38 TL temettü: as_of=13.03.2026 seviyeleri, sonraki veri silinmiş
    haliyle aynı olmalı ve as_of kapanışıyla tutarlı olmalı."""
    as_of = "2026-03-13"
    args = {"ticker": "TUPRS", "as_of": as_of}
    full = call_tool("find_support_resistance", args)["result"]
    raw = prices._read_raw("TUPRS")
    assert full["close"] == round(raw.loc[as_of, "close"], 2)
    monkeypatch.setattr(prices, "_read_raw", lru_cache(maxsize=64)(lambda s: raw.loc[:as_of]))
    clear_cache()
    assert call_tool("find_support_resistance", args)["result"] == full
    monkeypatch.undo()
    clear_cache()
    naive = load_prices("TUPRS", end=as_of)  # analiz tarihinde bazlı: temettüler geçmişi ölçekler
    assert naive["adj_close"].iloc[-1] < 0.97 * raw.loc[as_of, "close"]
