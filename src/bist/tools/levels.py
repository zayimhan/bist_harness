"""find_support_resistance: onaylanmış pivotlardan destek ve direnç seviyeleri.

Hesap: bist.analytics.levels. Tanımlar ve detect_reversal_events ile ilişki: docs/levels.md.

Fiyat esası (look-ahead): seviyeler TL cinsindendir. adj_close analiz tarihinde bazlıdır;
as_of'tan sonraki temettüler geçmişi ölçekleyeceği için seri as_of'taki gerçek kapanışa
yeniden bazlanır (load_prices(..., rebase_at=as_of)); high/low/open aynı adj_close/close
oranıyla düzeltilir. ATR(14) ve tolerans as_of'taki değerdir.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from bist import config
from bist.analytics import indicators as ind
from bist.analytics import levels as lv
from bist.datastore import check_as_of, load_prices
from bist.datastore.sources import manifest_sha256
from bist.tools.core.envelope import (
    INSUFFICIENT_DATA,
    ToolError,
    iso,
    make_envelope,
    pct,
    price,
    warning,
)
from bist.tools.core.quality import decide_gate, window_warnings
from bist.tools.core.registry import register
from bist.tools.core.view import pick
from bist.tools.core.window import check_symbol, normalize_symbol, validated

VERSION = "1.0"
WINDOWS = {"6m": 126, "1y": 252, "2y": 504}  # işlem günü
DEFAULT_TOLERANCE_ATR = 0.5  # tolerans = 0,5 x ATR(14), as_of'taki değer
NEAREST = 3  # görünümde fiyatın altında/üstünde gösterilen seviye sayısı
LOW_SAMPLE_N = 3  # güç için en az tamamlanmış dokunuş


class LevelsParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticker: str = Field(description="Hisse kodu (BIST kısa kodu).")
    window: Literal["6m", "1y", "2y"] = Field(
        default="1y", description="Seviyelerin arandığı geçmiş pencere (6 ay, 1 yıl, 2 yıl)."
    )
    as_of: date | None = Field(
        default=None,
        description=f"Analiz tarihi; verilmezse {config.ANALYSIS_DATE}. Sonrası kullanılamaz.",
    )
    tolerance_atr: float = Field(
        default=DEFAULT_TOLERANCE_ATR,
        gt=0,
        le=2,
        description="Küme toleransı, ATR(14) katı (gelişmiş; varsayılan 0,5).",
    )

    @field_validator("ticker")
    @classmethod
    def _ticker(cls, value: str) -> str:
        return normalize_symbol(value)


def _level_row(level: dict, close: float) -> dict:
    return {
        "level": price(level["level"]),
        "touches": level["touches"],
        "touch_dates": [iso(d) for d in level["touch_dates"]],
        "last_touch": iso(level["last_touch"]),
        "distance_pct": pct(level["level"] / close - 1),
        "strength_mean_pct": pct(level["strength_mean"]),
        "strength_n": level["strength_n"],
    }


def _model_view(result: dict, params: dict) -> dict:
    """Model görünümü: en yakın seviyeler; dokunuş tarihleri ve tüm seviyeler tam zarfta."""
    keep = ("level", "touches", "last_touch", "distance_pct", "strength_mean_pct", "strength_n")
    return {
        **pick(result, ("ticker", "date", "close", "window", "atr", "tolerance_pct", "n_levels")),
        "supports": [pick(r, keep) for r in result["supports"]],
        "resistances": [pick(r, keep) for r in result["resistances"]],
    }


@register(
    "find_support_resistance",
    VERSION,
    "Hissenin seçilen penceredeki onaylanmış dönüş noktalarından (pivot, her yanda 5 gün) "
    "destek ve direnç seviyelerini, dokunuş sayısını, son dokunuş tarihini, fiyata uzaklığı ve "
    "dokunuş sonrası 5 günlük işaretli gücü verir. Fiyatlar as_of'taki TL'dir.",
    LevelsParams,
    result_view=_model_view,
    short_description=(
        "Hissenin destek ve direnç seviyelerini, dokunuş sayısını, son dokunuşu, fiyata "
        "uzaklığı ve seviyenin gücünü verir."
    ),
    advanced=("tolerance_atr",),
)
def run_find_support_resistance(params: LevelsParams) -> dict:
    as_of = check_as_of(params.as_of or config.ANALYSIS_DATE)
    warnings = check_symbol(params.ticker, "stock")
    frame = load_prices(params.ticker, end=iso(as_of), rebase_at=iso(as_of))
    ohlc = ind.adjusted_ohlc(frame)
    lookback = WINDOWS[params.window]
    if len(ohlc) < 2 * lv.PIVOT_K + 20:
        raise ToolError(INSUFFICIENT_DATA, f"{params.ticker} için {iso(as_of)} öncesi veri az.")
    atr = ind.atr(ohlc)
    close = float(ohlc["close"].iloc[-1])
    tolerance = params.tolerance_atr * float(atr.iloc[-1])
    window = ohlc.iloc[-lookback:]
    if len(ohlc) < lookback:
        warnings.append(
            warning(
                "WINDOW_TRUNCATED",
                f"{params.window} penceresi veri başlangıcıyla ({iso(ohlc.index[0])}) "
                f"kısaldı, {len(ohlc)} işlem günü kullanıldı.",
            )
        )
    found = lv.levels(window, tolerance, atr / ohlc["close"])
    rows = [_level_row(level, close) for level in found]
    # Rol: fiyatın altındaki seviye destek, üstündeki direnç (kırılmış eski destek direnç olur).
    supports = sorted((r for r in rows if r["level"] < close), key=lambda r: -r["level"])
    resistances = sorted((r for r in rows if r["level"] >= close), key=lambda r: r["level"])
    shown = supports[:NEAREST] + resistances[:NEAREST]
    weak = [r for r in shown if r["strength_n"] < LOW_SAMPLE_N]
    if weak:
        warnings.append(
            warning(
                "LOW_SAMPLE",
                f"Gücü {LOW_SAMPLE_N}'ten az tamamlanmış dokunuşa dayanan seviyeler: "
                f"{', '.join(str(r['level']) for r in weak)}, güç güvenilir değil.",
            )
        )
    quality, missing = window_warnings(params.ticker, frame, window.index[0], as_of)
    warnings += quality
    result = {
        "ticker": params.ticker,
        "date": iso(ohlc.index[-1]),
        "close": price(close),
        "price_basis": "as_of'taki kapanışa bazlı düzeltilmiş OHLC",
        "window": params.window,
        "atr": price(atr.iloc[-1]),
        "tolerance_pct": pct(tolerance / close),
        "n_levels": len(rows),
        "supports": supports[:NEAREST],
        "resistances": resistances[:NEAREST],
        "all_levels": rows,
        "definition": "pivot ±5 gün, küme ortalamasına tolerans içinde katılım, en az 2 dokunuş",
    }
    return make_envelope(
        tool="find_support_resistance",
        version=VERSION,
        as_of=as_of,
        params=params.model_dump() | {"as_of": as_of},
        window=(window.index[0], window.index[-1]),
        result=result,
        n_observations=len(window),
        incomplete=(
            len(missing),
            "işlem takviminde olup seride olmayan günler" if len(missing) else None,
        ),
        warnings=warnings,
        gate=decide_gate(warnings, len(missing), len(window)),
        sources=[
            {
                "dataset": "prices",
                "key": params.ticker,
                "manifest_sha256": manifest_sha256("prices", params.ticker),
            }
        ],
    )


def find_support_resistance(
    ticker: str, window: str = "1y", as_of: str | date | None = None, tolerance_atr: float = 0.5
) -> dict:
    """Doğrudan Python çağrısı. as_of > analiz tarihi -> LookAheadError; diğer hatalar ToolError."""
    model = validated(
        LevelsParams, ticker=ticker, window=window, as_of=as_of, tolerance_atr=tolerance_atr
    )
    return run_find_support_resistance(model)
