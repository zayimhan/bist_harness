"""run_backtest variant_a..variant_d, gerçek fiyat, KAP ve makro verisiyle (veri yoksa atlanır).

İç içelik (D ⊆ C ⊆ B ⊆ A), point-in-time (as_of'ta kurulan sinyaller, sonraki veriden
bağımsız) ve model görünümü bütçesi. Getiri değerleri burada denetlenmez (3.3).
"""

from __future__ import annotations

import pandas as pd
import pytest

from bist import config
from bist.analytics import strategies as st
from bist.datastore import trading_calendar
from bist.tools import backtest as tool
from bist.tools import call_tool
from bist.tools.core.view import MODEL_VIEW_BUDGET, estimate_tokens

NEEDED = [
    config.MACRO_DIR / "usdtry.parquet",
    *(config.PRICE_DIR / f"{s}.parquet" for s in ["TUPRS", "PETKM", "SASA", "GUBRF", "XU100"]),
]
pytestmark = pytest.mark.skipif(
    not all(p.exists() for p in NEEDED), reason="gerçek fiyat/makro verisi yok"
)
GROUP = "KIMYA_PETROKIMYA"  # dört evren hissesi, UMS 29 belirsiz GUBRF dahil


def _masks(as_of: str) -> dict[str, pd.DataFrame]:
    as_of_ts = pd.Timestamp(as_of)
    calendar = trading_calendar()
    calendar = calendar[calendar <= as_of_ts]
    members = config.PEER_GROUPS[GROUP]
    _, close, frames = tool.load_market([*members, "XU100"], as_of_ts, calendar)
    return {
        v: tool.variant_signals(v, GROUP, members, close, frames, as_of_ts)[0] for v in st.VARIANTS
    }


def test_variant_masks_nested_and_point_in_time():
    full = _masks(config.ANALYSIS_DATE)
    for wide, narrow in zip(st.VARIANTS, st.VARIANTS[1:], strict=False):
        assert not (full[narrow] & ~full[wide]).to_numpy().any(), narrow
    assert not full["variant_c"]["GUBRF"].any()  # UMS 29 belirsiz -> C.6 sağlanmadı
    for cut in ("2025-06-30", "2026-03-31"):
        part = _masks(cut)
        for v in st.VARIANTS:
            assert part[v].equals(full[v].loc[:cut]), (v, cut)


def test_run_backtest_variants_nested_counts_and_view():
    args = {"start": "2024-01-01", "group": GROUP, "split_date": "2025-07-01"}
    counts, views = {}, {}
    for v in st.VARIANTS:
        env = call_tool("run_backtest", args | {"strategy": v})
        assert env["gate"] != "ANALYSIS_UNSAFE", env["warnings"]
        result = env["result"]
        assert result["variant_rules"] == {
            "version": "strategies_v1",
            "params": st.V1_PARAMS.as_dict(),
        }
        assert result["signal_study"]["measure"] == "directional_absolute"
        counts[v] = result["signal_study"]["signals_by_ticker"]
        keys = {(s["dataset"], s["key"]) for s in env["sources"]}
        assert (("kap", "statements.parquet") in keys) == (v in ("variant_c", "variant_d"))
        assert (("macro", "usdtry") in keys) == (v == "variant_d")
        view = call_tool("run_backtest", args | {"strategy": v}, view="model")
        views[v] = estimate_tokens(view)
        assert view["result"]["rules"] == "strategies_v1"
    for wide, narrow in zip(st.VARIANTS, st.VARIANTS[1:], strict=False):
        for ticker, n in counts[narrow].items():
            assert n <= counts[wide].get(ticker, 0), (narrow, ticker)
    assert max(views.values()) <= MODEL_VIEW_BUDGET, views
