"""Gerçek KAP verisi üzerinde tutarlılık testleri.

data/raw/kap/statements.parquet Git'te değildir; dosya yoksa (temiz klon)
testler atlanır. Üretmek için: python -m bist.pipeline.kap_import <klasör>.
"""

from __future__ import annotations

import pandas as pd
import pytest

from bist import config
from bist.datastore import fundamentals

STATEMENTS = config.KAP_DIR / fundamentals.STATEMENTS_FILE
pytestmark = pytest.mark.skipif(not STATEMENTS.exists(), reason="KAP verisi içe aktarılmamış")
PERIODS = 11  # 2023_4 .. 2026_2


@pytest.fixture(scope="module")
def statements() -> pd.DataFrame:
    fundamentals.clear_cache()
    return fundamentals.load_statements()


def test_every_universe_and_basket_stock_has_a_report_each_period(statements):
    periods = statements.groupby("symbol")["period"].nunique()
    assert set(periods.index) == set(config.UNIVERSE) | set(config.PEER_ONLY)
    assert (periods == PERIODS).all(), periods[periods != PERIODS]


def test_each_item_matches_exactly_once_per_file(statements):
    """kap_items.csv'deki her satır (kiralama alt kalemleri dahil) her dosyada tam bir kez."""
    current = statements[statements["column"] == "cari"]
    values = fundamentals.item_values(current)
    keys = ["metric", "statement", "label", "occurrence"]
    counts = values.groupby(["notification_id", *keys]).size()
    files = current.drop_duplicates("notification_id")[["notification_id", "template"]]
    expected = files.merge(fundamentals.kap_items()[["template", *keys]], on="template")
    expected = expected.set_index(["notification_id", *keys]).index
    observed = counts.reindex(expected, fill_value=0)
    wrong = observed[observed != 1]
    assert wrong.empty, f"eşleşmeyen veya çok eşleşen (dosya, kalem): {wrong.to_dict()}"


def test_industrial_balance_sheets_balance(statements):
    balance = statements[
        statements["template"].isin(["general", "holding"])
        & (statements["statement"] == "balance")
        & (statements["column"] == "cari")
        & statements["label"].isin(["TOPLAM VARLIKLAR", "TOPLAM KAYNAKLAR"])
    ]
    totals = balance.pivot_table(index="notification_id", columns="label", values="value_tl")
    gap = (totals["TOPLAM VARLIKLAR"] - totals["TOPLAM KAYNAKLAR"]).abs()
    assert (
        len(totals)
        == statements.loc[
            statements["template"].isin(["general", "holding"]), "notification_id"
        ].nunique()
    )
    assert (gap <= 0.001 * totals["TOPLAM VARLIKLAR"].abs()).all(), gap[gap > 0].head()


def _value(statements, symbol, period, label, consolidated=True):
    row = statements[
        (statements["symbol"] == symbol)
        & (statements["period"] == period)
        & (statements["consolidated"] == consolidated)
        & (statements["label"] == label)
        & (statements["occurrence"] == 1)
        & (statements["column"] == "cari")
        & (statements["part"].isna() | (statements["part"] == "Toplam"))
    ]
    return row["value_tl"].item()


def test_known_values(statements):
    assert _value(statements, "TUPRS", "2024_1", "Hasılat") == 165_473_042_000
    assert _value(statements, "AKBNK", "2025_4", "NET FAİZ GELİRİ VEYA GİDERİ") == 108_985_221_000


def test_reports_published_after_analysis_date_are_hidden():
    for symbol in ["GUBRF", "MAVI"]:
        visible = fundamentals.fundamental_metrics(symbol)
        assert "2026_2" not in set(visible["period"]), symbol
        assert (visible["available_from"] <= pd.Timestamp(config.ANALYSIS_DATE)).all()


def test_ias29_table_covers_universe_and_basket():
    table = fundamentals.ias29_table()
    assert set(table.index) == set(config.UNIVERSE) | set(config.PEER_ONLY)
    # 2026-11-28 kanıtı: sepet bankaları nominal, SAHOL UMS 29 uyguluyor (docs/fundamentals.md)
    assert table.loc[["GARAN", "ISCTR", "YKBNK"], "applies"].eq(False).all()
    assert table.loc["SAHOL", "applies"] == True  # noqa: E712
