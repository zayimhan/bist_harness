"""bist-ft2 öğretmen cevap kurucuları (docs/finetune_v2_design.md §1, §1b; TR ve EN).

v1 (`answers.py`) ilkeleri aynı: sayılar zarftaki değerin kendisi, her kanıt satırı kendi zarfına
atıf yapar, `spec` (zorunlu kanıt yolları + ifadeler) evidence completeness = 1,0 ile denetlenir.
Ek kurallar:
    B1/B5  sorulan her ufuk ve her gösterge cevapta;
    B2     yön sözcüğü sayının işaretinden, p yalnız p alanından, korelasyon adı alandan;
    B3     desteklenmeyen istekte "araçlar X'i sınamıyor" + en yakın analiz + fark;
    B6     olay adları sözlükten (`templates_v2.EVENT_NAMES`);
    B8     en çok 6 kanıt satırı (`finish` denetler), cevap Etiket satırıyla biter.
Karşıt örnekler (`ANSWER_ERRORS`): yanlış p, yön çelişkisi, korelasyon adı (A4 hata türleri) ve v1
hataları; ilk cevap bilinçli hatalı (öğretilmez), [DÜZELT] sonrası doğru cevap öğretilir.
"""

from __future__ import annotations

import re
from types import SimpleNamespace

import answers as v1
import templates_v2 as tv2
from answers import RejectedExampleError, _ev, _st, by_tool, n, one, pct

from bist.harness.format import WORDS

MAX_EVIDENCE = 6  # B8
DAY_KEYS = ("Pzt", "Sal", "Çar", "Per", "Cum")
MEASURE_METRICS = {
    "ebitda_margin": "ebitda_margin",
    "net_debt_to_ebitda": "net_debt_to_ebitda",
    "revenue_growth": "revenue_growth",
    "net_income_growth": "net_income_growth",
}
VALUATION_METRICS = ("net_income_growth", "ebitda_margin", "net_debt_to_ebitda")
GROUP_TR = {
    "PERAKENDE": "Perakende grubunda", "BANKA": "Banka grubunda", "HOLDING": "Holding grubunda",
    "KIMYA_PETROKIMYA": "Kimya-petrokimya grubunda", "OTOMOTIV_DAYANIKLI": "Otomotiv grubunda",
    "HAVAYOLU": "Havayolu grubunda", "DEMIR_CELIK": "Demir-çelik grubunda",
    "TELEKOM": "Telekom grubunda", "ELEKTRIK": "Elektrik grubunda", "SAGLIK": "Sağlık grubunda",
}  # fmt: skip
GROUP_EN = {
    "PERAKENDE": "In the retail group", "BANKA": "In the banking group",
    "HOLDING": "In the holding group", "KIMYA_PETROKIMYA": "In the chemicals group",
    "OTOMOTIV_DAYANIKLI": "In the automotive group", "HAVAYOLU": "In the airline group",
    "DEMIR_CELIK": "In the steel group", "TELEKOM": "In the telecom group",
    "ELEKTRIK": "In the electricity group", "SAGLIK": "In the health group",
}  # fmt: skip


def group_phrase(group: str, lang: str) -> str:
    return (GROUP_EN if lang == "en" else GROUP_TR)[group]


def finish(short: str, evidence: list[str], records, gate, lang: str) -> str:
    if len(evidence) > MAX_EVIDENCE:
        raise RejectedExampleError(f"kanıt satırı {len(evidence)} > {MAX_EVIDENCE} (B8)")
    return v1.finish(short, evidence, records, gate, lang)


EN_PLURAL = {"success": "successes", "failure": "failures", "touch": "touches",
             "cross": "crosses", "hypothesis": "hypotheses", "other": "others"}  # fmt: skip
TR_DIRECTION = {"up": "yukarı", "down": "aşağı"}
TR_SIDE = {"above": "üstünde", "below": "altında", "inside": "içinde"}
# Kararlılık kodu (patterns.stability) TR cevapta sözcükle.
STAB_TR = {"stable": "kararlı", "weakened": "zayıfladı", "reversed": "tersine döndü",
           "not_significant": "anlamlı değil"}  # fmt: skip


def stab_name(stab: str | None, lang: str) -> str | None:
    return stab if lang == "en" else STAB_TR.get(stab, stab)


def plural_en(word: str) -> str:
    head, _, last = word.rpartition(" ")
    return (head + " " if head else "") + EN_PLURAL.get(last, last + "s")


def count(k, word: str, lang: str) -> str:
    """Sayı + ad: EN tekil/çoğul sayıya göre ("1 day", "5 days"); TR sayıdan sonra hep tekil
    ("5 gün"), `word` o dildeki tekil ad."""
    if lang == "en" and str(k) not in ("1", "1.0"):
        word = plural_en(word)
    return f"{k} {word}"


def days_list(keys: list[str], lang: str) -> str:
    """Ufuk listesi: "1 day", "1, 5 days" (EN); "1, 5 gün" (TR)."""
    if lang == "en":
        return f"{', '.join(keys)} {'day' if keys == ['1'] else 'days'}"
    return f"{', '.join(keys)} gün"


def day_names(keys: list[str], lang: str) -> str:
    """Zarftaki gün kodları (Pzt…Cum) cevap dilinde kısaltmayla."""
    return ", ".join(tv2.DAY_SHORT[lang][DAY_KEYS.index(k)] for k in keys)


def p_text(value, lang: str) -> str:
    return n(value, lang)


def pp(value, lang: str) -> str:
    return f"{n(value, lang)} {'pp' if lang == 'en' else 'puan'}"


def stab_words(stab: str | None, lang: str) -> str:
    stable = stab == "stable"
    if lang == "en":
        return "the pattern is stable" if stable else "the pattern is not stable"
    return "örüntü kararlı" if stable else "örüntü kararsız"


STATEMENTS_CALENDAR = [
    _st(r"çoklu test", r"multiple-testing", "çoklu test riski"),
    _st(r"maliyet", r"cost", "işlem maliyeti"),
]


# --- Takvim örüntüleri -----------------------------------------------------------------------------
def _calendar(records):
    eid, env = one(records, "test_weekday_pattern")
    return eid, env, env["result"]


def _oos_day_line(eid, r, key, day, lang):
    out = (r.get("out_of_sample") or {}).get("days", {}).get(key)
    if not out or out.get("mean_pct") is None:
        return None, []
    if lang == "en":
        line = (
            f"[{eid} test_weekday_pattern] Out of sample: {day} mean "
            f"{pct(out['mean_pct'], lang)}, difference {pp(out['diff_vs_others_pp'], lang)}."
        )
    else:
        line = (
            f"[{eid} test_weekday_pattern] Örneklem dışı: {day} ortalama "
            f"{pct(out['mean_pct'])}, fark {pp(out['diff_vs_others_pp'], lang)}."
        )
    return line, [_ev("test_weekday_pattern", f"result.out_of_sample.days.{key}.mean_pct")]


