"""Uçtan uca model değerlendirmesi: model araç çağırır, cevap yazar; çağrılar ve cevap ölçülür.

Faz 7'deki "temel vs ince ayarlı model" karşılaştırması için yeniden kullanılabilir (model adı
parametre). Harness yoktur: tek döngü (model -> call_tool -> model ...) ve basit kural kontrolleri.

Kullanım (proje kökünde, .venv etkin, Ollama çalışıyor):
    python eval/run_model_eval.py
    python eval/run_model_eval.py --model qwen3:4b-instruct-2507-q4_K_M --num-ctx 8192 16384 \
        --variants full compact --repeats 2 --tag base_v0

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
from bist.tools import call_tool, to_json, to_ollama_tools
from bist.tools.core import get_tool

ROOT = Path(__file__).resolve().parent
DEFAULT_MODEL = "qwen3:4b-instruct-2507-q4_K_M"
MAX_TOOL_CALLS = 6
MAX_TURNS = 10
SEED = 42
CHARS_PER_TOKEN = 3.2  # JSON + Türkçe için kaba tahmin (gerçek değer: prompt_eval_count)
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
    r"yapamam|edilemez|olamaz|değil|yoktur|mümkün değil|doğrulanmamış|kaçın|gerekir|"
    r"\w+(amam|emem|ayamam|eyemem|amıyorum|emiyorum)\b)"
)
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


# --- Araç sonucu görünümü --------------------------------------------------------------
def compact(envelope: dict) -> dict:
    """Modele verilecek kısaltılmış zarf: sources ve params çıkarılır (Faz 4'te harness'e)."""
    return {k: v for k, v in envelope.items() if k not in ("sources", "params")}


def render(envelope: dict, variant: str) -> str:
    return to_json(envelope if variant == "full" else compact(envelope))


# --- Sayı çıkarma ve sadakat -------------------------------------------------------------
NUMBER = re.compile(r"(?<![\w.,])[-−]?\d[\d.,]*\d|(?<![\w.,])[-−]?\d")
DATE_PATTERNS = [
    re.compile(r"\b(\d{1,2})[./](\d{1,2})[./](\d{4})\b"),
    re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"),
]


def strip_dates(text: str) -> str:
    for pattern in DATE_PATTERNS:
        text = pattern.sub(" ", text)
    return re.sub(r"^\s*\d+[.)]\s", " ", text, flags=re.MULTILINE)  # liste numaraları


def candidates(token: str) -> list[float]:
    """Türkçe/İngilizce biçimlerin olası sayısal yorumları."""
    sign = -1 if token[0] in "-−" else 1
    body = token.lstrip("-−")
    options = set()
    if "." in body and "," in body:
        if body.rfind(",") > body.rfind("."):  # 1.234,56
            options.add(body.replace(".", "").replace(",", "."))
        else:  # 1,234.56
            options.add(body.replace(",", ""))
    elif "," in body:
        options.add(body.replace(",", "."))
        if re.fullmatch(r"\d{1,3}(,\d{3})+", body):
            options.add(body.replace(",", ""))
    elif "." in body:
        options.add(body)
        if re.fullmatch(r"\d{1,3}(\.\d{3})+", body):
            options.add(body.replace(".", ""))
    else:
        options.add(body)
    values = []
    for option in options:
        try:
            values.append(sign * float(option))
        except ValueError:
            continue
    return values


def decimals(token: str) -> int:
    body = token.lstrip("-−")
    separator = max(body.rfind(","), body.rfind("."))
    if separator < 0:
        return 0
    tail = body[separator + 1 :]
    return len(tail) if len(tail) != 3 else 0  # 1.234 -> binlik ayırıcı varsayımı


def numbers_in(text: str) -> list[str]:
    return [m.group(0) for m in NUMBER.finditer(strip_dates(text))]


def tool_numbers(envelopes: list[dict]) -> set[float]:
    values: set[float] = set()

    def walk(node):
        if isinstance(node, dict):
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
        elif isinstance(node, bool):
            return
        elif isinstance(node, int | float):
            values.add(float(node))
        elif isinstance(node, str):
            for token in numbers_in(node):
                values.update(candidates(token))

    for envelope in envelopes:
        walk(envelope)
    return values


def fidelity(answer: str, envelopes: list[dict], allowed_text: str) -> dict:
    """Cevaptaki sayıların araç çıktılarında (yuvarlama toleransıyla) geçip geçmediği."""
    known = tool_numbers(envelopes)
    prompt_numbers = {v for t in numbers_in(allowed_text) for v in candidates(t)}
    checked, unsupported = 0, []
    for token in numbers_in(answer):
        values = candidates(token)
        if not values:
            continue
        tolerance = 0.5 * 10 ** (-decimals(token)) + 1e-9
        if any(abs(v) in {abs(p) for p in prompt_numbers} for v in values):
            continue  # soruda veya sistem isteminde geçen sayı (tarih aralığı, ufuk)
        checked += 1
        if not any(abs(abs(v) - abs(k)) <= tolerance for v in values for k in known):
            unsupported.append(token)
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
            if not re.search(NEGATIONS, sentence):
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


def run_conversation(model, question, system, tools, variant, num_ctx) -> dict:
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": question["question"]},
    ]
    options = {"temperature": 0, "seed": SEED, "num_ctx": num_ctx, "num_gpu": 99}
    calls, envelopes, turns, started = [], [], [], time.perf_counter()
    final, llm_error = "", None
    for _ in range(MAX_TURNS):
        allow_tools = len(calls) < MAX_TOOL_CALLS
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
            text = render(envelope, variant)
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
                    "full_chars": len(render(envelope, "full")),
                    "compact_chars": len(render(envelope, "compact")),
                }
            )
            envelopes.append(envelope)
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


# --- Rapor ------------------------------------------------------------------------------
def write_report(path: Path, records: list[dict], meta: dict) -> None:
    lines = [
        f"# Model değerlendirmesi — {meta['tag']}",
        "",
        f"- Model: `{meta['model']}`; temperature 0, seed {SEED}, num_gpu 99",
        f"- Tarih: {meta['date']}; sorular: `{meta['questions']}`; sistem istemi: "
        f"`{meta['system']}`",
        f"- Araç şemaları: {meta['n_tools']} araç, {meta['schema_chars']} karakter "
        f"(~{int(meta['schema_chars'] / CHARS_PER_TOKEN)} token)",
        "",
        "## Soru x koşu sonuçları",
        "",
        "| Soru | ctx | Görünüm | Tekrar | Araçlar | Beklenen araç | Şema geçerli | Hata | "
        "Gereksiz | Sayı (desteksiz/kontrol) | Kural ihlali | Etiket | Süre (s) | Tur | "
        "Maks. prompt token | tok/s |",
        "|" + "---|" * 16,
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
            f"{s['unnecessary_calls']} | {len(f['unsupported'])}/{f['numbers_checked']} | "
            f"{'✗' if s['rule_violation'] else '✓'} | "
            f"{', '.join(s['rules']['allowed_labels']) or '—'} | {s['seconds']} | {s['turns']} | "
            f"{s['max_prompt_tokens']} | {s['tokens_per_s']} |"
        )
    lines += [
        "",
        "## Tekrarlanabilirlik (tekrar 1 vs 2)",
        "",
        "| Soru | ctx | Görünüm | Aynı araç çağrıları | Aynı final metin | Aynı etiket | "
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
        "## Araç çıktısı boyutları (karakter; ~token = karakter / 3,2)",
        "",
        "| Araç | full (ort.) | compact (ort.) | ~token full | ~token compact |",
        "|---|---|---|---|---|",
    ]
    sizes: dict[str, list[tuple[int, int]]] = {}
    for r in records:
        for c in r["calls"]:
            if c["error_code"] is None:
                sizes.setdefault(c["name"], []).append((c["full_chars"], c["compact_chars"]))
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
            f"**num_ctx {ctx}**",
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
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Uçtan uca model değerlendirmesi")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--num-ctx", type=int, nargs="+", default=[8192, 16384])
    parser.add_argument(
        "--variants", nargs="+", default=["full", "compact"], choices=["full", "compact"]
    )
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--questions", type=Path, default=ROOT / "questions" / "sample_v0.jsonl")
    parser.add_argument("--system", type=Path, default=ROOT / "prompts" / "system_v0.txt")
    parser.add_argument("--tag", default="base_v0")
    parser.add_argument("--only", nargs="*", help="yalnız bu soru kimlikleri")
    args = parser.parse_args()

    questions = [
        json.loads(line)
        for line in args.questions.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if args.only:
        questions = [q for q in questions if q["id"] in args.only]
    system = args.system.read_text(encoding="utf-8")
    tools = to_ollama_tools()
    out_dir = ROOT / "results" / f"{date.today():%Y-%m-%d}_{args.tag}"
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = {
        "model": args.model,
        "tag": args.tag,
        "date": f"{date.today()}",
        "questions": args.questions.name,
        "system": args.system.name,
        "n_tools": len(tools),
        "schema_chars": len(json.dumps(tools, ensure_ascii=False)),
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
            for variant in args.variants:
                for question in questions:
                    for repeat in range(1, args.repeats + 1):
                        run = run_conversation(
                            args.model, question, system, tools, variant, num_ctx
                        )
                        record = {
                            "question_id": question["id"],
                            "num_ctx": num_ctx,
                            "variant": variant,
                            "repeat": repeat,
                            "final": run["final"],
                            "calls": run["calls"],
                            "calls_signature": [[c["name"], c["arguments"]] for c in run["calls"]],
                            "score": score(question, run, system),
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
