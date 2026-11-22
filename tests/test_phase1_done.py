"""Faz 1 "bitti sayılır" ölçütleri (gerçek veri üzerinde).

1. Kalite raporunda HARD_BLOCK yok.
2. Her evren hissesinin analiz tarihinde en az bir görünür mali tablosu var.
3. datastore hiçbir veri setinde analiz tarihinden sonrasını döndürmüyor.

Ham veri Git'te olmadığından (temiz klon) dosyalar yoksa testler atlanır.
"""

from __future__ import annotations

import pandas as pd
import pytest

from bist import config
from bist.datastore import (
    LookAheadError,
    cpi_index,
    fundamental_metrics,
    load_macro_series,
    load_prices,
    policy_rate_decisions,
)
from bist.pipeline import quality

ANALYSIS = pd.Timestamp(config.ANALYSIS_DATE)
REQUIRED = [
    config.KAP_DIR / "statements.parquet",
    *(config.PRICE_DIR / f"{s}.parquet" for s in config.all_symbols()),
    *(config.MACRO_DIR / f"{name}.parquet" for name in config.MACRO_SERIES),
]
pytestmark = pytest.mark.skipif(
    not all(p.exists() for p in REQUIRED), reason="ham veri yok (temiz klon)"
)


@pytest.fixture(scope="module")
def results():
    return quality.run_all()


def test_no_hard_block(results):
    blocked = [r.name for r in results if r.status == config.Gate.HARD_BLOCK]
    assert not blocked, blocked


@pytest.mark.parametrize("symbol", list(config.UNIVERSE))
def test_every_stock_has_a_visible_report(symbol):
    visible = fundamental_metrics(symbol)
    assert len(visible) > 0
    assert (visible["available_from"] <= ANALYSIS).all()
    assert (visible["period_end"] <= ANALYSIS).all()


def test_prices_stop_at_analysis_date():
    for symbol in config.all_symbols():
        assert load_prices(symbol).index.max() <= ANALYSIS, symbol
    with pytest.raises(LookAheadError):
        load_prices("THYAO", end="2026-09-11")


def test_macro_and_policy_rate_stop_at_analysis_date():
    for name in config.MACRO_SERIES:
        known = load_macro_series(name)
        assert (known["available_from"] <= ANALYSIS).all(), name
        assert (known.index <= ANALYSIS).all(), name
    assert cpi_index().index.max() <= ANALYSIS
    assert (policy_rate_decisions()["effective_date"] <= ANALYSIS).all()
    for call in (
        lambda: load_macro_series("usdtry", "2026-09-11"),
        lambda: policy_rate_decisions("2026-09-11"),
        lambda: fundamental_metrics("THYAO", "2026-09-11"),
    ):
        with pytest.raises(LookAheadError):
            call()
