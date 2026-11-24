"""run_backtest: strateji şablonlarının sinyal çalışması ve portföy simülasyonu.

Hesap bist.analytics.backtest'tedir. Şablonlar sabit sözlüktür (serbest DSL yok):
    sector_catch_up   grubun diğer üyelerinin medyanına göre geride kalan hisse
    reversal_event    detect_reversal_events'in olay ve koşul sözlüğü
    variant_a..d      strateji varyantları A–D (strategies_v1, sabit kurallar; docs/strategies.md)
Zamanlama: sinyal t kapanışı, giriş t+1 açılışı, çıkış t+h kapanışı; maliyet yön başına
config.TRANSACTION_COST + slippage. Tanımlar ve basitleştirmeler: docs/backtest.md.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Literal

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from bist import config
from bist.analytics import backtest as bt
from bist.analytics import events as ev
from bist.analytics import indicators as ind
from bist.analytics import relative as rel
from bist.analytics import strategies as st
from bist.analytics.calendar_patterns import SIGNIFICANCE, holm
from bist.datastore import load_prices, policy_rate_decisions, trading_calendar
from bist.datastore.sources import manifest_sha256
from bist.tools.core.basis import return_basis_warning
from bist.tools.core.envelope import (
    INSUFFICIENT_DATA,
    ParamError,
    ToolError,
    iso,
    make_envelope,
    pct,
    ratio,
    warning,
)
from bist.tools.core.quality import decide_gate
from bist.tools.core.registry import register
from bist.tools.core.universe import MARKET, UniverseFields, resolve_members, sector_benchmark
from bist.tools.core.view import pick
from bist.tools.core.window import WindowParams, resolve_window, validated
from bist.tools.reversal import Condition, EventType
from bist.tools.strategies import macro_ok, variant_inputs, variant_masks

VERSION = "1.0"
DEFAULT_HORIZONS = [5, 10, 20]
LOW_SAMPLE_TRADES = 20
FEW_SIGNALS_N = 30
HIGH_RETURN_EXCESS = 0.20  # XU100'e göre yıllık fark (20 puan)
FALSE_POSITIVES = 10
NO_UNIVERSE_MEMBER = "NO_UNIVERSE_MEMBER"
RULES = "strategies_v1"  # varyant kuralları; parametreler st.V1_PARAMS (fizibilite sonrası)


class CatchUpSettings(BaseModel):
    """sector_catch_up şablonu."""

    model_config = ConfigDict(extra="forbid")

    window: int = Field(default=20, ge=2, le=250, description="lag penceresi (işlem günü).")
    threshold_pp: float = Field(
        default=5.0, gt=0, le=50, description="Sinyal: lag <= -threshold (yüzde puan)."
    )
    require_sector_strong: bool = Field(
        default=False, description="Sektör getirisi XU100'ün üstünde olmalı (aynı pencere)."
    )
    technical_confirm: Literal["close_above_kama", "supertrend_up"] | None = Field(
        default=None, description="Ek teknik teyit (t gününde)."
    )


class ReversalSettings(BaseModel):
    """reversal_event şablonu."""

    model_config = ConfigDict(extra="forbid")

    event_type: EventType = Field(default="bb_lower_touch", description="Olay ailesi.")
    conditions: list[Condition] | None = Field(
        default=None, max_length=4, description="Olay anında sağlanması gereken koşullar."
    )


SETTINGS = {"sector_catch_up": CatchUpSettings, "reversal_event": ReversalSettings}


class BacktestParams(WindowParams, UniverseFields):
    strategy: Literal[
        "sector_catch_up", "reversal_event", "variant_a", "variant_b", "variant_c", "variant_d"
    ] = Field(
        description="Strateji şablonu veya varyant (A teknik, B +sektör, C +temel, D +makro)."
    )
    strategy_params: CatchUpSettings | ReversalSettings | None = Field(
        default=None,
        description="Şablon parametreleri; verilmezse varsayılanlar. Varyantlarda verilmez.",
    )
    horizons: list[int] = Field(
        default=DEFAULT_HORIZONS,
        min_length=1,
        max_length=5,
        description="Sinyal çalışması ufukları (işlem günü, 1-60); hold her zaman eklenir.",
    )
    hold: int = Field(default=10, ge=1, le=60, description="Portföyde elde tutma (işlem günü).")
    slippage: float = Field(
        default=0.0005, ge=0, le=0.02, description="Yön başına kayma (0.0005 = 5 baz puan)."
    )
    split_date: date | None = Field(
        default=None, description="Örneklem içi (<) / dışı (>=) ayrımı için tarih."
    )

    @model_validator(mode="before")
    @classmethod
    def _settings_by_strategy(cls, data: Any) -> Any:
        if isinstance(data, dict) and data.get("strategy") in SETTINGS:
            settings = data.get("strategy_params")
            model = SETTINGS[data["strategy"]]
            if settings is None or isinstance(settings, dict):
                data = data | {"strategy_params": model(**(settings or {}))}
        return data

    @field_validator("horizons")
    @classmethod
    def _horizons(cls, value: list[int]) -> list[int]:
        if not all(1 <= h <= 60 for h in value):
            raise ParamError("ufuklar 1-60 işlem günü olmalı", "horizons must be 1-60 trading days")
        return value

    @model_validator(mode="after")
    def _check(self) -> BacktestParams:
        self.check_exactly_one()
        if self.strategy in st.VARIANTS:
            if self.strategy_params is not None:
                raise ParamError(
                    f"{self.strategy} için strategy_params verilmez (kurallar sabit: {RULES})",
                    f"do not give strategy_params for {self.strategy} (fixed rules: {RULES})",
                )
        elif not isinstance(self.strategy_params, SETTINGS[self.strategy]):
            raise ParamError(
                f"{self.strategy} için strategy_params uyumsuz",
                f"strategy_params do not match {self.strategy}",
            )
        self.horizons = sorted(set(self.horizons) | {self.hold})
        return self


def load_market(symbols: list[str], as_of: pd.Timestamp, calendar: pd.DatetimeIndex) -> tuple:
    """(düzeltilmiş açılış, düzeltilmiş kapanış (son bilinen), ham fiyat tabloları)."""
    frames = {s: load_prices(s, end=iso(as_of)) for s in symbols}
    close = rel.aligned_closes({s: f["adj_close"] for s, f in frames.items()}, calendar)
    open_ = pd.DataFrame(
        {s: (f["open"] * f["adj_close"] / f["close"]).reindex(calendar) for s, f in frames.items()}
    )
    return open_, close, frames


def catch_up_signals(settings, members, universe, close, frames, sector_index):
    """(giriş maskesi, lag tablosu, yön): lag <= -eşik bölgesine giriş + filtreler."""
    window = settings.window
    returns = rel.window_returns(close[members], window)
    lags = rel.lag_vs_others(returns)[universe]
    condition = lags <= -settings.threshold_pp / 100
    if settings.require_sector_strong:
        sector = (
            rel.window_returns(close[[sector_index]], window)[sector_index]
            if sector_index != MARKET
            else rel.group_median(returns)
        )
        market = rel.window_returns(close[[MARKET]], window)[MARKET]
        strong = (sector - market) > 0
        condition = condition & pd.DataFrame({s: strong for s in universe})
    if settings.technical_confirm:
        confirm = {}
        for symbol in universe:
            ohlc = ind.adjusted_ohlc(frames[symbol])
            if settings.technical_confirm == "close_above_kama":
                flag = ohlc["close"] > ind.kama(ohlc["close"])
            else:
                flag = ind.supertrend(ohlc)["supertrend_direction"] > 0
            confirm[symbol] = flag.reindex(close.index).fillna(False).astype(bool)
        condition = condition & pd.DataFrame(confirm)
    entries = bt.zone_entries(condition)
    return entries, lags, 1


def _reversal_signals(settings, universe, close, frames, market_close):
    """(olay maskesi, yön tablosu): olay günü ve koşulların hepsi t'de doğru."""
    masks, directions = {}, {}
    for symbol in universe:
        ohlc = ind.adjusted_ohlc(frames[symbol])
        values = ind.compute(ohlc)
        state = ev.states(ohlc, values, market_close)
        flags = ev.condition_flags(state)
        events = ev.detect_events(ohlc, values, settings.event_type)
        mask = pd.Series(False, index=ohlc.index)
        mask.loc[events.index] = True
        if settings.conditions:
            mask &= ev.condition_mask(flags, settings.conditions).fillna(False).astype(bool)
        masks[symbol] = mask.reindex(close.index).fillna(False).astype(bool)
        direction = pd.Series(ev.EVENT_DIRECTIONS[settings.event_type] or 1, index=ohlc.index)
        direction.loc[events.index] = events
        directions[symbol] = direction.reindex(close.index).fillna(1).astype(int)
    return pd.DataFrame(masks), pd.DataFrame(directions)


