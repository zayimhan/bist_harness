"""check_data_quality: Faz 1 veri kalite raporunun as_of'a göre hisse düzeyinde özeti.

Kurallar yenidir değil, ortaktır: fiyat durumu bist.datastore.quality.assess_prices, makro
tazelik macro_freshness, pencere uyarıları tools.core.quality.window_warnings (diğer
araçlarla aynı kodlar). Çıktı alanları PDF §22'deki terimlerle adlandırılır: warnings
(zarf), blocks, stale, leakage. Tanımlar: docs/data_quality.md.
"""

from __future__ import annotations

from datetime import date

import pandas as pd
from pydantic import ConfigDict, Field, model_validator

from bist import config
from bist.datastore import (
    check_as_of,
    fundamental_metrics,
    load_macro_series,
    load_prices,
    policy_rate_decisions,
    trading_calendar,
)
from bist.datastore.fundamentals import ias29_table, unreported_periods
from bist.datastore.quality import assess_prices, macro_freshness
from bist.datastore.sources import manifest_sha256
from bist.tools.core.envelope import iso, make_envelope, warning
from bist.tools.core.quality import window_warnings
from bist.tools.core.registry import register
from bist.tools.core.universe import MARKET, UniverseFields, resolve_members
from bist.tools.core.view import pick
from bist.tools.core.window import check_symbol, validated

VERSION = "1.0"
BLOCKING = (config.Gate.ANALYSIS_UNSAFE, config.Gate.HARD_BLOCK)


class QualityParams(UniverseFields):
    model_config = ConfigDict(extra="forbid")

    ticker: str | None = Field(default=None, description="Yalnız bu hisse (grubu gerekmez).")

    as_of: date | None = Field(
        default=None,
        description=f"Analiz tarihi; verilmezse {config.ANALYSIS_DATE}. Sonrası kullanılamaz.",
    )

    @model_validator(mode="after")
    def _exactly_one(self) -> QualityParams:
        self.check_exactly_one()
        return self


def _fundamentals(symbol: str, as_of: pd.Timestamp) -> dict:
    """Hissenin as_of'ta bilinen son raporu, UMS 29 durumu, bayraklar ve gelmemiş dönemler."""
    if symbol in config.PEER_ONLY:
        return {"status": "not_collected"}  # sepet hissesi: mali tablo alınmadı
    known = fundamental_metrics(symbol, as_of=iso(as_of))
    applies = ias29_table().loc[symbol, "applies"] if symbol in ias29_table().index else None
    ias29 = {True: "inflation_adjusted", False: "nominal"}.get(applies, "uncertain")
    if known.empty:
        return {"status": "no_visible_report", "ias29": ias29}
    last = known.iloc[-1]
    return {
        "status": "ok",
        "latest_period": last["period"],
        "announced": iso(last["available_from"]),
        "ias29": ias29,
        "flags": sorted({f for flags in known["quality_flags"] for f in flags.split(";") if f}),
        "not_yet_reported": [m["period"] for m in unreported_periods(known, as_of)],
    }


