"""Model–biçim eşlemesi (tek tanım yeri; docs/ui_design.md §4).

Her model, ince ayarda gördüğü harness biçimiyle koşulur: bist-ft fmt_v2 verisiyle, bist-ft2 fmt_v3
verisiyle eğitildi; temel model değerlendirmelerde fmt_v2 ile ölçüldü. Bilinmeyen model varsayılana
düşmez, açık hata verir (yanlış biçimle sessiz koşu ölçümü bozar). Elle seçim:
`resolve_format(model, override)`, CLI ve eval betiklerinde `--format`.

Kullananlar: bist-ask (cli), eval betikleri, bist-ui. Engine'in kendi varsayılanı (`fmt`
parametresi) değişmez; betikli öğretmen koşuları biçimi açıkça verir.
"""

from __future__ import annotations

from bist.harness import format as fm
from bist.harness.llm import BASE_MODEL

MODEL_FORMATS = {
    "bist-ft": fm.FORMAT_V2,
    "bist-ft2": fm.FORMAT_V3,
    BASE_MODEL: fm.FORMAT_V2,
}


class UnknownModelError(ValueError):
    """Modelin biçimi tanımlı değil (MODEL_FORMATS'a ekle ya da --format ver)."""


def canonical(model: str) -> str:
    """Ollama adı: ":latest" etiketi atılır (bist-ft:latest -> bist-ft)."""
    return model[: -len(":latest")] if model.endswith(":latest") else model


def format_for(model: str) -> str:
    name = canonical(model)
    if name not in MODEL_FORMATS:
        known = ", ".join(sorted(MODEL_FORMATS))
        raise UnknownModelError(
            f"'{model}' için harness biçimi tanımlı değil (tanımlı: {known}); "
            f"bist.harness.models.MODEL_FORMATS'a ekle ya da --format ile ver "
            f"({', '.join(fm.FORMATS)})"
        )
    return MODEL_FORMATS[name]


def resolve_format(model: str, override: str | None = None) -> str:
    """Modelin tanımlı biçimi; elle biçim yalnız eşlemede olmayan model için. Tanımlı modelde
    farklı biçim hata verir (ör. bist-ft2 fmt_v3 dışında hiçbir koşuya girmez)."""
    if override is None:
        return format_for(model)
    if override not in fm.FORMATS:
        raise ValueError(f"biçim {override}; geçerli: {', '.join(fm.FORMATS)}")
    mapped = MODEL_FORMATS.get(canonical(model))
    if mapped is not None and mapped != override:
        raise ValueError(f"'{model}' yalnız {mapped} ile koşar (elle verilen: {override})")
    return override


def require_harness(model: str) -> None:
    """Harness'siz koşu (ör. eval/run_model_eval.py) harness biçimi veremez: fmt_v3 ile eğitilen
    model orada koşmaz."""
    if MODEL_FORMATS.get(canonical(model)) == fm.FORMAT_V3:
        raise ValueError(f"'{model}' yalnız harness ({fm.FORMAT_V3}) ile koşar")