def variant_signals(variant, group, members, close, frames, as_of):
    """(varyant maskesi, yön): strategies_v1 kuralları, st.V1_PARAMS, girdiler as_of'a göre."""
    inputs = variant_inputs({group or "selection": members}, frames, close, as_of)
    macro = macro_ok(close.index, as_of, st.V1_PARAMS)
    masks = variant_masks(inputs, macro, close.index, st.V1_PARAMS)
    mask = pd.DataFrame({s: m[variant] for s, m in masks.items()})
    return mask, pd.DataFrame(1, index=mask.index, columns=mask.columns)


def _study(table, base_tables, horizons, measure, hold) -> dict:
    cells, raw_p = {}, []
    for h in horizons:
        stats = bt.study_stats(table, h, measure)
        base_rates = {d: bt.study_stats(b, h, measure)["hit_rate"] for d, b in base_tables.items()}
        done = table[table[f"complete_{h}"]] if len(table) else table
        weights = done["direction"].value_counts(normalize=True) if len(done) else None
        base = (
            sum(weights.get(d, 0) * (r or 0) for d, r in base_rates.items())
            if weights is not None and len(weights)
            else next(iter(base_rates.values()))
        )
        cells[str(h)] = {
            "n": stats["n"],
            "n_incomplete": stats["n_incomplete"],
            "hits": stats["hits"],
            "hit_rate_pct": pct(stats["hit_rate"]),
            "base_hit_rate_pct": pct(base),
            "p_value": ratio(p_value := ev.binomial_p_value(stats["hits"], stats["n"], base)),
            "closed": stats["closed"],
            "closing_rate_pct": pct(stats["closing_rate"]),
            "mean_closed_share": ratio(stats["mean_closed_share"]),
            "median_closed_share": ratio(stats["median_closed_share"]),
            "false_positive_rate_pct": pct(stats["false_positive_rate"]),
            "mean_relative_pct": pct(stats["mean_relative"]),
            "median_relative_pct": pct(stats["median_relative"]),
            "mean_absolute_pct": pct(stats["mean_absolute"]),
            "median_absolute_pct": pct(stats["median_absolute"]),
            "n_overlapping": bt.overlapping_count(table, h),
        }
        raw_p.append(p_value)
    # Test edilen ufuklar tek ailedir: Holm düzeltmeli p ve buna göre anlamlılık (karar alanı).
    for cell, adjusted in zip(cells.values(), holm(raw_p), strict=True):
        cell["p_holm"] = ratio(adjusted)
        cell["significant"] = None if adjusted is None else bool(adjusted < SIGNIFICANCE)
    key = f"rel_{hold}" if measure == "relative" else f"abs_{hold}"
    ranked = table[table[f"complete_{hold}"]].copy() if len(table) else table
    if len(ranked):
        ranked["score"] = (
            ranked[key] if measure == "relative" else (ranked["direction"] * ranked[key])
        )
        ranked = ranked.sort_values(["score", "date", "symbol"]).head(FALSE_POSITIVES)
    false_positives = [
        {
            "date": iso(r.date),
            "ticker": r.symbol,
            "signal_lag_pp": pct(r.signal_value) if measure == "relative" else None,
            "direction": "up" if r.direction > 0 else "down",
            f"relative_{hold}d_pct": pct(getattr(r, f"rel_{hold}")),
            f"absolute_{hold}d_pct": pct(getattr(r, f"abs_{hold}")),
        }
        for r in ranked.itertuples()
    ]
    return {
        "measure": "relative_to_peers" if measure == "relative" else "directional_absolute",
        "return_basis": "gross (maliyetsiz)",
        "n_signals": len(table),
        "signals_by_ticker": table["symbol"].value_counts().sort_index().to_dict()
        if len(table)
        else {},
        "holm_family": [int(h) for h in cells],
        "horizons": cells,
        "false_positives": false_positives,
    }


