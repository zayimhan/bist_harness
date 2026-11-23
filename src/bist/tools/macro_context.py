"""get_macro_context: makro bağlam (kur, TÜFE, faiz, Fed) ve isteğe bağlı hisse–kur ilişkisi.

Veri: bist.datastore.macro (point-in-time, docs/data_dictionary.md). İlişki hesabı:
bist.analytics.macro_relation. Tanımlar: docs/macro.md.

Point-in-time: tüm makro değerler pencere sonunda (end <= as_of) bilinenlerdir. TCMB kuru
t günü ~15:30'da açıklanır, BIST 18:00'de kapanır: aynı gün eşleşmesi look-ahead değildir.
TÜFE açıklama gününde, PPK kararı 14:00'te açıklandığı gün bilinir.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

import numpy as np
import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, field_validator

from bist import config
from bist.analytics import macro_relation as mr
from bist.analytics.calendar_patterns import holm, stability
from bist.datastore import (
    check_as_of,
    cpi_inflation,
    fed_target_range,
    load_macro_series,
    load_prices,
    policy_rate_decisions,
    trading_calendar,
)
from bist.datastore.sources import manifest_sha256
from bist.tools.core.basis import return_basis_warning
from bist.tools.core.envelope import (
    INSUFFICIENT_DATA,
    INVALID_RANGE,
    ToolError,
    iso,
    make_envelope,
    pct,
    ratio,
    warning,
)
from bist.tools.core.quality import decide_gate
from bist.tools.core.registry import register
from bist.tools.core.universe import MARKET, NO_PEER_GROUP
from bist.tools.core.view import pick
from bist.tools.core.window import check_symbol, normalize_symbol, validated

VERSION = "1.0"
SERIES = ("usdtry", "eurtry", "cpi", "policy_rate", "fed_rate")
CHANGE_DAYS = (20, 60)  # işlem günü
# "Kur yükseldi" haftası: haftalık artış > %0,5. Eşik, 2024-01 – 2026-09 haftalık USD/TRY
# değişimi dağılımının üst ~%20'lik dilimine göre (ortalama %0,35, medyan %0,33) sonuca
# bakılmadan seçildi; sabittir, modele parametre olarak verilmez (docs/macro.md).
FX_UP_THRESHOLD = 0.005
THRESHOLD_TEXT = "%0,5"  # uyarı metni için Türkçe yazım
# Alt dönem kararlılığı: veri döneminin (2024-01-01 – 2026-09-10) ortası.
SPLIT_DATE = "2025-05-06"
LOW_SAMPLE_N = 20  # diğer araçlarla aynı eşik
CAUSALITY_NOTE = (
    "Korelasyon ve koşullu oranlar nedensellik değildir. Kur ile hisse aynı küresel ve yerel "
    "etkenlerden birlikte etkilenebilir."
)


class MacroParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    series: list[Literal["usdtry", "eurtry", "cpi", "policy_rate", "fed_rate"]] = Field(
        default=list(SERIES), description="Makro seriler; verilmezse hepsi."
    )
    ticker: str | None = Field(
        default=None, description="Hisse verilirse kur ile haftalık ilişki ve iddia testi eklenir."
    )
    fx: Literal["usdtry", "eurtry"] = Field(default="usdtry", description="İlişki için kur.")
    start: date | None = Field(
        default=None,
        description=f"İlişki penceresi başı (YYYY-MM-DD); varsayılan {config.DATA_START}.",
    )
    end: date | None = Field(
        default=None, description="Pencere sonu ve bağlam tarihi (YYYY-MM-DD); varsayılan as_of."
    )
    as_of: date | None = Field(
        default=None,
        description=f"Analiz tarihi; verilmezse {config.ANALYSIS_DATE}. Sonrası kullanılamaz.",
    )

    @field_validator("ticker")
    @classmethod
    def _ticker(cls, value: str | None) -> str | None:
        return normalize_symbol(value) if value else value


# --- Makro bağlam ----------------------------------------------------------------------
def _fx_block(name: str, end: pd.Timestamp, calendar: pd.DatetimeIndex) -> dict:
    values = load_macro_series(name, iso(end))["value"].dropna()
    if values.empty:
        raise ToolError(INSUFFICIENT_DATA, f"{name} için {iso(end)} itibarıyla gözlem yok.")
    daily = mr.align_forward(values, calendar)
    block = {"level": ratio(values.iloc[-1]), "date": iso(values.index[-1])}
    for days in CHANGE_DAYS:
        past = daily.iloc[-1 - days] if len(daily) > days else np.nan
        block[f"chg_{days}d_pct"] = pct(daily.iloc[-1] / past - 1)
    year_end = values.loc[: pd.Timestamp(f"{end.year - 1}-12-31")]
    block["ytd_pct"] = pct(values.iloc[-1] / year_end.iloc[-1] - 1) if len(year_end) else None
    return block


def _cpi_block(end: pd.Timestamp) -> dict | None:
    cpi = cpi_inflation(iso(end))
    cpi = cpi[cpi["available_from"] <= end]
    if cpi.empty:
        return None
    last = cpi.iloc[-1]
    return {
        "month": cpi.index[-1].strftime("%Y-%m"),
        "annual_pct": round(float(last["annual_pct"]), 2),
        "monthly_pct": round(float(last["monthly_pct"]), 2),
        "released": iso(last["available_from"]),
    }


def _policy_block(end: pd.Timestamp, cpi: dict | None) -> dict | None:
    decisions = policy_rate_decisions(iso(end))
    if decisions.empty:
        return None
    last = decisions.iloc[-1]
    changes = decisions[decisions["change_bp"] != 0]
    change = changes.iloc[-1] if len(changes) else None
    block = {
        "rate_pct": float(last["rate"]),
        "last_decision_date": iso(last["decision_date"]),
        "last_change_date": iso(change["decision_date"]) if change is not None else None,
        "last_change_bp": int(change["change_bp"]) if change is not None else None,
    }
    if cpi:  # reel faiz = politika faizi - son açıklanan yıllık TÜFE (basit fark)
        block["real_rate_pp"] = round(block["rate_pct"] - cpi["annual_pct"], 2)
    return block


def _fed_block(end: pd.Timestamp) -> dict | None:
    fed = fed_target_range(iso(end))
    if fed.empty:
        return None
    changed = fed["upper"].ne(fed["upper"].shift())
    return {
        "lower_pct": float(fed["lower"].iloc[-1]),
        "upper_pct": float(fed["upper"].iloc[-1]),
        "last_change_date": iso(fed.index[changed][-1]),
    }


# --- İlişki ----------------------------------------------------------------------------
def _relation(
    ticker: str, fx_name: str, start: pd.Timestamp, end: pd.Timestamp, calendar
) -> tuple[dict, list[dict], list[str]]:
    """(ilişki sonucu, uyarılar, kullanılan fiyat sembolleri)."""
    group = config.peer_group_of(ticker)
    peers = [m for m in config.PEER_GROUPS[group] if m != ticker] if group else []
    benchmark = config.benchmark_of(ticker) if group else MARKET
    sector = benchmark if benchmark != MARKET else None
    symbols = list(dict.fromkeys([ticker, MARKET, *([sector] if sector else []), *peers]))
    days = calendar[(calendar >= start) & (calendar <= end)]
    if len(days) < 30:
        raise ToolError(INSUFFICIENT_DATA, "İlişki için pencerede en az 30 işlem günü gerekir.")
    daily = pd.DataFrame(
        {s: mr.align_forward(load_prices(s, end=iso(end))["adj_close"], days) for s in symbols}
    )
    daily["FX"] = mr.align_forward(load_macro_series(fx_name, iso(end))["value"], days)
    daily["USD"] = mr.align_forward(load_macro_series("usdtry", iso(end))["value"], days)
    weekly = mr.weekly_returns(daily)
    fx, stock, market = weekly["FX"], weekly[ticker], weekly[MARKET]
    excess = stock - market
    references = {"xu100": market}
    if sector:
        references["sector"] = weekly[sector]
    if peers:
        references["peers"] = weekly[peers].median(axis=1)

    corr = {}
    for name, series in [("stock", stock), ("xu100", market), ("excess_vs_xu100", excess)]:
        for lag in (0, 1):
            corr[f"{name}_lag{lag}"] = ratio(mr.correlation(fx, series, lag)[0])

    tests, p_values = [], []
    split = pd.Timestamp(SPLIT_DATE)
    for name, reference in references.items():
        beat = (stock > reference).where(stock.notna() & reference.notna())
        for lag in (0, 1):
            full = mr.threshold_test(fx, beat, FX_UP_THRESHOLD, lag)
            halves = [
                mr.threshold_test(fx[part], beat[part], FX_UP_THRESHOLD, lag)
                for part in (fx.index < split, fx.index >= split)
            ]
            effects = [
                (h["rate"] - h["base_rate"], h["p_value"]) if h["n"] else (None, None)
                for h in halves
            ]
            tests.append(
                {
                    "vs": name,
                    "lag_weeks": lag,
                    "n_weeks": full["n"],
                    "beat_rate_pct": pct(full["rate"]),
                    "base_rate_pct": pct(full["base_rate"]),
                    "p_value": ratio(full["p_value"]),
                    "n_first_half": halves[0]["n"],
                    "n_second_half": halves[1]["n"],
                    "stability": stability(effects[0], effects[1]),
                }
            )
            p_values.append(full["p_value"])
    for test, adjusted in zip(tests, holm(p_values), strict=True):
        test["p_holm"] = ratio(adjusted)

    up = stock > 0
    flagged = fx > FX_UP_THRESHOLD
    fx_up_weeks = int(flagged.sum())
    first = daily.dropna().iloc[0]
    last = daily.dropna().iloc[-1]
    tl = {s: last[s] / first[s] - 1 for s in (ticker, MARKET)}
    usd_change = last["USD"] / first["USD"] - 1
    result = {
        "ticker": ticker,
        "fx": fx_name,
        "group": group,
        "peers": peers,
        "comparison_note": None
        if sector or not group
        else "Grup benchmark'ı XU100; sektör karşılaştırması grup medyanıdır.",
        "weeks": int(fx.notna().sum()),
        "week_definition": "haftanın (W-FRI) son BIST işlem günü kapanışı, kur ileri taşınır",
        "fx_weekly": {
            "mean_pct": pct(fx.mean()),
            "median_pct": pct(fx.median()),
            "up_share_pct": pct((fx > 0).mean()),
        },
        "correlation": corr,
        "beta_stock_to_fx": ratio(mr.beta(stock, fx)),
        "threshold_pct": FX_UP_THRESHOLD * 100,
        "fx_up_weeks": fx_up_weeks,
        "in_fx_up_weeks": {
            "stock_up": int((up & flagged).sum()),
            "stock_down": int((~up & flagged & stock.notna()).sum()),
            "stock_up_rate_pct": pct(up[flagged].mean()) if fx_up_weeks else None,
            "base_up_rate_pct": pct(up[stock.notna()].mean()),
        },
        "beat_tests": tests,
        "split_date": SPLIT_DATE,
        "period_returns": {
            "start": iso(daily.dropna().index[0]),
            "end": iso(daily.dropna().index[-1]),
            "stock_try_pct": pct(tl[ticker]),
            "stock_usd_pct": pct((1 + tl[ticker]) / (1 + usd_change) - 1),
            "xu100_try_pct": pct(tl[MARKET]),
            "xu100_usd_pct": pct((1 + tl[MARKET]) / (1 + usd_change) - 1),
            "usdtry_pct": pct(usd_change),
        },
        "note": CAUSALITY_NOTE,
    }

    warnings = return_basis_warning([MARKET, *([sector] if sector else [])]) + [
        warning("CORRELATION_NOT_CAUSATION", CAUSALITY_NOTE),
        warning(
            "EXPORTER_ASSUMPTION",
            f"{ticker} için döviz geliri payı veride yok, bu yüzden 'ihracatçı' etiketi veri değil "
            "varsayımdır ve bu araçla doğrulanamaz.",
        ),
    ]
    small = [t for t in tests if min(t["n_first_half"], t["n_second_half"]) < LOW_SAMPLE_N]
    if fx_up_weeks < LOW_SAMPLE_N or small:
        warnings.append(
            warning(
                "LOW_SAMPLE",
                f"Kur artışı > {THRESHOLD_TEXT} olan hafta sayısı az (toplam {fx_up_weeks}, "
                f"ilk yarı {tests[0]['n_first_half']}, ikinci yarı {tests[0]['n_second_half']}, "
                f"en az {LOW_SAMPLE_N} önerilir), oranlar ve kararlılık güvenilir değil.",
            )
        )
    if not group:
        warnings.append(
            warning(
                NO_PEER_GROUP, f"{ticker} için peer grubu yok, yalnız XU100 ile karşılaştırıldı."
            )
        )
    elif len(config.PEER_GROUPS[group]) < config.MIN_PEER_GROUP_SIZE:
        warnings.append(
            warning(
                "PEER_GROUP_SMALL",
                f"{group} grubunda {len(config.PEER_GROUPS[group])} üye var, grup medyanı tek "
                f"hisseye ({', '.join(peers)}) dayanıyor ve zayıf kanıttır.",
            )
        )
    return result, warnings, symbols


def _relation_view(relation: dict) -> dict:
    return {
        **pick(
            relation,
            (
                "ticker", "fx", "group", "peers", "comparison_note", "weeks", "fx_weekly",
                "correlation", "beta_stock_to_fx", "threshold_pct", "fx_up_weeks",
                "in_fx_up_weeks", "split_date", "period_returns",
            ),
        ),
        "beat_tests": [
            pick(t, ("vs", "lag_weeks", "n_weeks", "beat_rate_pct", "base_rate_pct", "p_holm",
                     "stability"))
            for t in relation["beat_tests"]
        ],
    }  # fmt: skip


def _model_view(result: dict, params: dict) -> dict:
    """Model görünümü: bağlam aynen; ilişkide ham p ve yarı n'leri tam zarfta kalır."""
    view = pick(result, ("date", "usdtry", "eurtry", "cpi", "policy_rate", "fed_rate"))
    if result.get("relation"):
        view["relation"] = _relation_view(result["relation"])
    return view


