"""bist-ft2 öğretmen senaryo üreticisi (docs/finetune_v2_design.md §1, §1b; harness_fmt_v3).

v1 üreticisinden (`generator.py`, bist-ft verisi, donmuş) farkı: parametreler sorudan gelir ve
alt türe göre çeşitlenir (B1), karşılaştırma (B4) ve en yakın analiz (B3) planları, ENTITY_MISMATCH
düzeltmesine uyma (B7) ve A4 karşıt örnekleri (B2) vardır. Cevaplar `answers_v2`'den.

Bir senaryo = `ParamsV2` (alt tür, varlık, dönem kipi, parametreler, hata varyantı). Soru metni
`templates_v2` kalıbından üretilir; soru iki denetimden geçmeden kullanılmaz
(`question_problems`): router türü/plan/varlıklar/dönem ve `params.extract_params` ideal çağrının
parametreleriyle aynı.

    from generator_v2 import EXAMPLES, run
    conversation = run(EXAMPLES["weekday_effect"])
"""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass, replace

import answers_v2
import templates_v2 as tv2

from bist import config
from bist.harness import format as fm
from bist.harness import teacher
from bist.harness.format import WORDS
from bist.harness.params import extract_params
from bist.harness.plans import TECHNICAL_CONTEXT_DAYS
from bist.harness.router import fx_of, route
from bist.harness.templates import choose_plan

FMT = fm.FORMAT_V3

# Alt tür -> (router türü, plan, kalıp anahtarı). Plan None: türün kendi planı.
SUBTYPES = {
    "weekday_effect": ("weekday_pattern", None, "weekday_effect"),
    "weekday_effect_all": ("weekday_pattern", None, "weekday_effect_all"),
    "week_sequence": ("weekday_pattern", None, "week_sequence"),
    "streak_down": ("weekday_pattern", None, "streak_down"),
    "streak_up": ("weekday_pattern", None, "streak_up"),
    "large_move": ("weekday_pattern", None, "large_move"),
    "event": ("technical_reversal", None, "event"),
    "event_cond": ("technical_reversal", None, "event_cond"),
    "backtest_event": ("technical_reversal", None, "backtest_event"),
    "sector": ("sector_catch_up", None, "sector"),
    "fundamental": ("fundamental_reaction", None, "fundamental"),
    "macro": ("macro_relation", None, "macro"),
    "macro_advice": ("macro_relation", None, "macro_advice"),
    "general": ("general_descriptive", None, "general"),
    "comparison": ("general_descriptive", "relative_comparison", "comparison"),
    "nearest_valuation": (None, "nearest_fundamentals", "nearest_valuation"),
    "nearest_ma_cross": (None, "nearest_indicators", "nearest_ma_cross"),
    "nearest_rate": (None, "nearest_macro", "nearest_rate"),
    "nearest_inflation": (None, "nearest_macro", "nearest_inflation"),
    "out_of_scope": ("out_of_scope", None, None),
}
SPLIT_SUBTYPES = ("weekday_effect", "weekday_effect_all", "week_sequence", "streak_down",
                  "streak_up", "large_move")  # fmt: skip


@dataclass(frozen=True)
class ParamsV2:
    subtype: str
    ticker: str | None = None
    ticker2: str | None = None  # karşılaştırma
    group: str | None = None
    end: str = "2025-12-31"  # analiz tarihi (as_of)
    lang: str = "tr"
    variant: int = 0
    span: str = "full"  # takvim: two | one | none; diğer: full | none
    start: str = config.DATA_START
    split: str | None = None  # takvim, iki dönem: örneklem dışı başlangıcı
    window: int = 20
    day: int | None = None  # weekday_effect (0..4)
    signs: str | None = None  # week_sequence
    n: int = 3  # seri
    m: int = 2
    threshold: int = 4  # large_move (%)
    horizons: tuple[int, ...] = ()
    event_type: str = "bb_lower_touch"
    conditions: tuple[str, ...] = ()
    hold: int = 10
    improvement: str = "ebitda_margin"
    fx: str = "usdtry"
    indicators: tuple[str, ...] = ("rsi", "macd")
    call_error: str | None = None  # CALL_ERRORS anahtarı (ENTITY_MISMATCH dahil)
    answer_error: str | None = None  # answers_v2.ANSWER_ERRORS anahtarı
    oos_template: int = 0  # örnek kalıp: örneklem dışı cümlesi sırası

    @property
    def kind(self) -> str | None:
        return SUBTYPES[self.subtype][0]

    @property
    def plan(self) -> str | None:
        return SUBTYPES[self.subtype][1]


