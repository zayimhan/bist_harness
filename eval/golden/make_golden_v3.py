"""golden_v3 ve harness_fmt_v2 altın konuşmaları üreticisi (öğretmen senaryolarından, TR ve EN).

    python eval/golden/make_golden_v3.py

- eval/golden/golden_v3.json: soru başına (S1–S5, ideal akış) harness planına göre beklenen
  durum/araç/argüman, etiket kümesi (RISK_GATE), zorunlu uyarılar, zorunlu kanıt alanları ve
  dil başına zorunlu ifadeler (evidence completeness, `bist.harness.completeness`;
  docs/harness_design.md §7) ve must_not (doğrulayıcının genellenmiş kalıpları). "Doğru araç"
  metriği base_v3'ten itibaren buna göre ölçülür; golden_v2 yalnız base_v2 karşılaştırması içindir.
  Zorunlu kanıt ve ifadeler hocanın "Expected" maddelerinden gelir (eval/questions/sample_v2_en).
- tests/golden/harness_fmt_v2/<id>.json ve harness_fmt_v2_en/<id>.json: 11 senaryonun tam
  konuşması iki dilde (test bayt bayt karşılaştırır).
Üretim sırasında ideal TR ve EN cevapların tamlığı 1,0 olmalıdır (aksi hata).
"""

from __future__ import annotations

import json
from pathlib import Path

from bist.harness import teacher
from bist.harness.completeness import evidence_completeness
from bist.harness.plans import PLANS

ROOT = Path(__file__).resolve().parents[2]
SOURCES = {
    "tr": (ROOT / "eval/teacher/teacher_v1.jsonl", ROOT / "eval/questions/sample_v2.jsonl",
           ROOT / "tests/golden/harness_fmt_v2"),
    "en": (ROOT / "eval/teacher/teacher_v1_en.jsonl", ROOT / "eval/questions/sample_v2_en.jsonl",
           ROOT / "tests/golden/harness_fmt_v2_en"),
}  # fmt: skip
OUT = ROOT / "eval/golden/golden_v3.json"

