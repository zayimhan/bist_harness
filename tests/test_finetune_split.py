"""Faz 5 (c): bölümler ve sızıntı denetimi (hisse, sektör, tarih; zarf içeriği dahil)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from bist import config

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "finetune"))
sys.path.insert(0, str(ROOT / "eval" / "teacher"))

import generator as gen  # noqa: E402
import splits as sp  # noqa: E402

NEEDED = [config.MACRO_DIR / "usdtry.parquet", config.PRICE_DIR / "PGSUS.parquet"]
real = pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")


def test_layout_is_disjoint_and_excludes_evaluation_only():
    assert sp.check_layout() == []
    for split in sp.SPLITS.values():
        assert not split.allowed_symbols() & sp.EVAL_ONLY
        assert not set(split.sector_groups) & (sp.EVAL_ONLY_GROUPS | sp.NO_SECTOR_GROUPS)
        assert config.ANALYSIS_DATE not in split.dates


def test_symbols_in_scans_nested_content_and_paths():
    content = [{"content": "PGSUS"}, {"sources": [{"path": "data/raw/prices/THYAO.parquet"}]}]
    assert sp.symbols_in(content) == {"PGSUS", "THYAO"}
    assert sp.symbols_in("XU100 ve XBANK") == {"XU100", "XBANK"}


@real
def test_peer_data_of_reserved_stock_is_caught():
    """PGSUS (eğitim, tek hisseli) makro sorusu grup medyanında THYAO taşır -> sızıntı."""
    p = gen.Params("macro_relation", ticker="PGSUS", end="2025-12-31", pool="fz5")
    conv = gen.run(p, "x")
    assert "THYAO" in sp.leaks(conv, sp.SPLITS["train"])


@real
def test_train_sector_example_is_clean():
    p = gen.Params("sector_catch_up", group="TELEKOM", end="2025-12-31", pool="fz5")
    conv = gen.run(p, "x")
    assert sp.leaks(conv, sp.SPLITS["train"]) == []
    assert sp.leaks(conv, sp.SPLITS["val"])  # aynı örnek doğrulama bölümünde sızıntıdır
