"""Fiyat geçmişi özet araçları: get_stock_history, get_index_history.

Ham seri döndürülmez; modelin yorumlayacağı özet istatistikler ve son 5 günün
OHLCV'si döner. Getiri ve risk ölçüleri adj_close (temettü ve bölünme
düzeltmeli) ile, en yüksek/en düşük kapanış ise close ile hesaplanır.
Endeksler fiyat endeksidir (temettü içermez).
"""

from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd
from pydantic import Field, field_validator

from bist.datastore import load_prices
from bist.datastore.sources import manifest_sha256
from bist.tools.core import quality
from bist.tools.core.envelope import (
    CURRENCY,
    INSUFFICIENT_DATA,
    ToolError,
    integer,
    iso,
    make_envelope,
    pct,
    price,
)
from bist.tools.core.registry import register
from bist.tools.core.view import pick
from bist.tools.core.window import (
    WindowParams,
    check_symbol,
    normalize_symbol,
    resolve_window,
    validated,
)

VERSION = "1.0"
TRADING_DAYS_PER_YEAR = 252
LAST_DAYS = 5


class StockHistoryParams(WindowParams):
    ticker: str = Field(description="Hisse kodu (BIST kısa kodu, 30 hisselik evren).")

    @field_validator("ticker")
    @classmethod
    def _normalize(cls, value: str) -> str:
        return normalize_symbol(value)


class IndexHistoryParams(WindowParams):
    index: str = Field(description="Endeks kodu: XU100, XBANK veya XUSIN.")

    @field_validator("index")
    @classmethod
    def _normalize(cls, value: str) -> str:
        return normalize_symbol(value)


def _max_drawdown(series: pd.Series) -> dict:
    running_peak = series.cummax()
    drawdown = series / running_peak - 1
    trough = drawdown.idxmin()
    peak = series.loc[:trough].idxmax()
    return {
        "max_drawdown_pct": pct(drawdown.min()),
        "peak_date": iso(peak),
        "trough_date": iso(trough),
    }


def summarize(frame: pd.DataFrame) -> dict:
    """Fiyat penceresinin özet istatistikleri (yuvarlanmış, birim alan adında)."""
    adj, close, volume = frame["adj_close"], frame["close"], frame["volume"]
    returns = adj.pct_change().dropna()
    first, last = frame.index[0], frame.index[-1]
    has_volume = volume.notna().any()
    return {
        "currency": CURRENCY,
        "first": {
            "date": iso(first),
            "close": price(close.iloc[0]),
            "adj_close": price(adj.iloc[0]),
        },
        "last": {
            "date": iso(last),
            "close": price(close.iloc[-1]),
            "adj_close": price(adj.iloc[-1]),
        },
        "total_return_pct": pct(adj.iloc[-1] / adj.iloc[0] - 1),
        "volatility_ann_pct": pct(returns.std(ddof=1) * np.sqrt(TRADING_DAYS_PER_YEAR)),
        "high_close": {"date": iso(close.idxmax()), "close": price(close.max())},
        "low_close": {"date": iso(close.idxmin()), "close": price(close.min())},
        "drawdown": _max_drawdown(adj),
        "avg_volume": integer(volume.mean()) if has_volume else None,
        "median_volume": integer(volume.median()) if has_volume else None,
        "volume_days": int(volume.notna().sum()),
        "trading_days": len(frame),
        "last_days": [
            {
                "date": iso(day),
                "open": price(row.open),
                "high": price(row.high),
                "low": price(row.low),
                "close": price(row.close),
                "volume": integer(row.volume),
            }
            for day, row in frame.tail(LAST_DAYS).iterrows()
        ],
    }


def _history(tool: str, symbol: str, kind: str, params: WindowParams) -> dict:
    warnings = check_symbol(symbol, kind)
    start, end, as_of, window_warnings = resolve_window(params)
    warnings += window_warnings
    frame = load_prices(symbol, start=iso(start), end=iso(end))
    if len(frame) < 2:
        raise ToolError(
            INSUFFICIENT_DATA,
            f"{symbol} için {iso(start)}..{iso(end)} "
            f"penceresinde {len(frame)} gözlem var; en az 2 gerekir.",
        )
    data_warnings, missing = quality.window_warnings(symbol, frame, start, end)
    warnings += data_warnings
    result = summarize(frame)
    result["return_basis"] = "price_index" if kind == "index" else "adj_close"
    expected = len(frame) + len(missing)
    sources = [
        {"dataset": "prices", "key": symbol, "manifest_sha256": manifest_sha256("prices", symbol)}
    ]
    if kind == "stock":
        sources.append(
            {
                "dataset": "actions",
                "key": symbol,
                "manifest_sha256": manifest_sha256("actions", symbol),
            }
        )
    return make_envelope(
        tool=tool,
        version=VERSION,
        as_of=as_of,
        params=params.model_dump() | {"as_of": as_of, "end": params.end or as_of},
        window=(frame.index[0], frame.index[-1]),
        result=result,
        n_observations=len(frame),
        incomplete=(
            len(missing),
            "işlem takviminde olup seride olmayan günler" if len(missing) else None,
        ),
        warnings=warnings,
        gate=quality.decide_gate(warnings, len(missing), expected),
        sources=sources,
    )


def _model_view(result: dict, params: dict) -> dict:
    """Model görünümü: özet aynen; son günlerden yalnız son 3 günün kapanışı."""
    return result | {"last_days": [pick(d, ("date", "close")) for d in result["last_days"][-3:]]}


@register(
    "get_stock_history",
    VERSION,
    "Bir hissenin verilen tarih aralığındaki fiyat özetini döndürür: ilk/son kapanış, toplam "
    "getiri, yıllık volatilite, en yüksek/en düşük kapanış, maksimum düşüş, hacim ve son 5 gün.",
    StockHistoryParams,
    result_view=_model_view,
    short_description="Hissenin tarih aralığındaki fiyat özeti (getiri, volatilite, düşüş, hacim).",
)
def run_stock_history(params: StockHistoryParams) -> dict:
    return _history("get_stock_history", params.ticker, "stock", params)


@register(
    "get_index_history",
    VERSION,
    "Bir BIST endeksinin (XU100, XBANK, XUSIN) verilen tarih aralığındaki fiyat özetini "
    "döndürür. Endeksler fiyat endeksidir, temettü içermez.",
    IndexHistoryParams,
    result_view=_model_view,
    short_description="Endeksin (XU100, XBANK, XUSIN) tarih aralığındaki fiyat özeti.",
)
def run_index_history(params: IndexHistoryParams) -> dict:
    return _history("get_index_history", params.index, "index", params)


def get_stock_history(
    ticker: str, start: str | date, end: str | date | None = None, as_of: str | date | None = None
) -> dict:
    """Doğrudan Python çağrısı. as_of > analiz tarihi -> LookAheadError; diğer hatalar ToolError."""
    return run_stock_history(
        validated(StockHistoryParams, ticker=ticker, start=start, end=end, as_of=as_of)
    )


def get_index_history(
    index: str, start: str | date, end: str | date | None = None, as_of: str | date | None = None
) -> dict:
    """Doğrudan Python çağrısı. as_of > analiz tarihi -> LookAheadError; diğer hatalar ToolError."""
    return run_index_history(
        validated(IndexHistoryParams, index=index, start=start, end=end, as_of=as_of)
    )