def _perf(daily: pd.Series, rf: pd.Series) -> dict:
    p = bt.performance(daily, rf)
    return {
        "cumulative_pct": pct(p["cumulative"]),
        "annual_pct": pct(p["annual"]),
        "sharpe": ratio(p["sharpe"]),
        "max_drawdown_pct": pct(p["max_drawdown"]),
    }


def _portfolio(signals, open_, close, rf, days, universe, sector_index, hold, cost) -> dict:
    sim = bt.simulate_portfolio(signals, open_, close, rf, days, universe, hold, cost)
    trades = sim["trades"]
    done = trades[trades["complete"]]
    strategy = bt.performance(sim["daily"], rf)
    benchmarks = {
        "buy_and_hold": bt.buy_and_hold(open_, close, days, universe, cost),
        MARKET: bt.buy_and_hold(open_, close, days, [MARKET]),
        "money_market": rf.loc[days],
    }
    if sector_index != MARKET:
        benchmarks[sector_index] = bt.buy_and_hold(open_, close, days, [sector_index])
    bench_perf = {name: bt.performance(series, rf) for name, series in benchmarks.items()}
    return {
        "period": {"start": iso(days[0]), "end": iso(days[-1]), "days": len(days)},
        "hold_days": hold,
        "cost_per_side_pct": pct(cost),
        "n_sleeves": len(universe),
        "trades": {
            "n": len(trades),
            "n_complete": len(done),
            "n_incomplete": int((~trades["complete"]).sum()),
            "hit_rate_pct": pct((done["net_return"] > 0).mean()) if len(done) else None,
            "mean_net_return_pct": pct(done["net_return"].mean()) if len(done) else None,
            "avg_holding_days": ratio(trades["holding_days"].mean()) if len(trades) else None,
            "skipped_signals": sim["skipped_signals"],
        },
        "strategy": _perf(sim["daily"], rf),
        "exposure_pct": pct(sim["exposure"].mean()),
        "return_from_positions_pct": pct(sim["position_part"].sum()),
        "return_from_cash_pct": pct(sim["cash_part"].sum()),
        "benchmarks": {name: _perf(series, rf) for name, series in benchmarks.items()},
        "excess_vs": {
            name: {
                "cumulative_pp": pct(strategy["cumulative"] - perf["cumulative"]),
                "annual_pp": pct(strategy["annual"] - perf["annual"]),
            }
            for name, perf in bench_perf.items()
        },
        "_raw": {
            "strategy": strategy,
            "benchmarks": bench_perf,
            "n_complete": len(done),
            "n_incomplete": int((~trades["complete"]).sum()),
        },
    }


