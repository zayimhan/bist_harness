from __future__ import annotations

import pandas as pd
import pytest

from bist import config
from bist.datastore import (
    LookAheadError,
    cpi_index,
    cpi_inflation,
    load_macro_series,
    policy_rate_decisions,
)
from bist.datastore.macro import cpi_release_date


def _write_series(name: str, values: dict[str, float]) -> None:
    frame = pd.DataFrame({"value": values})
    frame.index = pd.to_datetime(frame.index)
    frame.to_parquet(config.MACRO_DIR / f"{name}.parquet")


@pytest.mark.parametrize(
    ("period", "release"),
    [
        ("2024-01-01", "2024-02-05"),  # 3 Şubat 2024 cumartesi -> pazartesi
        ("2024-02-01", "2024-03-04"),  # 3 Mart 2024 pazar -> pazartesi
        ("2024-03-01", "2024-04-03"),  # hafta içi
    ],
)
def test_cpi_release_rule(period, release):
    assert cpi_release_date(pd.Timestamp(period)) == pd.Timestamp(release)


def test_cpi_is_hidden_until_its_release_date(macro_dir):
    _write_series("cpi_2003", {"2023-12-01": 100.0, "2024-01-01": 106.0})
    known_before = load_macro_series("cpi_2003", as_of="2024-02-02")
    known_after = load_macro_series("cpi_2003", as_of="2024-02-05")
    assert list(known_before.index) == [pd.Timestamp("2023-12-01")]
    assert len(known_after) == 2


def test_cpi_inflation_chains_old_and_new_base(macro_dir):
    months = pd.date_range("2025-01-01", "2026-02-01", freq="MS")
    # Eski baz 2025 sonuna kadar her ay %2, yeni baz 2025=100 ölçeğinde her ay %1.
    old = {d.strftime("%Y-%m-%d"): 1000 * 1.02**i for i, d in enumerate(months[:12])}
    new = {d.strftime("%Y-%m-%d"): 100 * 1.01**i for i, d in enumerate(months)}
    _write_series("cpi_2003", old)
    _write_series("cpi_2025", new)

    table = cpi_inflation(as_of="2026-03-03")

    assert table.loc["2025-12-01", "monthly_pct"] == pytest.approx(2.0)
    assert table.loc["2026-01-01", "monthly_pct"] == pytest.approx(1.0)
    assert table.loc["2026-02-01", "monthly_pct"] == pytest.approx(1.0)
    assert table.loc["2026-02-01", "annual_pct"] == pytest.approx((1.02**10 * 1.01**2 - 1) * 100)


def test_cpi_index_links_new_base_to_old_scale(macro_dir):
    _write_series("cpi_2003", {"2025-11-01": 990.0, "2025-12-01": 1000.0})
    _write_series("cpi_2025", {"2025-12-01": 125.0, "2026-01-01": 130.0})
    index = cpi_index(as_of="2026-02-03")
    assert index["2025-12-01"] == 1000
    assert index["2026-01-01"] == pytest.approx(1000 * 130 / 125)
    assert pd.Timestamp("2026-01-01") not in cpi_index(as_of="2026-02-02").index


def test_policy_rate_respects_as_of(price_dir):
    (config.REFERENCE_DIR / "policy_rate_decisions.csv").write_text(
        "decision_date,announced_at,rate,change_bp,source_url\n"
        "2024-01-25,2024-01-25 14:00,45.00,250,u\n2024-02-22,2024-02-22 14:00,45.00,0,u\n"
        "2026-09-10,2026-09-10 14:00,45.00,0,u\n2026-10-22,2026-10-22 14:00,44.00,-100,u\n",
        encoding="utf-8",
    )
    decisions = policy_rate_decisions()
    assert list(decisions["rate"]) == [45.0, 45.0, 45.0]  # sabit tutma kararları dahil
    # 14:00'te açıklanan karar, aynı günün as_of'unda (kapanış 18:00) görünür.
    assert decisions["decision_date"].iloc[-1] == pd.Timestamp("2026-09-10")
    assert len(policy_rate_decisions(as_of="2026-09-09")) == 2
    assert list(policy_rate_decisions(as_of="2024-01-25")["rate"]) == [45.0]
    assert policy_rate_decisions(as_of="2024-01-24").empty
    assert decisions["effective_date"].iloc[0] == pd.Timestamp("2024-01-26")  # ertesi iş günü


def test_future_as_of_is_rejected(macro_dir):
    with pytest.raises(LookAheadError):
        load_macro_series("usdtry", as_of="2026-09-11")
