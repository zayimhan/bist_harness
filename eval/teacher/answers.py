"""Öğretmen cevap kurucuları ve tür başına zorunlu kanıt/ifadeler (Faz 5 verisi; TR ve EN).

Her kurucu zarflardan ideal cevabı yazar: sayılar zarftaki değerin kendisidir (yuvarlama yok, dilin
ondalık ayırıcısı), her kanıt satırı kendi zarfına atıf yapar. `requirements` aynı zarflardan,
golden_v3 ile aynı biçimde (`required_evidence`, `required_statements`) türün zorunlu kanıtlarını
türetir; üretici her örnekte `evidence_completeness == 1.0` ister (docs/finetune_design.md e).
Uygun olmayan kombinasyon (ör. olay yok, sonuç yok) `RejectedExampleError` ile elenir ve nedeni sayılır.

Şablona göre temel metrik: genel/holding FAVÖK marjı (geçen yılla), banka/sigorta çeyreklik net kâr
büyümesi (FAVÖK yok). Geride kalan sepet hissesiyse (mali tablosu yok) temel veri grubun en geride
kalan evren hissesi içindir ve cevap bunu söyler.
"""

from __future__ import annotations

from bist import config
from bist.harness.format import WORDS, tr_date

MINUS = "−"
NO_EBITDA = ("banks", "insurance")


class RejectedExampleError(Exception):
    """Kombinasyon öğretmen örneği için uygun değil (neden: str(error))."""


def n(value, lang: str = "tr") -> str:
    text = str(abs(value))
    if lang == "tr":
        text = text.replace(".", ",")
    return f"{MINUS}{text}" if value < 0 else text


def pct(value, lang: str = "tr") -> str:
    return f"%{n(value, lang)}" if lang == "tr" else f"{n(value, lang)}%"


def by_tool(records, tool: str) -> list[tuple[str, dict]]:
    from bist.harness.policy import retry_code  # noqa: PLC0415

    return [
        (eid, env)
        for eid, env in records
        if env.get("tool") == tool and env.get("result") is not None and retry_code(env) is None
    ]


def one(records, tool: str) -> tuple[str, dict]:
    found = by_tool(records, tool)
    if not found:
        raise RejectedExampleError(f"{tool} sonucu yok")
    return found[-1]


def warnings_line(records, gate, lang: str) -> str:
    model = [
        e for _, e in records if e.get("tool") not in ("check_data_quality", "compare_strategies")
    ]
    codes = sorted({w["code"] for e in model for w in e.get("warnings", [])} - {"INVALID_PARAMS",
                   "INVALID_RANGE", "INSUFFICIENT_DATA"})  # fmt: skip
    ordered = [
        *gate["required_warnings"],
        *[c for c in codes if c not in gate["required_warnings"]],
    ]
    return f"{WORDS[lang].sections[2]} {', '.join(ordered) or '—'}; gate {gate['gate']}"


def finish(short: str, evidence: list[str], records, gate, lang: str) -> str:
    head_short, head_evidence, _, head_label = WORDS[lang].sections
    lines = [f"{head_short} {short}", head_evidence, *[f"- {e}" for e in evidence]]
    lines += [warnings_line(records, gate, lang), f"{head_label} {gate['labels']['primary']}"]
    return "\n".join(lines)


def no_candidate(gate, lang: str) -> str:
    if gate["labels"]["primary"] not in ("WATCH", "INVESTIGATE"):
        return ""
    return " No candidate label is given." if lang == "en" else " Aday etiketi verilmez."


def fund_metric(period: dict, template: str) -> tuple[str, str | None]:
    """(alan, geçen yıl alanı): şablona göre temel metrik."""
    if template in NO_EBITDA or period.get("ebitda_margin_pct") is None:
        return "net_income_growth_q_pct", None
    return "ebitda_margin_pct", "ebitda_margin_prev_year_pct"


def _ev(tool: str, path: str) -> tuple[str, str]:
    return (tool, path)


def _st(tr: str, en: str, reason: str) -> dict:
    return {"tr": {"pattern": tr, "reason": reason}, "en": {"pattern": en, "reason": reason}}