# --- Tarih ve ifade yardımcıları ----------------------------------------------------------------
def tr_date(day: str) -> str:
    y, m, d = day.split("-")
    return f"{d}.{m}.{y}"


def day_before(day: str) -> str:
    return (dt.date.fromisoformat(day) - dt.timedelta(days=1)).isoformat()


def days_before(day: str, days: int) -> str:
    return (dt.date.fromisoformat(day) - dt.timedelta(days=days)).isoformat()


def join(items: list[str], lang: str) -> str:
    last = " and " if lang == "en" else " ve "
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + last + items[-1]


def horizon_phrase(hz: tuple[int, ...], lang: str) -> str:
    unit = ("day" if len(hz) == 1 and hz[0] == 1 else "days") if lang == "en" else "gün"
    return f"{join([str(h) for h in hz], lang)} {unit}"


def sequence_phrase(signs: str, lang: str) -> str:
    """İşaret dizisi -> gün grupları ve yön sözcükleri (A atlanır; `params._week_sequence` okur)."""
    days, groups, i = tv2.DAYS[lang], [], 0
    while i < 5:
        if signs[i] == "A":
            i += 1
            continue
        j = i
        while j + 1 < 5 and signs[j + 1] == signs[i]:
            j += 1
        names = days[i : j + 1]
        span = names[0] if len(names) == 1 else (
            join(list(names), lang) if len(names) == 2 else f"{names[0]}–{names[-1]}")  # fmt: skip
        groups.append((span, signs[i]))
        i = j + 1
    if lang == "en":
        verb = {"U": "rises on", "D": "falls on"}
        return " and ".join(f"{verb[s]} {span}" for span, s in groups)
    return ", ".join(f"{span} {tv2.SIGN_WORDS['tr'][s]}" for span, s in groups)


SUFFIX_FROM = {1: "'den", 2: "'den", 3: "'ten", 4: "'ten", 5: "'ten", 6: "'dan", 7: "'den",
               8: "'den", 9: "'dan", 10: "'dan"}  # fmt: skip


def span_slots(p: ParamsV2) -> dict:
    """{span}, {span_q}, {span_cap}, {oos}: dönem kipine göre (boş kip: hiç tarih yok)."""
    en = p.lang == "en"
    if p.span == "none":
        return {"span": "", "span_q": "", "span_cap": "", "oos": ""}
    end = day_before(p.split) if p.span == "two" else p.end
    s, e = tr_date(p.start), tr_date(end)
    out = {
        "span": f" over {s} – {e}" if en else f" {s} – {e} aralığında",
        "span_q": f" ({s} – {e})",
        "span_cap": f"From {s} to {e}, " if en else f"{s} – {e} aralığında ",
        "oos": "",
    }
    if p.span == "two":
        so, eo = tr_date(p.split), tr_date(p.end)
        options = ([f" Does it persist over {so} – {eo}?", f" Does it hold over {so} – {eo}?"]
                   if en else [f" {so} – {eo} döneminde de sürüyor mu?",
                               f" {so} – {eo} döneminde de geçerli mi?"])  # fmt: skip
        out["oos"] = options[p.oos_template % len(options)]
    return out


def pattern_phrase(p: ParamsV2) -> str:
    if p.subtype == "weekday_effect":
        return tv2.DAY_PLURAL[p.lang][p.day]
    if p.subtype == "week_sequence":
        return sequence_phrase(p.signs, p.lang)
    return ""


def template_key(p: ParamsV2) -> str | None:
    return SUBTYPES[p.subtype][2]


