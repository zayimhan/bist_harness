"""Harness'in deterministik cevapları (docs/harness.md "A2", "A3").

- `failure_answer`: zorunlu durum başarısız, cevap üretimi kesildi (ANSWER_TRUNCATED) ya da
  sınanabilir analizi olmayan desteklenmeyen istek: kullanıcıya model metni yerine bu şablon gider.
  Ne soruldu, hangi çağrı neden çalıştırılmadı (ENTITY_MISMATCH düzeltmesine uyulmadı vb.), hangi
  araçlar çalıştı; sayı içermez (yorum yok), etiket ANALYSIS_UNSAFE.
- `unsupported_note`: analiz yapıldıysa desteklenmeyen istek için cevaba eklenen not satırı.
- `CANCELLED`: Ctrl+C ile kesilen koşunun teslim metni (A1).
Cevap biçimi modelinkiyle aynı (Kısa cevap / Kanıt / Uyarılar / Etiket; `format.WORDS`).
"""

from __future__ import annotations

import json

from bist.harness import format as fm
from bist.harness import policy as po
from bist.harness.plans import PLANS

TYPE_NAMES = {
    "tr": {
        "sector_catch_up": "sektöre göre geride kalma",
        "technical_reversal": "teknik dönüş olayı",
        "weekday_pattern": "takvim örüntüsü",
        "fundamental_reaction": "temel veri sonrası tepki",
        "macro_relation": "makro ilişki",
        "general_descriptive": "tanımlayıcı soru",
        "out_of_scope": "kapsam dışı soru",
    },
    "en": {
        "sector_catch_up": "sector lag",
        "technical_reversal": "technical reversal event",
        "weekday_pattern": "calendar pattern",
        "fundamental_reaction": "post-disclosure reaction",
        "macro_relation": "macro relation",
        "general_descriptive": "descriptive question",
        "out_of_scope": "out-of-scope question",
    },
}

# Desteklenmeyen istek kodları (router `unsupported_requests`) -> ad.
UNSUPPORTED_NAMES = {
    "tr": {
        "valuation_ratio": "değerleme oranlarını (F/K, PD/DD, FD/FAVÖK)",
        "inflation_relation": "enflasyon ile hisse ilişkisini",
        "rate_decision_relation": "faiz kararı ile hisse ilişkisini",
        "ma_cross": "hareketli ortalama kesişimini (golden/death cross)",
        "macd_condition": "MACD koşulunu",
        "up_streak": "art arda yükseliş sonrasını",
    },
    "en": {
        "valuation_ratio": "valuation ratios (P/E, P/B, EV/EBITDA)",
        "inflation_relation": "the inflation–stock relation",
        "rate_decision_relation": "the rate decision–stock relation",
        "ma_cross": "moving-average crossovers (golden/death cross)",
        "macd_condition": "a MACD condition",
        "up_streak": "what follows consecutive up days",
    },
}

# Kısmi: istek desteklenen bir analizin koşulu (MACD koşullu Bollinger dokunuşu -> tüm dokunuşlar
# sınanır, cevaba not). Diğerleri isteğin kendisi: araç durumu çalışmaz, şablon cevap (A3).
PARTIAL_UNSUPPORTED = ("macd_condition",)


def unsupported_state_line(code: str, lang: str = "tr") -> str:
    """[HARNESS] satırı: model sınanmamışı sınanmış gibi sunmasın (A3)."""
    name = UNSUPPORTED_NAMES[lang][code]
    if lang == "en":
        return f"Not supported: the tools do not test {name}; do not present it as tested."
    return f"Desteklenmiyor: araçlar {name} sınamıyor; sınanmış gibi sunma."


# B3: desteklenmeyen istek kodu -> en yakın desteklenen analiz planı (öncelik sırasıyla).
NEAREST_PLANS = {
    "valuation_ratio": "nearest_fundamentals",
    "ma_cross": "nearest_indicators",
    "rate_decision_relation": "nearest_macro",
    "inflation_relation": "nearest_macro",
}
NEAREST_WHAT = {
    "tr": {
        "valuation_ratio": "mevcut temel metriklerdir (yalnız tablolardaki kalemler)",
        "ma_cross": "güncel SMA/EMA durumudur",
        "rate_decision_relation": "makro bağlamdır (politika faizi geçmişi)",
        "inflation_relation": "makro bağlamdır (TÜFE, reel faiz)",
    },
    "en": {
        "valuation_ratio": "the available fundamental metrics (statement items only)",
        "ma_cross": "the current SMA/EMA state",
        "rate_decision_relation": "the macro context (policy rate history)",
        "inflation_relation": "the macro context (CPI, real rate)",
    },
}


