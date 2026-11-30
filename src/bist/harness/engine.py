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
from datetime import UTC, datetime
from functools import lru_cache

from bist.datastore import check_as_of
from bist.harness import format as fm
from bist.harness import policy as po
from bist.harness import templates as tpl
from bist.harness.params import extract_params
from bist.harness.plans import PLANS
from bist.harness.risk_gate import risk_gate
from bist.harness.router import fx_of, route
from bist.harness.validator import validate
from bist.tools import call_tool, to_json, to_ollama_tools
from bist.tools.compare import compare_strategies
from bist.tools.core.registry import to_model_view
from bist.tools.core.view import estimate_tokens


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds")


SETUPS = ("C", "D")
# Tanımlayıcı planlar: çalışan araç sorudaki desteklenmeyen isteği karşılamaz (A3 şablonu).
DESCRIPTIVE = ("general_descriptive", "out_of_scope")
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


def _pattern_fix(tool: str, envelope: dict, expected: dict, lang: str) -> list[str] | None:
    """H3: sorudan örüntü çıkarılmamışken (ENTITY_MISMATCH denetlenemez) araç örüntüyü geçersiz
    bulduysa açık düzeltme satırları; aksi hâlde None (genel tekrar satırı)."""
    if tool != "test_weekday_pattern" or expected.get("pattern"):
        return None
    for warning in envelope.get("warnings", []):
        message = warning.get(f"message_{lang}") or warning.get("message_en") or ""
        if warning.get("code") == po.INVALID_PARAMS and "pattern" in message:
            return fm.pattern_fix(message, lang)
    return None


