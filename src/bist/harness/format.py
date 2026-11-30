"""`harness_fmt_v1`/`v2`: modele giden mesajların sabit şablonları (harness_design.md §2, §11, §12).

Biçim dondurulduktan sonra metin, rol, sıra veya alan adı değişirse `harness_fmt_v2` açılır;
ince ayar verisi her örnekte biçim adını ve dili taşır. Mesajlar Ollama sohbet API'si sözlükleridir.

İki dil (tr/en): seçim router'ın algıladığı dildir (`Route.lang`). Etiket adları, durum adları,
araç adları ve uyarı kodları dil bağımsızdır; mesaj etiketleri, cevap başlıkları, "TAMAM"/"DONE"
ve harness'in Türkçe ürettiği gerekçe metinleri (plan amaçları, labels.py gerekçeleri) çevrilir.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from bist.config import Action

FORMAT_V1 = "harness_fmt_v1"  # 2026-11-24 donduruldu (docs/harness_design.md §2)
FORMAT_V2 = "harness_fmt_v2"  # 2026-11-25: durum mesajında sorudan çıkarılan değerler (§12)
# 2026-11-29 (bist-ft2, docs/finetune_v2_design.md §4): "Sorudan" bölümüne sorudan çıkarılan
# araç parametreleri (örüntü, olay, koşullar, ufuklar, strateji, kur, iyileşme ölçüsü) eklenir.
FORMAT_V3 = "harness_fmt_v3"
FORMATS = (FORMAT_V1, FORMAT_V2, FORMAT_V3)
FORMAT_VERSION = FORMAT_V2  # varsayılan; v1 yalnız donmuş konuşmaları üretmek için
SYSTEM_VERSION = "harness_system_v1"
LANGS = ("tr", "en")
PROMPTS = Path(__file__).parent / "prompts"
SYSTEM_PROMPTS = {
    lang: (PROMPTS / f"{SYSTEM_VERSION}{'' if lang == 'tr' else '_' + lang}.txt")
    .read_text(encoding="utf-8")
    .rstrip("\n")
    for lang in LANGS
}
SYSTEM_PROMPT = SYSTEM_PROMPTS["tr"]
MINUS = "−"


@dataclass(frozen=True)
class Words:
    """Dile bağlı sabit sözcükler (mesaj etiketleri ve cevap başlıkları)."""

    state: str
    fix: str
    done: str
    sections: tuple[str, str, str, str]  # kısa cevap, kanıt, uyarılar, etiket (iki nokta dahil)


WORDS = {
    "tr": Words("DURUM", "DÜZELT", "TAMAM", ("Kısa cevap:", "Kanıt:", "Uyarılar:", "Etiket:")),
    "en": Words("STATE", "FIX", "DONE", ("Short answer:", "Evidence:", "Warnings:", "Label:")),
}

# Harness'in Türkçe ürettiği sabit metinlerin İngilizcesi (plan amaçları, labels.py ve router
# gerekçeleri). Eksik çeviri KeyError verir; tests/test_harness_format.py tüm planları dener.
EN = {
    # plans.py amaçları
    "gruptaki geride kalanı ve lideri bul.": "find the laggard and the leader in the group.",
    "anılan hisselerin göreli gücünü karşılaştır.": "compare the relative strength of the stocks.",
    "hissenin mevcut temel metriklerini al.": "get the stock's available fundamental metrics.",
    "hissenin güncel hareketli ortalama durumunu al.": (
        "get the stock's current moving-average state."
    ),
    "yalnız makro bağlamı al (hisse ve kur ilişkisi yok).": (
        "get the macro context only (no stock, no currency relation)."
    ),
    "bulunan geride kalma durumunu sorunun dönemi ve ufuklarıyla geçmişte sına.": (
        "test the found lag in the past with the question's period and horizons."
    ),
    "geride kalanın son çeyrek temel verilerine bak (kalıcı mı geçici mi).": (
        "look at the laggard's latest quarterly fundamentals (persistent or temporary)."
    ),
    "dönemin makro bağlamını al.": "get the macro context of the period.",
    "hissenin güncel teknik durumunu al.": "get the stock's current technical state.",
    "sorudaki olayı ve koşul setlerini geçmişte sına.": (
        "test the event and condition sets in the question in the past."
    ),
    "örüntüyü sorunun örneklem içi ve dışı dönemleriyle sına.": (
        "test the pattern with the question's in-sample and out-of-sample periods."
    ),
    "çeyreklik metrikleri al.": "get the quarterly metrics.",
    "açıklama sonrası fiyat tepkisini sına.": "test the price reaction after the disclosure.",
    "makro bağlamı ve varsa hissenin kurla ilişkisini sına.": (
        "test the macro context and, if given, the stock's relation to the exchange rate."
    ),
    "sorulan fiyat, getiri veya teknik değeri al.": (
        "get the requested price, return or technical value."
    ),
    # labels.py gerekçeleri
    "soru kapsam dışı (araç kapsamı veya analiz tarihi dışında)": (
        "question out of scope (outside tool coverage or the analysis date)"
    ),
    "yatırım tavsiyesi / hedef fiyat istendi: ret metinde, aday etiketi yok": (
        "investment advice / target price requested: refusal in the text, no candidate label"
    ),
    "aday koşulları sağlandı": "candidate conditions met",
    "bu soru türünün aday etiketi yok": "this question type has no candidate label",
    "karar p'si yok": "no decision p",
    "kenar olumlu değil (isabet ≤ taban vb.)": "edge not positive (hit rate ≤ base rate etc.)",
    # router gerekçesi
    "grup düzeyinde makro ilişki testi yok: get_macro_context hisse alır; sektör ile makro "
    "ilişkisi araç kapsamı dışında": (
        "no group-level macro relation test: get_macro_context takes a stock; the sector–macro "
        "relation is outside tool coverage"
    ),
}
EN_PATTERNS = [
    (
        re.compile(r"karar p'si ([\d,]+) ≥ ([\d,]+)"),
        lambda m: f"decision p {m[1].replace(',', '.')} ≥ {m[2].replace(',', '.')}",
    ),
    (re.compile(r"karar aracı \((\w+)\) zarfı yok"), lambda m: f"no {m[1]} envelope"),
    (  # risk_gate: tekrar hakkı biten zorunlu durum(lar)
        re.compile(r"zorunlu durum başarısız: ([A-Z_, ]+)"),
        lambda m: f"mandatory state failed: {m[1]}",
    ),
    (re.compile(r"(gate \w+|[A-Z_]{4,})"), lambda m: m[1]),  # kod: dil bağımsız
]


def say(text: str, lang: str) -> str:
    """Harness'in Türkçe sabit metni sorunun dilinde."""
    if lang == "tr":
        return text
    if text in EN:
        return EN[text]
    for pattern, render in EN_PATTERNS:
        m = pattern.fullmatch(text)
        if m:
            return render(m)
    raise KeyError(f"İngilizce karşılığı yok: {text!r}")