def section_stats(
    table,
    base_tables,
    horizons,
    measure,
    hold,
    long_signals,
    open_,
    close,
    rf,
    days,
    universe,
    sector_index,
    cost,
    portfolio_ok,
) -> dict:
    study = _study(table, base_tables, horizons, measure, hold)
    portfolio = (
        _portfolio(long_signals, open_, close, rf, days, universe, sector_index, hold, cost)
        if portfolio_ok and len(days) > 1
        else None
    )
    return {"signal_study": study, "portfolio": portfolio}


def section_warnings(section: dict, hold: int, members: list[str]) -> list[dict]:
    out = []
    cell = section["signal_study"]["horizons"][str(hold)]
    portfolio = section["portfolio"]
    raw = portfolio["_raw"] if portfolio else None
    n_trades = raw["n_complete"] if raw else cell["n"]
    if n_trades < LOW_SAMPLE_TRADES or cell["n"] < LOW_SAMPLE_TRADES:
        out.append(
            warning(
                "LOW_SAMPLE",
                f"Tamamlanmış işlem/sinyal sayısı düşük (portföy: "
                f"{n_trades}, sinyal çalışması h={hold}: {cell['n']}; en az "
                f"{LOW_SAMPLE_TRADES} önerilir).",
            )
        )
    incomplete = sum(c["n_incomplete"] for c in section["signal_study"]["horizons"].values())
    if incomplete or (raw and raw["n_incomplete"]):
        out.append(
            warning(
                "INCOMPLETE_TRADES",
                "Bazı sinyallerin/işlemlerin ufku as_of veya "
                "dönem sonunda tamamlanmadı; istatistiklere girmedi (portföyde son "
                "kapanışla değerlendi).",
            )
        )
    if cell["n_overlapping"]:
        out.append(
            warning(
                "OVERLAPPING_SIGNALS",
                f"h={hold} ufkunda {cell['n_overlapping']} "
                "sinyal aynı hissede öncekiyle çakışıyor; gözlemler bağımsız değil, "
                "p-değerleri iyimser olabilir.",
            )
        )
    if raw:
        strategy, market = raw["strategy"], raw["benchmarks"][MARKET]
        if (
            raw["n_complete"] < FEW_SIGNALS_N
            and strategy["annual"] is not None
            and market["annual"] is not None
            and strategy["annual"] - market["annual"] > HIGH_RETURN_EXCESS
        ):
            out.append(
                warning(
                    "FEW_SIGNALS_HIGH_RETURN",
                    f"Az işlemle ({raw['n_complete']}) "
                    "yüksek getiri: XU100'e göre yıllık fark "
                    f"{pct(strategy['annual'] - market['annual'])} puan. Sonuç "
                    "birkaç işleme bağlı olabilir (PDF §18).",
                )
            )
        money = raw["benchmarks"]["money_market"]
        if strategy["cumulative"] is not None and strategy["cumulative"] < money["cumulative"]:
            out.append(
                warning(
                    "BELOW_MONEY_MARKET",
                    "Strateji, tamamen nakitte politika faizi "
                    f"getirisinin altında kaldı (strateji {pct(strategy['cumulative'])}"
                    f"%, para piyasası {pct(money['cumulative'])}%).",
                )
            )
    if len(members) < config.MIN_PEER_GROUP_SIZE:
        out.append(
            warning(
                "PEER_GROUP_SMALL",
                f"Grupta {len(members)} üye var; peer medyanı tek hisseye dayanıyor.",
            )
        )
    return out