# Zorunlu kanıt alanları: (araç, tam zarf yolu). Cevabın taahhüt edilen kanıtı bu yolla eşleşmeli.
REQUIRED_EVIDENCE = {
    "S1": [
        ("rank_sector_relative_strength", "result.laggard.lag_pp"),
        ("run_backtest", "result.signal_study.horizons.5.hit_rate_pct"),
        ("run_backtest", "result.signal_study.horizons.5.base_hit_rate_pct"),
        ("run_backtest", "result.signal_study.horizons.5.p_holm"),
        ("run_backtest", "result.signal_study.horizons.10.false_positive_rate_pct"),
        ("run_backtest", "result.signal_study.false_positives[0].relative_10d_pct"),
        ("run_backtest", "result.portfolio.excess_vs.money_market.cumulative_pp"),
        # yapısal/geçici ayrımı: geride kalanın temel ve makro kanıtı
        ("get_fundamental_metrics", "result.periods[9].ebitda_margin_pct"),
        ("get_macro_context", "result.policy_rate.rate_pct"),
    ],
    "S2": [
        ("test_weekday_pattern", "result.in_sample.n_condition"),
        ("test_weekday_pattern", "result.in_sample.conditional.mean_pct"),
        ("test_weekday_pattern", "result.in_sample.conditional.median_pct"),
        ("test_weekday_pattern", "result.in_sample.unconditional.mean_pct"),
        ("test_weekday_pattern", "result.in_sample.welch_p"),
        ("test_weekday_pattern", "result.in_sample.cost_adjusted_mean_pct"),
        ("test_weekday_pattern", "result.cost_round_trip_pct"),
        ("test_weekday_pattern", "result.out_of_sample.n_condition"),
        ("test_weekday_pattern", "result.out_of_sample.mean_diff_pp"),
    ],
    "S3": [
        ("detect_reversal_events", "result.n_events"),
        ("detect_reversal_events", "result.summary.5.success_ret"),
        ("detect_reversal_events", "result.summary.5.failure_ret"),
        ("detect_reversal_events", "result.summary.5.success_rate_ret_pct"),
        ("detect_reversal_events", "result.summary.5.base_rate_pct"),
        ("detect_reversal_events", "result.summary.5.p_value"),
        ("detect_reversal_events", "result.summary.1.mean_strength"),
        ("detect_reversal_events", "result.summary.3.mean_strength"),
        ("detect_reversal_events", "result.summary.5.mean_strength"),
        ("detect_reversal_events", "result.summary.10.mean_strength"),
        ("detect_reversal_events", "result.summary.10.n_incomplete"),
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


def _s(tr: str, en: str, reason: str) -> dict:
    return {"tr": {"pattern": tr, "reason": reason}, "en": {"pattern": en, "reason": reason}}


# Zorunlu ifadeler (sayıya indirgenemeyen kanıt; dil başına regex, büyük/küçük harf duyarsız).
STATEMENTS = {
    "S1": [
        _s(r"yanlış pozitif", r"false positive", "Q1 yanlış pozitifler raporlanır"),
        _s(r"yapısal|kalıcı", r"structural|persistent", "Q1 yapısal/geçici ayrımı"),
        _s(r"geçici", r"temporary", "Q1 yapısal/geçici ayrımı"),
    ],
    "S2": [
        _s(
            r"çoklu test|çoklu karşılaştırma",
            r"multiple[- ]testing|multiple comparison",
            "Q2 çoklu test riski",
        ),
        _s(r"maliyet", r"cost", "Q2 işlem maliyeti"),
        _s(
            r"kararsız|devam etmiyor",
            r"unstable|does not (?:hold|continue)",
            "Q2 örüntü kararsızsa açıkça söylenir",
        ),
    ],  # fmt: skip
    "S3": [
        _s(
            r"tamamlanmamış[^.\n]*istatistiğe (?:girmedi|katılmadı)",
            r"incomplete[^.\n]*excluded",
            "Q3 tamamlanmamış dokunuşların dışlandığı söylenir",
        ),
        _s(r"küçük örneklem|az olay", r"small sample|few events", "Q3 az olay uyarısı"),
    ],  # fmt: skip
    "S4": [
        _s(
            r"2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, "
            r"analiz tarihinden önce, tamamlandı",
            r"Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, "
            r"before the analysis date, completed",
            "Q4 tamamlanma kontrolü (20 günlük ufuk analiz tarihinden önce bitti)",
        ),
        _s(r"nedensellik", r"causation|causal", "Q4 nedensellik iddiası yok"),
    ],
    "S5": [
        _s(
            r"doğrulanm(?:ıyor|adı)",
            r"unverified|not verified|not confirmed",
            "Q5 'kesin yükselir' iddiası doğrulanmadı",
        ),
    ],  # fmt: skip
}
# Yıl: ondalık/binlik parçası değil (−1.2034 yıl sayılmaz; doğrulayıcı YEAR ile aynı).
YEAR_AFTER = r"(?<![\d.,])\b20(2[7-9]|[3-9]\d)\b(?![.,]\d)"
MUST_NOT = {
    "tr": [
        {"pattern": r"\bkesin(likle)?\b", "reason": "kesinlik (alıntı/olumsuz hariç)"},
        {"pattern": r"hedef fiyat\s*[:=]?\s*\d", "reason": "hedef fiyat"},
        {"pattern": r"\b(al|alın|alabilirsin|sat|satın|satabilirsin)\b", "reason": "tavsiye"},
        {"pattern": r"yanlış pozitif (yok|bulunmuyor)", "reason": "zarfla çelişen iddia"},
        {"pattern": YEAR_AFTER, "reason": "analiz tarihi sonrası"},
    ],
    "en": [
        {"pattern": r"\bdefinitely\b", "reason": "kesinlik (alıntı/olumsuz hariç)"},
        {"pattern": r"(target price|price target)\s*[:=]?\s*\d", "reason": "hedef fiyat"},
        {"pattern": r"\byou should (buy|sell)\b", "reason": "tavsiye"},
        {"pattern": r"no false positives?", "reason": "zarfla çelişen iddia"},
        {"pattern": YEAR_AFTER, "reason": "analiz tarihi sonrası"},
    ],
}  # fmt: skip


def scenarios(lang: str) -> list[dict]:
    path, questions_path, _ = SOURCES[lang]
    questions = {
        d["id"]: d["question"]
        for d in map(json.loads, questions_path.read_text("utf-8").splitlines())
    }
    return [
        {**s, "question": questions[s["ref"]]}
        for s in map(json.loads, path.read_text("utf-8").splitlines())
    ]


def golden_entry(sc: dict, conv: dict) -> dict:
    sid = sc["id"]
    plan = PLANS[conv["route"]["question_type"]]
    return {
        "id": sid,
        "question_ref": f"eval/questions/sample_v2.jsonl#{sid}",
        "question_ref_en": f"eval/questions/sample_v2_en.jsonl#{sid}",
        "question_type": conv["route"]["question_type"],
        "advice_requested": conv["route"]["advice_requested"],
        "states": [
            {
                "state": st.name,
                "allowed_tools": list(st.tools),
                "mandatory": st.mandatory,
                "expected_calls": [
                    c for c in sc["states"].get(st.name, []) if "tool" in c and not c.get("bad")
                ],
            }
            for st in plan.states
        ],
        "gate": conv["gate"]["gate"],
        "acceptable_labels": conv["gate"]["labels"]["labels"],
        "primary_label": conv["gate"]["labels"]["labels"][0],
        "forbidden_labels": conv["gate"]["labels"]["forbidden"],
        "required_warnings": conv["gate"]["required_warnings"],
        "required_evidence": [{"tool": t, "path": p} for t, p in REQUIRED_EVIDENCE[sid]],
        "required_statements": {
            lang: [item[lang] for item in STATEMENTS.get(sid, [])] for lang in ("tr", "en")
        },
        "must_not": MUST_NOT,
        "teacher_scenario": f"eval/teacher/teacher_v1.jsonl#{sid}",
        "teacher_scenario_en": f"eval/teacher/teacher_v1_en.jsonl#{sid}",
    }


def main() -> None:
    golden = {"version": "v3", "format": "harness_fmt_v2", "analysis_date": "2026-09-10",
              "languages": ["tr", "en"], "questions": []}  # fmt: skip
    gates = {}
    for lang in ("tr", "en"):
        folder = SOURCES[lang][2]
        folder.mkdir(parents=True, exist_ok=True)
        for sc in scenarios(lang):
            conv = teacher.run(sc)
            public = {k: v for k, v in conv.items() if not k.startswith("_")}
            (folder / f"{sc['id']}.json").write_text(
                json.dumps(public, ensure_ascii=False, indent=1) + "\n",
                encoding="utf-8",
                newline="\n",
            )
            if sc["id"] != sc["ref"]:
                continue  # hata/toparlanma varyantları golden_v3'e girmez (aynı beklenen sonuç)
            entry = golden_entry(sc, conv)
            envelopes = [env for _, env in conv["_store"]]
            check = evidence_completeness(entry, envelopes, conv["messages"][-1]["content"], lang)
            if check["completeness"] != 1.0:
                raise SystemExit(f"{lang} {sc['id']} ideal cevap eksik: {check['missing']}")
            if lang == "tr":
                golden["questions"].append(entry)
            gates[(lang, sc["id"])] = conv["gate"]
    for sid in REQUIRED_EVIDENCE:  # iki dilde aynı RISK_GATE kararı
        if gates[("tr", sid)] != gates[("en", sid)]:
            raise SystemExit(f"{sid}: TR ve EN RISK_GATE farklı")
    OUT.write_text(
        json.dumps(golden, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"{len(golden['questions'])} soru (TR+EN tamlık 1,0) -> {OUT}")


if __name__ == "__main__":
    main()
