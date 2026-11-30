"""bist-ask: harness'i terminalden çalıştıran tek komut (docs/harness.md "CLI").

    bist-ask "THYAO'da cuma etkisi var mı?"                 # bist-ft, D kurulumu, config as_of
    bist-ask "…" --as-of 2026-06-30 --base --setup C        # temel model, C kurulumu
    bist-ask "…" --verbose                                   # tam zarflar
    bist-ask "…" --model bist-ft2                            # biçim modelden (harness.models)
    bist-ask --replay 20261128-ceb152b5                     # kayıtlı analizi tekrar oynat
    python -m bist.harness.cli …                             # kurulum gerektirmeyen eşdeğeri

Soru her zaman harness'ten geçer (router → veri kalitesi → durumlar → RISK_GATE → doğrulayıcı);
modele doğrudan soru gönderen mod yoktur. Her koşu karar günlüğüne yazılır (`logs/<analysis_id>`).
"""

from __future__ import annotations

import argparse
import json
import sys
import time

from bist import config
from bist.harness import engine
from bist.harness import log as hlog
from bist.harness.format import FORMATS, WORDS
from bist.harness.llm import BASE_MODEL, DEFAULT_MODEL, OllamaModel
from bist.harness.models import UnknownModelError, resolve_format

EXIT_OK, EXIT_REPLAY_MISMATCH, EXIT_ENVIRONMENT = 0, 1, 2
EXIT_CANCELLED = 130  # Ctrl+C (A1)
LINE = "─" * 78
HARNESS_LABEL = "[Harness şablonu: model çıktısı değildir]"
NOTE_LABEL = "[Harness notu, model çıktısı değildir]"


class OllamaUnavailableError(RuntimeError):
    """Ollama sunucusu kapalı ya da model yüklü değil (kullanıcıya gösterilecek açıklama)."""


def check_ollama(model: str) -> None:
    """Sunucu ve model hazır mı; değilse nasıl başlatılacağını söyleyen hata."""
    import ollama  # noqa: PLC0415  (isteğe bağlı bağımlılık)

    try:
        names = {m.model for m in ollama.Client(timeout=5).list().models}
    except Exception as error:  # bağlantı reddi, zaman aşımı
        raise OllamaUnavailableError(
            "Ollama sunucusuna bağlanılamadı (127.0.0.1:11434).\n"
            "  Başlatmak için ayrı bir terminalde:  ollama serve\n"
            "  (ya da Ollama masaüstü uygulamasını açın), sonra komutu yeniden çalıştırın.\n"
            f"  Ayrıntı: {type(error).__name__}: {error}"
        ) from error
    if model not in names and f"{model}:latest" not in names:
        hint = (
            "  Yüklemek için:  Set-Location C:\\models\\bist-ft; ollama create bist-ft -f Modelfile"
            if model == DEFAULT_MODEL
            else f"  Yüklemek için:  ollama pull {model}"
        )
        raise OllamaUnavailableError(
            f"Model '{model}' Ollama'da yok (yüklü: {', '.join(sorted(names)) or '—'}).\n{hint}"
        )


class Progress:
    """Modeli sarar: durum değişimini ve her model turunu canlı yazar (harness akışı değişmez)."""

    def __init__(self, inner, out) -> None:
        self.inner = inner
        self.model = inner.model  # karar günlüğündeki model adı
        self.run_options = getattr(inner, "run_options", None)  # iz kaydı
        self.out = out
        self.state = None

    def act(self, messages, tools, state, ctx):
        if state != self.state:
            self.state = state
            self.out(f"  ▸ {state}" + (f"  (araçlar: {', '.join(tools)})" if tools else ""))
        started = time.perf_counter()
        turn = self.inner.act(messages, tools, state, ctx)
        took = f"{time.perf_counter() - started:.1f} sn"
        if turn is None:
            return turn
        if turn.tool:
            args = json.dumps(turn.arguments or {}, ensure_ascii=False)
            self.out(f"      → {turn.tool}({args})  [{took}]")
        elif state == "GENERATE_EXPLANATION":
            self.out(f"      → cevap yazıldı  [{took}]")
        else:
            self.out(f"      → metin: {(turn.text or '').strip()[:60]!r}  [{took}]")
        if turn.metrics.get("llm_error"):
            self.out(f"      ! model hatası: {turn.metrics['llm_error']}")
        return turn


