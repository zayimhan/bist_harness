"""Sektör-göreli getiri ve geride kalma (lag) ölçüleri. Tanımlar: docs/relative.md.

Saf fonksiyonlar. Fiyatlar düzeltilmiş kapanıştır (adj_close). Pencere, ortak işlem
takviminin gün sayısıdır: ret_w(t) = C(t) / C(t - w işlem günü) - 1. Bir üyenin o gün
verisi yoksa, o güne kadarki son kapanışı kullanılır (yalnız uç noktalar için;
seriye sahte gün eklenmez ve eksik gün sayılıp raporlanır).

lag_w(hisse) = ret_w(hisse) - medyan(ret_w(grubun DİĞER üyeleri)). Hisse kendi
grubunun medyanına girmez; aksi halde özellikle küçük gruplarda kendi getirisi
medyanı kendine çeker ve geride kalma olduğundan küçük görünür.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

MIN_HISTORY = 60  # Yüzdelik dilim ve z-skoru için gereken en az tarihsel lag gözlemi


def aligned_closes(closes: dict[str, pd.Series], calendar: pd.DatetimeIndex) -> pd.DataFrame:
    """Takvim günü x sembol: o güne kadarki son kapanış (gün öncesi veri yoksa NaN)."""
    frame = {}
    for symbol, series in closes.items():
        series = series.dropna().sort_index()
        positions = series.index.searchsorted(calendar, side="right") - 1
        values = np.where(positions >= 0, series.to_numpy()[np.clip(positions, 0, None)], np.nan)
        frame[symbol] = values
    return pd.DataFrame(frame, index=calendar)


def missing_days(closes: dict[str, pd.Series], calendar: pd.DatetimeIndex) -> dict[str, list]:
    """Takvimde olup sembolün serisinde olmayan günler (sembolün ilk gününden sonra)."""
    out = {}
    for symbol, series in closes.items():
        series = series.dropna()
        if series.empty:
            out[symbol] = list(calendar)
            continue
        expected = calendar[calendar >= series.index.min()]
        out[symbol] = list(expected.difference(series.index))
    return out


def window_returns(aligned: pd.DataFrame, window: int) -> pd.DataFrame:
    """ret_w(t) = C(t) / C(t - w işlem günü) - 1 (her takvim günü için)."""
    return aligned / aligned.shift(window) - 1


def lag_vs_others(returns: pd.DataFrame) -> pd.DataFrame:
    """Her sembol için ret - medyan(diğer üyelerin ret'i); diğerlerinin hepsi NaN ise NaN."""
    lags = {}
    for symbol in returns.columns:
        others = returns.drop(columns=symbol)
        lags[symbol] = returns[symbol] - others.median(axis=1, skipna=True)
    return pd.DataFrame(lags, index=returns.index)


def group_median(returns: pd.DataFrame) -> pd.Series:
    """Tüm üyelerin medyan getirisi (bilgi amaçlı)."""
    return returns.median(axis=1, skipna=True)


def history_position(history: pd.Series, current: float) -> dict:
    """Güncel değerin kendi geçmişine göre yüzdelik dilimi ve z-skoru.

    history: güncel gün dahil, as_of'a kadarki tüm geçerli lag değerleri.
    Yüzdelik dilim = geçmişte güncel değere eşit ya da küçük gözlemlerin payı.
    Gözlem MIN_HISTORY'den azsa değerler None döner.
    """
    clean = history.dropna()
    n = len(clean)
    if n < MIN_HISTORY or pd.isna(current):
        return {"n": n, "percentile": None, "zscore": None}
    std = clean.std(ddof=1)
    return {
        "n": n,
        "percentile": float((clean <= current).mean()),
        "zscore": float((current - clean.mean()) / std) if std > 0 else None,
    }


def ranking(lags: pd.Series) -> list[str]:
    """Lider -> geride kalan sırası: lag azalan; eşitlikte alfabetik. NaN'lar sonda."""
    frame = pd.DataFrame({"symbol": lags.index, "lag": lags.to_numpy()})
    frame["missing"] = frame["lag"].isna()
    frame = frame.sort_values(["missing", "lag", "symbol"], ascending=[True, False, True])
    return frame["symbol"].tolist()


def laggard(lags: pd.Series) -> str | None:
    """En düşük lag; eşitlikte alfabetik ilk."""
    clean = lags.dropna()
    if clean.empty:
        return None
    lowest = clean[clean == clean.min()]
    return sorted(lowest.index)[0]