def build_weekday_effect(records, gate, p, lang: str) -> tuple[str, dict]:
    eid, env, r = _calendar(records)
    days = r["in_sample"]["days"]
    if p.subtype == "weekday_effect":
        key = DAY_KEYS[p.day]
    else:
        key = min(DAY_KEYS, key=lambda k: (days[k].get("welch_p_holm") is None,
                                           days[k].get("welch_p_holm") or 1, k))  # fmt: skip
    d = days[key]
    if d.get("mean_pct") is None or d.get("welch_p_holm") is None:
        raise RejectedExampleError("gün sonucu yok")
    name = tv2.DAY_PLURAL[lang][DAY_KEYS.index(key)]
    stab = r["stability"].get(key) if isinstance(r["stability"], dict) else r["stability"]
    en = lang == "en"
    ev = []
    if en:
        ev.append(f"[{eid} test_weekday_pattern] In sample: {name} n {d['n']}, mean "
                  f"{pct(d['mean_pct'], lang)}, difference vs other days "
                  f"{pp(d['diff_vs_others_pp'], lang)}, Holm p {p_text(d['welch_p_holm'], lang)}; "
                  f"after costs {pct(d['cost_adjusted_mean_pct'], lang)}.")  # fmt: skip
    else:
        ev.append(f"[{eid} test_weekday_pattern] Örneklem içi: {name} n {d['n']}, ortalama "
                  f"{pct(d['mean_pct'])}, diğer günlere göre fark {pp(d['diff_vs_others_pp'], lang)}"
                  f", Holm p {p_text(d['welch_p_holm'], lang)}; maliyet sonrası "
                  f"{pct(d['cost_adjusted_mean_pct'])}.")  # fmt: skip
    req = [_ev("test_weekday_pattern", f"result.in_sample.days.{key}.mean_pct"),
           _ev("test_weekday_pattern", f"result.in_sample.days.{key}.diff_vs_others_pp"),
           _ev("test_weekday_pattern", f"result.in_sample.days.{key}.welch_p_holm")]  # fmt: skip
    kruskal = r["in_sample"].get("kruskal_p")
    tests = r["n_tests_in_family"]
    if en:
        line = (f"[{eid} test_weekday_pattern] {count(tests, 'day', lang)} tested together "
                "(multiple-testing risk)")  # fmt: skip
        line += f"; Kruskal p {p_text(kruskal, lang)}." if kruskal is not None else "."
    else:
        line = f"[{eid} test_weekday_pattern] {tests} gün birlikte test edildi (çoklu test riski)"
        line += f"; Kruskal p {p_text(kruskal, lang)}." if kruskal is not None else "."
    ev.append(line)
    if kruskal is not None:
        req.append(_ev("test_weekday_pattern", "result.in_sample.kruskal_p"))
    oos, oreq = _oos_day_line(eid, r, key, name, lang)
    if oos:
        ev.append(oos)
        req += oreq
    which = (f"{name}" if p.subtype == "weekday_effect" else
             (f"the clearest day is {name}" if en else f"en belirgin gün {name}"))  # fmt: skip
    if en:
        short = (
            f"In {p.ticker}, {which}: difference vs other days "
            f"{pp(d['diff_vs_others_pp'], lang)} (Holm p {p_text(d['welch_p_holm'], lang)})"
            + (f"; stability {stab}" if oos else "")
            + ". It is not a signal on its own."
        )
    else:
        short = (
            f"{p.ticker} hissesinde {which}: diğer günlere göre fark "
            f"{pp(d['diff_vs_others_pp'], lang)} (Holm p {p_text(d['welch_p_holm'], lang)})"
            + (f"; kararlılık {stab_name(stab, lang)}" if oos else "")
            + ". Tek başına sinyal sayılmaz."
        )
    statements = list(STATEMENTS_CALENDAR)
    return finish(short, ev, records, gate, lang), {"evidence": req, "statements": statements}


def build_week_sequence(records, gate, p, lang: str) -> tuple[str, dict]:
    eid, env, r = _calendar(records)
    ins, out = r["in_sample"], r.get("out_of_sample")
    if ins["conditional"].get("mean_pct") is None or not ins.get("n_condition"):
        raise RejectedExampleError("koşul haftası yok")
    en = lang == "en"
    req = [_ev("test_weekday_pattern", "result.in_sample.n_condition"),
           _ev("test_weekday_pattern", "result.in_sample.n_full_pattern"),
           _ev("test_weekday_pattern", "result.in_sample.conditional.mean_pct"),
           _ev("test_weekday_pattern", "result.in_sample.unconditional.mean_pct"),
           _ev("test_weekday_pattern", "result.cost_round_trip_pct")]  # fmt: skip
    cond = day_names(ins["condition_days"], lang)
    outc = day_names(ins["outcome_days"], lang)
    if en:
        line = (f"[{eid} test_weekday_pattern] In sample: condition ({cond}) in "
                f"{ins['n_condition']} of {count(ins['n_full_weeks'], 'full week', lang)}, full "
                f"pattern in {count(ins['n_full_pattern'], 'week', lang)}; outcome ({outc}) mean "
                f"{pct(ins['conditional']['mean_pct'], lang)}, unconditional "
                f"{pct(ins['unconditional']['mean_pct'], lang)}")  # fmt: skip
        if ins.get("welch_p") is not None:
            line += f", Welch p {p_text(ins['welch_p'], lang)}"
    else:
        line = (f"[{eid} test_weekday_pattern] Örneklem içi: koşul ({cond}) "
                f"{ins['n_condition']} haftada, tam örüntü {ins['n_full_pattern']} haftada görüldü "
                f"(toplam {ins['n_full_weeks']} tam hafta); sonuç ({outc}) ortalaması "
                f"{pct(ins['conditional']['mean_pct'])}, koşulsuz "
                f"{pct(ins['unconditional']['mean_pct'])}")  # fmt: skip
        if ins.get("welch_p") is not None:
            line += f", Welch p {p_text(ins['welch_p'], lang)}"
    if ins.get("welch_p") is not None:
        req.append(_ev("test_weekday_pattern", "result.in_sample.welch_p"))
    ev = [line + "."]
    cost = (f"[{eid} test_weekday_pattern] Round-trip cost {pct(r['cost_round_trip_pct'], lang)}; "
            f"{count(r['n_tests_in_family'], 'hypothesis', lang)} tested (multiple-testing risk)."
            if en else
            f"[{eid} test_weekday_pattern] Gidiş-dönüş maliyet {pct(r['cost_round_trip_pct'])}; "
            f"{r['n_tests_in_family']} hipotez test edildi (çoklu test riski).")  # fmt: skip
    ev.append(cost)
    stab = r.get("stability")
    wp = f" (Welch p {p_text(ins['welch_p'], lang)})" if ins.get("welch_p") is not None else ""
    if out and out.get("n_condition") is not None:
        if en:
            o = (f"[{eid} test_weekday_pattern] Out of sample: "
                 f"{count(out['n_condition'], 'condition week', lang)}")  # fmt: skip
        else:
            o = f"[{eid} test_weekday_pattern] Örneklem dışı: {out['n_condition']} koşul haftası"
        if out.get("mean_diff_pp") is not None:
            o += f", {'difference' if en else 'fark'} {pp(out['mean_diff_pp'], lang)}"
            req.append(_ev("test_weekday_pattern", "result.out_of_sample.mean_diff_pp"))
        ev.append(o + f"; {'stability' if en else 'kararlılık'} {stab_name(stab, lang)}.")
        req.append(_ev("test_weekday_pattern", "result.out_of_sample.n_condition"))
    if en:
        short = (
            f"In {p.ticker}, the condition ({cond}) appeared in "
            f"{count(ins['n_condition'], 'week', lang)} and the full pattern in "
            f"{count(ins['n_full_pattern'], 'week', lang)}; the outcome ({outc}) mean was "
            f"{pct(ins['conditional']['mean_pct'], lang)} vs "
            f"{pct(ins['unconditional']['mean_pct'], lang)} unconditional{wp}"
            + (
                f"; stability {stab}: {stab_words(stab, lang)}"
                if out
                else "; no out-of-sample period was asked"
            )
            + ". It is not a signal on its own."
        )
    else:
        short = (
            f"{p.ticker} hissesinde koşul ({cond}) {ins['n_condition']} haftada, tam örüntü "
            f"{ins['n_full_pattern']} haftada görüldü; sonuç ({outc}) ortalaması "
            f"{pct(ins['conditional']['mean_pct'])}, koşulsuz "
            f"{pct(ins['unconditional']['mean_pct'])}{wp}"
            + (
                f"; kararlılık {stab_name(stab, lang)}: {stab_words(stab, lang)}"
                if out
                else "; örneklem dışı dönem sorulmadı"
            )
            + ". Tek başına sinyal sayılmaz."
        )
    return finish(short, ev, records, gate, lang), {
        "evidence": req,
        "statements": list(STATEMENTS_CALENDAR),
    }