def _route_lines(route: dict) -> list[str]:
    period = f"{route.get('start') or config.DATA_START} – {route.get('end') or route['as_of']}"
    lines = [
        f"  Tür: {route['question_type']}   Dil: {route['lang']}   Analiz tarihi: {route['as_of']}",
        f"  Hisseler: {', '.join(route['tickers']) or '—'}   Grup: {route['group'] or '—'}   "
        f"Endeksler: {', '.join(route['indices']) or '—'}",
        f"  Dönem: {period}   Pencere: {route['window'] or '—'}   "
        f"Tavsiye isteği: {'evet' if route['advice_requested'] else 'hayır'}",
    ]
    if route.get("in_sample"):
        a, b = route["in_sample"], route["out_of_sample"]
        out = f"{b['start']} – {b['end']}" if b else "yok"  # A3: tek dönem ya da dönemsiz soru
        lines.append(f"  Örneklem içi: {a['start']} – {a['end']}   dışı: {out}")
    if route.get("unsupported"):
        lines.append(f"  Plan desteklemiyor: {route['unsupported']}")
    lines.append(f"  Gerekçe: {route['reason']}")
    return lines


def _call_lines(result: dict) -> list[str]:
    lines = [f"  {c['eid']} {c['tool']} (harness)" for c in result["harness_calls"]]
    for c in result["calls"]:
        args = c.get("model_arguments") or c.get("arguments") or {}
        status = c.get("eid") or "çalıştırılmadı"
        if c.get("code"):
            status += f", {c['code']}"
        lines.append(f"  [{c['state']}] {c['name'] or 'metin'}"
                     f"({json.dumps(args, ensure_ascii=False)}) → {status}")  # fmt: skip
        if c.get("harness_normalized"):
            lines.append(f"      harness_normalized: {c['harness_normalized']}")
    return lines or ["  —"]


def _warnings(result: dict) -> list[str]:
    codes = sorted({w["code"] for _, env in result["_store"] for w in env.get("warnings", [])})
    return codes


def report(result: dict, aid: str, seconds: float, verbose: bool) -> str:
    gate = result["gate"]
    words = WORDS[result["lang"]]
    lines = [LINE, f"Soru: {result['question']}", LINE, "Router", *_route_lines(result["route"]),
             "", "Araç çağrıları", *_call_lines(result), ""]  # fmt: skip
    if result["failed_states"]:
        lines.append(f"Başarısız zorunlu durumlar: {', '.join(result['failed_states'])}")
    if result.get("interrupted"):
        lines.append("İptal edildi: koşu kesildi (yarım koşu günlüğe yazıldı).")
    if gate:
        lines.append(
            f"RISK_GATE: {gate['gate']}   izinli etiketler: {', '.join(gate['labels']['labels'])}"
        )
    lines += [
        f"Uyarılar: {', '.join(_warnings(result)) or '—'}",
        f"Hatalı çağrılar: {', '.join(result['invalid_calls']) or '—'}",
    ]
    for i, v in enumerate(result["validations"], start=1):
        problems = "; ".join([*v["hard"], *v["soft"]]) or "—"
        lines.append(f"Doğrulayıcı {i}: {'geçti' if v['ok'] else 'geçmedi'} ({problems})")
    title = "Cevap" + {
        "validator_fallback": " (doğrulanamadı: desteksiz sayı ya da sert ihlal)",
        "template": " (analiz yapılamadı)",
        "cancelled": " (iptal edildi)",
    }.get(result.get("delivered_reason") or "", "")
    body = [result["delivered"] or "—"]
    if result.get("delivered_by") == "harness":
        body.insert(0, HARNESS_LABEL)
    for note in result.get("harness_notes") or []:
        body.append(f"{NOTE_LABEL} {note.lstrip('- ').strip()}")
    lines += ["", LINE, title, LINE, *body, LINE]
    label = result["validations"][-1]["label"] if result["validations"] else None
    lines += [
        f"{words.sections[3].rstrip(':')}: {label or '—'}   İnsan incelemesi: "
        f"{result['human_review']}",
        f"Model: {result['model']}   Kurulum: {result['setup']}   Süre: {seconds:.0f} sn",
        f"analysis_id: {aid}   (günlük: logs/{aid}/)",
    ]
    if verbose:
        lines += ["", LINE, "Zarflar (tam)", LINE]
        for eid, env in result["_store"]:
            lines += [f"{eid}:", json.dumps(env, ensure_ascii=False, indent=1, default=str)]
    return "\n".join(lines)


