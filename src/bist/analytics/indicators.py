"""Teknik indikatörler (saf fonksiyonlar). Formüller: docs/indicators.md.

Tüm indikatörler nedenseldir: t günündeki değer yalnız t ve öncesindeki
fiyatlarla hesaplanır (look-ahead yok; testlerle denetlenir).

Fiyat tabanı düzeltilmiş OHLC'dir (`adjusted_ohlc`): open/high/low/close,
adj_close / close oranıyla ölçeklenir. Böylece temettü ve bölünme günlerindeki
fiyat boşlukları sahte sinyal (ör. Bollinger alt bant dokunuşu) üretmez.

Ichimoku: t günündeki bulut (senkou A/B), t-26 gününe kadarki veriyle
hesaplanmış değerdir (26 gün ileri kaydırma). Chikou span KULLANILMAZ:
t günündeki değeri t+26 gününün fiyatıdır, yani geleceği kullanır.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

INDICATORS = ("sma", "ema", "rsi", "macd", "bollinger", "atr", "kama", "supertrend", "ichimoku")


@dataclass(frozen=True)
class IndicatorParams:
    """Varsayılan indikatör parametreleri (tek yer)."""

    sma_periods: tuple[int, ...] = (20, 50)
    ema_period: int = 20
    rsi_period: int = 14
    macd_fast: int = 12
    macd_slow: int = 26
    macd_signal: int = 9
    bb_period: int = 20
    bb_std: float = 2.0
    atr_period: int = 14
    kama_period: int = 10
    kama_fast: int = 2
    kama_slow: int = 30
    supertrend_period: int = 10
    supertrend_multiplier: float = 3.0
    ichimoku_tenkan: int = 9
    ichimoku_kijun: int = 26
    ichimoku_senkou_b: int = 52

    def as_dict(self) -> dict:
        return asdict(self)


DEFAULTS = IndicatorParams()


def warmup_bars(indicator: str, p: IndicatorParams = DEFAULTS) -> int:
    """İndikatörün ilk geçerli değeri için gereken gözlem sayısı."""
    return {
        "sma": max(p.sma_periods),
        "ema": p.ema_period,
        "rsi": p.rsi_period + 1,
        "macd": p.macd_slow + p.macd_signal - 1,
        "bollinger": p.bb_period,
        "atr": p.atr_period,
        "kama": p.kama_period,
        "supertrend": p.supertrend_period,
        "ichimoku": p.ichimoku_senkou_b + p.ichimoku_kijun,
    }[indicator]


def adjusted_ohlc(frame: pd.DataFrame) -> pd.DataFrame:
    """open/high/low/close'u adj_close / close oranıyla ölçekler (temettü ve bölünme düzeltmeli)."""
    factor = frame["adj_close"] / frame["close"]
    out = frame[["open", "high", "low", "close"]].mul(factor, axis=0)
    out["volume"] = frame.get("volume", np.nan)
    return out


def _seeded_smoothing(values: pd.Series, period: int, alpha: float) -> pd.Series:
    """Üstel yumuşatma; ilk değer ilk `period` geçerli gözlemin ortalamasıdır (SMA tohum)."""
    data = values.to_numpy(dtype=float)
    out = np.full(len(data), np.nan)
    valid = np.flatnonzero(~np.isnan(data))
    if len(valid) < period:
        return pd.Series(out, index=values.index)
    first = valid[0]
    seed = first + period - 1
    out[seed] = data[first : seed + 1].mean()
    for i in range(seed + 1, len(data)):
        out[i] = out[i - 1] + alpha * (data[i] - out[i - 1])
    return pd.Series(out, index=values.index)


def sma(close: pd.Series, period: int) -> pd.Series:
    return close.rolling(period).mean()


def ema(close: pd.Series, period: int) -> pd.Series:
    """EMA, alpha = 2/(n+1), ilk n gözlemin SMA'sıyla tohumlanır."""
    return _seeded_smoothing(close, period, 2 / (period + 1))


def wilder(values: pd.Series, period: int) -> pd.Series:
    """Wilder yumuşatması: alpha = 1/n, SMA tohumlu (RSI ve ATR)."""
    return _seeded_smoothing(values, period, 1 / period)