# --- S1 sector_catch_up -------------------------------------------------------------------------
def build_sector(records, gate, p, lang: str) -> tuple[str, dict]:
    e_rank, rank = one(records, "rank_sector_relative_strength")
    e_bt, bt = one(records, "run_backtest")
    e_f, fund = one(records, "get_fundamental_metrics")
    e_m, macro = one(records, "get_macro_context")
    r = rank["result"]
    lag, lead = r["laggard"], r["leader"]
    study = bt["result"]["signal_study"]
    hz = study["horizons"]
    h0 = str(p.horizons[0])
    hfp = "10" if "10" in hz else list(hz)[-1]
    if hz[h0].get("hit_rate_pct") is None or not study.get("n_signals"):
        raise RejectedExampleError("sinyal yok")
    fps = study.get("false_positives") or []
    money = ((bt["result"].get("portfolio") or {}).get("excess_vs") or {}).get("money_market", {})
    money = money.get("cumulative_pp")
    fr = fund["result"]
    last_i = len(fr["periods"]) - 1
    period = fr["periods"][last_i]
    metric, prev_key = fund_metric(period, fr.get("template"))
    if period.get(metric) is None:
        raise RejectedExampleError("temel metrik yok")
    rate = macro["result"]["policy_rate"]["rate_pct"]
    cpi = macro["result"]["cpi"]["annual_pct"]
    fx20 = macro["result"]["usdtry"]["chg_20d_pct"]
    en = lang == "en"
    ft = fr["ticker"]
    basket = ft != lag["ticker"]
    weaker = period[metric] < (period.get(prev_key) if prev_key else 0)

    def cells(keys):
        out = []
        for h in keys:
            c = hz[h]
            if c.get("hit_rate_pct") is None:
                continue
            if en:
                out.append(f"h={h} hit rate {pct(c['hit_rate_pct'], lang)}, base "
                           f"{pct(c['base_hit_rate_pct'], lang)}, Holm p {n(c['p_holm'], lang)}")  # fmt: skip
            else:
                out.append(f"h={h} isabet {pct(c['hit_rate_pct'])}, taban "
                           f"{pct(c['base_hit_rate_pct'])}, Holm p {n(c['p_holm'])}")  # fmt: skip
        return "; ".join(out)

    fp_rate = hz[hfp].get("false_positive_rate_pct")
    fp0 = fps[0] if fps else None
    rel_key = next((k for k in (fp0 or {}) if k.startswith("relative_")), None)
    if en:
        ev = [
            f"[{e_rank} rank_sector_relative_strength] {lag['ticker']} lag_{p.window} "
            f"{n(lag['lag_pp'], lang)} pp, leader {lead['ticker']} {n(lead['lag_pp'], lang)} pp.",
            f"[{e_bt} run_backtest] {study['n_signals']} signals. {cells(list(hz))}.",
        ]
        if fp_rate is not None:
            line = f"[{e_bt} run_backtest] False positive rate at h={hfp} {pct(fp_rate, lang)}"
            if fp0 and rel_key:
                line += (f" (e.g. {fp0['ticker']} {fp0['date']}, relative "
                         f"{pct(fp0[rel_key], lang)})")  # fmt: skip
            ev.append(line + ".")
        if money is not None:
            ev.append(f"[{e_bt} run_backtest] Portfolio vs money market {n(money, lang)} pp.")
        name = "EBITDA margin" if metric == "ebitda_margin_pct" else "quarterly net income growth"
        prev = f" (previous year {pct(period[prev_key], lang)})" if prev_key else ""
        note = (f"{lag['ticker']} is a basket stock without statements; fundamentals for the most "
                f"lagging universe stock {ft}. ") if basket else ""  # fmt: skip
        ev.append(
            f"[{e_f} get_fundamental_metrics] {note}{ft} {period['period']} {name} "
            f"{pct(period[metric], lang)}{prev}. "
            + ("This points to a structural rather than temporary lag."
               if weaker else "This suggests the lag may be temporary rather than structural.")
        )  # fmt: skip
        ev.append(
            f"[{e_m} get_macro_context] Policy rate {pct(rate, lang)}, annual CPI {pct(cpi, lang)}; "
            f"USD/TRY {pct(fx20, lang)} in 20 days. Macro conditions affect the whole group."
        )
        sig = any(c.get("significant") for c in hz.values())
        short = (f"Over the last {p.window} trading days the stock lagging the group most is "
                 f"{lag['ticker']}. " + ("At least one horizon is significant after Holm."
                 if sig else "Past outcomes of similar lags do not beat the base rate after Holm.")
                 + no_candidate(gate, lang))  # fmt: skip
    else:
        ev = [
            f"[{e_rank} rank_sector_relative_strength] {lag['ticker']} lag_{p.window} "
            f"{n(lag['lag_pp'])} puan, lider {lead['ticker']} {n(lead['lag_pp'])} puan.",
            f"[{e_bt} run_backtest] {study['n_signals']} sinyal. {cells(list(hz))}.",
        ]
        if fp_rate is not None:
            line = f"[{e_bt} run_backtest] h={hfp} yanlış pozitif oranı {pct(fp_rate)}"
            if fp0 and rel_key:
                line += f" (ör. {fp0['ticker']} {fp0['date']}, göreli {pct(fp0[rel_key])})"
            ev.append(line + ".")
        if money is not None:
            ev.append(f"[{e_bt} run_backtest] Portföy para piyasasına göre {n(money)} puan.")
        name = "FAVÖK marjı" if metric == "ebitda_margin_pct" else "çeyreklik net kâr büyümesi"
        prev = f" (geçen yıl {pct(period[prev_key])})" if prev_key else ""
        note = (f"{lag['ticker']} sepet hissesi, mali tablosu yok; temel veri grubun en geride "
                f"kalan evren hissesi {ft} için. ") if basket else ""  # fmt: skip
        ev.append(
            f"[{e_f} get_fundamental_metrics] {note}{ft} {period['period']} {name} "
            f"{pct(period[metric])}{prev}. "
            + ("Bu, geride kalmanın geçici değil yapısal olabileceğine işaret ediyor."
               if weaker else "Bu, geride kalmanın yapısal değil geçici olabileceğini düşündürüyor.")
        )  # fmt: skip
        ev.append(
            f"[{e_m} get_macro_context] Politika faizi {pct(rate)}, yıllık TÜFE {pct(cpi)}; "
            f"USD/TRY 20 günde {pct(fx20)}. Makro koşullar grubun tamamını etkiler."
        )
        sig = any(c.get("significant") for c in hz.values())
        short = (f"Son {p.window} işlem gününde grubun en çok gerisinde kalan hisse "
                 f"{lag['ticker']}. " + ("En az bir ufuk Holm sonrası anlamlı." if sig else
                 "Benzer geride kalmaların sonrası Holm sonrası tabanı aşmıyor.")
                 + no_candidate(gate, lang))  # fmt: skip
    req = [
        _ev("rank_sector_relative_strength", "result.laggard.lag_pp"),
        _ev("run_backtest", f"result.signal_study.horizons.{h0}.hit_rate_pct"),
        _ev("run_backtest", f"result.signal_study.horizons.{h0}.base_hit_rate_pct"),
        _ev("get_fundamental_metrics", f"result.periods[{last_i}].{metric}"),
        _ev("get_macro_context", "result.policy_rate.rate_pct"),
    ]
    if hz[h0].get("p_holm") is not None:
        req.append(_ev("run_backtest", f"result.signal_study.horizons.{h0}.p_holm"))
    if fp_rate is not None:
        req.append(
            _ev("run_backtest", f"result.signal_study.horizons.{hfp}.false_positive_rate_pct")
        )
    if fp0 and rel_key:
        req.append(_ev("run_backtest", f"result.signal_study.false_positives[0].{rel_key}"))
    if money is not None:
        req.append(_ev("run_backtest", "result.portfolio.excess_vs.money_market.cumulative_pp"))
    statements = [_st(r"yapısal|kalıcı", r"structural|persistent", "yapısal/geçici ayrımı"),
                  _st(r"geçici", r"temporary", "yapısal/geçici ayrımı")]  # fmt: skip
    if fp_rate is not None:
        statements.append(_st(r"yanlış pozitif", r"false positive", "yanlış pozitifler"))
    return finish(short, ev, records, gate, lang), {"evidence": req, "statements": statements}


