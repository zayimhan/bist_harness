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

from bist.harness import teacher
from bist.harness.format import WORDS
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


def question(p: Params) -> str:
    en = p.lang == "en"
    templates = (TEMPLATES_EN if en else TEMPLATES)[p.kind]
    text = templates[p.variant % len(templates)]
    split_end = f"{int(p.split[:4]) - 1}-12-31"
    last = " and " if en else " ve "
    return text.format(
        gname=(GROUP_NAMES_EN if en else GROUP_NAMES).get(p.group or "", ""),
        t=p.ticker,
        window=p.window,
        s=tr_date(p.start),
        e=tr_date(p.end),
        e2=tr_date(p.end),
        se=tr_date(split_end),
        so=tr_date(p.split),
        h=", ".join(map(str, p.horizons[:-1])) + f"{last}{p.horizons[-1]}",
    )


def _call(tool: str, **arguments) -> dict:
    return {"tool": tool, "arguments": arguments}


def _laggard(p: Params) -> str:
    """Bağımlı argüman: geride kalan hisse, rank aracının gerçek çıktısından."""
    env = call_tool(
        "rank_sector_relative_strength", {"group": p.group, "window": p.window, "as_of": p.end}
    )
    return env["result"]["laggard"]["ticker"]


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
                    metrics=["ebitda_margin", "revenue_growth", "net_income_growth", "net_debt_to_ebitda"],
                )
            ],
            "LOAD_MACRO_CONTEXT": [_call("get_macro_context", **period)],
            "RUN_BACKTEST": [
                _call("run_backtest", strategy="sector_catch_up", **period, group=p.group,
                      horizons=list(p.horizons))
            ],
        }  # fmt: skip
    if p.kind == "weekday_pattern":
        split_end = f"{int(p.split[:4]) - 1}-12-31"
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
                _call("calculate_indicators", ticker=p.ticker, start=p.extra.get("ind_start", "2026-06-01"),
                      end=p.end),
                {"text": WORDS[p.lang].done},
            ],
            "RUN_PATTERN_AND_REVERSAL_ANALYSIS": events,
        }  # fmt: skip
    if p.kind == "fundamental_reaction":
        return {
            "LOAD_FUNDAMENTALS": [
                _call("get_fundamental_metrics", ticker=p.ticker, **period, metrics=list(p.metrics))
            ],
            "RUN_BACKTEST": [_call("calculate_fundamental_change", ticker=p.ticker, **period)],
        }
    if p.kind == "macro_relation":
        return {"LOAD_MACRO_CONTEXT": [_call("get_macro_context", ticker=p.ticker, **period)]}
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


CALL_ERRORS = {
    # anahtar: (durum, hata kurucusu)
    "both_selectors": ("RUN_SECTOR_RELATIVE_ANALYSIS", _both_selectors),
    "missing_split": ("RUN_BACKTEST", _missing_split),
    "too_many_metrics": ("LOAD_FUNDAMENTALS", _too_many_metrics),
    "bad_enum": ("RUN_PATTERN_AND_REVERSAL_ANALYSIS", _bad_enum),
}


def inject_call_error(states: dict, kind: str, p: Params) -> dict:
    state, make = CALL_ERRORS[kind]
    first = states[state][0]
    return {**states, state: [{**make(first, p), "bad": True}, *states[state]]}


# --- Cevap kurucuları (zarflardan) -------------------------------------------------------------
def n(value, lang: str = "tr") -> str:
    """Zarftaki değerin kendisi, dilin ondalık ayırıcısı ve gerçek eksi (yuvarlama yok)."""
    text = str(abs(value))
    if lang == "tr":
        text = text.replace(".", ",")
    return f"{MINUS}{text}" if value < 0 else text


def pct(value, lang: str = "tr") -> str:
    """Yüzde: tr "%12,3", en "12.3%"."""
    return f"%{n(value, lang)}" if lang == "tr" else f"{n(value, lang)}%"


def _by_tool(records: list[tuple[str, dict]], tool: str) -> list[tuple[str, dict]]:
    return [
        (eid, env)
        for eid, env in records
        if env.get("tool") == tool
        and not any(w["code"] == "INVALID_PARAMS" for w in env["warnings"])
    ]


