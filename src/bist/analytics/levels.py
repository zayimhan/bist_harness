"""Destek ve direnç seviyeleri: onaylanmış pivotlar, kümeleme, dokunuş ve güç (saf hesap).

Tanımlar (docs/levels.md):
    - Pivot tepe (düşük): high (low), [t-k, t+k] penceresindeki en yüksek (en düşük) değerdir.
      Sağ pencere serinin sonunda (as_of) kesilir: son k gün pivot olamaz, yani pivot ancak
      k gün sonra onaylanır ve gelecekteki tepe/diplerden etkilenmez.
    - Küme: pivotlar fiyata göre sıralanır; pivot, mevcut kümenin ortalamasına tolerans
      içindeyse o kümeye girer, değilse yeni küme açar (ortalamaya göre katılım zincirleme
      kaymayı önler).
    - Dokunuş = kümeye giren pivot. Pivot olmayan yakın günler sayılmaz.
    - Güç (işaretli): dokunuştan sonraki h günlük kapanış getirisi; pivot dipte (destek
      dokunuşu) getiri, pivot tepede (direnç dokunuşu) getirinin eksisi. Pozitif = seviye
      çalıştı. Yalnız ufku serinin içinde tamamlanan dokunuşlar sayılır.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from bist.analytics.events import forward_outcomes

PIVOT_K = 5  # pivot penceresi: her iki yanda 5 işlem günü
MIN_TOUCHES = 2  # seviye için en az dokunuş
STRENGTH_HORIZON = 5


def pivots(ohlc: pd.DataFrame, k: int = PIVOT_K) -> pd.DataFrame:
    """Onaylanmış pivotlar: kolonlar date, kind ("high" | "low"), price, direction (+1 dip)."""
    high, low = ohlc["high"].to_numpy(float), ohlc["low"].to_numpy(float)
    rows = []
    for i in range(k, len(ohlc) - k):  # sağ pencere eksikse (son k gün) pivot yok
        window = slice(i - k, i + k + 1)
        if high[i] == np.nanmax(high[window]):
            rows.append((ohlc.index[i], "high", high[i], -1))
        if low[i] == np.nanmin(low[window]):
            rows.append((ohlc.index[i], "low", low[i], 1))
    return pd.DataFrame(rows, columns=["date", "kind", "price", "direction"])


def cluster_labels(prices: np.ndarray, tolerance: float) -> np.ndarray:
    """Fiyata göre sıralı dizide küme numaraları: ortalamaya tolerans içindeyse katılır."""
    labels = np.empty(len(prices), dtype=int)
    label, total, count = -1, 0.0, 0
    for i, price in enumerate(prices):
        if count and abs(price - total / count) <= tolerance:
            total, count = total + price, count + 1
        else:
            label, total, count = label + 1, float(price), 1
        labels[i] = label
    return labels


def cluster(points: pd.DataFrame, tolerance: float) -> list[pd.DataFrame]:
    """Fiyata göre sıralı pivotları ortalamaya tolerans içinde katılımla kümeler."""
    ordered = points.sort_values(["price", "date"])
    labels = cluster_labels(ordered["price"].to_numpy(float), tolerance)
    return [ordered[labels == g].sort_values("date") for g in range(labels.max(initial=-1) + 1)]


def touch_strength(
    close: pd.Series, touches: pd.DataFrame, atr_pct: pd.Series, h: int = STRENGTH_HORIZON
) -> pd.Series:
    """Dokunuş başına işaretli h günlük getiri (pozitif = seviye çalıştı); tamamlanmayan NaN."""
    events = pd.Series(touches["direction"].to_numpy(), index=pd.DatetimeIndex(touches["date"]))
    outcomes = forward_outcomes(close, events, atr_pct, horizons=(h,))
    if outcomes.empty:
        return pd.Series(dtype=float)
    return outcomes[f"ret_{h}"] * outcomes["direction"]


def levels(
    ohlc: pd.DataFrame, tolerance: float, atr_pct: pd.Series, k: int = PIVOT_K
) -> list[dict]:
    """En az MIN_TOUCHES dokunuşlu seviyeler (fiyata göre artan)."""
    found = []
    for group in cluster(pivots(ohlc, k), tolerance):
        if len(group) < MIN_TOUCHES:
            continue
        strength = touch_strength(ohlc["close"], group, atr_pct).dropna()
        found.append(
            {
                "level": float(group["price"].mean()),
                "touches": len(group),
                "touch_dates": list(group["date"]),
                "last_touch": group["date"].max(),
                "strength_mean": float(strength.mean()) if len(strength) else np.nan,
                "strength_n": len(strength),
            }
        )
    return sorted(found, key=lambda x: x["level"])
