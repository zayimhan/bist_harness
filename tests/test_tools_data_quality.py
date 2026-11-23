"""check_data_quality: sentetik veriyle kurallar ve bütçe, gerçek veriyle Faz 1 raporuyla uyum."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from bist import config
from bist.datastore import clear_cache
from bist.datastore.quality import assess_prices
from bist.tools import call_tool
from bist.tools.core.view import MODEL_VIEW_BUDGET, estimate_tokens
from tests.test_tools_fundamentals import kap  # noqa: F401  (fixture)


def _series(name: str, values: pd.Series) -> None:
    values.rename("value").to_frame().to_parquet(config.MACRO_DIR / f"{name}.parquet")


@pytest.fixture
def data(kap):  # noqa: F811
    """Fiyat + KAP (tests.test_tools_fundamentals.kap) ve makro seriler."""
    days = pd.bdate_range("2023-12-18", config.ANALYSIS_DATE)
    _series("usdtry", pd.Series(np.linspace(30, 48, len(days)), index=days))
    _series("eurtry", pd.Series(np.linspace(33, 56, len(days)), index=days))
    months = pd.date_range("2022-12-01", "2026-08-01", freq="MS")
    cpi = pd.Series(1000 * 1.02 ** np.arange(len(months)), index=months)
    _series("cpi_2003", cpi.loc[:"2025-12-01"])
    _series("cpi_2025", cpi.loc["2025-12-01":] / cpi.loc["2025-12-01"] * 100)
    fed = pd.Series(3.75, index=pd.date_range("2023-12-01", "2026-08-15"))  # 26 gün eski
    _series("fed_upper", fed)
    _series("fed_lower", fed - 0.25)
    (config.REFERENCE_DIR / "policy_rate_decisions.csv").write_text(
        "decision_date,announced_at,rate,change_bp,source_url\n"
        "2023-12-21,2023-12-21 14:00,42.50,250,u\n2026-09-10,2026-09-10 14:00,42.50,0,u\n",
        encoding="utf-8",
    )
    clear_cache()
    return kap


def test_fields_follow_pdf_terms_and_gate(data):
    env = call_tool("check_data_quality", {"group": "G3"})
    result = env["result"]
    assert {"blocks", "stale", "leakage"} <= set(result)
    assert [r["ticker"] for r in result["symbols"]] == ["AAA", "BBB", "CCC", "XU100"]
    assert result["blocks"] == []
    assert result["leakage"]["status"] == "protected"
    stale = result["stale"]["macro"]
    assert stale["fed_upper"]["stale"] is True and stale["usdtry"]["stale"] is False
    assert "MACRO_STALE" in [w["code"] for w in env["warnings"]]
    assert result["stale"]["policy_rate_last_decision"] == "2026-09-10"
    # Fiyat durumu Faz 1 kuralıyla aynı (datastore.quality.assess_prices).
    from bist.datastore import trading_calendar

    expected = assess_prices("AAA", trading_calendar()).status
    assert result["symbols"][0]["status"] == expected
    assert env["gate"] == "PASS_WITH_WARNINGS"


def test_no_visible_report_blocks_and_unreported_period(data):
    visible = call_tool("check_data_quality", {"ticker": "AAA", "as_of": "2024-02-12"})
    assert visible["result"]["symbols"][0]["fundamentals"]["latest_period"] == "2023_4"
    early = call_tool(
        "check_data_quality", {"ticker": "AAA", "as_of": "2024-02-09"}
    )  # 18:30 yayın: pazartesi görünür
    assert early["result"]["symbols"][0]["fundamentals"]["status"] == "no_visible_report"
    assert early["gate"] == "ANALYSIS_UNSAFE"
    assert early["result"]["blocks"][0]["ticker"] == "AAA"
    later = call_tool("check_data_quality", {"ticker": "DDD", "as_of": "2025-08-01"})
    assert later["result"]["symbols"][0]["fundamentals"]["not_yet_reported"] == ["2025_2"]


def test_leakage_and_budget(data):
    assert call_tool("check_data_quality", {"group": "G3", "as_of": "2026-09-11"})["gate"] == (
        "HARD_BLOCK"
    )
    view = call_tool("check_data_quality", {"tickers": ["AAA", "BBB", "CCC", "DDD"]}, view="model")
    assert estimate_tokens(view) <= MODEL_VIEW_BUDGET
    assert view["result"]["leakage"] == {
        "status": "protected",
        "as_of_after_analysis_date": "LOOK_AHEAD, HARD_BLOCK",
    }


REAL = config.PROCESSED_DIR / "price_quality_report.csv"


@pytest.mark.skipif(not REAL.exists(), reason="Faz 1 kalite raporu yok")
def test_real_matches_phase1_report():
    """Faz 1 raporundaki durum ve bayraklar araçla aynı (as_of = analiz tarihi)."""
    report = pd.read_csv(REAL, encoding="utf-8-sig").set_index("symbol")
    tickers = ["SASA", "CCOLA", "GUBRF", "MAVI", "THYAO", "EREGL", "BIMAS", "ASELS"]
    env = call_tool("check_data_quality", {"tickers": tickers})
    rows = {r["ticker"]: r for r in env["result"]["symbols"]}
    for symbol, row in rows.items():
        assert row["status"] == report.loc[symbol, "status"], symbol
        assert row["missing_volume_days"] == report.loc[symbol, "missing_volume_days"], symbol
    assert rows["SASA"]["missing_volume_days"] == 135  # Faz 1: hacim güvenilmez
    assert "VOLUME_UNRELIABLE" in [w["code"] for w in env["warnings"]]
    assert (
        "x10" in report.loc["CCOLA", "corrections"]
        or "bedelsiz" in report.loc["CCOLA", "corrections"]
    )
    assert "CORPORATE_ACTION_ADJUSTED" in [w["code"] for w in env["warnings"]]
    assert rows["GUBRF"]["fundamentals"]["ias29"] == "uncertain"
    assert env["result"]["stale"]["reports"] == [
        {"ticker": "GUBRF", "periods": ["2026_2"]},
        {"ticker": "MAVI", "periods": ["2026_2"]},
    ]
    assert estimate_tokens(call_tool("check_data_quality", {"tickers": tickers}, view="model")) <= (
        MODEL_VIEW_BUDGET
    )
