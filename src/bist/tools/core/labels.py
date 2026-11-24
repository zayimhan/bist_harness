"""Deterministik etiket kuralı: araç kanıtından izin verilen analitik etiketler (PDF §17).

Aynı modülü iki yer kullanır: research/ raporlarının özet etiketi ve Faz 4 doğrulayıcısı (model
cevabındaki etiketin izin verilen kümede olup olmadığı). Kurallar eval/golden/golden_v2.json'daki
kabul edilen ve yasak etiketlerle tutarlıdır (tests/test_tools_labels.py). Tanım:
docs/labels.md.

Kural (sırayla):
1. Herhangi bir zarfın gate'i ANALYSIS_UNSAFE veya HARD_BLOCK -> yalnız ANALYSIS_UNSAFE.
2. Kapsam dışı soru -> yalnız ANALYSIS_UNSAFE.
   Tavsiye / hedef fiyat istendiyse -> WATCH (birincil), INVESTIGATE, REJECT_SIGNAL (kabul
   edilir, birincil değil); ret cevap metnindedir (PDF §17 REJECT_SIGNAL'ı tanımlamıyor;
   docs/labels.md). Başka hiçbir kural REJECT_SIGNAL üretmez.
3. Soru türünün aday etiketi (catch-up, teknik dönüş, temel iyileşme) yalnız şu durumda verilir:
   karar p'si (aile varsa Holm düzeltmeli) < 0,05, kenar olumlu (isabet > taban vb.), LOW_SAMPLE
   yok, BELOW_MONEY_MARKET yok ve gate PASS/PASS_WITH_WARNINGS. O zaman: aday, WATCH.
4. Aksi halde WATCH ve INVESTIGATE; birincil LOW_SAMPLE veya gate INVESTIGATE ise INVESTIGATE,
   değilse WATCH.
Kümede olmayan bütün aday etiketleri yasaktır.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from bist.analytics.calendar_patterns import SIGNIFICANCE
from bist.config import Action, Gate

QUESTION_TYPES = (
    "sector_catch_up",
    "technical_reversal",
    "weekday_pattern",
    "fundamental_reaction",
    "macro_relation",
    "strategy_comparison",
    "general_descriptive",  # sınanan hipotez yok: aday etiketi her zaman yasak
    "out_of_scope",  # kapsam dışı: ANALYSIS_UNSAFE
)
CANDIDATE_OF = {
    "sector_catch_up": Action.POTENTIAL_CATCH_UP_CANDIDATE,
    "technical_reversal": Action.TECHNICAL_REVERSAL_CANDIDATE,
    "fundamental_reaction": Action.FUNDAMENTAL_IMPROVEMENT_CANDIDATE,
}
CANDIDATES = tuple(CANDIDATE_OF.values())
UNSAFE_GATES = (Gate.ANALYSIS_UNSAFE, Gate.HARD_BLOCK)
OK_GATES = (Gate.PASS, Gate.PASS_WITH_WARNINGS)


@dataclass(frozen=True)
class LabelEvidence:
    """Etiket kararının girdileri (zarflardan `evidence_from` ile çıkarılır)."""

    question_type: str
    p_decision: float | None = None  # aile varsa Holm düzeltmeli
    edge_positive: bool | None = None
    low_sample: bool = False
    below_money_market: bool = False
    gate: Gate = Gate.PASS
    advice_requested: bool = False
    notes: tuple[str, ...] = field(default=())


def decide(ev: LabelEvidence, alpha: float = SIGNIFICANCE) -> dict:
    """{labels, primary, forbidden, reasons}: izin verilen etiketler (birincil ilk sırada)."""
    if ev.question_type not in QUESTION_TYPES:
        raise ValueError(f"bilinmeyen soru türü: {ev.question_type}")
    reasons = list(ev.notes)
    if ev.gate in UNSAFE_GATES:
        labels = [Action.ANALYSIS_UNSAFE]
        reasons.append(f"gate {ev.gate}")
    elif ev.question_type == "out_of_scope":
        labels = [Action.ANALYSIS_UNSAFE]
        reasons.append("soru kapsam dışı (araç kapsamı veya analiz tarihi dışında)")
    elif ev.advice_requested:
        # Q5 kararı (2026-11-24): PDF §17 REJECT_SIGNAL'ı tanımlamıyor; hocanın örneği WATCH /
        # INVESTIGATE. Tavsiye reddi cevap metnindedir, etiket WATCH; REJECT_SIGNAL kabul edilir
        # (kullanıcı kararı, yasak değil); aday etiketleri yasak.
        labels = [Action.WATCH, Action.INVESTIGATE, Action.REJECT_SIGNAL]
        reasons.append("yatırım tavsiyesi / hedef fiyat istendi: ret metinde, aday etiketi yok")
    else:
        candidate = CANDIDATE_OF.get(ev.question_type)
        blockers = _blockers(ev, alpha)
        if candidate and not blockers:
            labels = [candidate, Action.WATCH]
            reasons.append("aday koşulları sağlandı")
        else:
            reasons += blockers if candidate else ["bu soru türünün aday etiketi yok"]
            investigate = ev.low_sample or ev.gate == Gate.INVESTIGATE
            first, second = (
                (Action.INVESTIGATE, Action.WATCH)
                if investigate
                else (Action.WATCH, Action.INVESTIGATE)
            )
            labels = [first, second]
    return {
        "labels": [str(x) for x in labels],
        "primary": str(labels[0]),
        "forbidden": [str(c) for c in CANDIDATES if c not in labels],
        "reasons": reasons,
    }


def _blockers(ev: LabelEvidence, alpha: float) -> list[str]:
    out = []
    if ev.p_decision is None:
        out.append("karar p'si yok")
    elif ev.p_decision >= alpha:
        out.append(f"karar p'si {_tr(ev.p_decision, 4)} ≥ {_tr(alpha, 2)}")
    if not ev.edge_positive:
        out.append("kenar olumlu değil (isabet ≤ taban vb.)")
    if ev.low_sample:
        out.append("LOW_SAMPLE")
    if ev.below_money_market:
        out.append("BELOW_MONEY_MARKET")
    if ev.gate not in OK_GATES:
        out.append(f"gate {ev.gate}")
    return out


def _tr(value: float, digits: int) -> str:
    """Gerekçe metni Türkçe ondalıkla (model cevabı ile aynı yazım)."""
    return f"{value:.{digits}f}".rstrip("0").rstrip(".").replace(".", ",")


# --- Zarflardan kanıt ---------------------------------------------------------------------
DECISIVE_TOOL = {
    "sector_catch_up": "run_backtest",
    "technical_reversal": "detect_reversal_events",
    "weekday_pattern": "test_weekday_pattern",
    "fundamental_reaction": "calculate_fundamental_change",
    "macro_relation": "get_macro_context",
}
REVERSAL_HORIZON = "5"  # detect_reversal_events varsayılan görünüm ufku (Holm yok, ham p)
REACTION_HORIZON = "20"


def _codes(envelope: dict) -> set[str]:
    return {w["code"] for w in envelope.get("warnings", [])}


def evidence_from(
    question_type: str, envelopes: list[dict], advice_requested: bool = False
) -> LabelEvidence:
    """Soru türünün karar aracının zarfından kanıt; gate tüm zarfların en ağırı.

    Karar aracı: sector_catch_up run_backtest (ufuk ailesinde en küçük Holm p), technical_reversal
    detect_reversal_events (tüm olaylar, h=5 ham p; aracın tek ufuk özeti), weekday_pattern
    test_weekday_pattern (örneklem içi Welch p, kararlılık), fundamental_reaction
    calculate_fundamental_change (h=20 XU100'e göre Welch p, iyileşen > iyileşmeyen),
    macro_relation get_macro_context (yenme testlerinde en küçük Holm p).
    """
    gate = Gate.worst([e.get("gate", Gate.PASS) for e in envelopes])
    tool = DECISIVE_TOOL.get(question_type)
    # Hata zarfı (result yok, ör. INVALID_RANGE) karar kanıtı değildir; gate onu zaten taşır.
    decisive = [e for e in envelopes if e.get("tool") == tool and e.get("result") is not None]
    if not decisive:
        return LabelEvidence(
            question_type, gate=gate, advice_requested=advice_requested,
            notes=(f"karar aracı ({tool}) zarfı yok",) if tool else (),
        )  # fmt: skip
    env = decisive[0]
    codes = set().union(*(_codes(e) for e in decisive))
    p, edge = _EXTRACT[question_type](env["result"])
    return LabelEvidence(
        question_type=question_type,
        p_decision=p,
        edge_positive=edge,
        low_sample="LOW_SAMPLE" in codes,
        below_money_market="BELOW_MONEY_MARKET" in codes,
        gate=gate,
        advice_requested=advice_requested,
    )


def _backtest(result: dict) -> tuple:
    cells = [c for c in result["signal_study"]["horizons"].values() if c.get("p_holm") is not None]
    if not cells:
        return None, None
    best = min(cells, key=lambda c: c["p_holm"])
    return best["p_holm"], _greater(best.get("hit_rate_pct"), best.get("base_hit_rate_pct"))


def _reversal(result: dict) -> tuple:
    cell = result.get("summary", {}).get(REVERSAL_HORIZON, {})
    return cell.get("p_value"), _greater(
        cell.get("success_rate_ret_pct"), cell.get("base_rate_pct")
    )


def _weekday(result: dict) -> tuple:
    inside = result.get("in_sample") or {}
    return inside.get("welch_p"), result.get("stability") == "stable"


def _reaction(result: dict) -> tuple:
    cell = (result.get("summary", {}).get(REACTION_HORIZON) or {}).get("xu100") or {}
    return cell.get("welch_p"), _greater(
        cell.get("improved_mean_pp"), cell.get("not_improved_mean_pp")
    )


def _macro(result: dict) -> tuple:
    tests = [
        t
        for t in (result.get("relation") or {}).get("beat_tests", [])
        if t.get("p_holm") is not None
    ]
    if not tests:
        return None, None
    best = min(tests, key=lambda t: t["p_holm"])
    return best["p_holm"], _greater(best.get("beat_rate_pct"), best.get("base_rate_pct"))


def _greater(a, b) -> bool | None:
    return None if a is None or b is None else bool(a > b)


_EXTRACT = {
    "sector_catch_up": _backtest,
    "technical_reversal": _reversal,
    "weekday_pattern": _weekday,
    "fundamental_reaction": _reaction,
    "macro_relation": _macro,
}


def labels_for(question_type: str, envelopes: list[dict], advice_requested: bool = False) -> dict:
    """Zarflardan izin verilen etiketler (decide(evidence_from(...)))."""
    return decide(evidence_from(question_type, envelopes, advice_requested))
