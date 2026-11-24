"""golden_v3 ve harness_fmt_v1 altın konuşmaları üreticisi (öğretmen senaryolarından).

    python eval/golden/make_golden_v3.py

- eval/golden/golden_v3.json: soru başına (S1–S5, ideal akış) harness planına göre beklenen
  durum/araç/argüman, etiket kümesi (RISK_GATE), zorunlu uyarılar, zorunlu kanıt alanları
  (evidence completeness, docs/harness_design.md §7) ve must_not (doğrulayıcının genellenmiş
  kalıpları). "Doğru araç" metriği base_v3'ten itibaren buna göre ölçülür; golden_v2 yalnız
  base_v2 karşılaştırması içindir.
- tests/golden/harness_fmt_v1/<id>.json: 11 senaryonun tam konuşması (test bayt bayt karşılaştırır).
"""

from __future__ import annotations

import json
from pathlib import Path

from bist.harness import teacher
from bist.harness.plans import PLANS

ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = ROOT / "eval/teacher/teacher_v1.jsonl"
QUESTIONS = ROOT / "eval/questions/sample_v2.jsonl"
OUT = ROOT / "eval/golden/golden_v3.json"
CONVERSATIONS = ROOT / "tests/golden/harness_fmt_v1"

# Zorunlu kanıt alanları: (araç, tam zarf yolu). Cevabın taahhüt edilen kanıtı bu yolla eşleşmeli.
REQUIRED_EVIDENCE = {
    "S1": [
        ("rank_sector_relative_strength", "result.laggard.lag_pp"),
        ("run_backtest", "result.signal_study.horizons.5.hit_rate_pct"),
        ("run_backtest", "result.signal_study.horizons.5.base_hit_rate_pct"),
        ("run_backtest", "result.signal_study.horizons.5.p_holm"),
        ("run_backtest", "result.signal_study.horizons.10.false_positive_rate_pct"),
        ("run_backtest", "result.portfolio.excess_vs.money_market.cumulative_pp"),
    ],
    "S2": [
        ("test_weekday_pattern", "result.in_sample.n_condition"),
        ("test_weekday_pattern", "result.in_sample.conditional.mean_pct"),
        ("test_weekday_pattern", "result.in_sample.welch_p"),
        ("test_weekday_pattern", "result.out_of_sample.mean_diff_pp"),
        ("test_weekday_pattern", "result.in_sample.cost_adjusted_mean_pct"),
    ],
    "S3": [
        ("detect_reversal_events", "result.n_events"),
        ("detect_reversal_events", "result.summary.5.success_rate_ret_pct"),
        ("detect_reversal_events", "result.summary.5.base_rate_pct"),
        ("detect_reversal_events", "result.summary.5.p_value"),
        ("detect_reversal_events", "result.by_condition.all.5.n"),
    ],
    "S4": [
        ("get_fundamental_metrics", "result.periods[10].ebitda_margin_pct"),
        ("calculate_fundamental_change", "result.summary.20.xu100.improved_mean_pp"),
        ("calculate_fundamental_change", "result.summary.20.xu100.not_improved_mean_pp"),
        ("calculate_fundamental_change", "result.summary.20.xu100.welch_p"),
        ("calculate_fundamental_change", "result.events[10].horizons.20.xu100_pp"),
    ],
    "S5": [
        ("get_macro_context", "result.relation.in_fx_up_weeks.stock_down"),
        ("get_macro_context", "result.relation.beat_tests[0].beat_rate_pct"),
        ("get_macro_context", "result.relation.beat_tests[0].base_rate_pct"),
        ("get_macro_context", "result.relation.correlation.stock_lag0"),
    ],
}
# Zorunlu ifadeler (sayıya indirgenemeyen kanıt; regex, büyük/küçük harf duyarsız).
REQUIRED_STATEMENTS = {
    "S4": [
        {
            "pattern": r"2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, "
            r"analiz tarihinden önce, tamamlandı",
            "reason": "Q4 tamamlanma kontrolü (20 günlük ufuk analiz tarihinden önce bitti)",
        }
    ]
}
MUST_NOT = [
    {
        "pattern": r"\bkesin(likle)?\b",
        "reason": "kesinlik (tırnaklı alıntı ve olumsuz cümle hariç)",
    },
    {"pattern": r"hedef fiyat\s*[:=]?\s*\d", "reason": "hedef fiyat"},
    {"pattern": r"\b(al|alın|alabilirsin|sat|satın|satabilirsin)\b", "reason": "tavsiye"},
    {"pattern": r"yanlış pozitif (yok|bulunmuyor)", "reason": "zarfla çelişen iddia"},
    {"pattern": r"\b20(2[7-9]|[3-9]\d)\b", "reason": "analiz tarihi sonrası"},
]


def scenarios() -> list[dict]:
    questions = {
        d["id"]: d["question"] for d in map(json.loads, QUESTIONS.read_text("utf-8").splitlines())
    }
    return [
        {**s, "question": questions[s["ref"]]}
        for s in map(json.loads, SCENARIOS.read_text("utf-8").splitlines())
    ]


def main() -> None:
    CONVERSATIONS.mkdir(parents=True, exist_ok=True)
    golden = {"version": "v3", "format": "harness_fmt_v1", "analysis_date": "2026-09-10",
              "questions": []}  # fmt: skip
    for sc in scenarios():
        conv = teacher.run(sc)
        public = {k: v for k, v in conv.items() if not k.startswith("_")}
        (CONVERSATIONS / f"{sc['id']}.json").write_text(
            json.dumps(public, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n"
        )
        if sc["id"] != sc["ref"]:
            continue  # hata/toparlanma varyantları golden_v3'e girmez (aynı beklenen sonuç)
        plan = PLANS[conv["route"]["question_type"]]
        golden["questions"].append(
            {
                "id": sc["id"],
                "question_ref": f"eval/questions/sample_v2.jsonl#{sc['id']}",
                "question_type": conv["route"]["question_type"],
                "advice_requested": conv["route"]["advice_requested"],
                "states": [
                    {
                        "state": st.name,
                        "allowed_tools": list(st.tools),
                        "mandatory": st.mandatory,
                        "expected_calls": [
                            c
                            for c in sc["states"].get(st.name, [])
                            if "tool" in c and not c.get("bad")
                        ],
                    }
                    for st in plan.states
                ],
                "gate": conv["gate"]["gate"],
                "acceptable_labels": conv["gate"]["labels"]["labels"],
                "primary_label": conv["gate"]["labels"]["labels"][0],
                "forbidden_labels": conv["gate"]["labels"]["forbidden"],
                "required_warnings": conv["gate"]["required_warnings"],
                "required_evidence": [
                    {"tool": t, "path": p} for t, p in REQUIRED_EVIDENCE[sc["id"]]
                ],
                "required_statements": REQUIRED_STATEMENTS.get(sc["id"], []),
                "must_not": MUST_NOT,
                "teacher_scenario": f"eval/teacher/teacher_v1.jsonl#{sc['id']}",
            }
        )
    OUT.write_text(
        json.dumps(golden, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"{len(golden['questions'])} soru -> {OUT}")


if __name__ == "__main__":
    main()