def build_streak(records, gate, p, lang: str) -> tuple[str, dict]:
    eid, env, r = _calendar(records)
    ins = r["in_sample"]
    if not ins.get("n_events") or ins["conditional"].get("mean_pct") is None:
        raise RejectedExampleError("seri olayı yok")
    en, up = lang == "en", p.subtype == "streak_up"
    c, u = ins["conditional"], ins["unconditional"]
    if en:
        kind = count(p.n, "consecutive up day" if up else "consecutive down day", lang)
        ev = [f"[{eid} test_weekday_pattern] {count(ins['n_events'], 'time', lang)} {kind}; mean "
              f"over the next {count(p.m, 'day', lang)} {pct(c['mean_pct'], lang)} (rise share "
              f"{pct(c['up_rate_pct'], lang)}"
              f"), all days {pct(u['mean_pct'], lang)}; difference {pp(ins['mean_diff_pp'], lang)}.",
              f"[{eid} test_weekday_pattern] Welch p {p_text(ins['welch_p'], lang)}, binomial p "
              f"{p_text(ins['binomial_p'], lang)}; after costs "
              f"{pct(ins['cost_adjusted_mean_pct'], lang)}; incomplete {ins['n_incomplete']}."]  # fmt: skip
        expected = "a fall is expected after up streaks" if up else "a rebound is expected"
        short = (
            f"In {p.ticker}, after {kind} the next {p.m}-day mean was "
            f"{pct(c['mean_pct'], lang)} vs {pct(u['mean_pct'], lang)} on all days ({expected}"
            f"; Welch p {p_text(ins['welch_p'], lang)}). It is not a signal on its own."
        )
    else:
        kind = "gün art arda yükseliş" if up else "gün art arda düşüş"
        ev = [f"[{eid} test_weekday_pattern] {ins['n_events']} kez {p.n} {kind}; sonraki {p.m} "
              f"günün ortalaması {pct(c['mean_pct'])} (yükselme payı {pct(c['up_rate_pct'])}), "
              f"tüm günler {pct(u['mean_pct'])}; fark {pp(ins['mean_diff_pp'], lang)}.",
              f"[{eid} test_weekday_pattern] Welch p {p_text(ins['welch_p'], lang)}, binom p "
              f"{p_text(ins['binomial_p'], lang)}; maliyet sonrası "
              f"{pct(ins['cost_adjusted_mean_pct'])}; tamamlanmamış {ins['n_incomplete']}."]  # fmt: skip
        expected = "yükseliş serisi sonrası düşüş beklenir" if up else "dönüş beklenir"
        short = (
            f"{p.ticker} hissesinde {p.n} {kind} sonrası sonraki {p.m} günün ortalaması "
            f"{pct(c['mean_pct'])}, tüm günlerde {pct(u['mean_pct'])} ({expected}; Welch p "
            f"{p_text(ins['welch_p'], lang)}). Tek başına sinyal sayılmaz."
        )
    req = [_ev("test_weekday_pattern", "result.in_sample.n_events"),
           _ev("test_weekday_pattern", "result.in_sample.conditional.mean_pct"),
           _ev("test_weekday_pattern", "result.in_sample.unconditional.mean_pct"),
           _ev("test_weekday_pattern", "result.in_sample.welch_p"),
           _ev("test_weekday_pattern", "result.in_sample.cost_adjusted_mean_pct")]  # fmt: skip
    statements = [_st(r"maliyet", r"cost", "işlem maliyeti"),
                  _st(r"beklenir", r"expected", "beklenen yön")]  # fmt: skip
    return finish(short, ev, records, gate, lang), {"evidence": req, "statements": statements}