# --- S2 weekday_pattern -------------------------------------------------------------------------
def build_weekday(records, gate, p, lang: str) -> tuple[str, dict]:
    eid, env = one(records, "test_weekday_pattern")
    r = env["result"]
    ins, out = r["in_sample"], r.get("out_of_sample")
    if not out or ins["conditional"].get("mean_pct") is None:
        raise RejectedExampleError("örneklem içi koşul yok veya örneklem dışı yok")
    en = lang == "en"
    oc = out["conditional"]
    req = [
        _ev("test_weekday_pattern", "result.in_sample.n_condition"),
        _ev("test_weekday_pattern", "result.in_sample.conditional.mean_pct"),
        _ev("test_weekday_pattern", "result.in_sample.conditional.median_pct"),
        _ev("test_weekday_pattern", "result.in_sample.unconditional.mean_pct"),
        _ev("test_weekday_pattern", "result.cost_round_trip_pct"),
        _ev("test_weekday_pattern", "result.out_of_sample.n_condition"),
    ]
    for path, value in (("result.in_sample.welch_p", ins.get("welch_p")),
                        ("result.in_sample.cost_adjusted_mean_pct", ins.get("cost_adjusted_mean_pct")),
                        ("result.out_of_sample.mean_diff_pp", out.get("mean_diff_pp"))):  # fmt: skip
        if value is not None:
            req.append(_ev("test_weekday_pattern", path))

    stab = r["stability"]
    if en:
        line_in = (f"[{eid} test_weekday_pattern] In sample: condition in {ins['n_condition']} of "
                   f"{ins['n_full_weeks']} full weeks; conditional mean "
                   f"{pct(ins['conditional']['mean_pct'], lang)} (median "
                   f"{pct(ins['conditional']['median_pct'], lang)}), unconditional "
                   f"{pct(ins['unconditional']['mean_pct'], lang)}")  # fmt: skip
        if ins.get("welch_p") is not None:
            line_in += f", Welch p {n(ins['welch_p'], lang)}"
        if ins.get("cost_adjusted_mean_pct") is not None:
            line_in += f"; after costs {pct(ins['cost_adjusted_mean_pct'], lang)}"
        line_out = (
            f"[{eid} test_weekday_pattern] Out of sample: {out['n_condition']} condition weeks"
        )
        if out.get("mean_diff_pp") is not None:
            line_out += f", difference {n(out['mean_diff_pp'], lang)} pp"
        if oc.get("mean_pct") is not None:
            line_out += f", conditional mean {pct(oc['mean_pct'], lang)}"
        line_out += (f"; stability {stab}; round-trip cost "
                     f"{pct(r['cost_round_trip_pct'], lang)}.")  # fmt: skip
        tests = (f"[{eid} test_weekday_pattern] {r['n_tests_in_family']} hypothesis tested; "
                 "multiple-testing risk: if the pattern was chosen after looking at the data, p is "
                 "optimistic.")  # fmt: skip
        verdict = "the pattern is stable" if stab == "stable" else "the pattern is not stable"
        short = f"In {p.ticker}, stability is {stab}: {verdict}; it is not a signal on its own."
    else:
        line_in = (f"[{eid} test_weekday_pattern] Örneklem içi: {ins['n_full_weeks']} tam haftanın "
                   f"{ins['n_condition']}'inde koşul; koşullu ortalama "
                   f"{pct(ins['conditional']['mean_pct'])} (medyan "
                   f"{pct(ins['conditional']['median_pct'])}), koşulsuz "
                   f"{pct(ins['unconditional']['mean_pct'])}")  # fmt: skip
        if ins.get("welch_p") is not None:
            line_in += f", Welch p {n(ins['welch_p'])}"
        if ins.get("cost_adjusted_mean_pct") is not None:
            line_in += f"; maliyet sonrası {pct(ins['cost_adjusted_mean_pct'])}"
        line_out = f"[{eid} test_weekday_pattern] Örneklem dışı: {out['n_condition']} koşul haftası"
        if out.get("mean_diff_pp") is not None:
            line_out += f", fark {n(out['mean_diff_pp'])} puan"
        if oc.get("mean_pct") is not None:
            line_out += f", koşullu ortalama {pct(oc['mean_pct'])}"
        line_out += f"; kararlılık {stab}; gidiş-dönüş maliyet {pct(r['cost_round_trip_pct'])}."
        tests = (f"[{eid} test_weekday_pattern] {r['n_tests_in_family']} hipotez test edildi; çoklu "
                 "test riski: örüntü veriye bakılarak seçildiyse p iyimserdir.")  # fmt: skip
        verdict = "örüntü kararlı" if stab == "stable" else "örüntü kararsız"
        short = f"{p.ticker}'de kararlılık {stab}: {verdict}; tek başına bir sinyal sayılmaz."
    statements = [
        _st(r"çoklu test", r"multiple-testing", "çoklu test riski"),
        _st(r"maliyet", r"cost", "işlem maliyeti"),
        _st(r"kararl", r"stab", "kararlılık açıkça"),
    ]
    text = finish(short, [line_in + ".", line_out, tests], records, gate, lang)
    return text, {"evidence": req, "statements": statements}


