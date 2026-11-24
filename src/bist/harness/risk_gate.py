"""RISK_GATE: zarflardan gate, izin verilen etiketler ve zorunlu uyarılar (deterministik).

PDF §26 gate çıktıları; etiket kuralı `tools.core.labels` (Faz 4 doğrulayıcısı aynı modülü
kullanır). Tekrar politikasıyla düzeltilmiş geçersiz çağrıların (policy.RETRYABLE: INVALID_PARAMS,
INVALID_RANGE, INSUFFICIENT_DATA) zarfları gate'e girmez: başarısız denemedir, analiz kanıtı
değildir; düzeltilemezse durum başarısız olur ve gate ANALYSIS_UNSAFE'tir.
"""

from __future__ import annotations

from bist.config import Gate
from bist.harness.policy import retry_code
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


def _labels(question_type, envelopes, advice, failed_states) -> dict:
    labels = labels_for(question_type, envelopes, advice_requested=advice)
    if failed_states:  # zarflar başarılı olsa da zorunlu durum düştü
        labels = labels_for(
            question_type,
            [*envelopes, {"tool": "harness", "gate": "ANALYSIS_UNSAFE", "warnings": []}],
            advice_requested=advice,
        )
        labels["reasons"] = [f"zorunlu durum başarısız: {', '.join(failed_states)}"]
    return labels


def _valid(envelope: dict) -> bool:
    return retry_code(envelope) is None


def risk_gate(
    question_type: str,
    records: list[tuple[str, dict]],
    advice: bool,
    failed_states: list[str] | None = None,
) -> dict:
    """records: (eid, tam zarf) — harness ve model çağrıları, kayıt sırasıyla.

    failed_states: tekrar hakkı biten zorunlu durumlar; varsa gate ANALYSIS_UNSAFE (PDF §23:
    zorunlu durum atlanamaz, başarısızlık güvenli başarısızlıktır).
    """
    valid = [(eid, env) for eid, env in records if _valid(env)]
    envelopes = [env for _, env in valid]
    statuses = [env.get("gate", Gate.PASS) for env in envelopes]
    if failed_states:
        statuses.append(Gate.ANALYSIS_UNSAFE)
    gate = Gate.worst(statuses)
    codes = {w["code"] for env in envelopes for w in env.get("warnings", [])}
    eids = [eid for eid, _ in records]
    return {
        "gate": str(gate),
        "eids": f"{eids[0]}–{eids[-1]}" if len(eids) > 1 else (eids[0] if eids else "—"),
        "labels": _labels(question_type, envelopes, advice, failed_states),
        "required_warnings": [c for c in REQUIRED_WARNINGS if c in codes],
    }
