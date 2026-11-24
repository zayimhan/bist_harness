"""Strateji varyantları A–D'nin girdileri (datastore'dan, as_of'a göre) ve fizibilite sayımı.

Kurallar docs/strategies.md (`strategies_v1`); maskelerin hesabı bist.analytics.strategies'tedir.
Bu modül araç kaydetmez: run_backtest varyant stratejileri ve fizibilite kontrolü kullanır.
Fizibilite (`feasibility`) yalnız sinyal sayar; ileri getiri, isabet, taban oran ve p hesaplamaz.
"""

from __future__ import annotations

import pandas as pd

from bist import config
from bist.analytics import events as ev
from bist.analytics import indicators as ind
from bist.analytics import macro_relation as mr
from bist.analytics import relative as rel
from bist.analytics import strategies as st
from bist.datastore import (
    fundamental_metrics,
    load_macro_series,
    load_prices,
    policy_rate_decisions,
    trading_calendar,
)
from bist.datastore.fundamentals import (
    FLAG_HOLDING_EBITDA,
    FLAG_IAS29_UNCERTAIN,
    available_from,
    load_statements,
)
from bist.tools.core.envelope import iso

GROWTH_TEMPLATES = ("banks", "insurance")  # net kâr büyümesi; diğerleri FAVÖK marjı
EXCLUDED_FLAGS = (FLAG_IAS29_UNCERTAIN, FLAG_HOLDING_EBITDA)


def report_ok(row: pd.Series) -> bool:
    """C.6: tek raporda temel iyileşme (belirsiz -> False)."""
    flags = str(row.get("quality_flags") or "")
    if any(flag in flags.split(";") for flag in EXCLUDED_FLAGS):
        return False
    if row["template"] in GROWTH_TEMPLATES:
        quarter = int(str(row["period"])[-1])
        value = row.get("net_income_growth_ytd" if quarter == 4 else "net_income_growth_q")
        return bool(pd.notna(value) and value > 0)
    margin, prior = row.get("ebitda_margin"), row.get("ebitda_margin_prev_year")
    return bool(pd.notna(margin) and pd.notna(prior) and margin > prior)


def fundamental_ok(symbol: str, days: pd.DatetimeIndex, as_of: pd.Timestamp) -> pd.Series:
    """Her gün t için available_from <= t olan en son dönemin raporuna göre C.6 (bool).

    Her yeni available_from günü d'de metrikler fundamental_metrics(as_of=d) ile yeniden kurulur
    (d'den sonra yayımlanan satırlar hiç işlenmez); sonuç bir sonraki d'ye kadar taşınır.
    """
    statements = load_statements()
    published = statements.loc[
        (statements["symbol"] == symbol)
        & (statements["published_at"] < as_of.normalize() + pd.Timedelta(days=1)),
        "published_at",
    ].unique()
    out = pd.Series(False, index=days)
    if not len(published):
        return out
    calendar = trading_calendar()
    starts = sorted({available_from(t, calendar) for t in published})
    for day in starts:
        if day > as_of:
            continue
        metrics = fundamental_metrics(symbol, as_of=iso(day))
        if metrics.empty or "template" not in metrics:
            continue
        latest = metrics.sort_values("period_end").iloc[-1]
        out.loc[out.index >= day] = report_ok(latest)
    return out


def macro_ok(days: pd.DatetimeIndex, as_of: pd.Timestamp, p: st.VariantParams) -> pd.Series:
    """D.7–D.8: as_of'ta bilinen USD/TRY (ileri taşınmış) ve PPK artırımları."""
    usdtry = mr.align_forward(load_macro_series("usdtry", iso(as_of))["value"], days)
    decisions = policy_rate_decisions(iso(as_of))
    hikes = [pd.Timestamp(d) for d in decisions.loc[decisions["change_bp"] > 0, "decision_date"]]
    return st.macro_ok(usdtry, hikes, days, p)


def load_frames(symbols: list[str], as_of: pd.Timestamp, calendar: pd.DatetimeIndex) -> tuple:
    """(ham fiyat tabloları, düzeltilmiş kapanış paneli): as_of'a kadar."""
    frames = {s: load_prices(s, end=iso(as_of)) for s in symbols}
    close = rel.aligned_closes({s: f["adj_close"] for s, f in frames.items()}, calendar)
    return frames, close


def variant_inputs(
    groups: dict[str, list[str]],
    frames: dict[str, pd.DataFrame],
    close: pd.DataFrame,
    as_of: pd.Timestamp,
) -> dict[str, dict]:
    """Parametreden bağımsız girdiler (hisse başına): OHLC, indikatörler, durum, lag, temel."""
    days = close.index
    inputs = {}
    for members in groups.values():
        returns = rel.window_returns(close[members], st.DEFAULT_VARIANT_PARAMS.lag_window)
        lags = rel.lag_vs_others(returns)
        for symbol in members:
            if symbol not in config.UNIVERSE:
                continue  # sepet hissesi: yalnız grup medyanında
            ohlc = ind.adjusted_ohlc(frames[symbol])
            values = ind.compute(ohlc)
            inputs[symbol] = {
                "ohlc": ohlc,
                "values": values,
                "state": ev.states(ohlc, values, None),
                "lag": lags[symbol],
                "fundamental": fundamental_ok(symbol, days, as_of),
            }
    return inputs


def variant_masks(
    inputs: dict[str, dict],
    macro: pd.Series,
    days: pd.DatetimeIndex,
    p: st.VariantParams = st.DEFAULT_VARIANT_PARAMS,
) -> dict[str, pd.DataFrame]:
    """Hisse başına dört varyant maskesi (takvime hizalı)."""
    out = {}
    for symbol, x in inputs.items():
        flags = st.technical_flags(x["ohlc"], x["values"], x["state"], p)
        a = flags["variant_a"].reindex(days).fillna(False).astype(bool)
        out[symbol] = st.variant_masks(a, x["lag"], x["fundamental"], macro, p)
    return out


def peer_groups() -> dict[str, list[str]]:
    """Varyant evreni: en az bir evren hissesi olan peer grupları."""
    return {
        name: members
        for name, members in config.PEER_GROUPS.items()
        if any(m in config.UNIVERSE for m in members)
    }


def feasibility(p: st.VariantParams = st.DEFAULT_VARIANT_PARAMS) -> dict:
    """Geliştirme döneminde varyant başına sinyal sayısı ve önceden yazılmış gevşetme sırası.

    as_of = geliştirme dönemi sonu: test dönemi verisi hiç okunmaz. Yalnız sayım yapılır;
    getiri tablosu kurulmaz (tests/test_tools_strategies.py bunu denetler).
    """
    start, end = (pd.Timestamp(d) for d in st.DEV_PERIOD)
    calendar = trading_calendar()
    calendar = calendar[calendar <= end]
    groups = peer_groups()
    symbols = list(dict.fromkeys(m for members in groups.values() for m in members))
    frames, close = load_frames(symbols, end, calendar)
    inputs = variant_inputs(groups, frames, close, end)

    def count(params: st.VariantParams) -> dict[str, int]:
        macro = macro_ok(calendar, end, params)
        return st.count_signals(variant_masks(inputs, macro, calendar, params), start, end)

    out = st.relax(count, p)
    out["period"] = list(st.DEV_PERIOD)
    out["tickers"] = sorted(inputs)
    return out