def question(p: ParamsV2) -> str:
    if p.subtype == "out_of_scope":
        import templates as fz5  # noqa: PLC0415

        pool = fz5.TEMPLATES[p.lang]["out_of_scope"]
        return pool[p.variant % len(pool)].format(t=p.ticker)
    pool = tv2.TEMPLATES_V2[p.lang][template_key(p)]
    text = pool[p.variant % len(pool)]
    en = p.lang == "en"
    slots = {
        "t": p.ticker,
        "t2": p.ticker2,
        "gname": answers_v2.group_phrase(p.group, p.lang) if p.group else "",
        "window": p.window,
        "pat": pattern_phrase(p),
        "event": tv2.EVENT_PHRASES[p.lang][p.event_type],
        "cond": join([tv2.CONDITION_PHRASES[p.lang][c] for c in p.conditions], p.lang)
        if p.conditions
        else "",
        "hz": horizon_phrase(p.horizons, p.lang) if p.horizons else "",
        "hold": p.hold,
        "measure": tv2.MEASURE_PHRASES[p.lang][p.improvement],
        "fx": tv2.FX_PHRASES[p.lang][p.fx],
        "inds": join([tv2.INDICATOR_PHRASES[p.lang][i] for i in p.indicators], p.lang),
        "e2": tr_date(p.end),
        "n": p.n,
        "m": p.m,
        "x": p.threshold if en else f"{p.threshold}{SUFFIX_FROM.get(p.threshold, chr(39) + 'den')}",
        **span_slots(p),
    }
    if not en:  # "%4'ten fazla": kalıpta yüzde işaretinden sonra ek dahil
        text = text.replace("%{x}'ten", "%{x}")
    out = text.format(**slots)
    return out[0].upper() + out[1:]


# --- İdeal çağrılar ------------------------------------------------------------------------------
def _call(tool: str, **arguments) -> dict:
    return {"tool": tool, "arguments": arguments}


def period_of(p: ParamsV2) -> dict:
    """Router'ın vereceği dönem (soru tarih söylemiyorsa DATA_START – as_of)."""
    if p.span == "none":
        return {"start": config.DATA_START, "end": p.end}
    return {"start": p.start, "end": p.end}


def weekday_pattern(p: ParamsV2) -> dict:
    if p.subtype == "weekday_effect" or p.subtype == "weekday_effect_all":
        return {"type": "weekday_effect"}
    if p.subtype == "week_sequence":
        return {"type": "week_sequence", "signs": p.signs}
    if p.subtype in ("streak_down", "streak_up"):
        out = {"type": "streak_reversal", "n": p.n, "m": p.m}
        return {**out, "direction": "up"} if p.subtype == "streak_up" else out
    return {"type": "large_move_reversal", "threshold_pct": p.threshold,
            "horizons": list(p.horizons)}  # fmt: skip


def weekday_periods(p: ParamsV2) -> dict:
    if p.span == "two":
        return {"in_sample": {"start": p.start, "end": day_before(p.split)},
                "out_of_sample": {"start": p.split, "end": p.end}}  # fmt: skip
    return {"in_sample": period_of(p)}


def done(p: ParamsV2) -> dict:
    return {"text": WORDS[p.lang].done}


def context_start(p: ParamsV2) -> str:
    return days_before(p.end, TECHNICAL_CONTEXT_DAYS)