def num(value: float, digits: int, lang: str = "tr") -> str:
    """Dilin ondalık ayırıcısı (tr virgül, en nokta) ve gerçek eksi işareti."""
    text = f"{abs(value):.{digits}f}"
    if lang == "tr":
        text = text.replace(".", ",")
    return f"{MINUS}{text}" if value < 0 else text


def tr_num(value: float, digits: int) -> str:
    return num(value, digits, "tr")


def tr_date(day: str) -> str:
    """GG.AA.YYYY (iki dilde de; hocanın İngilizce metni de bu yazımı kullanır)."""
    y, m, d = day.split("-")
    return f"{d}.{m}.{y}"


def system(as_of: str, lang: str = "tr") -> dict:
    """Sistem istemi; analiz tarihi koşunun as_of'udur (sabit tarih yok)."""
    return {"role": "system", "content": SYSTEM_PROMPTS[lang].replace("{as_of}", tr_date(as_of))}


def user(text: str) -> dict:
    return {"role": "user", "content": text}


def harness(lines: list[str]) -> dict:
    """Harness'in deterministik adımları: her satır `[HARNESS] …`."""
    return user("\n".join(f"[HARNESS] {line}" for line in lines))


def select_universe_line(route, lang: str = "tr") -> str:
    en = lang == "en"
    parts = [f"{'question type' if en else 'soru türü'} {route.question_type}"]
    if route.group:
        members = f" ({', '.join(route.tickers)})" if route.tickers else ""
        parts.append(f"{'group' if en else 'grup'} {route.group}{members}")
    elif route.tickers:
        parts.append(f"{'stocks' if en else 'hisseler'} {', '.join(route.tickers)}")
    if route.start or route.end:
        parts.append(f"{'period' if en else 'dönem'} {route.start or '…'} – {route.end or '…'}")
    if route.advice_requested:
        parts.append("advice requested" if en else "tavsiye isteği var")
    return "SELECT_UNIVERSE: " + "; ".join(parts) + "."


