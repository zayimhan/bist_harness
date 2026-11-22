from __future__ import annotations

import json

import pandas as pd

from bist import config
from bist.datastore import load_prices
from bist.pipeline import prices
from tests.factories import make_prices


def _yahoo_style(frame: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """Sentetik tabloyu yfinance'in döndürdüğü biçime (MultiIndex, büyük harf) çevirir."""
    raw = frame.rename(columns={v: k for k, v in prices._YAHOO_COLUMNS.items()})
    raw.columns = pd.MultiIndex.from_product([raw.columns, [symbol]])
    raw.index = raw.index.tz_localize("Europe/Istanbul")
    return raw


def test_normalize_flattens_columns_and_cuts_at_analysis_date():
    raw = _yahoo_style(make_prices("2026-08-01", "2026-10-01"), "THYAO.IS")
    frame = prices.normalize(raw)
    assert list(frame.columns) == list(prices._YAHOO_COLUMNS.values())
    assert frame.index.tz is None
    assert frame.index.max() <= pd.Timestamp(config.ANALYSIS_DATE)


def test_run_freezes_files_and_writes_manifest(price_dir, monkeypatch):
    def fake_download(symbol, start, end, **_):
        return _yahoo_style(make_prices(start, "2026-09-30"), symbol)

    monkeypatch.setattr(prices.yf, "download", fake_download)
    monkeypatch.setattr(prices.time, "sleep", lambda _: None)
    monkeypatch.setattr(config, "UNIVERSE", {"THYAO": "Airlines"})

    assert prices.run() == []

    manifest = json.loads((price_dir / "manifest.json").read_text(encoding="utf-8"))
    assert set(manifest["files"]) == {"THYAO", "XU100"}
    assert manifest["files"]["THYAO"]["last_date"] == config.ANALYSIS_DATE
    assert load_prices("THYAO").index.max() == pd.Timestamp(config.ANALYSIS_DATE)
