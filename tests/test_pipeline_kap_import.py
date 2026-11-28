from __future__ import annotations

import json

import pandas as pd
import pytest

from bist import config
from bist.pipeline import kap_import
from tests.factories import make_kap_html, make_kap_section

BALANCE = make_kap_section(
    "general_role_210015",
    ["Cari Dönem 31.03.2024", "Önceki Dönem 31.12.2023"],
    [("Nakit ve Nakit Benzerleri", [("5", "5"), ("4", "4")])],
)


@pytest.fixture
def kap_source(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "KAP_DIR", tmp_path / "raw" / "kap")
    monkeypatch.setattr(config, "PROCESSED_DIR", tmp_path / "processed")
    monkeypatch.setattr(config, "UNIVERSE", {"KRDMD": "Steel", "AKBNK": "Banking"})
    source = tmp_path / "FinancialTable" / "2024_1"
    source.mkdir(parents=True)
    for name, nature in [
        ("KRDMA-KRDMB-KRDMD_11_2024_1.xls", "Konsolide Olmayan"),
        ("AKBNK_21_2024_1.xls", "Konsolide"),
        ("AKBNK_22_2024_1.xls", "Konsolide Olmayan"),
        ("GARAN-TGB_31_2024_1.xls", "Konsolide"),  # sepet hissesi
        ("ISATR-ISBTR-ISCTR-ISKUR-TIB_41_2024_1.xls", "Konsolide"),  # sepet, beş kod
        ("TSKB_51_2024_1.xls", "Konsolide"),  # evren ve sepet dışı
    ]:
        (source / name).write_text(make_kap_html([BALANCE], nature=nature), encoding="utf-8")
    return source.parent


def test_copies_universe_and_basket_files_and_builds_statements(kap_source):
    copied = kap_import.copy_universe_files(kap_source)
    assert sorted(p.name for p in copied) == [
        "AKBNK_21_2024_1.xls",
        "AKBNK_22_2024_1.xls",
        "GARAN-TGB_31_2024_1.xls",
        "ISATR-ISBTR-ISCTR-ISKUR-TIB_41_2024_1.xls",
        "KRDMA-KRDMB-KRDMD_11_2024_1.xls",
    ]
    statements = kap_import.build_statements()
    assert set(statements.symbol) == {"AKBNK", "KRDMD", "GARAN", "ISCTR"}
    assert list(statements.columns[:7]) == kap_import.FILE_COLUMNS
    akbnk = statements[statements.symbol == "AKBNK"].groupby("notification_id").consolidated.first()
    assert akbnk.to_dict() == {"21": True, "22": False}

    manifest = json.loads((config.KAP_DIR / "manifest.json").read_text(encoding="utf-8"))
    record = manifest["files"]["2024_1/KRDMA-KRDMB-KRDMD_11_2024_1.xls"]
    assert record["extra"]["symbol"] == "KRDMD"
    assert record["extra"]["codes"] == ["KRDMA", "KRDMB", "KRDMD"]
    assert record["extra"]["published_at"] == "2024-05-22 18:29:38"
    assert "statements.parquet" in manifest["files"]
    assert len(pd.read_parquet(config.KAP_DIR / "statements.parquet")) == len(statements)


def test_file_matching_two_universe_codes_is_rejected(monkeypatch):
    monkeypatch.setattr(config, "UNIVERSE", {"KRDMB": "", "KRDMD": ""})
    with pytest.raises(ValueError, match="birden fazla"):
        kap_import.symbol_of("KRDMA-KRDMB-KRDMD_1_2024_1.xls")