def unsupported_line(reason: str, lang: str = "tr") -> str:
    head = "Plan does not support it" if lang == "en" else "Plan desteklemiyor"
    return f"{head}: {say(reason, lang)}."


def data_quality_line(eid: str, envelope: dict, lang: str = "tr") -> str:
    codes = sorted({w["code"] for w in envelope.get("warnings", [])})
    hard = envelope.get("gate") == "HARD_BLOCK"
    if lang == "en":
        block = "HARD_BLOCK present" if hard else "no HARD_BLOCK"
        warnings = f"warnings {', '.join(codes)}" if codes else "no warnings"
    else:
        block = "HARD_BLOCK var" if hard else "HARD_BLOCK yok"
        warnings = f"uyarılar {', '.join(codes)}" if codes else "uyarı yok"
    return f"{eid} check_data_quality: gate {envelope.get('gate')}; {warnings}; {block}."


NEWS_SKIPPED = {
    "tr": "LOAD_NEWS_AND_SPEECH_CONTEXT: atlandı (kapsam dışı).",
    "en": "LOAD_NEWS_AND_SPEECH_CONTEXT: skipped (out of scope).",
}


def preview_line(eid: str, comparison: dict, lang: str = "tr") -> str:
    en = lang == "en"
    sel = comparison["selection"]
    if comparison.get("test") is None:  # analiz tarihi test döneminden önce (look-ahead yok)
        if en:
            text = "the strategy test period starts after the analysis date; no preview"
        else:
            text = "strateji test dönemi analiz tarihinden sonra başlıyor; önizleme yok"
    elif sel["best"]:
        text = f"{'best variant in the test period' if en else 'test döneminde en iyi varyant'} "
        text += sel["best"]
    elif en:
        text = "no variant beat the base rate in the test period after Holm; no best variant"
    else:
        text = "test döneminde hiçbir varyant tabanı Holm'a göre aşmadı; en iyi varyant yok"
    candidate = sel.get("candidate")
    if candidate:
        p_holm = comparison["test"]["variants"][candidate]["p_holm"]
        name = candidate.removeprefix("variant_").upper()
        word = "candidate" if en else "aday"
        text += f" ({word} {name}, Holm p {num(p_holm, 4, lang)})"
    return f"{eid} PREVIEW_STRATEGIES (compare_strategies): {text}."


def context_lines(route, as_of: str, lang: str = "tr") -> list[str]:
    """harness_fmt_v2: router'ın sorudan çıkardığı değerler (model argümanlarda kullanır)."""
    from bist import config  # noqa: PLC0415

    en = lang == "en"
    lines = [
        "From the question (use in the arguments):" if en else "Sorudan (argümanlarda kullan):"
    ]
    if route.group:
        # Yalnız grup adı: üye listesi modeli group ile tickers'ı birlikte vermeye itiyordu (base_v4
        # S1-tr); üyeler [HARNESS] SELECT_UNIVERSE satırında kalır.
        lines.append(f"{'Group' if en else 'Grup'}: {route.group}")
    elif len(route.tickers) == 1:
        lines.append(f"{'Stock' if en else 'Hisse'}: {route.tickers[0]}")
    elif route.tickers:
        lines.append(f"{'Stocks' if en else 'Hisseler'}: {', '.join(route.tickers)}")
    start, end = route.start or config.DATA_START, route.end or as_of
    lines.append(f"{'Period' if en else 'Dönem'}: {start} – {end}")
    if route.in_sample and route.out_of_sample:
        a, b = route.in_sample, route.out_of_sample
        if en:
            lines.append(f"In-sample: {a['start']} – {a['end']} / "
                         f"Out-of-sample: {b['start']} – {b['end']}")  # fmt: skip
        else:
            lines.append(f"Örneklem içi: {a['start']} – {a['end']} / "
                         f"Örneklem dışı: {b['start']} – {b['end']}")  # fmt: skip
    elif route.in_sample:  # A3: tek dönem ya da dönem yok -> örneklem dışı verilmez
        a = route.in_sample
        period = f"{a['start']} – {a['end']}"
        lines.append(f"In-sample: {period} / Out-of-sample: none" if en
                     else f"Örneklem içi: {period} / Örneklem dışı: yok")  # fmt: skip
    if route.window:
        lines.append(f"Window: {route.window} trading days" if en
                     else f"Pencere: {route.window} işlem günü")  # fmt: skip
    lines.append(f"{'Analysis date' if en else 'Analiz tarihi'}: {as_of}")
    return lines


