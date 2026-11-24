"""get_fundamental_metrics ve calculate_fundamental_change: sentetik KAP + fiyat verisiyle.

Gerçek veriyle altın test: tests/test_tools_fundamentals_real.py.
"""

from __future__ import annotations

import shutil
from functools import lru_cache

import numpy as np
import pandas as pd
import pytest

from bist import config
from bist.analytics import fundamental_change as fc
from bist.datastore import clear_cache, fundamentals
from bist.datastore.fundamentals import unreported_periods
from bist.tools import call_tool
from bist.tools.core.view import MODEL_VIEW_BUDGET, estimate_tokens

ITEMS = config.REFERENCE_DIR / fundamentals.ITEMS_FILE  # gerçek eşleme tablosu (fixture'dan önce)
DAYS = pd.bdate_range(config.DATA_START, config.ANALYSIS_DATE, name="date")
QUARTER_END = {1: "03-31", 2: "06-30", 3: "09-30", 4: "12-31"}
PERIODS = [f"{y}_{q}" for y in (2023, 2024, 2025, 2026) for q in (1, 2, 3, 4)][
    3:14
]  # 2023_4..2026_2
STOCKS = ["AAA", "BBB", "CCC", "DDD"]  # DDD grupsuz


def _rows(symbol: str, period: str, published: str, seed: int) -> list[dict]:
    rng = np.random.default_rng(seed)
    quarter = int(period[-1])
    end = pd.Timestamp(f"{period[:4]}-{QUARTER_END[quarter]}")
    revenue = {"cari": 100.0 * quarter, "onceki": 90.0 * quarter}
    operating = {"cari": rng.uniform(5, 15) * quarter, "onceki": 9.0 * quarter}
    if quarter in (2, 3):
        revenue |= {"cari_3a": 100.0, "onceki_3a": 90.0}
        operating |= {"cari_3a": operating["cari"] / quarter, "onceki_3a": 9.0}
    items = {
        ("income", "Hasılat"): revenue,
        ("income", "ESAS FAALİYET KARI (ZARARI)"): operating,
        ("cash_flow", "Amortisman ve İtfa Gideri İle İlgili Düzeltmeler"): {
            "cari": 2.0 * quarter,
            "onceki": 2.0 * quarter,
        },
        ("income", "Ana Ortaklık Payları"): {"cari": 5.0 * quarter, "onceki": 4.0 * quarter},
        ("balance", "Ana Ortaklığa Ait Özkaynaklar"): {"cari": 200.0, "onceki": 180.0},
        ("balance", "Nakit ve Nakit Benzerleri"): {"cari": float(rng.uniform(10, 60))},
        ("balance", "Kısa Vadeli Borçlanmalar"): {"cari": 40.0},
    }
    return [
        {
            "symbol": symbol,
            "period": period,
            "notification_id": f"{seed}",
            "published_at": pd.Timestamp(published),
            "consolidated": True,
            "template": "general",
            "period_end": end,
            "section_role": "general_role_000000",
            "statement": statement,
            "row": 1,
            "label": label,
            "occurrence": 1,
            "column": column,
            "part": None,
            "column_start_date": pd.NaT,
            "column_end_date": end,
            "value_tl": value * 1e9,
            "title_mismatch": False,
        }
        for (statement, label), columns in items.items()
        for column, value in columns.items()
    ]


def _published(period: str) -> str:
    quarter = int(period[-1])
    end = pd.Timestamp(f"{period[:4]}-{QUARTER_END[quarter]}")
    return f"{(end + pd.Timedelta(days=40)).date()} 18:30:00"


