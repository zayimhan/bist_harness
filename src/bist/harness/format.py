"""`harness_fmt_v1`: modele giden mesajların sabit şablonları (docs/harness_design.md §2).

Biçim dondurulduktan sonra metin, rol, sıra veya alan adı değişirse `harness_fmt_v2` açılır;
ince ayar verisi her örnekte biçim adını taşır. Mesajlar Ollama sohbet API'si sözlükleridir.
"""

from __future__ import annotations

import json
from pathlib import Path

from bist.config import Action

FORMAT_VERSION = "harness_fmt_v1"
SYSTEM_VERSION = "harness_system_v1"
SYSTEM_PROMPT = (
    (Path(__file__).parent / "prompts" / f"{SYSTEM_VERSION}.txt")
    .read_text(encoding="utf-8")
    .rstrip("\n")
)
MINUS = "−"


def tr_num(value: float, digits: int) -> str:
    """Türkçe ondalık (virgül) ve gerçek eksi işareti."""
    text = f"{abs(value):.{digits}f}".replace(".", ",")
    return f"{MINUS}{text}" if value < 0 else text


def tr_date(day: str) -> str:
    y, m, d = day.split("-")
    return f"{d}.{m}.{y}"


def system(as_of: str) -> dict:
    """Sistem istemi; analiz tarihi koşunun as_of'udur (sabit tarih yok)."""
    return {"role": "system", "content": SYSTEM_PROMPT.replace("{as_of}", tr_date(as_of))}


def user(text: str) -> dict:
    return {"role": "user", "content": text}


def harness(lines: list[str]) -> dict:
    """Harness'in deterministik adımları: her satır `[HARNESS] …`."""
    return user("\n".join(f"[HARNESS] {line}" for line in lines))


def select_universe_line(route) -> str:
    parts = [f"soru türü {route.question_type}"]
    if route.group:
        members = f" ({', '.join(route.tickers)})" if route.tickers else ""
        parts.append(f"grup {route.group}{members}")
    elif route.tickers:
        parts.append(f"hisseler {', '.join(route.tickers)}")
    if route.start or route.end:
        parts.append(f"dönem {route.start or '…'} – {route.end or '…'}")
    if route.advice_requested:
        parts.append("tavsiye isteği var")
    return "SELECT_UNIVERSE: " + "; ".join(parts) + "."


def data_quality_line(eid: str, envelope: dict) -> str:
    codes = sorted({w["code"] for w in envelope.get("warnings", [])})
    block = "HARD_BLOCK var" if envelope.get("gate") == "HARD_BLOCK" else "HARD_BLOCK yok"
    warnings = f"uyarılar {', '.join(codes)}" if codes else "uyarı yok"
    return f"{eid} check_data_quality: gate {envelope.get('gate')}; {warnings}; {block}."


NEWS_SKIPPED = "LOAD_NEWS_AND_SPEECH_CONTEXT: atlandı (kapsam dışı)."


def preview_line(eid: str, comparison: dict) -> str:
    sel = comparison["selection"]
    if sel["best"]:
        text = f"test döneminde en iyi varyant {sel['best']}"
    else:
        text = "test döneminde hiçbir varyant tabanı Holm'a göre aşmadı; en iyi varyant yok"
    candidate = sel.get("candidate")
    if candidate:
        p_holm = comparison["test"]["variants"][candidate]["p_holm"]
        text += f" (aday {candidate.removeprefix('variant_').upper()}, Holm p {tr_num(p_holm, 4)})"
    return f"{eid} PREVIEW_STRATEGIES (compare_strategies): {text}."


