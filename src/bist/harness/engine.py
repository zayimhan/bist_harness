"""Durum makinesi motoru: router → harness adımları → model durumları → RISK_GATE → cevap.

Tek motor iki modelle çalışır (docs/harness_design.md §1, §3, §4):
    - betikli model (`teacher.ScriptedModel`): öğretmen konuşmaları ve ince ayar verisi;
    - Ollama (`llm.OllamaModel`): gerçek koşu (base_v3, Faz 7).
Model arayüzü: `act(messages, tools, state, ctx) -> Turn | None` (None: betik bitti).

Kurulumlar (PDF §30):
    C  durumlar + araç izinleri + tekrar politikası; GENERATE_EXPLANATION'da tüm etiket listesi,
       gate/izin verilen etiket ve doğrulayıcı turu yok (cevap yine ölçülür).
    D  C + RISK_GATE (izin verilen/yasak etiket, zorunlu uyarı) + doğrulayıcı ve tek [DÜZELT];
       düzeltmeden sonra sert ihlal kalırsa model cevabı reddedilir, harness şablon cevabı verir.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache

from bist.datastore import check_as_of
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

SETUPS = ("C", "D")
MAX_ANSWERS = 2  # ilk cevap + tek düzeltme


@dataclass
class Turn:
    """Modelin bir turu: araç çağrısı (tool, arguments) veya metin."""

    tool: str | None = None
    arguments: dict | None = None
    text: str | None = None
    train: bool = True  # betikli bilinçli hata turu: False (öğretilmez)
    extra_calls: int = 0  # aynı turda verilen fazladan çağrılar (yalnız ilki çalıştırılır)
    metrics: dict = field(default_factory=dict)  # Ollama: prompt_eval_count, süreler


@dataclass
class Context:
    route: object
    records: list[tuple[str, dict]]
    gate: dict | None = None


@lru_cache(maxsize=4)
def _comparison(as_of: str) -> dict:
    return json.loads(to_json(compare_strategies(as_of=as_of)))


def schemas(names: tuple[str, ...]) -> list[dict]:
    by_name = {t["function"]["name"]: t for t in to_ollama_tools(compact=True)}
    return [by_name[n] for n in names]


def _quality_args(r) -> dict | None:
    if r.group:
        return {"group": r.group}
    if r.tickers:
        return {"ticker": r.tickers[0]}
    return None


def _decision(messages: list[dict], tools: tuple[str, ...], name: str, train: bool) -> dict:
    """Karar noktası: hedef, messages[index] (sonraki assistant turu)."""
    found = schemas(tools)
    return {
        "index": len(messages),
        "state": name,
        "train": train,
        "tools": list(tools),
        "context_tokens": estimate_tokens(json.dumps(messages, ensure_ascii=False)),
        "schema_tokens": estimate_tokens(found) if found else 0,
    }


def fallback_answer(gate: dict, check: dict) -> str:
    """D kurulumunda sert ihlal kalırsa kullanıcıya giden deterministik şablon cevap."""
    return "\n".join(
        [
            "Kısa cevap: Model cevabı doğrulanamadı; sonuç insan incelemesine bırakıldı.",
            "Kanıt:",
            f"- Doğrulayıcı ihlalleri: {'; '.join(check['hard'])}",
            f"Uyarılar: {', '.join(gate['required_warnings']) or '—'}; gate {gate['gate']}",
            f"Etiket: {gate['labels']['primary']}",
        ]
    )


def run(
    question: str, model, setup: str = "D", run_id: str = "run", as_of: str | None = None
) -> dict:
    """Soruyu harness ile koşar; sonuç sözlüğü karar günlüğünün ve FT örneklerinin girdisidir.

    as_of: kullanıcının verdiği analiz tarihi; yoksa sorudaki ("Bugün X", "X itibarıyla"), o da
    yoksa config.ANALYSIS_DATE (router). Harness her araç çağrısına bu as_of'u yazar.
    """
    if setup not in SETUPS:
        raise ValueError(f"kurulum {setup}; geçerli: {SETUPS}")
    r = route(question, as_of)
    as_of = str(check_as_of(r.as_of).date())
    effective = "out_of_scope" if r.unsupported else r.question_type
    plan = PLANS[effective]
    records: list[tuple[str, dict]] = []
    calls: list[dict] = []  # günlük/eval: her model çağrısı (çalıştırılmayanlar dahil)
    harness_calls: list[dict] = []  # harness'in kendi çağrıları (replay için)

    def store(envelope: dict) -> str:
        eid = f"E{len(records) + 1}"
        records.append((eid, envelope))
        return eid

    ctx = Context(r, records)
    messages = [fm.system(as_of), fm.user(question)]
    lines = [fm.select_universe_line(r)]
    if r.unsupported:
        lines.append(f"Plan desteklemiyor: {r.unsupported}.")
    quality = _quality_args(r) if effective != "out_of_scope" else None
    if quality:
        quality = {**quality, "as_of": as_of}
        envelope = call_tool("check_data_quality", quality)
        eid = store(envelope)
        harness_calls.append({"eid": eid, "tool": "check_data_quality", "arguments": quality})
        lines.append(fm.data_quality_line(eid, envelope))
    lines.append(fm.NEWS_SKIPPED)
    messages.append(fm.harness(lines))

    decisions: list[dict] = []
    turns: list[dict] = []
    failed: list[str] = []
    invalid: list[str] = []
    n = len(plan.states) + 1
    preview_done = not plan.preview_strategies

    def preview() -> None:
        comparison = _comparison(as_of)
        envelope = {
            "tool": "compare_strategies",
            "version": comparison["rules"],
            "result": comparison,
            "warnings": [],
            "gate": "PASS",
        }
        eid = store(envelope)
        harness_calls.append(
            {"eid": eid, "tool": "compare_strategies", "arguments": {"as_of": as_of}}
        )
        messages.append(fm.harness([fm.preview_line(eid, comparison)]))

    for k, spec in enumerate(plan.states, start=1):
        if not preview_done and spec.name == "RUN_BACKTEST":  # PDF sırası: önizleme önce
            preview()
            preview_done = True
        attempts = po.StateAttempts(spec)
        messages.append(fm.state(k, n, spec))
        while attempts.status == "open":
            turn = model.act(messages, spec.tools, spec.name, ctx)
            if turn is None:  # betik bitti
                break
            decisions.append(_decision(messages, spec.tools, spec.name, turn.train))
            turns.append({"state": spec.name, **turn.metrics})
            if turn.tool is None:
                text = (turn.text or "").strip()
                messages.append(fm.answer(turn.text or ""))
                if text == "TAMAM" and attempts.successes:
                    attempts.finish()
                    break
                outcome = attempts.invalid_call(po.TEXT_INSTEAD_OF_CALL)
                retry_of, code = "Önceki çağrı", po.TEXT_INSTEAD_OF_CALL
                calls.append({"state": spec.name, "name": None, "arguments": None, "code": code})
            else:
                tool, args = turn.tool, turn.arguments or {}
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
                    calls.append(
                        {"state": spec.name, "name": tool, "arguments": args, "code": code}
                    )
                else:
                    # Analiz tarihi harness'indir: modelin as_of'u yok sayılır, koşununki yazılır.
                    effective_args = {**args, "as_of": as_of}
                    envelope = call_tool(tool, effective_args)
                    eid = store(envelope)
                    view = to_model_view(tool, envelope)
                    messages.append(fm.tool_result(eid, tool, view))
                    outcome = attempts.result(tool, args, envelope)
                    retry_of, code = eid, po.INVALID_PARAMS
                    error = po.INVALID_PARAMS if outcome != po.OK else None
                    calls.append(
                        {
                            "state": spec.name,
                            "name": tool,
                            "arguments": effective_args,
                            "model_arguments": args,
                            "eid": eid,
                            "code": error,
                            "gate": envelope.get("gate"),
                            "extra_calls": turn.extra_calls,
                        }
                    )
            if outcome == po.RETRY:
                messages.append(fm.state(k, n, spec, retry_of=retry_of, code=code))
            elif outcome == po.FAILED:
                messages.append(fm.harness([fm.state_failed(spec.name)]))
            elif attempts.status == "open":  # max_calls > 1: devam veya TAMAM
                messages.append(fm.state(k, n, spec, cont=True))
        invalid += attempts.invalid
        if attempts.status != "done" and spec.mandatory:
            failed.append(spec.name)
    if not preview_done:
        preview()

    gate = risk_gate(effective, records, r.advice_requested, failed)
    ctx.gate = gate
    messages.append(fm.explanation(n, n, gate) if setup == "D" else fm.explanation_open(n, n))
    allowed_text = "\n".join(m["content"] for m in messages if m["role"] == "user")
    validations, answers = [], []
    for attempt in range(MAX_ANSWERS):
        turn = model.act(messages, (), "GENERATE_EXPLANATION", ctx)
        if turn is None:
            break
        decisions.append(_decision(messages, (), "GENERATE_EXPLANATION", turn.train))
        turns.append({"state": "GENERATE_EXPLANATION", **turn.metrics})
        text = turn.text or ""
        messages.append(fm.answer(text))
        answers.append(text)
        check = validate(text, records, gate, allowed_text, as_of)
        validations.append({k: check[k] for k in ("ok", "hard", "soft", "label")})
        if setup == "C" or check["ok"] or attempt == MAX_ANSWERS - 1:
            break
        messages.append(fm.correction(check["problems"]))
        allowed_text += "\n" + messages[-1]["content"]
    final = answers[-1] if answers else ""
    rejected = bool(setup == "D" and validations and validations[-1]["hard"])
    delivered = fallback_answer(gate, validations[-1]) if rejected else final
    review = "REQUIRED" if setup == "D" and validations and not validations[-1]["ok"] else "PENDING"
    return {
        "format": fm.FORMAT_VERSION,
        "system": fm.SYSTEM_VERSION,
        "id": run_id,
        "setup": setup,
        "as_of": as_of,
        "question": question,
        "route": r.as_dict(),
        "messages": messages,
        "decisions": decisions,
        "envelopes": [{"eid": eid, "tool": env.get("tool")} for eid, env in records],
        "gate": gate,
        "failed_states": failed,
        "invalid_calls": invalid,
        "calls": calls,
        "harness_calls": harness_calls,
        "turns": turns,
        "validations": validations,
        "answers": answers,
        "final": final,
        "delivered": delivered,
        "rejected": rejected,
        "human_review": review,
        "_store": records,
    }


def training_examples(conversation: dict) -> list[dict]:
    """Karar noktası başına örnek: bağlam = messages[:index], hedef = messages[index]."""
    msgs = conversation["messages"]
    return [
        {
            "format": conversation["format"],
            "id": f"{conversation['id']}#{i + 1}",
            "state": d["state"],
            "tools": schemas(tuple(d["tools"])),
            "messages": msgs[: d["index"]],
            "target": msgs[d["index"]],
        }
        for i, d in enumerate(conversation["decisions"])
        if d["train"]
    ]
