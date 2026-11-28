"""detect_reversal_events: bir olay ailesinin geçmiş olayları ve olay çalışması istatistikleri.

Hesap bist.analytics.events'tedir. Bu modül veriyi okur (hisse + XU100), olayları
[start, end] penceresinde arar, ileri getirileri as_of'a kadarki veriyle ölçer ve
sonucu özet, taban oran, koşul ve rejim kırılımları ile son olaylar olarak verir.
Tanımlar: docs/events.md.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

import pandas as pd
from pydantic import Field, field_validator

from bist import config
from bist.analytics import events as ev
from bist.analytics import indicators as ind
from bist.datastore import correction_log, load_prices
from bist.datastore.sources import manifest_sha256
from bist.tools.core import quality
from bist.tools.core.envelope import (
    INSUFFICIENT_DATA,
    ParamError,
    ToolError,
    iso,
    make_envelope,
    pct,
    points,
    ratio,
    warning,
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
LOW_SAMPLE_N = 10  # Bir hücrede bundan az tamamlanmış olay: LOW_SAMPLE
LAST_EVENTS = 10
MARKET_INDEX = "XU100"
REGIMES = ("market_up", "market_down", "high_vol", "low_vol")

EventType = Literal[
    "bb_lower_touch",
    "bb_middle_test",
    "bb_upper_touch",
    "rsi_trough",
    "rsi_peak",
    "supertrend_flip_up",
    "supertrend_flip_down",
    "kama_cross_up",
    "kama_cross_down",
    "cloud_breakout_up",
    "cloud_breakout_down",
]
Condition = Literal[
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
    "macd_hist_rising",  # bist-ft2 (2026-11-29): hist_t > hist_{t-1} (docs/events.md)
    "macd_hist_falling",
]


class ReversalParams(WindowParams):
    ticker: str = Field(description="Hisse kodu (BIST kısa kodu).")
    event_type: EventType = Field(
        default="bb_lower_touch", description="Olay ailesi (tanımlar docs/events.md)."
    )
    horizons: list[int] | None = Field(
        default=None,
        min_length=1,
        max_length=6,
        description="İleri getiri ufukları (işlem günü, 1-20). 5 her zaman eklenir. Verilmezse "
        "1, 3, 5, 10 hesaplanır ve özette yalnız 5 gösterilir.",
    )
    conditions: list[Condition] | None = Field(
        default=None,
        max_length=4,
        description="Olay anı koşulları (yalnız sorudakiler); tek tek ve birlikte raporlanır.",
    )

    @field_validator("ticker")
    @classmethod
    def _normalize(cls, value: str) -> str:
        return normalize_symbol(value)

    @field_validator("horizons")
    @classmethod
    def _horizons(cls, value: list[int] | None) -> list[int] | None:
        if value is None:
            return None
        if not all(1 <= h <= 20 for h in value):
            raise ParamError(
                "ufuklar 1-20 işlem günü arasında olmalı", "horizons must be 1-20 trading days"
            )
        return sorted(set(value) | {ev.PRIMARY_HORIZON})

    @field_validator("conditions")
    @classmethod
    def _unique(cls, value: list[str] | None) -> list[str] | None:
        return list(dict.fromkeys(value)) if value else value


def _cell(outcomes: pd.DataFrame, horizons: list[int], baselines: dict[int, pd.DataFrame]) -> dict:
    """Bir olay alt kümesinin ufuk başına istatistikleri (yuvarlanmış, h=5'te p-değeri)."""
    cell = {}
    for h in horizons:
        stats = ev.horizon_stats(outcomes, h)
        row = {
            "n": stats["n"],
            "n_incomplete": stats["n_incomplete"],
            "success_ret": stats["success_ret"],
            "failure_ret": stats["n"] - stats["success_ret"],  # tamamlanmış olaylarda başarısız
            "success_rate_ret_pct": pct(stats["success_rate_ret"]),
            "success_mfe": stats["success_mfe"],
            "success_rate_mfe_pct": pct(stats["success_rate_mfe"]),
            "mean_return_pct": pct(stats["mean_return"]),
            "median_return_pct": pct(stats["median_return"]),
            "mean_strength": ratio(stats["mean_strength"]),
            "median_strength": ratio(stats["median_strength"]),
        }
        if h == ev.PRIMARY_HORIZON:
            base = ev.baseline_rate(baselines, outcomes, h)
            row["base_rate_pct"] = pct(base["success_rate_ret"])
            row["p_value"] = ratio(
                ev.binomial_p_value(stats["success_ret"], stats["n"], base["success_rate_ret"])
            )
        cell[str(h)] = row
    return cell


def _subset(outcomes: pd.DataFrame, mask: pd.Series) -> pd.DataFrame:
    selected = mask.reindex(outcomes.index).fillna(False).astype(bool)
    return outcomes[selected]


def _event_record(day: pd.Timestamp, row: pd.Series, state: pd.Series, horizons) -> dict:
    return {
        "date": iso(day),
        "direction": "up" if row["direction"] > 0 else "down",
        "state": {
            "rsi": points(state["rsi"]),
            "rsi_low": None if pd.isna(state["rsi_low"]) else bool(state["rsi_low"]),
            "volume_ratio": ratio(state["volume_ratio"]),
            "high_volume": None if pd.isna(state["high_volume"]) else bool(state["high_volume"]),
            "supertrend": state["supertrend"],
            "cloud_position": state["cloud_position"],
            "kama_slope_5d_pct": pct(state["kama_slope"]),
            "kama_state": state["kama_state"],
            "atr_pct": pct(state["atr_pct"]),
            "market_regime": state["market_regime"],
            "vol_regime": state["vol_regime"],
        },
        "returns": {
            str(h): {
                "complete": bool(row[f"complete_{h}"]),
                "ret_pct": pct(row[f"ret_{h}"]),
                "mfe_pct": pct(row[f"mfe_{h}"]),
                "strength": ratio(row[f"strength_{h}"]),
            }
            for h in horizons
        },
    }


def _low_sample_cells(sections: dict[str, dict]) -> list[str]:
    key = str(ev.PRIMARY_HORIZON)
    return [name for name, cell in sections.items() if cell[key]["n"] < LOW_SAMPLE_N]


SUMMARY_KEYS = (
    "n",
    "n_incomplete",
    "success_ret",
    "failure_ret",
    "success_rate_ret_pct",
    "success_rate_mfe_pct",
    "mean_return_pct",
    "median_return_pct",
    "mean_strength",
    "base_rate_pct",
    "p_value",
)
CELL_KEYS = ("n", "success_rate_ret_pct", "mean_return_pct", "p_value")
STATE_KEYS = ("rsi_low", "high_volume", "supertrend", "cloud_position")


def _model_view(result: dict, params: dict) -> dict:
    """Model görünümü: ufuk verilmediyse yalnız h=5, verildiyse istenenler; kırılımlarda h=5
    hücresi; son 5 olay."""
    requested = params.get("horizons")
    key = str(ev.PRIMARY_HORIZON)
    horizons = [str(h) for h in requested] if requested else [key]

    def cell(block: dict | None) -> dict | None:
        return pick(block[key], CELL_KEYS) if block else None

    return {
        **pick(result, ("event_type", "expected_direction", "n_events", "n_overlapping")),
        "summary": {h: pick(result["summary"][h], SUMMARY_KEYS) for h in horizons},
        "baseline": {
            h: pick(
                result["baseline"][h],
                ("success_rate_ret_pct", "success_rate_diff_pct", "mean_return_diff_pct"),
            )
            for h in horizons
        },
        "by_condition": {k: cell(v) for k, v in result["by_condition"].items()},
        "by_regime": {k: cell(v) for k, v in result["by_regime"].items()},
        "events": [
            {
                "date": e["date"],
                "direction": e["direction"],
                f"ret_{key}d_pct": e["returns"][key]["ret_pct"],
                "complete": e["returns"][key]["complete"],
                **pick(e["state"], STATE_KEYS),
            }
            for e in result["events"][-5:]
        ],
    }


@register(
    "detect_reversal_events",
    VERSION,
    "Bir hissede seçilen teknik olayın (ör. Bollinger alt bant dokunuşu, RSI dibi, Supertrend "
    "dönüşü) geçmiş örneklerini bulur; 1-3-5-10 gün sonraki getirileri, başarı oranını, taban "
    "oranla farkı ve p-değerini, olay anı koşullarına ve piyasa rejimine göre kırılımları verir.",
    ReversalParams,
    result_view=_model_view,
    short_description=(
        "Hissede seçilen teknik olayın geçmiş örneklerini bulur; ileri getiri, başarı oranı, "
        "taban oran, p-değeri ve koşul/rejim kırılımlarını verir."
    ),
    advanced=(),
)
def run_detect_reversal_events(params: ReversalParams) -> dict:
    symbol = params.ticker
    warnings = check_symbol(symbol, "stock")
    start, end, as_of, window_warnings = resolve_window(params)
    warnings += window_warnings
    horizons = params.horizons or list(ev.DEFAULT_HORIZONS)

    # İleri getiriler için as_of'a kadarki veri; olaylar yalnız [start, end] içinde aranır.
    history = load_prices(symbol, end=iso(as_of))
    window = history.loc[start:end]
    if len(window) < 2:
        raise ToolError(
            INSUFFICIENT_DATA,
            f"{symbol} için {iso(start)}..{iso(end)} penceresinde {len(window)} gözlem var.",
        )
    ohlc = ind.adjusted_ohlc(history)
    values = ind.compute(ohlc)
    market = ind.adjusted_ohlc(load_prices(MARKET_INDEX, end=iso(as_of)))["close"]
    state = ev.states(ohlc, values, market)
    volume_unreliable = correction_log(symbol).volume_set_missing > config.VOLUME_UNRELIABLE_DAYS
    if volume_unreliable:
        state["volume_ratio"] = float("nan")
    flags = ev.condition_flags(state)
    state["high_volume"] = flags["high_volume"]

    events = ev.detect_events(ohlc, values, params.event_type).loc[start:end]
    outcomes = ev.forward_outcomes(ohlc["close"], events, state["atr_pct"], tuple(horizons))
    directions = sorted(
        {-1, 1}
        if ev.EVENT_DIRECTIONS[params.event_type] == 0
        else {ev.EVENT_DIRECTIONS[params.event_type]}
    )
    baselines = {
        d: ev.all_days_outcomes(ohlc["close"], state["atr_pct"], window.index, d, tuple(horizons))
        for d in directions
    }

    summary = _cell(outcomes, horizons, baselines)
    baseline = {}
    for h in horizons:
        base = ev.baseline_rate(baselines, outcomes, h)
        stats = summary[str(h)]
        baseline[str(h)] = {
            "n_days": base["n"],
            "success_rate_ret_pct": pct(base["success_rate_ret"]),
            "mean_return_pct": pct(base["mean_return"]),
            "success_rate_diff_pct": (
                round(stats["success_rate_ret_pct"] - pct(base["success_rate_ret"]), 2)
                if stats["success_rate_ret_pct"] is not None
                and base["success_rate_ret"] is not None
                else None
            ),
            "mean_return_diff_pct": (
                round(stats["mean_return_pct"] - pct(base["mean_return"]), 2)
                if stats["mean_return_pct"] is not None and base["mean_return"] is not None
                else None
            ),
        }

    by_condition = {}
    conditions = params.conditions or []
    for condition in conditions:
        by_condition[condition] = _cell(_subset(outcomes, flags[condition]), horizons, baselines)
    if len(conditions) > 1:
        combined = ev.condition_mask(flags, conditions)
        by_condition["all"] = _cell(_subset(outcomes, combined), horizons, baselines)
        by_condition["not_all"] = _cell(_subset(outcomes, ~combined), horizons, baselines)
    by_regime = {
        name: _cell(_subset(outcomes, flags[name]), horizons, baselines) for name in REGIMES
    }

    if volume_unreliable:
        warnings.append(
            warning(
                "VOLUME_UNRELIABLE",
                f"{symbol} hacim verisi güvenilmez; volume_ratio ve high_volume koşulu "
                "hesaplanmadı (null).",
            )
        )
        if "high_volume" in by_condition:
            by_condition["high_volume"] = None
    key = str(ev.PRIMARY_HORIZON)
    if events.empty:
        warnings.append(
            warning(
                "NO_EVENTS", f"{iso(start)}..{iso(end)} penceresinde {params.event_type} olayı yok."
            )
        )
    incomplete = {
        h: summary[str(h)]["n_incomplete"] for h in horizons if summary[str(h)]["n_incomplete"]
    }
    if incomplete:
        warnings.append(
            warning(
                "INCOMPLETE_FORWARD",
                "Son olayların ileri getirisi henüz tamamlanmadı (as_of sonrası veri yok); "
                "istatistiğe girmedi. Ufuk başına: "
                + ", ".join(f"{h} gün: {n}" for h, n in incomplete.items())
                + ".",
                "Forward returns of the latest events are not complete yet (no data after "
                "as_of); they are excluded from the statistics. Per horizon: "
                + ", ".join(f"{h} days: {n}" for h, n in incomplete.items())
                + ".",
            )
        )
    cells = {"summary": summary} | {f"by_condition.{k}": v for k, v in by_condition.items() if v}
    cells |= {f"by_regime.{k}": v for k, v in by_regime.items()}
    low = _low_sample_cells(cells)
    if low:
        warnings.append(
            warning(
                "LOW_SAMPLE",
                f"{ev.PRIMARY_HORIZON} günlük ufukta n < {LOW_SAMPLE_N} olan hücreler: "
                + ", ".join(low)
                + ". Oranlar ve p-değerleri güvenilir değil.",
                f"Cells with n < {LOW_SAMPLE_N} at the {ev.PRIMARY_HORIZON}-day horizon: "
                + ", ".join(low)
                + ". Rates and p-values are not reliable.",
            )
        )

    data_warnings, missing = quality.window_warnings(symbol, window, start, end)
    warnings += [w for w in data_warnings if w["code"] != "VOLUME_UNRELIABLE"]
    gate = quality.decide_gate(warnings, len(missing), len(window) + len(missing))
    if summary[key]["n"] < LOW_SAMPLE_N:
        gate = config.Gate.INVESTIGATE

    recent = outcomes.tail(LAST_EVENTS)
    result = {
        "event_type": params.event_type,
        "expected_direction": {1: "up", -1: "down", 0: "per_event"}[
            ev.EVENT_DIRECTIONS[params.event_type]
        ],
        "default_success": f"ret_{ev.PRIMARY_HORIZON} beklenen yönde (yükselişte > 0, düşüşte < 0)",
        "n_events": len(events),
        "n_events_up": int((events > 0).sum()),
        "n_events_down": int((events < 0).sum()),
        "n_overlapping": ev.overlapping_count(outcomes, ev.PRIMARY_HORIZON),
        "summary": summary,
        "baseline": baseline,
        "by_condition": by_condition,
        "by_regime": by_regime,
        "events": [
            _event_record(day, row, state.loc[day], horizons) for day, row in recent.iterrows()
        ],
    }
    normalized = params.model_dump() | {
        "horizons_computed": horizons,  # horizons: modelin istediği (None = verilmedi)
        "as_of": as_of,
        "end": params.end or as_of,
        "event_params": ev.DEFAULT_EVENT_PARAMS.as_dict(),
        "indicator_params": ind.DEFAULTS.as_dict(),
    }
    return make_envelope(
        tool="detect_reversal_events",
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
            {
                "dataset": "prices",
                "key": MARKET_INDEX,
                "manifest_sha256": manifest_sha256("prices", MARKET_INDEX),
            },
        ],
    )


def detect_reversal_events(
    ticker: str,
    start: str | date,
    end: str | date | None = None,
    as_of: str | date | None = None,
    event_type: str = "bb_lower_touch",
    horizons: list[int] | None = None,
    conditions: list[str] | None = None,
) -> dict:
    """Doğrudan Python çağrısı. as_of > analiz tarihi -> LookAheadError; diğer hatalar ToolError."""
    model = validated(
        ReversalParams,
        ticker=ticker,
        start=start,
        end=end,
        as_of=as_of,
        event_type=event_type,
        horizons=horizons,
        conditions=conditions,
    )
    return run_detect_reversal_events(model)