def rsi(close: pd.Series, period: int = DEFAULTS.rsi_period) -> pd.Series:
    """RSI (Wilder): 100 - 100 / (1 + ortalama kazanç / ortalama kayıp)."""
    delta = close.diff()
    gain = wilder(delta.clip(lower=0).where(delta.notna()), period)
    loss = wilder((-delta).clip(lower=0).where(delta.notna()), period)
    rs = gain / loss
    value = 100 - 100 / (1 + rs)
    return value.where(loss != 0, 100.0).where(gain.notna())


def macd(
    close: pd.Series,
    fast: int = DEFAULTS.macd_fast,
    slow: int = DEFAULTS.macd_slow,
    signal: int = DEFAULTS.macd_signal,
) -> pd.DataFrame:
    line = ema(close, fast) - ema(close, slow)
    signal_line = ema(line, signal)
    return pd.DataFrame({"macd": line, "macd_signal": signal_line, "macd_hist": line - signal_line})


def bollinger(
    close: pd.Series, period: int = DEFAULTS.bb_period, n_std: float = DEFAULTS.bb_std
) -> pd.DataFrame:
    """Bollinger bantları (popülasyon std, ddof=0), %b ve bant genişliği."""
    middle = close.rolling(period).mean()
    std = close.rolling(period).std(ddof=0)
    upper, lower = middle + n_std * std, middle - n_std * std
    return pd.DataFrame(
        {
            "bb_middle": middle,
            "bb_upper": upper,
            "bb_lower": lower,
            "bb_percent_b": (close - lower) / (upper - lower),
            "bb_bandwidth": (upper - lower) / middle,
        }
    )


def true_range(ohlc: pd.DataFrame) -> pd.Series:
    """Gerçek aralık; ilk gün high - low."""
    previous = ohlc["close"].shift(1)
    ranges = pd.concat(
        [
            ohlc["high"] - ohlc["low"],
            (ohlc["high"] - previous).abs(),
            (ohlc["low"] - previous).abs(),
        ],
        axis=1,
    )
    return ranges.max(axis=1)


def atr(ohlc: pd.DataFrame, period: int = DEFAULTS.atr_period) -> pd.Series:
    """Ortalama gerçek aralık (Wilder)."""
    return wilder(true_range(ohlc), period)


def kama(
    close: pd.Series,
    period: int = DEFAULTS.kama_period,
    fast: int = DEFAULTS.kama_fast,
    slow: int = DEFAULTS.kama_slow,
) -> pd.Series:
    """Kaufman uyarlamalı ortalama. Tohum: KAMA[n-1] = close[n-1]."""
    data = close.to_numpy(dtype=float)
    out = np.full(len(data), np.nan)
    if len(data) <= period:
        return pd.Series(out, index=close.index)
    change = np.abs(close - close.shift(period)).to_numpy()
    volatility = close.diff().abs().rolling(period).sum().to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        efficiency = np.where(volatility > 0, change / volatility, 0.0)
    fast_sc, slow_sc = 2 / (fast + 1), 2 / (slow + 1)
    smoothing = (efficiency * (fast_sc - slow_sc) + slow_sc) ** 2
    out[period - 1] = data[period - 1]
    for i in range(period, len(data)):
        out[i] = out[i - 1] + smoothing[i] * (data[i] - out[i - 1])
    return pd.Series(out, index=close.index)