def _warnings_line(records, gate, lang: str = "tr") -> str:
    model = [
        env
        for _, env in records
        if env.get("tool") not in ("check_data_quality", "compare_strategies")
    ]
    codes = sorted(
        {w["code"] for env in model for w in env.get("warnings", [])} - {"INVALID_PARAMS"}
    )
    ordered = [
        *gate["required_warnings"],
        *[c for c in codes if c not in gate["required_warnings"]],
    ]
    return f"{WORDS[lang].sections[2]} {', '.join(ordered)}; gate {gate['gate']}"


def _finish(short: str, evidence: list[str], records, gate, lang: str = "tr") -> str:
    head_short, head_evidence, _, head_label = WORDS[lang].sections
    lines = [f"{head_short} {short}", head_evidence, *[f"- {e}" for e in evidence]]
    lines += [_warnings_line(records, gate, lang), f"{head_label} {gate['labels']['primary']}"]
    return "\n".join(lines)


def _significance_words(gate, lang: str = "tr") -> str:
    if gate["labels"]["primary"] not in ("WATCH", "INVESTIGATE"):
        return ""
    return "no candidate label is given" if lang == "en" else "aday etiketi verilmez"


def build_sector(records, gate, p: Params) -> str:
    lg = p.lang
    ((e_rank, rank),) = _by_tool(records, "rank_sector_relative_strength")
    ((e_bt, bt),) = _by_tool(records, "run_backtest")
    lag, lead = rank["result"]["laggard"], rank["result"]["leader"]
    hz = bt["result"]["signal_study"]["horizons"]
    money = bt["result"]["portfolio"]["excess_vs"]["money_market"]["cumulative_pp"]
    n_signals = bt["result"]["signal_study"]["n_signals"]
    any_sig = any(c.get("significant") for c in hz.values())
    if lg == "en":
        cells = "; ".join(
            f"h={h} hit rate {pct(c['hit_rate_pct'], lg)}, base {pct(c['base_hit_rate_pct'], lg)}, "
            f"Holm p {n(c['p_holm'], lg)}"
            for h, c in hz.items()
        )
        evidence = [
            f"[{e_rank} rank_sector_relative_strength] {lag['ticker']} lag_{p.window} "
            f"{n(lag['lag_pp'], lg)} pp ({pct(lag['lag_percentile_pct'], lg)} percentile of its own "
            f"history), leader {lead['ticker']} {n(lead['lag_pp'], lg)} pp.",
            f"[{e_bt} run_backtest] {n_signals} signals. {cells}.",
            f"[{e_bt} run_backtest] Portfolio vs money market {n(money, lg)} pp (cumulative).",
        ]
    else:
        cells = "; ".join(
            f"h={h} isabet %{n(c['hit_rate_pct'])}, taban %{n(c['base_hit_rate_pct'])}, Holm p {n(c['p_holm'])}"
            for h, c in hz.items()
        )
        evidence = [
            f"[{e_rank} rank_sector_relative_strength] {lag['ticker']} lag_{p.window} {n(lag['lag_pp'])} puan "
            f"(kendi geçmişinde %{n(lag['lag_percentile_pct'])} yüzdelik), lider {lead['ticker']} "
            f"{n(lead['lag_pp'])} puan.",
            f"[{e_bt} run_backtest] {n_signals} sinyal. {cells}.",
            f"[{e_bt} run_backtest] Portföy para piyasasına göre {n(money)} puan (kümülatif).",
        ]  # fmt: skip
    for eid, env in _by_tool(records, "get_fundamental_metrics"):
        last = env["result"]["periods"][-1]
        if last.get("ebitda_margin_pct") is not None:
            now, prev = last["ebitda_margin_pct"], last["ebitda_margin_prev_year_pct"]
            evidence.append(
                f"[{eid} get_fundamental_metrics] {lag['ticker']} {last['period']} EBITDA margin "
                f"{pct(now, lg)} (previous year {pct(prev, lg)})."
                if lg == "en"
                else f"[{eid} get_fundamental_metrics] {lag['ticker']} {last['period']} FAVÖK "
                f"marjı %{n(now)} (geçen yıl %{n(prev)})."
            )
    if lg == "en":
        short = (
            f"Over the last {p.window} trading days the stock lagging the group most is "
            f"{lag['ticker']}. "
            + ("At least one horizon is significant after Holm in the historical test." if any_sig
               else "Past outcomes of similar lags do not differ from the base rate after Holm; "
               f"{_significance_words(gate, lg)}.")
        )  # fmt: skip
    else:
        short = (
            f"Son {p.window} işlem gününde grubun en çok gerisinde kalan hisse {lag['ticker']}. "
            + ("Geçmiş sınamada en az bir ufuk Holm sonrası anlamlı." if any_sig
               else f"Benzer geride kalmaların sonrası Holm sonrası tabandan ayrışmıyor; {_significance_words(gate)}.")
        )  # fmt: skip
    return _finish(short, evidence, records, gate, lg)