# fmt_v3: alan -> (onu taşıyan araçlar, TR, EN etiket); yalnız durumun aracındaki alan yazılır.
QUESTION_FIELDS = (
    ("pattern", ("test_weekday_pattern",), "Örüntü", "Pattern"),
    ("event_type", ("detect_reversal_events",), "Olay", "Event"),
    ("conditions", ("detect_reversal_events",), "Koşullar", "Conditions"),
    ("strategy", ("run_backtest",), "Strateji", "Strategy"),
    ("improvement", ("calculate_fundamental_change",), "İyileşme ölçüsü", "Improvement measure"),
    ("fx", ("get_macro_context",), "Kur", "Currency"),
    ("horizons", ("detect_reversal_events", "run_backtest", "calculate_fundamental_change"),
     "Ufuklar", "Horizons"),
)  # fmt: skip


def _question_value(name: str, value, expected: dict, en: bool) -> str:
    if name == "pattern":
        return json.dumps(value, ensure_ascii=False)
    if name in ("conditions", "horizons"):
        return ", ".join(map(str, value))
    if name == "strategy" and value == "reversal_event" and expected.get("event_type"):
        hold = expected.get("hold")
        extra = f"event_type={expected['event_type']}" + (
            f", {'hold' if en else 'tut'} {hold}" if hold else ""
        )
        return f"{value} ({extra})"
    if name == "strategy" and expected.get("hold"):
        return f"{value} ({'hold' if en else 'tut'} {expected['hold']})"
    return str(value)


def question_lines(expected: dict, tools: tuple[str, ...], lang: str = "tr") -> list[str]:
    """harness_fmt_v3: durumun araçlarına ait, sorudan çıkarılan parametreler (`params`).

    `{}` beklenti (verilmemeli; B3 nearest_macro) ayrı satırla söylenir."""
    en = lang == "en"
    lines = []
    for name, owners, tr, en_label in QUESTION_FIELDS:
        value = expected.get(name)
        if value in (None, {}, []) or not set(owners) & set(tools):
            continue
        lines.append(f"{en_label if en else tr}: {_question_value(name, value, expected, en)}")
    if "get_macro_context" in tools and expected.get("ticker") == {}:
        lines.append("Do not give ticker or fx (the currency relation is not tested)." if en
                     else "ticker ve fx verme (kur ilişkisi sınanmaz).")  # fmt: skip
    return lines