@pytest.fixture
def kap(price_dir, tmp_path, monkeypatch):
    """4 hisse (G3 = AAA, BBB, CCC; DDD grupsuz), XU100, 11 sentetik rapor.

    write(last_published): son raporun yayın zamanını değiştirip yeniden yazar.
    """
    monkeypatch.setattr(config, "UNIVERSE", {s: "" for s in STOCKS})
    monkeypatch.setattr(config, "PEER_GROUPS", {"G3": ["AAA", "BBB", "CCC"]})
    monkeypatch.setattr(config, "GROUP_BENCHMARKS", {})
    kap_dir = tmp_path / "kap"
    kap_dir.mkdir()
    monkeypatch.setattr(config, "KAP_DIR", kap_dir)
    shutil.copy(ITEMS, config.REFERENCE_DIR)
    (config.REFERENCE_DIR / fundamentals.IAS29_FILE).write_text(
        "symbol,from_period,applies,evidence\n"
        + "".join(f"{s},2023_4,True,test\n" for s in STOCKS),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        fundamentals,
        "cpi_index",
        lambda as_of=None: pd.Series(
            100.0, index=pd.date_range("2022-01-01", "2026-12-01", freq="MS")
        ),
    )
    for i, symbol in enumerate([*STOCKS, "XU100"]):
        rng = np.random.default_rng(i)
        close = 100 * np.exp(np.cumsum(rng.normal(0.0005, 0.02, len(DAYS))))
        pd.DataFrame(
            {
                "open": close,
                "high": close,
                "low": close,
                "close": close,
                "adj_close": close,
                "volume": 1e6,
            },
            index=DAYS,
        ).to_parquet(price_dir / f"{symbol}.parquet")

    def write(last_published: str | None = None) -> pd.DataFrame:
        rows = []
        for s, symbol in enumerate(STOCKS):
            for p, period in enumerate(PERIODS):
                published = _published(period)
                if period == PERIODS[-1] and last_published:
                    published = last_published
                rows += _rows(symbol, period, published, seed=100 * s + p)
        frame = pd.DataFrame(rows)
        frame.to_parquet(kap_dir / fundamentals.STATEMENTS_FILE)
        clear_cache()
        return frame

    write()
    yield write
    clear_cache()


def _envelopes(as_of: str) -> list[dict]:
    return [
        call_tool("get_fundamental_metrics", {"ticker": "AAA", "as_of": as_of}),
        call_tool("calculate_fundamental_change", {"ticker": "AAA", "as_of": as_of}),
        call_tool(
            "calculate_fundamental_change",
            {"ticker": "AAA", "as_of": as_of, "improvement": "net_debt_to_ebitda"},
        ),
    ]


def test_model_view_budget_synthetic(kap):
    heavy = [
        "revenue",
        "revenue_growth",
        "ebitda",
        "ebitda_margin",
        "net_income",
        "net_income_growth",
    ]
    calls = [
        ("get_fundamental_metrics", {"ticker": "AAA"}),
        ("get_fundamental_metrics", {"ticker": "AAA", "metrics": heavy}),
        ("calculate_fundamental_change", {"ticker": "AAA"}),
        ("calculate_fundamental_change", {"ticker": "AAA", "improvement": "net_debt_to_ebitda"}),
    ]
    sizes = {}
    for name, args in calls:
        view = call_tool(name, args, view="model")
        assert view["result"] is not None, view["warnings"]
        sizes[f"{name} {args}"] = estimate_tokens(view)
    over = {k: v for k, v in sizes.items() if v > MODEL_VIEW_BUDGET}
    assert not over, f"model görünümü bütçeyi ({MODEL_VIEW_BUDGET} token) aşan çağrılar: {over}"


def test_rows_published_after_as_of_are_never_used(kap, monkeypatch):
    """as_of'tan sonra yayımlanan raporlar silinmiş veriyle birebir aynı çıktı."""
    as_of = "2025-06-02"
    with_future = _envelopes(as_of)
    full = fundamentals.load_statements()
    cut = full[full["published_at"] < pd.Timestamp(as_of) + pd.Timedelta(days=1)]
    assert len(cut) < len(full)
    monkeypatch.setattr(fundamentals, "load_statements", lru_cache(maxsize=1)(lambda: cut))
    assert _envelopes(as_of) == with_future
    codes = [w["code"] for w in with_future[0]["warnings"]]
    assert "PERIOD_NOT_YET_REPORTED" not in codes  # 2025_1 ends 03-31, raporu 05-10'da bilinir


def test_period_not_yet_reported_uses_calendar_only(kap):
    known = fundamentals.fundamental_metrics("AAA", as_of="2025-08-01")
    assert known["period"].iloc[-1] == "2025_1"
    # 2025_2 dönemi 06-30'da bitti, raporu (08-09) henüz yok; 2025_3 (09-30) dönem sonu gelmedi.
    assert [m["period"] for m in unreported_periods(known, pd.Timestamp("2025-08-01"))] == [
        "2025_2"
    ]
    env = call_tool("get_fundamental_metrics", {"ticker": "AAA", "as_of": "2025-08-01"})
    warning = next(w for w in env["warnings"] if w["code"] == "PERIOD_NOT_YET_REPORTED")
    assert "2025_2" in warning["message_tr"] and "2025_3" not in warning["message_tr"]