def choose_plan(route) -> tuple[str, str | None]:
    """(plan adı, B3 kodu): motor ve replay aynı seçimi kullanır (A3, B3)."""
    unsupported = [c for c in route.unsupported_requests if c not in PARTIAL_UNSUPPORTED]
    # B3 planı plan düzeyindeki "desteklenmiyor" gerekçesinden önce gelir: en yakın analiz ilişki
    # sınamaz (ör. "Merkez Bankası … bankalar": grup makro testi yok, politika faizi bağlamı var).
    nearest = next((c for c in NEAREST_PLANS if c in unsupported), None)
    if nearest:
        return NEAREST_PLANS[nearest], nearest
    if route.unsupported or unsupported:
        return "out_of_scope", None
    return route.plan or route.question_type, None


def nearest_note(code: str, lang: str = "tr") -> str:
    """B3 not satırı (Kanıt başlığının altına)."""
    name, what = UNSUPPORTED_NAMES[lang][code], NEAREST_WHAT[lang][code]
    if lang == "en":
        return (
            f"- Note: The tools do not test {name}; what follows is only {what}, not evidence "
            "for the claim."
        )
    return f"- Not: Araçlar {name} sınamıyor; aşağıdaki yalnız {what}, iddianın kanıtı değildir."


def insert_after_evidence_head(answer: str, note: str, lang: str = "tr") -> str:
    """Not satırını Kanıt başlığının hemen altına koyar (yoksa Kısa cevap'tan sonra)."""
    head = fm.WORDS[lang].sections[1]
    lines = answer.splitlines()
    for i, line in enumerate(lines):
        if line.strip().startswith(head):
            return "\n".join([*lines[: i + 1], note, *lines[i + 1 :]])
    return "\n".join([*lines[:1], note, *lines[1:]])


CANCELLED = {
    "tr": "İptal edildi: koşu kullanıcı tarafından kesildi; yarım koşu günlüğe yazıldı.",
    "en": "Cancelled: the run was interrupted by the user; the partial run was logged.",
}

# Sorudan çıkarılan ve şablonda gösterilen alanlar (sırasıyla).
REQUEST_FIELDS = (
    "pattern",
    "event_type",
    "conditions",
    "strategy",
    "improvement",
    "fx",
    "horizons",
    "in_sample",
    "out_of_sample",
)


def _value(value) -> str:
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def request_summary(route, expected: dict, lang: str = "tr") -> str:
    """Sorudaki istek: tür, hisse/grup ve çıkarılan parametreler (deterministik)."""
    parts = [TYPE_NAMES[lang].get(route.question_type, route.question_type)]
    if route.group:
        parts.append(("group " if lang == "en" else "grup ") + route.group)
    elif route.tickers:
        parts.append(", ".join(route.tickers))
    parts += [f"{k}={_value(expected[k])}" for k in REQUEST_FIELDS if expected.get(k) is not None]
    return "; ".join(parts)


def _checked_fields(tool: str) -> tuple[str, ...]:
    return tuple(
        dict.fromkeys(
            f for plan in PLANS.values() for s in plan.states for t, fs in s.entity_check
            if t == tool for f in fs
        )
    )  # fmt: skip


def _call_line(call: dict, previous: list[dict], expected: dict, lang: str) -> str:
    en = lang == "en"
    tool, code, args = call["name"] or ("text" if en else "metin"), call["code"], call["arguments"]
    if call["name"] is None:
        return (f"- A text was written instead of a tool call ({code})." if en
                else f"- Araç çağrısı yerine metin yazıldı ({code}).")  # fmt: skip
    fields = [f for f in _checked_fields(tool) if f in (args or {})]
    shown = {f: args[f] for f in fields} if fields else args
    line = (f"- {tool} was not run ({code}): the model proposed {_value(shown)}" if en
            else f"- {tool} çalıştırılmadı ({code}): model {_value(shown)} önerdi")  # fmt: skip
    fixes = po.mismatched_fields(_checked_fields(tool), args or {}, expected)
    if fixes:
        asked = "; ".join(f"{k}={v}" for k, v in fixes)
        line += f"; the question asks {asked}" if en else f"; soru {asked} istiyor"
    corrected = any(p["name"] == tool and p["code"] == po.ENTITY_MISMATCH for p in previous)
    if code == po.REPEATED_ARGUMENTS and corrected:
        line += "; it did not follow the correction" if en else "; düzeltmeye uymadı"
    return line + "."


