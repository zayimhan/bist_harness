"""Kur ile hisse getirisi arasındaki haftalık ilişki ve "kur yükselince yükselir" testi (saf hesap).

Tanımlar (docs/macro.md):
    - Haftalık kapanış: haftanın (cuma biten W-FRI) son BIST işlem günü. Kur, BIST takvimine
      yalnız ileri taşınır (son bilinen değer); geriye dolum yoktur.
    - Haftalık getiri: kapanış[w] / kapanış[w-1] - 1.
    - Gecikme 1: kur haftası w, hisse haftası w+1.
    - Yenme: hisse getirisi > karşılaştırma getirisi. Taban oran: tüm haftalardaki yenme oranı.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from bist.analytics.calendar_patterns import binomial_p

WEEK = "W-FRI"


def align_forward(series: pd.Series, calendar: pd.DatetimeIndex) -> pd.Series:
    """Seriyi takvime hizalar: her gün için o güne kadarki son değer (geriye dolum yok)."""
    series = series.dropna().sort_index()
    positions = series.index.searchsorted(calendar, side="right") - 1
    values = np.where(positions >= 0, series.to_numpy()[np.clip(positions, 0, None)], np.nan)
    return pd.Series(values, index=calendar, name=series.name)


def weekly_returns(daily: pd.DataFrame) -> pd.DataFrame:
    """Günlük kapanışlardan haftalık getiriler (index: haftanın son işlem günü)."""
    groups = daily.groupby(daily.index.to_period(WEEK))
    closes = groups.last()
    closes.index = groups.apply(lambda g: g.index[-1])
    return closes.pct_change().iloc[1:]


def correlation(x: pd.Series, y: pd.Series, lag: int = 0) -> tuple[float, int]:
    """(Pearson korelasyonu, n). lag=1: x[w] ile y[w+1]."""
    pair = pd.concat([x, y.shift(-lag)], axis=1).dropna()
    if len(pair) < 3:
        return np.nan, len(pair)
    return float(pair.iloc[:, 0].corr(pair.iloc[:, 1])), len(pair)


def beta(y: pd.Series, x: pd.Series) -> float:
    """y'nin x'e eğimi (OLS): cov(x, y) / var(x)."""
    pair = pd.concat([x, y], axis=1).dropna()
    if len(pair) < 3 or pair.iloc[:, 0].var() == 0:
        return np.nan
    return float(pair.cov().iloc[0, 1] / pair.iloc[:, 0].var())


def threshold_test(fx: pd.Series, outcome: pd.Series, threshold: float, lag: int = 0) -> dict:
    """Kurun eşikten fazla yükseldiği haftalarda sonucun (bool) oranı ve taban oran.

    outcome[w] (ör. hisse XU100'ü yendi mi) lag hafta sonra okunur. p: tek taraflı binom
    (oran > taban). Taban: sonucun bilindiği tüm haftalar.
    """
    shifted = outcome.shift(-lag)
    known = shifted.dropna().astype(bool)
    flagged = fx.reindex(known.index) > threshold
    hits = known[flagged]
    base = float(known.mean()) if len(known) else np.nan
    rate = float(hits.mean()) if len(hits) else np.nan
    return {
        "n": int(len(hits)),
        "successes": int(hits.sum()),
        "rate": rate,
        "base_rate": base,
        "n_base": int(len(known)),
        "p_value": binomial_p(int(hits.sum()), len(hits), base, "greater"),
    }