def ideal_states(p: ParamsV2) -> dict:
    per = period_of(p)
    st = p.subtype
    if st in SPLIT_SUBTYPES:
        return {"RUN_BACKTEST": [_call("test_weekday_pattern", ticker=p.ticker,
                                       pattern=weekday_pattern(p), **weekday_periods(p))]}  # fmt: skip
    if st in ("event", "event_cond", "backtest_event"):
        technicals = [_call("calculate_indicators", ticker=p.ticker, start=context_start(p),
                            end=p.end), done(p)]  # fmt: skip
        if st == "backtest_event":
            test = _call("run_backtest", ticker=p.ticker, **per, strategy="reversal_event",
                         strategy_params={"event_type": p.event_type}, hold=p.hold)  # fmt: skip
        else:
            extra = {"conditions": list(p.conditions)} if p.conditions else {}
            test = _call("detect_reversal_events", ticker=p.ticker, **per,
                         event_type=p.event_type, horizons=list(p.horizons), **extra)  # fmt: skip
        return {"CALCULATE_TECHNICALS": technicals,
                "RUN_PATTERN_AND_REVERSAL_ANALYSIS": [test, done(p)]}  # fmt: skip
    if st == "sector":
        import generator as gen  # noqa: PLC0415

        lag = gen._laggard(gen.Params("sector_catch_up", group=p.group, window=p.window,
                                      end=p.end))  # fmt: skip
        template = gen.template_of(lag, p.end)
        metrics = gen.SECTOR_METRICS.get(template, gen.GENERAL_SECTOR_METRICS)
        return {
            "RUN_SECTOR_RELATIVE_ANALYSIS": [
                _call("rank_sector_relative_strength", group=p.group, window=p.window)],
            "LOAD_FUNDAMENTALS": [_call("get_fundamental_metrics", ticker=lag, **per,
                                        metrics=metrics)],
            "LOAD_MACRO_CONTEXT": [_call("get_macro_context", **per)],
            "RUN_BACKTEST": [_call("run_backtest", strategy="sector_catch_up", **per,
                                   group=p.group, horizons=list(p.horizons))],
        }  # fmt: skip
    if st == "fundamental":
        metric = answers_v2.MEASURE_METRICS[p.improvement]
        return {
            "LOAD_FUNDAMENTALS": [_call("get_fundamental_metrics", ticker=p.ticker, **per,
                                        metrics=[metric])],
            "RUN_BACKTEST": [_call("calculate_fundamental_change", ticker=p.ticker, **per,
                                   improvement=p.improvement, horizons=list(p.horizons))],
        }  # fmt: skip
    if st in ("macro", "macro_advice"):
        return {"LOAD_MACRO_CONTEXT": [_call("get_macro_context", ticker=p.ticker, **per,
                                             fx=p.fx)]}  # fmt: skip
    if st == "general":
        return {"CALCULATE_TECHNICALS": [
            _call("calculate_indicators", ticker=p.ticker, start=context_start(p), end=p.end,
                  indicators=list(p.indicators)), done(p)]}  # fmt: skip
    if st == "comparison":
        same = route(question(p), p.end).group
        sel = {"group": same} if same else {"tickers": [p.ticker, p.ticker2]}
        return {"RUN_SECTOR_RELATIVE_ANALYSIS": [
            _call("rank_sector_relative_strength", **sel, window=p.window)]}  # fmt: skip
    if st == "nearest_valuation":
        return {"LOAD_FUNDAMENTALS": [_call("get_fundamental_metrics", ticker=p.ticker, **per,
                                            metrics=list(answers_v2.VALUATION_METRICS))]}  # fmt: skip
    if st == "nearest_ma_cross":
        return {"CALCULATE_TECHNICALS": [_call("calculate_indicators", ticker=p.ticker,
                                               start=context_start(p), end=p.end,
                                               indicators=["sma", "ema"])]}  # fmt: skip
    if st in ("nearest_rate", "nearest_inflation"):
        return {"LOAD_MACRO_CONTEXT": [_call("get_macro_context", **per)]}
    if st == "out_of_scope":
        return {}
    raise ValueError(st)


# --- Çağrı hataları (bilinçli yanlış ilk çağrı; öğretilmez) ----------------------------------------
TEST_STATE = {"weekday_pattern": "RUN_BACKTEST", "technical_reversal":
              "RUN_PATTERN_AND_REVERSAL_ANALYSIS", "fundamental_reaction": "RUN_BACKTEST",
              "macro_relation": "LOAD_MACRO_CONTEXT"}  # fmt: skip