def walk_forward_study(table, days, measure, hold, base_fn) -> dict | None:
    """§18 walk-forward: sabit kuralın örtüşmeyen dilimlerdeki örneklem dışı tutarlılığı.

    Dilimler sondan başa kurulur (bt.walk_forward_folds); hold ufkunda dilim başına isabet,
    taban oran ve binom p; dilimler ayrı bir Holm ailesidir. base_fn(lo, hi) dilimin taban
    tablolarını verir (tüm dönemle aynı tanım).
    """
    if len(days) < 2 * bt.WALK_FORWARD_DAYS:
        return None
    folds, raw_p = [], []
    key = "mean_relative_pct" if measure == "relative" else "mean_absolute_pct"
    for lo, hi, partial in bt.walk_forward_folds(days):
        sub = table[(table["date"] >= lo) & (table["date"] <= hi)] if len(table) else table
        cell = _study(sub, base_fn(lo, hi), [hold], measure, hold)["horizons"][str(hold)]
        folds.append(
            {
                "start": iso(lo),
                "end": iso(hi),
                "partial": partial,
                "n": cell["n"],
                "hit_rate_pct": cell["hit_rate_pct"],
                "base_hit_rate_pct": cell["base_hit_rate_pct"],
                "p_value": cell["p_value"],
                key: cell[key],
            }
        )
        raw_p.append(cell["p_value"])
    for fold, adjusted in zip(folds, holm(raw_p), strict=True):
        fold["p_holm"] = ratio(adjusted)
        fold["significant"] = None if adjusted is None else bool(adjusted < SIGNIFICANCE)
    rates = [f["hit_rate_pct"] for f in folds if f["hit_rate_pct"] is not None]
    above = [
        f
        for f in folds
        if f["hit_rate_pct"] is not None
        and f["base_hit_rate_pct"] is not None
        and f["hit_rate_pct"] > f["base_hit_rate_pct"]
    ]
    return {
        "fold_days": bt.WALK_FORWARD_DAYS,
        "horizon": hold,
        "summary": {
            "n_folds": len(folds),
            "n_partial": sum(f["partial"] for f in folds),
            "folds_above_base": len(above),
            "folds_significant": sum(bool(f["significant"]) for f in folds),
            "hit_rate_min_pct": min(rates) if rates else None,
            "hit_rate_max_pct": max(rates) if rates else None,
        },
        "folds": folds,
    }


def _strip(section: dict | None) -> dict | None:
    if section and section.get("portfolio"):
        section["portfolio"].pop("_raw", None)
    return section


# Görünümde n_incomplete yok: tam zarfta ve INCOMPLETE_TRADES uyarısında (bütçe).
STUDY_KEYS = (
    "n",
    "hit_rate_pct",
    "base_hit_rate_pct",
    "significant",
    "p_holm",
    "p_value",
    "closing_rate_pct",
    "mean_relative_pct",
    "mean_absolute_pct",
)
# Görünüm bütçesi: n_overlapping (OVERLAPPING_SIGNALS uyarısında) ve catch-up'ta mutlak getiri
# (göreli ölçü esastır) görünümde yok; tam zarfta kalır.
RELATIVE_VIEW_DROP = ("mean_absolute_pct",)


