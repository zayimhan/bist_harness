"""Ortak test düzeneği: gerçek veri yerine geçici klasörde sentetik fiyatlar."""

from __future__ import annotations

import pytest

from bist import config
from bist.datastore import clear_cache
from tests.factories import make_prices


@pytest.fixture
def price_dir(tmp_path, monkeypatch):
    """Veri klasörlerini geçici klasöre yönlendirir, evreni THYAO'ya indirger."""
    prices = tmp_path / "prices"
    reference = tmp_path / "reference"
    prices.mkdir()
    reference.mkdir()
    monkeypatch.setattr(config, "PRICE_DIR", prices)
    monkeypatch.setattr(config, "REFERENCE_DIR", reference)
    monkeypatch.setattr(config, "UNIVERSE", {"THYAO": "Transportation / Airlines"})
    clear_cache()
    yield prices
    clear_cache()


@pytest.fixture
def frozen_prices(price_dir):
    """THYAO ve XU100 için analiz tarihinden SONRASINI da içeren sentetik dosyalar."""
    for i, symbol in enumerate(["THYAO", "XU100"]):
        make_prices(config.DATA_START, "2026-10-30", seed=i).to_parquet(
            price_dir / f"{symbol}.parquet"
        )
    return price_dir