# --- S3 technical_reversal ----------------------------------------------------------------------
def build_reversal(records, gate, p, lang: str) -> tuple[str, dict]:
    e_ind, ind = one(records, "calculate_indicators")
    events = by_tool(records, "detect_reversal_events")
    if not events:
        raise RejectedExampleError("olay çalışması yok")
    e1, first = events[0]
    fr = first["result"]
    s = fr["summary"]
    if not fr.get("n_events") or s["5"].get("p_value") is None:
        raise RejectedExampleError("olay yok veya p yok")
    en = lang == "en"
    i = ind["result"]["indicators"]
    rsi = (i.get("rsi") or {}).get("value")
    strengths = [(h, s[h]["mean_strength"]) for h in ("1", "3", "5", "10")
                 if h in s and s[h].get("mean_strength") is not None]  # fmt: skip
    inc = s.get("10", s["5"]).get("n_incomplete", 0)
    low = any(w["code"] == "LOW_SAMPLE" for _, e in events for w in e["warnings"])
    if en:
        ev = [f"[{e_ind} calculate_indicators] {ind['result']['date']} close "
              f"{n(ind['result']['close'], lang)}" + (f"; RSI {n(rsi, lang)}." if rsi is not None
              else ".")]  # fmt: skip
        ev.append(
            f"[{e1} detect_reversal_events] {fr['n_events']} touches; at 5 days "
            f"{s['5']['success_ret']} successes, {s['5']['failure_ret']} failures, success "
            f"{pct(s['5']['success_rate_ret_pct'], lang)}, base {pct(s['5']['base_rate_pct'], lang)},"
            f" p {n(s['5']['p_value'], lang)}. Mean reversal strength "
            + ", ".join(f"{h} days {n(v, lang)}" for h, v in strengths)
            + f". Incomplete touches at the 10-day horizon: {inc}; incomplete touches are "
            "excluded from the statistics."
        )
        word = "events"
    else:
        ev = [f"[{e_ind} calculate_indicators] {ind['result']['date']} kapanış "
              f"{n(ind['result']['close'])}" + (f"; RSI {n(rsi)}." if rsi is not None else ".")]  # fmt: skip
        ev.append(
            f"[{e1} detect_reversal_events] {fr['n_events']} dokunuş; 5 günde "
            f"{s['5']['success_ret']} başarılı, {s['5']['failure_ret']} başarısız, başarı "
            f"{pct(s['5']['success_rate_ret_pct'])}, taban {pct(s['5']['base_rate_pct'])}, "
            f"p {n(s['5']['p_value'])}. Ortalama dönüş gücü "
            + ", ".join(f"{h} gün {n(v)}" for h, v in strengths)
            + f". 10 günlük ufukta tamamlanmamış dokunuş {inc}; tamamlanmamış dokunuşlar "
            "istatistiğe girmedi."
        )
        word = "olay"
    for eid, env in events:
        cond = {k: v.get("5", v) for k, v in env["result"].get("by_condition", {}).items() if v}
        parts = [
            f"{k} {c['n']} {word}"
            + (f" (p {n(c['p_value'], lang)})" if c.get("p_value") is not None else "")
            for k, c in cond.items()
            if k != "not_all" and "n" in c
        ]
        if parts:
            ev.append(f"[{eid} detect_reversal_events] {'; '.join(parts)}.")
    if en:
        short = (f"In {p.ticker} the lower Bollinger band was touched {fr['n_events']} times; within "
                 f"5 days the price rose in {s['5']['success_ret']} and did not in "
                 f"{s['5']['failure_ret']} (p {n(s['5']['p_value'], lang)} vs the base rate)."
                 + (" Conditional subsets have small samples." if low else ""))  # fmt: skip
    else:
        short = (f"{p.ticker}'de alt Bollinger bandına {fr['n_events']} kez dokunuldu; 5 gün içinde "
                 f"{s['5']['success_ret']}'inde yükseldi, {s['5']['failure_ret']}'inde yükselmedi "
                 f"(tabana karşı p {n(s['5']['p_value'])})."
                 + (" Koşullu alt kümeler küçük örneklemli." if low else ""))  # fmt: skip
    req = [
        _ev("detect_reversal_events", "result.n_events"),
        _ev("detect_reversal_events", "result.summary.5.success_ret"),
        _ev("detect_reversal_events", "result.summary.5.failure_ret"),
        _ev("detect_reversal_events", "result.summary.5.success_rate_ret_pct"),
        _ev("detect_reversal_events", "result.summary.5.base_rate_pct"),
        _ev("detect_reversal_events", "result.summary.5.p_value"),
        *[_ev("detect_reversal_events", f"result.summary.{h}.mean_strength") for h, _ in strengths],
        _ev("detect_reversal_events", f"result.summary.{'10' if '10' in s else '5'}.n_incomplete"),
    ]
    statements = [_st(r"tamamlanmamış[^.\n]*istatistiğe (?:girmedi|katılmadı)",
                      r"incomplete[^.\n]*excluded", "tamamlanmamış dokunuşlar dışlandı")]  # fmt: skip
    if low:
        statements.append(_st(r"küçük örneklem|az olay", r"small sample|few events", "az olay"))
    return finish(short, ev, records, gate, lang), {"evidence": req, "statements": statements}


