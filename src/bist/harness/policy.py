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

from bist.analytics.calendar_patterns import default_condition_days
from bist.harness.plans import ModelState

OK, RETRY, FAILED = "ok", "retry", "failed"
TOOL_NOT_ALLOWED = "TOOL_NOT_ALLOWED"
REPEATED_ARGUMENTS = "REPEATED_ARGUMENTS"
INVALID_PARAMS = "INVALID_PARAMS"
TEXT_INSTEAD_OF_CALL = "TEXT_INSTEAD_OF_CALL"
ENTITY_MISMATCH = "ENTITY_MISMATCH"
# Araç varsayılanları (verilmeyen alan): get_macro_context `fx` (tools/macro_context.py),
# calculate_fundamental_change `improvement` (tools/fundamentals.py ChangeParams).
DEFAULT_FX = "usdtry"
DEFAULT_IMPROVEMENT = "ebitda_margin"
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


def _pattern_matches(given: dict | None, expected: dict) -> bool:
    """Örüntü uyumu: tür ve sorunun belirlediği alanlar (ufuklar ve m varsayılanı serbest)."""
    given = given if isinstance(given, dict) else {}
    if given.get("type") != expected["type"]:
        return False
    if expected["type"] == "week_sequence":
        signs = str(given.get("signs", "")).strip().upper()
        if signs != expected["signs"]:
            return False
        days = given.get("condition_days") or default_condition_days(signs)
        return days == (expected.get("condition_days") or default_condition_days(signs))
    if expected["type"] == "streak_reversal":
        if given.get("direction", "down") != expected.get("direction", "down"):
            return False
        if given.get("n", 3) != expected["n"]:
            return False
        return "m" not in expected or given.get("m", 2) == expected["m"]
    if expected["type"] == "large_move_reversal":
        return float(given.get("threshold_pct", 3.0)) == float(expected["threshold_pct"])
    return True


def _given(field: str, arguments: dict):
    """Aracın verilmeyen alan için kullandığı varsayılan (karşılaştırma bunun üzerinden)."""
    defaults = {"fx": DEFAULT_FX, "improvement": DEFAULT_IMPROVEMENT}
    return arguments.get(field) or defaults.get(field)


PERIOD_FIELDS = ("in_sample", "out_of_sample")
NO_PERIOD = "-"  # mismatched_fields değeri: alan verilmemeli


def _period(value) -> tuple[str, str] | None:
    if not isinstance(value, dict) or not value:
        return None
    return str(value.get("start")), str(value.get("end"))


def mismatched_fields(fields, arguments: dict, expected: dict) -> list[tuple[str, str]]:
    """(alan, sorudaki değer metni): denetlenen alanlardan sorudakiyle çelişenler."""
    out = []
    for name in fields:
        want = expected.get(name)
        if want is None:
            continue
        if name == "pattern":
            if _pattern_matches(arguments.get("pattern"), want):
                continue
            out.append((name, json.dumps(want, ensure_ascii=False)))
        elif name in PERIOD_FIELDS:  # A3: {} = verilmemeli (soruda örneklem dışı yok)
            # in_sample hiç verilmediyse araç INVALID_PARAMS döndürür (zorunlu alan; mevcut
            # tekrar politikası); dönem denetimi yalnız modelin verdiği ayrımı karşılaştırır.
            if "in_sample" not in arguments:
                continue
            if _period(arguments.get(name)) != _period(want):
                out.append((name, json.dumps(want, ensure_ascii=False) if want else NO_PERIOD))
        elif want == {}:  # B3: alan verilmemeli (ör. nearest_macro'da ticker, fx)
            if arguments.get(name) not in (None, {}, [], ""):
                out.append((name, NO_PERIOD))
        elif name == "tickers":
            if sorted(arguments.get(name) or []) != sorted(want):
                out.append((name, json.dumps(sorted(want))))
        elif _given(name, arguments) != want:
            out.append((name, str(want)))
    return out


def entity_mismatch(
    spec: ModelState, tool: str, arguments: dict, expected: dict, lang: str = "tr"
) -> str | None:
    """Sınama çağrısı sorudaki varlıkla çelişiyorsa düzeltme metni, yoksa None.

    Çelişen çağrı çalıştırılmaz (ENTITY_MISMATCH). expected: sorudan bulunanlar — ticker
    (router'ın tek hissesi), fx (`router.fx_of`), pattern / event_type / strategy / improvement
    (`params.extract_params`); bulunmayan alan denetlenmez. Alanlar `spec.entity_check`'ten.
    """
    en = lang == "en"
    fixes = []
    for name, value in mismatched_fields(
        dict(spec.entity_check).get(tool, ()), arguments, expected
    ):
        if value == NO_PERIOD:  # A3: soruda olmayan örneklem dışı dönem uydurulmaz
            fixes.append(f"omit {name}" if en else f"{name} verme")
            continue
        verb = ("use", "kullan") if name == "fx" else ("give", "ver")
        fixes.append(f"{verb[0]} {name}={value}" if en else f"{name}={value} {verb[1]}")
    if not fixes:
        return None
    head = "Conflicts with the entity in the question." if en else "Sorudaki varlıkla çelişiyor."
    return f"{head} {tool}: {'; '.join(fixes)}."


def corrected_call(spec: ModelState, tool: str, arguments: dict, expected: dict) -> dict | None:
    """H4: ENTITY_MISMATCH'te düzeltilmiş çağrının tamamı (modelin argümanları + sorudaki değerler).

    Çelişen alan sorudaki değerle değişir (örüntüde tüm nesne); verilmemesi gereken alan çıkarılır;
    `as_of` harness'indir, yazılmaz. Çelişki yoksa None."""
    fields = mismatched_fields(dict(spec.entity_check).get(tool, ()), arguments, expected)
    if not fields:
        return None
    call = {k: v for k, v in arguments.items() if k != "as_of"}
    for name, value in fields:
        if value == NO_PERIOD:
            call.pop(name, None)
        elif name == "tickers":
            call[name] = sorted(expected[name])
        else:
            call[name] = expected[name]
    return call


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
        if tool is not None and code in (*RETRYABLE, ENTITY_MISMATCH):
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