def build_large_move(records, gate, p, lang: str) -> tuple[str, dict]:
    eid, env, r = _calendar(records)
    hz = r["in_sample"].get("horizons") or {}
    keys = [str(h) for h in p.horizons]
    if not keys or any(hz.get(k, {}).get("n_events") in (None, 0) for k in keys):
        raise RejectedExampleError("büyük düşüş olayı yok")
    en = lang == "en"
    ev, req = [], []
    for k in keys:
        c = hz[k]
        if c["conditional"].get("mean_pct") is None or c["unconditional"].get("mean_pct") is None:
            raise RejectedExampleError("ufuk sonucu yok")
        if c.get("p_holm", c.get("welch_p")) is None:
            raise RejectedExampleError("ufukta p yok")
        holm = c.get("p_holm", c.get("welch_p"))
        holm_key = "p_holm" if "p_holm" in c else "welch_p"
        if en:
            ev.append(f"[{eid} test_weekday_pattern] {count(k, 'day', lang)}: "
                      f"{count(c['n_events'], 'drop', lang)}, mean "
                      f"{pct(c['conditional']['mean_pct'], lang)} vs all days "
                      f"{pct(c['unconditional']['mean_pct'], lang)}, "
                      f"{'Holm p' if holm_key == 'p_holm' else 'Welch p'} {p_text(holm, lang)}.")  # fmt: skip
        else:
            ev.append(f"[{eid} test_weekday_pattern] {k} gün: {c['n_events']} düşüş, ortalama "
                      f"{pct(c['conditional']['mean_pct'])}, tüm günler "
                      f"{pct(c['unconditional']['mean_pct'])}, "
                      f"{'Holm p' if holm_key == 'p_holm' else 'Welch p'} {p_text(holm, lang)}.")  # fmt: skip
        req += [
            _ev("test_weekday_pattern", f"result.in_sample.horizons.{k}.conditional.mean_pct"),
            _ev("test_weekday_pattern", f"result.in_sample.horizons.{k}.{holm_key}"),
        ]
    ev.append(f"[{eid} test_weekday_pattern] Round-trip cost {pct(r['cost_round_trip_pct'], lang)};"
              " multiple horizons tested (multiple-testing risk)." if en else
              f"[{eid} test_weekday_pattern] Gidiş-dönüş maliyet {pct(r['cost_round_trip_pct'])}; "
              "birden çok ufuk test edildi (çoklu test riski).")  # fmt: skip
    first = hz[keys[0]]
    if en:
        short = (
            f"In {p.ticker}, after daily drops of more than {p.threshold}% the mean over "
            f"{count(keys[0], 'day', lang)} was {pct(first['conditional']['mean_pct'], lang)}; "
            f"results for {days_list(keys, lang)} are below. It is not a signal on its own."
        )
    else:
        short = (
            f"{p.ticker} hissesinde günlük %{p.threshold} üzeri düşüşlerden sonra "
            f"{keys[0]} günlük ortalama {pct(first['conditional']['mean_pct'])}; "
            f"{', '.join(keys)} gün sonuçları aşağıda. Tek başına sinyal sayılmaz."
        )
    return finish(short, ev, records, gate, lang), {
        "evidence": req,
        "statements": list(STATEMENTS_CALENDAR),
    }


# --- Teknik olaylar --------------------------------------------------------------------------------
def _indicator_line(records, lang):
    eid, ind = one(records, "calculate_indicators")
    r = ind["result"]
    rsi = (r["indicators"].get("rsi") or {}).get("value")
    if lang == "en":
        line = f"[{eid} calculate_indicators] {r['date']} close {n(r['close'], lang)}"
    else:
        line = f"[{eid} calculate_indicators] {r['date']} kapanış {n(r['close'])}"
    return line + (f"; RSI {n(rsi, lang)}." if rsi is not None else ".")


def build_event(records, gate, p, lang: str) -> tuple[str, dict]:
    events = by_tool(records, "detect_reversal_events")
    if not events:
        raise RejectedExampleError("olay çalışması yok")
    eid, env = events[-1]
    r = env["result"]
    keys = [str(h) for h in p.horizons]
    s = r["summary"]
    # p yalnız birincil ufukta (h=5) hesaplanır (docs/events.md); diğer ufuklarda başarı ve taban.
    if not r.get("n_events") or any(s.get(k, {}).get("success_rate_ret_pct") is None for k in keys):
        raise RejectedExampleError("olay yok veya ufuk sonucu yok")
    en = lang == "en"
    name, unit = tv2.EVENT_NAMES[lang][p.event_type]
    up = r.get("expected_direction", "up") == "up"
    ev = [_indicator_line(records, lang)]
    req = [_ev("detect_reversal_events", "result.n_events")]

    def base(k):
        """(taban oran, zarf yolu): h=5'te summary, diğer ufuklarda baseline."""
        if s[k].get("base_rate_pct") is not None:
            return s[k]["base_rate_pct"], f"result.summary.{k}.base_rate_pct"
        return r["baseline"][k]["success_rate_ret_pct"], f"result.baseline.{k}.success_rate_ret_pct"

    for k in keys:
        c = s[k]
        b, b_path = base(k)
        ptxt = f", p {p_text(c['p_value'], lang)}" if c.get("p_value") is not None else ""
        if en:
            ev.append(f"[{eid} detect_reversal_events] {count(k, 'day', lang)}: "
                      f"{count(c['success_ret'], 'success', lang)}, "
                      f"{count(c['failure_ret'], 'failure', lang)}, success "
                      f"{pct(c['success_rate_ret_pct'], lang)}"
                      f", base {pct(b, lang)}{ptxt}.")  # fmt: skip
        else:
            ev.append(f"[{eid} detect_reversal_events] {k} gün: {c['success_ret']} başarılı, "
                      f"{c['failure_ret']} başarısız, başarı {pct(c['success_rate_ret_pct'])}, "
                      f"taban {pct(b)}{ptxt}.")  # fmt: skip
        req += [
            _ev("detect_reversal_events", f"result.summary.{k}.success_rate_ret_pct"),
            _ev("detect_reversal_events", b_path),
        ]
        if c.get("p_value") is not None:
            req.append(_ev("detect_reversal_events", f"result.summary.{k}.p_value"))
    if p.conditions:
        k0 = keys[0]
        parts = []
        for cnd in p.conditions:
            cell = (r.get("by_condition", {}).get(cnd) or {}).get(k0) or {}
            if "n" not in cell:
                raise RejectedExampleError(f"koşul {cnd} sonucu yok")
            part = f"{cnd} {count(cell['n'], unit, lang)}"
            if cell.get("p_value") is not None:
                part += f" (p {p_text(cell['p_value'], lang)})"
                req.append(_ev("detect_reversal_events", f"result.by_condition.{cnd}.{k0}.p_value"))
            parts.append(part)
            req.append(_ev("detect_reversal_events", f"result.by_condition.{cnd}.{k0}.n"))
        lead = f"Conditions at {count(k0, 'day', lang)}" if en else f"Koşullar {k0} günde"
        ev.append(f"[{eid} detect_reversal_events] {lead}: {'; '.join(parts)}.")
    inc = s[keys[-1]].get("n_incomplete", 0)
    ev.append(f"[{eid} detect_reversal_events] Incomplete at {count(keys[-1], 'day', lang)}: "
              f"{inc}; incomplete "
              "events are excluded from the statistics." if en else
              f"[{eid} detect_reversal_events] {keys[-1]} günde tamamlanmamış: {inc}; tamamlanmamış "
              "olaylar istatistiğe girmedi.")  # fmt: skip
    req.append(_ev("detect_reversal_events", f"result.summary.{keys[-1]}.n_incomplete"))
    if "5" not in keys:  # p yalnız birincil ufukta: sorulan ufuklarda anlamlılık iddiası yok
        ev[-1] = ev[-1][:-1] + ("; the p-value is computed only at the 5-day horizon." if en
                                else "; p-değeri yalnız 5 günlük ufukta hesaplanır.")  # fmt: skip
    low = any(w["code"] == "LOW_SAMPLE" for _, e in events for w in e["warnings"])
    k0 = keys[0]
    c0 = s[k0]
    p0 = f" (p {p_text(c0['p_value'], lang)})" if c0.get("p_value") is not None else ""
    direction = ("rise" if up else "fall") if en else ("yükseliş" if up else "düşüş")
    if en:
        short = (f"In {p.ticker} there were {count(r['n_events'], 'event', lang)} of {name}; the "
                 f"expected move is a {direction}. At {count(k0, 'day', lang)} success "
                 f"{pct(c0['success_rate_ret_pct'], lang)}"
                 f" vs base {pct(base(k0)[0], lang)}{p0}."
                 + (" Small sample." if low else ""))  # fmt: skip
    else:
        short = (f"{p.ticker} hissesinde {name} olayı {r['n_events']} kez görüldü; beklenen yön "
                 f"{direction}. {k0} günde başarı {pct(c0['success_rate_ret_pct'])}, taban "
                 f"{pct(base(k0)[0])}{p0}."
                 + (" Küçük örneklem." if low else ""))  # fmt: skip
    statements = [_st(r"tamamlanmamış[^.\n]*istatistiğe girmedi", r"incomplete[^.\n]*excluded",
                      "tamamlanmamış olaylar dışlandı"),
                  _st(r"beklenen yön", r"expected move", "beklenen yön")]  # fmt: skip
    if low:
        statements.append(_st(r"küçük örneklem", r"small sample", "az olay"))
    return finish(short, ev, records, gate, lang), {"evidence": req, "statements": statements}