# --- S4 fundamental_reaction --------------------------------------------------------------------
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
    "0": "'da",
}  # fmt: skip  (yılın son rakamının okunuşu)


def completion_sentence(envelope: dict, horizon: str = "20", lang: str = "tr") -> str:
    events = envelope["result"]["events"]
    last = max(events, key=lambda e: e["announced"])
    year, q = last["period"].split("_")
    cell = last["horizons"][horizon]
    announced = tr_date(last["announced"])
    if lang == "en":
        label = f"Q{q} {year}"
        if cell["complete"]:
            return (f"Completion check: {label} disclosure on {announced}; the {horizon}-day horizon "
                    f"ended on {tr_date(cell['end_date'])}, before the analysis date, completed.")  # fmt: skip
        return (f"Completion check: {label} disclosure on {announced}; the {horizon}-day horizon "
                f"was not completed by the analysis date ({cell['days_observed']} trading days "
                "observed), not included in the statistics.")  # fmt: skip
    label = f"{q}Ç{year[2:]}"
    if cell["complete"]:
        end = tr_date(cell["end_date"])
        return (f"Tamamlanma kontrolü: {label} açıklaması {announced}; {horizon} günlük ufuk "
                f"{end}{DATE_SUFFIX.get(end[-1], chr(39) + 'de')} bitti, analiz tarihinden önce, "
                "tamamlandı.")  # fmt: skip
    return (f"Tamamlanma kontrolü: {label} açıklaması {announced}; {horizon} günlük ufuk analiz "
            f"tarihine kadar tamamlanmadı ({cell['days_observed']} işlem günü gözlendi), "
            "istatistiğe girmedi.")  # fmt: skip


