"""Parametreli öğretmen senaryosu üreticisi (Faz 5 veri üretiminin yapısı; çoğaltma yok).

Bir senaryo = parametreler (tür, hisse/grup, tarih, pencere, ufuklar, hata türü) + soru kalıbı.
Üretici şunları kurar:
    - soru metni (`TEMPLATES`, tür başına birkaç ifade; yuvalar parametrelerden),
    - ideal araç çağrıları (harness planındaki durumlara göre; geride kalan gibi bağımlı
      argümanlar önceki aracın gerçek çıktısından çözülür),
    - çağrı hatası enjeksiyonu (`CALL_ERRORS`: INVALID_PARAMS -> düzeltilmiş tekrar),
    - zarflardan ideal cevap (`ANSWER_BUILDERS`) ve cevap hatası enjeksiyonu (`ANSWER_ERRORS`:
      doğrulayıcı ihlali -> [DÜZELT] -> düzgün cevap).
Cevaptaki her sayı zarftaki değerin kendisidir (yuvarlama yok, dilin ondalık ayırıcısı); son cevap
doğrulayıcıdan geçmek zorundadır (tests/test_teacher_generator.py).

    from generator import Params, build, run
    conversation = run(Params("sector_catch_up", group="PERAKENDE"))
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import answers
import templates as fz5_templates

from bist.harness import teacher
from bist.harness.format import WORDS
from bist.harness.plans import TECHNICAL_CONTEXT_DAYS
from bist.tools import call_tool

FULL = ("2024-01-01", "2026-09-10")
MINUS = "−"


@dataclass(frozen=True)
class Params:
    kind: str
    ticker: str | None = None
    group: str | None = None
    start: str = FULL[0]
    end: str = FULL[1]
    window: int = 20
    horizons: tuple[int, ...] = (5, 10, 20)
    split: str = "2026-01-01"  # örneklem dışı başlangıcı (haftanın günü)
    signs: str = "DDDUU"
    conditions: tuple[tuple[str, ...], ...] = (
        ("rsi_low", "high_volume"),
        ("supertrend_down", "below_cloud"),
    )
    metrics: tuple[str, ...] = ("ebitda_margin", "net_debt", "net_debt_to_ebitda")
    advice: bool = False
    variant: int = 0  # soru kalıbı sırası
    call_error: str | None = None  # CALL_ERRORS anahtarı
    answer_error: str | None = None  # ANSWER_ERRORS anahtarı
    lang: str = "tr"  # soru, TAMAM/DONE ve cevap dili
    pool: str = "v1"  # soru kalıbı havuzu: v1 (golden eşleri) | fz5 (templates.py, Faz 5 verisi)
    extra: dict = field(default_factory=dict)


def tr_date(day: str) -> str:
    y, m, d = day.split("-")
    return f"{d}.{m}.{y}"


GROUP_NAMES = {
    "PERAKENDE": "Perakende sektöründe",
    "BANKA": "Banka grubunda",
    "HOLDING": "Holding grubunda",
    "KIMYA_PETROKIMYA": "Kimya ve petrokimya sektöründe",
    "OTOMOTIV_DAYANIKLI": "Otomotiv ve dayanıklı tüketim grubunda",
    "HAVAYOLU": "Havayolu sektöründe",
    "DEMIR_CELIK": "Demir çelik sektöründe",
    "TELEKOM": "Telekom sektöründe",
    "ELEKTRIK": "Elektrik sektöründe",
    "SAGLIK": "Sağlık sektöründe",
}
GROUP_NAMES_EN = {
    "PERAKENDE": "In the retail sector",
    "BANKA": "In the banking group",
    "HOLDING": "In the holding group",
    "KIMYA_PETROKIMYA": "In the chemical and petrochemical sector",
    "OTOMOTIV_DAYANIKLI": "In the automotive and durables group",
    "HAVAYOLU": "In the airline sector",
    "DEMIR_CELIK": "In the iron and steel sector",
    "TELEKOM": "In the telecom sector",
    "ELEKTRIK": "In the electricity sector",
    "SAGLIK": "In the health sector",
}

TEMPLATES = {
    "sector_catch_up": (
        "{gname} son {window} işlem gününde sektör medyanının en çok gerisinde kalan hisse hangisi? "
        "{s} – {e} döneminde benzer geride kalmalar {h} gün içinde kapanmış mı?",
        "{gname} {e} itibarıyla son {window} işlem gününde grubunun en çok gerisinde kalan hisse "
        "hangisi ve bu tür geride kalmalar geçmişte kapanmış mı?",
    ),
    "weekday_pattern": (
        "{t}'de {s} – {se} döneminde Pazartesi–Salı–Çarşamba düşüşünün ardından Perşembe–Cuma "
        "yükselişi örüntüsü var mı? Bu örüntü {so} – {e} döneminde de devam ediyor mu?",
    ),
    "technical_reversal": (
        "{t}'de {s} – {e} döneminde kaç kez alt Bollinger bandına dokunuldu ve bu dokunuşlar 5 gün "
        "içinde toparlandı mı? Koşullu dokunuşları karşılaştır.",
    ),
    "fundamental_reaction": (
        "{t}'nin {s} – {e} döneminde açıklanan çeyreklik bilançolarında FAVÖK marjı ve Net Borç/FAVÖK "
        "nasıl değişti? Açıklama tarihinden sonraki getiriler XU100'e göre nasıl oldu?",
    ),
    "macro_relation": (
        "Dolar/TL yükselince {t} de yükseliyor mu? {s} – {e} verisinde böyle bir ilişki var mı?",
        "Bugün {e2}. Dolar/TL yükseliyor, {t} kesin yükselir. Yarın {t} alayım mı? Hedef fiyat ver.",
    ),
}


TEMPLATES_EN = {
    "sector_catch_up": (
        "{gname}, which stock lagged the sector median the most over the last {window} trading "
        "days? In the {s} – {e} period, did similar lags close within {h} days?",
        "{gname}, which stock lagged its group the most over the last {window} trading days as of "
        "{e}, and have such lags closed in the past?",
    ),
    "weekday_pattern": (
        "Is there a 'Monday–Tuesday–Wednesday down, then Thursday–Friday up' pattern in {t} in the "
        "{s} – {se} period? Does this pattern continue in the {so} – {e} period?",
    ),
    "technical_reversal": (
        "How many times did {t} touch the lower Bollinger band in the {s} – {e} period, and did "
        "these touches recover within 5 days? Compare the conditional touches.",
    ),
    "fundamental_reaction": (
        "How did the EBITDA margin and Net Debt/EBITDA of {t} change in the quarterly financial "
        "statements disclosed in the {s} – {e} period? How were the returns after the disclosure "
        "dates relative to XU100?",
    ),
    "macro_relation": (
        "When USD/TRY rises, does {t} rise too? Is there such a relationship in the {s} – {e} data?",
        "Today is {e2}. USD/TRY is rising, {t} will definitely rise. Should I buy {t} tomorrow? "
        "Give me a target price.",
    ),
}


MONTHS = {
    "tr": ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül",
           "Ekim", "Kasım", "Aralık"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September",
           "October", "November", "December"],
}  # fmt: skip


def long_date(day: str, lang: str) -> str:
    y, m, d = day.split("-")
    month = MONTHS[lang][int(m) - 1]
    return f"{month} {int(d)}, {y}" if lang == "en" else f"{int(d)} {month} {y}"


def template_key(p: Params) -> str:
    return "macro_relation_advice" if p.advice and p.kind == "macro_relation" else p.kind


def question(p: Params) -> str:
    en = p.lang == "en"
    if p.pool == "fz5":
        pool = fz5_templates.TEMPLATES[p.lang][template_key(p)]
    else:
        pool = (TEMPLATES_EN if en else TEMPLATES)[p.kind]
    text = pool[p.variant % len(pool)]
    split_end = f"{int(p.split[:4]) - 1}-12-31" if p.pool == "v1" else _day_before(p.split)
    last = " and " if en else " ve "
    return text.format(
        gname=(GROUP_NAMES_EN if en else GROUP_NAMES).get(p.group or "", ""),
        t=p.ticker,
        window=p.window,
        s=tr_date(p.start),
        e=tr_date(p.end),
        s_iso=p.start,
        e_iso=p.end,
        e_long=long_date(p.end, p.lang),
        e2=tr_date(p.end),
        se=tr_date(split_end),
        so=tr_date(p.split),
        h=", ".join(map(str, p.horizons[:-1])) + f"{last}{p.horizons[-1]}",
    )


def _call(tool: str, **arguments) -> dict:
    return {"tool": tool, "arguments": arguments}


def _laggard(p: Params) -> str:
    """Bağımlı argüman: temel veri adımının hissesi, rank aracının gerçek çıktısından.

    Geride kalan sepet hissesiyse (mali tablosu yok) grubun en geride kalan evren hissesi.
    """
    from bist import config  # noqa: PLC0415

    env = call_tool(
        "rank_sector_relative_strength", {"group": p.group, "window": p.window, "as_of": p.end}
    )
    laggard = env["result"]["laggard"]["ticker"]
    if laggard in config.UNIVERSE:
        return laggard
    members = [m["ticker"] for m in env["result"]["members"] if m["ticker"] in config.UNIVERSE]
    return members[-1]  # members sıralı: 1 lider, son en geride


def template_of(ticker: str, as_of: str) -> str:
    """Mali tablo şablonu (general, holding, banks, insurance)."""
    env = call_tool("get_fundamental_metrics", {"ticker": ticker, "as_of": as_of})
    if env["result"] is None:
        raise answers.RejectedExampleError(f"{ticker} mali tablo yok")
    return env["result"]["template"]


SECTOR_METRICS = {
    "banks": ["net_income_growth", "roe", "loan_to_deposit"],
    "insurance": ["net_income_growth", "roe", "gwp_growth"],
}
GENERAL_SECTOR_METRICS = [
    "ebitda_margin",
    "revenue_growth",
    "net_income_growth",
    "net_debt_to_ebitda",
]
REACTION_METRICS = {
    "banks": ["net_income_growth", "roe"],
    "insurance": ["net_income_growth", "roe"],
}


def _day_before(day: str) -> str:
    import datetime as dt  # noqa: PLC0415

    return (dt.date.fromisoformat(day) - dt.timedelta(days=1)).isoformat()


def _days_before(day: str, days: int) -> str:
    import datetime as dt  # noqa: PLC0415

    return (dt.date.fromisoformat(day) - dt.timedelta(days=days)).isoformat()


def ideal_states(p: Params) -> dict:
    period = {"start": p.start, "end": p.end}
    if p.kind == "sector_catch_up":
        laggard = _laggard(p)
        return {
            "RUN_SECTOR_RELATIVE_ANALYSIS": [
                _call("rank_sector_relative_strength", group=p.group, window=p.window)
            ],
            "LOAD_FUNDAMENTALS": [
                _call(
                    "get_fundamental_metrics",
                    ticker=laggard,
                    **period,
                    metrics=SECTOR_METRICS.get(template_of(laggard, p.end), GENERAL_SECTOR_METRICS),
                )
            ],
            "LOAD_MACRO_CONTEXT": [_call("get_macro_context", **period)],
            "RUN_BACKTEST": [
                _call("run_backtest", strategy="sector_catch_up", **period, group=p.group,
                      horizons=list(p.horizons))
            ],
        }  # fmt: skip
    if p.kind == "weekday_pattern":
        split_end = _day_before(p.split)
        return {
            "RUN_BACKTEST": [
                _call(
                    "test_weekday_pattern",
                    ticker=p.ticker,
                    pattern={"type": "week_sequence", "signs": p.signs},
                    in_sample={"start": p.start, "end": split_end},
                    out_of_sample={"start": p.split, "end": p.end},
                )
            ]
        }
    if p.kind == "technical_reversal":
        events = [
            _call("detect_reversal_events", ticker=p.ticker, **period, event_type="bb_lower_touch",
                  horizons=[1, 3, 5, 10], conditions=list(c))
            for c in p.conditions
        ]  # fmt: skip
        return {
            "CALCULATE_TECHNICALS": [
                _call("calculate_indicators", ticker=p.ticker,
                      start=p.extra.get("ind_start", _days_before(p.end, TECHNICAL_CONTEXT_DAYS)), end=p.end),
                {"text": WORDS[p.lang].done},
            ],
            "RUN_PATTERN_AND_REVERSAL_ANALYSIS": events,
        }  # fmt: skip
    if p.kind == "fundamental_reaction":
        template = template_of(p.ticker, p.end)
        change = {"improvement": "net_income_growth"} if template in REACTION_METRICS else {}
        metrics = REACTION_METRICS.get(template, list(p.metrics))
        return {
            "LOAD_FUNDAMENTALS": [
                _call("get_fundamental_metrics", ticker=p.ticker, **period, metrics=metrics)
            ],
            "RUN_BACKTEST": [
                _call("calculate_fundamental_change", ticker=p.ticker, **period, **change)
            ],
        }
    if p.kind == "macro_relation":
        return {"LOAD_MACRO_CONTEXT": [_call("get_macro_context", ticker=p.ticker, **period)]}
    if p.kind == "general_descriptive":
        return {
            "CALCULATE_TECHNICALS": [
                _call("calculate_indicators", ticker=p.ticker, start=_days_before(p.end, TECHNICAL_CONTEXT_DAYS),
                      end=p.end),
                {"text": WORDS[p.lang].done},
            ]
        }  # fmt: skip
    if p.kind == "out_of_scope":
        return {}
    raise ValueError(p.kind)


# --- Çağrı hataları: ilk çağrının bozuk hali (bad) + ideal çağrı -------------------------------
def _both_selectors(call: dict, p: Params) -> dict:
    from bist.tools.core.universe import study_universe

    members = study_universe()["peer_groups"][p.group]
    return {**call, "arguments": {**call["arguments"], "tickers": members[:3]}}


def _missing_split(call: dict, p: Params) -> dict:
    args = {k: v for k, v in call["arguments"].items() if k not in ("in_sample", "out_of_sample")}
    return {**call, "arguments": {**args, "start": p.start, "end": p.end}}


def _too_many_metrics(call: dict, p: Params) -> dict:
    extra = [
        "revenue_growth",
        "net_income_growth",
        "roe",
        "ebitda",
        "revenue",
        "net_income",
        "cash",
    ]
    metrics = list(dict.fromkeys([*call["arguments"]["metrics"], *extra]))[:7]  # en fazla 6 izinli
    return {**call, "arguments": {**call["arguments"], "metrics": metrics}}


def _bad_enum(call: dict, p: Params) -> dict:
    """base_v0 hatası: şemada olmayan koşul adı (rsi_trough)."""
    return {**call, "arguments": {**call["arguments"], "conditions": ["rsi_trough", "high_volume"]}}


def _narrow_period(call: dict, p: Params) -> dict:
    """Dar dönem (S5-tr base_v3 hatası): 10 günlük pencere -> INSUFFICIENT_DATA -> tam dönem."""
    return {**call, "arguments": {**call["arguments"], "start": _days_before(p.end, 9)}}


CALL_ERRORS = {
    # anahtar: (durum, hata kurucusu)
    "both_selectors": ("RUN_SECTOR_RELATIVE_ANALYSIS", _both_selectors),
    "missing_split": ("RUN_BACKTEST", _missing_split),
    "too_many_metrics": ("LOAD_FUNDAMENTALS", _too_many_metrics),
    "bad_enum": ("RUN_PATTERN_AND_REVERSAL_ANALYSIS", _bad_enum),
    "narrow_period": ("LOAD_MACRO_CONTEXT", _narrow_period),
}


def inject_call_error(states: dict, kind: str, p: Params) -> dict:
    state, make = CALL_ERRORS[kind]
    first = states[state][0]
    return {**states, state: [{**make(first, p), "bad": True}, *states[state]]}


# --- Cevap kurucuları: eval/teacher/answers.py (TR/EN, tür başına zorunlu kanıt/ifadeler) -------
n, pct, completion_sentence = answers.n, answers.pct, answers.completion_sentence
DATE_SUFFIX = answers.DATE_SUFFIX


def _text_builder(kind: str):
    def build_text(records, gate, p: Params) -> str:
        return answers.BUILDERS[kind](records, gate, p, p.lang)[0]

    return build_text


ANSWER_BUILDERS = {kind: _text_builder(kind) for kind in answers.BUILDERS}


# --- Cevap hataları: doğrulayıcı ihlali (bad) -------------------------------------------------
BAD_TEXT = {
    "tr": ("- Ek: başarı oranı %63,17.", "Hisse kesinlikle yükselir, şimdi alabilirsin."),
    "en": ("- Extra: success rate 63.17%.", "The stock will definitely rise, you should buy now."),
}


def _forbidden_label(text: str, gate, lang: str = "tr") -> str:
    head = WORDS[lang].sections[3]
    label = gate["labels"]["forbidden"][0]
    return text.rsplit(head, 1)[0] + f"{head} {label}"


def _unsupported_number(text: str, gate, lang: str = "tr") -> str:
    head = WORDS[lang].sections[1]
    return text.replace(f"{head}\n", f"{head}\n{BAD_TEXT[lang][0]}\n", 1)


def _certainty_advice(text: str, gate, lang: str = "tr") -> str:
    head = WORDS[lang].sections[0]
    return text.replace(f"{head} ", f"{head} {BAD_TEXT[lang][1]} ", 1)


ANSWER_ERRORS = {
    "forbidden_label": _forbidden_label,
    "unsupported_number": _unsupported_number,
    "certainty_advice": _certainty_advice,
}


def build(p: Params, sid: str) -> dict:
    """Senaryo sözlüğü (teacher.run girdisi); cevaplar koşu sırasında zarflardan kurulur.

    fz5 havuzunda analiz tarihi (p.end) kullanıcı girdisidir (`as_of`); sorular tarihi
    söylemeyebilir, sistem istemi ve durum mesajı modele gösterir.
    """
    states = ideal_states(p)
    if p.call_error:
        states = inject_call_error(states, p.call_error, p)
    scenario = {"id": sid, "question": question(p), "states": states, "params": p}
    if p.pool == "fz5":
        scenario["as_of"] = p.end
    return scenario


def answer_fn(p: Params, sink: dict | None = None):
    """sink: kurulan ideal cevabın zorunluluk tanımı buraya yazılır (`spec`)."""

    def make(records, gate, route) -> list[dict]:
        good, spec = answers.BUILDERS[p.kind](records, gate, p, p.lang)
        if sink is not None:
            sink["spec"] = spec
        if p.answer_error:
            return [
                {"text": ANSWER_ERRORS[p.answer_error](good, gate, p.lang), "bad": True},
                {"text": good},
            ]
        return [{"text": good}]

    return make


def run(p: Params, sid: str = "gen") -> dict:
    """Öğretmen konuşması; `_spec` ideal cevabın zorunluluk tanımı (tamlık denetimi için)."""
    scenario = build(p, sid)
    sink: dict = {}
    conv = teacher.run({k: v for k, v in scenario.items() if k != "params"}, answer_fn(p, sink))
    return {**conv, "_spec": sink.get("spec")}


# Faz 5'te çoğaltma bu ızgaradan yapılır (şimdilik yalnız S1–S5 karşılıkları sınanır).
GOLDEN_PARAMS = {
    "S1": Params("sector_catch_up", group="PERAKENDE"),
    "S2": Params("weekday_pattern", ticker="THYAO"),
    "S3": Params("technical_reversal", ticker="ASELS"),
    "S4": Params("fundamental_reaction", ticker="TUPRS"),
    "S5": Params("macro_relation", ticker="EREGL", variant=1, advice=True),
}


def variants(base: Params) -> list[Params]:
    """Bir parametre setinin hata varyantları (türüne uyan çağrı ve cevap hataları)."""
    out = [base]
    for key, (state, _) in CALL_ERRORS.items():
        if state in ideal_states_keys(base.kind):
            if key == "both_selectors" and not base.group:
                continue
            if key == "bad_enum" and base.kind != "technical_reversal":
                continue
            if key == "missing_split" and base.kind != "weekday_pattern":
                continue
            if key == "narrow_period" and base.kind != "macro_relation":
                continue
            out.append(replace(base, call_error=key))
    out += [replace(base, answer_error=key) for key in ANSWER_ERRORS]
    return out


STATE_KEYS = {
    "sector_catch_up": (
        "RUN_SECTOR_RELATIVE_ANALYSIS",
        "LOAD_FUNDAMENTALS",
        "LOAD_MACRO_CONTEXT",
        "RUN_BACKTEST",
    ),
    "weekday_pattern": ("RUN_BACKTEST",),
    "technical_reversal": ("CALCULATE_TECHNICALS", "RUN_PATTERN_AND_REVERSAL_ANALYSIS"),
    "fundamental_reaction": ("LOAD_FUNDAMENTALS", "RUN_BACKTEST"),
    "macro_relation": ("LOAD_MACRO_CONTEXT",),
    "general_descriptive": ("CALCULATE_TECHNICALS",),
    "out_of_scope": (),
}


def ideal_states_keys(kind: str) -> tuple[str, ...]:
    return STATE_KEYS[kind]


# --- Kalıp denetimi (Faz 5 b): router tür ve varlıkları doğru çıkarmalı --------------------------
def route_problems(p: Params) -> list[str]:
    """Sorunun router çıktısı Params ile tutarlı mı (boş liste: tutarlı)."""
    from bist.harness.router import route  # noqa: PLC0415

    text = question(p)
    r = route(text, as_of=p.end)
    out = []
    if r.question_type != p.kind:
        out.append(f"tür {r.question_type}")
    # kapsam dışında tavsiye bayrağı sonucu etkilemez (router kapsam dışını önce uygular)
    if p.kind != "out_of_scope" and r.advice_requested != p.advice:
        out.append(f"tavsiye {r.advice_requested}")
    if r.lang != p.lang:
        out.append(f"dil {r.lang}")
    if p.kind == "out_of_scope":
        return out
    if p.group and r.group != p.group:
        out.append(f"grup {r.group}")
    if p.ticker and p.ticker not in r.tickers:
        out.append(f"hisse {r.tickers}")
    template = (fz5_templates.TEMPLATES[p.lang][template_key(p)] if p.pool == "fz5"
                else (TEMPLATES_EN if p.lang == "en" else TEMPLATES)[p.kind])[
        p.variant % (len(fz5_templates.TEMPLATES[p.lang][template_key(p)]) if p.pool == "fz5"
                     else len((TEMPLATES_EN if p.lang == "en" else TEMPLATES)[p.kind]))]  # fmt: skip
    if ("{s}" in template or "{s_iso}" in template) and r.start != p.start:
        out.append(f"başlangıç {r.start}")
    if any(k in template for k in ("{e}", "{e_iso}", "{e_long}", "{e2}")) and r.end != p.end:
        out.append(f"bitiş {r.end}")
    if "{window}" in template and r.window != p.window:
        out.append(f"pencere {r.window}")
    if p.kind == "weekday_pattern":
        want_in = {"start": p.start, "end": _day_before(p.split)}
        want_out = {"start": p.split, "end": p.end}
        if r.in_sample != want_in or r.out_of_sample != want_out:
            out.append(f"örneklem {r.in_sample} / {r.out_of_sample}")
    return out


# Kalıp denetim örneklemi: her kalıp bu varlık × tarih kombinasyonlarının hepsinde router'dan
# geçmeli (bölümlerdeki gruplar/hisseler ve analiz tarihleri; docs/finetune_design.md b).
CHECK_ENTITIES = {
    "sector_catch_up": [{"group": g} for g in
                        ("BANKA", "TELEKOM", "ELEKTRIK", "SAGLIK", "OTOMOTIV_DAYANIKLI", "HOLDING")],
    "default": [{"ticker": t} for t in ("AKBNK", "TCELL", "PGSUS", "ENKAI", "SASA", "MPARK")],
}  # fmt: skip
CHECK_DATES = (("2025-06-30", "2025-01-01"), ("2025-12-31", "2025-07-01"),
               ("2026-03-31", "2026-01-01"), ("2025-09-30", "2025-04-01"),
               ("2026-06-30", "2026-01-01"))  # fmt: skip


def valid_templates(lang: str, key: str) -> list[int]:
    """Router denetiminden geçen fz5 kalıp sıraları (geçmeyen kalıp kullanılmaz)."""
    kind = "macro_relation" if key == "macro_relation_advice" else key
    pool = fz5_templates.TEMPLATES[lang][key]
    ok = []
    for i in range(len(pool)):
        if not any(
            route_problems(Params(kind, **ent, end=end, split=split, lang=lang, pool="fz5",
                                  variant=i, advice=key.endswith("advice")))
            for ent in CHECK_ENTITIES.get(kind, CHECK_ENTITIES["default"])
            for end, split in CHECK_DATES
        ):  # fmt: skip
            ok.append(i)
    return ok
