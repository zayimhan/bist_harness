"""Takvim örüntüleri: hafta günü etkisi, haftalık işaret dizileri, seri ve büyük hareket
sonrası dönüş (saf fonksiyonlar). Tanımlar: docs/patterns.md.

Getiri: düzeltilmiş kapanıştan kapanışa (adj_close), ortak işlem takviminde. Bir hissenin
o gün verisi yoksa o günün ve ertesi günün getirisi NaN'dır (sahte gün eklenmez).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import binomtest, kruskal, ttest_ind

WEEKDAYS = ("Pzt", "Sal", "Çar", "Per", "Cum")
SIGNIFICANCE = 0.05


def daily_returns(close: pd.Series, calendar: pd.DatetimeIndex) -> pd.Series:
    """Takvim günü başına kapanıştan kapanışa getiri; eksik günlerde NaN."""
    aligned = close.reindex(calendar)
    return aligned / aligned.shift(1) - 1


# --- İstatistik yardımcıları -----------------------------------------------------------
def welch_p(sample: pd.Series, other: pd.Series) -> float | None:
    """İki taraflı Welch t-testi p-değeri; örneklem yetersizse None."""
    a, b = sample.dropna(), other.dropna()
    if len(a) < 2 or len(b) < 2:
        return None
    p = ttest_ind(a, b, equal_var=False).pvalue
    return None if np.isnan(p) else float(p)


def binomial_p(successes: int, n: int, base: float | None, alternative: str) -> float | None:
    if not n or base is None or not 0 < base < 1:
        return None
    return float(binomtest(successes, n, base, alternative=alternative).pvalue)


def holm(p_values: list[float | None]) -> list[float | None]:
    """Holm-Bonferroni düzeltmesi (None'lar test sayısına girmez)."""
    indexed = [(p, i) for i, p in enumerate(p_values) if p is not None]
    m = len(indexed)
    adjusted: list[float | None] = [None] * len(p_values)
    running = 0.0
    for rank, (p, i) in enumerate(sorted(indexed)):
        running = max(running, min(1.0, (m - rank) * p))
        adjusted[i] = running
    return adjusted


def describe(values: pd.Series) -> dict:
    clean = values.dropna()
    n = len(clean)
    return {
        "n": n,
        "mean": clean.mean() if n else None,
        "median": clean.median() if n else None,
        "up_rate": (clean > 0).mean() if n else None,
        "ups": int((clean > 0).sum()),
    }


def comparison(
    conditional: pd.Series, unconditional: pd.Series, others: pd.Series, direction: int
) -> dict:
    """Koşullu vs koşulsuz: fark, Welch p (koşullu vs koşulu sağlamayanlar), binom p."""
    cond, base = describe(conditional), describe(unconditional)
    alternative = {1: "greater", -1: "less"}.get(direction, "two-sided")
    return {
        "conditional": cond,
        "unconditional": base,
        "mean_diff": cond["mean"] - base["mean"]
        if cond["mean"] is not None and base["mean"] is not None
        else None,
        "welch_p": welch_p(conditional, others),
        "binomial_p": binomial_p(cond["ups"], cond["n"], base["up_rate"], alternative),
        "binomial_alternative": alternative,
    }


# --- a) Hafta günü etkisi ------------------------------------------------------------------
def weekday_effect(returns: pd.Series) -> dict:
    """Gün başına özet, gün vs diğer günler Welch (Holm düzeltmeli) ve Kruskal-Wallis."""
    clean = returns.dropna()
    days = clean.index.day_of_week
    rows, raw = {}, []
    for number, name in enumerate(WEEKDAYS):
        sample, others = clean[days == number], clean[days != number]
        rows[name] = describe(sample) | {"welch_p": welch_p(sample, others)}
        raw.append(rows[name]["welch_p"])
    for name, adjusted in zip(WEEKDAYS, holm(raw), strict=True):
        rows[name]["welch_p_holm"] = adjusted
    groups = [clean[days == number] for number in range(5)]
    usable = [g for g in groups if len(g) >= 2]
    kw = float(kruskal(*usable).pvalue) if len(usable) == 5 else None
    return {"days": rows, "kruskal_p": kw, "n_tests": len(WEEKDAYS)}


# --- b) Haftalık işaret dizisi ------------------------------------------------------------
def full_weeks(returns: pd.Series, calendar: pd.DatetimeIndex) -> tuple[pd.DataFrame, int]:
    """(tam haftalar: hafta x 5 gün getiri tablosu, dışlanan eksik hafta sayısı).

    Tam hafta: takvimde Pzt-Cum 5 işlem günü var ve hissenin 5 günün hepsinde getirisi var.
    """
    frame = pd.DataFrame({"ret": returns.reindex(calendar)}, index=calendar)
    frame["week"] = [f"{y}-W{w:02d}" for y, w, _ in (d.isocalendar() for d in calendar)]
    frame["day"] = calendar.day_of_week
    weeks, partial = {}, 0
    for week, group in frame.groupby("week", sort=True):
        if sorted(group["day"]) != [0, 1, 2, 3, 4] or group["ret"].isna().any():
            partial += 1
            continue
        weeks[week] = group.sort_values("day")["ret"].to_numpy()
    table = pd.DataFrame.from_dict(weeks, orient="index", columns=list(WEEKDAYS))
    return table, partial


def default_condition_days(signs: str) -> int:
    """Koşul: baştaki aynı işaretli blok (ör. DDDUU -> 3)."""
    k = 1
    while k < len(signs) and signs[k] == signs[0]:
        k += 1
    return k


def _matches(values: np.ndarray, signs: str) -> np.ndarray:
    ok = np.ones(len(values), dtype=bool)
    for column, sign in enumerate(signs):
        if sign == "U":
            ok &= values[:, column] > 0
        elif sign == "D":
            ok &= values[:, column] < 0
    return ok


def outcome_columns(signs: str, condition_days: int) -> list[int]:
    """Sonuca giren günler: koşuldan sonraki U/D işaretli günler (A sonuca dahil değil)."""
    return [i for i in range(condition_days, len(signs)) if signs[i] != "A"]


def week_sequence(weeks: pd.DataFrame, signs: str, condition_days: int) -> dict:
    """Koşul (ilk k gün) gerçekleşen haftalarda sonuç günlerinin (k'dan sonraki U/D günleri)
    bileşik getirisi; A günleri sonuca girmez (docs/patterns.md)."""
    values = weeks.to_numpy(dtype=float).reshape(len(weeks), len(WEEKDAYS))
    outcome_signs = signs[condition_days:]
    condition = _matches(values[:, :condition_days], signs[:condition_days])
    cols = outcome_columns(signs, condition_days)
    outcome = pd.Series(np.prod(1 + values[:, cols], axis=1) - 1, index=weeks.index)
    full = condition & _matches(values[:, condition_days:], outcome_signs)
    ups, downs = outcome_signs.count("U"), outcome_signs.count("D")
    direction = 1 if ups and not downs else -1 if downs and not ups else 0
    stats = comparison(outcome[condition], outcome, outcome[~condition], direction)
    return stats | {
        "n_weeks": len(weeks),
        "n_condition": int(condition.sum()),
        "n_full_pattern": int(full.sum()),
        "expected_direction": direction,
        "condition_weeks": list(weeks.index[condition]),
    }


# --- c) Ardışık düşüş sonrası ---------------------------------------------------------------
def forward_compound(returns: pd.Series, days: int, limit: pd.Timestamp) -> pd.Series:
    """t+1..t+days bileşik getiri; ufuk `limit`i (dönem sonu) aşarsa NaN."""
    values = returns.to_numpy()
    out = np.full(len(values), np.nan)
    last = returns.index.searchsorted(limit, side="right") - 1
    for i in range(len(values)):
        if i + days <= last:
            window = values[i + 1 : i + days + 1]
            if not np.isnan(window).any():
                out[i] = np.prod(1 + window) - 1
    return pd.Series(out, index=returns.index)


def streak_events(returns: pd.Series, n: int, direction: str = "down") -> pd.Series:
    """n. ardışık düşüş (`down`) ya da yükseliş (`up`, getiri > 0) günü; her seride bir olay."""
    if direction not in ("down", "up"):
        raise ValueError(f"direction {direction!r}: down | up")
    moves = (returns < 0 if direction == "down" else returns > 0).astype(int)
    run = moves.groupby((moves == 0).cumsum()).cumsum()
    return run == n


def event_study(
    returns: pd.Series, events: pd.Series, days: int, start, end, direction: int = 1
) -> dict:
    """Olay sonrası `days` günlük bileşik getiri vs tüm günler (dönem içinde). direction: beklenen
    yön (1 yükseliş, -1 düşüş: yükseliş serisi sonrası dönüş)."""
    forward = forward_compound(returns, days, pd.Timestamp(end)).loc[start:end]
    mask = events.reindex(forward.index).fillna(False).astype(bool)
    return comparison(forward[mask], forward, forward[~mask], direction) | {
        "n_events": int(mask.sum()),
        "n_incomplete": int((mask & forward.isna()).sum()),
        "event_dates": list(forward.index[mask]),
    }


def large_move_events(returns: pd.Series, threshold: float) -> pd.Series:
    """Günlük getirisi -threshold'un altında (veya eşit) olan günler."""
    return returns <= -threshold


def stability(
    in_sample: tuple[float | None, float | None],
    out_sample: tuple[float | None, float | None] | None,
) -> str | None:
    """(etki, p) çiftlerinden: stable | weakened | reversed | not_significant (docs/patterns.md)."""
    effect_in, p_in = in_sample
    if effect_in is None or p_in is None or p_in >= SIGNIFICANCE:
        return "not_significant"
    if out_sample is None:
        return None
    effect_out, p_out = out_sample
    if effect_out is None or np.sign(effect_out) != np.sign(effect_in):
        return "reversed"
    return "stable" if p_out is not None and p_out < SIGNIFICANCE else "weakened"