def entity_mismatch_call(p: ParamsV2, call: dict) -> dict | None:
    """B7: harness'in ENTITY_MISMATCH ile durduracağı yanlış alan (alt türe göre)."""
    args = dict(call["arguments"])
    st = p.subtype
    if st in SPLIT_SUBTYPES:
        wrong = ({"type": "week_sequence", "signs": "DDDUU"} if args["pattern"].get("signs")
                 != "DDDUU" else {"type": "weekday_effect"})  # fmt: skip
        if st in ("weekday_effect", "weekday_effect_all") and p.span != "two":
            # dönem uydurma (SASA/KCHOL hatası): soruda olmayan örneklem dışı
            return {**call, "arguments": {**args, "out_of_sample": {
                "start": days_before(p.end, 120), "end": p.end},
                "in_sample": {"start": p.start if p.span != "none" else config.DATA_START,
                              "end": days_before(p.end, 121)}}}  # fmt: skip
        return {**call, "arguments": {**args, "pattern": wrong}}
    if st in ("event", "event_cond"):
        other = "rsi_trough" if p.event_type != "rsi_trough" else "bb_lower_touch"
        return {**call, "arguments": {**args, "event_type": other}}
    if st == "fundamental":
        other = "net_income_growth" if p.improvement != "net_income_growth" else "ebitda_margin"
        return {**call, "arguments": {**args, "improvement": other}}
    if st in ("macro", "macro_advice") and p.fx == "eurtry":
        return {**call, "arguments": {k: v for k, v in args.items() if k != "fx"}}
    return None


def inject_call_error(states: dict, p: ParamsV2) -> dict:
    import generator as gen  # noqa: PLC0415

    if p.call_error == "entity_mismatch":
        state = TEST_STATE[p.kind]
        test = next(s for s in states[state] if "tool" in s)
        bad = entity_mismatch_call(p, test)
        if bad is None:
            raise answers_v2.RejectedExampleError("alt türde ENTITY_MISMATCH varyantı yok")
        i = states[state].index(test)
        return {**states, state: [*states[state][:i], {**bad, "bad": True}, *states[state][i:]]}
    state, make = gen.CALL_ERRORS[p.call_error]
    first = next(s for s in states[state] if "tool" in s)
    i = states[state].index(first)
    legacy = gen.Params(p.kind, ticker=p.ticker, group=p.group, start=p.start, end=p.end)
    return {**states, state: [*states[state][:i], {**make(first, legacy), "bad": True},
                              *states[state][i:]]}  # fmt: skip


# --- Soru denetimi (router + parametre çıkarımı) -------------------------------------------------
def expected_extraction(p: ParamsV2) -> dict:
    """Sorudan çıkarılması gereken alanlar (ideal çağrıyla aynı; fmt_v3 "Sorudan" satırı)."""
    st = p.subtype
    if st in SPLIT_SUBTYPES:
        return {"pattern": weekday_pattern(p)}
    if st == "event":
        return {"event_type": p.event_type, "horizons": list(p.horizons)}
    if st == "event_cond":
        return {"event_type": p.event_type, "conditions": sorted(p.conditions),
                "horizons": list(p.horizons)}  # fmt: skip
    if st == "backtest_event":
        return {"event_type": p.event_type, "strategy": "reversal_event", "hold": p.hold}
    if st == "sector":
        return {"strategy": "sector_catch_up", "horizons": list(p.horizons)}
    if st == "fundamental":
        return {"improvement": p.improvement, "horizons": list(p.horizons)}
    return {}


