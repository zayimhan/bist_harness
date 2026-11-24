"""Strateji varyantları A–D'nin sinyal maskeleri (saf hesap; tanımlar docs/strategies.md).

Varyantlar iç içedir: A ⊇ B ⊇ C ⊇ D. Belirsiz her koşul (NaN, ısınma, eksik veri) sağlanmadı
sayılır. Bu modül getiri hesaplamaz; fizibilite sayımı (`count_signals`) yalnız maskeleri sayar.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

from bist.analytics import events as ev
from bist.analytics import levels as lv
from bist.analytics.calendar_patterns import holm

VARIANTS = ("variant_a", "variant_b", "variant_c", "variant_d")


@dataclass(frozen=True)
class VariantParams:
    """strategies_v1 sabitleri; gevşetme sırası yalnız support_atr ve lag_threshold'u değiştirir."""

    trend_sma: int = 50
    trend_days: int = 5  # SMA50_t > SMA50_{t-5}
    min_volume_ratio: float = 1.0
    support_window: int = 252  # destek seviyeleri: 1 yıllık pencere (levels.md)
    support_atr: float = 0.5  # gevşetme (1): 1.0
    lag_window: int = 20
    lag_threshold: float = 0.05  # lag_20 <= -5 puan; gevşetme (2): 0.03
    fx_days: int = 5
    fx_max_change: float = 0.02  # USD/TRY 5 günde <= +%2
    hike_days: int = 20  # son 20 işlem gününde PPK artırımı yok

    def as_dict(self) -> dict:
        return asdict(self)


DEFAULT_VARIANT_PARAMS = VariantParams()
# Önceden yazılmış gevşetme sırası (docs/strategies.md, fizibilite kontrolü).
RELAXATION_STEPS = (
    ("support_atr", 1.0),
    ("lag_threshold", 0.03),
)


def near_support(
    ohlc: pd.DataFrame, atr: pd.Series, p: VariantParams = DEFAULT_VARIANT_PARAMS
) -> pd.Series:
    """Kapanış, t'de bilinen en yakın desteğe p.support_atr x ATR içinde mi (bool).

    t gününün seviyeleri: [t-251, t] penceresinde, sağ penceresi t'de tamamlanmış pivotlar
    (pivot i için i-k >= pencere başı ve i+k <= t), ortalamaya göre kümeleme (0,5 x ATR_t),
    en az 2 dokunuş (levels.md). Destek: kapanışın altındaki seviyeler.
    """
    k = lv.PIVOT_K
    points = lv.pivots(ohlc, k)
    position = {day: i for i, day in enumerate(ohlc.index)}
    points = points.assign(pos=points["date"].map(position)).sort_values(["price", "date"])
    prices = points["price"].to_numpy(float)
    pos = points["pos"].to_numpy(int)
    close = ohlc["close"].to_numpy(float)
    atr_values = atr.to_numpy(float)
    out = np.zeros(len(ohlc), dtype=bool)
    for t in range(len(ohlc)):
        if np.isnan(atr_values[t]) or np.isnan(close[t]):
            continue
        start = max(0, t - p.support_window + 1)
        known = prices[(pos - k >= start) & (pos + k <= t)]  # fiyata göre sıralı kalır
        if len(known) < lv.MIN_TOUCHES:
            continue
        labels = lv.cluster_labels(known, 0.5 * atr_values[t])
        counts = np.bincount(labels)
        means = np.bincount(labels, weights=known) / counts
        supports = means[(counts >= lv.MIN_TOUCHES) & (means < close[t])]
        if len(supports):
            nearest = supports.max()
            out[t] = close[t] <= nearest * (1 + p.support_atr * atr_values[t] / close[t])
    return pd.Series(out, index=ohlc.index)


def technical_flags(
    ohlc: pd.DataFrame,
    values: pd.DataFrame,
    state: pd.DataFrame,
    p: VariantParams = DEFAULT_VARIANT_PARAMS,
) -> pd.DataFrame:
    """A'nın koşulları (bool; NaN -> False). values: indicators.compute, state: events.states."""
    close = ohlc["close"]
    touch = pd.Series(False, index=ohlc.index)
    touch.loc[ev.detect_events(ohlc, values, "bb_lower_touch").index] = True
    sma = close.rolling(p.trend_sma).mean()
    trend = (sma > sma.shift(p.trend_days)).fillna(False)
    volume = (state["volume_ratio"] >= p.min_volume_ratio).fillna(False)
    rsi_low = state["rsi_low"].fillna(False).astype(bool)
    hist = values["macd_hist"]
    macd_up = (hist > hist.shift(1)).fillna(False)
    support = near_support(ohlc, values["atr"], p)
    confirm = rsi_low | macd_up | support
    flags = pd.DataFrame(
        {
            "bb_lower_touch": touch,
            "trend": trend,
            "volume_ok": volume,
            "rsi_low": rsi_low,
            "macd_up": macd_up,
            "near_support": support,
        }
    ).astype(bool)
    flags["variant_a"] = touch & trend & volume & confirm
    return flags


def macro_ok(
    usdtry: pd.Series,
    hike_dates: list[pd.Timestamp],
    days: pd.DatetimeIndex,
    p: VariantParams = DEFAULT_VARIANT_PARAMS,
) -> pd.Series:
    """D.7–D.8: kur şoku yok ve son p.hike_days işlem gününde PPK artırımı yok (bool).

    usdtry takvime yalnız ileri taşınmış olmalıdır (t'ye kadarki son değer); değer yoksa False.
    """
    fx = usdtry.reindex(days)
    change = fx / fx.shift(p.fx_days) - 1
    calm = (change <= p.fx_max_change).fillna(False)
    hikes = pd.Series(0, index=days)
    for day in hike_dates:
        position = days.searchsorted(day)  # karar günü (14:00) veya sonraki ilk işlem günü
        if position < len(days):
            hikes.iloc[position] = 1
    recent = hikes.rolling(p.hike_days, min_periods=1).sum() > 0
    return calm & ~recent


