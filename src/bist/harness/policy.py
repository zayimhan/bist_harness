"""Tekrar politikası ve araç izinleri (docs/harness_design.md §4).

Durum başına tek düzeltme hakkı: ilk geçersiz çağrıdan (argümanla düzeltilebilen araç hatası:
INVALID_PARAMS, INVALID_RANGE, INSUFFICIENT_DATA; izin dışı araç, aynı argümanla tekrar, araç yerine
serbest metin) sonra durum bir kez daha verilir; ikinci geçersiz
çağrıda durum başarısız olur. Aynı argümanla tekrar ve izin dışı araç çalıştırılmaz.
Geçersiz çağrılar PDF §30 "Invalid tool-call rate" metriğine sayılır.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date, timedelta

from bist.harness.plans import ModelState

OK, RETRY, FAILED = "ok", "retry", "failed"
TOOL_NOT_ALLOWED = "TOOL_NOT_ALLOWED"
REPEATED_ARGUMENTS = "REPEATED_ARGUMENTS"
INVALID_PARAMS = "INVALID_PARAMS"
TEXT_INSTEAD_OF_CALL = "TEXT_INSTEAD_OF_CALL"
# Modelin argümanla düzeltebileceği araç hataları (2026-11-25 kararı; base_v3 S5-tr: dar dönem ->
# INSUFFICIENT_DATA). Diğer araç hataları (ör. LOOK_AHEAD, NO_PEER_GROUP) tekrar hakkı vermez.
RETRYABLE = (INVALID_PARAMS, "INVALID_RANGE", "INSUFFICIENT_DATA")


def retry_code(envelope: dict) -> str | None:
    """Zarfta tekrar hakkı veren hata kodu (yoksa None)."""
    codes = {w["code"] for w in envelope.get("warnings", [])}
    return next((c for c in RETRYABLE if c in codes), None)


def normalize_context(
    spec: ModelState, tool: str, arguments: dict, as_of: str
) -> tuple[dict, dict | None]:
    """Bağlam çağrısında start'ı as_of − gün yapar: (çalıştırılacak argümanlar, değişiklik kaydı).

    Yalnız durumun `context_start` listesindeki araçlar (hipotezi sınamayan bağlam çağrıları;
    ör. technical_reversal'da güncel teknik durum). Değişiklik yoksa kayıt None. Modelin mesajdaki
    çağrısı değişmez; kayıt karar günlüğüne `harness_normalized` olarak yazılır (docs/harness.md).
    """
    days = dict(spec.context_start).get(tool)
    if days is None:
        return arguments, None
    start = (date.fromisoformat(as_of) - timedelta(days=days)).isoformat()
    if arguments.get("start") == start:
        return arguments, None
    record = {"start": {"model": arguments.get("start"), "harness": start,
                        "rule": f"as_of - {days} gün (bağlam çağrısı)"}}  # fmt: skip
    return {**arguments, "start": start}, record


def canonical(arguments: dict) -> str:
    """Argüman karşılaştırması: anahtar sıralı, None değerler atılmış JSON."""
    clean = {k: v for k, v in (arguments or {}).items() if v is not None}
    return json.dumps(clean, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


@dataclass
class StateAttempts:
    """Bir model durumunun çağrı geçmişi."""

    spec: ModelState
    retry_left: int = 1
    tried: dict[str, set[str]] = field(default_factory=dict)  # araç -> geçersiz argümanlar
    successes: int = 0
    invalid: list[str] = field(default_factory=list)  # geçersiz çağrı kodları (metrik)
    status: str = "open"  # open | done | failed

    def precheck(self, tool: str, arguments: dict) -> str | None:
        """Çalıştırmadan önce: None (çalıştır) veya ret kodu."""
        if tool not in self.spec.tools:
            return TOOL_NOT_ALLOWED
        if canonical(arguments) in self.tried.get(tool, set()):
            return REPEATED_ARGUMENTS
        return None

    def invalid_call(
        self, code: str, tool: str | None = None, arguments: dict | None = None
    ) -> str:
        """Geçersiz çağrı: RETRY (hak vardı, durum yeniden verilir) veya FAILED."""
        self.invalid.append(code)
        if tool is not None and code in RETRYABLE:
            self.tried.setdefault(tool, set()).add(canonical(arguments or {}))
        if self.retry_left and code != REPEATED_ARGUMENTS:
            self.retry_left -= 1
            return RETRY
        self.status = "failed"
        return FAILED

    def result(self, tool: str, arguments: dict, envelope: dict) -> str:
        """Çalıştırılan çağrının sonucu: OK, RETRY veya FAILED."""
        code = retry_code(envelope)
        if code:
            return self.invalid_call(code, tool, arguments)
        self.successes += 1
        if self.successes >= self.spec.max_calls:
            self.status = "done"
        return OK

    def finish(self) -> None:
        """Model TAMAM yazdı (max_calls > 1 durumunda)."""
        self.status = "done" if self.successes else "failed"
