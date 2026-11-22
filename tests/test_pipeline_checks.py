from __future__ import annotations

import shutil

import pandas as pd
import pytest

from bist import config
from bist.pipeline import checks
from bist.pipeline.manifest import FileRecord, sha256_of, update_manifest

Gate = config.Gate
REAL_REFERENCE = config.REFERENCE_DIR


def test_worst_gate_follows_declaration_order():
    assert checks.worst([Gate.PASS, Gate.INVESTIGATE, "PASS_WITH_WARNINGS"]) == Gate.INVESTIGATE
    assert checks.worst([]) == Gate.PASS


@pytest.fixture
def manifests(tmp_path, monkeypatch):
    for name, attr in [
        ("prices", "PRICE_DIR"),
        ("actions", "ACTIONS_DIR"),
        ("macro", "MACRO_DIR"),
        ("kap", "KAP_DIR"),
    ]:
        folder = tmp_path / name
        folder.mkdir()
        monkeypatch.setattr(config, attr, folder)
    return tmp_path


def _freeze(folder, key, file_name, content):
    path = folder / file_name
    path.write_text(content, encoding="utf-8")
    record = FileRecord("test", 1, "", "", sha256_of(path), "", {})
    update_manifest(folder, key, record)
    return path


def test_integrity_detects_changed_and_missing_files(manifests):
    _freeze(manifests / "prices", "AAA", "AAA.parquet", "a")
    changed = _freeze(manifests / "kap", "2024_1/X_1_2024_1.xls", "X.xls", "b")
    (manifests / "kap" / "2024_1").mkdir()
    shutil.move(changed, manifests / "kap" / "2024_1" / "X_1_2024_1.xls")
    assert checks.integrity().status == Gate.PASS

    (manifests / "kap" / "2024_1" / "X_1_2024_1.xls").write_text("değişti", encoding="utf-8")
    (manifests / "prices" / "AAA.parquet").unlink()
    result = checks.integrity()
    assert result.status == Gate.HARD_BLOCK
    assert set(result.table["state"]) == {"missing", "mismatch"}


@pytest.fixture
def reference(tmp_path, monkeypatch):
    folder = tmp_path / "reference"
    shutil.copytree(REAL_REFERENCE, folder)
    monkeypatch.setattr(config, "REFERENCE_DIR", folder)
    return folder


def test_reference_tables_pass_and_detect_broken_values(reference):
    assert checks.reference_tables().status != Gate.HARD_BLOCK
    rates = pd.read_csv(reference / "policy_rate_decisions.csv")
    rates.loc[0, "rate"] = 150
    rates.to_csv(reference / "policy_rate_decisions.csv", index=False)
    result = checks.reference_tables()
    assert result.status == Gate.HARD_BLOCK
    assert any("oran 0-100" in w for w in result.warnings)


def test_reference_tables_reject_unknown_ias29_value(reference):
    path = reference / "ias29.csv"
    path.write_text(path.read_text(encoding="utf-8").replace(",True,", ",Evet,", 1), "utf-8")
    assert checks.reference_tables().status == Gate.HARD_BLOCK