def test_announcement_window_returns_by_hand(kap):
    env = call_tool("calculate_fundamental_change", {"ticker": "AAA", "horizons": [1, 5]})
    event = env["result"]["events"][0]
    t0 = pd.Timestamp(event["announced"])
    closes = {
        s: pd.read_parquet(config.PRICE_DIR / f"{s}.parquet")["adj_close"]
        for s in ["AAA", "BBB", "CCC", "XU100"]
    }
    i = DAYS.get_loc(t0)
    ret = {s: c.iloc[i + 4] / c.iloc[i - 1] - 1 for s, c in closes.items()}  # h=5: t0+4
    cell = event["horizons"]["5"]
    assert cell["end_date"] == str(DAYS[i + 4].date())
    assert cell["return_pct"] == round(ret["AAA"] * 100, 2)
    assert cell["xu100_pp"] == round((ret["AAA"] - ret["XU100"]) * 100, 2)
    peers = (ret["BBB"] + ret["CCC"]) / 2  # medyan; hisse kendisi hariç
    assert cell["peers_pp"] == round((ret["AAA"] - peers) * 100, 2)
    assert "sector_pp" not in cell  # benchmark XU100: sektör = grup medyanı
    assert env["result"]["comparison_note"].startswith("Grup benchmark'ı XU100")
    view = call_tool("calculate_fundamental_change", {"ticker": "AAA"}, view="model")
    assert "sector_benchmark" not in view["result"]


def test_end_clipped_when_horizon_passes_as_of(kap):
    kap(last_published="2026-08-28 18:30:00")  # 2026_2 -> 2026-08-31; 9 işlem günü kalır
    env = call_tool("calculate_fundamental_change", {"ticker": "AAA"})
    last = env["result"]["events"][-1]
    assert last["period"] == "2026_2" and last["announced"] == "2026-08-31"
    assert last["horizons"]["5"]["complete"] is True
    assert last["horizons"]["20"] == {"complete": False, "end_date": None, "days_observed": 9}
    view = call_tool("calculate_fundamental_change", {"ticker": "AAA"}, view="model")
    done = view["result"]["latest_completion"]
    assert (
        done["complete"] is False and done["h20_days_observed"] == 9 and "h20_end_date" not in done
    )
    clipped = next(w for w in env["warnings"] if w["code"] == "END_CLIPPED")
    assert "2026_2 20g" in clipped["message_tr"]
    assert env["incomplete"]["count"] == 1


def test_improvement_rules_and_summary(kap):
    env = call_tool("calculate_fundamental_change", {"ticker": "AAA"})
    metrics = fundamentals.fundamental_metrics("AAA").set_index("period")
    for event in env["result"]["events"]:
        row = metrics.loc[event["period"]]
        improvement = event["improvement"]
        assert improvement["improved"] == bool(
            row["ebitda_margin"] > row["ebitda_margin_prev_year"]
        )
        assert (
            improvement["basis"]
            == {1: "quarter", 2: "ytd", 3: "ytd", 4: "annual"}[int(event["period"][-1])]
        )
    summary = env["result"]["summary"]["5"]
    n = sum(e["improvement"]["improved"] is not None for e in env["result"]["events"])
    assert summary["n_improved"] + summary["n_not_improved"] == n
    assert set(summary) == {"n_improved", "n_not_improved", "xu100", "peers"}
    assert "LOW_SAMPLE" in [w["code"] for w in env["warnings"]]
    assert "nedensellik değildir" in env["result"]["note"]

    ratio = call_tool(
        "calculate_fundamental_change", {"ticker": "AAA", "improvement": "net_debt_to_ebitda"}
    )
    events = {e["period"]: e["improvement"] for e in ratio["result"]["events"]}
    current, prior = (
        metrics.loc["2025_2", "net_debt_to_ebitda"],
        metrics.loc["2024_2", "net_debt_to_ebitda"],
    )
    assert events["2025_2"]["improved"] == bool(current < prior)  # düşüş iyileşmedir
    assert events["2023_4"]["improved"] is None  # 2022_4 raporu yok


def test_no_peer_group_uses_market_only(kap):
    env = call_tool("calculate_fundamental_change", {"ticker": "DDD"})
    assert "NO_PEER_GROUP" in [w["code"] for w in env["warnings"]]
    cell = env["result"]["events"][1]["horizons"]["1"]
    assert "xu100_pp" in cell and "peers_pp" not in cell
    assert set(env["result"]["summary"]["1"]) == {"n_improved", "n_not_improved", "xu100"}