def variant_masks(
    variant_a: pd.Series,
    lag: pd.Series,
    fundamental_ok: pd.Series,
    macro: pd.Series,
    p: VariantParams = DEFAULT_VARIANT_PARAMS,
) -> pd.DataFrame:
    """Bir hissenin dört varyant maskesi; iç içelik kuruluşla garanti edilir (NaN -> False)."""
    index = variant_a.index
    a = variant_a.reindex(index).fillna(False).astype(bool)
    b = a & (lag.reindex(index) <= -p.lag_threshold).fillna(False)
    c = b & fundamental_ok.reindex(index).fillna(False).astype(bool)
    d = c & macro.reindex(index).fillna(False).astype(bool)
    return pd.DataFrame({"variant_a": a, "variant_b": b, "variant_c": c, "variant_d": d})


def count_signals(masks: dict[str, pd.DataFrame], start, end) -> dict[str, int]:
    """Fizibilite: [start, end] içinde varyant başına sinyal sayısı (yalnız sayım, getiri yok)."""
    counts = dict.fromkeys(VARIANTS, 0)
    for frame in masks.values():
        window = frame.loc[start:end]
        for variant in VARIANTS:
            counts[variant] += int(window[variant].sum())
    return counts


# Değerlendirme protokolü (docs/strategies.md): sabit dönemler ve fizibilite eşiği.
DEV_PERIOD = ("2024-01-01", "2025-06-30")
TEST_PERIOD = ("2025-07-01", "2026-09-10")
MIN_SIGNALS = 30
# Fizibilite sonucu (docs/strategies.md, 2026-11-24): iki gevşetme adımı da uygulandı.
# Sonuç hesabı (run_backtest variant_a..variant_d) bu parametrelerle yapılır.
V1_PARAMS = VariantParams(support_atr=1.0, lag_threshold=0.03)


def relax(count, p: VariantParams = DEFAULT_VARIANT_PARAMS) -> dict:
    """Fizibilite: sayım, eşik altında varyant varsa sıradaki gevşetme adımı, yeniden sayım.

    count(p) -> {varyant: sinyal sayısı}; yalnız sayım yapan bir fonksiyon olmalıdır. Adımlar
    tüm varyantlara birlikte ve yalnız RELAXATION_STEPS sırasıyla uygulanır.
    """
    rounds = [{"params": p.as_dict(), "counts": count(p)}]
    applied = []
    for name, value in RELAXATION_STEPS:
        if min(rounds[-1]["counts"].values()) >= MIN_SIGNALS:
            break
        p = VariantParams(**{**p.as_dict(), name: value})
        applied.append({name: value})
        rounds.append({"params": p.as_dict(), "counts": count(p)})
    return {
        "min_signals": MIN_SIGNALS,
        "applied": applied,
        "rounds": rounds,
        "final": p,
        "below_min": [v for v, n in rounds[-1]["counts"].items() if n < MIN_SIGNALS],
    }


def net_return(gross: pd.Series | float, cost: float):
    """Tek işlem net getirisi: giriş ve çıkışta yön başına maliyet (simulate_portfolio gibi)."""
    return (1 - cost) ** 2 * (1 + gross) - 1


def holm_family(p_values: dict[str, float | None], alpha: float) -> dict[str, dict]:
    """Varyantlar tek Holm ailesi: {varyant: {p_holm, significant}} (p yoksa None)."""
    names = list(p_values)
    adjusted = holm([p_values[n] for n in names])
    return {
        n: {"p_holm": a, "significant": None if a is None else bool(a < alpha)}
        for n, a in zip(names, adjusted, strict=True)
    }


def select_best(rows: dict[str, dict], alpha: float) -> dict:
    """strategies_v1 seçim kuralı; rows yalnız TEST dönemi varyant satırlarıdır.

    Uygun: p_holm < alpha ve isabet > taban. Uygunlar arasında en yüksek ortalama net getiri;
    eşitlikte daha basit varyant (VARIANTS sırası). Uygun yoksa best None; aday = en düşük Holm p
    (eşitlikte daha basit), yalnız para piyasası durumunun raporu için.
    """
    order = [v for v in VARIANTS if v in rows]
    eligible = [
        v
        for v in order
        if rows[v]["p_holm"] is not None
        and rows[v]["p_holm"] < alpha
        and rows[v]["hit_rate_pct"] is not None
        and rows[v]["base_hit_rate_pct"] is not None
        and rows[v]["hit_rate_pct"] > rows[v]["base_hit_rate_pct"]
    ]
    if eligible:
        best = max(
            eligible,
            key=lambda v: (_or_low(rows[v]["mean_net_return_pct"]), -order.index(v)),
        )
        return {"best": best, "candidate": best, "eligible": eligible, "reason": None}
    tested = [v for v in order if rows[v]["p_holm"] is not None]
    candidate = min(tested, key=lambda v: (rows[v]["p_holm"], order.index(v))) if tested else None
    return {
        "best": None,
        "candidate": candidate,
        "eligible": [],
        "reason": "test döneminde hiçbir varyant tabanı Holm'a göre aşmadı "
        f"(uygunluk: Holm p < {alpha} ve isabet > taban)",
    }


def _or_low(value: float | None) -> float:
    return float("-inf") if value is None else value
