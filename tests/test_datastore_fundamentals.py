from __future__ import annotations

import math
import shutil

import pandas as pd
import pytest

from bist import config
from bist.datastore import LookAheadError, fundamentals
from bist.datastore.fundamentals import available_from, fundamental_metrics

CALENDAR = pd.bdate_range("2023-12-01", config.ANALYSIS_DATE).drop(pd.Timestamp("2024-05-01"))
CPI = pd.Series({pd.Timestamp("2023-12-01"): 100.0, pd.Timestamp("2024-03-01"): 110.0})
PERIOD_END = {"1": "03-31", "3": "09-30", "4": "12-31"}


def _report(period, notif, published, values, consolidated=True, template="general"):
    """values: {(tablo, etiket, sütun): değer (TL)} -> statements.parquet satırları."""
    end = pd.Timestamp(f"{period[:4]}-{PERIOD_END[period[-1]]}")
    return [
        {
            "symbol": "AAA",
            "period": period,
            "notification_id": notif,
            "published_at": pd.Timestamp(published),
            "consolidated": consolidated,
            "template": template,
            "period_end": end,
            "section_role": f"{template}_role_000000",
            "statement": statement,
            "row": 1,
            "label": label,
            "occurrence": 1,
            "column": column,
            "part": "Toplam" if template == "banks" and statement == "balance" else None,
            "column_start_date": pd.NaT,
            "column_end_date": end,
            "value_tl": float(value),
            "title_mismatch": False,
        }
        for (statement, label, column), value in values.items()
    ]


def _item(statement, label, **columns):
    return {(statement, label, column): value for column, value in columns.items()}


def _industrial(rev, ni=None, eq=None, op=None, da=None, cash=10, debt=50):
    one = {"cari": 1}
    return (
        _item("income", "Hasılat", **rev)
        | _item("income", "ESAS FAALİYET KARI (ZARARI)", **(op or one))
        | _item("cash_flow", "Amortisman ve İtfa Gideri İle İlgili Düzeltmeler", **(da or one))
        | _item("income", "Ana Ortaklık Payları", **(ni or one))
        | _item("balance", "Ana Ortaklığa Ait Özkaynaklar", **(eq or one))
        | _item("balance", "Nakit ve Nakit Benzerleri", cari=cash)
        | _item("balance", "Kısa Vadeli Borçlanmalar", cari=debt)
    )


ANNUAL_2023 = _industrial(
    rev={"cari": 400, "onceki": 300},
    op={"cari": 40, "onceki": 30},
    da={"cari": 20, "onceki": 10},
    ni={"cari": 30, "onceki": 20},
    eq={"cari": 200, "onceki": 150},
)
Q1_2024 = _industrial(
    rev={"cari": 100, "onceki": 80},
    op={"cari": 10, "onceki": 8},
    da={"cari": 5, "onceki": 4},
    ni={"cari": 6, "onceki": -2},
    eq={"cari": 230, "onceki": 220},
)


@pytest.fixture
def kap(tmp_path, monkeypatch):
    """Sentetik statements.parquet ve ias29.csv yazan fonksiyon; takvim ve TÜFE sabit."""
    reference = tmp_path / "reference"
    reference.mkdir()
    shutil.copy(config.REFERENCE_DIR / fundamentals.ITEMS_FILE, reference)
    monkeypatch.setattr(config, "KAP_DIR", tmp_path)
    monkeypatch.setattr(config, "REFERENCE_DIR", reference)
    monkeypatch.setattr(fundamentals, "trading_calendar", lambda: CALENDAR)
    monkeypatch.setattr(fundamentals, "cpi_index", lambda as_of=None: CPI)

    def write(rows, ias29="True"):
        pd.DataFrame(rows).to_parquet(tmp_path / "statements.parquet")
        (reference / fundamentals.IAS29_FILE).write_text(
            f"symbol,from_period,applies,evidence\nAAA,2023_4,{ias29},test\n", encoding="utf-8"
        )
        fundamentals.clear_cache()

    yield write
    fundamentals.clear_cache()


@pytest.mark.parametrize(
    ("published", "expected"),
    [
        ("2024-05-22 08:00:00", "2024-05-22"),  # açılıştan önce: aynı gün
        ("2024-05-22 18:29:38", "2024-05-23"),  # akşam: ertesi işlem günü
        ("2024-05-22 11:00:00", "2024-05-23"),  # seans içi: ertesi işlem günü
        ("2024-05-25 00:30:00", "2024-05-27"),  # cumartesi gece: pazartesi
        ("2024-05-01 07:30:00", "2024-05-02"),  # tatil sabahı: sonraki işlem günü
        ("2026-09-15 19:55:08", "2026-09-16"),  # takvim sonrası: sonraki iş günü
    ],
)
def test_available_from_rule(published, expected):
    assert available_from(pd.Timestamp(published), CALENDAR) == pd.Timestamp(expected)


def test_ttm_uses_inflation_adjusted_prior_year_and_same_report_columns(kap):
    kap(
        _report("2023_4", "1", "2024-02-20 18:30", ANNUAL_2023)
        + _report("2024_1", "2", "2024-05-22 18:30", Q1_2024)
    )
    rows = fundamental_metrics("AAA").set_index("period")
    q1 = rows.loc["2024_1"]
    assert q1["revenue_ttm"] == pytest.approx(100 + 400 * 1.1 - 80)
    assert q1["ebitda_ttm"] == pytest.approx((10 + 40 * 1.1 - 8) + (5 + 20 * 1.1 - 4))
    assert q1["ebitda_margin"] == pytest.approx(15 / 100)
    assert q1["revenue_growth_ytd"] == pytest.approx(100 / 80 - 1)
    assert math.isnan(q1["net_income_growth_ytd"])  # önceki değer negatif
    assert q1["net_debt"] == 50 - 10
    assert q1["net_debt_to_ebitda"] == pytest.approx(40 / q1["ebitda_ttm"])
    assert q1["roe_ttm"] == pytest.approx((6 + 30 * 1.1 + 2) / 225)
    assert q1["revenue_q"] == 100
    assert not q1["q4_approx"]
    assert rows.loc["2023_4", "revenue_ttm"] == 400


