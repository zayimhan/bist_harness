"""Teknik dönüş olayları: tespit, olay anındaki durum, ileri getiriler ve istatistikler.

Saf fonksiyonlar; tanımlar ve gerekçeler docs/events.md'de. Look-ahead önlemleri:
    - Olaylar ve durum kaydı yalnız t ve öncesindeki veriyle hesaplanır
      (rsi_trough olayı t-1'deki dibin t gününde teyidiyle oluşur; "yerel dip"
      için geleceğe bakılmaz).
    - İleri getiriler yalnız ölçüm içindir; t+h verisi yoksa olay o ufuk için
      tamamlanmamış sayılır ve istatistiğe girmez.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd
from scipy.stats import binomtest

DEFAULT_HORIZONS = (1, 3, 5, 10)
PRIMARY_HORIZON = 5  # p-değeri ve örtüşme bu ufukta raporlanır
UP, DOWN = 1, -1

# Olay -> beklenen yön (bb_middle_test'te olay başına belirlenir: 0)
EVENT_DIRECTIONS = {
    "bb_lower_touch": UP,
    "bb_middle_test": 0,
    "bb_upper_touch": DOWN,
    "rsi_trough": UP,
    "rsi_peak": DOWN,
    "supertrend_flip_up": UP,
    "supertrend_flip_down": DOWN,
    "kama_cross_up": UP,
    "kama_cross_down": DOWN,
    "cloud_breakout_up": UP,
    "cloud_breakout_down": DOWN,
}
CONDITIONS = (
    "rsi_low",
    "rsi_high",
    "high_volume",
    "supertrend_up",
    "supertrend_down",
    "above_cloud",
    "in_cloud",
    "below_cloud",
    "kama_rising",
    "kama_flat",
    "kama_falling",
    "market_up",
    "market_down",
    "high_vol",
    "low_vol",
    "macd_hist_rising",  # bist-ft2 (2026-11-29): hist_t > hist_{t-1}
    "macd_hist_falling",
)


@dataclass(frozen=True)
class EventParams:
    """Olay ve koşul tanımlarının parametreleri (tek yer)."""

    rsi_low: float = 35.0  # rsi_trough olayı ve rsi_low koşulu eşiği
    rsi_high: float = 65.0  # rsi_peak olayı ve rsi_high koşulu eşiği
    extreme_window: int = 5  # RSI en düşük/en yüksek penceresi (gün)
    middle_side_days: int = 5  # bb_middle_test: önceki kapanışların aynı tarafta olduğu gün sayısı
    volume_median_window: int = 20  # volume_ratio paydası: önceki n günün medyanı
    high_volume_ratio: float = 1.5
    kama_slope_days: int = 5
    kama_flat_slope: float = 0.005  # |KAMA eğimi| < %0,5 -> kama_flat
    market_sma: int = 50  # XU100 rejimi: kapanış SMA50 üstünde/altında

    def as_dict(self) -> dict:
        return asdict(self)


DEFAULT_EVENT_PARAMS = EventParams()


# --- Durum kaydı ---------------------------------------------------------------
def states(
    ohlc: pd.DataFrame,
    values: pd.DataFrame,
    market_close: pd.Series | None,
    p: EventParams = DEFAULT_EVENT_PARAMS,
) -> pd.DataFrame:
    """Her gün için olay anı durumu (yalnız t ve öncesi). Kolonlar docs/events.md."""
    close, rsi = ohlc["close"], values["rsi"]
    volume = ohlc["volume"]
    prior_median = volume.shift(1).rolling(p.volume_median_window).median()
    volume_ratio = volume / prior_median.where(prior_median > 0)
    top = values[["ichimoku_senkou_a", "ichimoku_senkou_b"]].max(axis=1, skipna=False)
    bottom = values[["ichimoku_senkou_a", "ichimoku_senkou_b"]].min(axis=1, skipna=False)
    cloud = np.select(
        [close > top, close < bottom, top.notna() & bottom.notna()],
        ["above", "below", "inside"],
        default=None,
    )
    slope = values["kama"] / values["kama"].shift(p.kama_slope_days) - 1
    kama_state = np.select(
        [slope.abs() < p.kama_flat_slope, slope > 0, slope < 0],
        ["flat", "rising", "falling"],
        default=None,
    )
    atr_pct = values["atr"] / close
    vol_regime = np.select(
        [atr_pct > atr_pct.expanding().median(), atr_pct.notna()], ["high", "low"], default=None
    )
    direction = values["supertrend_direction"]
    hist = values["macd_hist"]
    hist_change = hist - hist.shift(1)  # yalnız t ve t-1 (look-ahead yok)
    macd_state = np.select(
        [hist_change > 0, hist_change < 0, hist_change.notna()],
        ["rising", "falling", "flat"],
        default=None,
    )
    known_rsi = rsi.notna()
    rsi_low = (rsi == rsi.rolling(p.extreme_window).min()) & (rsi <= p.rsi_low)
    rsi_high = (rsi == rsi.rolling(p.extreme_window).max()) & (rsi >= p.rsi_high)
    frame = pd.DataFrame(
        {
            "rsi": rsi,
            "rsi_low": rsi_low.astype("boolean").where(known_rsi, pd.NA),
            "rsi_high": rsi_high.astype("boolean").where(known_rsi, pd.NA),
            "volume_ratio": volume_ratio,
            "supertrend": np.select([direction > 0, direction < 0], ["up", "down"], default=None),
            "cloud_position": cloud,
            "kama_slope": slope,
            "kama_state": kama_state,
            "atr_pct": atr_pct,
            "vol_regime": vol_regime,
            "macd_hist_state": macd_state,
        },
        index=ohlc.index,
    )
    frame["market_regime"] = None
    if market_close is not None:
        sma = market_close.rolling(p.market_sma).mean()
        regime = pd.Series(
            np.select([market_close > sma, market_close <= sma], ["up", "down"], default=None),
            index=market_close.index,
        )
        frame["market_regime"] = regime.reindex(frame.index, method="ffill")
    return frame


# Kategorik durum koşulları: koşul -> (durum kolonu, değer)
_STATE_CONDITIONS = {
    "supertrend_up": ("supertrend", "up"),
    "supertrend_down": ("supertrend", "down"),
    "above_cloud": ("cloud_position", "above"),
    "in_cloud": ("cloud_position", "inside"),
    "below_cloud": ("cloud_position", "below"),
    "kama_rising": ("kama_state", "rising"),
    "kama_flat": ("kama_state", "flat"),
    "kama_falling": ("kama_state", "falling"),
    "market_up": ("market_regime", "up"),
    "market_down": ("market_regime", "down"),
    "high_vol": ("vol_regime", "high"),
    "low_vol": ("vol_regime", "low"),
    "macd_hist_rising": ("macd_hist_state", "rising"),
    "macd_hist_falling": ("macd_hist_state", "falling"),
}


def condition_flags(state: pd.DataFrame, p: EventParams = DEFAULT_EVENT_PARAMS) -> pd.DataFrame:
    """Koşul sözlüğü: gün x koşul, True/False/NA (bilinmiyor)."""

    def flag(mask: pd.Series, known: pd.Series) -> pd.Series:
        values = pd.Series(mask.fillna(False).astype(bool), index=state.index, dtype="boolean")
        return values.where(known, pd.NA)

    ratio = state["volume_ratio"]
    flags = {
        "rsi_low": flag(state["rsi_low"], state["rsi_low"].notna()),
        "rsi_high": flag(state["rsi_high"], state["rsi_high"].notna()),
        "high_volume": flag(ratio >= p.high_volume_ratio, ratio.notna()),
    }
    for name, (column, value) in _STATE_CONDITIONS.items():
        flags[name] = flag(state[column] == value, state[column].notna())
    return pd.DataFrame(flags)[list(CONDITIONS)]


# --- Olay tespiti -----------------------------------------------------------------
def _first_days(mask: pd.Series) -> pd.Series:
    """Ardışık True günlerinden yalnız ilki."""
    mask = mask.fillna(False).astype(bool)
    return mask & ~mask.shift(1, fill_value=False)


def detect_events(
    ohlc: pd.DataFrame,
    values: pd.DataFrame,
    event_type: str,
    p: EventParams = DEFAULT_EVENT_PARAMS,
) -> pd.Series:
    """Olay günleri ve yönleri (+1 yükseliş, -1 düşüş beklentisi). Tanımlar docs/events.md."""
    if event_type not in EVENT_DIRECTIONS:
        raise ValueError(f"bilinmeyen olay: {event_type}")
    close, high, low = ohlc["close"], ohlc["high"], ohlc["low"]
    previous = close.shift(1)
    direction = pd.Series(EVENT_DIRECTIONS[event_type], index=ohlc.index)

    if event_type == "bb_lower_touch":
        mask = _first_days(low <= values["bb_lower"])
    elif event_type == "bb_upper_touch":
        mask = _first_days(high >= values["bb_upper"])
    elif event_type == "bb_middle_test":
        middle = values["bb_middle"]
        crosses = (low <= middle) & (high >= middle)
        n = p.middle_side_days
        above = (close > middle).astype(float).shift(1).rolling(n).min() == 1
        below = (close < middle).astype(float).shift(1).rolling(n).min() == 1
        mask = _first_days(crosses) & (above | below)
        direction = pd.Series(np.where(above, UP, DOWN), index=ohlc.index)
    elif event_type in ("rsi_trough", "rsi_peak"):
        rsi = values["rsi"]
        before = rsi.shift(1)
        window = before.rolling(p.extreme_window)
        if event_type == "rsi_trough":
            mask = (before == window.min()) & (before <= p.rsi_low) & (rsi > before)
        else:
            mask = (before == window.max()) & (before >= p.rsi_high) & (rsi < before)
    elif event_type.startswith("supertrend_flip"):
        trend = values["supertrend_direction"]
        target = UP if event_type.endswith("up") else DOWN
        mask = (trend == target) & (trend.shift(1) == -target)
    elif event_type.startswith("kama_cross"):
        kama = values["kama"]
        if event_type.endswith("up"):
            mask = (previous <= kama.shift(1)) & (close > kama)
        else:
            mask = (previous >= kama.shift(1)) & (close < kama)
    else:  # cloud_breakout_up / down
        span = values[["ichimoku_senkou_a", "ichimoku_senkou_b"]]
        top, bottom = span.max(axis=1, skipna=False), span.min(axis=1, skipna=False)
        if event_type.endswith("up"):
            mask = (previous <= top.shift(1)) & (close > top)
        else:
            mask = (previous >= bottom.shift(1)) & (close < bottom)
    mask = mask.fillna(False).astype(bool)
    return direction[mask].astype(int)


# --- İleri getiriler ----------------------------------------------------------------
def forward_outcomes(
    close: pd.Series,
    events: pd.Series,
    atr_pct: pd.Series,
    horizons: tuple[int, ...] = DEFAULT_HORIZONS,
) -> pd.DataFrame:
    """Olay başına ret_h, mfe_h (kapanış bazlı, lehte pozitif), strength_h, complete_h.

    t+h serinin son gününden sonraysa o ufuk tamamlanmamıştır (değerler NaN).
    """
    prices = close.to_numpy(dtype=float)
    positions = close.index.get_indexer(events.index)
    rows = []
    for position, direction in zip(positions, events.to_numpy(), strict=True):
        row = {"position": position, "direction": direction}
        base = prices[position]
        for h in horizons:
            complete = position + h < len(prices)
            row[f"complete_{h}"] = complete
            if not complete:
                row[f"ret_{h}"] = row[f"mfe_{h}"] = np.nan
                continue
            path = prices[position + 1 : position + h + 1]
            row[f"ret_{h}"] = prices[position + h] / base - 1
            row[f"mfe_{h}"] = path.max() / base - 1 if direction > 0 else 1 - path.min() / base
        rows.append(row)
    out = pd.DataFrame(rows, index=events.index)
    if out.empty:
        return out
    scale = atr_pct.reindex(events.index)
    for h in horizons:
        out[f"strength_{h}"] = out["direction"] * out[f"ret_{h}"] / scale
    return out


def all_days_outcomes(
    close: pd.Series,
    atr_pct: pd.Series,
    days: pd.DatetimeIndex,
    direction: int,
    horizons: tuple[int, ...] = DEFAULT_HORIZONS,
) -> pd.DataFrame:
    """Taban oran: penceredeki her işlem günü verilen yönde sahte olay sayılır."""
    return forward_outcomes(close, pd.Series(direction, index=days), atr_pct, horizons)


# --- İstatistikler ----------------------------------------------------------------
def horizon_stats(outcomes: pd.DataFrame, h: int) -> dict:
    """Tek ufuk için ham istatistikler (yuvarlanmamış)."""
    if outcomes.empty:
        return {
            "n": 0,
            "n_incomplete": 0,
            "success_ret": 0,
            "success_mfe": 0,
            "success_rate_ret": None,
            "success_rate_mfe": None,
            "mean_return": None,
            "median_return": None,
            "mean_strength": None,
            "median_strength": None,
        }
    done = outcomes[outcomes[f"complete_{h}"]]
    directed = done["direction"] * done[f"ret_{h}"]
    n = len(done)
    success_ret = int((directed > 0).sum())
    success_mfe = int((done[f"mfe_{h}"] > 0).sum())
    return {
        "n": n,
        "n_incomplete": int((~outcomes[f"complete_{h}"]).sum()),
        "success_ret": success_ret,
        "success_mfe": success_mfe,
        "success_rate_ret": success_ret / n if n else None,
        "success_rate_mfe": success_mfe / n if n else None,
        "mean_return": done[f"ret_{h}"].mean() if n else None,
        "median_return": done[f"ret_{h}"].median() if n else None,
        "mean_strength": done[f"strength_{h}"].mean() if n else None,
        "median_strength": done[f"strength_{h}"].median() if n else None,
    }


def baseline_rate(baselines: dict[int, pd.DataFrame], outcomes: pd.DataFrame, h: int) -> dict:
    """Olayların yön dağılımına göre ağırlıklı taban istatistikleri (başarı oranı, ort. getiri).

    baselines: yön (+1/-1) -> o yöndeki tüm-gün sonuçları.
    """
    done = outcomes[outcomes[f"complete_{h}"]] if not outcomes.empty else outcomes
    weights = (
        done["direction"].value_counts(normalize=True)
        if len(done)
        else pd.Series({d: 1.0 / len(baselines) for d in baselines})
    )
    rate = mean = 0.0
    n = 0
    for direction, weight in weights.items():
        stats = horizon_stats(baselines[direction], h)
        if not stats["n"]:
            return {"n": 0, "success_rate_ret": None, "mean_return": None}
        rate += weight * stats["success_rate_ret"]
        mean += weight * stats["mean_return"]
        n = max(n, stats["n"])
    return {"n": n, "success_rate_ret": rate, "mean_return": mean}


def binomial_p_value(successes: int, n: int, base_rate: float | None) -> float | None:
    """Tek taraflı binom testi (başarı oranı > taban oran); hesaplanamıyorsa None."""
    if not n or base_rate is None or not 0 < base_rate < 1:
        return None
    return float(binomtest(successes, n, base_rate, alternative="greater").pvalue)


def overlapping_count(outcomes: pd.DataFrame, h: int = PRIMARY_HORIZON) -> int:
    """Önceki olaydan en fazla h işlem günü sonra gelen (ufku çakışan) olay sayısı."""
    if outcomes.empty:
        return 0
    gaps = outcomes["position"].diff()
    return int((gaps <= h).sum())


def condition_mask(flags: pd.DataFrame, conditions: list[str]) -> pd.Series:
    """Koşulların hepsi (True/False/NA; herhangi biri NA ve diğerleri True ise NA)."""
    combined = pd.Series(True, index=flags.index, dtype="boolean")
    for condition in conditions:
        combined = combined & flags[condition]
    return combined
