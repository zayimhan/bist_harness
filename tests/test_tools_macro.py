"""get_macro_context ve analytics.macro_relation: sentetik makro ve fiyat verisiyle.

Gerçek veriyle altın test (Soru 5): tests/test_tools_macro_real.py.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from bist import config
from bist.analytics import macro_relation as mr
from bist.datastore import clear_cache
from bist.tools import call_tool
from bist.tools.core.view import MODEL_VIEW_BUDGET, estimate_tokens
from bist.tools.macro_context import FX_UP_THRESHOLD

DAYS = pd.bdate_range(config.DATA_START, config.ANALYSIS_DATE, name="date")
STOCKS = ["AAA", "BBB", "CCC"]  # G2 = AAA, BBB; CCC grupsuz


def _series(name: str, values: pd.Series) -> None:
    values.rename("value").to_frame().to_parquet(config.MACRO_DIR / f"{name}.parquet")


@pytest.fixture
def macro(price_dir, monkeypatch):
    monkeypatch.setattr(config, "UNIVERSE", {s: "" for s in STOCKS})
    monkeypatch.setattr(config, "PEER_GROUPS", {"G2": ["AAA", "BBB"]})
    monkeypatch.setattr(config, "GROUP_BENCHMARKS", {})
    rng = np.random.default_rng(7)
    fx_days = DAYS.delete(5)  # BIST açık, kur yok: ileri taşınmalı
    fx = 30 * np.exp(np.cumsum(rng.normal(0.0007, 0.004, len(fx_days))))
    _series("usdtry", pd.Series(fx, index=fx_days))
    _series("eurtry", pd.Series(fx * 1.1, index=fx_days))
    months = pd.date_range("2022-12-01", "2026-08-01", freq="MS")
    cpi = 1000 * np.cumprod(np.full(len(months), 1.02))
    _series("cpi_2003", pd.Series(cpi, index=months).loc[:"2025-12-01"])
    _series("cpi_2025", pd.Series(cpi / cpi[-9] * 100, index=months).loc["2025-12-01":])
    fed_days = pd.date_range("2023-12-01", config.ANALYSIS_DATE)
    upper = np.where(fed_days < pd.Timestamp("2025-12-11"), 4.0, 3.75)
    _series("fed_upper", pd.Series(upper, index=fed_days))
    _series("fed_lower", pd.Series(upper - 0.25, index=fed_days))
    (config.REFERENCE_DIR / "policy_rate_decisions.csv").write_text(
        "decision_date,announced_at,rate,change_bp,source_url\n"
        "2023-12-21,2023-12-21 14:00,42.50,250,u\n"
        "2026-01-22,2026-01-22 14:00,37.00,-550,u\n"
        "2026-09-10,2026-09-10 14:00,37.00,0,u\n"
        "2026-10-22,2026-10-22 14:00,36.00,-100,u\n",
        encoding="utf-8",
    )
    for i, symbol in enumerate([*STOCKS, "XU100"]):
        noise = np.random.default_rng(i).normal(0.0005, 0.02, len(DAYS))
        close = 100 * np.exp(np.cumsum(noise))
        pd.DataFrame(
            {"open": close, "high": close, "low": close, "close": close, "adj_close": close,
             "volume": 1e6},
            index=DAYS,
        ).to_parquet(config.PRICE_DIR / f"{symbol}.parquet")  # fmt: skip
    clear_cache()


def test_context_point_in_time_and_policy_same_day(macro):
    env = call_tool("get_macro_context", {})
    result = env["result"]
    assert result["policy_rate"] == {
        "rate_pct": 37.0,
        "last_decision_date": "2026-09-10",  # 14:00 kararı aynı gün kapanışında bilinir
        "last_change_date": "2026-01-22",
        "last_change_bp": -550,
        "real_rate_pp": round(37.0 - result["cpi"]["annual_pct"], 2),
    }
    assert result["cpi"]["month"] == "2026-08" and result["cpi"]["released"] == "2026-09-03"
    assert result["fed_rate"]["last_change_date"] == "2025-12-11"
    earlier = call_tool("get_macro_context", {"as_of": "2026-09-09"})["result"]
    assert earlier["policy_rate"]["last_decision_date"] == "2026-01-22"
    assert call_tool("get_macro_context", {"as_of": "2026-09-02"})["result"]["cpi"]["month"] == (
        "2026-07"
    )  # Ağustos TÜFE 3 Eylül'de açıklanır
    assert call_tool("get_macro_context", {"as_of": "2026-09-11"})["gate"] == "HARD_BLOCK"


def test_fx_changes_by_hand(macro):
    fx = pd.read_parquet(config.MACRO_DIR / "usdtry.parquet")["value"]
    block = call_tool("get_macro_context", {"series": ["usdtry"]})["result"]["usdtry"]
    assert block["level"] == round(fx.iloc[-1], 4)
    assert block["chg_20d_pct"] == round((fx.iloc[-1] / fx.iloc[-21] - 1) * 100, 2)
    assert block["ytd_pct"] == round((fx.iloc[-1] / fx.loc[:"2025-12-31"].iloc[-1] - 1) * 100, 2)


def test_relation_by_hand_and_view_budget(macro):
    env = call_tool("get_macro_context", {"ticker": "AAA"})
    relation = env["result"]["relation"]
    fx = pd.read_parquet(config.MACRO_DIR / "usdtry.parquet")["value"].reindex(DAYS).ffill()
    closes = {s: pd.read_parquet(config.PRICE_DIR / f"{s}.parquet")["adj_close"] for s in
              ["AAA", "BBB", "XU100"]}  # fmt: skip
    frame = pd.DataFrame({"fx": fx, **closes})
    weekly = frame.groupby(frame.index.to_period("W-FRI")).last().pct_change().iloc[1:]
    assert relation["weeks"] == len(weekly)
    assert relation["correlation"]["stock_lag0"] == round(weekly["fx"].corr(weekly["AAA"]), 4)
    excess = weekly["AAA"] - weekly["XU100"]
    assert relation["correlation"]["excess_vs_xu100_lag1"] == round(
        weekly["fx"].corr(excess.shift(-1)), 4
    )
    up = weekly["fx"] > FX_UP_THRESHOLD
    beat = weekly["AAA"] > weekly["XU100"]
    test = relation["beat_tests"][0]
    assert (test["vs"], test["lag_weeks"]) == ("xu100", 0)
    assert test["n_weeks"] == up.sum() == relation["fx_up_weeks"]
    assert test["beat_rate_pct"] == round(beat[up].mean() * 100, 2)
    assert test["base_rate_pct"] == round(beat.mean() * 100, 2)
    assert [t["vs"] for t in relation["beat_tests"]] == ["xu100", "xu100", "peers", "peers"]
    assert all(t["p_holm"] >= t["p_value"] for t in relation["beat_tests"])
    assert relation["comparison_note"].startswith("Grup benchmark'ı XU100")
    codes = [w["code"] for w in env["warnings"]]
    assert {"CORRELATION_NOT_CAUSATION", "EXPORTER_ASSUMPTION", "PEER_GROUP_SMALL"} <= set(codes)
    view = call_tool("get_macro_context", {"ticker": "AAA"}, view="model")
    assert estimate_tokens(view) <= MODEL_VIEW_BUDGET
    assert "p_value" not in view["result"]["relation"]["beat_tests"][0]
    assert all(";" not in w["message_tr"] for w in env["warnings"])


def test_usd_returns_and_groupless(macro):
    env = call_tool("get_macro_context", {"ticker": "CCC", "series": ["usdtry"]})
    relation = env["result"]["relation"]
    assert "NO_PEER_GROUP" in [w["code"] for w in env["warnings"]]
    assert [t["vs"] for t in relation["beat_tests"]] == ["xu100", "xu100"]
    r = relation["period_returns"]
    assert r["stock_usd_pct"] == pytest.approx(
        ((1 + r["stock_try_pct"] / 100) / (1 + r["usdtry_pct"] / 100) - 1) * 100, abs=0.02
    )


def test_pure_helpers():
    days = pd.bdate_range("2024-01-01", periods=10)
    sparse = pd.Series([1.0, 2.0], index=[days[2], days[6]])
    aligned = mr.align_forward(sparse, days)
    assert aligned.iloc[:2].isna().all()  # geriye dolum yok
    assert list(aligned.iloc[2:7]) == [1.0, 1.0, 1.0, 1.0, 2.0]
    fx = pd.Series([0.01, 0.0, 0.02, 0.0], index=days[:4])
    outcome = pd.Series([True, False, False, True], index=days[:4])
    same = mr.threshold_test(fx, outcome, 0.005)
    assert (same["n"], same["successes"], same["base_rate"]) == (2, 1, 0.5)
    lagged = mr.threshold_test(fx, outcome, 0.005, lag=1)  # w'deki kur, w+1'deki sonuç
    assert (lagged["n"], lagged["successes"]) == (2, 1)
    assert mr.beta(pd.Series([2.0, 4.0, 6.0]), pd.Series([1.0, 2.0, 3.0])) == pytest.approx(2.0)


def test_sector_index_adds_sector_tests(macro, monkeypatch):
    monkeypatch.setattr(config, "INDICES", {"XU100": "XU100.IS", "XSEC": "XSEC.IS"})
    monkeypatch.setattr(config, "GROUP_BENCHMARKS", {"G2": "XSEC"})
    pd.read_parquet(config.PRICE_DIR / "BBB.parquet").to_parquet(config.PRICE_DIR / "XSEC.parquet")
    clear_cache()
    relation = call_tool("get_macro_context", {"ticker": "AAA"})["result"]["relation"]
    assert [t["vs"] for t in relation["beat_tests"]] == [
        "xu100", "xu100", "sector", "sector", "peers", "peers"
    ]  # fmt: skip
    assert relation["comparison_note"] is None