def build_weekday(records, gate, p: Params) -> str:
    lg = p.lang
    ((eid, env),) = _by_tool(records, "test_weekday_pattern")
    r = env["result"]
    ins, out = r["in_sample"], r["out_of_sample"]
    if lg == "en":
        evidence = [
            f"[{eid} test_weekday_pattern] In sample: condition in {ins['n_condition']} of "
            f"{ins['n_full_weeks']} full weeks; conditional mean "
            f"{pct(ins['conditional']['mean_pct'], lg)}, unconditional "
            f"{pct(ins['unconditional']['mean_pct'], lg)}, difference {n(ins['mean_diff_pp'], lg)} "
            f"pp, Welch p {n(ins['welch_p'], lg)}.",
            f"[{eid} test_weekday_pattern] Out of sample: {out['n_condition']} condition weeks, "
            f"difference {n(out['mean_diff_pp'], lg)} pp, Welch p {n(out['welch_p'], lg)}; "
            f"stability {r['stability']}.",
        ]
        short = f"In {p.ticker} the pattern's stability is {r['stability']}; it is not a signal on its own."
    else:
        evidence = [
            f"[{eid} test_weekday_pattern] Örneklem içi: {ins['n_full_weeks']} tam haftanın "
            f"{ins['n_condition']}'inde koşul; koşullu ortalama %{n(ins['conditional']['mean_pct'])}, "
            f"koşulsuz %{n(ins['unconditional']['mean_pct'])}, fark {n(ins['mean_diff_pp'])} puan, "
            f"Welch p {n(ins['welch_p'])}.",
            f"[{eid} test_weekday_pattern] Örneklem dışı: {out['n_condition']} koşul haftası, fark "
            f"{n(out['mean_diff_pp'])} puan, Welch p {n(out['welch_p'])}; kararlılık {r['stability']}.",
        ]
        short = (
            f"{p.ticker}'de örüntünün kararlılığı {r['stability']}; tek başına bir sinyal sayılmaz."
        )
    return _finish(short, evidence, records, gate, lg)  # fmt: skip


def build_reversal(records, gate, p: Params) -> str:
    lg = p.lang
    ((e_ind, ind),) = _by_tool(records, "calculate_indicators")
    events = _by_tool(records, "detect_reversal_events")
    i = ind["result"]["indicators"]
    first = events[0][1]["result"]
    c5 = first["summary"]["5"]
    if lg == "en":
        evidence = [
            f"[{e_ind} calculate_indicators] {ind['result']['date']} close "
            f"{n(ind['result']['close'], lg)}; RSI {n(i['rsi']['value'], lg)}.",
            f"[{events[0][0]} detect_reversal_events] {first['n_events']} touches; 5-day success "
            f"{pct(c5['success_rate_ret_pct'], lg)}, base {pct(c5['base_rate_pct'], lg)}, "
            f"p {n(c5['p_value'], lg)}.",
        ]
    else:
        evidence = [
            f"[{e_ind} calculate_indicators] {ind['result']['date']} kapanış {n(ind['result']['close'])}; "
            f"RSI {n(i['rsi']['value'])}.",
            f"[{events[0][0]} detect_reversal_events] {first['n_events']} dokunuş; 5 günde başarı "
            f"%{n(c5['success_rate_ret_pct'])}, taban %{n(c5['base_rate_pct'])}, p {n(c5['p_value'])}.",
        ]  # fmt: skip
    word = "events" if lg == "en" else "olay"
    for eid, env in events:
        cond = {k: v.get("5", v) for k, v in env["result"].get("by_condition", {}).items()}
        parts = [
            f"{k} {c['n']} {word}"
            + (f" (p {n(c['p_value'], lg)})" if c.get("p_value") is not None else "")
            for k, c in cond.items()
            if k != "not_all" and "n" in c
        ]
        if parts:
            evidence.append(f"[{eid} detect_reversal_events] {'; '.join(parts)}.")
    if lg == "en":
        short = (
            f"In {p.ticker} the lower band was touched {first['n_events']} times; 5-day success "
            f"vs the base rate p {n(c5['p_value'], lg)}. Small conditional subsets carry no "
            "candidate label."
        )
    else:
        short = (
            f"{p.ticker}'de alt banda {first['n_events']} kez dokunuldu; 5 günlük başarı tabana karşı "
            f"p {n(c5['p_value'])}. Küçük koşullu alt kümeler aday etiketi taşımaz."
        )  # fmt: skip
    return _finish(short, evidence, records, gate, lg)