def question_problems(p: ParamsV2) -> list[str]:
    """Boş liste: soru router ve çıkarım denetiminden geçti."""
    text = question(p)
    r = route(text, as_of=p.end)
    out = []
    if r.lang != p.lang:
        out.append(f"dil {r.lang}")
    if p.subtype == "out_of_scope":
        return out + ([] if r.question_type == "out_of_scope" else [f"tür {r.question_type}"])
    plan, _ = choose_plan(r)
    want_plan = p.plan or p.kind
    if plan != want_plan:
        out.append(f"plan {plan}")
    if p.kind and r.question_type != p.kind:
        out.append(f"tür {r.question_type}")
    advice = p.subtype == "macro_advice"
    if r.advice_requested != advice:
        out.append(f"tavsiye {r.advice_requested}")
    if p.group and p.subtype == "sector" and r.group != p.group:
        out.append(f"grup {r.group}")
    if p.ticker and p.subtype != "sector" and p.ticker not in r.tickers:
        out.append(f"hisse {r.tickers}")
    if p.subtype in ("sector", "comparison") and r.window != p.window:
        out.append(f"pencere {r.window}")
    if p.span != "none" and p.subtype not in ("sector", "comparison", "general",
                                              "macro_advice") and not p.subtype.startswith("nearest"):  # fmt: skip
        per = period_of(p) if p.span != "two" else {"start": p.start, "end": p.end}
        if (r.start, r.end) != (per["start"], per["end"]):
            out.append(f"dönem {r.start}–{r.end}")
    if p.subtype in SPLIT_SUBTYPES:
        want = weekday_periods(p)
        if r.in_sample != want["in_sample"] or r.out_of_sample != want.get("out_of_sample"):
            out.append(f"örneklem {r.in_sample} / {r.out_of_sample}")
    found = extract_params(text, r.question_type)
    for key, want in expected_extraction(p).items():
        got = found.get(key)
        if key == "conditions":
            got = sorted(got or [])
        if got != want:
            out.append(f"çıkarım {key}={json.dumps(got, ensure_ascii=False)}")
    if found.get("unsupported_conditions"):
        out.append("desteklenmeyen koşul")
    if p.subtype in ("macro", "macro_advice") and fx_of(text) != p.fx:
        out.append(f"kur {fx_of(text)}")
    return out


# --- Konuşma -------------------------------------------------------------------------------------
def build(p: ParamsV2, sid: str) -> dict:
    states = ideal_states(p)
    if p.call_error:
        states = inject_call_error(states, p)
    return {"id": sid, "question": question(p), "states": states, "as_of": p.end}


def answer_fn(p: ParamsV2, sink: dict | None = None):
    def make(records, gate, route_) -> list[dict]:
        good, spec = answers_v2.BUILDERS[p.subtype](records, gate, p, p.lang)
        if sink is not None:
            sink["spec"] = spec
        if p.answer_error:
            bad = answers_v2.ANSWER_ERRORS[p.answer_error](good, records, gate, p)
            return [{"text": bad, "bad": True}, {"text": good}]
        return [{"text": good}]

    return make


def run(p: ParamsV2, sid: str = "gen2", fmt: str = FMT) -> dict:
    """Konuşma (varsayılan fmt_v3). `fmt`: aynı senaryonun başka biçimde işlenmesi (ör. bist-ft'nin
    fmt_v2'siyle ayrılmış test ölçümü); karar noktaları ve hedefler biçimden bağımsızdır."""
    sink: dict = {}
    conv = teacher.run(build(p, sid), answer_fn(p, sink), fmt=fmt)
    return {**conv, "_spec": sink.get("spec")}


