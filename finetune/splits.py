"""Faz 5 veri bölümleri ve sızıntı denetimi (docs/finetune_design.md b; karar 2026-11-25).

Bölümler hisse, sektör ve analiz tarihine göre ayrıktır. Yalnız değerlendirmeye ayrılan hisseler
(hocanın beş hissesi ve PERAKENDE grubu) hiçbir örnekte ve hiçbir zarfta yer almaz. Ayrılmış hisse
içeren grupların (HAVAYOLU, KIMYA_PETROKIMYA, DEMIR_CELIK) diğer üyeleri yalnız tek hisseli
türlerde kullanılır; bu grupların sektör sorusu yoktur. Tek hisseli bir örneğin zarfı grup
emsallerini taşıyorsa (ör. PGSUS → THYAO) örnek `leaks` ile elenir.

Denetlenen içerik: modelin gördüğü tüm mesajlar (soru, harness ve durum mesajları, araç
görünümleri) ve modelin çağırdığı araçların ve check_data_quality'nin tam zarfları. İstisna:
harness'in strateji önizlemesi (`compare_strategies`) 22 hisselik çalışma evreni üzerinden toplu
istatistik üretir; tam zarfı modele verilmez, model yalnız sembolsüz tek satırı görür (o satır
denetlenir). Bu istisna docs/finetune_design.md'de yazılıdır.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from bist import config

EVAL_ONLY = frozenset({"MAVI", "THYAO", "ASELS", "TUPRS", "EREGL", "BIMAS", "MGROS"})
EVAL_ONLY_GROUPS = frozenset({"PERAKENDE"})
NO_SECTOR_GROUPS = frozenset({"HAVAYOLU", "KIMYA_PETROKIMYA", "DEMIR_CELIK"})
HARNESS_ONLY_TOOLS = frozenset({"compare_strategies"})


@dataclass(frozen=True)
class Split:
    name: str
    sector_groups: tuple[str, ...]
    tickers: tuple[str, ...]  # tek hisseli türler
    dates: tuple[str, ...]

    def allowed_symbols(self) -> frozenset[str]:
        members = {m for g in self.sector_groups for m in config.PEER_GROUPS[g]}
        return frozenset(members | set(self.tickers) | set(config.INDICES))


SPLITS = {
    "train": Split(
        "train",
        ("BANKA", "HOLDING", "TELEKOM", "ELEKTRIK"),
        ("AKBNK", "KCHOL", "TCELL", "TTKOM", "ENJSA", "AKSEN", "EKGYO", "ISMEN", "TRALT", "TURSG",
         "PGSUS", "PETKM", "SASA", "GUBRF", "KRDMD"),
        ("2025-06-30", "2025-12-31", "2026-03-31"),
    ),
    "val": Split("val", ("SAGLIK",), ("MPARK", "ECILC", "CCOLA"), ("2025-09-30",)),
    "test": Split(
        "test",
        ("OTOMOTIV_DAYANIKLI",),
        ("FROTO", "TOASO", "ARCLK", "ENKAI", "OYAKC"),
        ("2026-06-30",),
    ),
}  # fmt: skip

_ALL = sorted(set(config.all_stocks()) | set(config.INDICES), key=len, reverse=True)
SYMBOL = re.compile(r"(?<![A-Z0-9])(" + "|".join(_ALL) + r")(?![A-Z0-9])")


def symbols_in(obj) -> set[str]:
    """JSON'a çevrilen içerikte geçen evren/sepet/endeks sembolleri (sources yolları dahil)."""
    return set(SYMBOL.findall(json.dumps(obj, ensure_ascii=False)))


def example_content(conversation: dict) -> list:
    """Denetlenen içerik: modelin gördüğü mesajlar + harness-only olmayan tam zarflar."""
    envelopes = [env for _, env in conversation.get("_store", [])
                 if env.get("tool") not in HARNESS_ONLY_TOOLS]  # fmt: skip
    return [conversation["messages"], envelopes]


def leaks(conversation: dict, split: Split) -> list[str]:
    """Bölüm dışı ya da yalnız değerlendirme sembolleri (boş: sızıntı yok)."""
    found = symbols_in(example_content(conversation))
    bad = sorted((found & EVAL_ONLY) | (found - split.allowed_symbols()))
    return bad


def check_layout() -> list[str]:
    """Bölüm tanımının kendisi tutarlı mı (boş: tutarlı)."""
    problems = []
    names = list(SPLITS.values())
    for i, a in enumerate(names):
        if a.allowed_symbols() & EVAL_ONLY:
            problems.append(f"{a.name}: yalnız değerlendirme hissesi")
        if set(a.sector_groups) & (EVAL_ONLY_GROUPS | NO_SECTOR_GROUPS):
            problems.append(f"{a.name}: sektör sorusu yasak grup")
        for b in names[i + 1 :]:
            stocks_a = a.allowed_symbols() - set(config.INDICES)
            stocks_b = b.allowed_symbols() - set(config.INDICES)
            if stocks_a & stocks_b:
                problems.append(f"{a.name}/{b.name} hisse kesişimi {sorted(stocks_a & stocks_b)}")
            if set(a.dates) & set(b.dates):
                problems.append(f"{a.name}/{b.name} tarih kesişimi")
    if any(config.ANALYSIS_DATE in s.dates for s in names):
        problems.append("hocanın analiz tarihi bir bölümde")
    return problems
