"""Temel veri araçları: get_fundamental_metrics ve calculate_fundamental_change.

Veri: bist.datastore.fundamental_metrics (KAP, point-in-time; docs/fundamentals.md).
Açıklama sonrası tepki hesabı: bist.analytics.fundamental_change
(docs/fundamental_change.md).

Point-in-time: yalnız available_from <= as_of olan raporlar kullanılır; as_of'tan sonra
yayımlanan satırlar hiç işlenmez. Dönem sonu geçmiş ama raporu henüz bilinmeyen çeyrekler
yalnız takvime bakılarak PERIOD_NOT_YET_REPORTED ile bildirilir.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, field_validator

from bist import config
from bist.analytics import fundamental_change as fc
from bist.analytics import relative as rel
from bist.datastore import check_as_of, fundamental_metrics, load_prices, trading_calendar
from bist.datastore.fundamentals import (
    FLAG_HOLDING_EBITDA,
    FLAG_IAS29_UNCERTAIN,
    ias29_table,
    unreported_periods,
)
from bist.datastore.sources import manifest_sha256
from bist.tools.core.basis import return_basis_warning
from bist.tools.core.envelope import (
    INSUFFICIENT_DATA,
    INVALID_PARAMS,
    INVALID_RANGE,
    ParamError,
    ToolError,
    bn_try,
    iso,
    make_envelope,
    pct,
    ratio,
    warning,
)
from bist.tools.core.quality import decide_gate
from bist.tools.core.registry import register
from bist.tools.core.universe import MARKET, NO_PEER_GROUP
from bist.tools.core.view import pick, short
from bist.tools.core.window import check_symbol, normalize_symbol, validated

VERSION = "1.0"
LOW_SAMPLE_N = 20  # diğer araçlarla aynı eşik
HORIZONS = (1, 5, 20)
MAX_METRICS = 6  # model görünümü bütçesi (docs/tools.md)
# Metrik sınırı aşılınca önerilen alt kümeler (soru konusuna göre).
METRIC_SUBSETS = (
    ("FAVÖK ve borçluluk", ("ebitda_margin", "net_debt_to_ebitda", "net_debt")),
    ("kârlılık", ("net_income", "roe")),
    ("büyüme", ("revenue_growth", "net_income_growth")),
    ("banka", ("nii", "loan_to_deposit", "roe")),
)
CAUSALITY_NOTE = (
    "Olay çalışmasıdır, nedensellik değildir. İyileşen çeyreklerden sonra daha iyi getiri "
    "görülmesi bilançonun fiyatı artırdığını kanıtlamaz."
)

Metric = Literal[
    "revenue",
    "revenue_growth",
    "ebitda",
    "ebitda_margin",
    "net_income",
    "net_income_growth",
    "net_debt",
    "net_debt_to_ebitda",
    "net_debt_ex_leases",
    "roe",
    "nii",
    "nii_growth",
    "loans",
    "deposits",
    "loan_to_deposit",
    "equity",
    "gwp",
    "gwp_growth",
    "cash",
]
# Metrik -> (veri kolonu, birim). Birim: bn (milyar TL), pct (yüzde), ratio.
FIELDS: dict[str, list[tuple[str, str]]] = {
    "revenue": [("revenue_ytd", "bn"), ("revenue_q", "bn"), ("revenue_ttm", "bn")],
    "revenue_growth": [("revenue_growth_q", "pct"), ("revenue_growth_ytd", "pct")],
    "ebitda": [("ebitda_ytd", "bn"), ("ebitda_ttm", "bn")],
    "ebitda_margin": [("ebitda_margin", "pct"), ("ebitda_margin_prev_year", "pct")],
    "net_income": [("net_income_ytd", "bn"), ("net_income_q", "bn"), ("net_income_ttm", "bn")],
    "net_income_growth": [("net_income_growth_q", "pct"), ("net_income_growth_ytd", "pct")],
    "net_debt": [("net_debt", "bn")],
    "net_debt_to_ebitda": [("net_debt_to_ebitda", "ratio")],
    "net_debt_ex_leases": [("net_debt_ex_leases", "bn"), ("lease_liabilities", "bn")],
    "roe": [("roe_ttm", "pct")],
    "nii": [("nii_ytd", "bn"), ("nii_q", "bn"), ("nii_ttm", "bn")],
    "nii_growth": [("nii_growth_q", "pct"), ("nii_growth_ytd", "pct")],
    "loans": [("loans", "bn")],
    "deposits": [("deposits", "bn")],
    "loan_to_deposit": [("loan_to_deposit", "ratio")],
    "equity": [("equity", "bn")],
    "gwp": [("gwp_ytd", "bn"), ("gwp_q", "bn"), ("gwp_ttm", "bn")],
    "gwp_growth": [("gwp_growth_q", "pct"), ("gwp_growth_ytd", "pct")],
    "cash": [("cash", "bn")],
}
DEFAULT_METRICS = {
    "general": ["revenue", "ebitda_margin", "net_income", "net_debt", "net_debt_to_ebitda", "roe"],
    "holding": ["revenue", "ebitda_margin", "net_income", "net_debt", "net_debt_to_ebitda", "roe"],
    "banks": ["nii", "net_income", "loan_to_deposit", "equity", "roe"],
    "insurance": ["gwp", "net_income", "equity", "roe"],
}
ROUND = {"bn": (bn_try, "_bn_try"), "pct": (pct, "_pct"), "ratio": (ratio, "")}
BASIS = {1: "quarter", 2: "ytd", 3: "ytd", 4: "annual"}
# Amortisman yalnız kümülatif raporlanır (nakit akış tablosu); docs/fundamental_change.md.
MARGIN_BASIS_NOTE = (
    "FAVÖK marjı: 1Ç çeyreklik, 2Ç–3Ç yıl başından kümülatif, 4Ç yıllık, "
    "ebitda_margin_prev_year aynı raporun önceki yılı."
)
# İyileşmenin neye göre ölçüldüğü (sonuçta bir kez yazılır; olaylarda basis alanı da var).
IMPROVEMENT_BASIS = {
    "ebitda_margin": "Geçen yılın aynı dönemi, aynı raporun sütunu: 1Ç çeyrek, 2-3Ç yıl başından "
    "kümülatif (amortisman yalnız kümülatif), 4Ç yıllık.",
    "net_debt_to_ebitda": "Geçen yılın aynı dönem raporundaki oran; düşüş iyileşmedir.",
    "revenue_growth": "Yıllık büyüme > 0: 1-3Ç çeyrek (aynı rapor), 4Ç yıllık.",
    "net_income_growth": "Yıllık büyüme > 0: 1-3Ç çeyrek (aynı rapor), 4Ç yıllık.",
}
# Model görünümünde olay başına tekrarlanmayan iyileşme alanları (tam zarfta kalır).
VIEW_DROP_IMPROVEMENT = ("current_pct", "current", "prior_pct", "prior", "prior_period", "basis")


class FundamentalParams(BaseModel):
    """Ortak: hisse ve açıklama tarihi aralığı (available_from'a göre)."""

    model_config = ConfigDict(extra="forbid")

    ticker: str = Field(description="Hisse kodu (BIST kısa kodu).")
    start: date | None = Field(
        default=None, description="Bu tarihten itibaren açıklanan raporlar (YYYY-MM-DD)."
    )
    end: date | None = Field(
        default=None, description="Bu tarihe kadar açıklanan raporlar (YYYY-MM-DD)."
    )
    as_of: date | None = Field(
        default=None,
        description=f"Analiz tarihi; verilmezse {config.ANALYSIS_DATE}. Sonrası kullanılamaz.",
    )

    @field_validator("ticker")
    @classmethod
    def _ticker(cls, value: str) -> str:
        return normalize_symbol(value)


class MetricsParams(FundamentalParams):
    metrics: list[Metric] | None = Field(
        default=None,
        description="En fazla 6 metrik, verilmezse şablonun ana metrikleri. "
        "Bankada FAVÖK yoktur (nii, loan_to_deposit); sigortada gwp.",
    )

    @field_validator("metrics")
    @classmethod
    def _at_most(cls, value: list[str] | None) -> list[str] | None:
        if value is not None and len(value) > MAX_METRICS:
            subsets = "; ".join(f"{topic}: {', '.join(keys)}" for topic, keys in METRIC_SUBSETS)
            raise ParamError(
                f"en fazla {MAX_METRICS} metrik verilebilir ({len(value)} verildi). Soruya uygun "
                f"bir alt küme seç ({subsets}).",
                f"at most {MAX_METRICS} metrics can be given ({len(value)} given). Choose a subset "
                f"that fits the question ({subsets}).",
            )
        return value


class ChangeParams(FundamentalParams):
    improvement: Literal[
        "ebitda_margin", "net_debt_to_ebitda", "revenue_growth", "net_income_growth"
    ] = Field(
        default="ebitda_margin",
        description="İyileşme ölçütü: geçen yılın aynı dönemine göre (aynı raporun sütunları).",
    )
    horizons: list[Literal[1, 5, 20]] = Field(
        default=list(HORIZONS), description="Açıklama sonrası işlem günü ufukları."
    )


# --- Ortak okuma -----------------------------------------------------------------------
def _known_reports(params: FundamentalParams) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """(as_of'ta bilinen tüm raporlar, aralıktaki raporlar, bağlam). Hata -> ToolError."""
    as_of = check_as_of(params.as_of or config.ANALYSIS_DATE)
    check_symbol(params.ticker, "stock")
    if params.ticker in config.PEER_ONLY:
        raise ToolError(
            INSUFFICIENT_DATA, f"{params.ticker} sepet hissesidir; mali tablosu alınmadı."
        )
    start = pd.Timestamp(params.start) if params.start else pd.Timestamp(config.DATA_START)
    end = min(pd.Timestamp(params.end), as_of) if params.end else as_of
    if start > end:
        raise ToolError(INVALID_RANGE, f"Başlangıç ({iso(start)}) bitişten ({iso(end)}) sonra.")
    known = fundamental_metrics(params.ticker, as_of=iso(as_of))
    if known.empty:
        raise ToolError(
            INSUFFICIENT_DATA, f"{params.ticker} için {iso(as_of)} itibarıyla bilinen rapor yok."
        )
    chosen = known[known["available_from"].between(start, end)].reset_index(drop=True)
    if chosen.empty:
        raise ToolError(
            INSUFFICIENT_DATA,
            f"{params.ticker} için {iso(start)} – {iso(end)} arasında açıklanan rapor yok.",
        )
    context = {"as_of": as_of, "start": start, "end": end, "template": known["template"].iloc[0]}
    return known, chosen, context


def _ias29_status(symbol: str) -> str:
    applies = ias29_table().loc[symbol, "applies"]
    return {True: "inflation_adjusted", False: "nominal"}.get(applies, "uncertain")


def _common_warnings(symbol: str, known: pd.DataFrame, chosen: pd.DataFrame, as_of) -> list:
    """UMS 29, holding ve henüz raporlanmamış dönem uyarıları."""
    warnings = []
    status = _ias29_status(symbol)
    flags = ";".join(chosen["quality_flags"])
    if status == "uncertain" or FLAG_IAS29_UNCERTAIN in flags:
        warnings.append(
            warning(
                "IAS29_UNCERTAIN",
                f"{symbol} için UMS 29 (enflasyon muhasebesi) durumu belirsiz, bu yüzden son 12 ay "
                "(TTM) metrikleri, ROE ve net borç/FAVÖK hesaplanmadı (NaN).",
            )
        )
    elif status == "nominal":
        warnings.append(
            warning(
                "IAS29_NOMINAL",
                f"{symbol} değerleri nominal TL (UMS 29 yok), büyüme enflasyonu içerir.",
            )
        )
    if FLAG_HOLDING_EBITDA in flags:
        warnings.append(
            warning(
                "HOLDING_EBITDA_LIMITED",
                "Holding şablonu: konsolide FAVÖK farklı sektörleri içerir, sektör şirketleriyle "
                "karşılaştırılmamalı.",
            )
        )
    missing = unreported_periods(known, as_of)
    if missing:
        warnings.append(
            warning(
                "PERIOD_NOT_YET_REPORTED",
                f"Raporu {iso(as_of)} itibarıyla açıklanmamış dönem(ler): "
                f"{', '.join(m['period'] for m in missing)} (dönem sonu geçti, kullanılmadı).",
                f"Periods not yet reported as of {iso(as_of)}: "
                f"{', '.join(m['period'] for m in missing)} (period ended, not used).",
            )
        )
    return warnings


def _sources(symbol: str, chosen: pd.DataFrame) -> list[dict]:
    keys = [
        f"{row.period}/{symbol}_{row.notification_id}_{row.period}.xls"
        for row in chosen.itertuples()
    ]
    return [
        {"dataset": "kap", "key": key, "manifest_sha256": manifest_sha256("kap", key)}
        for key in keys
    ]


# --- get_fundamental_metrics ------------------------------------------------------------
def _period_view(entry: dict) -> dict:
    """Dönem satırı (tam zarfta hepsi kalır). Çıkanlar:
    - dönem sonu ve TTM tutarları (oranlar TTM'yi zaten kullanır);
    - flags ve margin_basis (uyarılar ve dönem kodu aynı bilgiyi verir);
    - 1. çeyrekte çeyrek tutarı (yıl başından tutarla aynı);
    - büyüme: 1-3. çeyrekte yıl başından, 4. çeyrekte çeyrek (yaklaşık) oranı
      (iyileşme kuralıyla aynı esas).
    """
    quarter = int(entry["period"][-1])

    def keep(key: str) -> bool:
        if key in ("period_end", "flags", "margin_basis") or key.endswith("_ttm_bn_try"):
            return False
        if quarter == 1 and key.endswith("_q_bn_try"):
            return False
        if key.endswith("_growth_ytd_pct"):
            return quarter == 4
        if key.endswith("_growth_q_pct"):
            return quarter != 4
        return True

    return {k: v for k, v in entry.items() if keep(k)}


def _metrics_view(result: dict, params: dict) -> dict:
    """Model görünümü: dönem satırları kısaltılmış (docs/tools.md)."""
    return {
        **pick(result, ("ticker", "template", "ias29", "unit", "margin_basis_note")),
        "periods": [_period_view(p) for p in result["periods"]],
    }


@register(
    "get_fundamental_metrics",
    VERSION,
    "Hissenin KAP mali tablolarından, açıklama tarihine göre (point-in-time) dönem başına temel "
    "metriklerini (hasılat, FAVÖK marjı, net kâr, net borç, net borç/FAVÖK, ROE; bankada net "
    "faiz geliri, sigortada prim) ve kalite bayraklarını döndürür. Tutarlar milyar TL'dir.",
    MetricsParams,
    result_view=_metrics_view,
    short_description=(
        "En fazla 6 metrikle hissenin KAP bilançolarından açıklama tarihine göre dönem başına "
        "temel metrikleri (milyar TL, %, oran) verir."
    ),
)
def run_get_fundamental_metrics(params: MetricsParams) -> dict:
    known, chosen, ctx = _known_reports(params)
    template = ctx["template"]
    metrics = params.metrics or DEFAULT_METRICS.get(template, DEFAULT_METRICS["general"])
    available = [m for m, fields in FIELDS.items() if all(f in known.columns for f, _ in fields)]
    invalid = [m for m in metrics if m not in available]
    if invalid:
        raise ToolError(
            INVALID_PARAMS,
            f"{params.ticker} ({template} şablonu) için olmayan metrik: {', '.join(invalid)}. "
            f"Geçerli: {', '.join(available)}.",
            f"Metric not available for {params.ticker} ({template} template): "
            f"{', '.join(invalid)}. Valid: {', '.join(available)}.",
        )
    periods = []
    for row in chosen.itertuples():
        entry = {
            "period": row.period,
            "period_end": iso(row.period_end),
            "announced": iso(row.available_from),
            "flags": [f for f in row.quality_flags.split(";") if f],
        }
        for metric in metrics:
            for column, unit in FIELDS[metric]:
                rounder, suffix = ROUND[unit]
                entry[column + suffix] = rounder(getattr(row, column))
        if "ebitda_margin" in metrics:
            entry["margin_basis"] = BASIS[int(row.period[-1])]
        periods.append(entry)

    warnings = _common_warnings(params.ticker, known, chosen, ctx["as_of"])
    quarterly = any(c.endswith("_q") for m in metrics for c, _ in FIELDS[m])
    if quarterly and chosen["q4_approx"].any():
        warnings.append(
            warning(
                "Q4_APPROX",
                "4. çeyrek değerleri yıllık − 9 aylık olarak hesaplandı (farklı raporlar, UMS 29 "
                "altında yaklaşık).",
            )
        )
    debt = {"net_debt", "net_debt_to_ebitda"} & set(metrics)
    if debt:
        net_cash = chosen.loc[chosen["net_debt"] < 0, "period"].tolist()
        if net_cash:
            warnings.append(
                warning(
                    "NET_CASH",
                    "Negatif net borç ve net borç/FAVÖK net nakit pozisyonudur, düşük "
                    f"borçluluk gibi yorumlanmamalı. Net nakit dönemler: {', '.join(net_cash)}.",
                )
            )
    if "net_debt_to_ebitda" in metrics:
        non_positive = chosen.loc[chosen["ebitda_ttm"] <= 0, "period"].tolist()
        if non_positive:
            warnings.append(
                warning(
                    "EBITDA_NON_POSITIVE",
                    f"FAVÖK (TTM) ≤ 0 olan dönemlerde net borç/FAVÖK hesaplanmadı: "
                    f"{', '.join(non_positive)}.",
                )
            )
    if "net_debt_ex_leases" in metrics and chosen["lease_liabilities"].isna().all():
        warnings.append(
            warning(
                "LEASES_NOT_REPORTED",
                f"{params.ticker} kiralama borcunu borçlanmalar içinde ayrıştırmıyor, "
                "net_debt_ex_leases hesaplanamadı. Net borç kiralama dahildir.",
            )
        )

    result = {
        "ticker": params.ticker,
        "template": template,
        "ias29": _ias29_status(params.ticker),
        "unit": "milyar TL (_bn_try), yüzde (_pct)",
        "margin_basis_note": MARGIN_BASIS_NOTE if "ebitda_margin" in metrics else None,
        "metrics": metrics,
        "periods": periods,
    }
    return make_envelope(
        tool="get_fundamental_metrics",
        version=VERSION,
        as_of=ctx["as_of"],
        params=params.model_dump() | {"as_of": ctx["as_of"], "metrics": metrics},
        window=(chosen["available_from"].min(), chosen["available_from"].max()),
        result=result,
        n_observations=len(chosen),
        warnings=warnings,
        gate=decide_gate(warnings, 0, len(chosen)),
        sources=_sources(params.ticker, chosen),
    )


def get_fundamental_metrics(
    ticker: str,
    start: str | date | None = None,
    end: str | date | None = None,
    as_of: str | date | None = None,
    metrics: list[str] | None = None,
) -> dict:
    """Doğrudan Python çağrısı. as_of > analiz tarihi -> LookAheadError; diğer hatalar ToolError."""
    model = validated(
        MetricsParams, ticker=ticker, start=start, end=end, as_of=as_of, metrics=metrics
    )
    return run_get_fundamental_metrics(model)


# --- calculate_fundamental_change -------------------------------------------------------
def _improvement(known: pd.DataFrame, row: pd.Series, metric: str) -> dict:
    """Seçilen ölçütte geçen yılın aynı dönemine göre iyileşme (docs/fundamental_change.md)."""
    quarter = int(row["period"][-1])
    if metric == "ebitda_margin":
        out = fc.improvement(row["ebitda_margin"], row["ebitda_margin_prev_year"])
        return {
            "current_pct": pct(row["ebitda_margin"]),
            "prior_pct": pct(row["ebitda_margin_prev_year"]),
            "change_pp": pct(out["change"]),
            "improved": out["improved"],
            "basis": BASIS[quarter],
        }
    if metric == "net_debt_to_ebitda":
        prior_period = f"{int(row['period'][:4]) - 1}_{quarter}"
        prior = known.loc[known["period"] == prior_period, "net_debt_to_ebitda"]
        prior_value = prior.iloc[0] if len(prior) else float("nan")
        out = fc.improvement(row["net_debt_to_ebitda"], prior_value, lower_is_better=True)
        return {
            "current": ratio(row["net_debt_to_ebitda"]),
            "prior": ratio(prior_value),
            "prior_period": prior_period,
            "change": ratio(out["change"]),
            "improved": out["improved"],
            "basis": "same_period_prior_year_report",
        }
    name = metric.removesuffix("_growth")
    value = row[f"{name}_growth_ytd"] if quarter == 4 else row[f"{name}_growth_q"]
    out = fc.improvement(value, None)
    return {
        "growth_pct": pct(value),
        "improved": out["improved"],
        "basis": "annual" if quarter == 4 else "quarter",
    }


def _completion(event: dict) -> dict:
    """En son açıklama: ufuk başına bitiş tarihi (tamamlanmadıysa null + gözlenen gün)."""
    out = pick(event, ("period", "announced"))
    for h, cell in event["horizons"].items():
        if cell.get("end_date") != event["announced"]:  # 1 günlük ufuk açıklama günüdür (bütçe)
            out[f"h{h}_end_date"] = cell.get("end_date")
        if not cell["complete"]:
            out[f"h{h}_days_observed"] = cell.get("days_observed")
    out["complete"] = all(c["complete"] for c in event["horizons"].values())
    return out


def _change_view(result: dict, params: dict) -> dict:
    """Model görünümü: olay başına iyileşme ve düzeltilmiş getiriler, özet.

    Ham hisse/endeks getirileri ve önceki yıl değeri tam zarfta kalır (değişim ve iyileşme
    görünümde). Tamamlanmamış ufuk {"complete": false} olarak görünür. Sektör karşılaştırması
    tek alandır: sektör endeksi varsa sector_pp, yoksa grup medyanı peers_pp (relative aracındaki
    sektör getirisi kuralı); diğeri tam zarfta kalır.
    """
    sector = "sector" if result["sector_benchmark"] != MARKET else "peers"
    keys = ("xu100_pp", f"{sector}_pp")
    events = []
    for event in result["events"]:
        events.append(
            {
                **pick(event, ("period", "announced")),
                "improvement": {
                    k: v for k, v in event["improvement"].items() if k not in VIEW_DROP_IMPROVEMENT
                },
                "horizons": {
                    h: pick(c, keys) or {"complete": False} for h, c in event["horizons"].items()
                },
            }
        )
    latest = max(result["events"], key=lambda e: e["announced"]) if result["events"] else None
    return {
        # Q4: en son açıklamanın ufuk başına bitiş tarihi ve tamamlanma durumu her zaman görünür.
        "latest_completion": None if latest is None else _completion(latest),
        **pick(result, ("ticker", "group", "improvement_metric")),
        # Peer listesi yalnız karşılaştırma grup medyanıyken (sektör endeksi varsa kullanılmıyor).
        **({"peers": result["peers"]} if sector == "peers" else {}),
        # Bütçe (latest_completion için): esasın kısa hali; ayrıntı ve comparison_note tam zarfta.
        "improvement_basis": result["improvement_basis"].split(",")[0],
        "sector_comparison": f"{result['sector_benchmark']} endeksi"
        if sector == "sector"
        else None,
        "events": events,
        "summary": {
            h: {
                k: v
                for k, v in cell.items()
                if k in ("n_improved", "n_not_improved", "xu100", sector)
            }
            for h, cell in result["summary"].items()
        },
        "note": short(result["note"]),
    }


@register(
    "calculate_fundamental_change",
    VERSION,
    "Her bilanço açıklamasından (KAP available_from günü) sonraki 1/5/20 işlem günü getirisini, "
    "XU100'e, sektör benchmark'ına ve grubun diğer üyelerinin medyanına göre piyasaya göre "
    "düzeltilmiş getiri (basit fark) olarak verir; seçilen ölçütte iyileşen ve iyileşmeyen "
    "çeyrekleri Welch t-testiyle karşılaştırır.",
    ChangeParams,
    result_view=_change_view,
    short_description=(
        "Her bilanço açıklamasından sonraki 1/5/20 gün getirisini XU100'e ve grup medyanına göre "
        "verir, iyileşen ve iyileşmeyen çeyrekleri karşılaştırır. Grup ve sektör karşılaştırmasını "
        "zaten içerir, ayrı sektör sıralaması gerekmez."
    ),
)
def run_calculate_fundamental_change(params: ChangeParams) -> dict:
    known, chosen, ctx = _known_reports(params)
    as_of, symbol, metric = ctx["as_of"], params.ticker, params.improvement
    if metric in {"ebitda_margin", "net_debt_to_ebitda"} and "ebitda_margin" not in known.columns:
        raise ToolError(
            INVALID_PARAMS,
            f"{symbol} ({ctx['template']} şablonu) için FAVÖK yok; improvement için "
            "net_income_growth kullan.",
            f"{symbol} ({ctx['template']} template) has no EBITDA; use net_income_growth "
            "for improvement.",
        )
    if metric == "revenue_growth" and "revenue_growth_q" not in known.columns:
        raise ToolError(
            INVALID_PARAMS,
            f"{symbol} ({ctx['template']} şablonu) için hasılat yok; improvement için "
            "net_income_growth kullan.",
            f"{symbol} ({ctx['template']} template) has no revenue; use net_income_growth "
            "for improvement.",
        )
    group = config.peer_group_of(symbol)
    peers = [m for m in config.PEER_GROUPS[group] if m != symbol] if group else []
    benchmark = config.benchmark_of(symbol) if group else MARKET
    sector_index = benchmark if benchmark != MARKET else None
    symbols = list(
        dict.fromkeys([symbol, MARKET, *([sector_index] if sector_index else []), *peers])
    )
    calendar = trading_calendar()
    calendar = calendar[calendar <= as_of]
    closes = rel.aligned_closes(
        {s: load_prices(s, end=iso(as_of))["adj_close"] for s in symbols}, calendar
    )
    horizons = sorted(set(params.horizons))

    events, clipped, abnormal = [], [], {h: {} for h in horizons}
    for _, row in chosen.iterrows():
        t0 = row["available_from"]
        cells = {}
        for h in horizons:
            returns, last_day = fc.window_return(closes, t0, h)
            if last_day is None:
                clipped.append(f"{row['period']} {h}g")
                observed = int((closes.index >= t0).sum())
                cells[str(h)] = {"complete": False, "end_date": None, "days_observed": observed}
                continue
            stock, market = returns[symbol], returns[MARKET]
            peer = fc.peer_median(returns, peers) if peers else float("nan")
            cell = {
                "complete": True,
                "end_date": iso(last_day),
                "return_pct": pct(stock),
                "market_pct": pct(market),
                "xu100_pp": pct(stock - market),
            }
            if sector_index:
                cell["sector_pct"] = pct(returns[sector_index])
                cell["sector_pp"] = pct(stock - returns[sector_index])
            if peers:
                cell["peers_median_pct"] = pct(peer)
                cell["peers_pp"] = pct(stock - peer)
            cells[str(h)] = cell
            abnormal[h][row["period"]] = {
                "xu100": stock - market,
                "peers": stock - peer,
                "sector": stock - returns[sector_index] if sector_index else float("nan"),
            }
        events.append(
            {
                "period": row["period"],
                "announced": iso(t0),
                "improvement": _improvement(known, row, metric),
                "horizons": cells,
            }
        )

    improved = pd.Series({e["period"]: e["improvement"]["improved"] for e in events}, dtype=object)
    comparisons = ["xu100", *(["sector"] if sector_index else []), *(["peers"] if peers else [])]
    summary = {}
    for h in horizons:
        frame = pd.DataFrame(abnormal[h]).T
        cell = {}
        for name in comparisons:
            values = frame[name] if name in frame else pd.Series(dtype=float)
            groups = fc.compare_groups(values, improved)
            if name == "xu100":  # n, XU100 karşılaştırmasının tamamlanmış olaylarıdır
                cell["n_improved"] = groups["improved"]["n"]
                cell["n_not_improved"] = groups["not_improved"]["n"]
            cell[name] = {
                "improved_mean_pp": pct(groups["improved"]["mean"]),
                "not_improved_mean_pp": pct(groups["not_improved"]["mean"]),
                "welch_p": ratio(groups["welch_p"]),
            }
        summary[str(h)] = cell

    warnings = _common_warnings(symbol, known, chosen, as_of)
    warnings += return_basis_warning([MARKET, *([sector_index] if sector_index else [])])
    if clipped:
        warnings.append(
            warning(
                "END_CLIPPED",
                f"Ufku analiz tarihini ({iso(as_of)}) aşan getiriler hesaplanmadı (NaN): "
                f"{', '.join(clipped)}. Sonraki fiyat kullanılmaz.",
                f"Returns whose horizon passes the analysis date ({iso(as_of)}) were not computed "
                f"(NaN): {', '.join(clipped)}. Later prices are not used.",
            )
        )
    if not group:
        warnings.append(
            warning(
                NO_PEER_GROUP,
                f"{symbol} için peer grubu yok, yalnız XU100'e göre düzeltilmiş getiri verildi.",
            )
        )
    n_known = int(improved.notna().sum())
    n_better = int(improved.eq(True).sum())
    if min(n_better, n_known - n_better) < LOW_SAMPLE_N:
        warnings.append(
            warning(
                "LOW_SAMPLE",
                f"İyileşen {n_better}, iyileşmeyen {n_known - n_better} çeyrek var (her grupta "
                f"en az {LOW_SAMPLE_N} önerilir), karşılaştırma ve p-değeri güvenilir değil.",
            )
        )
    if improved.isna().any():
        missing = ", ".join(improved[improved.isna()].index)
        warnings.append(
            warning(
                "IMPROVEMENT_UNDEFINED",
                f"İyileşme hesaplanamayan dönemler (değer NaN, ör. FAVÖK ≤ 0 veya önceki yıl "
                f"raporu yok): {missing}. Bu dönemler karşılaştırmaya girmedi.",
            )
        )

    result = {
        "ticker": symbol,
        "group": group,
        "peers": peers,
        "sector_benchmark": benchmark,
        "comparison_note": None
        if sector_index or not group
        else "Grup benchmark'ı XU100; sektör karşılaştırması grup medyanıdır.",
        "improvement_metric": metric,
        "improvement_basis": IMPROVEMENT_BASIS[metric],
        "return_definition": "kapanış[t0+h-1] / kapanış[t0-1] - 1; t0 = available_from",
        "abnormal_definition": "piyasaya göre düzeltilmiş getiri (basit fark, beta yok)",
        "events": events,
        "summary": summary,
        "note": CAUSALITY_NOTE,
    }
    expected = len(chosen) * len(horizons)
    return make_envelope(
        tool="calculate_fundamental_change",
        version=VERSION,
        as_of=as_of,
        params=params.model_dump() | {"as_of": as_of, "sector_benchmark": benchmark},
        window=(chosen["available_from"].min(), calendar[-1]),
        result=result,
        n_observations=expected - len(clipped),
        incomplete=(len(clipped), "ufku analiz tarihini aşan getiriler" if clipped else None),
        warnings=warnings,
        gate=decide_gate(warnings, 0, expected),
        sources=_sources(symbol, chosen)
        + [
            {"dataset": "prices", "key": s, "manifest_sha256": manifest_sha256("prices", s)}
            for s in symbols
        ],
    )


def calculate_fundamental_change(
    ticker: str,
    start: str | date | None = None,
    end: str | date | None = None,
    as_of: str | date | None = None,
    improvement: str = "ebitda_margin",
    horizons: list[int] | None = None,
) -> dict:
    """Doğrudan Python çağrısı. as_of > analiz tarihi -> LookAheadError; diğer hatalar ToolError."""
    model = validated(
        ChangeParams,
        ticker=ticker,
        start=start,
        end=end,
        as_of=as_of,
        improvement=improvement,
        horizons=horizons or list(HORIZONS),
    )
    return run_calculate_fundamental_change(model)
