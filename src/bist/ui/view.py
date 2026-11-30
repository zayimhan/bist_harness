"""Veri katmanı: karar günlüğü / sonuç nesnesi -> görünüm modeli (docs/ui_design.md §5).

Ön yüzün tek girdisi. Modelden ve biçimden bağımsızdır: model, durum, araç, uyarı kodu ve etiket
adları veriden okunur; eksik alanlar (eski günlükler) varsayılanla doldurulur; sözleşme dışı
alanlar `extra` altında olduğu gibi geçer. Hiçbir alan düşürülmez (sözleşme testleri).
"""

from __future__ import annotations

import re

from bist.harness import format as fm
from bist.ui.events import classify

# Sözleşme alanları (§5); kalanlar `extra`.
CONTRACT = {
    "analysis_id", "analysis_date", "data_fingerprint", "meta", "format", "system", "model", "id",
    "setup", "as_of", "lang", "question", "route", "decisions", "turns", "calls", "harness_calls",
    "envelopes", "gate", "failed_states", "invalid_calls", "validations", "answers", "final",
    "delivered", "delivered_by", "rejected", "truncated", "interrupted", "human_review",
    "news_and_speech", "model_options", "timing",
}  # fmt: skip
DEFAULTS = {"delivered_by": "model", "rejected": False, "truncated": False, "interrupted": False}


def _words(lang: str) -> fm.Words:
    return fm.WORDS.get(lang) or fm.WORDS["tr"]


def answer_sections(text: str, lang: str, eids: list[str]) -> dict:
    """Teslim edilen metni harness'in kendi başlıklarıyla böler; bölünemezse yalnız ham metin.

    E-kimlikleri sabit kalıpla değil, zarf listesindeki kimliklerin metinde geçtiği yerlerden.
    """
    short, head, warnings, label = _words(lang).sections
    out = {"raw": text, "short": None, "evidence": [], "warnings": None, "label": None}
    lines = text.splitlines()
    found = False
    in_evidence = False
    for line in lines:
        s = line.strip()
        if s.startswith(short):
            out["short"], found, in_evidence = s[len(short) :].strip(), True, False
        elif s.startswith(head):
            found, in_evidence = True, True
            rest = s[len(head) :].strip()
            if rest:
                out["evidence"].append(rest)
        elif s.startswith(warnings):
            out["warnings"], found, in_evidence = s[len(warnings) :].strip(), True, False
        elif s.startswith(label):
            out["label"], found, in_evidence = s[len(label) :].strip(), True, False
        elif in_evidence and s:
            out["evidence"].append(s[2:] if s.startswith("- ") else s)
    known = sorted(eids, key=len, reverse=True)
    pattern = re.compile(r"\b(" + "|".join(map(re.escape, known)) + r")\b") if known else None
    out["evidence"] = [
        {"text": e, "eids": sorted(set(pattern.findall(e))) if pattern else []}
        for e in out["evidence"]
    ]
    out["parsed"] = found
    out["eids_in_text"] = sorted(set(pattern.findall(text))) if pattern else []
    return out


def review_state(log: dict, history: list[dict] | None = None) -> dict:
    value = log.get("human_review")
    status = value.get("status") if isinstance(value, dict) else value
    return {"status": status or "—", "current": value, "history": history or []}


def _rate_pairs(node, path: str, out: list) -> None:
    """Aynı nesnede oran ve taban oran çifti (alan adı kalıbı; araç adına bakılmaz)."""
    if isinstance(node, dict):
        keys = [
            k for k, v in node.items() if isinstance(v, int | float) and not isinstance(v, bool)
        ]
        rates = [k for k in keys if "rate" in k and k.endswith("_pct") and not k.startswith("base")]
        bases = [k for k in keys if k.startswith("base") and "rate" in k and k.endswith("_pct")]
        if rates and bases:
            bars = [{"key": k, "value": node[k]} for k in (*rates[:2], bases[0])]
            out.append({"path": path, "bars": bars})
        for k, v in node.items():
            _rate_pairs(v, f"{path}.{k}" if path else str(k), out)
    elif isinstance(node, list):
        for i, v in enumerate(node[:50]):
            _rate_pairs(v, f"{path}[{i}]", out)


def charts(records: list[tuple[str, dict]], limit: int = 6) -> list[dict]:
    """Zarflardaki oran/taban çiftleri; sayılar zarftaki değerin kendisi, kaynak yolu ile."""
    out = []
    for eid, envelope in records:
        found: list = []
        _rate_pairs(envelope.get("result"), "result", found)
        out += [{"eid": eid, "tool": envelope.get("tool"), **c} for c in found]
    # Önce özet düzeyi (sığ yol), sonra kırılımlar; aynı derinlikte zarf ve bulunma sırası.
    out.sort(key=lambda c: c["path"].count(".") + c["path"].count("["))
    return out[:limit]