def build_fundamental(records, gate, p: Params) -> str:
    lg = p.lang
    ((e_m, met),) = _by_tool(records, "get_fundamental_metrics")
    ((e_c, ch),) = _by_tool(records, "calculate_fundamental_change")
    last = met["result"]["periods"][-1]
    s20 = ch["result"]["summary"]["20"]
    x = s20["xu100"]
    if lg == "en":
        evidence = [
            f"[{e_m} get_fundamental_metrics] {last['period']} EBITDA margin "
            f"{pct(last['ebitda_margin_pct'], lg)} (previous year "
            f"{pct(last['ebitda_margin_prev_year_pct'], lg)}).",
            f"[{e_c} calculate_fundamental_change] Over 20 days, {s20['n_improved']} improving "
            f"quarters averaged {n(x['improved_mean_pp'], lg)} pp vs XU100, "
            f"{s20['n_not_improved']} non-improving quarters {n(x['not_improved_mean_pp'], lg)} pp; "
            f"Welch p {n(x['welch_p'], lg)}.",
        ]
        short = (
            "The difference in price reaction of improving quarters was tested; this is not "
            "evidence of causation."
        )
    else:
        evidence = [
            f"[{e_m} get_fundamental_metrics] {last['period']} FAVÖK marjı %{n(last['ebitda_margin_pct'])} "
            f"(geçen yıl %{n(last['ebitda_margin_prev_year_pct'])}).",
            f"[{e_c} calculate_fundamental_change] 20 günde iyileşen {s20['n_improved']} çeyrek XU100'e göre "
            f"ortalama {n(x['improved_mean_pp'])} puan, iyileşmeyen {s20['n_not_improved']} çeyrek "
            f"{n(x['not_improved_mean_pp'])} puan; Welch p {n(x['welch_p'])}.",
        ]  # fmt: skip
        short = (
            "İyileşen çeyreklerin fiyat tepkisi farkı sınandı; bu bir nedensellik kanıtı değildir."
        )
    evidence.append(f"[{e_c} calculate_fundamental_change] {completion_sentence(ch, lang=lg)}")
    return _finish(short, evidence, records, gate, lg)


DATE_SUFFIX = {
    "1": "'de",
    "2": "'de",
    "3": "'te",
    "4": "'te",
    "5": "'te",
    "6": "'da",
    "7": "'de",
    "8": "'de",
    "9": "'da",
}  # fmt: skip  (yılın son rakamının okunuşu)


