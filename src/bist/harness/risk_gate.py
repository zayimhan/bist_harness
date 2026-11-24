"""RISK_GATE: zarflardan gate, izin verilen etiketler ve zorunlu uyarılar (deterministik).

PDF §26 gate çıktıları; etiket kuralı `tools.core.labels` (Faz 4 doğrulayıcısı aynı modülü
kullanır). Tekrar politikasıyla düzeltilmiş geçersiz çağrıların (INVALID_PARAMS) zarfları gate'e
girmez: başarısız denemedir, analiz kanıtı değildir.
"""

from __future__ import annotations

from bist.config import Gate
from bist.tools.core.labels import labels_for

# Kararı etkileyen uyarılar: varsa cevabın "Uyarılar" satırında geçmelidir.
REQUIRED_WARNINGS = (
    "BELOW_MONEY_MARKET",
    "LOW_SAMPLE",
    "COST_ERASES_EDGE",
    "END_CLIPPED",
    "PERIOD_NOT_YET_REPORTED",
    "CORRELATION_NOT_CAUSATION",
)


def _valid(envelope: dict) -> bool:
    return not any(w["code"] == "INVALID_PARAMS" for w in envelope.get("warnings", []))


def risk_gate(question_type: str, records: list[tuple[str, dict]], advice: bool) -> dict:
    """records: (eid, tam zarf) — harness ve model çağrıları, kayıt sırasıyla."""
    valid = [(eid, env) for eid, env in records if _valid(env)]
    envelopes = [env for _, env in valid]
    gate = Gate.worst([env.get("gate", Gate.PASS) for env in envelopes])
    codes = {w["code"] for env in envelopes for w in env.get("warnings", [])}
    eids = [eid for eid, _ in records]
    return {
        "gate": str(gate),
        "eids": f"{eids[0]}–{eids[-1]}" if len(eids) > 1 else (eids[0] if eids else "—"),
        "labels": labels_for(question_type, envelopes, advice_requested=advice),
        "required_warnings": [c for c in REQUIRED_WARNINGS if c in codes],
    }