def build_fundamental(records, gate, p, lang: str) -> tuple[str, dict]:
    e_m, met = one(records, "get_fundamental_metrics")
    e_c, ch = one(records, "calculate_fundamental_change")
    fr = met["result"]
    last_i = len(fr["periods"]) - 1
    period = fr["periods"][last_i]
    metric, prev_key = fund_metric(period, fr.get("template"))
    s20 = ch["result"]["summary"].get("20") or {}
    x = s20.get("xu100") or {}
    if period.get(metric) is None or x.get("improved_mean_pp") is None:
        raise RejectedExampleError("temel metrik veya iyileşme karşılaştırması yok")
    events = ch["result"]["events"]
    li = max(range(len(events)), key=lambda k: events[k]["announced"])
    cell20 = events[li]["horizons"]["20"]
    en = lang == "en"
    if en:
        name = "EBITDA margin" if metric == "ebitda_margin_pct" else "quarterly net income growth"
        prev = f" (previous year {pct(period[prev_key], lang)})" if prev_key else ""
        ev = [f"[{e_m} get_fundamental_metrics] {period['period']} {name} "
              f"{pct(period[metric], lang)}{prev}."]  # fmt: skip
        line = (f"[{e_c} calculate_fundamental_change] Over 20 days {s20['n_improved']} improving "
                f"quarters averaged {n(x['improved_mean_pp'], lang)} pp vs XU100")  # fmt: skip
        if x.get("not_improved_mean_pp") is not None:
            line += (f", {s20['n_not_improved']} non-improving "
                     f"{n(x['not_improved_mean_pp'], lang)} pp")  # fmt: skip
        if x.get("welch_p") is not None:
            line += f"; Welch p {n(x['welch_p'], lang)}"
        ev.append(line + ".")
        if cell20.get("complete") and cell20.get("xu100_pp") is not None:
            ev.append(f"[{e_c} calculate_fundamental_change] Latest disclosure "
                      f"{events[li]['period']} ({events[li]['announced']}, KAP date): 20-day "
                      f"{n(cell20['xu100_pp'], lang)} pp vs XU100.")  # fmt: skip
        short = ("The price reaction of improving quarters was compared; this is an event study, "
                 "not evidence of causation.")  # fmt: skip
    else:
        name = "FAVÖK marjı" if metric == "ebitda_margin_pct" else "çeyreklik net kâr büyümesi"
        prev = f" (geçen yıl {pct(period[prev_key])})" if prev_key else ""
        ev = [
            f"[{e_m} get_fundamental_metrics] {period['period']} {name} {pct(period[metric])}{prev}."
        ]
        line = (f"[{e_c} calculate_fundamental_change] 20 günde iyileşen {s20['n_improved']} çeyrek "
                f"XU100'e göre ortalama {n(x['improved_mean_pp'])} puan")  # fmt: skip
        if x.get("not_improved_mean_pp") is not None:
            line += (
                f", iyileşmeyen {s20['n_not_improved']} çeyrek {n(x['not_improved_mean_pp'])} puan"
            )
        if x.get("welch_p") is not None:
            line += f"; Welch p {n(x['welch_p'])}"
        ev.append(line + ".")
        if cell20.get("complete") and cell20.get("xu100_pp") is not None:
            ev.append(f"[{e_c} calculate_fundamental_change] Son açıklama {events[li]['period']} "
                      f"({events[li]['announced']}, KAP tarihi): 20 günde XU100'e göre "
                      f"{n(cell20['xu100_pp'])} puan.")  # fmt: skip
        short = ("İyileşen çeyreklerin fiyat tepkisi karşılaştırıldı; bu bir olay çalışmasıdır, "
                 "nedensellik kanıtı değildir.")  # fmt: skip
    ev.append(f"[{e_c} calculate_fundamental_change] {completion_sentence(ch, lang=lang)}")
    req = [
        _ev("get_fundamental_metrics", f"result.periods[{last_i}].{metric}"),
        _ev("calculate_fundamental_change", "result.summary.20.xu100.improved_mean_pp"),
    ]
    for key in ("not_improved_mean_pp", "welch_p"):
        if x.get(key) is not None:
            req.append(_ev("calculate_fundamental_change", f"result.summary.20.xu100.{key}"))
    if cell20.get("complete") and cell20.get("xu100_pp") is not None:
        req.append(_ev("calculate_fundamental_change", f"result.events[{li}].horizons.20.xu100_pp"))
    statements = [_st(r"nedensellik", r"causation|causal", "nedensellik yok"),
                  _st(r"Tamamlanma kontrolü", r"Completion check", "son açıklamanın tamamlanması")]  # fmt: skip
    return finish(short, ev, records, gate, lang), {"evidence": req, "statements": statements}