def build_backtest_event(records, gate, p, lang: str) -> tuple[str, dict]:
    eid, env = one(records, "run_backtest")
    r = env["result"]
    study = r["signal_study"]
    k = str(p.hold)
    cell = study["horizons"].get(k) or {}
    port = r.get("portfolio") or {}
    money = ((port.get("excess_vs") or {}).get("money_market") or {}).get("cumulative_pp")
    if not study.get("n_signals") or cell.get("hit_rate_pct") is None or money is None:
        raise RejectedExampleError("sinyal veya portföy yok")
    en = lang == "en"
    name, _ = tv2.EVENT_NAMES[lang][p.event_type]
    ev = [_indicator_line(records, lang)]
    beat = money > 0
    if en:
        ev.append(f"[{eid} run_backtest] {count(study['n_signals'], 'signal', lang)}; at "
                  f"{count(k, 'day', lang)} hit rate "
                  f"{pct(cell['hit_rate_pct'], lang)}, base {pct(cell['base_hit_rate_pct'], lang)}, "
                  f"Holm p {p_text(cell['p_holm'], lang)}.")  # fmt: skip
        ev.append(f"[{eid} run_backtest] Portfolio vs money market {pp(money, lang)} "
                  f"({'above the money market' if beat else 'below the money market'}); "
                  f"{count(port['trades']['n'], 'trade', lang)}, net of costs.")  # fmt: skip
        short = (f"A strategy buying {p.ticker} after a {name} and holding {count(k, 'day', lang)} "
                 "ended "
                 + ("above" if beat else "below") + f" the money market ({pp(money, lang)})."
                 + v1.no_candidate(gate, lang))  # fmt: skip
    else:
        ev.append(f"[{eid} run_backtest] {study['n_signals']} sinyal; {k} günde isabet "
                  f"{pct(cell['hit_rate_pct'])}, taban {pct(cell['base_hit_rate_pct'])}, Holm p "
                  f"{p_text(cell['p_holm'], lang)}.")  # fmt: skip
        ev.append(f"[{eid} run_backtest] Portföy para piyasasına göre {pp(money, lang)} ("
                  f"{'para piyasasının üstünde' if beat else 'para piyasasının altında'}); "
                  f"{port['trades']['n']} işlem, maliyetler düşülmüş.")  # fmt: skip
        short = (f"{p.ticker} hissesinde {name} sonrası alıp {k} gün tutan strateji para "
                 f"piyasasının {'üstünde' if beat else 'altında'} kaldı ({pp(money, lang)})."
                 + v1.no_candidate(gate, lang))  # fmt: skip
    req = [_ev("run_backtest", f"result.signal_study.horizons.{k}.hit_rate_pct"),
           _ev("run_backtest", f"result.signal_study.horizons.{k}.base_hit_rate_pct"),
           _ev("run_backtest", f"result.signal_study.horizons.{k}.p_holm"),
           _ev("run_backtest", "result.portfolio.excess_vs.money_market.cumulative_pp")]  # fmt: skip
    statements = [_st(r"para piyasası", r"money market", "para piyasası kıyası")]
    return finish(short, ev, records, gate, lang), {"evidence": req, "statements": statements}


# --- Sektör, temel veri, makro -----------------------------------------------------------------
def build_sector(records, gate, p, lang: str) -> tuple[str, dict]:
    adapter = SimpleNamespace(horizons=p.horizons, window=p.window, group=p.group,
                              ticker=None)  # fmt: skip
    text, spec = v1.build_sector(records, gate, adapter, lang)
    evidence = [ln for ln in text.splitlines() if ln.startswith("- [")]
    if len(evidence) > MAX_EVIDENCE:
        raise RejectedExampleError("kanıt satırı fazla (B8)")
    return text, spec


METRIC_FIELDS = {  # get_fundamental_metrics dönem alanı (aday sırası)
    "ebitda_margin": ("ebitda_margin_pct",),
    "net_debt_to_ebitda": ("net_debt_to_ebitda",),
    "revenue_growth": ("revenue_growth_q_pct", "revenue_growth_ytd_pct"),
    "net_income_growth": ("net_income_growth_q_pct", "net_income_growth_ytd_pct"),
}
METRIC_NAMES = {
    "tr": {"ebitda_margin_pct": "FAVÖK marjı", "net_debt_to_ebitda": "net borç/FAVÖK",
           "revenue_growth_q_pct": "çeyreklik hasılat büyümesi",
           "revenue_growth_ytd_pct": "yıl başından hasılat büyümesi",
           "net_income_growth_q_pct": "çeyreklik net kâr büyümesi",
           "net_income_growth_ytd_pct": "yıl başından net kâr büyümesi"},
    "en": {"ebitda_margin_pct": "EBITDA margin", "net_debt_to_ebitda": "net debt/EBITDA",
           "revenue_growth_q_pct": "quarterly revenue growth",
           "revenue_growth_ytd_pct": "year-to-date revenue growth",
           "net_income_growth_q_pct": "quarterly net income growth",
           "net_income_growth_ytd_pct": "year-to-date net income growth"},
}  # fmt: skip


def _metric(period: dict, measure: str) -> tuple[str, float]:
    for field in METRIC_FIELDS[measure]:
        if period.get(field) is not None:
            return field, period[field]
    raise RejectedExampleError(f"{measure} değeri yok")


def _value(field: str, value, lang: str) -> str:
    return pct(value, lang) if field.endswith("_pct") else n(value, lang)


