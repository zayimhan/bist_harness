"""Strateji varyantlarının yan yana karşılaştırması (PREVIEW_STRATEGIES; docs/strategies.md).

Kayıt defterine eklenmez, modele açılmaz: Faz 4 harness'i çağırır. Kurallar `strategies_v1`
(`analytics.strategies.V1_PARAMS`), dönemler `DEV_PERIOD`/`TEST_PERIOD`, ufuk hold = 10.

- Evren: peer grubu olan 22 evren hissesi; tüm satırlar aynı evrende ve aynı motorla
  (`tools.backtest`: sinyal çalışması, portföy, walk-forward, uyarılar).
- Varyantlar tek Holm ailesidir (her dönemde ayrı). Seçim yalnız test döneminde yapılır;
  geliştirme dönemi betimseldir.
- Referans satırları (Holm ailesine girmez, seçime katılmaz): `sector_catch_up` (varsayılan
  ayarlar, grupların birleşimi, aynı yönlü mutlak ölçü) ve tüm günlerin taban oranı.
- İç içe varyantlar arasında formal fark testi yapılmaz (örneklemler bağımsız değil); farklar
  yalnız betimseldir.
"""

from __future__ import annotations

import pandas as pd

from bist import config
from bist.analytics import backtest as bt
from bist.analytics import strategies as st
from bist.analytics.calendar_patterns import SIGNIFICANCE
from bist.datastore import check_as_of, policy_rate_decisions, trading_calendar
from bist.tools import strategies as ts
from bist.tools.backtest import (
    RULES,
    CatchUpSettings,
    catch_up_signals,
    load_market,
    section_stats,
    section_warnings,
    walk_forward_study,
)
from bist.tools.core.envelope import iso, pct, ratio
from bist.tools.core.universe import MARKET

HOLD = 10
SLIPPAGE = 0.0005  # run_backtest varsayılanı
REFERENCES = ("sector_catch_up", "all_days")
MEASURE = "directional"


def _context(as_of: pd.Timestamp) -> dict:
    """Ortak veri: 22 hisse, grup üyeleri (sepet dahil), fiyatlar, peer'ler, faiz."""
    groups = ts.peer_groups()
    members = list(dict.fromkeys(m for g in groups.values() for m in g))
    universe = [m for m in members if m in config.UNIVERSE]
    calendar = trading_calendar()
    calendar = calendar[calendar <= as_of]
    open_, close, frames = load_market([*members, MARKET], as_of, calendar)
    peers = {
        s: [m for m in g if m != s] for g in groups.values() for s in g if s in config.UNIVERSE
    }
    decisions = policy_rate_decisions(iso(as_of))
    rf = bt.daily_risk_free(decisions.set_index("effective_date")["rate"], calendar)
    return {
        "groups": groups,
        "universe": universe,
        "calendar": calendar,
        "open": open_,
        "close": close,
        "frames": frames,
        "peers": peers,
        "rf": rf,
        "as_of": as_of,
    }


def _masks(ctx: dict, variants: tuple[str, ...]) -> dict[str, pd.DataFrame]:
    """Satır adı -> (gün x hisse) sinyal maskesi: varyantlar ve sector_catch_up referansı."""
    close, frames, as_of = ctx["close"], ctx["frames"], ctx["as_of"]
    inputs = ts.variant_inputs(ctx["groups"], frames, close, as_of)
    macro = ts.macro_ok(close.index, as_of, st.V1_PARAMS)
    per_symbol = ts.variant_masks(inputs, macro, close.index, st.V1_PARAMS)
    masks = {v: pd.DataFrame({s: m[v] for s, m in per_symbol.items()}) for v in variants}
    catch_up = []
    for members in ctx["groups"].values():
        universe = [m for m in members if m in config.UNIVERSE]
        entries, _, _ = catch_up_signals(
            CatchUpSettings(), members, universe, close, frames, MARKET
        )
        catch_up.append(entries[universe])
    masks["sector_catch_up"] = pd.concat(catch_up, axis=1).fillna(False).astype(bool)
    return masks