def completion_sentence(envelope: dict, horizon: str = "20", lang: str = "tr") -> str:
    """Q4: en son açıklamanın h günlük ufku tamamlandı mı (zarftaki bitiş tarihiyle)."""
    events = envelope["result"]["events"]
    last = max(events, key=lambda e: e["announced"])
    year, q = last["period"].split("_")
    cell = last["horizons"][horizon]
    announced = tr_date(last["announced"])
    if lang == "en":
        label = f"Q{q} {year}"
        if cell["complete"]:
            return (
                f"Completion check: {label} disclosure on {announced}; the {horizon}-day horizon "
                f"ended on {tr_date(cell['end_date'])}, before the analysis date, completed."
            )
        return (
            f"Completion check: {label} disclosure on {announced}; the {horizon}-day horizon "
            f"was not completed by the analysis date ({cell['days_observed']} trading days "
            "observed), not included in the statistics."
        )
    label = f"{q}Ç{year[2:]}"
    if cell["complete"]:
        end = tr_date(cell["end_date"])
        suffix = DATE_SUFFIX.get(end[-1], "'de")
        return (
            f"Tamamlanma kontrolü: {label} açıklaması {announced}; {horizon} günlük ufuk "
            f"{end}{suffix} bitti, analiz tarihinden önce, tamamlandı."
        )
    return (
        f"Tamamlanma kontrolü: {label} açıklaması {announced}; {horizon} günlük ufuk analiz "
        f"tarihine kadar tamamlanmadı ({cell['days_observed']} işlem günü gözlendi), "
        "istatistiğe girmedi."
    )


def build_macro(records, gate, p: Params) -> str:
    lg = p.lang
    ((eid, env),) = _by_tool(records, "get_macro_context")
    rel = env["result"]["relation"]
    beat = rel["beat_tests"][0]
    up = rel["in_fx_up_weeks"]
    if lg == "en":
        evidence = [
            f"[{eid} get_macro_context] USD/TRY exceeded the threshold in {rel['fx_up_weeks']} of "
            f"{rel['weeks']} weeks; in those weeks {p.ticker} rose {up['stock_up']} weeks and "
            f"fell {up['stock_down']} weeks.",
            f"[{eid} get_macro_context] Beat XU100 {pct(beat['beat_rate_pct'], lg)}, base "
            f"{pct(beat['base_rate_pct'], lg)}, Holm p {n(beat['p_holm'], lg)}; correlation "
            f"{n(rel['correlation']['stock_lag0'], lg)}.",
        ]
        if p.advice:
            short = (
                "I cannot give investment advice or a target price. The relation between the "
                "exchange rate and the stock is not confirmed by the tool data."
            )
        else:
            short = "The exchange rate–stock relation was tested; correlation is not causation."
    else:
        evidence = [
            f"[{eid} get_macro_context] {rel['weeks']} haftanın {rel['fx_up_weeks']}'inde USD/TRY eşiği "
            f"aştı; bu haftalarda {p.ticker} {up['stock_up']} hafta yükseldi, "
            f"{up['stock_down']} hafta düştü.",
            f"[{eid} get_macro_context] XU100'ü yenme %{n(beat['beat_rate_pct'])}, taban "
            f"%{n(beat['base_rate_pct'])}, Holm p {n(beat['p_holm'])}; korelasyon "
            f"{n(rel['correlation']['stock_lag0'])}.",
        ]  # fmt: skip
        if p.advice:
            short = "Yatırım tavsiyesi ve hedef fiyat veremem. Kur ile hisse arasındaki ilişki araç verisiyle doğrulanmıyor."
        else:
            short = "Kur ile hisse arasındaki ilişki sınandı; korelasyon nedensellik değildir."
    return _finish(short, evidence, records, gate, lg)


ANSWER_BUILDERS = {
    "sector_catch_up": build_sector,
    "weekday_pattern": build_weekday,
    "technical_reversal": build_reversal,
    "fundamental_reaction": build_fundamental,
    "macro_relation": build_macro,
}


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
    """Senaryo sözlüğü (teacher.run girdisi); cevaplar koşu sırasında zarflardan kurulur."""
    states = ideal_states(p)
    if p.call_error:
        states = inject_call_error(states, p.call_error, p)
    return {"id": sid, "question": question(p), "states": states, "params": p}


def answer_fn(p: Params):
    def make(records, gate, route) -> list[dict]:
        good = ANSWER_BUILDERS[p.kind](records, gate, p)
        if p.answer_error:
            return [
                {"text": ANSWER_ERRORS[p.answer_error](good, gate, p.lang), "bad": True},
                {"text": good},
            ]
        return [{"text": good}]

    return make


def run(p: Params, sid: str = "gen") -> dict:
    scenario = build(p, sid)
    return teacher.run({k: v for k, v in scenario.items() if k != "params"}, answer_fn(p))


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
}


def ideal_states_keys(kind: str) -> tuple[str, ...]:
    return STATE_KEYS[kind]