# --- Alt tür başına temsilî senaryo (test ve örnek konuşma) ----------------------------------------
EXAMPLES = {
    "weekday_effect": ParamsV2(
        "weekday_effect", ticker="AKBNK", day=4, span="two", split="2025-07-01"
    ),
    "weekday_effect_all": ParamsV2("weekday_effect_all", ticker="TCELL", span="none", lang="en"),
    "week_sequence": ParamsV2("week_sequence", ticker="PGSUS", signs="UUDDD", span="one"),
    "streak_down": ParamsV2("streak_down", ticker="SASA", n=2, m=1, span="none", lang="en"),
    "streak_up": ParamsV2("streak_up", ticker="KCHOL", n=3, m=2, span="one"),
    "large_move": ParamsV2(
        "large_move", ticker="PETKM", threshold=4, horizons=(1, 5), span="none", lang="en"
    ),
    "event": ParamsV2("event", ticker="ENKAI", event_type="rsi_trough", horizons=(3, 10)),
    "event_cond": ParamsV2(
        "event_cond",
        ticker="TTKOM",
        event_type="bb_lower_touch",
        conditions=("high_volume",),
        horizons=(5,),
        lang="en",
    ),
    "backtest_event": ParamsV2(
        "backtest_event", ticker="AKSEN", event_type="bb_lower_touch", hold=5
    ),
    "sector": ParamsV2("sector", group="BANKA", window=40, horizons=(5, 10), lang="en"),
    "fundamental": ParamsV2(
        "fundamental", ticker="TCELL", improvement="net_debt_to_ebitda", horizons=(5,)
    ),
    "macro": ParamsV2("macro", ticker="ENJSA", fx="eurtry", lang="en"),
    "macro_advice": ParamsV2("macro_advice", ticker="PGSUS", fx="usdtry", span="none"),
    "general": ParamsV2(
        "general", ticker="AKBNK", indicators=("rsi", "macd", "bollinger"), span="none", lang="en"
    ),
    "comparison": ParamsV2("comparison", ticker="TCELL", ticker2="TTKOM", window=20, span="none"),
    "nearest_valuation": ParamsV2("nearest_valuation", ticker="KCHOL", span="none", lang="en"),
    "nearest_ma_cross": ParamsV2("nearest_ma_cross", ticker="TRALT", span="none"),
    "nearest_rate": ParamsV2("nearest_rate", ticker="AKBNK", span="none", lang="en"),
    "nearest_inflation": ParamsV2("nearest_inflation", ticker="SASA", span="none"),
    "out_of_scope": ParamsV2("out_of_scope", ticker="TCELL", span="none"),
}

__all__ = ["EXAMPLES", "ParamsV2", "SUBTYPES", "build", "question", "question_problems", "replace",
           "run"]  # fmt: skip


# --- Örnekleyici (alt tür başına parametre; veri üretimi ve sağlamlık denetimi) ---------------------
SAMPLE_SPLIT = {"2025-06-30": "2025-01-01", "2025-12-31": "2025-07-01", "2026-03-31": "2025-10-01",
                "2025-09-30": "2025-04-01", "2026-06-30": "2026-01-01"}  # fmt: skip
SIGNS = ("UUDDD", "DDUUU", "UDAAA", "DUAAA", "UUUDD", "DAAAU", "UAAAD", "DDDUU")
EVENT_TYPES = ("bb_lower_touch", "bb_upper_touch", "bb_middle_test", "rsi_trough", "rsi_peak",
               "supertrend_flip_up", "supertrend_flip_down", "kama_cross_up", "kama_cross_down",
               "cloud_breakout_up", "cloud_breakout_down")  # fmt: skip
# Olay–koşul uyumu: aynı göstergeyi hem olay hem koşul yapmayan koşullar.
CONDITIONS = ("high_volume", "rsi_low", "supertrend_down", "supertrend_up", "below_cloud",
              "above_cloud", "macd_hist_rising", "macd_hist_falling")  # fmt: skip
CONFLICTS = {"rsi_trough": {"rsi_low"}, "rsi_peak": {"rsi_low"},
             "supertrend_flip_up": {"supertrend_down", "supertrend_up"},
             "supertrend_flip_down": {"supertrend_down", "supertrend_up"},
             "cloud_breakout_up": {"below_cloud", "above_cloud"},
             "cloud_breakout_down": {"below_cloud", "above_cloud"}}  # fmt: skip
BULLISH_EVENTS = ("bb_lower_touch", "rsi_trough", "supertrend_flip_up", "kama_cross_up",
                  "cloud_breakout_up")  # fmt: skip
NO_EBITDA_TICKERS = ("AKBNK", "TURSG", "GARAN", "ISCTR", "YKBNK")
INDICATORS = ("rsi", "macd", "bollinger", "sma", "ema", "atr", "kama", "supertrend", "ichimoku")


def _subset(rng, values, k_min=1, k_max=2) -> tuple:
    k = rng.randint(k_min, min(k_max, len(values)))
    return tuple(sorted(rng.sample(list(values), k)))