def test_banks_are_not_inflation_adjusted(kap):
    def bank(nii, ni, eq):
        return (
            _item("income", "NET FAİZ GELİRİ VEYA GİDERİ", **nii)
            | _item("income", "Grubun Karı (Zararı)", **ni)
            | _item("balance", "ÖZKAYNAKLAR", **eq)
            | _item("balance", "Krediler", cari=80)
            | _item("balance", "MEVDUAT", cari=100)
        )

    annual = bank({"cari": 400, "onceki": 300}, {"cari": 40}, {"cari": 200})
    q1 = bank(
        {"cari": 100, "onceki": 80},
        {"cari": 12, "onceki": 9},
        {"cari": 220, "onceki": 200},
    )
    kap(
        _report("2023_4", "1", "2024-02-01 18:00", annual, template="banks")
        + _report("2024_1", "2", "2024-04-30 18:15", q1, template="banks"),
        ias29="False",
    )
    row = fundamental_metrics("AAA").set_index("period").loc["2024_1"]
    assert row["nii_ttm"] == 100 + 400 - 80
    assert row["loan_to_deposit"] == pytest.approx(0.8)
    assert row["roe_ttm"] == pytest.approx((12 + 40 - 9) / 210)


def test_consolidated_preferred_and_versions_respect_as_of(kap):
    solo = _industrial(rev={"cari": 90, "onceki": 80})
    kap(
        _report("2024_1", "10", "2024-05-02 18:00", solo, consolidated=False)
        + _report("2024_1", "11", "2024-05-06 18:00", Q1_2024)
    )
    assert fundamental_metrics("AAA", as_of="2024-05-02").empty
    early = fundamental_metrics("AAA", as_of="2024-05-06")
    assert early["notification_id"].tolist() == ["10"]  # konsolide henüz bilinmiyor
    late = fundamental_metrics("AAA", as_of="2024-05-07")
    assert late["notification_id"].tolist() == ["11"]


def test_future_as_of_is_rejected(kap):
    kap(_report("2024_1", "2", "2024-05-22 18:30", Q1_2024))
    with pytest.raises(LookAheadError):
        fundamental_metrics("AAA", as_of="2026-09-11")


def test_q4_is_annual_minus_nine_months_and_flagged(kap):
    nine = _industrial(rev={"cari": 300, "onceki": 250, "cari_3a": 110, "onceki_3a": 90})
    annual = _industrial(rev={"cari": 420, "onceki": 330})
    kap(
        _report("2024_3", "3", "2024-11-01 18:00", nine)
        + _report("2024_4", "4", "2025-02-20 18:00", annual)
    )
    rows = fundamental_metrics("AAA").set_index("period")
    assert rows.loc["2024_3", "revenue_q"] == 110
    assert rows.loc["2024_3", "revenue_growth_q"] == pytest.approx(110 / 90 - 1)
    assert rows.loc["2024_4", "revenue_q"] == 420 - 300
    assert rows.loc["2024_4", "revenue_growth_q"] == pytest.approx(120 / 80 - 1)
    assert rows.loc["2024_4", "q4_approx"]
    assert rows.loc["2024_4", "quality_flags"] == "q4_approx"
    assert rows.loc["2024_3", "quality_flags"] == ""


def test_unknown_ias29_status_leaves_ttm_empty(kap):
    kap(
        _report("2023_4", "1", "2024-02-20 18:30", ANNUAL_2023)
        + _report("2024_1", "2", "2024-05-22 18:30", Q1_2024),
        ias29="",
    )
    rows = fundamental_metrics("AAA").set_index("period")
    assert math.isnan(rows.loc["2024_1", "revenue_ttm"])
    assert rows.loc["2024_1", "revenue_growth_ytd"] == pytest.approx(100 / 80 - 1)
    assert math.isnan(rows.loc["2023_4", "roe_ttm"])  # belirsizse tüm TTM'ler NaN
    assert rows.loc["2024_1", "ebitda_margin"] == pytest.approx(0.15)  # aynı rapor: hesaplanır
    assert rows.loc["2024_1", "quality_flags"] == "ias29_uncertain"


def test_lease_items_are_summed_and_missing_breakdown_is_nan(kap):
    lease = "Kiralama İşlemlerinden Borçlar"
    rows = _report("2024_1", "2", "2024-05-22 18:30", Q1_2024 | _item("balance", lease, cari=7))
    second = dict(rows[-1], occurrence=6, value_tl=5.0)
    kap(rows + [second] + _report("2024_3", "3", "2024-11-01 18:00", Q1_2024))
    out = fundamental_metrics("AAA").set_index("period")
    assert out.loc["2024_1", "lease_liabilities"] == 12
    assert out.loc["2024_1", "net_debt_ex_leases"] == 40 - 12
    assert math.isnan(out.loc["2024_3", "lease_liabilities"])
    assert math.isnan(out.loc["2024_3", "net_debt_ex_leases"])
