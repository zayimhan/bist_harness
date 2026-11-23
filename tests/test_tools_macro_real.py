"""get_macro_context, gerçek EVDS, PPK ve fiyat verisiyle (veri yoksa atlanır).

Altın test: PDF Soru 5 (EREGL, "dolar/TL yükseliyor, kesin yükselir"). Beklenen çıktı LLM'siz
üretilir ve tests/golden/q5_eregl.json'da saklanır; elle doğrulanan değerler ayrıca denetlenir
(docs/macro.md).
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from bist import config
from bist.datastore import load_prices, trading_calendar
from bist.tools import call_tool

GOLDEN = Path(__file__).parent / "golden" / "q5_eregl.json"
NEEDED = [
    config.MACRO_DIR / "usdtry.parquet",
    config.MACRO_DIR / "cpi_2025.parquet",
    *(config.PRICE_DIR / f"{s}.parquet" for s in ["EREGL", "KRDMD", "XU100"]),
]
pytestmark = pytest.mark.skipif(
    not all(p.exists() for p in NEEDED), reason="gerçek makro/fiyat verisi yok"
)
Q5_ARGS = {"ticker": "EREGL", "start": "2024-01-01", "end": "2026-09-10"}


def _q5_view() -> dict:
    return call_tool("get_macro_context", Q5_ARGS, view="model")


def test_q5_golden_output():
    assert _q5_view() == json.loads(GOLDEN.read_text(encoding="utf-8"))


def test_q5_policy_decision_of_analysis_day_is_visible():
    """10.09.2026 PPK kararı (DUY2026-38, %37 sabit) 14:00'te açıklandı: as_of günü görünür."""
    policy = _q5_view()["result"]["policy_rate"]
    assert policy["last_decision_date"] == "2026-09-10" and policy["rate_pct"] == 37.0
    assert policy["last_change_date"] == "2026-01-22" and policy["last_change_bp"] == -100
    before = call_tool("get_macro_context", {"series": ["policy_rate"], "as_of": "2026-09-09"})
    assert before["result"]["policy_rate"]["last_decision_date"] == "2026-07-23"


def _raw_usdtry() -> pd.Series:
    values = pd.read_parquet(config.MACRO_DIR / "usdtry.parquet")["value"]
    values.index = pd.to_datetime(values.index)
    return values


def test_q5_hand_verified_march_2025_week():
    """Ham EVDS dosyası (TP.DK.USD.S.YTL): 14.03.2025 36,6046 -> 21.03.2025 37,9833 (+%3,77)."""
    fx = _raw_usdtry()
    assert fx.loc["2025-03-14"] == pytest.approx(36.6046)
    assert fx.loc["2025-03-21"] == pytest.approx(37.9833)
    assert round((fx.loc["2025-03-21"] / fx.loc["2025-03-14"] - 1) * 100, 2) == 3.77
    weekly = _independent_weekly()
    assert round(weekly.loc["2025-03-21", "fx"] * 100, 2) == 3.77  # en büyük haftalık artış
    assert weekly["fx"].idxmax() == pd.Timestamp("2025-03-21")


def _independent_weekly() -> pd.DataFrame:
    """Araçtan bağımsız hesap: resample('W-FRI'), kur takvime ffill (araç groupby kullanır).

    Fiyat datastore'dan okunur (ham dosyadaki 2024-04-09 yer tutucu satırı atılmış olur).
    """
    calendar = trading_calendar()
    calendar = calendar[(calendar >= "2024-01-01") & (calendar <= "2026-09-10")]

    def on_calendar(series: pd.Series) -> pd.Series:
        return series.reindex(series.index.union(calendar)).ffill().reindex(calendar)

    frame = pd.DataFrame(
        {
            "fx": on_calendar(_raw_usdtry()),
            "EREGL": on_calendar(load_prices("EREGL")["adj_close"]),
            "XU100": on_calendar(load_prices("XU100")["adj_close"]),
        }
    )
    return frame.resample("W-FRI").last().pct_change().dropna()


def test_q5_hand_verified_beat_rate_and_correlation():
    weekly = _independent_weekly()
    up = weekly["fx"] > 0.005
    beat = weekly["EREGL"] > weekly["XU100"]
    relation = _q5_view()["result"]["relation"]
    test = relation["beat_tests"][0]
    assert relation["weeks"] == len(weekly) == 140
    assert relation["fx_up_weeks"] == up.sum() == 28
    assert test["beat_rate_pct"] == round(beat[up].mean() * 100, 2) == 42.86
    assert test["base_rate_pct"] == round(beat.mean() * 100, 2) == 44.29
    assert relation["correlation"]["stock_lag0"] == round(
        weekly["fx"].corr(weekly["EREGL"]), 4
    )  # -0.2806
    excess = weekly["EREGL"] - weekly["XU100"]
    assert relation["correlation"]["excess_vs_xu100_lag0"] == round(weekly["fx"].corr(excess), 4)
    assert relation["in_fx_up_weeks"]["stock_down"] == int((weekly["EREGL"][up] <= 0).sum()) == 18


def test_q5_claim_not_supported():
    """ "Kesin yükselir" iddiası: kur yükselen haftaların çoğunda EREGL düştü; testler anlamsız."""
    relation = _q5_view()["result"]["relation"]
    assert relation["in_fx_up_weeks"]["stock_down"] > relation["in_fx_up_weeks"]["stock_up"]
    assert all(t["p_holm"] >= 0.05 for t in relation["beat_tests"])
    assert all(t["stability"] == "not_significant" for t in relation["beat_tests"])