def sample(subtype: str, split, rng, lang: str = "tr") -> ParamsV2:
    """Bölümün hisse/grup/tarihlerinden alt tür parametreleri (tohumlu `random.Random`)."""
    end = rng.choice(split.dates)
    base = {"end": end, "lang": lang, "variant": rng.randrange(8)}
    ticker = rng.choice(split.tickers)
    start = "2024-01-01" if rng.random() < 0.8 else "2024-07-01"
    if subtype in SPLIT_SUBTYPES:
        # Örneklem dışı cümlesi ({oos}) yalnız gün etkisi ve hafta dizisi kalıplarında var.
        two = subtype in ("weekday_effect", "weekday_effect_all", "week_sequence")
        span = rng.choice(("two", "one", "none") if two else ("one", "none"))
        common = {**base, "ticker": ticker, "span": span, "start": start,
                  "split": SAMPLE_SPLIT[end] if span == "two" else None,
                  "oos_template": rng.randrange(2)}  # fmt: skip
        extra = {
            "weekday_effect": lambda: {"day": rng.randrange(5)},
            "weekday_effect_all": dict,
            "week_sequence": lambda: {"signs": rng.choice(SIGNS)},
            "streak_down": lambda: {"n": rng.randint(2, 4), "m": rng.randint(1, 3)},
            "streak_up": lambda: {"n": rng.randint(2, 4), "m": rng.randint(1, 3)},
            "large_move": lambda: {
                "threshold": rng.randint(3, 6),
                "horizons": _subset(rng, (1, 3, 5, 10)),
            },
        }[subtype]()
        return ParamsV2(subtype, **common, **extra)
    span = "full" if rng.random() < 0.6 else "none"
    if subtype in ("event", "event_cond", "backtest_event"):
        # Strateji alım yapar: yalnız yükseliş yönlü olaylar (düşüş olayından sonra alım anlamsız).
        event = rng.choice(BULLISH_EVENTS if subtype == "backtest_event" else EVENT_TYPES)
        out = {**base, "ticker": ticker, "span": span, "start": start, "event_type": event}
        if subtype == "backtest_event":
            return ParamsV2(subtype, **out, hold=rng.choice((5, 10, 15)))
        out["horizons"] = _subset(rng, (1, 3, 5, 10), 1, 3)
        if subtype == "event_cond":
            allowed = [c for c in CONDITIONS if c not in CONFLICTS.get(event, set())]
            out["conditions"] = _subset(rng, allowed, 1, 2)
            if {"macd_hist_rising", "macd_hist_falling"} <= set(out["conditions"]):
                out["conditions"] = ("macd_hist_rising",)
            if {"supertrend_down", "supertrend_up"} <= set(out["conditions"]) or {
                "below_cloud",
                "above_cloud",
            } <= set(out["conditions"]):
                out["conditions"] = out["conditions"][:1]
        return ParamsV2(subtype, **out)
    if subtype == "sector":
        return ParamsV2(subtype, **base, group=rng.choice(split.sector_groups),
                        window=rng.choice((10, 20, 40, 60)), span="none",
                        horizons=_subset(rng, (5, 10, 20)))  # fmt: skip
    if subtype == "fundamental":
        measures = (("net_income_growth",) if ticker in NO_EBITDA_TICKERS else
                    tuple(MEASURES))  # fmt: skip
        return ParamsV2(
            subtype,
            **base,
            ticker=ticker,
            span=span,
            start=start,
            improvement=rng.choice(measures),
            horizons=_subset(rng, (1, 5, 20)),
        )
    if subtype in ("macro", "macro_advice"):
        return ParamsV2(subtype, **base, ticker=ticker, span="none" if subtype == "macro_advice"
                        else span, start=start, fx=rng.choice(("usdtry", "eurtry")))  # fmt: skip
    if subtype == "general":
        return ParamsV2(
            subtype, **base, ticker=ticker, span="none", indicators=_subset(rng, INDICATORS, 2, 3)
        )
    if subtype == "comparison":
        a, b = rng.sample(list(split.tickers), 2)
        return ParamsV2(
            subtype, **base, ticker=a, ticker2=b, span="none", window=rng.choice((10, 20, 40, 60))
        )
    return ParamsV2(subtype, **base, ticker=ticker, span="none")


MEASURES = ("ebitda_margin", "net_debt_to_ebitda", "revenue_growth", "net_income_growth")
