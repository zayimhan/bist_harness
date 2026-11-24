"""Temel veri araçları, gerçek KAP ve fiyat verisiyle (veri yoksa atlanır).

Altın test: PDF Soru 4 (TUPRS). Beklenen çıktı LLM'siz üretilir ve tests/golden/ altında
saklanır; elle doğrulanan değerler ayrıca açıkça denetlenir (docs/fundamental_change.md).
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import pandas as pd
import pytest

from bist import config
from bist.datastore import fundamentals
from bist.tools import call_tool

GOLDEN = Path(__file__).parent / "golden" / "q4_tuprs.json"
NEEDED = [
    config.KAP_DIR / fundamentals.STATEMENTS_FILE,
    *(config.PRICE_DIR / f"{s}.parquet" for s in ["TUPRS", "PETKM", "SASA", "GUBRF", "XU100"]),
]
pytestmark = pytest.mark.skipif(
    not all(p.exists() for p in NEEDED), reason="gerçek KAP/fiyat verisi yok"
)
Q4_CALLS = {
    "get_fundamental_metrics": {"ticker": "TUPRS", "start": "2024-01-01", "end": "2026-09-10"},
    "calculate_fundamental_change": {
        "ticker": "TUPRS",
        "start": "2024-01-01",
        "end": "2026-09-10",
    },
}


def _q4_views() -> dict:
    return {name: call_tool(name, args, view="model") for name, args in Q4_CALLS.items()}


def test_q4_golden_output():
    """Soru 4'ün LLM'siz beklenen çıktısı (model görünümü) değişmedi."""
    expected = json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert _q4_views() == expected


def test_q4_latest_completion_visible():
    """Q4: en son açıklama (2Ç26, 05.08.2026) için 20 günlük ufuk 01.09.2026'da bitti, tamam."""
    view = call_tool("calculate_fundamental_change", Q4_CALLS["calculate_fundamental_change"],
                     view="model")  # fmt: skip
    assert view["result"]["latest_completion"] == {
        "period": "2026_2",
        "announced": "2026-08-05",
        "h5_end_date": "2026-08-11",
        "h20_end_date": "2026-09-01",
        "complete": True,
    }


def test_q4_hand_verified_values():
    """KAP ham dosyalarından ve fiyat dosyasından elle hesaplanan değerler.

    TUPRS_1554106_2025_4.xls (1.000 TL): esas faaliyet kârı 41.646.897, amortisman
    14.625.862, hasılat 830.356.131 -> FAVÖK marjı %6,7769; önceki yıl sütunu
    (46.741.489 + 12.586.719) / 1.060.729.904 = %5,5931. Net borç: 8.957.100 + 12.863.610
    + 28.428.775 - 107.237.211 = -56.987.726 bin TL.
    TUPRS_1643116_2026_2.xls: (59.025.244 + 8.872.312) / 662.788.010 = %10,2442; net borç
    17.579.248 + 14.178.331 + 36.443.100 - 195.840.940 = -127.640.261 bin TL.
    Fiyat: TUPRS adj_close 2026-08-04 285,14 -> 2026-09-01 395,66 (+%38,76);
    XU100 13.687,90 -> 14.229,00 (+%3,95).
    """
    metrics = {
        p["period"]: p
        for p in call_tool("get_fundamental_metrics", {"ticker": "TUPRS"})["result"]["periods"]
    }
    assert metrics["2025_4"]["ebitda_margin_pct"] == 6.78
    assert metrics["2025_4"]["ebitda_margin_prev_year_pct"] == 5.59
    assert metrics["2025_4"]["net_debt_bn_try"] == -56.99
    assert metrics["2026_2"]["ebitda_margin_pct"] == 10.24
    assert metrics["2026_2"]["net_debt_bn_try"] == -127.64
    assert metrics["2026_2"]["announced"] == "2026-08-05"  # KAP 2026-08-04 18:24 -> ertesi gün

    events = {
        e["period"]: e
        for e in call_tool("calculate_fundamental_change", {"ticker": "TUPRS"})["result"]["events"]
    }
    h20 = events["2026_2"]["horizons"]["20"]
    assert h20["complete"] is True and h20["end_date"] == "2026-09-01"  # 20. gün, as_of'tan önce
    assert h20["return_pct"] == 38.76 and h20["market_pct"] == 3.95 and h20["xu100_pp"] == 34.81
    assert events["2025_4"]["improvement"]["change_pp"] == 1.18