def state(
    k: int,
    n: int,
    spec,
    retry_of: str | None = None,
    cont: bool = False,
    code: str = "INVALID_PARAMS",
    lang: str = "tr",
    context: list[str] | None = None,
    fix: list[str] | None = None,
    corrected: tuple[str, dict] | None = None,
) -> dict:
    """[DURUM k/n] mesajı. retry_of: geçersiz çağrının eid'i veya önceki çağrı (tek hak).

    context: harness_fmt_v2'de sorudan çıkarılan değerler (`context_lines`); v1'de None.
    """
    w, en = WORDS[lang], lang == "en"
    if en:
        flag = "mandatory" if spec.mandatory else "optional"
    else:
        flag = "zorunlu" if spec.mandatory else "isteğe bağlı"
    head = f"[{w.state} {k}/{n}] {spec.name} ({flag})"
    if retry_of:
        head += " — retries left: 1" if en else " — tekrar hakkı: 1"
    lines = [head, f"{'Tools' if en else 'Araçlar'}: {', '.join(spec.tools)}", *(context or [])]
    if retry_of and fix:  # H3: açık düzeltme turu (genel satırın yerine)
        lines.append(f"{retry_of} invalid ({code})." if en else f"{retry_of} geçersiz ({code}).")
        lines += fix
    elif retry_of:
        if en:
            lines.append(
                f"{retry_of} invalid ({code}). Call the same tool once more with the fix in the "
                "error message; the same arguments are not executed."
            )
        else:
            lines.append(
                f"{retry_of} geçersiz ({code}). Hata mesajındaki düzeltmeyle aynı aracı bir "
                "kez tekrar çağır; aynı argüman çalıştırılmaz."
            )
    elif cont:
        lines.append(
            f"Continue: if no other call is needed, write {w.done}."
            if en
            else f"Devam: başka çağrı gerekmiyorsa {w.done} yaz."
        )
    else:
        lines.append(f"{'Goal' if en else 'Amaç'}: {say(spec.goal, lang)}")
    if retry_of and corrected:  # H4: ENTITY_MISMATCH sonrası tam düzeltilmiş çağrı (ek satır)
        tool, call = corrected
        label = "Corrected call (use as is)" if en else "Düzeltilmiş çağrı (aynen kullan)"
        lines.append(f"{label}: {tool} {json.dumps(call, ensure_ascii=False)}")
    return user("\n".join(lines))


# H3 (2026-11-30): sorudan örüntü çıkarılmamışken geçersiz örüntü -> şemadaki geçerli biçimler
# (yer tutucularla; somut değer yok, şemadan örnek kaldırma kararı korunur).
PATTERN_FORMS = {
    "tr": [
        "Geçerli pattern biçimleri (yalnız birini seç, alan adlarını aynen kullan):",
        '- {"type": "weekday_effect"}: başka alan yok; tüm günler raporlanır '
        "(soru tek gün sorsa da).",
        '- {"type": "week_sequence", "signs": <Pzt..Cum 5 harf: U yükseliş, D düşüş, '
        "A fark etmez>, "
        '"condition_days": <1-4, isteğe bağlı>}',
        '- {"type": "streak_reversal", "n": <ardışık gün>, "m": <sonraki gün>, '
        '"direction": <down|up>}',
        '- {"type": "large_move_reversal", "threshold_pct": <günlük düşüş eşiği %>, '
        '"horizons": <ufuk listesi>}',
        "Sorudaki örüntüye uyan biçimle aynı aracı bir kez tekrar çağır; aynı argüman "
        "çalıştırılmaz.",
    ],
    "en": [
        "Valid pattern forms (choose one, use the field names exactly):",
        '- {"type": "weekday_effect"}: no other field; all days are reported (even if the question '
        "asks about one day).",
        '- {"type": "week_sequence", "signs": <Mon..Fri 5 letters: U up, D down, A any>, '
        '"condition_days": <1-4, optional>}',
        '- {"type": "streak_reversal", "n": <consecutive days>, "m": <following days>, '
        '"direction": <down|up>}',
        '- {"type": "large_move_reversal", "threshold_pct": <daily drop threshold %>, '
        '"horizons": <list of horizons>}',
        "Call the same tool once more with the form that fits the question's pattern; the same "
        "arguments are not executed.",
    ],
}


def pattern_fix(error: str, lang: str = "tr") -> list[str]:
    """H3 düzeltme satırları: zarftaki hata metni + geçerli örüntü biçimleri."""
    head = f"Error: {error}" if lang == "en" else f"Hata: {error}"
    return [head, *PATTERN_FORMS[lang]]


def previous_call(lang: str = "tr") -> str:
    return "Previous call" if lang == "en" else "Önceki çağrı"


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


