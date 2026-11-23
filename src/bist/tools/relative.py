"""rank_sector_relative_strength: grup içi göreli getiri, geride kalan (laggard) ve lider.

Hesap bist.analytics.relative'tedir. Grup üç yoldan biriyle verilir: `group`
(config.PEER_GROUPS adı), `tickers` (2-8 sembol) veya `ticker` (onun grubu).
Sektör benchmark'ı (göreli/anormal getiri için): grubun sektör endeksi
(config.benchmark_of), yoksa XU100; özel listede üyelerin hepsi aynı gruptaysa o grubun
kuralı, değilse XU100. Piyasa her zaman XU100'dür. Sektör getirisi: sektör endeksi
varsa onun getirisi, yoksa grup medyanı; sector_vs_market = sektör getirisi - XU100.
Tanımlar: docs/relative.md.
"""

from __future__ import annotations

from datetime import date

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from bist import config
from bist.analytics import relative as rel
from bist.datastore import check_as_of, load_prices, trading_calendar
from bist.datastore.sources import manifest_sha256
from bist.tools.core.envelope import (
    INSUFFICIENT_DATA,
    ToolError,
    iso,
    make_envelope,
    pct,
    ratio,
    warning,
)
from bist.tools.core.quality import decide_gate
from bist.tools.core.registry import register
from bist.tools.core.window import check_symbol, normalize_symbol, validated

VERSION = "1.0"
NO_PEER_GROUP = "NO_PEER_GROUP"
DEFAULT_WINDOWS = [5, 10, 20, 60]
MAX_WINDOW = 250
MARKET = "XU100"  # Piyasa: sektör gücü her zaman buna göre ölçülür


class RelativeParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    group: str | None = Field(default=None, description="Peer grubu adı (ör. PERAKENDE, BANKA).")
    tickers: list[str] | None = Field(
        default=None, min_length=2, max_length=8, description="Özel karşılaştırma listesi (2-8)."
    )
    ticker: str | None = Field(default=None, description="Bu hissenin grubu kullanılır.")
    window: int = Field(default=20, ge=1, le=MAX_WINDOW, description="Ana pencere (işlem günü).")
    windows: list[int] = Field(
        default=DEFAULT_WINDOWS,
        min_length=1,
        max_length=6,
        description="Raporlanacak pencereler (işlem günü); ana pencere her zaman eklenir.",
    )
    as_of: date | None = Field(
        default=None,
        description=f"Analiz tarihi; verilmezse {config.ANALYSIS_DATE}. Sonrası kullanılamaz.",
    )

    @field_validator("group")
    @classmethod
    def _group(cls, value: str | None) -> str | None:
        if value is None:
            return None
        name = value.strip().upper()
        if name not in config.PEER_GROUPS:
            raise ValueError(f"bilinmeyen grup; geçerli: {', '.join(config.PEER_GROUPS)}")
        return name

    @field_validator("tickers")
    @classmethod
    def _tickers(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        names = list(dict.fromkeys(normalize_symbol(v) for v in value))
        if len(names) < 2:
            raise ValueError("en az 2 farklı sembol gerekir")
        return names

    @field_validator("ticker")
    @classmethod
    def _ticker(cls, value: str | None) -> str | None:
        return normalize_symbol(value) if value else value

    @field_validator("windows")
    @classmethod
    def _windows(cls, value: list[int]) -> list[int]:
        if not all(1 <= w <= MAX_WINDOW for w in value):
            raise ValueError(f"pencereler 1-{MAX_WINDOW} işlem günü olmalı")
        return value

    @model_validator(mode="after")
    def _exactly_one(self) -> RelativeParams:
        given = [n for n in ("group", "tickers", "ticker") if getattr(self, n) is not None]
        if len(given) != 1:
            raise ValueError("group, tickers ve ticker'dan tam olarak biri verilmeli")
        self.windows = sorted(set(self.windows) | {self.window})
        return self


def _members(params: RelativeParams) -> tuple[str, str | None, list[str]]:
    """(mod, grup adı, üyeler)."""
    if params.group:
        return "group", params.group, list(config.PEER_GROUPS[params.group])
    if params.ticker:
        check_symbol(params.ticker, "stock")
        group = config.peer_group_of(params.ticker)
        if group is None:
            raise ToolError(
                NO_PEER_GROUP,
                f"{params.ticker} için peer grubu yok; sektör-göreli analiz yapılmaz. "
                f"Benchmark'a ({config.DEFAULT_BENCHMARK}) göre göreli getiri için "
                "get_stock_history ve get_index_history aynı pencereyle kullanılabilir.",
            )
        return "ticker", group, list(config.PEER_GROUPS[group])
    for symbol in params.tickers:
        check_symbol(symbol, "stock")
    return "tickers", None, list(params.tickers)


def _benchmark(mode: str, group: str | None, members: list[str]) -> tuple[str, str]:
    """(sektör benchmark'ı, kural açıklaması). Göreli/anormal getiri için."""
    note = " Endeks fiyat endeksidir (temettü içermez); hisse getirileri adj_close ile."
    if mode != "tickers":
        symbol = config.GROUP_BENCHMARKS.get(group, config.DEFAULT_BENCHMARK)
        if group in config.GROUP_BENCHMARKS:
            return symbol, f"{group} grubunun sektör endeksi {symbol}." + note
        return symbol, f"{group} grubunun sektör endeksi yok; {symbol} kullanıldı." + note
    groups = {config.peer_group_of(m) for m in members}
    if len(groups) == 1 and None not in groups:
        group = groups.pop()
        symbol = config.benchmark_of(members[0])
        source = (
            "sektör endeksi" if group in config.GROUP_BENCHMARKS else "grubun sektör endeksi yok"
        )
        return (
            symbol,
            f"Özel liste: üyelerin hepsi {group} grubunda; o grubun benchmark'ı {symbol} "
            f"({source})." + note,
        )
    return (
        config.DEFAULT_BENCHMARK,
        f"Özel liste: üyeler aynı grupta değil; {config.DEFAULT_BENCHMARK} kullanıldı." + note,
    )


@register(
    "rank_sector_relative_strength",
    VERSION,
    "Bir peer grubunda (veya verilen hisse listesinde) hisselerin farklı pencerelerdeki "
    "getirisini, grubun diğer üyelerinin medyanına göre geride kalmasını (lag), sırasını, "
    "en geride kalanı ve lideri, grup medyanını ve benchmark'a göre sektör gücünü döndürür.",
    RelativeParams,
)
def run_rank_sector_relative_strength(params: RelativeParams) -> dict:
    as_of = check_as_of(params.as_of or config.ANALYSIS_DATE)
    mode, group, members = _members(params)
    benchmark, rule = _benchmark(mode, group, members)
    has_sector_index = benchmark != MARKET
    indices = list(dict.fromkeys([benchmark, MARKET]))
    calendar = trading_calendar()
    calendar = calendar[calendar <= as_of]
    closes = {s: load_prices(s, end=iso(as_of))["adj_close"] for s in [*members, *indices]}
    aligned = rel.aligned_closes(closes, calendar)
    today = calendar[-1]
    main = params.window
    span_start = calendar[max(0, len(calendar) - 1 - max(params.windows))]

    returns, lags, medians, bench, market, sector = {}, {}, {}, {}, {}, {}
    for w in params.windows:
        r = rel.window_returns(aligned[members], w)
        returns[w], lags[w] = r, rel.lag_vs_others(r)
        medians[w] = rel.group_median(r)
        index_returns = rel.window_returns(aligned[indices], w)
        bench[w], market[w] = index_returns[benchmark], index_returns[MARKET]
        sector[w] = bench[w] if has_sector_index else medians[w]
    current_lag = lags[main].loc[today]
    if current_lag.isna().all():
        raise ToolError(
            INSUFFICIENT_DATA, f"{iso(today)} için {main} günlük getiri hesaplanamıyor."
        )
    order = rel.ranking(current_lag)
    positions = {
        s: rel.history_position(lags[main][s].loc[:today], current_lag[s]) for s in members
    }

    rows = []
    for rank, symbol in enumerate(order, start=1):
        rows.append(
            {
                "ticker": symbol,
                "rank": rank,
                "peer_only": symbol in config.PEER_ONLY,
                "returns_pct": {str(w): pct(returns[w].loc[today, symbol]) for w in params.windows},
                "lags_pp": {str(w): pct(lags[w].loc[today, symbol]) for w in params.windows},
                "lag_percentile_pct": pct(positions[symbol]["percentile"]),
                "lag_zscore": ratio(positions[symbol]["zscore"]),
            }
        )
    leader, lagging = order[0], rel.laggard(current_lag)
    sector_vs_market = {w: sector[w].loc[today] - market[w].loc[today] for w in params.windows}
    result = {
        "mode": mode,
        "group": group,
        "focus_ticker": params.ticker,
        "main_window": main,
        "date": iso(today),
        "return_basis": "adj_close",
        "members": rows,
        "group_median_pct": {str(w): pct(medians[w].loc[today]) for w in params.windows},
        "sector_benchmark": {
            "symbol": benchmark,
            "rule": rule,
            "returns_pct": {str(w): pct(bench[w].loc[today]) for w in params.windows},
        },
        "market": {
            "symbol": MARKET,
            "returns_pct": {str(w): pct(market[w].loc[today]) for w in params.windows},
        },
        "sector_return": {
            "source": "sector_index" if has_sector_index else "group_median",
            "symbol": benchmark if has_sector_index else None,
            "returns_pct": {str(w): pct(sector[w].loc[today]) for w in params.windows},
        },
        "sector_vs_market_pp": {str(w): pct(v) for w, v in sector_vs_market.items()},
        "sector_strong": None
        if pd.isna(sector_vs_market[main])
        else bool(sector_vs_market[main] > 0),
        "leader": {
            "ticker": leader,
            "return_pct": pct(returns[main].loc[today, leader]),
            "lag_pp": pct(current_lag[leader]),
        },
        "laggard": {
            "ticker": lagging,
            "return_pct": pct(returns[main].loc[today, lagging]),
            "lag_pp": pct(current_lag[lagging]),
            "lag_percentile_pct": pct(positions[lagging]["percentile"]),
            "lag_zscore": ratio(positions[lagging]["zscore"]),
            "history_n": positions[lagging]["n"],
            "peer_only": lagging in config.PEER_ONLY,
        },
        "gap_pp": pct(returns[main].loc[today, leader] - returns[main].loc[today, lagging]),
    }

    warnings = []
    if len(members) < config.MIN_PEER_GROUP_SIZE:
        warnings.append(
            warning(
                "PEER_GROUP_SMALL",
                f"Grupta {len(members)} üye var (en az {config.MIN_PEER_GROUP_SIZE} önerilir); "
                "medyan tek bir hisseye dayanıyor, göreli sonuçlar zayıf kanıttır.",
            )
        )
    peer_only = [s for s in members if s in config.PEER_ONLY]
    if peer_only:
        text = (
            f"Sıralamada sepet hissesi var: {', '.join(peer_only)} (analiz evreni dışında; "
            "yalnız grup medyanı için)."
        )
        if lagging in config.PEER_ONLY:
            text += f" En geride kalan ({lagging}) bir sepet hissesidir."
        warnings.append(warning("PEER_ONLY_IN_GROUP", text))
    span = calendar[calendar >= span_start]
    gaps = {
        s: [d for d in days if d >= span_start]
        for s, days in rel.missing_days(closes, span).items()
    }
    gaps = {s: days for s, days in gaps.items() if days}
    if gaps:
        warnings.append(
            warning(
                "MISSING_DAYS",
                "Pencerelerde işlem takviminde olup seride olmayan günler (önceki kapanış "
                "kullanıldı): "
                + "; ".join(
                    f"{s}: {', '.join(iso(d) for d in days[:5])}" for s, days in gaps.items()
                )
                + ".",
            )
        )
    short = [s for s in members if positions[s]["percentile"] is None]
    if short:
        warnings.append(
            warning(
                "SHORT_HISTORY",
                f"Tarihsel lag gözlemi {rel.MIN_HISTORY}'tan az olduğu için yüzdelik dilim ve "
                f"z-skoru hesaplanamadı: {', '.join(short)}.",
            )
        )

    normalized = params.model_dump() | {
        "as_of": as_of,
        "sector_benchmark": benchmark,
        "market": MARKET,
    }
    return make_envelope(
        tool="rank_sector_relative_strength",
        version=VERSION,
        as_of=as_of,
        params=normalized,
        window=(span_start, today),
        result=result,
        n_observations=len(span),
        incomplete=(
            sum(len(v) for v in gaps.values()),
            "işlem takviminde olup seride olmayan günler" if gaps else None,
        ),
        warnings=warnings,
        gate=decide_gate(warnings, 0, len(span)),
        sources=[
            {"dataset": "prices", "key": s, "manifest_sha256": manifest_sha256("prices", s)}
            for s in [*members, *indices]
        ],
    )


def rank_sector_relative_strength(
    group: str | None = None,
    tickers: list[str] | None = None,
    ticker: str | None = None,
    window: int = 20,
    windows: list[int] | None = None,
    as_of: str | date | None = None,
) -> dict:
    """Doğrudan Python çağrısı. as_of > analiz tarihi -> LookAheadError; diğer hatalar ToolError."""
    model = validated(
        RelativeParams,
        group=group,
        tickers=tickers,
        ticker=ticker,
        window=window,
        windows=windows or DEFAULT_WINDOWS,
        as_of=as_of,
    )
    return run_rank_sector_relative_strength(model)
