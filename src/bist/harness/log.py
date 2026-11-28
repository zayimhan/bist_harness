"""Karar günlüğü, replay ve analysis_id ile kanıt paketi (PDF §28; docs/harness_design.md §5).

Depo: `logs/<analysis_id>/` (Git dışı)
    log.json        §28 alanları: soru, router, sürümler, durum izi, çağrılar, gate, cevaplar,
                    doğrulama, insan incelemesi, süreler
    messages.json   modele giden tam mesajlar
    envelopes/E<n>.json  tam zarflar (deterministik `to_json`)
`replay(analysis_id)` kayıtlı her araç çağrısını yeniden çalıştırıp zarfı bayt bayt karşılaştırır;
router, RISK_GATE ve doğrulayıcıyı kayıtlı cevaplar üzerinde yeniden koşar. Model yeniden
çağrılmaz.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import date
from pathlib import Path

from bist.harness import format as fm
from bist.harness.params import extract_params
from bist.harness.plans import PLANS
from bist.harness.risk_gate import risk_gate
from bist.harness.router import route
from bist.harness.templates import PARTIAL_UNSUPPORTED
from bist.harness.validator import validate
from bist.tools import call_tool, to_json
from bist.tools.compare import compare_strategies
from bist.tools.core.evidence import build_evidence_bundle

ROOT = Path(__file__).resolve().parents[3]
LOGS = ROOT / "logs"
HARNESS_DIR = Path(__file__).resolve().parent


def procedural_version() -> str:
    """Planlar, politika, doğrulayıcı, biçim ve istem metinlerinin SHA-256'sı (§24)."""
    digest = hashlib.sha256()
    for path in sorted([*HARNESS_DIR.glob("*.py"), *HARNESS_DIR.glob("prompts/*.txt")]):
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def git_commit() -> str | None:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True
        )
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def data_fingerprint(records: list[tuple[str, dict]]) -> str:
    sources = sorted(
        {
            (s["dataset"], s["key"], s.get("manifest_sha256") or "")
            for _, env in records
            for s in env.get("sources") or []
        }
    )
    return hashlib.sha256(json.dumps(sources).encode()).hexdigest()


def analysis_id(result: dict, meta: dict, seq: int = 0) -> str:
    key = json.dumps(
        [result["question"], result["setup"], meta.get("model"), meta.get("commit"), seq],
        ensure_ascii=False,
    )
    return f"{date.today():%Y%m%d}-{hashlib.sha256(key.encode()).hexdigest()[:8]}"