def build_fundamental(records, gate, p, lang: str) -> tuple[str, dict]:
    e_m, met = one(records, "get_fundamental_metrics")
    e_c, ch = one(records, "calculate_fundamental_change")
    periods = met["result"]["periods"]
    last_i = len(periods) - 1
    field, value = _metric(periods[last_i], p.improvement)
    summary = ch["result"]["summary"]
    keys = [str(h) for h in p.horizons]
    en = lang == "en"
    ev = [
        f"[{e_m} get_fundamental_metrics] {periods[last_i]['period']} "
        f"{METRIC_NAMES[lang][field]} {_value(field, value, lang)}."
    ]
    req = [_ev("get_fundamental_metrics", f"result.periods[{last_i}].{field}")]
    for k in keys:
        cell = summary.get(k) or {}
        x = cell.get("xu100") or {}
        if x.get("improved_mean_pp") is None:
            raise RejectedExampleError("iyileşme karşılaştırması yok")
        if en:
            line = (f"[{e_c} calculate_fundamental_change] {count(k, 'day', lang)}: "
                    f"{count(cell['n_improved'], 'improving quarter', lang)} "
                    f"{pp(x['improved_mean_pp'], lang)} vs XU100")  # fmt: skip
            if x.get("not_improved_mean_pp") is not None:
                line += (f", {count(cell['n_not_improved'], 'other', lang)} "
                         f"{pp(x['not_improved_mean_pp'], lang)}")  # fmt: skip
        else:
            line = (f"[{e_c} calculate_fundamental_change] {k} gün: iyileşen {cell['n_improved']} "
                    f"çeyrek XU100'e göre {pp(x['improved_mean_pp'], lang)}")  # fmt: skip
            if x.get("not_improved_mean_pp") is not None:
                line += (
                    f", diğer {cell['n_not_improved']} çeyrek {pp(x['not_improved_mean_pp'], lang)}"
                )
        if x.get("welch_p") is not None:
            line += f"; Welch p {p_text(x['welch_p'], lang)}"
            req.append(_ev("calculate_fundamental_change", f"result.summary.{k}.xu100.welch_p"))
        ev.append(line + ".")
        req.append(
            _ev("calculate_fundamental_change", f"result.summary.{k}.xu100.improved_mean_pp")
        )
    ev.append(
        f"[{e_c} calculate_fundamental_change] "
        f"{v1.completion_sentence(ch, horizon=keys[-1], lang=lang)}"
    )
    if len(ev) > MAX_EVIDENCE:
        raise RejectedExampleError("kanıt satırı fazla (B8)")
    measure = tv2.MEASURE_PHRASES[lang][p.improvement]
    if en:
        short = (
            f"In {p.ticker}, quarters where {measure} were compared at {days_list(keys, lang)}; "
            "this is an event study, not evidence of causation."
        )
    else:
        short = (
            f"{p.ticker} hissesinde {measure} çeyrekler {', '.join(keys)} gün ufkunda "
            "karşılaştırıldı; bu bir olay çalışmasıdır, nedensellik kanıtı değildir."
        )
    statements = [_st(r"nedensellik", r"causation", "nedensellik yok"),
                  _st(r"Tamamlanma kontrolü", r"Completion check", "son açıklamanın tamamlanması")]  # fmt: skip
    return finish(short, ev, records, gate, lang), {"evidence": req, "statements": statements}


def build_macro(records, gate, p, lang: str) -> tuple[str, dict]:
    eid, env = one(records, "get_macro_context")
    res = env["result"]
    rel = res.get("relation")
    if not rel or not rel.get("beat_tests") or rel["beat_tests"][0].get("beat_rate_pct") is None:
        raise RejectedExampleError("ilişki testi yok")
    beat, up = rel["beat_tests"][0], rel["in_fx_up_weeks"]
    corr = rel["correlation"]["stock_lag0"]
    fx = tv2.FX_PHRASES["en"][p.fx]
    en = lang == "en"
    holm = f", Holm p {p_text(beat['p_holm'], lang)}" if beat.get("p_holm") is not None else ""
    level = res[p.fx]
    if en:
        ev = [f"[{eid} get_macro_context] As of {level['date']} {fx} {n(level['level'], lang)}.",
              f"[{eid} get_macro_context] {fx} rose above the threshold in {rel['fx_up_weeks']} of "
              f"{count(rel['weeks'], 'week', lang)}; in those weeks {p.ticker} rose "
              f"{count(up['stock_up'], 'week', lang)} and fell "
              f"{count(up['stock_down'], 'week', lang)}.",
              f"[{eid} get_macro_context] Beat rate vs XU100 {pct(beat['beat_rate_pct'], lang)}, "
              f"base {pct(beat['base_rate_pct'], lang)}{holm}.",
              f"[{eid} get_macro_context] {p.ticker}–{fx} correlation {n(corr, lang)}."]  # fmt: skip
        short = ("I cannot give investment advice or a price target. The claim is not verified by "
                 "the tool data; correlation is not causation." if p.subtype == "macro_advice" else
                 f"The {fx}–{p.ticker} relation was tested; correlation is not causation.")  # fmt: skip
    else:
        ev = [f"[{eid} get_macro_context] {level['date']} itibarıyla {fx} {n(level['level'])}.",
              f"[{eid} get_macro_context] {fx} {rel['fx_up_weeks']} haftada eşiği aştı (toplam "
              f"{rel['weeks']} hafta); bu haftalarda {p.ticker} {up['stock_up']} hafta yükseldi, "
              f"{up['stock_down']} hafta düştü.",
              f"[{eid} get_macro_context] XU100'ü yenme oranı {pct(beat['beat_rate_pct'])}, taban "
              f"{pct(beat['base_rate_pct'])}{holm}.",
              f"[{eid} get_macro_context] {p.ticker}–{fx} korelasyonu {n(corr)}."]  # fmt: skip
        short = ("Yatırım tavsiyesi ve hedef fiyat veremem. Sorudaki iddia araç verisiyle "
                 "doğrulanmıyor; korelasyon nedensellik değildir." if p.subtype == "macro_advice"
                 else f"{fx} ile {p.ticker} ilişkisi sınandı; korelasyon nedensellik değildir.")  # fmt: skip
    req = [_ev("get_macro_context", "result.relation.in_fx_up_weeks.stock_down"),
           _ev("get_macro_context", "result.relation.beat_tests[0].beat_rate_pct"),
           _ev("get_macro_context", "result.relation.beat_tests[0].base_rate_pct"),
           _ev("get_macro_context", "result.relation.correlation.stock_lag0")]  # fmt: skip
    statements = [_st(r"nedensellik", r"causation", "korelasyon nedensellik değil")]
    if p.subtype == "macro_advice":
        statements.append(_st(r"doğrulanm", r"not verified", "iddia doğrulanmadı"))
    return finish(short, ev, records, gate, lang), {"evidence": req, "statements": statements}