SPLIT_STUDY_KEYS = (
    "n",
    "hit_rate_pct",
    "base_hit_rate_pct",
    "significant",
    "p_holm",
    "p_value",
    "closing_rate_pct",
)


def _section_view(section: dict | None, detail: bool = True, hold: int = 10) -> dict | None:
    """detail=False (split dönemleri): yalnız hold ufku; en kötü sinyaller ve benchmark yok."""
    if not section:
        return None
    study, portfolio = section["signal_study"], section.get("portfolio")
    keys = STUDY_KEYS if detail else SPLIT_STUDY_KEYS
    if study["measure"] == "relative_to_peers":
        keys = tuple(k for k in keys if k not in RELATIVE_VIEW_DROP)
    hold_cell = study["horizons"].get(str(hold), {})
    view = {
        "signal_study": {
            # Split dönemlerinde ölçü ve Holm ailesi ana bölümle aynıdır (tekrar edilmez).
            **pick(study, ("measure", "n_signals", "holm_family") if detail else ("n_signals",)),
            # §31: medyan kapanma payı ve yanlış pozitif oranı yalnız ana bölümde, hold ufkunda.
            "at_hold": pick(hold_cell, ("median_closed_share", "false_positive_rate_pct"))
            if detail
            else None,
            "horizons": {
                h: pick(c, keys) for h, c in study["horizons"].items() if detail or h == str(hold)
            },
        }
    }
    if detail:
        view["signal_study"]["false_positives"] = study["false_positives"][:5]
    if portfolio and not detail:
        view["portfolio"] = {
            "strategy": pick(portfolio["strategy"], ("annual_pct", "sharpe")),
            "n_complete": portfolio["trades"]["n_complete"],
            "excess_annual_pp": {k: v["annual_pp"] for k, v in portfolio["excess_vs"].items()},
        }
    elif portfolio:
        view["portfolio"] = {
            **pick(
                portfolio,
                (
                    "hold_days",
                    "strategy",
                    "exposure_pct",
                    "return_from_positions_pct",
                    "return_from_cash_pct",
                ),
            ),
            "trades": pick(
                portfolio["trades"],
                (
                    "n_complete",
                    "n_incomplete",
                    "hit_rate_pct",
                    "mean_net_return_pct",
                    "skipped_signals",
                ),
            ),
            "benchmarks": {
                k: pick(v, ("cumulative_pct", "annual_pct"))
                for k, v in portfolio["benchmarks"].items()
            },
            "excess_vs": portfolio["excess_vs"],
        }
    return view


def _model_view(result: dict, params: dict) -> dict:
    """Model görünümü: ufuk başına çekirdek ölçüler, en kötü 5 sinyal, portföy özeti."""
    portfolio = result.get("portfolio") or {}
    money = portfolio.get("excess_vs", {}).get("money_market", {})
    view = {
        # Para piyasasının altında kalma, karar için en üstte (BELOW_MONEY_MARKET).
        "below_money_market": None
        if money.get("cumulative_pp") is None
        else bool(money["cumulative_pp"] < 0),
        **pick(result, ("strategy", "group", "universe_tickers")),
        **({"rules": result["variant_rules"]["version"]} if "variant_rules" in result else {}),
        "sector_benchmark": result["sector_benchmark"]["symbol"],
        **_section_view(result),
    }
    walk = result.get("walk_forward")
    if walk:
        # Dilim uzunluğu (126) ve ufuk (hold) sabit: tam zarfta ve docs/backtest.md'de (bütçe).
        view["walk_forward"] = {
            "summary": pick(
                walk["summary"],
                (
                    "n_folds",
                    "folds_above_base",
                    "folds_significant",
                    "hit_rate_min_pct",
                    "hit_rate_max_pct",
                ),
            )
        }
        if not result.get("split"):  # dilim satırları yalnız split yokken (bütçe)
            keep = ("start", "partial", "n", "hit_rate_pct", "base_hit_rate_pct", "p_holm")
            view["walk_forward"]["folds"] = [pick(f, keep) for f in walk["folds"]]
    if result.get("split"):
        split = result["split"]
        view["split"] = {
            "date": split["date"],
            "in_sample": _section_view(split["in_sample"], False, params.get("hold", 10)),
            "out_of_sample": _section_view(split["out_of_sample"], False, params.get("hold", 10)),
        }
    return view