def failure_answer(
    route,
    expected: dict,
    calls: list[dict],
    gate: dict | None,
    failed_states: list[str],
    lang: str = "tr",
    truncated: bool = False,
    unsupported: tuple[str, ...] = (),
) -> str:
    """A2 şablonu: analiz yapılamadığında kullanıcıya giden deterministik cevap."""
    en = lang == "en"
    short, head, warnings, label = fm.WORDS[lang].sections
    request = request_summary(route, expected, lang)
    if failed_states or not truncated:
        text = (f"Analysis could not be completed: the request in the question ({request}) was "
                "not tested." if en else
                f"Analiz tamamlanamadı: sorudaki istek ({request}) sınanmadı.")  # fmt: skip
    else:
        text = (f"The model answer was cut off (ANSWER_TRUNCATED); the result for ({request}) is "
                "left to human review." if en else
                f"Model cevabı tamamlanamadı (ANSWER_TRUNCATED); ({request}) sonucu insan "
                "incelemesine bırakıldı.")  # fmt: skip
    lines = [f"{short} {text}", head]
    names = UNSUPPORTED_NAMES[lang]
    for code in unsupported:
        lines.append(f"- The tools do not test {names[code]}." if en
                     else f"- Araçlar {names[code]} sınamıyor.")  # fmt: skip
    for i, call in enumerate(calls):
        if call.get("code") and not call.get("eid"):
            lines.append(_call_line(call, calls[:i], expected, lang))
    ran = [f"[{c['eid']} {c['name']}]" for c in calls if c.get("eid")]
    if ran:
        lines.append(f"- Tools that ran: {', '.join(ran)}; not interpreted." if en
                     else f"- Çalışan araçlar: {', '.join(ran)}; yorumlanmadı.")  # fmt: skip
    if failed_states:
        lines.append(f"- Failed mandatory states: {', '.join(failed_states)}." if en
                     else f"- Başarısız zorunlu durumlar: {', '.join(failed_states)}.")  # fmt: skip
    if truncated:
        lines.append("- The answer exceeded the generation limit (ANSWER_TRUNCATED)." if en
                     else "- Cevap üretim sınırını aştı (ANSWER_TRUNCATED).")  # fmt: skip
    if len(lines) == 2:
        lines.append("- No tool was called." if en else "- Araç çağrılmadı.")
    codes = list((gate or {}).get("required_warnings") or [])
    status = (gate or {}).get("gate", "ANALYSIS_UNSAFE")
    lines += [f"{warnings} {', '.join(codes) or '—'}; gate {status}", f"{label} ANALYSIS_UNSAFE"]
    return "\n".join(lines)


def rejected_answer(calls: list[dict], gate: dict, validation: dict, unsupported: list[str],
                    lang: str = "tr") -> str:  # fmt: skip
    """Doğrulayıcının reddettiği cevap yerine (sert ihlal ya da desteksiz sayı): yalnız çalışan
    araçlar, gate ve uyarılar. İhlalin içeriği (desteksiz sayı, analiz sonrası tarih, yasak
    ifade) tekrar edilmez; yalnız türü ve sayısı."""
    en = lang == "en"
    short, head, warnings, label = fm.WORDS[lang].sections
    text = ("The model answer could not be verified and was not delivered; below is only the "
            "tool output summary, left to human review." if en else
            "Model cevabı doğrulanamadı ve teslim edilmedi; aşağıdakiler yalnız araç çıktısının "
            "özetidir, insan incelemesine bırakıldı.")  # fmt: skip
    lines = [f"{short} {text}", head]
    ran = [f"[{c['eid']} {c['name']}]" for c in calls if c.get("eid")]
    if ran:
        lines.append(f"- Tools that ran: {', '.join(ran)}; see the envelopes." if en
                     else f"- Çalışan araçlar: {', '.join(ran)}; ayrıntı zarflarda.")  # fmt: skip
    kinds = []
    if unsupported:
        kinds.append(f"{len(unsupported)} unsupported number(s)" if en
                     else f"{len(unsupported)} desteksiz sayı")  # fmt: skip
    if validation.get("hard"):
        kinds.append(f"{len(validation['hard'])} hard violation(s)" if en
                     else f"{len(validation['hard'])} sert ihlal")  # fmt: skip
    lines.append(f"- Validator: {', '.join(kinds)}." if en
                 else f"- Doğrulayıcı: {', '.join(kinds)}.")  # fmt: skip
    lines += [f"{warnings} {', '.join(gate['required_warnings']) or '—'}; gate {gate['gate']}",
              f"{label} {gate['labels']['primary']}"]  # fmt: skip
    return "\n".join(lines)


def unsupported_note(route, unsupported: tuple[str, ...], calls: list[dict], lang: str) -> str:
    """A3: analiz yapıldıysa desteklenmeyen istek için not satırı (Kanıt bölümünün sonuna)."""
    names = UNSUPPORTED_NAMES[lang]
    what = ", ".join(names[c] for c in unsupported)
    ran = ", ".join(dict.fromkeys(c["name"] for c in calls if c.get("eid"))) or "—"
    kind = TYPE_NAMES[lang].get(route.question_type, route.question_type)
    if lang == "en":
        return f"- Note: the tools do not test {what}; the analysis done is {kind} ({ran})."
    return f"- Not: araçlar {what} sınamıyor; yapılan analiz {kind} ({ran})."


def insert_note(answer: str, note: str, lang: str = "tr") -> str:
    """Not satırını Uyarılar bölümünden önceye koyar (yoksa sona)."""
    warnings = fm.WORDS[lang].sections[2]
    lines = answer.splitlines()
    for i, line in enumerate(lines):
        if line.strip().startswith(warnings):
            return "\n".join([*lines[:i], note, *lines[i:]])
    return "\n".join([*lines, note])
