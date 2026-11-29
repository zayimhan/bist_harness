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


# --- Arayüz ayrıklığı (docs/ui_design.md): çekirdek arayüz paketlerini import etmez ---------------
REPO = SRC.parents[1]
UI_PREFIXES = ("bist.ui", "fastapi", "uvicorn", "starlette")
CORE_DIRS = [*(p for p in SRC.iterdir() if p.is_dir() and p.name not in ("ui", "__pycache__")),
             REPO / "eval", REPO / "research", REPO / "finetune"]  # fmt: skip


def test_core_does_not_import_ui():
    violations = [
        f"{path.relative_to(REPO)}: {module}"
        for folder in CORE_DIRS
        for path in folder.rglob("*.py")
        for module in _imported_modules(path)
        if module.startswith(UI_PREFIXES)
    ]
    assert not violations, "Çekirdek arayüz paketine bağımlı:\n" + "\n".join(violations)


BLOCK_UI = """
import importlib, importlib.abc, pkgutil, sys
class Block(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in ("fastapi", "uvicorn", "starlette") or name.startswith("bist.ui"):
            raise ImportError(f"[ui] ekstrası yokmuş gibi: {name}")
sys.meta_path.insert(0, Block())
import bist
for m in pkgutil.walk_packages(bist.__path__, "bist."):
    if not m.name.startswith(("bist.ui", "bist.pipeline")):
        importlib.import_module(m.name)
from bist.harness import cli
try:
    cli.main(["--help"])
except SystemExit as e:
    assert e.code == 0
print("ok")
"""


def test_core_and_bist_ask_work_without_ui_extra():
    """[ui] ekstrası (fastapi, uvicorn) ve bist.ui yokmuş gibi: tüm çekirdek modüller yüklenir,
    bist-ask çalışır. Çekirdek testleri de arayüz testleri olmadan geçer (arayüz testleri
    `pytest.importorskip("fastapi")` ile atlanır)."""
    import subprocess
    import sys

    out = subprocess.run([sys.executable, "-c", BLOCK_UI], capture_output=True, text=True,
                         cwd=REPO, check=False)  # fmt: skip
    assert out.returncode == 0 and out.stdout.strip().endswith("ok"), out.stderr[-2000:]


def test_ui_uses_only_harness():
    """bist.ui yalnız harness'i (ve config'i) çağırır; araç/veri katmanına doğrudan erişmez,
    zarflar karar günlüğünden okunur."""
    allowed = ("bist.harness", "bist.config", "bist.ui")
    violations = [
        f"{path.relative_to(SRC)}: {module}"
        for path in (SRC / "ui").rglob("*.py")
        for module in _imported_modules(path)
        if (
            module.startswith("bist.")
            and not module.startswith(tuple(f"{a}." for a in allowed))
            and module not in allowed
        )
        or module.startswith(FORBIDDEN_PREFIXES)
    ]
    assert not violations, f"bist.ui izin verilmeyen import: {violations}"
