"""İnsan incelemesi (PDF §27; docs/ui_design.md §4): karar `harness.log.add_review` ile
`log.json` `human_review` alanına; her karar ve not ayrıca `logs/<aid>/reviews.jsonl`'a **yalnız
ekleme** ile yazılır (önceki satırlar silinmez ve değişmez). İnceleme analizin sonucunu (cevap,
RISK_GATE, doğrulama, zarflar) ve replay'i değiştirmez (tests/test_ui_reviews.py).
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from bist.harness import log as hlog

DECISIONS = ("ACCEPT", "REJECT", "MODIFY")  # harness.log.add_review'ın kabul ettikleri
HISTORY = "reviews.jsonl"


def history(aid: str, root: Path = hlog.LOGS) -> list[dict]:
    path = root / aid / HISTORY
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def add(aid: str, decision: str | None, note: str, root: Path = hlog.LOGS) -> dict:
    """Karar (isteğe bağlı) + not. Karar yoksa yalnız not eklenir, durum değişmez."""
    if not (root / aid / "log.json").exists():
        raise KeyError(f"UNKNOWN_ANALYSIS: {aid}")
    note = (note or "").strip()
    if decision is None and not note:
        raise ValueError("karar ya da not gerekli")
    if decision is not None and decision not in DECISIONS:
        raise ValueError(f"karar {decision}; geçerli: {', '.join(DECISIONS)}")
    status = hlog.add_review(aid, decision, note, root) if decision else None
    entry = {
        "at": datetime.now(UTC).isoformat(timespec="seconds"),
        "decision": decision,
        "note": note,
        "status": (status or {}).get("status"),
    }
    with (root / aid / HISTORY).open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry
