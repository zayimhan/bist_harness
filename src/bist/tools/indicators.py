"""calculate_indicators: teknik indikatörlerin `end` tarihindeki durum özeti.

Hesap bist.analytics.indicators'tadır (saf fonksiyonlar); bu modül veriyi
datastore'dan okur, ısınma için `start`'tan önceki geçmişi de kullanır ve sonucu
yorumlanabilir durumlara (bölge, konum, yön, son kesişme) çevirir.
Formüller ve varsayılanlar: docs/indicators.md.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from bist import config
from bist.analytics import indicators as ind
from bist.datastore import load_prices
from bist.datastore.sources import manifest_sha256
from bist.tools.core import quality
from bist.tools.core.envelope import (
    CURRENCY,
    INSUFFICIENT_DATA,
    INVALID_PARAMS,
    ParamError,
    ToolError,
    iso,
    make_envelope,
    pct,
    points,
    price,
    ratio,
    warning,
)
from bist.tools.core.registry import register
from bist.tools.core.window import (
    WindowParams,
    check_symbol,
    normalize_symbol,
    resolve_window,
    validated,
)

VERSION = "1.0"
RSI_OVERSOLD, RSI_OVERBOUGHT = 30, 70
SLOPE_DAYS = 5  # KAMA eğimi penceresi (gün)
FLAT_SLOPE = 0.0005  # |eğim| bunun altındaysa "flat" (%0,05)
MAX_TAIL_DAYS = 20
# series_tail varsayılan kolonları (seçili indikatörlerde varsa); diğerleri tail_columns ile.
DEFAULT_TAIL_COLUMNS = ("rsi", "macd_hist", "bb_percent_b", "supertrend_direction")

IndicatorName = Literal[
    "sma", "ema", "rsi", "macd", "bollinger", "atr", "kama", "supertrend", "ichimoku"
]
# İndikatörün ısınma kontrolünde ve durumunda kullanılan ana kolon(lar)
KEY_COLUMN = {
    "ema": None,  # ema_{n}
    "sma": None,  # sma_{max}
    "rsi": "rsi",
    "macd": "macd_signal",
    "bollinger": "bb_middle",
    "atr": "atr",
    "kama": "kama",
    "supertrend": "supertrend",
    "ichimoku": "ichimoku_senkou_b",
}


class IndicatorSettings(BaseModel):
    """Varsayılanların üzerine yazılabilecek parametreler (verilmeyen varsayılan kalır)."""

    model_config = ConfigDict(extra="forbid")

    sma_periods: list[int] | None = Field(default=None, min_length=1, max_length=3)
    ema_period: int | None = Field(default=None, ge=2, le=200)
    rsi_period: int | None = Field(default=None, ge=2, le=100)
    macd_fast: int | None = Field(default=None, ge=2, le=100)
    macd_slow: int | None = Field(default=None, ge=3, le=200)
    macd_signal: int | None = Field(default=None, ge=2, le=100)
    bb_period: int | None = Field(default=None, ge=2, le=200)
    bb_std: float | None = Field(default=None, gt=0, le=5)
    atr_period: int | None = Field(default=None, ge=2, le=100)
    kama_period: int | None = Field(default=None, ge=2, le=100)
    kama_fast: int | None = Field(default=None, ge=1, le=50)
    kama_slow: int | None = Field(default=None, ge=2, le=200)
    supertrend_period: int | None = Field(default=None, ge=2, le=100)
    supertrend_multiplier: float | None = Field(default=None, gt=0, le=10)
    ichimoku_tenkan: int | None = Field(default=None, ge=2, le=100)
    ichimoku_kijun: int | None = Field(default=None, ge=2, le=100)
    ichimoku_senkou_b: int | None = Field(default=None, ge=2, le=200)

    @field_validator("sma_periods")
    @classmethod
    def _periods(cls, value: list[int] | None) -> list[int] | None:
        if value and not all(2 <= n <= 200 for n in value):
            raise ParamError("SMA periyotları 2-200 arasında olmalı", "SMA periods must be 2-200")
        return value

    def resolve(self) -> ind.IndicatorParams:
        overrides = {k: v for k, v in self.model_dump().items() if v is not None}
        if "sma_periods" in overrides:
            overrides["sma_periods"] = tuple(sorted(set(overrides["sma_periods"])))
        resolved = ind.IndicatorParams(**(ind.DEFAULTS.as_dict() | overrides))
        if resolved.macd_fast >= resolved.macd_slow:
            raise ParamError(
                "macd_fast, macd_slow'dan küçük olmalı", "macd_fast must be < macd_slow"
            )
        if resolved.kama_fast >= resolved.kama_slow:
            raise ParamError(
                "kama_fast, kama_slow'dan küçük olmalı", "kama_fast must be < kama_slow"
            )
        if not resolved.ichimoku_tenkan < resolved.ichimoku_kijun < resolved.ichimoku_senkou_b:
            raise ParamError(
                "Ichimoku: tenkan < kijun < senkou_b olmalı",
                "Ichimoku: tenkan < kijun < senkou_b required",
            )
        return resolved


class CalculateIndicatorsParams(WindowParams):
    ticker: str = Field(description="Hisse kodu (BIST kısa kodu).")
    indicators: list[IndicatorName] | None = Field(
        default=None, description="Hesaplanacak indikatörler; verilmezse hepsi."
    )
    params: IndicatorSettings | None = Field(
        default=None, description="Varsayılan parametrelerin üzerine yazılacak değerler."
    )
    tail_days: int = Field(
        default=5, ge=1, le=MAX_TAIL_DAYS, description="series_tail için son gün sayısı."
    )
    tail_columns: list[str] | None = Field(
        default=None,
        max_length=25,
        description="series_tail kolonları (ör. sma_20, kama, ichimoku_kijun). Verilmezse "
        "close, rsi, macd_hist, bb_percent_b, supertrend_direction.",
    )

    @field_validator("ticker")
    @classmethod
    def _normalize(cls, value: str) -> str:
        return normalize_symbol(value)

    @model_validator(mode="after")
    def _check_settings(self) -> CalculateIndicatorsParams:
        (self.params or IndicatorSettings()).resolve()  # tutarsız parametreleri erken reddet
        return self


def _key_column(name: str, p: ind.IndicatorParams) -> str:
    if name == "sma":
        return f"sma_{max(p.sma_periods)}"
    if name == "ema":
        return f"ema_{p.ema_period}"
    return KEY_COLUMN[name]


def _vs_price(close: float, value: float) -> dict:
    return {
        "value": price(value),
        "price_vs": None if pd.isna(value) else ("above" if close > value else "below"),
        "distance_pct": pct(close / value - 1) if pd.notna(value) and value else None,
    }


def _last_cross(hist: pd.Series) -> dict | None:
    sign = hist.dropna().gt(0)
    flips = sign.ne(sign.shift())
    flips.iloc[:1] = False
    if not flips.any():
        return None
    day = sign.index[flips][-1]
    return {"date": iso(day), "type": "bullish" if sign.loc[day] else "bearish"}


def _state(name: str, rows: pd.DataFrame, close: float, p: ind.IndicatorParams) -> dict:
    """Bir indikatörün son satırdaki yorumlanabilir durumu (yuvarlanmış)."""
    last = rows.iloc[-1]
    if name == "sma":
        return {f"sma_{n}": _vs_price(close, last[f"sma_{n}"]) for n in p.sma_periods}
    if name == "ema":
        return {f"ema_{p.ema_period}": _vs_price(close, last[f"ema_{p.ema_period}"])}
    if name == "kama":
        kama = rows["kama"]
        slope = kama.iloc[-1] / kama.iloc[-1 - SLOPE_DAYS] - 1 if len(kama) > SLOPE_DAYS else None
        direction = None
        if slope is not None and pd.notna(slope):
            direction = (
                "flat" if abs(slope) < FLAT_SLOPE else ("rising" if slope > 0 else "falling")
            )
        return _vs_price(close, last["kama"]) | {
            f"slope_{SLOPE_DAYS}d_pct": pct(slope),
            "slope_direction": direction,
        }
    if name == "rsi":
        value = last["rsi"]
        zone = None
        if pd.notna(value):
            zone = (
                "oversold"
                if value < RSI_OVERSOLD
                else "overbought"
                if value > RSI_OVERBOUGHT
                else "neutral"
            )
        return {"value": points(value), "zone": zone}
    if name == "macd":
        hist = last["macd_hist"]
        return {
            "macd": ratio(last["macd"]),
            "signal": ratio(last["macd_signal"]),
            "histogram": ratio(hist),
            "histogram_sign": None if pd.isna(hist) else ("positive" if hist > 0 else "negative"),
            "last_cross": _last_cross(rows["macd_hist"]),
        }
    if name == "bollinger":
        percent_b = last["bb_percent_b"]
        position = None
        if pd.notna(percent_b):
            position = (
                "below_lower" if percent_b < 0 else "above_upper" if percent_b > 1 else "inside"
            )
        return {
            "middle": price(last["bb_middle"]),
            "upper": price(last["bb_upper"]),
            "lower": price(last["bb_lower"]),
            "percent_b": ratio(percent_b),
            "bandwidth_pct": pct(last["bb_bandwidth"]),
            "position": position,
        }
    if name == "atr":
        return {"value": price(last["atr"]), "atr_pct": pct(last["atr"] / close)}
    if name == "supertrend":
        direction = last["supertrend_direction"]
        changed = ind.last_change_date(rows["supertrend_direction"])
        since = changed or rows["supertrend_direction"].first_valid_index()
        return {
            "value": price(last["supertrend"]),
            "direction": direction_label(direction),
            "since": iso(since),
        }
    if name == "ichimoku":
        span_a, span_b = last["ichimoku_senkou_a"], last["ichimoku_senkou_b"]
        tenkan, kijun = last["ichimoku_tenkan"], last["ichimoku_kijun"]
        top, bottom = max(span_a, span_b), min(span_a, span_b)
        cloud = pd.notna(span_a) and pd.notna(span_b)
        return {
            "tenkan": price(tenkan),
            "kijun": price(kijun),
            "senkou_a": price(span_a),
            "senkou_b": price(span_b),
            "cloud_top": price(top) if cloud else None,
            "cloud_bottom": price(bottom) if cloud else None,
            "price_vs_cloud": (
                ("above" if close > top else "below" if close < bottom else "inside")
                if cloud
                else None
            ),
            "cloud_color": ("green" if span_a >= span_b else "red") if cloud else None,
            "tenkan_vs_kijun": (
                ("above" if tenkan > kijun else "below" if tenkan < kijun else "equal")
                if pd.notna(tenkan) and pd.notna(kijun)
                else None
            ),
        }
    raise ValueError(name)


def _round_column(column: str, values: pd.Series) -> list:
    if column == "rsi":
        return [points(v) for v in values]
    if column.startswith("macd") or column == "bb_percent_b":
        return [ratio(v) for v in values]
    if column == "bb_bandwidth":
        return [pct(v) for v in values]
    if column == "supertrend_direction":
        return [direction_label(v) for v in values]
    return [price(v) for v in values]


def direction_label(value: float) -> str | None:
    """Supertrend yönü: +1 -> "up", -1 -> "down", NaN -> None."""
    return None if pd.isna(value) else ("up" if value > 0 else "down")


def _tail_columns(values: pd.DataFrame, requested: list[str] | None) -> list[str]:
    """series_tail kolonları; istenen kolon hesaplanmamışsa INVALID_PARAMS."""
    if requested is None:
        return [c for c in DEFAULT_TAIL_COLUMNS if c in values.columns]
    names = [("bb_bandwidth" if c == "bb_bandwidth_pct" else c) for c in requested]
    unknown = [c for c in names if c not in values.columns]
    if unknown:
        raise ToolError(
            INVALID_PARAMS,
            f"tail_columns içinde hesaplanmamış kolon: {', '.join(unknown)}. "
            f"Kullanılabilir: {', '.join(values.columns)}",
            f"Columns not computed in tail_columns: {', '.join(unknown)}. "
            f"Available: {', '.join(values.columns)}",
        )
    return list(dict.fromkeys(names))


def _tail(frame: pd.DataFrame, close: pd.Series) -> list[dict]:
    rows = []
    for day in frame.index:
        row = {"date": iso(day), "close": price(close.loc[day])}
        for column in frame.columns:
            name = "bb_bandwidth_pct" if column == "bb_bandwidth" else column
            row[name] = _round_column(column, frame.loc[[day], column])[0]
        rows.append(row)
    return rows


def _model_view(result: dict, params: dict) -> dict:
    """Model görünümü: indikatör durumları aynen; series_tail son 3 gün."""
    return result | {"series_tail": result["series_tail"][-3:]}


@register(
    "calculate_indicators",
    VERSION,
    "Bir hissenin teknik indikatörlerinin (SMA, EMA, RSI, MACD, Bollinger, ATR, KAMA, "
    "Supertrend, Ichimoku) bitiş tarihindeki durumunu ve son günlerin değerlerini döndürür. "
    "Düzeltilmiş fiyatlarla hesaplanır; isteğe bağlı parametreler varsayılanların üzerine yazılır.",
    CalculateIndicatorsParams,
    result_view=_model_view,
    short_description=(
        "Hissenin teknik indikatörlerinin bitiş tarihindeki durumu (SMA, EMA, RSI, MACD, "
        "Bollinger, ATR, KAMA, Supertrend, Ichimoku)."
    ),
    advanced=(
        "params",
        "tail_days",
        "tail_columns",
    ),
)
def run_calculate_indicators(params: CalculateIndicatorsParams) -> dict:
    symbol = params.ticker
    warnings = check_symbol(symbol, "stock")
    start, end, as_of, window_warnings = resolve_window(params)
    warnings += window_warnings
    settings = (params.params or IndicatorSettings()).resolve()
    selected = tuple(dict.fromkeys(params.indicators or ind.INDICATORS))

    # Isınma için DATA_START'tan itibaren tüm geçmiş okunur; hesap end'de kesilir.
    history = load_prices(symbol, end=iso(end))
    window = history.loc[start:end]
    if window.empty:
        raise ToolError(
            INSUFFICIENT_DATA, f"{symbol} için {iso(start)}..{iso(end)} penceresinde gözlem yok."
        )
    ohlc = ind.adjusted_ohlc(history)
    values = ind.compute(ohlc, selected, settings)

    warmup, unavailable = {}, []
    for name in selected:
        column = _key_column(name, settings)
        first_valid = values[column].first_valid_index()
        nan_in_window = int(values.loc[start:end, column].isna().sum())
        if nan_in_window:
            warmup[name] = {
                "first_valid_date": iso(first_valid),
                "nan_in_window": nan_in_window,
                "bars_required": ind.warmup_bars(name, settings),
            }
        if pd.isna(values[column].iloc[-1]):
            unavailable.append(name)
    if warmup:
        details = ", ".join(
            f"{n} (ilk değer {w['first_valid_date'] or 'pencerede yok'}, "
            f"{w['nan_in_window']} gün boş, {w['bars_required']} gün gerekir)"
            for n, w in warmup.items()
        )
        warnings.append(
            warning(
                "WARMUP_INSUFFICIENT",
                f"Veri {config.DATA_START} tarihinde başladığı için şu indikatörlerin "
                f"pencere başında değeri yok: {details}.",
            )
        )
    if unavailable:
        warnings.append(
            warning(
                "INDICATOR_UNAVAILABLE",
                f"{iso(end)} tarihinde değeri hesaplanamayan indikatörler: "
                f"{', '.join(unavailable)}.",
            )
        )

    data_warnings, missing = quality.window_warnings(symbol, window, start, end)
    warnings += data_warnings
    close = ohlc["close"]
    last_close = close.iloc[-1]
    result = {
        "currency": CURRENCY,
        "price_basis": "adjusted_ohlc",
        "date": iso(history.index[-1]),
        "close": price(last_close),
        "close_unadjusted": price(history["close"].iloc[-1]),
        "indicators": {name: _state(name, values, last_close, settings) for name in selected},
        "series_tail": _tail(
            values.loc[start:end, _tail_columns(values, params.tail_columns)].tail(
                params.tail_days
            ),
            close,
        ),
    }
    if warmup:
        result["warmup"] = warmup
    gate = quality.decide_gate(warnings, len(missing), len(window) + len(missing))
    if unavailable:
        gate = config.Gate.INVESTIGATE
    normalized = params.model_dump() | {
        "as_of": as_of,
        "end": params.end or as_of,
        "indicators": list(selected),
        "params": settings.as_dict(),
    }
    return make_envelope(
        tool="calculate_indicators",
        version=VERSION,
        as_of=as_of,
        params=normalized,
        window=(window.index[0], window.index[-1]),
        result=result,
        n_observations=len(window),
        incomplete=(
            len(missing),
            "işlem takviminde olup seride olmayan günler" if len(missing) else None,
        ),
        warnings=warnings,
        gate=gate,
        sources=[
            {
                "dataset": "prices",
                "key": symbol,
                "manifest_sha256": manifest_sha256("prices", symbol),
            },
            {
                "dataset": "actions",
                "key": symbol,
                "manifest_sha256": manifest_sha256("actions", symbol),
            },
        ],
    )


def calculate_indicators(
    ticker: str,
    start: str | date,
    end: str | date | None = None,
    as_of: str | date | None = None,
    indicators: list[str] | None = None,
    params: dict | None = None,
    tail_days: int = 5,
    tail_columns: list[str] | None = None,
) -> dict:
    """Doğrudan Python çağrısı. as_of > analiz tarihi -> LookAheadError; diğer hatalar ToolError."""
    model = validated(
        CalculateIndicatorsParams,
        ticker=ticker,
        start=start,
        end=end,
        as_of=as_of,
        indicators=indicators,
        params=params,
        tail_days=tail_days,
        tail_columns=tail_columns,
    )
    return run_calculate_indicators(model)
