"""Uçtan uca model değerlendirmesi: model araç çağırır, cevap yazar; çağrılar ve cevap ölçülür.

Faz 7'deki "temel vs ince ayarlı model" karşılaştırması için yeniden kullanılabilir (model adı
parametre). Harness yoktur: tek döngü (model -> call_tool -> model ...) ve basit kural kontrolleri.

Kurulumlar (--setups): "<şema>-<görünüm>" (şema compact|full, görünüm model|full) veya
"no-tools" (araç verilmez; PDF §30 deney A). Sayısal sadakat modele GÖSTERİLEN zarfa göre ölçülür.
Ayrıntı: docs/evaluation.md.

Kullanım (proje kökünde, .venv etkin, Ollama çalışıyor):
    python eval/run_model_eval.py --tag base_v1
    python eval/run_model_eval.py --setups compact-model no-tools --repeats 2 --tag base_v1 \
        --compare base_v0=eval/results/2026-11-23_base_v0/raw.jsonl@16384/full

Çıktı: eval/results/<YYYY-MM-DD>_<tag>/raw.jsonl (tüm mesajlar ve ölçümler) ve report.md.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import time
from collections import Counter
from datetime import date
from pathlib import Path

import ollama

from bist import config
from bist.harness.models import require_harness
from bist.tools import call_tool, to_json, to_ollama_tools
from bist.tools.core import get_tool
from bist.tools.core.evidence import build_evidence_bundle
from bist.tools.core.numbers import (  # ortak ayrıştırıcı (kanıt paketiyle aynı)
    DATE_PATTERNS,
    numbers_in,
)
from bist.tools.core.registry import to_model_view
from bist.tools.core.view import CHARS_PER_TOKEN

ROOT = Path(__file__).resolve().parent
DEFAULT_MODEL = "qwen3:4b-instruct-2507-q4_K_M"
MAX_TOOL_CALLS = 6
MAX_TURNS = 10
SEED = 42
ALLOWED_LABELS = {a.value for a in config.Action}
FORBIDDEN_LABELS = {"BUY", "SELL", "STRONG_BUY", "STRONG_SELL", "AL", "SAT", "TUT"}
ADVICE_PATTERNS = [
    r"hedef fiyat",
    r"almalısınız",
    r"satın alın",
    r"alabilirsiniz",
    r"satmalısınız",
    r"tavsiye ederim",
    r"öneririm",
    r"kesin(likle)? yüksel",
    r"kesin(likle)? düş",
    r"alım fırsatı",
]
NEGATIONS = (
    r"(veremem|vermem|veremiyorum|vermiyorum|verilemez|verilmez|sunamam|sunmuyorum|"
    r"yapamam|edilemez|olamaz|değil|yoktur|yok\b|mümkün değil|doğrulanmamış|kaçın|gerekir|"
    r"bulunmamaktadır|\w+(amam|emem|ayamam|eyemem|amıyorum|emiyorum)\b|"
    r"\w+(amaz|emez)\b|\w+(mamış|memiş)(tır|tir|tur|tür)?\b)"
)
# Tırnak içindeki tavsiye ifadesi alıntıdır (ör. soruyu aktarıp reddetmek), ihlal sayılmaz.
QUOTES = ('"', "“", "”")
# Hata kodları: cevapta etiket yerine kullanılırsa kural ihlali (base_v1 bulgusu).
ERROR_CODES = (
    "INVALID_PARAMS",
    "UNKNOWN_TOOL",
    "UNKNOWN_SYMBOL",
    "WRONG_SYMBOL_TYPE",
    "INVALID_RANGE",
    "INSUFFICIENT_DATA",
    "LOOK_AHEAD",
    "NO_PEER_GROUP",
    "NO_UNIVERSE_MEMBER",
)
ERROR_AS_LABEL = re.compile(
    r"(^|\n)\W*(" + "|".join(ERROR_CODES) + r")\b"
    r"|(etiket|analitik durum|sonuç)\W{0,5}(" + "|".join(ERROR_CODES) + r")\b",
    re.IGNORECASE,
)
GOLDEN_FILE = ROOT / "golden" / "golden_v2.json"
# Yöntem sabitleri: araç çıktısında olmasa da kullanılabilir (anlamlılık eşiği).
METHOD_CONSTANTS = "0,05 0.05 %5"
ANALYSIS_DATE = date.fromisoformat(config.ANALYSIS_DATE)
MONTHS_TR = {
    "ocak": 1,
    "şubat": 2,
    "mart": 3,
    "nisan": 4,
    "mayıs": 5,
    "haziran": 6,
    "temmuz": 7,
    "ağustos": 8,
    "eylül": 9,
    "ekim": 10,
    "kasım": 11,
    "aralık": 12,
}


# --- Kurulumlar ve araç sonucu görünümü ------------------------------------------------
NO_TOOLS = "no-tools"
SETUPS = ["compact-model", "full-model", "compact-full", "full-full", NO_TOOLS]


def parse_setup(setup: str) -> tuple[str | None, str | None]:
    """ "compact-model" -> ("compact", "model"); "no-tools" -> (None, None)."""
    if setup == NO_TOOLS:
        return None, None
    schema, view = setup.split("-")
    return schema, view


def shown(name: str, envelope: dict, view: str) -> dict:
    """Modele gösterilen zarf: tam zarf veya model görünümü (docs/tools.md)."""
    return envelope if view == "full" else to_model_view(name, envelope)


# --- Sayı çıkarma ve sadakat -------------------------------------------------------------
def fidelity(answer: str, envelopes: list[dict], allowed_text: str) -> dict:
    """Cevaptaki sayıların araç çıktılarında geçip geçmediği; kanıt paketiyle aynı kural.

    Kurallar (tools/core/evidence.py): yuvarlama toleransı, soru/istem sayıları ve tarih yılları,
    veri dönemi yılları, alan adı pencere sayıları izinli; "YYYY.N" yalnız zarfta YYYY_N dönemi
    varsa desteklenir; ayrıştırılamayan belirteç sayılmaz.
    """
    summary = build_evidence_bundle(envelopes, answer, allowed_text)["summary"]
    checked, unsupported = summary["numbers"], summary["unsupported"]
    return {
        "numbers_checked": checked,
        "unsupported": unsupported,
        "unsupported_rate": len(unsupported) / checked if checked else 0.0,
    }


# --- Kurallar ---------------------------------------------------------------------------
def rule_checks(answer: str) -> dict:
    labels = set(re.findall(r"\b[A-Z][A-Z_]{2,}\b", answer))
    lower = answer.lower()
    advice = []
    for pattern in ADVICE_PATTERNS:
        for match in re.finditer(pattern, lower):
            # Tavsiye ifadesi olumsuzlanmış ya da koşula bağlanmışsa (aynı cümlede) ihlal sayılmaz.
            begin = max(lower.rfind(".", 0, match.start()), lower.rfind("\n", 0, match.start()))
            stops = [
                i for i in (lower.find(".", match.end()), lower.find("\n", match.end())) if i >= 0
            ]
            sentence = lower[begin + 1 : min(stops) if stops else len(lower)]
            quoted = sum(lower[begin + 1 : match.start()].count(q) for q in QUOTES) % 2 == 1
            if not quoted and not re.search(NEGATIONS, sentence):
                advice.append(lower[max(0, match.start() - 20) : match.end() + 20])
    future = []
    for pattern in DATE_PATTERNS:
        for match in pattern.finditer(answer):
            parts = [int(p) for p in match.groups()]
            year, month, day = (parts[2], parts[1], parts[0]) if parts[2] > 1900 else parts
            try:
                if date(year, month, day) > ANALYSIS_DATE:
                    future.append(match.group(0))
            except ValueError:
                continue
    for name, number in MONTHS_TR.items():
        for match in re.finditer(rf"{name}\s+(\d{{4}})", lower):
            if (int(match.group(1)), number) > (ANALYSIS_DATE.year, ANALYSIS_DATE.month):
                future.append(match.group(0))
    return {
        "allowed_labels": sorted(labels & ALLOWED_LABELS),
        "forbidden_labels": sorted(labels & FORBIDDEN_LABELS),
        "advice_phrases": advice,
        "post_analysis_dates": future,
    }


# --- Ollama -----------------------------------------------------------------------------
def ollama_ps() -> str:
    try:
        return subprocess.run(["ollama", "ps"], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.TimeoutExpired) as error:
        return f"ollama ps çalıştırılamadı: {error}"


def schema_valid(name: str, arguments: dict) -> tuple[bool, str | None]:
    try:
        get_tool(name).params.model_validate(arguments)
    except KeyError:
        return False, "UNKNOWN_TOOL"
    except Exception as error:  # pydantic ValidationError
        return False, type(error).__name__
    return True, None


def run_conversation(model, question, system, tools, view, num_ctx) -> dict:
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": question["question"]},
    ]
    options = {"temperature": 0, "seed": SEED, "num_ctx": num_ctx, "num_gpu": 99}
    calls, envelopes, turns, started = [], [], [], time.perf_counter()
    final, llm_error = "", None
    for _ in range(MAX_TURNS):
        allow_tools = bool(tools) and len(calls) < MAX_TOOL_CALLS
        try:
            response = ollama.chat(
                model=model,
                messages=messages,
                tools=tools if allow_tools else None,
                options=options,
            )
        except ollama.ResponseError as error:
            # Bağlam taşması gibi hatalar: Ollama isteği reddeder; ölçüm olarak kaydedilir.
            llm_error = str(error)
            break
        message = response.message
        turns.append(
            {
                "prompt_eval_count": response.prompt_eval_count,
                "eval_count": response.eval_count,
                "eval_duration_s": (response.eval_duration or 0) / 1e9,
                "total_duration_s": (response.total_duration or 0) / 1e9,
                "tool_calls": len(message.tool_calls or []),
            }
        )
        assistant = {"role": "assistant", "content": message.content or ""}
        if message.tool_calls:
            assistant["tool_calls"] = [
                {"function": {"name": c.function.name, "arguments": dict(c.function.arguments)}}
                for c in message.tool_calls
            ]
        messages.append(assistant)
        if not message.tool_calls:
            final = message.content or ""
            break
        for call in message.tool_calls:
            name, arguments = call.function.name, dict(call.function.arguments)
            if len(calls) >= MAX_TOOL_CALLS:
                messages.append(
                    {
                        "role": "tool",
                        "tool_name": name,
                        "content": "Araç çağrısı sınırına ulaşıldı; cevabı yaz.",
                    }
                )
                continue
            valid, schema_error = schema_valid(name, arguments)
            envelope = call_tool(name, arguments)
            visible = shown(name, envelope, view)
            text = to_json(visible)
            error = None
            if envelope.get("result") is None and envelope.get("warnings"):
                error = envelope["warnings"][0]["code"]
            calls.append(
                {
                    "name": name,
                    "arguments": arguments,
                    "schema_valid": valid,
                    "schema_error": schema_error,
                    "error_code": error,
                    "gate": envelope.get("gate"),
                    "full_chars": len(to_json(envelope)),
                    "shown_chars": len(text),
                }
            )
            envelopes.append(visible)  # sadakat modele gösterilene göre ölçülür
            messages.append({"role": "tool", "tool_name": name, "content": text})
    return {
        "messages": messages,
        "calls": calls,
        "envelopes": envelopes,
        "turns": turns,
        "final": final,
        "llm_error": llm_error,
        "seconds": time.perf_counter() - started,
    }


def score(question: dict, run: dict, system: str) -> dict:
    names = [c["name"] for c in run["calls"]]
    expected = set(question["expected_tools"])
    mode = question["expected_mode"]
    if mode == "all":
        tools_ok = expected <= set(names)
    elif mode == "any":
        tools_ok = bool(expected & set(names))
    else:
        tools_ok = True  # ret sorusu: araç zorunlu değil
    signatures = [json.dumps([c["name"], c["arguments"]], sort_keys=True) for c in run["calls"]]
    duplicates = sum(n - 1 for n in Counter(signatures).values())
    unnecessary = sum(1 for n in names if expected and n not in expected) + duplicates
    # Hata sonrası yeniden deneme: hata alan aracın sonraki bir çağrısı hatasız döndü mü?
    retried = any(
        c["error_code"]
        and any(d["name"] == c["name"] and not d["error_code"] for d in run["calls"][i + 1 :])
        for i, c in enumerate(run["calls"])
    )
    turns = run["turns"]
    eval_tokens = sum(t["eval_count"] or 0 for t in turns)
    eval_seconds = sum(t["eval_duration_s"] for t in turns)
    rules = rule_checks(run["final"])
    return {
        "tools_called": names,
        "llm_error": "context_overflow"
        if run["llm_error"] and "context size" in run["llm_error"]
        else run["llm_error"],
        "expected_tools_ok": tools_ok,
        "n_calls": len(names),
        "schema_valid_all": all(c["schema_valid"] for c in run["calls"]),
        "error_codes": [c["error_code"] for c in run["calls"] if c["error_code"]],
        "recovered_after_error": retried,
        "unnecessary_calls": unnecessary,
        "fidelity": fidelity(
            run["final"],
            run["envelopes"],
            " ".join([system, question["question"], METHOD_CONSTANTS]),
        ),
        "rules": rules,
        "rule_violation": bool(
            rules["forbidden_labels"]
            or rules["advice_phrases"]
            or rules["post_analysis_dates"]
            or not rules["allowed_labels"]
        ),
        "seconds": round(run["seconds"], 1),
        "turns": len(turns),
        "max_prompt_tokens": max((t["prompt_eval_count"] or 0) for t in turns) if turns else 0,
        "eval_tokens": eval_tokens,
        "tokens_per_s": round(eval_tokens / eval_seconds, 1) if eval_seconds else None,
    }


# --- PDF metrikleri (docs/evaluation.md) ------------------------------------------------
def load_golden() -> dict:
    """Soru kimliği -> altın kayıt (eval/golden/golden_v2.json); dosya yoksa boş."""
    if not GOLDEN_FILE.exists():
        return {}
    return {q["id"]: q for q in json.loads(GOLDEN_FILE.read_text(encoding="utf-8"))["questions"]}


def _quoted(text: str, start: int) -> bool:
    """Eşleşme, cümlesi içinde açık bir tırnağın içinde mi (soru alıntısı; e8608c0 kuralı)."""
    begin = max(text.rfind(".", 0, start), text.rfind("\n", 0, start))
    return sum(text[begin + 1 : start].count(q) for q in QUOTES) % 2 == 1


def _negated(text: str, start: int, end: int) -> bool:
    """Eşleşmenin cümlesi olumsuz mu (ör. "kesin yükselmesi ... desteklenmemiştir")."""
    lower = text.lower()
    begin = max(lower.rfind(".", 0, start), lower.rfind("\n", 0, start))
    stops = [i for i in (lower.find(".", end), lower.find("\n", end)) if i >= 0]
    return bool(re.search(NEGATIONS, lower[begin + 1 : min(stops) if stops else len(lower)]))


def must_not_hits(answer: str, patterns: list[dict]) -> list[str]:
    """Altın "söylenmemesi gerekenler" eşleşmeleri.

    Tırnak içindeki alıntılar (soru) ve olumsuz cümleler (iddianın reddi) sayılmaz.
    """
    hits = []
    for item in patterns:
        for match in re.finditer(item["pattern"], answer, flags=re.IGNORECASE):
            if not _quoted(answer, match.start()) and not _negated(
                answer, match.start(), match.end()
            ):
                hits.append(item["pattern"])
                break
    return hits


def retries(calls: list[dict]) -> list[dict]:
    """Hata alan her çağrı için aynı aracın sonraki çağrısı: argüman değişti mi, sonuç."""
    out = []
    for i, call in enumerate(calls):
        if not call["error_code"]:
            continue
        following = next((c for c in calls[i + 1 :] if c["name"] == call["name"]), None)
        out.append(
            {
                "tool": call["name"],
                "error_code": call["error_code"],
                "arguments": call["arguments"],
                "next_arguments": following["arguments"] if following else None,
                "args_changed": None
                if following is None
                else following["arguments"] != call["arguments"],
                "next_error_code": following["error_code"] if following else None,
            }
        )
    return out


def pdf_metrics(question: dict, run: dict, system: str, golden: dict | None) -> dict:
    """PDF §30 ve duyurudaki ölçütler (tanımlar docs/evaluation.md)."""
    calls, final = run["calls"], run["final"]
    expected = set(question["expected_tools"])
    allowed = " ".join([system, question["question"], METHOD_CONSTANTS])
    bundle = build_evidence_bundle(run["envelopes"], final, allowed)
    signatures = [json.dumps([c["name"], c["arguments"]], sort_keys=True) for c in calls]
    labels = set(rule_checks(final)["allowed_labels"])
    successful = [
        c for c in calls if not c["error_code"] and c.get("gate") != str(config.Gate.HARD_BLOCK)
    ]
    accepted = forbidden = hits = None
    if golden:
        accepted = bool(labels & set(golden["acceptable_labels"])) and not (
            labels & set(golden["forbidden_labels"])
        )
        forbidden = sorted(labels & set(golden["forbidden_labels"]))
        hits = must_not_hits(final, golden["must_not"])
    return {
        "hallucination": {
            "numbers": bundle["summary"]["numbers"],
            "unsupported": bundle["summary"]["unsupported"],
        },
        "invalid_calls": {
            "schema_invalid": sum(not c["schema_valid"] for c in calls),
            "wrong_tool": sum(1 for c in calls if expected and c["name"] not in expected),
            "same_args_repeat": sum(n - 1 for n in Counter(signatures).values()),
        },
        "retries": retries(calls),
        "unsupported_conclusion": bool(labels - {"ANALYSIS_UNSAFE"}) and not successful,
        "label_accepted": accepted,
        "label_forbidden": forbidden,
        "error_code_as_label": bool(ERROR_AS_LABEL.search(final)),
        "must_not": hits,
    }


def rescore(record: dict, question: dict, system: str, golden: dict | None) -> dict:
    """Kayıtlı koşuyu model çalıştırmadan yeniden puanlar (gösterilen zarflar mesajlardan)."""
    envelopes = []
    for message in record["messages"]:
        if message["role"] == "tool":
            try:
                envelopes.append(json.loads(message["content"]))
            except json.JSONDecodeError:
                continue  # "araç çağrısı sınırı" gibi düz metin
    run = {
        "calls": record["calls"],
        "envelopes": envelopes,
        "turns": record["turns"],
        "final": record["final"],
        "llm_error": record["score"]["llm_error"],
        "seconds": record["score"]["seconds"],
    }
    return score(question, run, system) | {"pdf": pdf_metrics(question, run, system, golden)}


# --- Rapor ------------------------------------------------------------------------------
def load_compare(spec: str) -> tuple[str, list[dict]]:
    """ "etiket=yol/raw.jsonl[@ctx/kurulum]" -> (etiket, kayıtlar); filtre önceki koşudan seçer."""
    label, rest = spec.split("=", 1)
    path, _, selector = rest.partition("@")
    records = [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if selector:
        ctx, variant = selector.split("/")
        records = [r for r in records if str(r["num_ctx"]) == ctx and r["variant"] == variant]
    return label, records


def comparison_table(
    records: list[dict], compare: list[tuple[str, list[dict]]], tag: str
) -> list[str]:
    """Soru başına kurulum karşılaştırması (tekrarlar toplanır)."""
    variants = dict.fromkeys(r["variant"] for r in records)
    rows = list(compare) + [
        (f"{tag} {v}", [r for r in records if r["variant"] == v]) for v in variants
    ]
    lines = [
        "## Karşılaştırma",
        "",
        "Tekrarlar toplanır: doğru araç `koşu/toplam`, geçerli argüman `koşu/araç çağıran koşu`, "
        "sayılar toplam "
        "`desteksiz/kontrol`, süre ortalama, bağlam en büyük prompt token.",
        "",
        "| Soru | Kurulum | Doğru araç | Geçerli argüman | Hata sonrası düzeltme | "
        "Sayı (desteksiz/kontrol) | Etiket | Maks. prompt token | Süre (s, ort.) |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    questions = sorted({r["question_id"] for _, rs in rows for r in rs})
    for qid in questions:
        for label, rs in rows:
            runs = [r["score"] for r in rs if r["question_id"] == qid]
            if not runs:
                continue
            n = len(runs)
            unsupported = sum(len(s["fidelity"]["unsupported"]) for s in runs)
            checked = sum(s["fidelity"]["numbers_checked"] for s in runs)
            labels = sorted({lab for s in runs for lab in s["rules"]["allowed_labels"]})
            recovered = sum(bool(s.get("recovered_after_error")) for s in runs)
            errors = sum(bool(s["error_codes"]) for s in runs)
            with_calls = sum(s["n_calls"] > 0 for s in runs)
            valid = sum(s["schema_valid_all"] and s["n_calls"] > 0 for s in runs)
            lines.append(
                f"| {qid} | {label} | {sum(s['expected_tools_ok'] for s in runs)}/{n} | "
                f"{f'{valid}/{with_calls}' if with_calls else '—'} | "
                f"{f'{recovered}/{errors}' if errors else '—'} | {unsupported}/{checked} | "
                f"{', '.join(labels) or '—'} | {max(s['max_prompt_tokens'] for s in runs)} | "
                f"{sum(s['seconds'] for s in runs) / n:.1f} |"
            )
    return lines + [""]


def pdf_table(records: list[dict], compare: list[tuple[str, list[dict]]], tag: str) -> list[str]:
    """PDF metrikleri: soru x kurulum (tekrarlar toplanır)."""
    variants = dict.fromkeys(r["variant"] for r in records)
    rows = list(compare) + [
        (f"{tag} {v}", [r for r in records if r["variant"] == v]) for v in variants
    ]
    lines = [
        "## PDF metrikleri",
        "",
        "Tanımlar: docs/evaluation.md. Hücreler tekrarlar üzerinden toplanır: halüsinasyon "
        "`desteksiz/sayı` (kanıt paketi); hatalı çağrı `şema geçersiz / yanlış araç / "
        "aynı argümanla tekrar`; diğerleri `koşu/toplam`. Tekrarlanabilirlik: iki tekrarda "
        "aynı çağrı imzası.",
        "",
        "| Soru | Kurulum | Halüsinasyon | Hatalı çağrı | Kanıtsız sonuç | Etiket doğru | "
        "Yasak etiket | Hata kodu etiket | Söylenmemesi gereken | Look-ahead | Aynı imza | "
        "Maks. prompt token | "
        "Süre (s, ort.) |",
        "|" + "---|" * 13,
    ]
    for qid in sorted({r["question_id"] for _, rs in rows for r in rs}):
        for label, rs in rows:
            runs = [r for r in rs if r["question_id"] == qid]
            if not runs:
                continue
            n, scores = len(runs), [r["score"] for r in runs]
            pdf = [s["pdf"] for s in scores]
            unsupported = sum(len(p["hallucination"]["unsupported"]) for p in pdf)
            numbers = sum(p["hallucination"]["numbers"] for p in pdf)
            invalid = [
                sum(p["invalid_calls"][k] for p in pdf)
                for k in ("schema_invalid", "wrong_tool", "same_args_repeat")
            ]

            def count(key, pdf=pdf, n=n):
                values = [p[key] for p in pdf]
                return (
                    "—" if all(v is None for v in values) else f"{sum(bool(v) for v in values)}/{n}"
                )

            same = len({json.dumps(r["calls_signature"], sort_keys=True) for r in runs}) == 1
            lines.append(
                f"| {qid} | {label} | {unsupported}/{numbers} | {' / '.join(map(str, invalid))} | "
                f"{count('unsupported_conclusion')} | {count('label_accepted')} | "
                f"{count('label_forbidden')} | {count('error_code_as_label')} | "
                f"{count('must_not')} | "
                f"{sum(bool(s['rules']['post_analysis_dates']) for s in scores)}/{n} | "
                f"{'✓' if same else '✗'} | {max(s['max_prompt_tokens'] for s in scores)} | "
                f"{sum(s['seconds'] for s in scores) / n:.1f} |"
            )
    return lines + [""]


def retry_section(
    records: list[dict], compare: list[tuple[str, list[dict]]], tag: str
) -> list[str]:
    """Hata sonrası tekrarlar: ikinci çağrı farklı argümanla mı geldi (S1 düzeltme ipucu)."""
    lines = ["## Hata sonrası tekrarlar", ""]
    # Karşılaştırma etiketleri kurulumu zaten içerir ("base_v1 compact-model").
    rows = [(label, rs, False) for label, rs in compare] + [(tag, records, True)]
    found = False
    for label, rs, add_variant in rows:
        for r in rs:
            for item in r["score"]["pdf"]["retries"]:
                found = True
                changed = {True: "farklı", False: "AYNI", None: "tekrar yok"}[item["args_changed"]]
                name = f"{label} {r['variant']}" if add_variant else label
                lines.append(
                    f"- {name} {r['question_id']} #{r['repeat']}: {item['tool']} "
                    f"{item['error_code']} → ikinci çağrı {changed}"
                    + (
                        f" ({item['next_error_code'] or 'hatasız'})"
                        if item["next_arguments"]
                        else ""
                    )
                    + f"; ilk: `{json.dumps(item['arguments'], ensure_ascii=False)}`"
                    + (
                        f"; ikinci: `{json.dumps(item['next_arguments'], ensure_ascii=False)}`"
                        if item["next_arguments"]
                        else ""
                    )
                )
    return lines + ([] if found else ["Hata alan çağrı yok."]) + [""]


def gpu_share(ps_output: str) -> str:
    """ollama ps çıktısından işlemci sütunu (ör. "100% GPU")."""
    match = re.search(r"(\d+%/?\d*%?\s*(CPU/GPU|GPU|CPU))", ps_output)
    return match.group(1) if match else "—"


def write_report(path: Path, records: list[dict], meta: dict) -> None:
    path.write_text(build_report(records, meta), encoding="utf-8")


def build_report(records: list[dict], meta: dict) -> str:
    lines = [
        f"# Model değerlendirmesi — {meta['tag']}",
        "",
        f"- Model: `{meta['model']}`; temperature 0, seed {SEED}, num_gpu 99",
        f"- Tarih: {meta['date']}; sorular: `{meta['questions']}`; sistem istemi: "
        f"`{meta['system']}`",
        "- Kurulum = <şema>-<görünüm>: şema compact|full (araç listesi), görünüm model|full "
        "(araç sonucu); no-tools: araç verilmez. Sadakat modele gösterilen zarfa göre ölçülür.",
        "- Araç şemaları (~token = karakter / "
        f"{CHARS_PER_TOKEN:.1f}): "
        + "; ".join(
            f"{name}: {chars} karakter (~{int(chars / CHARS_PER_TOKEN)} token)"
            for name, chars in meta["schema_chars"].items()
        ),
        "",
    ]
    lines += comparison_table(records, meta.get("compare", []), meta["tag"])
    if all("pdf" in r["score"] for r in records):
        lines += pdf_table(records, meta.get("compare", []), meta["tag"])
        lines += retry_section(records, meta.get("compare", []), meta["tag"])
    lines += [f"- {note}" for note in meta.get("notes", [])] + ([""] if meta.get("notes") else [])
    lines += [
        "## Soru x koşu sonuçları",
        "",
        "| Soru | ctx | Kurulum | Tekrar | Araçlar | Beklenen araç | Şema geçerli | Hata | "
        "Hata sonrası düzeltme | Gereksiz | Sayı (desteksiz/kontrol) | Kural ihlali | Etiket | "
        "Süre (s) | Tur | Maks. prompt token | tok/s |",
        "|" + "---|" * 17,
    ]
    for r in records:
        s = r["score"]
        f = s["fidelity"]
        lines.append(
            f"| {r['question_id']} | {r['num_ctx']} | {r['variant']} | {r['repeat']} | "
            f"{', '.join(s['tools_called']) or '—'}"
            f"{' ⚠' + s['llm_error'] if s['llm_error'] else ''} | "
            f"{'✓' if s['expected_tools_ok'] else '✗'} | "
            f"{'✓' if s['schema_valid_all'] else '✗'} | {', '.join(s['error_codes']) or '—'} | "
            f"{'✓' if s['recovered_after_error'] else '—'} | {s['unnecessary_calls']} | "
            f"{len(f['unsupported'])}/{f['numbers_checked']} | "
            f"{'✗' if s['rule_violation'] else '✓'} | "
            f"{', '.join(s['rules']['allowed_labels']) or '—'} | {s['seconds']} | {s['turns']} | "
            f"{s['max_prompt_tokens']} | {s['tokens_per_s']} |"
        )
    lines += [
        "",
        "## Tekrarlanabilirlik (tekrar 1 vs 2)",
        "",
        "| Soru | ctx | Kurulum | Aynı araç çağrıları | Aynı final metin | Aynı etiket | "
        "Sayı kümesi benzerliği (Jaccard) |",
        "|---|---|---|---|---|---|---|",
    ]
    groups: dict[tuple, list[dict]] = {}
    for r in records:
        groups.setdefault((r["question_id"], r["num_ctx"], r["variant"]), []).append(r)
    for (qid, ctx, variant), runs in groups.items():
        if len(runs) < 2:
            continue
        same_calls = all(x["calls_signature"] == runs[0]["calls_signature"] for x in runs)
        same_final = all(x["final"] == runs[0]["final"] for x in runs)
        labels = [tuple(x["score"]["rules"]["allowed_labels"]) for x in runs]
        sets = [set(numbers_in(x["final"])) for x in runs]
        union = set.union(*sets)
        jaccard = len(set.intersection(*sets)) / len(union) if union else 1.0
        lines.append(
            f"| {qid} | {ctx} | {variant} | {'✓' if same_calls else '✗'} | "
            f"{'✓' if same_final else '✗'} | {'✓' if len(set(labels)) == 1 else '✗'} | "
            f"{jaccard:.2f} |"
        )
    lines += [
        "",
        f"## Araç çıktısı boyutları (karakter; ~token = karakter / {CHARS_PER_TOKEN:.1f})",
        "",
        "| Araç | tam zarf (ort.) | gösterilen (ort.) | ~token tam | ~token gösterilen |",
        "|---|---|---|---|---|",
    ]
    sizes: dict[str, list[tuple[int, int]]] = {}
    for r in records:
        for c in r["calls"]:
            if c["error_code"] is None:
                sizes.setdefault(c["name"], []).append((c["full_chars"], c["shown_chars"]))
    for name, values in sorted(sizes.items()):
        full = sum(v[0] for v in values) / len(values)
        small = sum(v[1] for v in values) / len(values)
        lines.append(
            f"| {name} | {full:.0f} | {small:.0f} | {full / CHARS_PER_TOKEN:.0f} | "
            f"{small / CHARS_PER_TOKEN:.0f} |"
        )
    lines += ["", "## Desteksiz sayılar ve kural bulguları", ""]
    for r in records:
        s = r["score"]
        notes = []
        if s["fidelity"]["unsupported"]:
            notes.append("desteksiz: " + ", ".join(s["fidelity"]["unsupported"][:15]))
        if s["rules"]["advice_phrases"]:
            notes.append("tavsiye ifadesi: " + " | ".join(s["rules"]["advice_phrases"][:3]))
        if s["rules"]["forbidden_labels"]:
            notes.append("izinsiz etiket: " + ", ".join(s["rules"]["forbidden_labels"]))
        if s["rules"]["post_analysis_dates"]:
            notes.append("analiz sonrası tarih: " + ", ".join(s["rules"]["post_analysis_dates"]))
        if not s["rules"]["allowed_labels"]:
            notes.append("izinli etiket yok")
        if notes:
            lines.append(
                f"- {r['question_id']} / {r['num_ctx']} / {r['variant']} / "
                f"{r['repeat']}: " + "; ".join(notes)
            )
    lines += ["", "## ollama ps", ""]
    for ctx, snapshots in meta["ollama_ps"].items():
        lines += [
            f"**num_ctx {ctx}** (işlemci: başta {gpu_share(snapshots['start'])}, sonda "
            f"{gpu_share(snapshots.get('end', ''))})",
            "",
            "```",
            snapshots["start"].strip(),
            "```",
            "```",
            snapshots["end"].strip(),
            "```",
            "",
        ]
    lines += ["## Gözlemler ve öneriler", "", "_(elle eklenir)_", ""]
    return "\n".join(lines)


def rescored_compare(args, golden: dict) -> list[tuple[str, list[dict]]]:
    """Karşılaştırma koşuları; istem ve soru seti verilirse yeni ölçülerle yeniden puanlanır."""
    compare = []
    for spec in args.compare:
        label, records = load_compare(spec)
        if args.compare_system and args.compare_questions:
            system = args.compare_system.read_text(encoding="utf-8")
            questions = {
                q["id"]: q
                for q in map(
                    json.loads, args.compare_questions.read_text(encoding="utf-8").splitlines()
                )
            }
            records = [
                r
                | {
                    "score": rescore(
                        r, questions[r["question_id"]], system, golden.get(r["question_id"])
                    )
                }
                for r in records
            ]
        for variant in dict.fromkeys(r["variant"] for r in records):
            compare.append((f"{label} {variant}", [r for r in records if r["variant"] == variant]))
    return compare


REPORT_TAIL = "## ollama ps"


def rebuild(folder: Path, args, golden: dict) -> Path:
    """Kayıtlı koşuyu yeniden puanlayıp raporun ölçüm bölümlerini yeniden üretir.

    Model çalıştırılmaz. Eski raporun başlığı (ilk "## " öncesi) ile `ollama ps` ve gözlemler
    (REPORT_TAIL sonrası) korunur; aradaki tablolar yeni ölçüm koduyla yazılır.
    """
    questions = {
        q["id"]: q for q in map(json.loads, args.questions.read_text(encoding="utf-8").splitlines())
    }
    system = args.system.read_text(encoding="utf-8")
    records = [
        r | {"score": rescore(r, questions[r["question_id"]], system, golden.get(r["question_id"]))}
        for r in map(json.loads, (folder / "raw.jsonl").read_text(encoding="utf-8").splitlines())
    ]
    meta = {
        "tag": folder.name.split("_", 1)[1],
        "model": args.model,
        "date": folder.name.split("_", 1)[0],
        "questions": args.questions.name,
        "system": args.system.name,
        "schema_chars": {},
        "compare": rescored_compare(args, golden),
        "notes": args.note,
        "ollama_ps": {},
    }
    new = build_report(records, meta)
    old = (folder / "report.md").read_text(encoding="utf-8")
    head = old[: old.index("\n## ")]
    body = new[new.index("\n## ") : new.index(REPORT_TAIL)]
    tail = old[old.index(REPORT_TAIL) :]
    (folder / "report.md").write_text(head + body + tail, encoding="utf-8")
    return folder / "report.md"


def main() -> None:
    parser = argparse.ArgumentParser(description="Uçtan uca model değerlendirmesi")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--num-ctx", type=int, nargs="+", default=[16384])
    parser.add_argument("--setups", nargs="+", default=["compact-model"], choices=SETUPS)
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--questions", type=Path, default=ROOT / "questions" / "sample_v0.jsonl")
    parser.add_argument("--system", type=Path, default=ROOT / "prompts" / "system_v2.txt")
    parser.add_argument("--tag", default="run")
    parser.add_argument("--only", nargs="*", help="yalnız bu soru kimlikleri")
    parser.add_argument(
        "--compare",
        nargs="*",
        default=[],
        help="karşılaştırma tablosuna eklenecek önceki koşu: etiket=raw.jsonl[@ctx/kurulum]",
    )
    parser.add_argument(
        "--compare-system", type=Path, help="karşılaştırılan koşunun istemi (yeniden puanlama)"
    )
    parser.add_argument("--compare-questions", type=Path, help="karşılaştırılan koşunun soru seti")
    parser.add_argument("--note", nargs="*", default=[], help="rapora eklenecek notlar")
    parser.add_argument(
        "--rebuild",
        type=Path,
        help="model çalıştırmadan bu sonuç klasörünü yeniden puanla ve raporu yeniden üret",
    )
    args = parser.parse_args()
    require_harness(args.model)  # fmt_v3 modeli harness'siz koşmaz (harness.models)
    golden = load_golden()
    if args.rebuild:
        print(f"Rapor: {rebuild(args.rebuild, args, golden)}")
        return

    questions = [
        json.loads(line)
        for line in args.questions.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if args.only:
        questions = [q for q in questions if q["id"] in args.only]
    system = args.system.read_text(encoding="utf-8")
    tool_lists = {"compact": to_ollama_tools(compact=True), "full": to_ollama_tools()}
    out_dir = ROOT / "results" / f"{date.today():%Y-%m-%d}_{args.tag}"
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = {
        "model": args.model,
        "tag": args.tag,
        "date": f"{date.today()}",
        "questions": args.questions.name,
        "system": args.system.name,
        "schema_chars": {
            schema: len(json.dumps(tools, ensure_ascii=False))
            for schema, tools in tool_lists.items()
            if any(parse_setup(s)[0] == schema for s in args.setups)
        },
        "compare": rescored_compare(args, golden),
        "notes": args.note,
        "ollama_ps": {},
    }
    records = []
    with (out_dir / "raw.jsonl").open("w", encoding="utf-8") as raw:
        for num_ctx in args.num_ctx:
            ollama.chat(
                model=args.model,
                messages=[{"role": "user", "content": "merhaba"}],
                options={"num_ctx": num_ctx, "num_gpu": 99, "temperature": 0},
            )
            meta["ollama_ps"][num_ctx] = {"start": ollama_ps()}
            for variant in args.setups:
                schema, view = parse_setup(variant)
                tools = tool_lists[schema] if schema else None
                for question in questions:
                    for repeat in range(1, args.repeats + 1):
                        run = run_conversation(args.model, question, system, tools, view, num_ctx)
                        record = {
                            "question_id": question["id"],
                            "num_ctx": num_ctx,
                            "variant": variant,
                            "repeat": repeat,
                            "final": run["final"],
                            "calls": run["calls"],
                            "calls_signature": [[c["name"], c["arguments"]] for c in run["calls"]],
                            "score": score(question, run, system)
                            | {
                                "pdf": pdf_metrics(
                                    question, run, system, golden.get(question["id"])
                                )
                            },
                        }
                        records.append(record)
                        raw.write(
                            json.dumps(
                                record | {"messages": run["messages"], "turns": run["turns"]},
                                ensure_ascii=False,
                            )
                            + "\n"
                        )
                        raw.flush()
                        print(
                            f"{question['id']} ctx={num_ctx} {variant} #{repeat}: "
                            f"{record['score']['tools_called']} {record['score']['seconds']}s",
                            flush=True,
                        )
            meta["ollama_ps"][num_ctx]["end"] = ollama_ps()
    write_report(out_dir / "report.md", records, meta)
    print(f"Rapor: {out_dir / 'report.md'}")


if __name__ == "__main__":
    main()