def test_q4_no_end_clipped_and_period_rules():
    env = call_tool("calculate_fundamental_change", Q4_CALLS["calculate_fundamental_change"])
    codes = [w["code"] for w in env["warnings"]]
    assert "END_CLIPPED" not in codes and env["incomplete"]["count"] == 0
    assert [e["period"] for e in env["result"]["events"]] == [
        "2023_4", "2024_1", "2024_2", "2024_3", "2024_4", "2025_1",
        "2025_2", "2025_3", "2025_4", "2026_1", "2026_2",
    ]  # fmt: skip
    assert env["result"]["peers"] == ["PETKM", "SASA", "GUBRF"]  # TUPRS hariç
    assert env["result"]["comparison_note"].startswith("Grup benchmark'ı XU100")
    assert "LOW_SAMPLE" in codes


def test_end_clipped_bimas_2q26():
    """BIMAS 2Ç26: available_from 2026-08-18; as_of'a kadar 18 işlem günü -> h=20 yok."""
    env = call_tool("calculate_fundamental_change", {"ticker": "BIMAS"})
    last = env["result"]["events"][-1]
    assert last["period"] == "2026_2" and last["announced"] == "2026-08-18"
    assert last["horizons"]["20"] == {"complete": False, "end_date": None, "days_observed": 18}
    assert last["horizons"]["5"]["complete"] is True
    clipped = next(w for w in env["warnings"] if w["code"] == "END_CLIPPED")
    assert "2026_2 20g" in clipped["message_tr"]


def test_ias29_and_unreported_period_warnings():
    gubrf = call_tool("get_fundamental_metrics", {"ticker": "GUBRF"})
    codes = {w["code"]: w["message_tr"] for w in gubrf["warnings"]}
    assert "IAS29_UNCERTAIN" in codes
    assert "2026_2" in codes["PERIOD_NOT_YET_REPORTED"]  # rapor 2026-09-16'da: as_of sonrası
    assert all(
        p["ebitda_ttm_bn_try"] is None
        for p in gubrf["result"]["periods"]
        if "ebitda_ttm_bn_try" in p
    )
    assert {p["period"] for p in gubrf["result"]["periods"]}.isdisjoint({"2026_2"})
    thyao = call_tool("get_fundamental_metrics", {"ticker": "THYAO"})
    assert "IAS29_NOMINAL" in [w["code"] for w in thyao["warnings"]]
    bank = call_tool("calculate_fundamental_change", {"ticker": "AKBNK"})
    assert bank["warnings"][0]["code"] == "INVALID_PARAMS"
    assert "net_income_growth" in bank["warnings"][0]["message_tr"]


def test_real_rows_after_as_of_are_never_used(monkeypatch):
    as_of = "2025-08-01"
    calls = [
        ("get_fundamental_metrics", {"ticker": "TUPRS", "as_of": as_of}),
        ("calculate_fundamental_change", {"ticker": "TUPRS", "as_of": as_of}),
        ("get_fundamental_metrics", {"ticker": "GUBRF", "as_of": as_of}),
    ]
    before = [call_tool(name, args) for name, args in calls]
    full = fundamentals.load_statements()
    cut = full[full["published_at"] < pd.Timestamp(as_of) + pd.Timedelta(days=1)]
    monkeypatch.setattr(fundamentals, "load_statements", lru_cache(maxsize=1)(lambda: cut))
    assert [call_tool(name, args) for name, args in calls] == before


def test_real_model_view_budget():
    """En büyük görünümleri üreten hisseler (holding, END_CLIPPED, nominal, belirsiz UMS 29)."""
    from bist.tools.core.view import MODEL_VIEW_BUDGET, estimate_tokens

    heavy = ["revenue", "revenue_growth", "ebitda", "ebitda_margin", "net_income",
             "net_income_growth"]  # fmt: skip
    sizes = {}
    for ticker in ["TUPRS", "BIMAS", "KCHOL", "THYAO", "GUBRF", "EREGL", "KRDMD"]:
        for name, args in [
            ("get_fundamental_metrics", {"ticker": ticker}),
            ("get_fundamental_metrics", {"ticker": ticker, "metrics": heavy}),
            ("calculate_fundamental_change", {"ticker": ticker}),
            (
                "calculate_fundamental_change",
                {"ticker": ticker, "improvement": "net_income_growth"},
            ),
        ]:
            sizes[f"{name} {args}"] = estimate_tokens(call_tool(name, args, view="model"))
    over = {k: v for k, v in sizes.items() if v > MODEL_VIEW_BUDGET}
    assert not over, f"model görünümü bütçeyi ({MODEL_VIEW_BUDGET} token) aşan çağrılar: {over}"