def write(result: dict, meta: dict, root: Path = LOGS) -> str:
    """Koşu sonucunu günlüğe yazar; analysis_id döner (aynı kimlik varsa sıra no artar)."""
    meta = {
        "format": result.get("format", fm.FORMAT_VERSION),
        "system": fm.SYSTEM_VERSION,
        "procedural_version": procedural_version(),
        "commit": git_commit(),
        **meta,
    }
    seq = 0
    while (root / (aid := analysis_id(result, meta, seq))).exists():
        seq += 1
    folder = root / aid
    (folder / "envelopes").mkdir(parents=True)
    for eid, env in result["_store"]:
        (folder / "envelopes" / f"{eid}.json").write_text(to_json(env) + "\n", encoding="utf-8")
    log = {
        "analysis_id": aid,
        "analysis_date": result["as_of"],
        "meta": meta,
        "data_fingerprint": data_fingerprint(result["_store"]),
        **{k: v for k, v in result.items() if k not in ("messages", "_store")},
        "news_and_speech": "kapsam dışı (§16, veri yok)",
    }
    (folder / "log.json").write_text(
        json.dumps(log, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    (folder / "messages.json").write_text(
        json.dumps(result["messages"], ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    return aid


def load(aid: str, root: Path = LOGS) -> tuple[dict, list[dict], list[tuple[str, dict]]]:
    folder = root / aid
    if not folder.exists():
        raise KeyError(f"UNKNOWN_ANALYSIS: {aid}")
    log = json.loads((folder / "log.json").read_text(encoding="utf-8"))
    messages = json.loads((folder / "messages.json").read_text(encoding="utf-8"))
    records = [
        (e["eid"], json.loads((folder / "envelopes" / f"{e['eid']}.json").read_text("utf-8")))
        for e in log["envelopes"]
    ]
    return log, messages, records


def replay(aid: str, root: Path = LOGS) -> dict:
    """Araç zarflarını yeniden üretir ve kayıtlı kararları yeniden hesaplar."""
    log, messages, records = load(aid, root)
    stored = {eid: env for eid, env in records}
    mismatches = []
    for call in [*log["harness_calls"], *log["calls"]]:
        eid, name = call.get("eid"), call.get("tool") or call.get("name")
        if not eid:
            continue  # çalıştırılmayan çağrı (izin dışı, aynı argüman)
        if name == "compare_strategies":
            fresh = json.loads(to_json(compare_strategies(**call["arguments"])))
            same = fresh == stored[eid]["result"]
        else:
            same = json.loads(to_json(call_tool(name, call["arguments"]))) == stored[eid]
        if not same:
            mismatches.append(f"{eid} {name}: zarf farklı")
    r = route(log["question"], log["as_of"])
    if r.as_dict() != log["route"]:
        mismatches.append("router farklı")
    if log.get("interrupted"):  # A1: yarım koşu; yalnız zarflar ve router karşılaştırılır
        return {"analysis_id": aid, "replay_ok": not mismatches, "mismatches": mismatches}
    asked = extract_params(log["question"], r.question_type).get("horizons")
    whole = [c for c in r.unsupported_requests if c not in PARTIAL_UNSUPPORTED]
    effective = "out_of_scope" if r.unsupported or whole else (r.plan or r.question_type)
    gate = risk_gate(PLANS[effective].question_type, records, r.advice_requested,
                     log["failed_states"])  # fmt: skip
    if gate != log["gate"]:
        mismatches.append("RISK_GATE farklı")
    for i, (answer, stored_check) in enumerate(
        zip(log["answers"], log["validations"], strict=True)
    ):
        allowed = allowed_before_answer(messages, i)
        check = validate(answer, records, gate, allowed, log["as_of"], log.get("lang", "tr"),
                         asked, r.question_type != "fundamental_reaction")  # fmt: skip
        check = {**check, **({"info": check["info"]} if check["info"] else {})}
        if {k: check[k] for k in stored_check} != stored_check:
            mismatches.append(f"doğrulama {i + 1} farklı")
    return {"analysis_id": aid, "replay_ok": not mismatches, "mismatches": mismatches}


def allowed_before_answer(messages: list[dict], i: int) -> str:
    """Koşudaki gibi: i. cevaptan (0'dan) önceki kullanıcı mesajları (soru, harness); [DÜZELT]
    mesajı izinli metne girmez (2026-11-29)."""
    texts, answers, explained = [], 0, False
    for m in messages:
        if m["role"] == "user":
            if not fm.is_correction(m["content"]):
                texts.append(m["content"])
            explained |= "GENERATE_EXPLANATION" in m["content"]
        elif explained and m["role"] == "assistant" and not m.get("tool_calls"):
            if answers == i:
                break
            answers += 1
    return "\n".join(texts)


def evidence(aid: str, root: Path = LOGS) -> dict:
    """build_evidence_bundle(analysis_id): kayıtlı zarflar ve teslim edilen cevap üzerinden."""
    log, messages, records = load(aid, root)
    allowed = "\n".join(
        m["content"] for m in messages if m["role"] == "user" and not fm.is_correction(m["content"])
    )
    envelopes = [env for _, env in records]
    return build_evidence_bundle(envelopes, log["delivered"], allowed, log.get("lang", "tr"))


def add_review(aid: str, decision: str, reason: str, root: Path = LOGS) -> dict:
    """HUMAN_REVIEW (§27): insan kararı günlüğe eklenir (ACCEPT | MODIFY | REJECT)."""
    if decision not in ("ACCEPT", "MODIFY", "REJECT"):
        raise ValueError("karar ACCEPT, MODIFY veya REJECT olmalı")
    path = root / aid / "log.json"
    log = json.loads(path.read_text(encoding="utf-8"))
    log["human_review"] = {"status": decision, "reason": reason, "date": f"{date.today()}"}
    path.write_text(json.dumps(log, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return log["human_review"]