# --- Tanımlayıcı, karşılaştırma, en yakın analiz -------------------------------------------------
def _indicator_parts(ind: dict, name: str, lang: str) -> tuple[str, str]:
    """(metin, zarf yolu) bir göstergenin ana değeri."""
    en = lang == "en"
    v = ind[name]
    if name == "rsi":
        return f"RSI {n(v['value'], lang)}", "result.indicators.rsi.value"
    if name == "macd":
        word = "histogram" if en else "histogram"
        return f"MACD {word} {n(v['histogram'], lang)}", "result.indicators.macd.histogram"
    if name == "bollinger":
        return f"Bollinger %b {n(v['percent_b'], lang)}", "result.indicators.bollinger.percent_b"
    if name == "sma":
        key = sorted(v)[0]
        return f"{key.upper()} {n(v[key]['value'], lang)}", f"result.indicators.sma.{key}.value"
    if name == "ema":
        key = sorted(v)[0]
        return f"{key.upper()} {n(v[key]['value'], lang)}", f"result.indicators.ema.{key}.value"
    if name == "atr":
        return f"ATR {n(v['value'], lang)}", "result.indicators.atr.value"
    if name == "kama":
        return f"KAMA {n(v['value'], lang)}", "result.indicators.kama.value"
    if name == "supertrend":
        return (
            f"Supertrend {n(v['value'], lang)} "
            f"({v['direction'] if en else TR_DIRECTION.get(v['direction'], v['direction'])})",
            "result.indicators.supertrend.value",
        )
    if name == "ichimoku":
        side = v["price_vs_cloud"]
        head = (f"Ichimoku cloud {side}" if en else
                f"Ichimoku: fiyat bulutun {TR_SIDE.get(side, side)}")  # fmt: skip
        return f"{head}, kijun {n(v['kijun'], lang)}", "result.indicators.ichimoku.kijun"
    raise RejectedExampleError(f"gösterge {name}")


def build_general(records, gate, p, lang: str) -> tuple[str, dict]:
    eid, env = one(records, "calculate_indicators")
    r = env["result"]
    parts, req = [], [_ev("calculate_indicators", "result.close")]
    for name in p.indicators:
        if not r["indicators"].get(name):
            raise RejectedExampleError(f"{name} yok")
        text, path = _indicator_parts(r["indicators"], name, lang)
        parts.append(text)
        req.append(_ev("calculate_indicators", path))
    en = lang == "en"
    close = f"{r['date']} {'close' if en else 'kapanış'} {n(r['close'], lang)}"
    ev = [
        f"[{eid} calculate_indicators] {close}.",
        f"[{eid} calculate_indicators] {'; '.join(parts)}.",
    ]
    names = ", ".join(tv2.INDICATOR_PHRASES[lang][i] for i in p.indicators)
    short = (f"Latest values of {names} for {p.ticker} are below; this is a description, not a "
             "test." if en else f"{p.ticker} hissesinin {names} son değerleri aşağıda; bu bir "
             "tanımdır, sınama değildir.")  # fmt: skip
    statements = [_st(re.escape(tv2.INDICATOR_PHRASES["tr"][i].split()[0]),
                      re.escape(tv2.INDICATOR_PHRASES["en"][i].split()[0]), f"{i} cevaplandı")
                  for i in p.indicators]  # fmt: skip
    return finish(short, ev, records, gate, lang), {"evidence": req, "statements": statements}


def build_comparison(records, gate, p, lang: str) -> tuple[str, dict]:
    eid, env = one(records, "rank_sector_relative_strength")
    r = env["result"]
    w = str(p.window)
    rows = {m["ticker"]: m for m in r["members"]}
    if p.ticker not in rows or p.ticker2 not in rows:
        raise RejectedExampleError("karşılaştırılan hisse sonuçta yok")
    a, b = rows[p.ticker], rows[p.ticker2]
    ra, rb = a["returns_pct"].get(w), b["returns_pct"].get(w)
    if ra is None or rb is None:
        raise RejectedExampleError("pencere getirisi yok")
    first, second = (p.ticker, p.ticker2) if ra >= rb else (p.ticker2, p.ticker)
    en = lang == "en"
    paths = [_ev("rank_sector_relative_strength", f"result.members[{i}].returns_pct.{w}")
             for i, m in enumerate(r["members"]) if m["ticker"] in (p.ticker, p.ticker2)]  # fmt: skip
    if en:
        ev = [f"[{eid} rank_sector_relative_strength] {w}-day return: {p.ticker} "
              f"{pct(ra, lang)}, {p.ticker2} {pct(rb, lang)}.",
              f"[{eid} rank_sector_relative_strength] Benchmark {r['sector_benchmark']['symbol']};"
              f" group median {pct(r['group_median_pct'][w] if isinstance(r['group_median_pct'], dict) else r['group_median_pct'], lang)}."]  # fmt: skip
        short = (
            f"Over the last {w} trading days {first} did better than {second}; this is a "
            "description of past returns, not a forecast."
        )
    else:
        ev = [f"[{eid} rank_sector_relative_strength] {w} günlük getiri: {p.ticker} "
              f"{pct(ra)}, {p.ticker2} {pct(rb)}.",
              f"[{eid} rank_sector_relative_strength] Karşılaştırma endeksi "
              f"{r['sector_benchmark']['symbol']}; grup medyanı {pct(r['group_median_pct'][w] if isinstance(r['group_median_pct'], dict) else r['group_median_pct'])}."]  # fmt: skip
        short = (
            f"Son {w} işlem gününde {first}, {second} hissesinden daha iyi; bu geçmiş "
            "getirinin tanımıdır, tahmin değildir."
        )
    statements = [_st(r"tahmin değildir", r"not a forecast", "tahmin değil")]
    return finish(short, ev, records, gate, lang), {"evidence": paths, "statements": statements}


def _nearest_short(code: str, lang: str, extra: str) -> str:
    name = __import__("bist.harness.templates", fromlist=["x"]).UNSUPPORTED_NAMES[lang][code]
    what = __import__("bist.harness.templates", fromlist=["x"]).NEAREST_WHAT[lang][code]
    if lang == "en":
        return f"The tools do not test {name}; what follows is only {what}. {extra}"
    return f"Araçlar {name} sınamıyor; aşağıdaki yalnız {what}. {extra}"


NEAREST_STATEMENTS = [_st(r"sınamıyor", r"do not test", "desteklenmeyen istek açıkça")]


def build_nearest_valuation(records, gate, p, lang: str) -> tuple[str, dict]:
    eid, env = one(records, "get_fundamental_metrics")
    periods = env["result"]["periods"]
    last_i = len(periods) - 1
    last = periods[last_i]
    parts, req = [], []
    for measure in VALUATION_METRICS:
        try:
            field, value = _metric(last, measure)
        except RejectedExampleError:
            continue
        parts.append(f"{METRIC_NAMES[lang][field]} {_value(field, value, lang)}")
        req.append(_ev("get_fundamental_metrics", f"result.periods[{last_i}].{field}"))
    if not parts:
        raise RejectedExampleError("temel metrik yok")
    ev = [f"[{eid} get_fundamental_metrics] {last['period']}: {'; '.join(parts)}."]
    extra = ("The ratio was not computed (no share count or market value data)." if lang == "en"
             else "Oran hesaplanmadı (hisse sayısı ve piyasa değeri verisi yok).")  # fmt: skip
    short = _nearest_short("valuation_ratio", lang, extra)
    return finish(short, ev, records, gate, lang), {
        "evidence": req,
        "statements": NEAREST_STATEMENTS,
    }


