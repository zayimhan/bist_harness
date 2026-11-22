"""Ortak test düzeneği: gerçek veri yerine geçici klasörde sentetik fiyatlar."""

from __future__ import annotations

import pytest

from bist import config
from bist.datastore import clear_cache
from tests.factories import make_prices


@pytest.fixture
def price_dir(tmp_path, monkeypatch):
    """Tüm veri klasörlerini geçici klasöre yönlendirir; evren THYAO, endeks XU100, sepet yok."""
    prices = tmp_path / "prices"
    reference = tmp_path / "reference"
    macro = tmp_path / "macro"
    actions = tmp_path / "actions"
    for folder in (prices, reference, macro, actions):
        folder.mkdir()
    monkeypatch.setattr(config, "PRICE_DIR", prices)
    monkeypatch.setattr(config, "REFERENCE_DIR", reference)
    monkeypatch.setattr(config, "MACRO_DIR", macro)
    monkeypatch.setattr(config, "ACTIONS_DIR", actions)
    monkeypatch.setattr(config, "UNIVERSE", {"THYAO": "Transportation / Airlines"})
    monkeypatch.setattr(config, "PEER_ONLY", {})
    monkeypatch.setattr(config, "INDICES", {"XU100": "XU100.IS"})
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


@pytest.fixture
def macro_dir(price_dir):
    """Makro verilerin yazılacağı geçici klasör."""
    return config.MACRO_DIR