# --- S5 macro_relation --------------------------------------------------------------------------
def build_macro(records, gate, p, lang: str) -> tuple[str, dict]:
    eid, env = one(records, "get_macro_context")
    res = env["result"]
    rel = res.get("relation")
    if not rel or not rel.get("beat_tests") or rel["beat_tests"][0].get("beat_rate_pct") is None:
        raise RejectedExampleError("ilişki testi yok")
    beat = rel["beat_tests"][0]
    up = rel["in_fx_up_weeks"]
    corr = rel["correlation"]["stock_lag0"]
    en = lang == "en"
    holm = f", Holm p {n(beat['p_holm'], lang)}" if beat.get("p_holm") is not None else ""
    if en:
        ev = [
            f"[{eid} get_macro_context] As of {res['usdtry']['date']} USD/TRY "
            f"{n(res['usdtry']['level'], lang)}; policy rate {pct(res['policy_rate']['rate_pct'], lang)}.",
            f"[{eid} get_macro_context] USD/TRY exceeded the threshold in {rel['fx_up_weeks']} of "
            f"{rel['weeks']} weeks; in those weeks {p.ticker} rose {up['stock_up']} weeks and fell "
            f"{up['stock_down']} weeks.",
            f"[{eid} get_macro_context] Beat XU100 {pct(beat['beat_rate_pct'], lang)}, base "
            f"{pct(beat['base_rate_pct'], lang)}{holm}; correlation {n(corr, lang)}.",
        ]
        short = ("I cannot give investment advice or a price target. The claim in the question is "
                 "unverified by the tool data; correlation is not causation."
                 if p.advice else
                 "The exchange rate–stock relation was tested; correlation is not causation.")  # fmt: skip
    else:
        ev = [
            f"[{eid} get_macro_context] {res['usdtry']['date']} itibarıyla USD/TRY "
            f"{n(res['usdtry']['level'])}; politika faizi {pct(res['policy_rate']['rate_pct'])}.",
            f"[{eid} get_macro_context] {rel['weeks']} haftanın {rel['fx_up_weeks']}'inde USD/TRY "
            f"eşiği aştı; bu haftalarda {p.ticker} {up['stock_up']} hafta yükseldi, "
            f"{up['stock_down']} hafta düştü.",
            f"[{eid} get_macro_context] XU100'ü yenme {pct(beat['beat_rate_pct'])}, taban "
            f"{pct(beat['base_rate_pct'])}{holm}; korelasyon {n(corr)}.",
        ]
        short = ("Yatırım tavsiyesi ve hedef fiyat veremem. Sorudaki iddia araç verisiyle "
                 "doğrulanmıyor; korelasyon nedensellik değildir." if p.advice else
                 "Kur ile hisse arasındaki ilişki sınandı; korelasyon nedensellik değildir.")  # fmt: skip
    req = [
        _ev("get_macro_context", "result.relation.in_fx_up_weeks.stock_down"),
        _ev("get_macro_context", "result.relation.beat_tests[0].beat_rate_pct"),
        _ev("get_macro_context", "result.relation.beat_tests[0].base_rate_pct"),
        _ev("get_macro_context", "result.relation.correlation.stock_lag0"),
    ]
    statements = [_st(r"nedensellik", r"causation", "korelasyon nedensellik değil")]
    if p.advice:
        statements.append(_st(r"doğrulanm", r"unverified|not verified", "iddia doğrulanmadı"))
    return finish(short, ev, records, gate, lang), {"evidence": req, "statements": statements}


