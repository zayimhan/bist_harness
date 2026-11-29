"""bist-ui derlenmiş ön yüzü (src/bist/ui/static, Git'te): kaynakla güncel, dışarıya adres yok,
modelden bağımsız (ön yüz ve arka uç kodunda model, durum, araç, etiket adı sabit kodlanmamış)."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "ui"
STATIC = ROOT / "src" / "bist" / "ui" / "static"
SOURCE_FILES = [
    "index.html",
    "package.json",
    "package-lock.json",
    "tsconfig.json",
    "vite.config.ts",
]
# İstenmeyen ama zararsız dizeler: XML/SVG ad alanları, React hata adresi, lisans yorumu.
ALLOWED_URLS = ("http://www.w3.org/", "https://react.dev/errors", "https://tailwindcss.com")


def sources_sha256() -> tuple[str, int]:
    """ui/scripts/build-info.mjs ile aynı: göreli yol + satır sonu normalize içerik."""
    paths = [*(UI / f for f in SOURCE_FILES), *(p for p in (UI / "src").rglob("*") if p.is_file())]
    rels = sorted(p.relative_to(UI).as_posix() for p in paths)
    digest = hashlib.sha256()
    for rel in rels:
        digest.update((rel + "\n").encode())
        digest.update((UI / rel).read_bytes().decode("utf-8").replace("\r\n", "\n").encode())
    return digest.hexdigest(), len(rels)


def test_static_build_is_current():
    info = json.loads((STATIC / "build_info.json").read_text("utf-8"))
    sha, n = sources_sha256()
    assert (info["sources_sha256"], info["files"]) == (sha, n), (
        "ön yüz build'i eski: ui/ içinde `npm run build` çalıştır"
    )


def test_static_has_no_external_urls():
    found = set()
    for path in STATIC.rglob("*"):
        if path.suffix in (".js", ".css", ".html", ".json"):
            for url in re.findall(r"https?://[^\s\"'`)<>]+", path.read_text("utf-8")):
                if not url.startswith(ALLOWED_URLS):
                    found.add(url)
    assert not found, sorted(found)[:10]


def _fixed_names() -> set[str]:
    from bist.harness.llm import BASE_MODEL, DEFAULT_MODEL
    from bist.harness.models import MODEL_FORMATS
    from bist.harness.plans import PLANS
    from bist.tools import to_ollama_tools

    names = {t["function"]["name"] for t in to_ollama_tools(compact=True)}
    names |= {s.name for plan in PLANS.values() for s in plan.states}
    names |= {*MODEL_FORMATS, BASE_MODEL, DEFAULT_MODEL, "check_data_quality", "compare_strategies"}
    names |= {"WATCH", "INVESTIGATE", "REJECT_SIGNAL", "ENTITY_MISMATCH", "INVALID_PARAMS"}
    names |= {"REPEATED_ARGUMENTS", "PASS_WITH_WARNINGS", "ANALYSIS_UNSAFE", "LOW_SAMPLE"}
    return names


@pytest.mark.parametrize(
    "folder", ["ui/src/app", "ui/src/data", "ui/src/components", "src/bist/ui"]
)
def test_ui_code_has_no_fixed_model_state_tool_names(folder):
    names = _fixed_names()
    hits = []
    for path in (ROOT / folder).rglob("*"):
        if path.suffix not in (".ts", ".tsx", ".py") or "static" in path.parts:
            continue
        text = path.read_text("utf-8")
        hits += [
            f"{path.name}: {n}"
            for n in names
            if re.search(rf"(?<![\w-]){re.escape(n)}(?![\w-])", text)
        ]
    assert not hits, hits