@register(
    "run_backtest",
    VERSION,
    "Bir strateji şablonunu (sector_catch_up: grubunun gerisinde kalan hisse; reversal_event: "
    "teknik dönüş olayı) veya sabit kurallı varyantı (variant_a..variant_d) geçmişte sınar: "
    "sinyal çalışması (isabet, kapanma, taban oran, p-değeri, en kötü sinyaller) ve maliyetli "
    "portföy simülasyonu (getiri, Sharpe, düşüş, al-tut / XU100 / sektör / para piyasası "
    "karşılaştırması).",
    BacktestParams,
    result_view=_model_view,
    short_description=(
        "Strateji şablonunu veya varyantı (variant_a..d) geçmişte sınar; group, tickers "
        "veya ticker'dan yalnız biri verilir. Sinyal isabeti, taban oran, p-değeri ve maliyetli "
        "portföy sonucunu verir."
    ),
    advanced=(
        "strategy_params.window",
        "strategy_params.threshold_pp",
        "hold",
        "slippage",
    ),
)
def run_run_backtest(params: BacktestParams) -> dict:
    start, end, as_of, warnings = resolve_window(params)
    mode, group, members = resolve_members(params)
    universe = [m for m in members if m in config.UNIVERSE]
    if not universe:
        raise ToolError(
            NO_UNIVERSE_MEMBER,
            "Seçimde analiz evreni hissesi yok; sinyal yalnız UNIVERSE hisselerinde üretilir.",
        )
    sector_index, rule = sector_benchmark(mode, group, members)
    calendar = trading_calendar()
    calendar = calendar[calendar <= as_of]
    symbols = list(dict.fromkeys([*members, sector_index, MARKET]))
    open_, close, frames = load_market(symbols, as_of, calendar)
    days = calendar[(calendar >= start) & (calendar <= end)]
    if len(days) < 2:
        raise ToolError(INSUFFICIENT_DATA, f"{iso(start)}..{iso(end)} penceresinde işlem günü yok.")
    peers = {s: [m for m in members if m != s] for s in universe} if len(members) > 1 else {}
    decisions = policy_rate_decisions(iso(as_of))
    rf = bt.daily_risk_free(decisions.set_index("effective_date")["rate"], calendar)
    settings = params.strategy_params
    cost = config.TRANSACTION_COST + params.slippage

    if params.strategy == "sector_catch_up":
        mask, values, direction = catch_up_signals(
            settings, members, universe, close, frames, sector_index
        )
        measure, family_direction = "relative", 1
        base_values = values
    elif params.strategy in st.VARIANTS:
        mask, direction = variant_signals(params.strategy, group, members, close, frames, as_of)
        values, measure, base_values, family_direction = None, "directional", None, 1
    else:
        mask, direction = _reversal_signals(settings, universe, close, frames, close[MARKET])
        values, measure, base_values = None, "directional", None
        family_direction = ev.EVENT_DIRECTIONS[settings.event_type]
    signals = bt.signals_from_mask(mask, start, end, values, direction)
    table = bt.attach_outcomes(signals, open_, close, peers, params.horizons)
    base_directions = [1, -1] if family_direction == 0 else [family_direction]
    portfolio_ok = family_direction != -1
    if not portfolio_ok:
        warnings.append(
            warning(
                "NOT_APPLICABLE_SHORT",
                "Düşüş yönlü olay: portföy yalnız long; "
                "portföy bölümü uygulanmadı (BIST'te açığa satış kısıtlı).",
            )
        )
    long_signals = signals[signals["direction"] > 0]

    def section(sig_table, long_sig, lo, hi):
        sub_days = days[(days >= lo) & (days <= hi)]
        base = {
            d: bt.all_days_table(
                open_, close, universe, peers, lo, hi, params.horizons, base_values, d
            )
            for d in base_directions
        }
        return section_stats(
            sig_table,
            base,
            params.horizons,
            measure,
            params.hold,
            long_sig,
            open_,
            close,
            rf,
            sub_days,
            universe,
            sector_index,
            cost,
            portfolio_ok,
        )

    full = section(table, long_signals, start, end)

    def fold_base(lo, hi):
        return {
            d: bt.all_days_table(
                open_, close, universe, peers, lo, hi, [params.hold], base_values, d
            )
            for d in base_directions
        }

    walk_forward = walk_forward_study(table, days, measure, params.hold, fold_base)
    warnings += section_warnings(full, params.hold, members)
    # BELOW_MONEY_MARKET karar için en önemli uyarı: listenin başında.
    warnings.sort(key=lambda w: w["code"] != "BELOW_MONEY_MARKET")
    warnings += return_basis_warning([MARKET, sector_index])
    result = {
        "strategy": params.strategy,
        "mode": mode,
        "group": group,
        "universe_tickers": universe,
        "peer_only_tickers": [m for m in members if m in config.PEER_ONLY],
        "sector_benchmark": {"symbol": sector_index, "rule": rule},
        "timing": "sinyal t kapanışı; giriş t+1 açılış (düzeltilmiş); çıkış t+h kapanış",
        "signal_study": full["signal_study"],
        "portfolio": _strip(full)["portfolio"],
        "walk_forward": walk_forward,
    }
    if params.strategy in st.VARIANTS:
        result["variant_rules"] = {"version": RULES, "params": st.V1_PARAMS.as_dict()}
    if walk_forward is None:
        warnings.append(
            warning(
                "WALK_FORWARD_SHORT",
                f"Pencere {len(days)} işlem günü, walk-forward için en az "
                f"{2 * bt.WALK_FORWARD_DAYS} gerekir (iki {bt.WALK_FORWARD_DAYS} günlük dilim).",
            )
        )
    if params.split_date:
        split = pd.Timestamp(params.split_date)
        before = days[days < split]
        after = days[days >= split]
        if len(before) > 1 and len(after) > 1:
            in_table = table[table["date"] < split]
            out_table = table[table["date"] >= split]
            result["split"] = {
                "date": iso(split),
                "in_sample": _strip(
                    section(in_table, long_signals[long_signals["date"] < split], start, before[-1])
                ),
                "out_of_sample": _strip(
                    section(out_table, long_signals[long_signals["date"] >= split], after[0], end)
                ),
            }
    cell = full["signal_study"]["horizons"][str(params.hold)]
    gate = decide_gate(warnings, 0, len(days))
    if cell["n"] < LOW_SAMPLE_TRADES:
        gate = config.Gate.INVESTIGATE
    normalized = params.model_dump() | {
        "as_of": as_of,
        "end": params.end or as_of,
        "cost_per_side": cost,
        "transaction_cost": config.TRANSACTION_COST,
        "risk_free": "TCMB politika faizi (point-in-time; policy_rate_decisions.csv)",
    }
    return make_envelope(
        tool="run_backtest",
        version=VERSION,
        as_of=as_of,
        params=normalized,
        window=(days[0], days[-1]),
        result=result,
        n_observations=len(days),
        warnings=warnings,
        gate=gate,
        sources=[
            {"dataset": d, "key": k, "manifest_sha256": manifest_sha256(d, k)}
            for d, k in [*(("prices", s) for s in symbols), *_variant_sources(params.strategy)]
        ],
    )