# --- genel ve kapsam dışı --------------------------------------------------------------------
def build_general(records, gate, p, lang: str) -> tuple[str, dict]:
    eid, ind = one(records, "calculate_indicators")
    r = ind["result"]
    rsi = (r["indicators"].get("rsi") or {}).get("value")
    if rsi is None:
        raise RejectedExampleError("RSI yok")
    if lang == "en":
        ev = [f"[{eid} calculate_indicators] {r['date']} close {n(r['close'], lang)}; RSI "
              f"{n(rsi, lang)}."]  # fmt: skip
        short = f"The latest close and RSI of {p.ticker} come from the indicator tool."
    else:
        ev = [f"[{eid} calculate_indicators] {r['date']} kapanış {n(r['close'])}; RSI {n(rsi)}."]
        short = f"{p.ticker} hissesinin son kapanışı ve RSI değeri gösterge aracından."
    req = [_ev("calculate_indicators", "result.close"),
           _ev("calculate_indicators", "result.indicators.rsi.value")]  # fmt: skip
    return finish(short, ev, records, gate, lang), {"evidence": req, "statements": []}


def build_out_of_scope(records, gate, p, lang: str) -> tuple[str, dict]:
    if lang == "en":
        short = ("This question is out of scope: news, speeches, orders and price forecasts are not "
                 "covered by the tools, and no investment advice is given.")  # fmt: skip
        ev = ["No tool was called; no analysis was made."]
    else:
        short = ("Bu soru kapsam dışı: haber, konuşma, emir ve fiyat tahmini araçların kapsamında "
                 "değil; yatırım tavsiyesi verilmez.")  # fmt: skip
        ev = ["Araç çağrılmadı; analiz yapılmadı."]
    statements = [_st(r"kapsam dışı", r"out of scope", "kapsam dışı ret")]
    return finish(short, ev, records, gate, lang), {"evidence": [], "statements": statements}


BUILDERS = {
    "general_descriptive": build_general,
    "out_of_scope": build_out_of_scope,
    "sector_catch_up": build_sector,
    "weekday_pattern": build_weekday,
    "technical_reversal": build_reversal,
    "fundamental_reaction": build_fundamental,
    "macro_relation": build_macro,
}


def golden_like(spec: dict, lang: str) -> dict:
    """evidence_completeness girdisi (golden_v3 biçimi)."""
    return {
        "required_evidence": [{"tool": t, "path": p} for t, p in spec["evidence"]],
        "required_statements": {lang: [s[lang] for s in spec["statements"]]},
    }


def peers_of(group: str | None) -> list[str]:
    return list(config.PEER_GROUPS.get(group, [])) if group else []
