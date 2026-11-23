from __future__ import annotations

import pandas as pd

from bist import config
from bist.datastore import clear_cache, trading_calendar
from bist.datastore.quality import assess_prices as assess
from tests.factories import make_prices


def _write(symbol: str, frame: pd.DataFrame) -> None:
    frame.to_parquet(config.PRICE_DIR / f"{symbol}.parquet")
    clear_cache()


def _empty_actions(symbol: str) -> None:
    pd.DataFrame({"dividend": [], "split": []}, index=pd.DatetimeIndex([], name="date")).to_parquet(
        config.ACTIONS_DIR / f"{symbol}.parquet"
    )


def test_clean_series_passes(price_dir):
    _empty_actions("THYAO")
    _write("THYAO", make_prices("2026-06-01", config.ANALYSIS_DATE))
    assert assess("THYAO", trading_calendar()).status == config.Gate.PASS


def test_unexplained_jump_needs_investigation(price_dir):
    _empty_actions("THYAO")
    frame = make_prices("2026-06-01", config.ANALYSIS_DATE)
    frame.loc[:"2026-07-01", ["open", "high", "low", "close", "adj_close"]] *= 2
    _write("THYAO", frame)
    result = assess("THYAO", trading_calendar())
    assert result.status == config.Gate.INVESTIGATE
    assert result.limit_breaches == 1


def test_missing_actions_list_is_a_warning(price_dir):
    _write("THYAO", make_prices("2026-06-01", config.ANALYSIS_DATE))
    result = assess("THYAO", trading_calendar())
    assert result.status == config.Gate.PASS_WITH_WARNINGS
    assert "temettü/bölünme listesi yok" in result.issues


def test_calendar_needs_half_of_the_universe(price_dir, monkeypatch):
    monkeypatch.setattr(config, "UNIVERSE", {s: "" for s in ["AAA", "BBB", "CCC"]})
    base = make_prices("2026-09-01", config.ANALYSIS_DATE)
    _write("AAA", base)
    _write("BBB", base.drop(pd.Timestamp("2026-09-08")))
    _write("CCC", base.drop(pd.to_datetime(["2026-09-08", "2026-09-09"])))
    calendar = trading_calendar()
    assert pd.Timestamp("2026-09-08") not in calendar  # yalnız 1/3 hissede var
    assert pd.Timestamp("2026-09-09") in calendar  # 2/3 hissede var


def test_assess_respects_as_of(price_dir):
    """as_of'ta kesilen seri: sonraki bozuk satırlar görünmez, son tarih as_of olmalıdır."""
    _empty_actions("THYAO")
    frame = make_prices("2026-06-01", config.ANALYSIS_DATE)
    frame.loc["2026-08-03":, ["open", "high", "low", "close", "adj_close"]] *= 2  # sonra sıçrama
    _write("THYAO", frame)
    calendar = trading_calendar()
    assert assess("THYAO", calendar).status == config.Gate.INVESTIGATE
    early = assess("THYAO", calendar, as_of="2026-07-31")
    assert early.status == config.Gate.PASS and early.last_date == "2026-07-31"