def test_metrics_params_and_errors(kap):
    env = call_tool("get_fundamental_metrics", {"ticker": "AAA", "metrics": ["nii"]})
    assert env["warnings"][0]["code"] == "INVALID_PARAMS"
    assert "Geçerli: revenue" in env["warnings"][0]["message_tr"]
    seven = ["revenue", "ebitda", "ebitda_margin", "net_income", "net_debt", "roe", "cash"]
    assert call_tool("get_fundamental_metrics", {"ticker": "AAA", "metrics": seven})["gate"] == (
        "ANALYSIS_UNSAFE"
    )
    future = call_tool("get_fundamental_metrics", {"ticker": "AAA", "as_of": "2026-09-11"})
    assert future["gate"] == "HARD_BLOCK"
    env = call_tool("get_fundamental_metrics", {"ticker": "AAA", "start": "2025-01-01"})
    assert [p["period"] for p in env["result"]["periods"]][0] == "2024_4"  # 2025-02-09'da açıklandı
    row = env["result"]["periods"][0]
    assert row["revenue_ytd_bn_try"] == 400.0 and row["margin_basis"] == "annual"
    note = call_tool("get_fundamental_metrics", {"ticker": "AAA"}, view="model")["result"][
        "margin_basis_note"
    ]
    assert "1Ç çeyreklik, 2Ç–3Ç yıl başından kümülatif, 4Ç yıllık" in note
    assert ";" not in note and "önceki yılı" in note
    no_margin = call_tool("get_fundamental_metrics", {"ticker": "AAA", "metrics": ["revenue"]})
    assert (
        "margin_basis_note" not in no_margin["result"]
        or not no_margin["result"]["margin_basis_note"]
    )
    view = call_tool("get_fundamental_metrics", {"ticker": "AAA"}, view="model")
    assert not any("_ttm_bn_try" in k or k == "flags" for p in view["result"]["periods"] for k in p)


def test_window_return_pure():
    days = pd.bdate_range("2024-01-01", periods=6)
    closes = pd.DataFrame({"A": [100, 110, 121, 133.1, 146.41, 161.051]}, index=days)
    returns, last = fc.window_return(closes, days[2], 2)  # t0-1 = 110, t0+1 = 133.1
    assert last == days[3] and returns["A"] == pytest.approx(0.21)
    returns, last = fc.window_return(closes, days[4], 3)  # ufuk takvimi aşar
    assert last is None and np.isnan(returns["A"])
    assert fc.improvement(0.05, 0.04) == {"change": pytest.approx(0.01), "improved": True}
    assert fc.improvement(-1.0, -0.5, lower_is_better=True)["improved"] is True
    assert fc.improvement(float("nan"), 0.1)["improved"] is None


def test_sector_index_benchmark_is_used(kap, monkeypatch):
    """Grubun sektör endeksi varsa sector_pp üretilir (benchmark_of hisse koduyla çağrılır)."""
    monkeypatch.setattr(config, "INDICES", {"XU100": "XU100.IS", "XSEC": "XSEC.IS"})
    monkeypatch.setattr(config, "GROUP_BENCHMARKS", {"G3": "XSEC"})
    shutil.copy(config.PRICE_DIR / "BBB.parquet", config.PRICE_DIR / "XSEC.parquet")
    clear_cache()
    env = call_tool("calculate_fundamental_change", {"ticker": "AAA"})
    assert env["result"]["sector_benchmark"] == "XSEC"
    assert env["result"]["comparison_note"] is None
    cell = env["result"]["events"][1]["horizons"]["5"]
    assert {"xu100_pp", "sector_pp", "peers_pp"} <= set(cell)
    view = call_tool("calculate_fundamental_change", {"ticker": "AAA"}, view="model")
    assert set(view["result"]["events"][1]["horizons"]["5"]) == {"xu100_pp", "sector_pp"}
    assert set(view["result"]["summary"]["5"]) == {
        "n_improved",
        "n_not_improved",
        "xu100",
        "sector",
    }
    assert (
        "XSEC"
        in next(w for w in env["warnings"] if w["code"] == "RETURN_BASIS_MISMATCH")["message_tr"]
    )


def test_metric_limit_hint_suggests_subsets(kap):
    many = ["revenue", "revenue_growth", "ebitda", "ebitda_margin", "net_income", "roe", "cash"]
    message = call_tool("get_fundamental_metrics", {"ticker": "AAA", "metrics": many})["warnings"][
        0
    ]["message_tr"]
    assert "en fazla 6 metrik verilebilir (7 verildi)" in message
    assert "ebitda_margin, net_debt_to_ebitda" in message