def run(
    question: str,
    model,
    setup: str = "D",
    run_id: str = "run",
    as_of: str | None = None,
    fmt: str = fm.FORMAT_VERSION,
) -> dict:
    """Soruyu harness ile koşar; sonuç sözlüğü karar günlüğünün ve FT örneklerinin girdisidir.

    as_of: kullanıcının verdiği analiz tarihi; yoksa sorudaki ("Bugün X", "X itibarıyla"), o da
    yoksa config.ANALYSIS_DATE (router). Harness her araç çağrısına bu as_of'u yazar.
    """
    if setup not in SETUPS:
        raise ValueError(f"kurulum {setup}; geçerli: {SETUPS}")
    if fmt not in fm.FORMATS:
        raise ValueError(f"biçim {fmt}; geçerli: {fm.FORMATS}")
    started_at = _now()  # iz kaydı: koşu ve araç çağrısı zamanları (`_timing`, altın dışı)
    tool_times: list[dict] = []
    r = route(question, as_of)
    lang = r.lang
    # ENTITY_MISMATCH beklentileri (docs/harness.md): tek hisse, kur, sorudaki parametreler.
    # Grup sözcüğü de bulunsa ("steel stocks … KRDMD") tek hisse açıktır; denetim yalnız grup sorusu
    # olmayan planların sınama durumlarında var (`entity_check`).
    expected = {
        "ticker": r.tickers[0] if len(r.tickers) == 1 else None,
        "fx": fx_of(question),
        **extract_params(question, r.question_type),
    }
    if r.in_sample:  # A3: dönem router'ındır; {} = örneklem dışı verilmemeli
        expected |= {"in_sample": r.in_sample, "out_of_sample": r.out_of_sample or {}}
    if r.plan == "relative_comparison":
        expected |= {"group": r.group} if r.group else {"tickers": list(r.tickers)}
    as_of = str(check_as_of(r.as_of).date())
    unsupported = tuple(r.unsupported_requests)
    # A3: isteğin kendisi desteklenmiyorsa araç durumu çalışmaz (şablon cevap); MACD koşulu kısmi.
    effective, nearest = tpl.choose_plan(r)  # A3 + B3: en yakın desteklenen analiz
    if effective == "nearest_macro":  # kur ilişkisi sınanmaz: hisse ve kur verilmez
        expected |= {"ticker": {}, "fx": {}}
    plan = PLANS[effective]
    gate_type = plan.question_type
    # A4: öğretmenin temel veri cevap şablonu yalnız ana ufku verir (FT verisi); bu türde sorulan
    # ufuk bilgi düzeyindedir, düzeltme turu açmaz (docs/harness.md "A4 uygulama").
    horizon_soft = r.question_type != "fundamental_reaction"
    records: list[tuple[str, dict]] = []
    calls: list[dict] = []  # günlük/eval: her model çağrısı (çalıştırılmayanlar dahil)
    harness_calls: list[dict] = []  # harness'in kendi çağrıları (replay için)

    def store(envelope: dict, called_at: str | None = None) -> str:
        eid = f"E{len(records) + 1}"
        records.append((eid, envelope))
        tool_times.append({"eid": eid, "started_at": called_at, "finished_at": _now()})
        return eid

    ctx = Context(r, records)
    messages = [fm.system(as_of, lang), fm.user(question)]
    lines = [fm.select_universe_line(r, lang)]
    if r.unsupported:
        lines.append(fm.unsupported_line(r.unsupported, lang))
    lines += [tpl.unsupported_state_line(code, lang) for code in unsupported]
    quality = _quality_args(r) if effective != "out_of_scope" else None
    if quality:
        quality = {**quality, "as_of": as_of}
        called_at = _now()
        envelope = call_tool("check_data_quality", quality)
        eid = store(envelope, called_at)
        harness_calls.append({"eid": eid, "tool": "check_data_quality", "arguments": quality})
        lines.append(fm.data_quality_line(eid, envelope, lang))
    lines.append(fm.NEWS_SKIPPED[lang])
    messages.append(fm.harness(lines))

    decisions: list[dict] = []
    turns: list[dict] = []
    failed: list[str] = []
    invalid: list[str] = []
    n = len(plan.states) + 1
    preview_done = not plan.preview_strategies

    def preview() -> None:
        called_at = _now()
        comparison = _comparison(as_of)
        envelope = {
            "tool": "compare_strategies",
            "version": comparison["rules"],
            "result": comparison,
            "warnings": [],
            "gate": "PASS",
        }
        eid = store(envelope, called_at)
        harness_calls.append(
            {"eid": eid, "tool": "compare_strategies", "arguments": {"as_of": as_of}}
        )
        messages.append(fm.harness([fm.preview_line(eid, comparison, lang)]))

    gate, validations, answers = None, [], []
    check: dict | None = None  # son cevabın doğrulayıcı sonucu
    truncated = interrupted = False
    try:
        for k, spec in enumerate(plan.states, start=1):
            if not preview_done and spec.name == "RUN_BACKTEST":  # PDF sırası: önizleme önce
                preview()
                preview_done = True
            attempts = po.StateAttempts(spec)
            context = None if fmt == fm.FORMAT_V1 else fm.context_lines(r, as_of, lang)
            if fmt == fm.FORMAT_V3:  # bist-ft2: sorudan çıkarılan araç parametreleri
                context = [*context, *fm.question_lines(expected, spec.tools, lang)]
            messages.append(fm.state(k, n, spec, lang=lang, context=context))
            while attempts.status == "open":
                fix = None  # H3: yalnız bu turun geçersiz örüntü çağrısında dolar
                fix_call = None  # H4: yalnız bu turun ENTITY_MISMATCH çağrısında dolar
                turn = model.act(messages, spec.tools, spec.name, ctx)
                if turn is None:  # betik bitti
                    break
                decisions.append(_decision(messages, spec.tools, spec.name, turn.train))
                turns.append({"state": spec.name, **turn.metrics})
                if turn.tool is None:
                    text = (turn.text or "").strip()
                    messages.append(fm.answer(turn.text or ""))
                    if text == fm.WORDS[lang].done and attempts.successes:
                        attempts.finish()
                        break
                    outcome = attempts.invalid_call(po.TEXT_INSTEAD_OF_CALL)
                    retry_of, code = fm.previous_call(lang), po.TEXT_INSTEAD_OF_CALL
                    calls.append(
                        {"state": spec.name, "name": None, "arguments": None, "code": code}
                    )
                else:
                    tool, args = turn.tool, turn.arguments or {}
                    messages.append(fm.call(tool, args))
                    code = attempts.precheck(tool, args)
                    mismatch = (
                        None if code else po.entity_mismatch(spec, tool, args, expected, lang)
                    )
                    if mismatch:  # sınama çağrısı router varlığıyla çelişiyor: çalıştırılmaz
                        code = po.ENTITY_MISMATCH
                        corrected = po.corrected_call(spec, tool, args, expected)
                        fix_call = (tool, corrected) if corrected else None
                    if code:
                        text = mismatch or (
                            fm.REPEATED_ARGUMENTS[lang]
                            if code == po.REPEATED_ARGUMENTS
                            else fm.not_allowed(spec.tools, lang)
                        )
                        messages.append(fm.harness_tool_message(tool, code, text, lang))
                        outcome = attempts.invalid_call(code, tool, args)
                        retry_of = fm.previous_call(lang)
                        calls.append(
                            {"state": spec.name, "name": tool, "arguments": args, "code": code}
                        )
                    else:
                        # Bağlam çağrısında teknik pencere harness'indir (policy.normalize_context).
                        run_args, normalized = po.normalize_context(spec, tool, args, as_of)
                        # Analiz tarihi harness'indir: modelin as_of'u yerine koşununki yazılır.
                        effective_args = {**run_args, "as_of": as_of}
                        called_at = _now()
                        envelope = call_tool(tool, effective_args)
                        eid = store(envelope, called_at)
                        view = to_model_view(tool, envelope, lang)
                        messages.append(fm.tool_result(eid, tool, view))
                        outcome = attempts.result(tool, args, envelope)
                        failed_code = po.retry_code(envelope)
                        retry_of, code = eid, failed_code or po.INVALID_PARAMS
                        error = failed_code if outcome != po.OK else None
                        fix = _pattern_fix(tool, envelope, expected, lang)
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
                                "harness_normalized": normalized,
                            }
                        )
                if outcome == po.RETRY:
                    messages.append(
                        fm.state(
                            k,
                            n,
                            spec,
                            retry_of=retry_of,
                            code=code,
                            lang=lang,
                            context=context,
                            fix=fix,
                            corrected=fix_call,
                        )  # fmt: skip
                    )
                elif outcome == po.FAILED:
                    messages.append(fm.harness([fm.state_failed(spec.name, lang)]))
                elif attempts.status == "open":  # max_calls > 1: devam veya TAMAM/DONE
                    messages.append(fm.state(k, n, spec, cont=True, lang=lang, context=context))
            invalid += attempts.invalid
            if attempts.status != "done" and spec.mandatory:
                failed.append(spec.name)
        if not preview_done:
            preview()

        gate = risk_gate(gate_type, records, r.advice_requested, failed)
        ctx.gate = gate
        messages.append(
            fm.explanation(n, n, gate, lang) if setup == "D" else fm.explanation_open(n, n, lang)
        )
        allowed_text = "\n".join(m["content"] for m in messages if m["role"] == "user")
        for attempt in range(MAX_ANSWERS):
            turn = model.act(messages, (), "GENERATE_EXPLANATION", ctx)
            if turn is None:
                break
            decisions.append(_decision(messages, (), "GENERATE_EXPLANATION", turn.train))
            turns.append({"state": "GENERATE_EXPLANATION", **turn.metrics})
            text = turn.text or ""
            messages.append(fm.answer(text))
            answers.append(text)
            check = validate(text, records, gate, allowed_text, as_of, lang,
                             expected.get("horizons"), horizon_soft)  # fmt: skip
            validations.append({k: check[k] for k in ("ok", "hard", "soft", "label")})
            if check["info"]:  # A4: bilgi düzeyi (ör. temel veri sorusunda sorulan ufuk)
                validations[-1]["info"] = check["info"]
            if turn.metrics.get("truncated"):  # A1: sınır/zaman aşımı, düzeltme turu yok
                truncated = True
                break
            if setup == "C" or check["ok"] or attempt == MAX_ANSWERS - 1:
                break
            # Düzeltme mesajı izinli metne girmez: işaretlenen sayıları içerir, girerse
            # düzeltilmiş cevaptaki aynı hata "sorudaki sayı" sayılıp muaf kalırdı (2026-11-29).
            messages.append(fm.correction(check["problems"], lang))
    except KeyboardInterrupt:  # A1: yarım koşu günlüğe yazılır (CLI "İptal edildi")
        interrupted = True
    final = answers[-1] if answers else ""
    # Dürüstlük (2026-11-30): desteksiz sayı içeren cevap hiçbir kurulumda teslim edilmez (D'de tek
    # düzeltme turundan sonra, C'de doğrudan); D'de sert ihlal kalan cevap da teslim edilmez.
    left_unsupported = bool(check and check["unsupported"])
    hard_left = bool(setup == "D" and validations and validations[-1]["hard"])
    rejected = bool(validations and not truncated and (hard_left or left_unsupported))
    analysed = any(c.get("eid") for c in calls) and effective not in DESCRIPTIVE
    # Teslim edilen metnin kaynağı (2026-11-30): "harness" (deterministik şablon; neden
    # delivered_reason) ya da "model" (modelin son cevabı; harness'in eklediği not satırları
    # harness_notes'ta ayrıca). Modelin metni her durumda model_output'ta saklanır.
    reason, notes = None, []
    if interrupted:
        delivered, reason = tpl.CANCELLED[lang], "cancelled"
    elif failed or truncated or (unsupported and not analysed and not nearest):
        # A2/A3: analiz yapılamadı ya da sınanabilir analiz yok -> harness şablonu.
        delivered = tpl.failure_answer(
            r, expected, calls, gate, failed, lang, truncated, unsupported
        )
        reason = "template"
    elif rejected:  # yalnız araç çıktısı; ihlal içeriği (desteksiz sayı, tarih) yazılmaz
        delivered = tpl.rejected_answer(calls, gate, validations[-1], check["unsupported"], lang)
        reason = "validator_fallback"
    else:
        delivered = final
        if nearest:  # B3: en yakın analiz yapıldı; iddianın kanıtı olmadığı not edilir
            notes = [tpl.nearest_note(nearest, lang)]
            delivered = tpl.insert_after_evidence_head(delivered, notes[0], lang)
        elif unsupported:  # A3: analiz yapıldı, sorudaki desteklenmeyen kısım not edilir
            notes = [tpl.unsupported_note(r, unsupported, calls, lang)]
            delivered = tpl.insert_note(delivered, notes[0], lang)
    delivered_by = "harness" if reason else "model"
    review = (
        "REQUIRED"
        if interrupted or reason == "template"
        or rejected or (setup == "D" and validations and not validations[-1]["ok"])
        else "PENDING"
    )  # fmt: skip
    return {
        "format": fmt,
        "system": fm.SYSTEM_VERSION,
        "model": getattr(model, "model", type(model).__name__),  # günlükte kullanılan model
        "id": run_id,
        "setup": setup,
        "as_of": as_of,
        "lang": lang,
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
        "delivered_by": delivered_by,
        "delivered_reason": reason,
        "model_output": final if answers else None,
        "harness_notes": notes,
        "model_options": getattr(model, "run_options", None),
        "rejected": rejected,
        "truncated": truncated,
        "interrupted": interrupted,
        "human_review": review,
        "_store": records,
        "_timing": {"started_at": started_at, "finished_at": _now(), "tool_calls": tool_times},
    }


def training_examples(conversation: dict) -> list[dict]:
    """Karar noktası başına örnek: bağlam = messages[:index], hedef = messages[index]."""
    msgs = conversation["messages"]
    return [
        {
            "format": conversation["format"],
            "lang": conversation["route"]["lang"],
            "id": f"{conversation['id']}#{i + 1}",
            "state": d["state"],
            "tools": schemas(tuple(d["tools"])),
            "messages": msgs[: d["index"]],
            "target": msgs[d["index"]],
        }
        for i, d in enumerate(conversation["decisions"])
        if d["train"]
    ]