def _symbol_row(symbol: str, calendar: pd.DatetimeIndex, as_of: pd.Timestamp) -> tuple:
    """(satır, uyarılar, kapı). Kapı: fiyat kuralı ve mali tablo görünürlüğü."""
    price = assess_prices(symbol, calendar, as_of=iso(as_of))
    frame = load_prices(symbol, end=iso(as_of))
    warnings, _ = window_warnings(symbol, frame, pd.Timestamp(config.DATA_START), as_of)
    gate = config.Gate(price.status)
    row = {
        "ticker": symbol,
        "status": str(gate),
        "rows": price.rows,
        "first_date": price.first_date,
        "last_date": price.last_date,
        "missing_days": price.missing_days,
        "missing_volume_days": price.missing_volume_days,
        "limit_breaches": price.limit_breaches,
        "issues": price.issues or None,
        "corrections": price.corrections or None,
    }
    if symbol in config.INDICES:
        row["return_basis"] = "price_index"
        return row, warnings, gate
    fundamentals = _fundamentals(symbol, as_of)
    row["fundamentals"] = fundamentals
    if fundamentals["status"] == "no_visible_report":
        gate = config.Gate.worst([gate, config.Gate.ANALYSIS_UNSAFE])
        row["status"] = str(gate)
        warnings.append(
            warning(
                "NO_VISIBLE_REPORT",
                f"{symbol} için {iso(as_of)} itibarıyla açıklanmış mali tablo yok, temel analiz "
                "yapılamaz.",
            )
        )
    if fundamentals.get("ias29") == "uncertain":
        warnings.append(
            warning(
                "IAS29_UNCERTAIN",
                f"{symbol} için UMS 29 durumu belirsiz, TTM metrikleri hesaplanmaz.",
            )
        )
    if fundamentals.get("not_yet_reported"):
        warnings.append(
            warning(
                "PERIOD_NOT_YET_REPORTED",
                f"{symbol} raporu {iso(as_of)} itibarıyla açıklanmamış dönem(ler): "
                f"{', '.join(fundamentals['not_yet_reported'])} (dönem sonu geçti).",
                f"{symbol} periods not yet reported as of {iso(as_of)}: "
                f"{', '.join(fundamentals['not_yet_reported'])} (period ended).",
            )
        )
    return row, warnings, gate


def _stale(as_of: pd.Timestamp, rows: list[dict]) -> dict:
    """Makro serilerin ve raporların tazeliği (Faz 1 kuralı: günlük 7 gün, aylık 2 ay)."""
    macro = {}
    for name in config.MACRO_SERIES:
        fresh = macro_freshness(name, iso(as_of))
        macro[name] = {"last_known": iso(fresh["last_known"]), "stale": fresh["stale"]}
    decisions = policy_rate_decisions(iso(as_of))
    reports = [
        {"ticker": r["ticker"], "periods": r["fundamentals"]["not_yet_reported"]}
        for r in rows
        if r.get("fundamentals", {}).get("not_yet_reported")
    ]
    return {
        "macro": macro,
        "policy_rate_last_decision": iso(decisions["decision_date"].max())
        if len(decisions)
        else None,
        "reports": reports,
    }


def _leakage(as_of: pd.Timestamp, symbols: list[str], rows: list[dict]) -> dict:
    """Look-ahead koruması: kullanılan her verinin as_of'ta bilindiği denetlenir."""
    prices_ok = all(load_prices(s, end=iso(as_of)).index.max() <= as_of for s in symbols)
    macro_ok = all(
        (load_macro_series(name, iso(as_of))["available_from"] <= as_of).all()
        for name in config.MACRO_SERIES
    )
    reports_ok = all(
        r["fundamentals"]["announced"] <= iso(as_of)
        for r in rows
        if r.get("fundamentals", {}).get("status") == "ok"
    )
    return {
        "status": "protected" if prices_ok and macro_ok and reports_ok else "violated",
        "analysis_date": config.ANALYSIS_DATE,
        "as_of_after_analysis_date": "LOOK_AHEAD, HARD_BLOCK",
        "prices_end_le_as_of": prices_ok,
        "macro_available_le_as_of": macro_ok,
        "reports_available_le_as_of": reports_ok,
    }


def _model_view(result: dict, params: dict) -> dict:
    """Model görünümü: hisse satırları özet; tarih aralıkları ve satır sayıları tam zarfta."""
    keep = ("ticker", "status", "missing_days", "missing_volume_days", "limit_breaches")
    symbols = []
    for row in result["symbols"]:
        entry = pick(row, keep)
        fundamentals = row.get("fundamentals")
        if fundamentals:
            entry["fundamentals"] = pick(
                fundamentals, ("status", "latest_period", "announced", "ias29", "flags")
            )
        symbols.append(entry)
    stale = result["stale"]
    return {
        **pick(result, ("as_of", "group", "blocks")),
        "symbols": symbols,
        "stale": {
            "macro_stale": [name for name, m in stale["macro"].items() if m["stale"]],
            "policy_rate_last_decision": stale["policy_rate_last_decision"],
            "reports": stale["reports"],
        },
        "leakage": pick(result["leakage"], ("status", "as_of_after_analysis_date")),
    }