def _row(ctx: dict, mask: pd.DataFrame, lo, hi, base: dict, cost: float) -> dict:
    """Bir satırın [lo, hi] dönemindeki metrikleri (hold ufku)."""
    days = ctx["calendar"][(ctx["calendar"] >= lo) & (ctx["calendar"] <= hi)]
    open_, close, universe = ctx["open"], ctx["close"], ctx["universe"]
    signals = bt.signals_from_mask(mask, lo, hi)
    table = bt.attach_outcomes(signals, open_, close, ctx["peers"], [HOLD])
    section = section_stats(
        table, base, [HOLD], MEASURE, HOLD, signals, open_, close, ctx["rf"], days,
        universe, MARKET, cost, True,
    )  # fmt: skip

    def fold_base(f_lo, f_hi):
        return {1: base[1][(base[1]["date"] >= f_lo) & (base[1]["date"] <= f_hi)]}

    walk = walk_forward_study(table, days, MEASURE, HOLD, fold_base)
    cell = section["signal_study"]["horizons"][str(HOLD)]
    portfolio = section["portfolio"]
    codes = [w["code"] for w in section_warnings(section, HOLD, universe)]
    net = st.net_return(table.loc[table[f"complete_{HOLD}"], f"abs_{HOLD}"], cost)
    return {
        "n_signals": len(table),
        "n": cell["n"],
        "hit_rate_pct": cell["hit_rate_pct"],
        "base_hit_rate_pct": cell["base_hit_rate_pct"],
        "p_value": cell["p_value"],
        "mean_net_return_pct": pct(net.mean()) if len(net) else None,
        "median_net_return_pct": pct(net.median()) if len(net) else None,
        "false_positive_rate_pct": cell["false_positive_rate_pct"],
        "walk_forward": walk["summary"] if walk else None,
        "portfolio": _portfolio(portfolio),
        "below_money_market": "BELOW_MONEY_MARKET" in codes,
        "low_sample": low_sample(cell["n"], codes),
        "warnings": codes,
    }


def _portfolio(portfolio: dict | None) -> dict | None:
    """Portföy özeti; işlem yoksa (ör. dönem analiz tarihinde çok kısa) None."""
    if not portfolio:
        return None
    return {
        "cumulative_pct": portfolio["strategy"]["cumulative_pct"],
        "annual_pct": portfolio["strategy"]["annual_pct"],
        "sharpe": portfolio["strategy"]["sharpe"],
        "max_drawdown_pct": portfolio["strategy"]["max_drawdown_pct"],
        "money_market_cumulative_pct": portfolio["benchmarks"]["money_market"]["cumulative_pct"],
        "excess_vs_money_market_pp": portfolio["excess_vs"]["money_market"]["cumulative_pp"],
        "excess_vs_xu100_pp": portfolio["excess_vs"][MARKET]["cumulative_pp"],
    }


def low_sample(n: int, codes: list[str]) -> bool:
    """strategies_v1: tamamlanan sinyal < MIN_SIGNALS (30) veya run_backtest LOW_SAMPLE (< 20)."""
    return n < st.MIN_SIGNALS or "LOW_SAMPLE" in codes


def _all_days_row(base: pd.DataFrame, cost: float) -> dict:
    """Taban satırı: penceredeki her (hisse, gün) sahte uzun sinyal (p yok)."""
    stats = bt.study_stats(base, HOLD, MEASURE)
    done = base.loc[base[f"complete_{HOLD}"], f"abs_{HOLD}"]
    net = st.net_return(done, cost)
    return {
        "n": stats["n"],
        "hit_rate_pct": pct(stats["hit_rate"]),
        "mean_net_return_pct": pct(net.mean()) if len(net) else None,
        "median_net_return_pct": pct(net.median()) if len(net) else None,
    }


