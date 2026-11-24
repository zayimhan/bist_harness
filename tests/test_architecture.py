"""Mimari kural: çevrimdışı katmanlar internete çıkan koda bağımlı olamaz.

docs/architecture.md'deki bağımlılık kuralının otomatik denetimi.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src" / "bist"
OFFLINE_PACKAGES = ["datastore", "analytics", "tools", "harness"]
FORBIDDEN_PREFIXES = ("bist.pipeline", "yfinance", "requests", "urllib", "httpx", "socket")


def _imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
    return modules


@pytest.mark.parametrize("package", OFFLINE_PACKAGES)
def test_offline_packages_do_not_import_network_code(package):
    violations = [
        f"{path.relative_to(SRC)}: {module}"
        for path in (SRC / package).rglob("*.py")
        for module in _imported_modules(path)
        if module.startswith(FORBIDDEN_PREFIXES)
    ]
    assert not violations, "Çevrimdışı katman ağ koduna bağımlı:\n" + "\n".join(violations)


def test_analytics_is_pure():
    """analytics yalnız hesap yapar: veri okuyan ve üst katman paketlerini import etmez."""
    forbidden = ("bist.datastore", "bist.tools", "bist.harness", "bist.pipeline")
    violations = [
        f"{path.relative_to(SRC)}: {module}"
        for path in (SRC / "analytics").rglob("*.py")
        for module in _imported_modules(path)
        if module.startswith(forbidden)
    ]
    assert not violations, f"analytics saf değil: {violations}"


def test_research_imports_only_bist_tools():
    """research/ yalnız bist.tools'u kullanır (sayılar araç zarflarından gelir)."""
    research = SRC.parents[1] / "research"
    local = {p.stem for p in research.glob("*.py")}
    violations = [
        f"{path.name}: {module}"
        for path in research.glob("*.py")
        for module in _imported_modules(path)
        if module.startswith("bist")
        and not module.startswith("bist.tools")
        or module.startswith(FORBIDDEN_PREFIXES)
        or (module.split(".")[0] not in local and module.startswith(("pandas", "numpy")))
    ]
    assert not violations, f"research/ izin verilmeyen import: {violations}"
