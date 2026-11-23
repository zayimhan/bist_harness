"""Bilanço açıklaması sonrası fiyat tepkisi (saf hesap; veri okumaz).

Tanımlar (docs/fundamental_change.md):
    - Açıklama günü t0 = raporun `available_from` günü (piyasanın raporu ilk bildiği işlem günü).
    - h günlük getiri = kapanış[t0 + h - 1] / kapanış[t0 - 1] - 1; h = 1 açıklama günüdür.
    - Ufkun son günü takvimde (as_of'a kadar) yoksa değer NaN'dır: ufuk tamamlanmamıştır.
    - Piyasaya göre düzeltilmiş getiri = hisse getirisi - karşılaştırma getirisi
      (basit fark, beta yok).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from bist.analytics.calendar_patterns import welch_p


def window_return(
    closes: pd.DataFrame, t0: pd.Timestamp, horizon: int
) -> tuple[pd.Series, pd.Timestamp | None]:
    """(sembol başına getiri, ufkun son günü). Ufuk takvimi aşıyorsa getiriler NaN, gün None.

    closes: işlem takvimine hizalanmış kapanışlar (index = takvim, as_of'ta biter).
    """
    days = closes.index
    position = days.get_loc(t0)
    last = position + horizon - 1
    if position == 0 or last >= len(days):
        return pd.Series(np.nan, index=closes.columns), None
    return closes.iloc[last] / closes.iloc[position - 1] - 1, days[last]


def peer_median(returns: pd.Series, peers: list[str]) -> float:
    """Grubun diğer üyelerinin medyanı (hissenin kendisi peers'ta yoktur)."""
    values = returns.reindex(peers).dropna()
    return float(values.median()) if len(values) else np.nan


def improvement(current: float, prior: float | None, lower_is_better: bool = False) -> dict:
    """İyileşme: önceki değer verildiyse karşılaştırma, verilmediyse değerin işareti (büyüme)."""
    if pd.isna(current) or (prior is not None and pd.isna(prior)):
        return {"change": np.nan, "improved": None}
    if prior is None:
        return {"change": np.nan, "improved": bool(current > 0)}
    change = current - prior
    return {"change": change, "improved": bool(change < 0 if lower_is_better else change > 0)}


def compare_groups(values: pd.Series, improved: pd.Series) -> dict:
    """İyileşen ve iyileşmeyen olayların ortalaması, sayısı ve Welch t p-değeri."""
    known = improved.dropna().astype(bool)
    data = values.reindex(known.index)
    better, worse = data[known].dropna(), data[~known].dropna()
    return {
        "improved": {"n": len(better), "mean": better.mean() if len(better) else np.nan},
        "not_improved": {"n": len(worse), "mean": worse.mean() if len(worse) else np.nan},
        "welch_p": welch_p(better, worse),
    }
