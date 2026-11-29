"""test_weekday_pattern: takvim örüntülerinin örneklem içi / dışı testi.

Hesap bist.analytics.calendar_patterns'tadır. Şablonlar sabit sözlüktür (serbest DSL yok):
weekday_effect, week_sequence, streak_reversal, large_move_reversal. Her dönem ayrı
değerlendirilir; `stability` iki dönemin sonucunu karşılaştırır. Tanımlar: docs/patterns.md.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated, Any, Literal

import pandas as pd
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_serializer,
    model_validator,
)

from bist import config
from bist.analytics import calendar_patterns as cp
from bist.datastore import check_as_of, load_prices, trading_calendar
from bist.datastore.sources import manifest_sha256
from bist.tools.core.envelope import (
    INVALID_RANGE,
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
from bist.tools.core.view import pick, short
from bist.tools.core.window import check_symbol, normalize_symbol, validated

VERSION = "1.0"
LOW_SAMPLE_N = 20
SELECTION_NOTE = (
    "Bu örüntü veriye bakılarak seçildiyse (birçok dizi, eşik veya gün denendiyse) "
    "p-değerleri iyimserdir; belirleyici olan örneklem dışı sonuçtur."
)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Period(_Strict):
    start: date = Field(description="Dönem başı (YYYY-MM-DD).")
    end: date = Field(description="Dönem sonu (YYYY-MM-DD).")

    @model_validator(mode="after")
    def _order(self) -> Period:
        if self.start > self.end:
            raise ParamError("start, end'den sonra olamaz", "start cannot be after end")
        return self


class WeekdayEffect(_Strict):
    type: Literal["weekday_effect"]


class WeekSequence(_Strict):
    type: Literal["week_sequence"]
    signs: str = Field(
        description="Pzt..Cum işaretleri: U (yükseliş), D (düşüş), "
        "A (fark etmez, sonuca dahil değil)."
    )
    condition_days: int | None = Field(
        default=None, ge=1, le=4, description="Koşul gün sayısı; verilmezse baştaki aynı blok."
    )

    @field_validator("signs")
    @classmethod
    def _signs(cls, value: str) -> str:
        value = value.strip().upper()
        if len(value) != 5 or set(value) - set("UDA"):
            raise ParamError(
                "signs 5 karakter olmalı (Pzt..Cum) ve yalnız U, D, A içermeli",
                "signs must be 5 characters (Mon..Fri) of U, D, A only",
            )
        return value

    def split(self) -> int:
        k = self.condition_days or cp.default_condition_days(self.signs)
        if k >= 5:
            raise ParamError(
                "koşul tüm haftayı kapsıyor; condition_days 1-4 verilmeli",
                "the condition covers the whole week; give condition_days 1-4",
            )
        if not cp.outcome_columns(self.signs, k):
            raise ParamError(
                "koşuldan sonra U/D işaretli sonuç günü yok (A sonuca dahil değil)",
                "no U/D outcome day after the condition (A is not part of the outcome)",
            )
        return k


class StreakReversal(_Strict):
    type: Literal["streak_reversal"]
    n: int = Field(default=3, ge=2, le=10, description="Ardışık gün sayısı.")
    m: int = Field(default=2, ge=1, le=10, description="Sonraki gün sayısı (bileşik getiri).")
    # bist-ft2 (2026-11-29, docs/patterns.md): up = yükseliş serisi sonrası düşüş (beklenen yön -1).
    direction: Literal["down", "up"] = Field(
        default="down", description="Seri yönü: down (düşüş serisi) | up (yükseliş serisi)."
    )

    @model_serializer(mode="wrap")
    def _omit_default_direction(self, handler):
        """Varsayılan `down` parametre yankısına yazılmaz: önceki zarflar bayt bayt aynı kalır."""
        data = handler(self)
        if data.get("direction") == "down":
            data.pop("direction")
        return data


class LargeMoveReversal(_Strict):
    type: Literal["large_move_reversal"]
    threshold_pct: float = Field(default=3.0, ge=0.5, le=20, description="Günlük düşüş eşiği (%).")
    horizons: list[int] = Field(default=[1, 3, 5], min_length=1, max_length=5)
    # 2026-11-29: verilmezse 3 ufuklardaysa 3, değilse en küçük ufuk (docs/patterns.md); alan
    # kompakt şemada gizli, sabit 3 varsayılanı "1 ve 5 gün" sorularında INVALID_PARAMS veriyordu.
    primary_horizon: int | None = Field(
        default=None, description="stability için ufuk (horizons içinde)."
    )

    @model_validator(mode="after")
    def _horizons(self) -> LargeMoveReversal:
        if not all(1 <= h <= 20 for h in self.horizons):
            raise ParamError("ufuklar 1-20 işlem günü olmalı", "horizons must be 1-20 trading days")
        if self.primary_horizon is None:
            self.primary_horizon = 3 if 3 in self.horizons else min(self.horizons)
        if self.primary_horizon not in self.horizons:
            raise ParamError(
                "primary_horizon, horizons içinde olmalı", "primary_horizon must be in horizons"
            )
        self.horizons = sorted(set(self.horizons))
        return self


Pattern = Annotated[
    WeekdayEffect | WeekSequence | StreakReversal | LargeMoveReversal, Field(discriminator="type")
]


class PatternParams(_Strict):
    ticker: str = Field(description="Hisse kodu (BIST kısa kodu).")
    pattern: Pattern = Field(
        description="Şablon: type ve o türün alanları (weekday_effect; week_sequence: signs, "
        "condition_days; streak_reversal: n, m; large_move_reversal: threshold_pct, horizons)."
    )
    in_sample: Period = Field(description="Örneklem içi dönem.")
    out_of_sample: Period | None = Field(default=None, description="Örneklem dışı dönem.")
    pattern_params: dict | None = Field(
        default=None, description="Şablon parametreleri (pattern içine birleştirilir)."
    )
    slippage: float = Field(default=0.0005, ge=0, le=0.02, description="Yön başına kayma.")
    as_of: date | None = Field(
        default=None,
        description=f"Analiz tarihi; verilmezse {config.ANALYSIS_DATE}. Sonrası kullanılamaz.",
    )

    @model_validator(mode="before")
    @classmethod
    def _merge(cls, data: Any) -> Any:
        if isinstance(data, dict):
            pattern = data.get("pattern")
            if isinstance(pattern, str):
                pattern = {"type": pattern}
            if isinstance(pattern, dict) and data.get("pattern_params"):
                pattern = pattern | data["pattern_params"]
            data = data | {"pattern": pattern, "pattern_params": None}
        return data

    @field_validator("ticker")
    @classmethod
    def _ticker(cls, value: str) -> str:
        return normalize_symbol(value)

    @model_validator(mode="after")
    def _periods(self) -> PatternParams:
        if self.out_of_sample and self.out_of_sample.start <= self.in_sample.end:
            raise ParamError(
                "out_of_sample, in_sample bittikten sonra başlamalı",
                "out_of_sample must start after in_sample ends",
            )
        if isinstance(self.pattern, WeekSequence):
            self.pattern.split()
        return self


def _stats(block: dict) -> dict:
    return {
        "n": block["n"],
        "mean_pct": pct(block["mean"]),
        "median_pct": pct(block["median"]),
        "up_rate_pct": pct(block["up_rate"]),
    }


def _comparison(result: dict, direction: int, cost: float) -> dict:
    mean = result["conditional"]["mean"]
    sign = direction or 1
    adjusted = None if mean is None else mean - sign * 2 * cost
    return {
        "conditional": _stats(result["conditional"]),
        "unconditional": _stats(result["unconditional"]),
        "mean_diff_pp": pct(result["mean_diff"]),
        "welch_p": ratio(result["welch_p"]),
        "binomial_p": ratio(result["binomial_p"]),
        "binomial_alternative": result["binomial_alternative"],
        "cost_adjusted_mean_pct": pct(adjusted),
        "_cost_erases": mean is not None and sign * mean > 0 and sign * adjusted <= 0,
    }


def _evaluate(pattern, returns, calendar, start, end, cost) -> tuple[dict, Any, dict]:
    """(dönem sonucu, stability girdisi, iç bayraklar)."""
    flags = {"low_sample": False, "partial_weeks": 0, "cost_erases": []}
    window = returns.loc[start:end]
    if isinstance(pattern, WeekdayEffect):
        effect = cp.weekday_effect(window)
        days, primary = {}, {}
        clean = window.dropna()
        for number, name in enumerate(cp.WEEKDAYS):
            row = effect["days"][name]
            others = clean[clean.index.day_of_week != number].mean()
            diff = row["mean"] - others if row["mean"] is not None else None
            adjusted = row["mean"] - 2 * cost if row["mean"] is not None else None
            days[name] = {
                "n": row["n"],
                "mean_pct": pct(row["mean"]),
                "median_pct": pct(row["median"]),
                "up_rate_pct": pct(row["up_rate"]),
                "diff_vs_others_pp": pct(diff),
                "welch_p": ratio(row["welch_p"]),
                "welch_p_holm": ratio(row["welch_p_holm"]),
                "cost_adjusted_mean_pct": pct(adjusted),
            }
            primary[name] = (diff, row["welch_p_holm"])
            flags["low_sample"] |= row["n"] < LOW_SAMPLE_N
            if row["mean"] is not None and row["mean"] > 0 >= adjusted:
                flags["cost_erases"].append(name)
        return {"days": days, "kruskal_p": ratio(effect["kruskal_p"])}, primary, flags
    if isinstance(pattern, WeekSequence):
        k = pattern.split()
        weeks, partial = cp.full_weeks(window, calendar[(calendar >= start) & (calendar <= end)])
        result = cp.week_sequence(weeks, pattern.signs, k)
        flags["partial_weeks"] = partial
        flags["low_sample"] = result["n_condition"] < LOW_SAMPLE_N
        comparison = _comparison(result, result["expected_direction"], cost)
        if comparison.pop("_cost_erases"):
            flags["cost_erases"].append("conditional")
        out = {
            "n_full_weeks": result["n_weeks"],
            "n_partial_weeks_excluded": partial,
            "condition_signs": pattern.signs[:k],
            "outcome_signs": pattern.signs[k:],
            "condition_days": list(cp.WEEKDAYS[:k]),
            "outcome_days": [cp.WEEKDAYS[i] for i in cp.outcome_columns(pattern.signs, k)],
            "n_condition": result["n_condition"],
            "n_full_pattern": result["n_full_pattern"],
        } | comparison
        return out, (result["mean_diff"], result["welch_p"]), flags
    if isinstance(pattern, StreakReversal):
        sign = -1 if pattern.direction == "up" else 1  # yükseliş serisi: düşüş beklenir
        events = cp.streak_events(returns, pattern.n, pattern.direction)
        result = cp.event_study(returns, events, pattern.m, start, end, direction=sign)
        flags["low_sample"] = result["n_events"] < LOW_SAMPLE_N
        comparison = _comparison(result, sign, cost)
        if comparison.pop("_cost_erases"):
            flags["cost_erases"].append("conditional")
        out = {"n_events": result["n_events"], "n_incomplete": result["n_incomplete"]} | comparison
        if pattern.direction == "up":
            out = {"direction": "up", "expected_direction": "down"} | out
        return out, (result["mean_diff"], result["welch_p"]), flags
    events = cp.large_move_events(returns, pattern.threshold_pct / 100)
    horizons, primary = {}, None
    for h in pattern.horizons:
        result = cp.event_study(returns, events, h, start, end)
        comparison = _comparison(result, 1, cost)
        if comparison.pop("_cost_erases"):
            flags["cost_erases"].append(f"{h}g")
        horizons[str(h)] = {
            "n_events": result["n_events"],
            "n_incomplete": result["n_incomplete"],
        } | comparison
        if h == pattern.primary_horizon:
            primary = (result["mean_diff"], result["welch_p"])
            flags["low_sample"] = result["n_events"] < LOW_SAMPLE_N
    raw = [horizons[str(h)]["welch_p"] for h in pattern.horizons]
    for h, adjusted in zip(pattern.horizons, cp.holm(raw), strict=True):
        horizons[str(h)]["welch_p_holm"] = ratio(adjusted)
    return {"horizons": horizons}, primary, flags


def _family(pattern) -> tuple[int, str]:
    if isinstance(pattern, WeekdayEffect):
        return 5, (
            "5 hafta günü ayrı ayrı test edildi; Holm düzeltmeli p-değerleri "
            "(welch_p_holm) raporlandı. Kruskal-Wallis tüm günleri tek testle sınar. "
            + SELECTION_NOTE
        )
    if isinstance(pattern, LargeMoveReversal):
        return len(pattern.horizons), (
            f"{len(pattern.horizons)} ufuk test edildi; Holm "
            "düzeltmeli p-değerleri raporlandı. " + SELECTION_NOTE
        )
    return 1, "Tek hipotez test edildi. " + SELECTION_NOTE


PERIOD_DROP = ("condition_signs", "outcome_signs", "condition_days", "binomial_alternative")
DAY_KEYS = ("n", "mean_pct", "diff_vs_others_pp", "welch_p_holm", "cost_adjusted_mean_pct")


def _period_view(period: dict | None) -> dict | None:
    if not period:
        return None
    view = {k: v for k, v in period.items() if k not in PERIOD_DROP}
    if "days" in period:
        view["days"] = {d: pick(v, DAY_KEYS) for d, v in period["days"].items()}
    if "horizons" in period:
        view["horizons"] = {
            h: {
                "n_events": v["n_events"],
                "conditional": pick(v["conditional"], ("n", "mean_pct", "up_rate_pct")),
                "unconditional_mean_pct": v["unconditional"]["mean_pct"],
                **pick(v, ("mean_diff_pp", "welch_p_holm", "cost_adjusted_mean_pct")),
            }
            for h, v in period["horizons"].items()
        }
    return view


def _model_view(result: dict, params: dict) -> dict:
    """Model görünümü: dönem tabloları (gün başına çekirdek alanlar), stability, kısa not."""
    return {
        **pick(result, ("pattern", "cost_round_trip_pct", "stability", "n_tests_in_family")),
        "in_sample": _period_view(result["in_sample"]),
        "out_of_sample": _period_view(result.get("out_of_sample")),
        "multiple_testing_note": short(result["multiple_testing_note"], 200),
    }


@register(
    "test_weekday_pattern",
    VERSION,
    "Bir hissede takvim örüntüsünü (hafta günü etkisi, haftalık işaret dizisi, ardışık düşüş "
    "veya büyük düşüş sonrası dönüş) örneklem içi ve dışı dönemlerde koşulsuz getiriyle "
    "karşılaştırarak test eder; p-değerleri, maliyet sonrası ortalama ve kararlılık döndürür.",
    PatternParams,
    result_view=_model_view,
    short_description=(
        "Hissede takvim örüntüsünü (weekday_effect, week_sequence, streak_reversal, "
        "large_move_reversal) örneklem içi ve dışı dönemlerde koşulsuz getiriyle karşılaştırır."
    ),
    advanced=(
        "pattern.primary_horizon",
        "pattern_params",
        "slippage",
    ),
)
def run_test_weekday_pattern(params: PatternParams) -> dict:
    as_of = check_as_of(params.as_of or config.ANALYSIS_DATE)
    symbol = params.ticker
    warnings = check_symbol(symbol, "stock")
    periods = {"in_sample": params.in_sample, "out_of_sample": params.out_of_sample}
    bounds = {}
    for name, period in periods.items():
        if period is None:
            continue
        start, end = pd.Timestamp(period.start), pd.Timestamp(period.end)
        if start > as_of:
            raise ToolError(
                INVALID_RANGE, f"{name} analiz tarihinden ({iso(as_of)}) sonra başlıyor."
            )
        if end > as_of:
            warnings.append(
                warning(
                    "END_CLIPPED",
                    f"Analiz tarihinden (as_of) sonrası kullanılamaz; {name} dönemi {iso(as_of)} "
                    "tarihinde kesildi.",
                )
            )
            end = as_of
        bounds[name] = (start, end)

    calendar = trading_calendar()
    calendar = calendar[calendar <= as_of]
    returns = cp.daily_returns(load_prices(symbol, end=iso(as_of))["adj_close"], calendar)
    cost = config.TRANSACTION_COST + params.slippage
    results, primaries, all_flags = {}, {}, {}
    for name, (start, end) in bounds.items():
        result, primary, flags = _evaluate(params.pattern, returns, calendar, start, end, cost)
        results[name] = {"period": {"start": iso(start), "end": iso(end)}} | result
        primaries[name], all_flags[name] = primary, flags

    out = primaries.get("out_of_sample")
    if isinstance(params.pattern, WeekdayEffect):
        stability = {
            day: cp.stability(primaries["in_sample"][day], out[day] if out else None)
            for day in cp.WEEKDAYS
        }
    else:
        stability = cp.stability(primaries["in_sample"], out)
    n_tests, note = _family(params.pattern)

    for name, flags in all_flags.items():
        if flags["low_sample"]:
            warnings.append(
                warning(
                    "LOW_SAMPLE",
                    f"{name}: koşulun gerçekleştiği gözlem sayısı "
                    f"{LOW_SAMPLE_N}'den az; sonuç güvenilir değil.",
                )
            )
        if flags["partial_weeks"]:
            warnings.append(
                warning(
                    "PARTIAL_WEEKS_EXCLUDED",
                    f"{name}: 5 işlem günü tam olmayan "
                    f"{flags['partial_weeks']} hafta (tatil veya eksik veri) "
                    "dışarıda bırakıldı.",
                )
            )
        if flags["cost_erases"]:
            warnings.append(
                warning(
                    "COST_ERASES_EDGE",
                    f"{name}: maliyet sonrası (gidiş-dönüş "
                    f"%{pct(2 * cost)}) ortalama getirinin işareti değişiyor: "
                    + ", ".join(flags["cost_erases"])
                    + ".",
                )
            )
    gate = decide_gate(warnings, 0, 1)
    if all_flags["in_sample"]["low_sample"]:
        gate = config.Gate.INVESTIGATE

    first, last = bounds["in_sample"][0], max(e for _, e in bounds.values())
    normalized = params.model_dump() | {"as_of": as_of, "cost_per_side": cost}
    return make_envelope(
        tool="test_weekday_pattern",
        version=VERSION,
        as_of=as_of,
        params=normalized,
        window=(first, last),
        result={
            "pattern": params.pattern.model_dump(),
            "return_basis": "adj_close, kapanıştan kapanışa",
            "cost_round_trip_pct": pct(2 * cost),
            **results,
            "stability": stability,
            "n_tests_in_family": n_tests,
            "multiple_testing_note": note,
        },
        n_observations=int(returns.loc[first:last].notna().sum()),
        warnings=warnings,
        gate=gate,
        sources=[
            {
                "dataset": "prices",
                "key": symbol,
                "manifest_sha256": manifest_sha256("prices", symbol),
            }
        ],
    )


def test_weekday_pattern(
    ticker: str,
    pattern: str | dict,
    in_sample: dict,
    out_of_sample: dict | None = None,
    pattern_params: dict | None = None,
    as_of: str | date | None = None,
    slippage: float = 0.0005,
) -> dict:
    """Doğrudan Python çağrısı. as_of > analiz tarihi -> LookAheadError; diğer hatalar ToolError."""
    model = validated(
        PatternParams,
        ticker=ticker,
        pattern=pattern,
        in_sample=in_sample,
        out_of_sample=out_of_sample,
        pattern_params=pattern_params,
        as_of=as_of,
        slippage=slippage,
    )
    return run_test_weekday_pattern(model)


test_weekday_pattern.__test__ = False  # pytest bu adı test sanmasın