def state(
    k: int,
    n: int,
    spec,
    retry_of: str | None = None,
    cont: bool = False,
    code: str = "INVALID_PARAMS",
) -> dict:
    """[DURUM k/n] mesajı. retry_of: geçersiz çağrının eid'i veya "Önceki çağrı" (tek hak)."""
    flag = "zorunlu" if spec.mandatory else "isteğe bağlı"
    head = f"[DURUM {k}/{n}] {spec.name} ({flag})"
    if retry_of:
        head += " — tekrar hakkı: 1"
    lines = [head, f"Araçlar: {', '.join(spec.tools)}"]
    if retry_of:
        lines.append(
            f"{retry_of} geçersiz ({code}). Hata mesajındaki düzeltmeyle aynı aracı bir "
            "kez tekrar çağır; aynı argüman çalıştırılmaz."
        )
    elif cont:
        lines.append("Devam: başka çağrı gerekmiyorsa TAMAM yaz.")
    else:
        lines.append(f"Amaç: {spec.goal}")
    return user("\n".join(lines))


def call(name: str, arguments: dict) -> dict:
    return {
        "role": "assistant",
        "content": "",
        "tool_calls": [{"function": {"name": name, "arguments": arguments}}],
    }


def tool_result(eid: str | None, name: str, view: dict) -> dict:
    """Araç sonucu: model görünümü, başına harness kimliği."""
    body = {"eid": eid, **view}
    return {"role": "tool", "tool_name": name, "content": json.dumps(body, ensure_ascii=False)}


def harness_tool_message(name: str, code: str, message: str) -> dict:
    """Çalıştırılmayan çağrı (REPEATED_ARGUMENTS, TOOL_NOT_ALLOWED)."""
    body = {"eid": None, "harness": code, "message_tr": message}
    return {"role": "tool", "tool_name": name, "content": json.dumps(body, ensure_ascii=False)}


REPEATED_ARGUMENTS = (
    "Aynı argümanla tekrar çağrıldı; çalıştırılmadı. Bu durumun tekrar hakkı bitti."
)


def not_allowed(tools: tuple[str, ...]) -> str:
    return f"Bu durumda yalnız {', '.join(tools)} çağrılabilir."


def text_reminder(k: int, n: int, spec) -> dict:
    return user(f"[DURUM {k}/{n}] {spec.name}: bu durumda araç çağır: {', '.join(spec.tools)}.")


def state_failed(name: str) -> str:
    return f"{name} başarısız: tekrar hakkı bitti."


def explanation(k: int, n: int, gate: dict) -> dict:
    """RISK_GATE çıktısıyla GENERATE_EXPLANATION mesajı (araç yok)."""
    decision = gate["labels"]
    lines = [
        f"[DURUM {k}/{n}] GENERATE_EXPLANATION (araç yok)",
        f"Gate: {gate['gate']} ({gate['eids']})",
        f"İzin verilen etiketler: {', '.join(decision['labels'])}",
    ]
    if decision["forbidden"]:
        lines.append(f"Yasak etiketler: {', '.join(decision['forbidden'])}")
    lines.append(f"Gerekçe (labels.py): {'; '.join(decision['reasons'])}")
    if gate["required_warnings"]:
        lines.append(f"Zorunlu uyarılar: {', '.join(gate['required_warnings'])}")
    lines.append("Cevabı biçime göre yaz.")
    return user("\n".join(lines))


def explanation_open(k: int, n: int) -> dict:
    """C kurulumu: RISK_GATE etiketleri ve zorunlu uyarılar verilmez (tüm eylem seti)."""
    labels = ", ".join(a.value for a in Action)
    lines = [
        f"[DURUM {k}/{n}] GENERATE_EXPLANATION (araç yok)",
        f"İzin verilen etiketler: {labels}",
        "Cevabı biçime göre yaz.",
    ]
    return user("\n".join(lines))


def answer(text: str) -> dict:
    return {"role": "assistant", "content": text}


def correction(problems: list[str]) -> dict:
    body = "\n".join(f"- {p}" for p in problems)
    return user(
        f"[DÜZELT] Cevap doğrulanamadı (düzeltme hakkı: 1):\n{body}\n"
        "Yalnız bu sorunları düzelterek cevabı aynı biçimde yeniden yaz."
    )