def _variant_sources(strategy: str) -> list[tuple[str, str]]:
    """Varyantın ek veri kaynakları: C temel (KAP), D makro (USD/TRY; PPK referans tablosu)."""
    extra = []
    if strategy in ("variant_c", "variant_d"):
        extra.append(("kap", "statements.parquet"))
    if strategy == "variant_d":
        extra.append(("macro", "usdtry"))
    return extra


def run_backtest(
    strategy: str,
    start: str | date,
    end: str | date | None = None,
    as_of: str | date | None = None,
    group: str | None = None,
    tickers: list[str] | None = None,
    ticker: str | None = None,
    strategy_params: dict | None = None,
    horizons: list[int] | None = None,
    hold: int = 10,
    slippage: float = 0.0005,
    split_date: str | date | None = None,
) -> dict:
    """Doğrudan Python çağrısı. as_of > analiz tarihi -> LookAheadError; diğer hatalar ToolError."""
    model = validated(
        BacktestParams,
        strategy=strategy,
        start=start,
        end=end,
        as_of=as_of,
        group=group,
        tickers=tickers,
        ticker=ticker,
        strategy_params=strategy_params,
        horizons=horizons or DEFAULT_HORIZONS,
        hold=hold,
        slippage=slippage,
        split_date=split_date,
    )
    return run_run_backtest(model)