def replay_report(aid: str) -> tuple[str, bool]:
    log, _, records = hlog.load(aid, hlog.LOGS)
    out = hlog.replay(aid, hlog.LOGS)
    lines = [LINE, f"Replay: {aid}", LINE, f"Soru: {log['question']}",
             f"Model: {log.get('model', '—')}   Kurulum: {log['setup']}   "
             f"Analiz tarihi: {log['as_of']}   Zarf: {len(records)}",
             f"Sonuç: {'AYNI (replay_ok)' if out['replay_ok'] else 'FARKLI'}"]  # fmt: skip
    lines += [f"  - {m}" for m in out["mismatches"]]
    lines.append("Zarflar yeniden üretildi; router, RISK_GATE ve doğrulayıcı kayıtlı cevaplarda "
                 "yeniden koşuldu (model çağrılmaz).")  # fmt: skip
    return "\n".join(lines), out["replay_ok"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="bist-ask", description="BIST harness: soruyu araçlar ve yerel modelle analiz eder."
    )
    parser.add_argument("question", nargs="?", help="soru (Türkçe veya İngilizce)")
    parser.add_argument("--as-of", help=f"analiz tarihi (varsayılan {config.ANALYSIS_DATE} "
                        "ya da sorudaki 'Bugün X')")  # fmt: skip
    model = parser.add_mutually_exclusive_group()
    model.add_argument("--model", help=f"Ollama modeli (varsayılan {DEFAULT_MODEL})")
    model.add_argument("--base", action="store_true", help=f"temel model ({BASE_MODEL})")
    parser.add_argument(
        "--setup", choices=engine.SETUPS, default="D",
        help="D: RISK_GATE + doğrulayıcı (varsayılan); C: deney kurulumu",
    )  # fmt: skip
    parser.add_argument("--format", choices=FORMATS, dest="fmt",
                        help="harness biçimi (varsayılan: modelin tanımlı biçimi)")  # fmt: skip
    parser.add_argument("--verbose", action="store_true", help="tam zarfları da yaz")
    parser.add_argument("--replay", metavar="ANALYSIS_ID", help="kayıtlı analizi tekrar oynat")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if args.replay:
        try:
            text, ok = replay_report(args.replay)
        except KeyError as error:
            print(f"Kayıtlı analiz yok: {error}")
            return EXIT_ENVIRONMENT
        print(text)
        return EXIT_OK if ok else EXIT_REPLAY_MISMATCH
    if not args.question:
        parser.error("soru ya da --replay gerekli")
    name = BASE_MODEL if args.base else (args.model or DEFAULT_MODEL)
    try:
        fmt = resolve_format(name, args.fmt)
    except UnknownModelError as error:
        print(error)
        return EXIT_ENVIRONMENT
    try:
        check_ollama(name)
    except OllamaUnavailableError as error:
        print(error)
        return EXIT_ENVIRONMENT
    print(f"Model {name}, biçim {fmt}, kurulum {args.setup}; analiz başlıyor…")
    started = time.perf_counter()
    model = Progress(OllamaModel(name), print)
    try:
        result = engine.run(args.question, model, args.setup, "cli", args.as_of, fmt=fmt)
    except KeyboardInterrupt:  # motor dışındaki kesinti (ör. araç yüklenirken)
        print("İptal edildi.")
        return EXIT_CANCELLED
    aid = hlog.write(result, {"source": "bist-ask", "model": name}, root=hlog.LOGS)
    print(report(result, aid, time.perf_counter() - started, args.verbose))
    return EXIT_CANCELLED if result.get("interrupted") else EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
