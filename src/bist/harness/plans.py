"""Soru türüne göre durum planları (procedural memory; docs/harness_design.md §1).

PDF §23: "Each state should expose only a defined subset of MCP tools. The LLM must not invent new
actions or skip mandatory quality/backtest states." Durumların sırası PDF §23'teki sıradır; her
durum ya model adımı ya harness'in deterministik adımıdır. Soru türüne uymayan durum atlanmaz,
"uygulanmadı" gerekçesiyle günlüğe yazılır.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# PDF §23 sırası.
PDF_STATES = (
    "START",
    "SELECT_UNIVERSE",
    "LOAD_MARKET_DATA",
    "CHECK_DATA_QUALITY",
    "CALCULATE_TECHNICALS",
    "RUN_SECTOR_RELATIVE_ANALYSIS",
    "RUN_PATTERN_AND_REVERSAL_ANALYSIS",
    "LOAD_FUNDAMENTALS",
    "LOAD_MACRO_CONTEXT",
    "LOAD_NEWS_AND_SPEECH_CONTEXT",
    "BUILD_EVIDENCE",
    "PREVIEW_STRATEGIES",
    "RUN_BACKTEST",
    "RISK_GATE",
    "GENERATE_EXPLANATION",
    "HUMAN_REVIEW",
    "LOG_AND_CLOSE",
)
# Her soru türünde çalışan harness durumları (atlanamaz).
MANDATORY_HARNESS = ("CHECK_DATA_QUALITY", "BUILD_EVIDENCE", "RISK_GATE", "LOG_AND_CLOSE")

# Bağlam çağrısının teknik penceresi: başlangıç = as_of − 101 takvim günü (öğretmenin ve eğitim
# verisinin kuralı; ör. as_of 2026-09-10 -> 2026-06-01). Harness normalizasyonu bunu kullanır.
TECHNICAL_CONTEXT_DAYS = 101

QUESTION_TYPES = (
    "sector_catch_up",
    "technical_reversal",
    "weekday_pattern",
    "fundamental_reaction",
    "macro_relation",
    "general_descriptive",
    "out_of_scope",
)
# Tür dışı planlar (router `Route.plan`; A3): soru türü yukarıdakilerden biridir.
EXTRA_PLANS = ("relative_comparison", "nearest_fundamentals", "nearest_indicators", "nearest_macro")


@dataclass(frozen=True)
class ModelState:
    """Modelin araç çağırdığı durum."""

    name: str
    tools: tuple[str, ...]
    goal: str
    mandatory: bool = True
    max_calls: int = 1
    satisfies: tuple[str, ...] = ()  # ör. makro testi RUN_BACKTEST'i karşılar
    # Hipotezi sınamayan bağlam çağrısı: (araç, gün) -> start harness'çe as_of − gün yapılır
    # (`policy.normalize_context`, günlükte `harness_normalized`). Sınama çağrılarına konmaz.
    context_start: tuple[tuple[str, int], ...] = ()
    # Sınama araçları ve denetlenen alanlar: argüman sorudaki varlıkla (tek hisse, kur, örüntü, olay
    # türü, strateji, iyileşme ölçüsü) çelişirse çağrı çalıştırılmaz, ENTITY_MISMATCH düzeltme
    # turu açılır (`policy.entity_mismatch`; docs/harness.md).
    entity_check: tuple[tuple[str, tuple[str, ...]], ...] = ()


@dataclass(frozen=True)
class Plan:
    question_type: str
    states: tuple[ModelState, ...]
    preview_strategies: bool = False
    not_applicable: dict[str, str] = field(default_factory=dict)

    @property
    def tools(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(t for s in self.states for t in s.tools))

    def satisfied(self) -> set[str]:
        return {s.name for s in self.states} | {x for s in self.states for x in s.satisfies}


_BACKTEST_NOTE = "uygulanmadı: tanımlayıcı soru, sınanan hipotez yok (aday etiketi yasak)"

PLANS: dict[str, Plan] = {
    "sector_catch_up": Plan(
        "sector_catch_up",
        (
            ModelState(
                "RUN_SECTOR_RELATIVE_ANALYSIS",
                ("rank_sector_relative_strength",),
                "gruptaki geride kalanı ve lideri bul.",
            ),
            ModelState(
                "LOAD_FUNDAMENTALS",
                ("get_fundamental_metrics", "calculate_fundamental_change"),
                "geride kalanın son çeyrek temel verilerine bak (kalıcı mı geçici mi).",
            ),
            ModelState("LOAD_MACRO_CONTEXT", ("get_macro_context",), "dönemin makro bağlamını al."),
            ModelState(
                "RUN_BACKTEST",
                ("run_backtest",),
                "bulunan geride kalma durumunu sorunun dönemi ve ufuklarıyla geçmişte sına.",
                entity_check=(("run_backtest", ("strategy",)),),  # grup sorusu: hisse denetimi yok
            ),
        ),
        preview_strategies=True,
    ),
    "technical_reversal": Plan(
        "technical_reversal",
        (
            ModelState(
                "CALCULATE_TECHNICALS",
                ("calculate_indicators", "find_support_resistance"),
                "hissenin güncel teknik durumunu al.",
                max_calls=2,
                context_start=(("calculate_indicators", TECHNICAL_CONTEXT_DAYS),),
            ),
            ModelState(
                "RUN_PATTERN_AND_REVERSAL_ANALYSIS",
                ("detect_reversal_events", "run_backtest"),
                "sorudaki olayı ve koşul setlerini geçmişte sına.",
                max_calls=2,
                satisfies=("RUN_BACKTEST",),  # olay çalışması tabana karşı p ile sınamadır
                entity_check=(
                    ("detect_reversal_events", ("ticker", "event_type")),
                    ("run_backtest", ("ticker", "strategy")),
                ),
            ),
        ),
        preview_strategies=True,
    ),
    "weekday_pattern": Plan(
        "weekday_pattern",
        (
            ModelState(
                "RUN_BACKTEST",
                ("test_weekday_pattern",),
                "örüntüyü sorunun örneklem içi ve dışı dönemleriyle sına.",
                entity_check=(
                    ("test_weekday_pattern", ("ticker", "pattern", "in_sample", "out_of_sample")),
                ),
            ),
        ),
    ),
    "fundamental_reaction": Plan(
        "fundamental_reaction",
        (
            ModelState(
                "LOAD_FUNDAMENTALS",
                ("get_fundamental_metrics",),
                "çeyreklik metrikleri al.",
                entity_check=(("get_fundamental_metrics", ("ticker",)),),
            ),
            ModelState(
                "RUN_BACKTEST",
                ("calculate_fundamental_change",),
                "açıklama sonrası fiyat tepkisini sına.",
                entity_check=(("calculate_fundamental_change", ("ticker", "improvement")),),
            ),
        ),
    ),
    "macro_relation": Plan(
        "macro_relation",
        (
            ModelState(
                "LOAD_MACRO_CONTEXT",
                ("get_macro_context",),
                "makro bağlamı ve varsa hissenin kurla ilişkisini sına.",
                satisfies=("RUN_BACKTEST",),
                entity_check=(("get_macro_context", ("ticker", "fx")),),
            ),
        ),
    ),
    "general_descriptive": Plan(
        "general_descriptive",
        (
            ModelState(
                "CALCULATE_TECHNICALS",
                (
                    "get_stock_history",
                    "get_index_history",
                    "calculate_indicators",
                    "find_support_resistance",
                ),
                "sorulan fiyat, getiri veya teknik değeri al.",
                max_calls=2,
            ),
        ),
        not_applicable={"RUN_BACKTEST": _BACKTEST_NOTE},
    ),
    # A3 (2026-11-28): iki hisse karşılaştırması; tür general_descriptive kalır (tanımlayıcı
    # etiketler), plan router'ın `plan` alanıyla seçilir. Aynı gruptaysa group, değilse tickers
    # (sektör benchmark'ı XU100, araç kuralı).
    "relative_comparison": Plan(
        "general_descriptive",
        (
            ModelState(
                "RUN_SECTOR_RELATIVE_ANALYSIS",
                ("rank_sector_relative_strength",),
                "anılan hisselerin göreli gücünü karşılaştır.",
                entity_check=(("rank_sector_relative_strength", ("group", "tickers")),),
            ),
        ),
        not_applicable={"RUN_BACKTEST": _BACKTEST_NOTE},
    ),
    # B3 (2026-11-29): desteklenmeyen istekte en yakın desteklenen analiz (docs/harness.md "B3");
    # tanımlayıcı gate (aday etiket yok), cevaba deterministik not (`templates.nearest_note`).
    "nearest_fundamentals": Plan(
        "general_descriptive",
        (
            ModelState(
                "LOAD_FUNDAMENTALS",
                ("get_fundamental_metrics",),
                "hissenin mevcut temel metriklerini al.",
                entity_check=(("get_fundamental_metrics", ("ticker",)),),
            ),
        ),
        not_applicable={"RUN_BACKTEST": _BACKTEST_NOTE},
    ),
    "nearest_indicators": Plan(
        "general_descriptive",
        (
            ModelState(
                "CALCULATE_TECHNICALS",
                ("calculate_indicators",),
                "hissenin güncel hareketli ortalama durumunu al.",
                context_start=(("calculate_indicators", TECHNICAL_CONTEXT_DAYS),),
                entity_check=(("calculate_indicators", ("ticker",)),),
            ),
        ),
        not_applicable={"RUN_BACKTEST": _BACKTEST_NOTE},
    ),
    "nearest_macro": Plan(
        "general_descriptive",
        (
            ModelState(
                "LOAD_MACRO_CONTEXT",
                ("get_macro_context",),
                "yalnız makro bağlamı al (hisse ve kur ilişkisi yok).",
                entity_check=(("get_macro_context", ("ticker", "fx")),),
            ),
        ),
        not_applicable={"RUN_BACKTEST": _BACKTEST_NOTE},
    ),
    "out_of_scope": Plan(
        "out_of_scope",
        (),
        not_applicable={
            "RUN_BACKTEST": "uygulanmadı: kapsam dışı soru",
            "CHECK_DATA_QUALITY": "uygulanmadı: kapsam dışı soru",
        },
    ),
}


def trace(plan: Plan) -> list[dict]:
    """PDF §23 sırasıyla her durumun türü: model | harness | uygulanmadı (gerekçeli)."""
    model = {s.name: s for s in plan.states}
    out = []
    for name in PDF_STATES:
        if name in model:
            out.append({"state": name, "kind": "model", "tools": list(model[name].tools)})
        elif name in plan.not_applicable:
            out.append(
                {"state": name, "kind": "not_applicable", "reason": plan.not_applicable[name]}
            )
        elif name == "RUN_BACKTEST" and name in plan.satisfied():
            out.append({"state": name, "kind": "satisfied", "by": _satisfier(plan, name)})
        elif name == "PREVIEW_STRATEGIES" and not plan.preview_strategies:
            out.append({"state": name, "kind": "not_applicable", "reason": "strateji sorusu değil"})
        elif name == "LOAD_NEWS_AND_SPEECH_CONTEXT":
            out.append(
                {"state": name, "kind": "not_applicable", "reason": "kapsam dışı (§16, veri yok)"}
            )
        elif name in {
            "CALCULATE_TECHNICALS",
            "RUN_SECTOR_RELATIVE_ANALYSIS",
            "RUN_PATTERN_AND_REVERSAL_ANALYSIS",
            "LOAD_FUNDAMENTALS",
            "LOAD_MACRO_CONTEXT",
        }:
            out.append(
                {
                    "state": name,
                    "kind": "not_applicable",
                    "reason": f"soru türü {plan.question_type}",
                }
            )
        else:
            out.append({"state": name, "kind": "harness"})
    return out


def _satisfier(plan: Plan, name: str) -> str:
    return next(s.name for s in plan.states if name in s.satisfies)