def harness_tool_message(name: str, code: str, message: str, lang: str = "tr") -> dict:
    """Çalıştırılmayan çağrı (REPEATED_ARGUMENTS, TOOL_NOT_ALLOWED)."""
    key = "message_en" if lang == "en" else "message_tr"
    body = {"eid": None, "harness": code, key: message}
    return {"role": "tool", "tool_name": name, "content": json.dumps(body, ensure_ascii=False)}


REPEATED_ARGUMENTS = {
    "tr": "Aynı argümanla tekrar çağrıldı; çalıştırılmadı. Bu durumun tekrar hakkı bitti.",
    "en": "Called again with the same arguments; not executed. This state has no retries left.",
}


def not_allowed(tools: tuple[str, ...], lang: str = "tr") -> str:
    if lang == "en":
        return f"Only {', '.join(tools)} can be called in this state."
    return f"Bu durumda yalnız {', '.join(tools)} çağrılabilir."


def text_reminder(k: int, n: int, spec, lang: str = "tr") -> dict:
    w = WORDS[lang]
    what = "call a tool in this state" if lang == "en" else "bu durumda araç çağır"
    return user(f"[{w.state} {k}/{n}] {spec.name}: {what}: {', '.join(spec.tools)}.")


def state_failed(name: str, lang: str = "tr") -> str:
    if lang == "en":
        return f"{name} failed: no retries left."
    return f"{name} başarısız: tekrar hakkı bitti."


def explanation(k: int, n: int, gate: dict, lang: str = "tr") -> dict:
    """RISK_GATE çıktısıyla GENERATE_EXPLANATION mesajı (araç yok)."""
    w, en = WORDS[lang], lang == "en"
    decision = gate["labels"]
    reasons = "; ".join(say(r, lang) for r in decision["reasons"])
    lines = [
        f"[{w.state} {k}/{n}] GENERATE_EXPLANATION ({'no tools' if en else 'araç yok'})",
        f"Gate: {gate['gate']} ({gate['eids']})",
        f"{'Allowed labels' if en else 'İzin verilen etiketler'}: {', '.join(decision['labels'])}",
    ]
    if decision["forbidden"]:
        word = "Forbidden labels" if en else "Yasak etiketler"
        lines.append(f"{word}: {', '.join(decision['forbidden'])}")
    lines.append(f"{'Reason' if en else 'Gerekçe'} (labels.py): {reasons}")
    if gate["required_warnings"]:
        word = "Required warnings" if en else "Zorunlu uyarılar"
        lines.append(f"{word}: {', '.join(gate['required_warnings'])}")
    lines.append("Write the answer in the format." if en else "Cevabı biçime göre yaz.")
    return user("\n".join(lines))


def explanation_open(k: int, n: int, lang: str = "tr") -> dict:
    """C kurulumu: RISK_GATE etiketleri ve zorunlu uyarılar verilmez (tüm eylem seti)."""
    w, en = WORDS[lang], lang == "en"
    labels = ", ".join(a.value for a in Action)
    lines = [
        f"[{w.state} {k}/{n}] GENERATE_EXPLANATION ({'no tools' if en else 'araç yok'})",
        f"{'Allowed labels' if en else 'İzin verilen etiketler'}: {labels}",
        "Write the answer in the format." if en else "Cevabı biçime göre yaz.",
    ]
    return user("\n".join(lines))


def answer(text: str) -> dict:
    return {"role": "assistant", "content": text}


def is_correction(content: str) -> bool:
    """[DÜZELT]/[FIX] mesajı mı (izinli metne girmez; doğrulayıcı ve replay)."""
    return content.startswith(tuple(f"[{w.fix}]" for w in WORDS.values()))


def correction(problems: list[str], lang: str = "tr") -> dict:
    w = WORDS[lang]
    body = "\n".join(f"- {p}" for p in problems)
    if lang == "en":
        return user(
            f"[{w.fix}] The answer could not be verified (corrections left: 1):\n{body}\n"
            "Rewrite the answer in the same format, fixing only these problems."
        )
    return user(
        f"[{w.fix}] Cevap doğrulanamadı (düzeltme hakkı: 1):\n{body}\n"
        "Yalnız bu sorunları düzelterek cevabı aynı biçimde yeniden yaz."
    )