def supertrend(
    ohlc: pd.DataFrame,
    period: int = DEFAULTS.supertrend_period,
    multiplier: float = DEFAULTS.supertrend_multiplier,
) -> pd.DataFrame:
    """Supertrend (ATR Wilder). direction: +1 yukarı, -1 aşağı."""
    average = atr(ohlc, period).to_numpy()
    close = ohlc["close"].to_numpy(dtype=float)
    mid = ((ohlc["high"] + ohlc["low"]) / 2).to_numpy()
    basic_upper, basic_lower = mid + multiplier * average, mid - multiplier * average
    n = len(close)
    upper, lower = np.full(n, np.nan), np.full(n, np.nan)
    direction, line = np.full(n, np.nan), np.full(n, np.nan)
    start = np.flatnonzero(~np.isnan(average))
    if len(start):
        i0 = start[0]
        upper[i0], lower[i0], direction[i0] = basic_upper[i0], basic_lower[i0], 1
        line[i0] = lower[i0]
        for i in range(i0 + 1, n):
            upper[i] = (
                basic_upper[i]
                if basic_upper[i] < upper[i - 1] or close[i - 1] > upper[i - 1]
                else upper[i - 1]
            )
            lower[i] = (
                basic_lower[i]
                if basic_lower[i] > lower[i - 1] or close[i - 1] < lower[i - 1]
                else lower[i - 1]
            )
            if close[i] > upper[i - 1]:
                direction[i] = 1
            elif close[i] < lower[i - 1]:
                direction[i] = -1
            else:
                direction[i] = direction[i - 1]
            line[i] = lower[i] if direction[i] == 1 else upper[i]
    index = ohlc.index
    return pd.DataFrame({"supertrend": line, "supertrend_direction": direction}, index=index)


def ichimoku(
    ohlc: pd.DataFrame,
    tenkan: int = DEFAULTS.ichimoku_tenkan,
    kijun: int = DEFAULTS.ichimoku_kijun,
    senkou_b: int = DEFAULTS.ichimoku_senkou_b,
) -> pd.DataFrame:
    """Ichimoku (chikou hariç). Bulut t gününde t-kijun gününe kadarki veriyle hesaplanır."""

    def midpoint(window: int) -> pd.Series:
        return (ohlc["high"].rolling(window).max() + ohlc["low"].rolling(window).min()) / 2

    tenkan_line, kijun_line = midpoint(tenkan), midpoint(kijun)
    return pd.DataFrame(
        {
            "ichimoku_tenkan": tenkan_line,
            "ichimoku_kijun": kijun_line,
            "ichimoku_senkou_a": ((tenkan_line + kijun_line) / 2).shift(kijun),
            "ichimoku_senkou_b": midpoint(senkou_b).shift(kijun),
        }
    )


def compute(
    ohlc: pd.DataFrame, indicators: tuple[str, ...] = INDICATORS, p: IndicatorParams = DEFAULTS
) -> pd.DataFrame:
    """Seçili indikatörleri tek tabloda hesaplar (kolon adları docs/indicators.md)."""
    close = ohlc["close"]
    parts: list[pd.DataFrame | pd.Series] = []
    for name in indicators:
        if name == "sma":
            parts += [sma(close, n).rename(f"sma_{n}") for n in p.sma_periods]
        elif name == "ema":
            parts.append(ema(close, p.ema_period).rename(f"ema_{p.ema_period}"))
        elif name == "rsi":
            parts.append(rsi(close, p.rsi_period).rename("rsi"))
        elif name == "macd":
            parts.append(macd(close, p.macd_fast, p.macd_slow, p.macd_signal))
        elif name == "bollinger":
            parts.append(bollinger(close, p.bb_period, p.bb_std))
        elif name == "atr":
            parts.append(atr(ohlc, p.atr_period).rename("atr"))
        elif name == "kama":
            parts.append(kama(close, p.kama_period, p.kama_fast, p.kama_slow).rename("kama"))
        elif name == "supertrend":
            parts.append(supertrend(ohlc, p.supertrend_period, p.supertrend_multiplier))
        elif name == "ichimoku":
            parts.append(ichimoku(ohlc, p.ichimoku_tenkan, p.ichimoku_kijun, p.ichimoku_senkou_b))
        else:
            raise ValueError(f"bilinmeyen indikatör: {name}")
    return pd.concat(parts, axis=1)


def last_change_date(series: pd.Series) -> pd.Timestamp | None:
    """Serinin (NaN olmayan) son değerinin başladığı tarih; değişim yoksa None."""
    clean = series.dropna()
    if clean.empty:
        return None
    changed = clean.ne(clean.shift())
    changed.iloc[0] = False
    return clean.index[changed][-1] if changed.any() else None