@register(
    "check_data_quality",
    VERSION,
    "Hisselerin (group, tickers veya ticker'dan yalnız biri) as_of'a göre veri kalitesini "
    "verir: fiyat kapsamı, eksik gün ve hacim, marj üstü hareket, uygulanan düzeltmeler "
    "(yer tutucu satır, kurumsal işlem, geri alınan bölünme, adj_close yeniden bazlama), son mali "
    "tablo ve UMS 29 durumu. Çıktı: blocks, stale (makro ve rapor tazeliği), leakage (look-ahead "
    "koruması) ve kalite kapısı.",
    QualityParams,
    result_view=_model_view,
    short_description=(
        "Hisselerin (group, tickers veya ticker'dan yalnız biri) fiyat, düzeltme, mali tablo ve "
        "makro veri kalitesini ve kalite kapısını verir."
    ),
)
def run_check_data_quality(params: QualityParams) -> dict:
    as_of = check_as_of(params.as_of or config.ANALYSIS_DATE)
    if params.ticker:  # kalite kontrolünde ticker yalnız o hissedir (grupsuz hisse de olabilir)
        check_symbol(params.ticker, "stock")
        mode, group, members = "ticker", config.peer_group_of(params.ticker), [params.ticker]
    else:
        mode, group, members = resolve_members(params)
    indices = list(dict.fromkeys([config.benchmark_of(members[0]) if group else MARKET, MARKET]))
    symbols = [*members, *indices]
    calendar = trading_calendar()
    rows, warnings, gates = [], [], []
    for symbol in symbols:
        row, extra, gate = _symbol_row(symbol, calendar, as_of)
        rows.append(row)
        warnings += extra
        gates.append(gate)
    stale = _stale(as_of, rows)
    for name, info in stale["macro"].items():
        if info["stale"]:
            warnings.append(
                warning(
                    "MACRO_STALE",
                    f"{name} serisinin bilinen son gözlemi eski ({info['last_known']}).",
                )
            )
    leakage = _leakage(as_of, symbols, rows)
    if leakage["status"] != "protected":
        gates.append(config.Gate.HARD_BLOCK)
    gate = config.Gate.worst(gates)
    if warnings and gate == config.Gate.PASS:
        gate = config.Gate.PASS_WITH_WARNINGS
    result = {
        "as_of": iso(as_of),
        "mode": mode,
        "group": group,
        "symbols": rows,
        "blocks": [
            {"ticker": r["ticker"], "status": r["status"], "issues": r["issues"]}
            for r, g in zip(rows, gates, strict=False)
            if g in BLOCKING
        ],
        "stale": stale,
        "leakage": leakage,
    }
    return make_envelope(
        tool="check_data_quality",
        version=VERSION,
        as_of=as_of,
        params=params.model_dump() | {"as_of": as_of},
        window=(pd.Timestamp(config.DATA_START), as_of),
        result=result,
        n_observations=len(symbols),
        warnings=warnings,
        gate=gate,
        sources=[
            {"dataset": "prices", "key": s, "manifest_sha256": manifest_sha256("prices", s)}
            for s in symbols
        ]
        + [
            {"dataset": "macro", "key": n, "manifest_sha256": manifest_sha256("macro", n)}
            for n in config.MACRO_SERIES
        ],
    )


def check_data_quality(
    group: str | None = None,
    tickers: list[str] | None = None,
    ticker: str | None = None,
    as_of: str | date | None = None,
) -> dict:
    """Doğrudan Python çağrısı. as_of > analiz tarihi -> LookAheadError; diğer hatalar ToolError."""
    model = validated(QualityParams, group=group, tickers=tickers, ticker=ticker, as_of=as_of)
    return run_check_data_quality(model)