@register(
    "get_macro_context",
    VERSION,
    "Bir hissenin kurla ilişkisi ve 'kur yükselince hisse yükselir' türü iddiaların testi için "
    "ticker ver. Analiz tarihindeki makro bağlamı (USD/TRY, EUR/TRY seviye ve 20/60 gün, "
    "yıl başı değişimi; "
    "yıllık ve aylık TÜFE; TCMB politika faizi, son karar ve son değişiklik tarihi, reel faiz; "
    "Fed hedef aralığı) point-in-time verir. Hisse verilirse kur ile haftalık korelasyon, beta, "
    "kurun yükseldiği haftalarda hissenin XU100'ü ve grubunu yenme oranı (binom, Holm, alt "
    "dönem kararlılığı) ve USD bazlı getiriyi ekler.",
    MacroParams,
    result_view=_model_view,
    short_description=(
        "Bir hissenin kurla ilişkisi ve 'kur yükselince hisse yükselir' türü iddiaların testi "
        "için ticker ver. Kur, TÜFE, politika faizi, reel faiz ve Fed bağlamını da verir."
    ),
)
def run_get_macro_context(params: MacroParams) -> dict:
    as_of = check_as_of(params.as_of or config.ANALYSIS_DATE)
    end = min(pd.Timestamp(params.end), as_of) if params.end else as_of
    start = pd.Timestamp(params.start) if params.start else pd.Timestamp(config.DATA_START)
    if start > end:
        raise ToolError(INVALID_RANGE, f"Başlangıç ({iso(start)}) bitişten ({iso(end)}) sonra.")
    warnings = []
    if params.ticker:
        warnings += check_symbol(params.ticker, "stock")
    calendar = trading_calendar()
    calendar = calendar[calendar <= end]
    result: dict = {"date": iso(end)}
    for name in ("usdtry", "eurtry"):
        if name in params.series:
            result[name] = _fx_block(name, end, calendar)
    cpi = _cpi_block(end)
    if "cpi" in params.series:
        result["cpi"] = cpi
    if "policy_rate" in params.series:
        result["policy_rate"] = _policy_block(end, cpi)
    if "fed_rate" in params.series:
        result["fed_rate"] = _fed_block(end)

    datasets = [("macro", s) for s in ("usdtry", "eurtry") if s in params.series]
    datasets += [("macro", s) for s in ("cpi_2003", "cpi_2025") if "cpi" in params.series]
    datasets += [("macro", s) for s in ("fed_lower", "fed_upper") if "fed_rate" in params.series]
    n_obs = 1
    if params.ticker:
        relation, extra, symbols = _relation(params.ticker, params.fx, start, end, calendar)
        result["relation"] = relation
        warnings += extra
        n_obs = relation["weeks"]
        datasets += [("macro", params.fx), ("macro", "usdtry")]
        datasets += [("prices", s) for s in symbols]
    datasets = list(dict.fromkeys(datasets))
    return make_envelope(
        tool="get_macro_context",
        version=VERSION,
        as_of=as_of,
        params=params.model_dump() | {"as_of": as_of, "end": end, "start": start},
        window=(start if params.ticker else end, end),
        result=result,
        n_observations=n_obs,
        warnings=warnings,
        gate=decide_gate(warnings, 0, n_obs),
        sources=_sources(datasets, "policy_rate" in params.series),
    )


def _sources(datasets: list[tuple[str, str]], policy: bool) -> list[dict]:
    """Dondurulmuş dosyalar (manifest özeti) ve Git'teki politika faizi tablosu (özet yok)."""
    sources = [
        {"dataset": d, "key": k, "manifest_sha256": manifest_sha256(d, k)} for d, k in datasets
    ]
    if policy:
        sources.append(
            {"dataset": "reference", "key": "policy_rate_decisions.csv", "manifest_sha256": None}
        )
    return sources


def get_macro_context(
    series: list[str] | None = None,
    ticker: str | None = None,
    fx: str = "usdtry",
    start: str | date | None = None,
    end: str | date | None = None,
    as_of: str | date | None = None,
) -> dict:
    """Doğrudan Python çağrısı. as_of > analiz tarihi -> LookAheadError; diğer hatalar ToolError."""
    model = validated(
        MacroParams,
        series=series or list(SERIES),
        ticker=ticker,
        fx=fx,
        start=start,
        end=end,
        as_of=as_of,
    )
    return run_get_macro_context(model)
