"""Betikli (öğretmen) koşucu: senaryodaki model turlarıyla `harness_fmt_v1` konuşması üretir.

Model çağrılmaz; model turları senaryodan gelir (altın zincir + ideal cevap). Araçlar gerçek
`call_tool` ile çalışır, harness adımları (router, veri kalitesi, strateji önizlemesi, RISK_GATE)
gerçek koşucuyla aynı fonksiyonlardır. Çıktı: tam mesaj listesi + karar noktaları (her biri bir
ince ayar örneği: o turdaki `tools` + önceki mesajlar, hedef = o assistant turu;
docs/harness_design.md §10). Faz 5 veri üreticisinin çekirdeği.

Senaryo biçimi: {"id", "question", "states": {DURUM: [adım, …]}, "answer" | "answers"}.
Adım: {"tool", "arguments"} veya {"text": "TAMAM"}; `"bad": true` bilinçli hata turudur (bağlamda
kalır, öğretilmez). "answers": [{"text", "bad"?}, …] doğrulayıcı ihlali → [DÜZELT] → düzgün cevap.
Tekrar politikası (`policy`) ve doğrulayıcı (`validator`) gerçek koşucuyla aynıdır.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from functools import lru_cache

from bist.harness import format as fm
from bist.harness import policy as po
from bist.harness.plans import PLANS
from bist.harness.risk_gate import risk_gate
from bist.harness.router import route
from bist.harness.validator import validate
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


def run(scenario: dict, answer_fn: Callable | None = None) -> dict:
    """Senaryoyu koşar: {"format", "route", "messages", "decisions", "envelopes", "gate"}.

    answer_fn(kayıtlar, gate, route) -> [{"text", "bad"?}, …]: senaryoda cevap yazılı değilse
    cevaplar zarflardan kurulur (parametreli üretici, eval/teacher/generator.py).
    """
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

    decisions: list[dict] = []
    failed: list[str] = []
    invalid: list[str] = []
    n = len(plan.states) + 1
    preview_done = not plan.preview_strategies
    for k, spec in enumerate(plan.states, start=1):
        if not preview_done and spec.name == "RUN_BACKTEST":  # PDF sırası: önizleme önce
            messages.append(_preview(store))
            preview_done = True
        attempts = po.StateAttempts(spec)
        messages.append(fm.state(k, n, spec))
        for step in scenario["states"].get(spec.name, []):
            train = not step.get("bad", False)  # bilinçli hata turu öğretilmez (yalnız bağlam)
            decisions.append(_decision(messages, spec.tools, spec.name, train))
            if step.get("text") is not None:
                messages.append(fm.answer(step["text"]))
                if step["text"].strip() == "TAMAM" and attempts.successes:
                    attempts.finish()
                    break
                outcome = attempts.invalid_call(po.TEXT_INSTEAD_OF_CALL)
                retry_of, code = "Önceki çağrı", po.TEXT_INSTEAD_OF_CALL
            else:
                tool, args = step["tool"], step["arguments"]
                messages.append(fm.call(tool, args))
                code = attempts.precheck(tool, args)
                if code:
                    text = (
                        fm.REPEATED_ARGUMENTS
                        if code == po.REPEATED_ARGUMENTS
                        else fm.not_allowed(spec.tools)
                    )
                    messages.append(fm.harness_tool_message(tool, code, text))
                    outcome, retry_of = attempts.invalid_call(code), "Önceki çağrı"
                else:
                    envelope = call_tool(tool, args)
                    eid = store.add(envelope)
                    messages.append(fm.tool_result(eid, tool, to_model_view(tool, envelope)))
                    outcome, retry_of, code = (
                        attempts.result(tool, args, envelope),
                        eid,
                        po.INVALID_PARAMS,
                    )
            if outcome == po.RETRY:
                messages.append(fm.state(k, n, spec, retry_of=retry_of, code=code))
            elif outcome == po.FAILED:
                messages.append(fm.harness([fm.state_failed(spec.name)]))
                break
            elif attempts.status == "done":
                break
            else:  # max_calls > 1: devam veya TAMAM
                messages.append(fm.state(k, n, spec, cont=True))
        invalid += attempts.invalid
        if attempts.status != "done" and spec.mandatory:
            failed.append(spec.name)
    if not preview_done:
        messages.append(_preview(store))
    gate = risk_gate(effective, store.records, r.advice_requested, failed)
    messages.append(fm.explanation(n, n, gate))
    if "answers" in scenario:
        answers = scenario["answers"]
    elif "answer" in scenario:
        answers = [{"text": scenario["answer"]}]
    else:
        answers = answer_fn(store.records, gate, r)
    allowed = "\n".join(m["content"] for m in messages if m["role"] == "user")
    validations = []
    for i, item in enumerate(answers):
        decisions.append(
            _decision(messages, (), "GENERATE_EXPLANATION", not item.get("bad", False))
        )
        messages.append(fm.answer(item["text"]))
        check = validate(item["text"], store.records, gate, allowed)
        validations.append({k: check[k] for k in ("ok", "hard", "soft", "label")})
        if check["ok"] or i == len(answers) - 1:
            break
        messages.append(fm.correction(check["problems"]))
        allowed += "\n" + messages[-1]["content"]
    return {
        "format": fm.FORMAT_VERSION,
        "system": fm.SYSTEM_VERSION,
        "id": scenario["id"],
        "route": r.as_dict(),
        "messages": messages,
        "decisions": decisions,
        "envelopes": [{"eid": eid, "tool": env.get("tool")} for eid, env in store.records],
        "gate": gate,
        "failed_states": failed,
        "invalid_calls": invalid,
        "validations": validations,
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


def _decision(messages: list[dict], tools: tuple[str, ...], name: str, train: bool = True) -> dict:
    """Karar noktası: hedef, messages[index] (henüz eklenmemiş sonraki assistant turu)."""
    schemas = _schemas(tools)
    context = estimate_tokens(json.dumps(messages, ensure_ascii=False))
    return {
        "index": len(messages),
        "state": name,
        "train": train,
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
        if d["train"]
    ]