def timeline(messages: list[dict]) -> list[dict]:
    return [{**classify(m, i), "content": m.get("content") or ""} for i, m in enumerate(messages)]


def envelope_summary(eid: str, envelope: dict) -> dict:
    return {
        "eid": eid,
        "tool": envelope.get("tool"),
        "gate": envelope.get("gate"),
        "warnings": [w.get("code") for w in envelope.get("warnings") or [] if isinstance(w, dict)],
    }


def summary(log: dict) -> dict:
    """Günlük listesi satırı (eski günlüklerde eksik alanlar varsayılanla)."""
    data = {**DEFAULTS, **log}
    meta = data.get("meta") or {}
    gate = data.get("gate") or {}
    review = review_state(data)
    return {
        "analysis_id": data.get("analysis_id"),
        "question": data.get("question") or "",
        "as_of": data.get("as_of") or data.get("analysis_date"),
        "model": data.get("model") or meta.get("model") or "—",
        "format": data.get("format") or meta.get("format"),
        "setup": data.get("setup"),
        "lang": data.get("lang"),
        "gate": gate.get("gate") if isinstance(gate, dict) else None,
        "label": (gate.get("labels") or {}).get("primary") if isinstance(gate, dict) else None,
        "delivered_by": data["delivered_by"],
        "review": review["status"],
        "source": meta.get("source") or meta.get("eval"),
    }


def replay_rows(log: dict, replay: dict) -> list[dict]:
    """Replay sonucu satırları: çalıştırılan her zarf (aynı/farklı) + zarfa bağlanmayan farklar."""
    mismatches = list(replay.get("mismatches") or [])
    rows, used = [], set()
    for call in [*(log.get("harness_calls") or []), *(log.get("calls") or [])]:
        eid = call.get("eid")
        if not eid:
            continue
        name = call.get("tool") or call.get("name")
        hit = [m for m in mismatches if m.startswith(f"{eid} ")]
        used.update(hit)
        rows.append({"key": eid, "label": f"{eid} {name}", "ok": not hit, "detail": hit})
    rows += [{"key": m, "label": m, "ok": False, "detail": []} for m in mismatches if m not in used]
    return rows


def analysis_view(log: dict, messages: list[dict], records: list[tuple[str, dict]],
                  history: list[dict] | None = None) -> dict:  # fmt: skip
    """Günlük (log.json alanları), mesajlar ve zarflardan görünüm modeli."""
    data = {**DEFAULTS, **log}
    lang = data.get("lang") or "tr"
    meta = data.get("meta") or {}
    eids = [eid for eid, _ in records]
    return {
        "header": {
            "analysis_id": data.get("analysis_id"),
            "question": data.get("question"),
            "as_of": data.get("as_of") or data.get("analysis_date"),
            "model": data.get("model") or meta.get("model") or "—",
            "format": data.get("format") or meta.get("format"),
            "setup": data.get("setup"),
            "lang": lang,
            "source": meta.get("source") or meta.get("eval"),
        },
        "route": data.get("route") or {},
        "timeline": timeline(messages),
        "decisions": data.get("decisions") or [],
        "turns": data.get("turns") or [],
        "calls": data.get("calls") or [],
        "harness_calls": data.get("harness_calls") or [],
        "envelopes": [envelope_summary(eid, env) for eid, env in records],
        "gate": data.get("gate"),
        "failed_states": data.get("failed_states") or [],
        "invalid_calls": data.get("invalid_calls") or [],
        "validations": data.get("validations") or [],
        "answers": data.get("answers") or [],
        "answer": answer_sections(data.get("delivered") or data.get("final") or "", lang, eids),
        "delivered_by": data["delivered_by"],
        "flags": {k: data[k] for k in ("rejected", "truncated", "interrupted")},
        "review": review_state(data, history),
        "charts": charts(records),
        "meta": meta,
        "run": run_info(data, meta, messages),
        "extra": {k: v for k, v in log.items() if k not in CONTRACT},
    }


def run_info(data: dict, meta: dict, messages: list[dict]) -> dict:
    """İz bilgisi (sunum duyurusu): Ollama seçenekleri (temperature, seed…), zaman damgaları, sistem
    istemi, harness sürümü. Eski günlükte olmayan alan None."""
    timing = data.get("timing") or {}
    turns = data.get("turns") or []
    return {
        "options": data.get("model_options"),
        "started_at": timing.get("started_at") or (turns[0].get("started_at") if turns else None),
        "finished_at": timing.get("finished_at"),
        "tool_timing": timing.get("tool_calls") or [],
        "system_prompt": next(
            (m.get("content") for m in messages if m.get("role") == "system"), None
        ),
        "commit": meta.get("commit"),
        "procedural_version": meta.get("procedural_version"),
    }