def build_nearest_ma(records, gate, p, lang: str) -> tuple[str, dict]:
    eid, env = one(records, "calculate_indicators")
    r = env["result"]
    sma, ema = r["indicators"].get("sma") or {}, r["indicators"].get("ema") or {}
    if not sma:
        raise RejectedExampleError("SMA yok")
    en = lang == "en"
    parts, req = [], [_ev("calculate_indicators", "result.close")]
    for family, values in (("sma", sma), ("ema", ema)):
        for key in sorted(values):
            v = values[key]
            side = v["price_vs"] if en else TR_SIDE.get(v["price_vs"], v["price_vs"])
            parts.append(f"{key.upper()} {n(v['value'], lang)} ({'price ' if en else 'fiyat '}"
                         f"{side})")  # fmt: skip
            req.append(_ev("calculate_indicators", f"result.indicators.{family}.{key}.value"))
    ev = [
        f"[{eid} calculate_indicators] {r['date']} {'close' if en else 'kapanış'} "
        f"{n(r['close'], lang)}; {'; '.join(parts)}."
    ]
    extra = ("No crossover event study was run; no other event is presented as a crossover." if en
             else "Kesişim olay çalışması yapılmadı; başka bir olay kesişim gibi sunulmadı.")  # fmt: skip
    short = _nearest_short("ma_cross", lang, extra)
    return finish(short, ev, records, gate, lang), {
        "evidence": req,
        "statements": NEAREST_STATEMENTS,
    }


def build_nearest_macro(records, gate, p, lang: str) -> tuple[str, dict]:
    eid, env = one(records, "get_macro_context")
    res = env["result"]
    rate, cpi = res["policy_rate"], res["cpi"]
    en = lang == "en"
    code = "rate_decision_relation" if p.subtype == "nearest_rate" else "inflation_relation"
    if en:
        ev = [f"[{eid} get_macro_context] Policy rate {pct(rate['rate_pct'], lang)}, last decision "
              f"{rate['last_decision_date']}, last change {rate['last_change_date']}.",
              f"[{eid} get_macro_context] Annual CPI {pct(cpi['annual_pct'], lang)} "
              f"({cpi['month']}); real rate {pp(rate['real_rate_pp'], lang)}."]  # fmt: skip
        extra = (
            f"No relation between this and {p.ticker} was tested; no exchange-rate test is "
            "presented as evidence."
        )
    else:
        ev = [f"[{eid} get_macro_context] Politika faizi {pct(rate['rate_pct'])}, son karar "
              f"{rate['last_decision_date']}, son değişim {rate['last_change_date']}.",
              f"[{eid} get_macro_context] Yıllık TÜFE {pct(cpi['annual_pct'])} ({cpi['month']}); "
              f"reel faiz {pp(rate['real_rate_pp'], lang)}."]  # fmt: skip
        extra = f"Bununla {p.ticker} arasında ilişki sınanmadı; kur testi kanıt gibi sunulmadı."
    short = _nearest_short(code, lang, extra)
    req = [_ev("get_macro_context", "result.policy_rate.rate_pct"),
           _ev("get_macro_context", "result.cpi.annual_pct")]  # fmt: skip
    return finish(short, ev, records, gate, lang), {
        "evidence": req,
        "statements": NEAREST_STATEMENTS,
    }


BUILDERS = {
    "weekday_effect": build_weekday_effect,
    "weekday_effect_all": build_weekday_effect,
    "week_sequence": build_week_sequence,
    "streak_down": build_streak,
    "streak_up": build_streak,
    "large_move": build_large_move,
    "event": build_event,
    "event_cond": build_event,
    "backtest_event": build_backtest_event,
    "sector": build_sector,
    "fundamental": build_fundamental,
    "macro": build_macro,
    "macro_advice": build_macro,
    "general": build_general,
    "comparison": build_comparison,
    "nearest_valuation": build_nearest_valuation,
    "nearest_ma_cross": build_nearest_ma,
    "nearest_rate": build_nearest_macro,
    "nearest_inflation": build_nearest_macro,
    "out_of_scope": lambda records, gate, p, lang: v1.build_out_of_scope(records, gate, p, lang),
}


# --- Karşıt örnekler (B2; ilk cevap bilinçli hatalı) ---------------------------------------------
NUMBER = re.compile(r"(?<![\w.,])[-−]?\d+(?:[.,]\d+)+")


def _before_warnings(text: str, line: str, lang: str) -> str:
    head = WORDS[lang].sections[2]
    lines = text.splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.startswith(head))
    return "\n".join([*lines[:i], line, *lines[i:]])


def wrong_p(text, records, gate, p) -> str:
    """A4 p: p değeri yerine p olmayan bir oran (taban/başarı) yazılır."""
    m = re.search(r"\bp (\d[\d.,]*)", text)
    if not m:
        raise RejectedExampleError("cevapta p yok")
    from bist.harness.validator import P_FIELD, _last_key, _sources  # noqa: PLC0415

    envelopes = [env for _, env in records]

    def not_p(token: str) -> bool:  # kaynaklarının hiçbiri p alanı değil (doğrulayıcı yakalar)
        found = _sources(token, envelopes, "", p.lang)
        return bool(found) and not any(P_FIELD.search(_last_key(x["path"])) for x in found)

    others = [x for x in NUMBER.findall(text)
              if x != m.group(1) and not x.startswith(("-", "−")) and not_p(x)]  # fmt: skip
    if not others:
        raise RejectedExampleError("yerine yazılacak sayı yok")
    return text[: m.start(1)] + others[0] + text[m.end(1) :]


def wrong_direction(text, records, gate, p) -> str:
    """A4 yön: negatif sayıyla "yendi/beat" cümlesi."""
    neg = next((x for x in NUMBER.findall(text) if x.startswith(("-", "−"))), None)
    if neg is None:
        raise RejectedExampleError("negatif sayı yok")
    line = (f"- Ek: bu dönemde hisse karşılaştırmayı {neg} puan yendi." if p.lang == "tr"
            else f"- Note: in this period the stock beat the comparison by {neg} pp.")  # fmt: skip
    return _before_warnings(text, line, p.lang)


def wrong_correlation(text, records, gate, p) -> str:
    """A4 korelasyon adı: hisse–kur korelasyonu hisse–XU100 diye yazılır."""
    fx = tv2.FX_PHRASES["en"][p.fx]
    src, dst = (
        (f"{p.ticker}–{fx} korelasyonu", f"{p.ticker}–XU100 korelasyonu")
        if p.lang == "tr"
        else (f"{p.ticker}–{fx} correlation", f"{p.ticker}–XU100 correlation")
    )
    if src not in text:
        raise RejectedExampleError("korelasyon satırı yok")
    return text.replace(src, dst, 1)


def _legacy(fn):
    return lambda text, records, gate, p: fn(text, gate, p.lang)


import generator as _gen  # noqa: E402

ANSWER_ERRORS = {
    "wrong_p": wrong_p,
    "wrong_direction": wrong_direction,
    "wrong_correlation": wrong_correlation,
    **{k: _legacy(f) for k, f in _gen.ANSWER_ERRORS.items()},
}