def _period(ctx: dict, masks: dict, variants: tuple[str, ...], period, cost: float) -> dict | None:
    """Dönem bloğu; dönem analiz tarihinden sonra başlıyorsa None (look-ahead yok)."""
    lo, hi = pd.Timestamp(period[0]), min(pd.Timestamp(period[1]), ctx["as_of"])
    if lo > hi:
        return None
    base = {
        1: bt.all_days_table(
            ctx["open"], ctx["close"], ctx["universe"], ctx["peers"], lo, hi, [HOLD]
        )
    }
    rows = {v: _row(ctx, masks[v], lo, hi, base, cost) for v in variants}
    family = st.holm_family({v: rows[v]["p_value"] for v in variants}, SIGNIFICANCE)
    for v in variants:  # significant ham düzeltilmiş p'den (run_backtest ile aynı)
        rows[v].update(p_holm=ratio(family[v]["p_holm"]), significant=family[v]["significant"])
    references = {
        "sector_catch_up": _row(ctx, masks["sector_catch_up"], lo, hi, base, cost),
        "all_days": _all_days_row(base[1], cost),
    }
    return {
        "period": {"start": iso(lo), "end": iso(hi)},
        "holm_family": list(variants),
        "variants": rows,
        "references": references,
    }


NO_TEST = "test dönemi analiz tarihinden sonra başlıyor; seçim yapılmadı"


def selection(test: dict | None) -> dict:
    """strategies_v1 seçimi yalnız test bloğundan; seçilen/aday varyantın para piyasası durumu."""
    if test is None:
        return {"best": None, "candidate": None, "eligible": [], "money_market": None,
                "reason": NO_TEST}  # fmt: skip
    choice = st.select_best(test["variants"], SIGNIFICANCE)
    name = choice["candidate"]
    row = test["variants"].get(name) if name else None
    choice["money_market"] = (
        None
        if row is None
        else {
            "variant": name,
            "below_money_market": row["below_money_market"],
            "excess_vs_money_market_pp": (row["portfolio"] or {}).get("excess_vs_money_market_pp"),
        }
    )
    return choice


def compare_strategies(
    variants: tuple[str, ...] | list[str] = st.VARIANTS, as_of: str | None = None
) -> dict:
    """Varyantları geliştirme (betimsel) ve test (seçim) dönemlerinde yan yana verir."""
    variants = tuple(v for v in st.VARIANTS if v in set(variants))  # sabit sıra (eşitlik kuralı)
    if not variants:
        raise ValueError(f"varyant yok; geçerli: {', '.join(st.VARIANTS)}")
    as_of_ts = check_as_of(as_of or config.ANALYSIS_DATE)
    cost = config.TRANSACTION_COST + SLIPPAGE
    ctx = _context(as_of_ts)
    masks = _masks(ctx, variants)
    test = _period(ctx, masks, variants, st.TEST_PERIOD, cost)
    return {
        "rules": RULES,
        "params": st.V1_PARAMS.as_dict(),
        "as_of": iso(as_of_ts),
        "hold": HOLD,
        "cost_per_side_pct": pct(cost),
        "universe_tickers": ctx["universe"],
        "low_sample_threshold": st.MIN_SIGNALS,
        "test": test,
        "selection": selection(test),
        "development_descriptive": _period(ctx, masks, variants, st.DEV_PERIOD, cost),
        "notes": [
            "Seçim yalnız test dönemindendir; geliştirme dönemi betimseldir.",
            "Referans satırları Holm ailesine girmez ve seçime katılmaz.",
            "İç içe varyantlar arasında formal fark testi yoktur (örneklemler bağımsız değil); "
            "farklar betimseldir.",
            "İsabet ve p brüt getiriyle, ortalama/medyan getiri net (yön başına maliyet) verilir.",
        ],
    }
