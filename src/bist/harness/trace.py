"""İz kaydı dışa aktarma (docs/trace_schema.md): karar günlüğünden tek JSON.

    bist-export-trace <analysis_id>                  # traces/<analysis_id>.json
    bist-export-trace <analysis_id> --out yol.json

Kaynaklar: `logs/<analysis_id>/` (log.json, messages.json, envelopes/), model kökeni
`data/reference/model_provenance.json` ve yerel Ollama (`/api/show`: modelfile'daki GGUF blob'u
SHA-256'sı, `/api/tags`: model digest'i; Ollama kapalıysa bu alanlar null ve nedeni yazılır).
Şema `SCHEMA` (bu modül) ve docs/trace_schema.md; `validate_trace` şemayı denetler.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from bist.harness import format as fm
from bist.harness import log as hlog
from bist.harness.llm import ANSWER_NUM_PREDICT, DEFAULT_OPTIONS
from bist.harness.models import canonical

SCHEMA_VERSION = "bist_trace_v1"
ROOT = hlog.ROOT
PROVENANCE = ROOT / "data" / "reference" / "model_provenance.json"
TRACES = ROOT / "traces"
# Eski günlüklerin teslim kaynağı -> (harness, neden) (docs/harness.md "Dürüstlük sertleştirmesi").
LEGACY_DELIVERED_BY = {"harness_template": "template", "validator_fallback": "validator_fallback",
                       "cancelled": "cancelled"}  # fmt: skip

# Şema: alan -> tip (dict ise iç içe). "?" ile biten tip null olabilir.
SCHEMA: dict = {
    "schema": "str",
    "analysis_id": "str",
    "exported_at": "str",
    "model": {
        "name": "str",
        "harness_format": "str",
        "ollama_digest": "str?",
        "gguf_sha256": "str?",
        "gguf_sha256_registry": "str?",
        "lora_adapter_sha256": "str?",
        "provenance": "dict?",
        "base_model": "dict",
        "ollama_error": "str?",
    },
    "harness": {
        "system_version": "str",
        "procedural_version": "str?",
        "commit": "str?",
        "setup": "str",
        "as_of": "str",
        "lang": "str",
    },
    "timing": {"started_at": "str?", "finished_at": "str?"},
    "ollama_options": {"tool_turns": "dict?", "answer_turn": "dict?", "source": "str"},
    "system_prompt": "str",
    "question": "str",
    "route": "dict",
    "turns": "list",
    "messages": "list",
    "tool_calls": "list",
    "validations": "list",
    "corrections": "list",
    "risk_gate": "dict?",
    "label": "str?",
    "final_answer": {
        "delivered": "str",
        "delivered_by": "str",
        "delivered_reason": "str?",
        "model_output": "str?",
        "harness_notes": "list",
    },  # fmt: skip
    "human_review": "any",
    "data_manifests": "list",
    "data_fingerprint": "str?",
}
TYPES = {"str": str, "dict": dict, "list": list}


def validate_trace(trace: dict, schema: dict = SCHEMA, path: str = "") -> list[str]:
    """Şema ihlalleri (boş liste = geçerli): eksik alan ve tip uyuşmazlığı."""
    problems = []
    for key, kind in schema.items():
        where = f"{path}{key}"
        if key not in trace:
            problems.append(f"eksik: {where}")
            continue
        value = trace[key]
        if isinstance(kind, dict):
            if not isinstance(value, dict):
                problems.append(f"tip: {where} dict değil")
            else:
                problems += validate_trace(value, kind, f"{where}.")
            continue
        if kind == "any":
            continue
        optional = kind.endswith("?")
        base = TYPES[kind.rstrip("?")]
        if value is None and optional:
            continue
        if not isinstance(value, base):
            problems.append(f"tip: {where} {type(value).__name__} (beklenen {kind})")
    return problems


def ollama_info(name: str) -> dict:
    """Yerel Ollama'dan model digest'i ve modelfile FROM blob'unun SHA-256'sı (= GGUF SHA)."""
    import ollama  # noqa: PLC0415  (isteğe bağlı bağımlılık)

    client = ollama.Client(timeout=10)
    digest = next((m.digest for m in client.list().models
                   if canonical(m.model) == canonical(name)), None)  # fmt: skip
    modelfile = client.show(name).modelfile or ""
    blob = re.search(r"sha256-([0-9a-f]{64})", modelfile)
    return {"ollama_digest": digest, "gguf_sha256": blob[1] if blob else None}


def _ollama(name: str, info_fn) -> tuple[dict, str | None]:
    try:
        return info_fn(name), None
    except Exception as error:  # noqa: BLE001  (Ollama kapalı/model yok: iz yine çıkar)
        return {"ollama_digest": None, "gguf_sha256": None}, f"{type(error).__name__}: {error}"


def _date_range(arguments: dict | None) -> dict:
    args = arguments or {}
    keys = ("start", "end", "as_of", "in_sample", "out_of_sample")
    return {k: args[k] for k in keys if k in args}


def _options(log: dict) -> dict:
    """Koşunun Ollama seçenekleri: günlükte varsa o (model_options), yoksa koşu anındaki varsayılan
    (llm.DEFAULT_OPTIONS; cevap turunda num_predict) ve kaynağı."""
    recorded = log.get("model_options") or (log.get("meta") or {}).get("options")
    if isinstance(recorded, dict) and recorded:
        tool = dict(recorded.get("tool_turns", recorded))
        answer = dict(recorded.get("answer_turn") or {**tool, "num_predict": ANSWER_NUM_PREDICT})
        return {"tool_turns": tool, "answer_turn": answer, "source": "günlük"}
    if (log.get("model") or "").startswith(("Scripted", "scripted")):
        return {"tool_turns": None, "answer_turn": None, "source": "betikli model (Ollama yok)"}
    return {"tool_turns": dict(DEFAULT_OPTIONS),
            "answer_turn": {**DEFAULT_OPTIONS, "num_predict": ANSWER_NUM_PREDICT},
            "source": "llm.DEFAULT_OPTIONS (günlükte kayıt yok; o anki varsayılan)"}  # fmt: skip


def export_trace(aid: str, root: Path = hlog.LOGS, info_fn=ollama_info,
                 now: str | None = None) -> dict:  # fmt: skip
    from datetime import UTC, datetime  # noqa: PLC0415

    log, messages, records = hlog.load(aid, root)
    envelopes = dict(records)
    meta = log.get("meta") or {}
    name = canonical(log.get("model") or meta.get("model") or "?")
    registry = json.loads(PROVENANCE.read_text(encoding="utf-8"))
    entry = registry["models"].get(name)
    live, ollama_error = _ollama(name, info_fn) if entry else ({}, "model köken tablosunda yok")
    turns_meta = log.get("turns") or []
    turns = []
    for i, d in enumerate(log.get("decisions") or []):
        metrics = turns_meta[i] if i < len(turns_meta) else {}
        turns.append({
            "n": i + 1,
            "state": d["state"],
            "started_at": metrics.get("started_at"),
            "context_messages": d["index"],  # modele giden mesajlar: messages[:context_messages]
            "tools_offered": d["tools"],
            "output": messages[d["index"]] if d["index"] < len(messages) else None,
            "metrics": metrics,
        })  # fmt: skip
    timing = log.get("timing") or {}
    call_times = {t["eid"]: t for t in timing.get("tool_calls") or []}
    calls = []
    for source, items in (
        ("harness", log.get("harness_calls") or []),
        ("model", log.get("calls") or []),
    ):
        for c in items:
            name_ = c.get("tool") or c.get("name")
            calls.append({
                "source": source,
                "state": c.get("state"),
                "tool": name_,
                "arguments": c.get("arguments"),
                "model_arguments": c.get("model_arguments"),
                "date_range": _date_range(c.get("arguments")),
                "eid": c.get("eid"),
                "code": c.get("code"),
                "harness_normalized": c.get("harness_normalized"),
                # Çalıştırılmayan çağrının (eid yok) zamanı modelin turundadır (turns.started_at).
                "started_at": call_times.get(c.get("eid"), {}).get("started_at"),
                "finished_at": call_times.get(c.get("eid"), {}).get("finished_at"),
                "envelope": envelopes.get(c.get("eid")) if c.get("eid") else None,
            })  # fmt: skip
    manifests = sorted({(s.get("dataset"), s.get("key"), s.get("manifest_sha256"))
                        for env in envelopes.values() for s in env.get("sources") or []},
                       key=lambda t: tuple(str(x) for x in t))  # fmt: skip
    gate = log.get("gate") or None
    delivered_by, reason = log.get("delivered_by") or "model", log.get("delivered_reason")
    if delivered_by in LEGACY_DELIVERED_BY:  # 2026-11-30 öncesi günlükler
        delivered_by, reason = "harness", LEGACY_DELIVERED_BY[delivered_by]
    system = next((m["content"] for m in messages if m["role"] == "system"), "")
    return {
        "schema": SCHEMA_VERSION,
        "analysis_id": aid,
        "exported_at": now or datetime.now(UTC).isoformat(timespec="seconds"),
        "model": {
            "name": name,
            "harness_format": log.get("format") or meta.get("format") or fm.FORMAT_VERSION,
            "ollama_digest": live.get("ollama_digest"),
            "gguf_sha256": live.get("gguf_sha256"),
            "gguf_sha256_registry": (entry or {}).get("gguf_sha256"),
            "lora_adapter_sha256": (entry or {}).get("lora_adapter_sha256"),
            "provenance": entry,
            "base_model": registry["base"],
            "ollama_error": ollama_error,
        },
        "harness": {
            "system_version": log.get("system") or meta.get("system") or "",
            "procedural_version": meta.get("procedural_version"),
            "commit": meta.get("commit"),
            "setup": log.get("setup") or "",
            "as_of": log.get("as_of") or log.get("analysis_date") or "",
            "lang": log.get("lang") or "tr",
        },
        # 2026-11-30 öncesi günlüklerde koşu zamanı yok (null); tur zamanları turns'te.
        "timing": {
            "started_at": timing.get("started_at"),
            "finished_at": timing.get("finished_at"),
        },
        "ollama_options": _options(log),
        "system_prompt": system,
        "question": log.get("question") or "",
        "route": log.get("route") or {},
        "turns": turns,
        "messages": messages,
        "tool_calls": calls,
        "validations": log.get("validations") or [],
        "corrections": [
            m["content"] for m in messages if m["role"] == "user" and fm.is_correction(m["content"])
        ],  # fmt: skip
        "risk_gate": gate,
        "label": ((gate or {}).get("labels") or {}).get("primary"),
        "final_answer": {
            "delivered": log.get("delivered") or log.get("final") or "",
            "delivered_by": delivered_by,
            "delivered_reason": reason,
            "model_output": log.get("model_output", log.get("final")),
            "harness_notes": log.get("harness_notes") or [],
        },
        "human_review": log.get("human_review"),
        "data_manifests": [{"dataset": d, "key": k, "manifest_sha256": s} for d, k, s in manifests],
        "data_fingerprint": log.get("data_fingerprint"),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bist-export-trace",
                                     description="Karar günlüğünden iz kaydı JSON'u")  # fmt: skip
    parser.add_argument("analysis_id")
    parser.add_argument("--out", type=Path, help="çıktı (varsayılan traces/<analysis_id>.json)")
    args = parser.parse_args(argv)
    try:
        trace = export_trace(args.analysis_id)
    except KeyError as error:
        print(f"Kayıtlı analiz yok: {error}")
        return 2
    problems = validate_trace(trace)
    if problems:
        print("Şema ihlali:", *problems, sep="\n  ")
        return 1
    out = args.out or TRACES / f"{args.analysis_id}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(trace, ensure_ascii=False, indent=1) + "\n", encoding="utf-8",
                   newline="\n")  # fmt: skip
    print(f"İz kaydı: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
