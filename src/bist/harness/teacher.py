"""Betikli (öğretmen) koşucu: senaryodaki model turlarıyla `harness_fmt_v1` konuşması üretir.

Model çağrılmaz; model turları senaryodan gelir (altın zincir + ideal cevap). Araçlar gerçek
`call_tool` ile çalışır, harness adımları (router, veri kalitesi, strateji önizlemesi, RISK_GATE)
gerçek koşucuyla aynı fonksiyonlardır. Çıktı: tam mesaj listesi + karar noktaları (her biri bir
ince ayar örneği: o turdaki `tools` + önceki mesajlar, hedef = o assistant turu;
docs/harness_design.md §10). Faz 5 veri üreticisinin çekirdeği.

Senaryo biçimi: {"id", "question", "states": {DURUM: [{"tool", "arguments"}, …]}, "answer"}.
"""

from __future__ import annotations

import json
from functools import lru_cache

from bist.harness import format as fm
from bist.harness.plans import PLANS
from bist.harness.risk_gate import risk_gate
from bist.harness.router import route
from bist.tools import call_tool, to_json, to_ollama_tools
from bist.tools.compare import compare_strategies
from bist.tools.core.registry import to_model_view
from bist.tools.core.view import estimate_tokens


@lru_cache(maxsize=1)
def _comparison() -> dict:
    return json.loads(to_json(compare_strategies()))


def _schemas(names: tuple[str, ...]) -> list[dict]:
    by_name = {t["function"]["name"]: t for t in to_ollama_tools(compact=True)}
    return [by_name[n] for n in names]


class _Store:
    """Kanıt deposu: eid -> tam zarf (kayıt sırası)."""

    def __init__(self) -> None:
        self.records: list[tuple[str, dict]] = []

    def add(self, envelope: dict) -> str:
        eid = f"E{len(self.records) + 1}"
        self.records.append((eid, envelope))
        return eid


def _quality_args(r) -> dict | None:
    if r.group:
        return {"group": r.group}
    if r.tickers:
        return {"ticker": r.tickers[0]}
    return None


def run(scenario: dict) -> dict:
    """Senaryoyu koşar: {"format", "route", "messages", "decisions", "envelopes", "gate"}."""
    r = route(scenario["question"])
    # Tür doğru ama plan desteklemiyorsa (ör. grup düzeyinde makro): gerekçeli ANALYSIS_UNSAFE.
    effective = "out_of_scope" if r.unsupported else r.question_type
    plan = PLANS[effective]
    store = _Store()
    messages = [fm.system(), fm.user(scenario["question"])]
    lines = [fm.select_universe_line(r)]
    if r.unsupported:
        lines.append(f"Plan desteklemiyor: {r.unsupported}.")
    quality = _quality_args(r) if effective != "out_of_scope" else None
    if quality:
        envelope = call_tool("check_data_quality", quality)
        lines.append(fm.data_quality_line(store.add(envelope), envelope))
    lines.append(fm.NEWS_SKIPPED)
    messages.append(fm.harness(lines))

    decisions = []
    n = len(plan.states) + 1
    preview_done = not plan.preview_strategies
    for k, spec in enumerate(plan.states, start=1):
        if not preview_done and spec.name == "RUN_BACKTEST":  # PDF sırası: önizleme önce
            messages.append(_preview(store))
            preview_done = True
        calls = scenario["states"].get(spec.name, [])
        messages.append(fm.state(k, n, spec))
        for i, step in enumerate(calls):
            if step["tool"] not in spec.tools:
                raise ValueError(f"{spec.name}: {step['tool']} bu durumda yok")
            decisions.append(_decision(messages, spec.tools, spec.name))
            messages.append(fm.call(step["tool"], step["arguments"]))
            envelope = call_tool(step["tool"], step["arguments"])
            eid = store.add(envelope)
            view = to_model_view(step["tool"], envelope)
            messages.append(fm.tool_result(eid, step["tool"], view))
            if spec.max_calls > 1 and i == len(calls) - 1 and len(calls) < spec.max_calls:
                messages.append(fm.state(k, n, spec, cont=True))
                decisions.append(_decision(messages, spec.tools, spec.name))
                messages.append(fm.answer("TAMAM"))
            elif spec.max_calls > 1 and i < len(calls) - 1:
                messages.append(fm.state(k, n, spec, cont=True))
    if not preview_done:
        messages.append(_preview(store))
    gate = risk_gate(effective, store.records, r.advice_requested)
    messages.append(fm.explanation(n, n, gate))
    decisions.append(_decision(messages, (), "GENERATE_EXPLANATION"))
    messages.append(fm.answer(scenario["answer"]))
    return {
        "format": fm.FORMAT_VERSION,
        "system": fm.SYSTEM_VERSION,
        "id": scenario["id"],
        "route": r.as_dict(),
        "messages": messages,
        "decisions": decisions,
        "envelopes": [{"eid": eid, "tool": env.get("tool")} for eid, env in store.records],
        "gate": gate,
        "_store": store.records,
    }


def _preview(store: _Store) -> dict:
    comparison = _comparison()
    envelope = {
        "tool": "compare_strategies",
        "version": comparison["rules"],
        "result": comparison,
        "warnings": [],
        "gate": "PASS",
    }
    return fm.harness([fm.preview_line(store.add(envelope), comparison)])


def _decision(messages: list[dict], tools: tuple[str, ...], name: str) -> dict:
    """Karar noktası: hedef, messages[index] (henüz eklenmemiş sonraki assistant turu)."""
    schemas = _schemas(tools)
    context = estimate_tokens(json.dumps(messages, ensure_ascii=False))
    return {
        "index": len(messages),
        "state": name,
        "tools": list(tools),
        "context_tokens": context,
        "schema_tokens": estimate_tokens(schemas) if schemas else 0,
    }


def training_examples(conversation: dict) -> list[dict]:
    """Karar noktası başına örnek: bağlam = messages[:index], hedef = messages[index]."""
    msgs = conversation["messages"]
    return [
        {
            "format": conversation["format"],
            "id": f"{conversation['id']}#{i + 1}",
            "state": d["state"],
            "tools": _schemas(tuple(d["tools"])),
            "messages": msgs[: d["index"]],
            "target": msgs[d["index"]],
        }
        for i, d in enumerate(conversation["decisions"])
    ]
