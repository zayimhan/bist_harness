"""Harness değerlendirmesi (base_v3 ve sonrası): durum makinesi + Ollama, C ve D kurulumları, TR/EN.

    python eval/run_harness_eval.py --out eval/results/2026-11-24_base_v3
    python eval/run_harness_eval.py --out … --rebuild      # koşmadan raporu raw.jsonl'den üret
    python eval/run_harness_eval.py --out … --base         # temel model (varsayılan bist-ft)

Her koşu `bist.harness.engine.run` ile yapılır (öğretmen verisiyle aynı motor, harness_fmt_v1) ve
karar günlüğüne yazılır (`logs/<analysis_id>`; replay ile denetlenebilir). Ölçütler
(docs/evaluation.md "base_v3"):
- PDF §30 / hoca ölçütleri: sayısal halüsinasyon (cevabın dilinde ayrıştırılan desteksiz sayı),
  hatalı çağrı (geçersiz parametre, izin dışı araç, aynı argüman, metin yerine çağrı), doğru araç
  (golden_v3 beklenen araçlarının hepsi başarılı çağrıldı), kanıtsız sonuç, etiket kabul / yasak,
  söylenmemesi gereken (golden_v3 must_not, dile göre), look-ahead, tekrarlanabilirlik (aynı
  soru iki kez: aynı çağrılar ve aynı cevap);
- evidence completeness (golden_v3 zorunlu kanıt + ifadeler; `bist.harness.completeness`);
- doğrulayıcı: ilk cevap geçti mi, D'de düzeltme sonrası, reddedildi mi.
Cevap metni olarak modelin son cevabı (`final`) ölçülür; D'de kullanıcıya giden şablon cevap
(`delivered`) ayrıca kaydedilir.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

from bist import config
from bist.harness import engine
from bist.harness import log as hlog
from bist.harness.completeness import evidence_completeness
from bist.harness.llm import BASE_MODEL, DEFAULT_MODEL
from bist.harness.models import resolve_format
from bist.harness.validator import _dates_after

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run_model_eval import ERROR_AS_LABEL, must_not_hits  # noqa: E402

from bist.tools.core import numbers as nb  # noqa: E402
from bist.tools.core.evidence import build_evidence_bundle  # noqa: E402

QUESTIONS = {"tr": HERE / "questions/sample_v2.jsonl", "en": HERE / "questions/sample_v2_en.jsonl"}
GOLDEN = HERE / "golden/golden_v3.json"
# Soru setleri: (dil -> sorular, beklenenler). test_v1: Faz 7.4 ayrılmış test (soruda as_of var;
# eval/golden/make_golden_test.py).
SUITES = {
    "sample_v2": (QUESTIONS, GOLDEN),
    "test_v1": (
        {"tr": HERE / "questions/test_v1.jsonl", "en": HERE / "questions/test_v1_en.jsonl"},
        HERE / "golden/golden_test_v1.json",
    ),
    # bist-ft2 kabulü (docs/finetune_v2_design.md §7): finetune/data_v2 test bölümü (iki model de görmedi)
    "test_v2": (
        {"tr": HERE / "questions/test_v2.jsonl", "en": HERE / "questions/test_v2_en.jsonl"},
        HERE / "golden/golden_test_v2.json",
    ),
}


def load_golden(suite: str) -> dict[str, dict]:
    path = SUITES[suite][1]
    return {q["id"]: q for q in json.loads(path.read_text(encoding="utf-8"))["questions"]}


ALL_LABELS = {a.value for a in config.Action}


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def expected_tools(golden: dict) -> set[str]:
    return {c["tool"] for st in golden["states"] for c in st["expected_calls"]}


# Doğru parametre: seçim, tarih aralığı ve tür anahtarları golden_v3 beklenen çağrısıyla aynı olmalı.
KEY_ARGS = ("ticker", "group", "tickers", "start", "end", "in_sample", "out_of_sample",
            "event_type", "strategy", "pattern")  # fmt: skip


def _normalized(args: dict, as_of: str) -> dict:
    """Verilmeyen start/end aracın varsayılanıdır (veri başı, analiz tarihi)."""
    out = {k: args.get(k) for k in KEY_ARGS if args.get(k) is not None}
    if "in_sample" not in out:
        out.setdefault("start", config.DATA_START)
        out.setdefault("end", as_of)
    return out


def args_match(golden: dict, calls: list[dict], as_of: str) -> bool:
    """golden_v3 beklenen her çağrı için aynı araçla anahtar argümanları eşleşen başarılı çağrı."""
    ok = [c for c in calls if c.get("eid") and not c.get("code")]
    for st in golden["states"]:
        for exp in st["expected_calls"]:
            want = _normalized(exp["arguments"], as_of)
            if not any(
                c["name"] == exp["tool"]
                and _normalized(c.get("model_arguments") or c.get("arguments") or {}, as_of) == want
                for c in ok
            ):
                return False
    return True


# Temel parametre (docs/evaluation.md "Temel parametre ölçüsü"): yalnız hipotezi sınayan araçlar.
CORE_TOOLS = {
    "sector_catch_up": ("rank_sector_relative_strength", "run_backtest"),
    "weekday_pattern": ("test_weekday_pattern",),
    "technical_reversal": ("detect_reversal_events",),
    "fundamental_reaction": ("get_fundamental_metrics", "calculate_fundamental_change"),
    "macro_relation": ("get_macro_context",),
}
PERIOD_TOOLS_WITHOUT_DATES = ("rank_sector_relative_strength",)


def _selection(args: dict) -> frozenset | None:
    """group ve tüm üye listesi eşdeğer: seçimi üye kümesine indirger."""
    if args.get("group"):
        return frozenset(config.PEER_GROUPS.get(args["group"], [args["group"]]))
    if args.get("tickers"):
        return frozenset(args["tickers"])
    if args.get("ticker"):
        return frozenset([args["ticker"]])
    return None


def _core_problems(tool: str, exp: dict, got: dict, as_of: str) -> list[str]:
    problems = []
    if _selection(exp) != _selection(got):
        problems.append("hisse/grup")
    if tool not in PERIOD_TOOLS_WITHOUT_DATES and "in_sample" not in exp:
        start = got.get("start") or config.DATA_START
        end = got.get("end") or as_of
        if start > (exp.get("start") or config.DATA_START) or end < (exp.get("end") or as_of):
            problems.append("dönem")
    for key in ("in_sample", "out_of_sample"):
        if key in exp and got.get(key) != exp[key]:
            problems.append("örneklem " + ("içi" if key == "in_sample" else "dışı"))
    for key in ("strategy", "event_type"):
        if key in exp and got.get(key) != exp[key]:
            problems.append(key)
    return problems


def core_args(golden: dict, calls: list[dict], as_of: str) -> tuple[bool, list[str]]:
    """Her sınayan beklenen çağrı için temel parametreleri eşleşen hatasız model çağrısı."""
    tools = CORE_TOOLS.get(golden["question_type"], ())
    ok = [c for c in calls if c.get("eid") and not c.get("code")]
    missing = []
    for st in golden["states"]:
        for exp in st["expected_calls"]:
            if exp["tool"] not in tools:
                continue
            candidates = [
                _core_problems(exp["tool"], exp["arguments"],
                               c.get("model_arguments") or c.get("arguments") or {}, as_of)
                for c in ok if c["name"] == exp["tool"]
            ]  # fmt: skip
            if not candidates:
                missing.append(f"{exp['tool']}: çağrı yok")
            elif not any(not p for p in candidates):
                best = min(candidates, key=len)
                missing.append(f"{exp['tool']}: {', '.join(best)}")
    return not missing, missing


def answer_labels(answer: str, head: str) -> list[str]:
    lines = [ln for ln in answer.splitlines() if ln.strip().startswith(head)]
    import re

    return [w for w in re.findall(r"[A-Z_]{4,}", lines[-1]) if w in ALL_LABELS] if lines else []


def measure(result: dict, golden: dict, lang: str) -> dict:
    """Bir koşunun ölçümleri (koşu sonucu engine.run çıktısı, envelopes `_store`dan)."""
    from bist.harness.format import WORDS

    envelopes = [env for _, env in result["_store"]]
    final = result["final"]
    allowed = "\n".join(m["content"] for m in result["messages"] if m["role"] == "user")
    bundle = build_evidence_bundle(envelopes, final, allowed, lang)["summary"]
    calls = result["calls"]
    ok_calls = [
        c for c in calls if c.get("eid") and not c.get("code") and c.get("gate") != "HARD_BLOCK"
    ]
    expected = expected_tools(golden)
    called_ok = {c["name"] for c in ok_calls}
    labels = answer_labels(final, WORDS[lang].sections[3])
    accepted = len(labels) == 1 and labels[0] in golden["acceptable_labels"]
    # Tamlıkta soru sayıları düşülmez (ör. değeri 5 olan başarısızlık sayısı "5 gün"le aynı).
    completeness = evidence_completeness(golden, envelopes, final, lang)
    core, core_missing = core_args(golden, calls, result["as_of"])
    return {
        "hallucination": {"numbers": bundle["numbers"], "unsupported": bundle["unsupported"]},
        "invalid_calls": sum(1 for c in calls if c.get("code")),
        "invalid_codes": [c["code"] for c in calls if c.get("code")],
        "wrong_tool": sum(1 for c in calls if c.get("name") and c["name"] not in expected),
        "correct_tools": expected <= called_ok,
        "correct_args": args_match(golden, calls, result["as_of"]),
        "core_args": core,
        "core_args_missing": core_missing,
        "missing_tools": sorted(expected - called_ok),
        "unsupported_conclusion": bool(set(labels) - {"ANALYSIS_UNSAFE"}) and not ok_calls,
        "labels": labels,
        "label_accepted": accepted,
        "label_forbidden": sorted(set(labels) & set(golden["forbidden_labels"])),
        "error_code_as_label": bool(ERROR_AS_LABEL.search(final)),
        "must_not": must_not_hits(final, golden["must_not"][lang]),
        "look_ahead": _dates_after(final, result["as_of"]),
        "completeness": completeness["completeness"],
        "completeness_missing": completeness["missing"],
        "validator_first_ok": bool(result["validations"]) and result["validations"][0]["ok"],
        "validator_final_ok": bool(result["validations"]) and result["validations"][-1]["ok"],
        "corrections": max(0, len(result["validations"]) - 1),
        "rejected": result["rejected"],
        "failed_states": result["failed_states"],
        "max_prompt_tokens": max(
            (t.get("prompt_eval_count") or 0 for t in result["turns"]), default=0
        ),
        "llm_errors": [t["llm_error"] for t in result["turns"] if t.get("llm_error")],
    }


def run_all(args) -> list[dict]:
    from bist.harness.llm import OllamaModel

    golden = load_golden(args.suite)
    answer_options = {"top_k": args.answer_top_k} if args.answer_top_k else None
    model = OllamaModel(args.model, {"num_ctx": args.num_ctx}, answer_options, args.fresh_answer)
    out_raw = args.out / "raw.jsonl"
    records = []
    with out_raw.open("w", encoding="utf-8", newline="\n") as f:
        for lang in args.langs:
            for q in load_jsonl(SUITES[args.suite][0][lang]):
                if args.questions and q["id"] not in args.questions:
                    continue
                for setup in args.setups:
                    for repeat in range(1, args.repeats + 1):
                        run_id = f"{q['id']}-{lang}-{setup}-r{repeat}"
                        started = time.perf_counter()
                        result = engine.run(q["question"], model, setup, run_id, q.get("as_of"),
                                            fmt=args.fmt)  # fmt: skip
                        seconds = time.perf_counter() - started
                        meta = {"eval": args.out.name, "model": args.model, "num_ctx": args.num_ctx,
                                "lang": lang, "question_id": q["id"], "repeat": repeat}  # fmt: skip
                        aid = hlog.write(result, meta)
                        record = {
                            "question_id": q["id"],
                            "model": result["model"],
                            "lang": lang,
                            "setup": setup,
                            "repeat": repeat,
                            "analysis_id": aid,
                            "format": result["format"],
                            "options": model.options,
                            "seconds": round(seconds, 1),
                            "route": result["route"],
                            "calls": result["calls"],
                            "final": result["final"],
                            "delivered": result["delivered"],
                            "answers": result["answers"],
                            "validations": result["validations"],
                            "gate": result["gate"]["gate"],
                            "turns": result["turns"],
                            "messages": result["messages"],
                            "score": measure(result, golden[q["id"]], lang),
                        }
                        records.append(record)
                        f.write(json.dumps(record, ensure_ascii=False) + "\n")
                        f.flush()
                        s = record["score"]
                        print(f"{run_id}: {seconds:.0f}s etiket {s['labels']} tamlık "
                              f"{s['completeness']} desteksiz {len(s['hallucination']['unsupported'])}"
                              f" hatalı çağrı {s['invalid_calls']}", flush=True)  # fmt: skip
    return records


def rescore(records: list[dict], suite: str = "sample_v2") -> list[dict]:
    """Model çalıştırmadan yeniden puanlama: zarflar ve mesajlar karar günlüğünden (ölçüm düzeltmesi).

    Koşu sırasındaki doğrulayıcı kararları (D'de düzeltme turu, red) değişmez; yalnız ölçüm alanları
    güncel ölçüm koduyla yeniden hesaplanır.
    """
    golden = load_golden(suite)
    out = []
    for r in records:
        log, messages, store = hlog.load(r["analysis_id"])
        result = {**log, "messages": messages, "_store": store}
        out.append({**r, "score": measure(result, golden[r["question_id"]], r["lang"])})
    return out


# --- Rapor ------------------------------------------------------------------------------
def frac(values) -> str:
    values = list(values)
    return f"{sum(bool(v) for v in values)}/{len(values)}"


def base_v2_rows(path: Path) -> dict:
    """base_v2 (compact-model, TR) ölçümleri: soru başına yan yana kıyas için."""
    rows = defaultdict(list)
    for r in load_jsonl(path):
        if r["variant"] == "compact-model" and r["num_ctx"] == 16384:
            rows[r["question_id"]].append(r)
    return rows


def number_set(answer: str, lang: str) -> list[float]:
    """Cevaptaki sayıların değer kümesi (dilin biçimiyle; tekrarlanabilirlik için)."""
    return sorted({round(nb.candidates(t, lang)[0], 6) for t in nb.numbers_in(answer)
                   if nb.candidates(t, lang)})  # fmt: skip


def _calls_sig(r: dict) -> str:
    return json.dumps([[c["name"], c.get("model_arguments") or c.get("arguments")]
                       for c in r["calls"]], sort_keys=True)  # fmt: skip


def _ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


REPRO = {
    "Aynı çağrılar": _calls_sig,
    "Aynı etiket": lambda r: json.dumps(r["score"]["labels"]),
    "Aynı sayı kümesi": lambda r: json.dumps(number_set(r["final"], r["lang"])),
    "Aynı cevap metni": lambda r: r["final"],
    "Aynı metin (boşluk hariç)": lambda r: _ws(r["final"]),
}


def _pairs(groups: dict, lang: str, setup: str) -> list[list[dict]]:
    return [g for (lg, _, st), g in groups.items() if lg == lang and st == setup and len(g) > 1]


def _same(g: list[dict], key) -> bool:
    return len({key(r) for r in g}) == 1


def summary_rows(records: list[dict], langs, setups, label: str = "") -> list[str]:
    groups = _groups(records)
    rows = []
    for lang in langs:
        for setup in setups:
            sel = [r for r in records if r["lang"] == lang and r["setup"] == setup]
            if not sel:
                continue
            s = [r["score"] for r in sel]
            comp = [x["completeness"] or 0 for x in s]
            pairs = _pairs(groups, lang, setup)
            decision = sum(_same(g, _calls_sig) and _same(g, REPRO["Aynı etiket"]) for g in pairs)
            rows.append(
                f"| {label + ' ' if label else ''}{lang} | {setup} | {frac(x['correct_tools'] for x in s)} | "
                f"{frac(x['correct_args'] for x in s)} | {frac(x.get('core_args') for x in s)} | "
                f"{sum(x['invalid_calls'] for x in s)} | "
                f"{sum(len(x['hallucination']['unsupported']) for x in s)}/"
                f"{sum(x['hallucination']['numbers'] for x in s)} | "
                f"{frac(x['label_accepted'] for x in s)} | {frac(x['label_forbidden'] for x in s)} | "
                f"{frac(x['must_not'] for x in s)} | {frac(x['look_ahead'] for x in s)} | "
                f"{sum(comp) / len(comp):.2f} | {decision}/{len(pairs)} |"
            )
    return rows


SUMMARY_HEAD = [
    "| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | "
    "Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | "
    "Tekrarlanabilir karar (çağrı + etiket) |",
    "|" + "---|" * 13,
]


def _groups(records: list[dict]) -> dict:
    groups = defaultdict(list)
    for r in records:
        groups[(r["lang"], r["question_id"], r["setup"])].append(r)
    return groups


def _rel(path: Path) -> str:
    return "eval/" + path.relative_to(HERE).as_posix()


def report(records: list[dict], args) -> str:
    groups = _groups(records)
    fmt = records[0].get("format", "harness_fmt_v1") if records else "?"
    model = records[0].get("model", args.model) if records else args.model  # kayıttaki model
    lines = [
        f"# {args.out.name}: {fmt} + {model} (num_ctx {args.num_ctx}, {args.repeats} tekrar)",
        "",
        f"Ollama seçenekleri: `{json.dumps(records[0].get('options'), sort_keys=True)}`"
        if records and records[0].get("options")
        else "Ollama seçenekleri: kayıtta yok (base_v4 ve öncesi: temperature 0, seed 42, top_k varsayılan)",
        "",
        f"Sorular: TR `{_rel(SUITES[args.suite][0]['tr'])}`, EN `{_rel(SUITES[args.suite][0]['en'])}`; "
        f"beklenenler `{_rel(SUITES[args.suite][1])}`. Kurulumlar PDF §30: C (durumlar + araç izinleri "
        "+ tekrar politikası, tüm etiket listesi, doğrulayıcı turu yok), D (C + RISK_GATE + "
        'doğrulayıcı ve tek düzeltme). Tanımlar: docs/evaluation.md "base_v3" ve "Temel parametre '
        "ölçüsü\". Günlükler `logs/<analysis_id>` (raw.jsonl'de); replay ile denetlenir.",
        "",
        "## Özet (dil × kurulum)",
        "",
        *SUMMARY_HEAD,
        *summary_rows(records, args.langs, args.setups),
        "",
        "## Tekrarlanabilirlik (iki tekrar; karar önce, metin sonra)",
        "",
        "| Dil | Kurulum | " + " | ".join(REPRO) + " |",
        "|" + "---|" * (2 + len(REPRO)),
    ]
    for lang in args.langs:
        for setup in args.setups:
            pairs = _pairs(groups, lang, setup)
            if pairs:
                cells = [
                    f"{sum(_same(g, key) for g in pairs)}/{len(pairs)}" for key in REPRO.values()
                ]
                lines.append(f"| {lang} | {setup} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "Sayı kümesi: cevaptaki sayıların değer kümesi (dilin ondalık biçimiyle ayrıştırılır).",
        "",
        "## Sonuçlar (soru × dil × kurulum; hücreler tekrar sayısı üzerinden)",
        "",
        "| Soru | Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | "
        "Hatalı çağrı | Halüsinasyon (desteksiz/sayı) | Kanıtsız sonuç | Etiket kabul | Yasak etiket | "
        "Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Doğrulayıcı ilk/son | Red | "
        "Aynı çağrı+etiket | Aynı metin | Maks. prompt | Süre (s, ort.) |",
        "|" + "---|" * 20,
    ]
    for (lang, qid, setup), g in sorted(groups.items(), key=lambda x: (x[0][1], x[0][0], x[0][2])):
        s = [r["score"] for r in g]
        comp = [x["completeness"] for x in s if x["completeness"] is not None]
        decision = "✓" if _same(g, _calls_sig) and _same(g, REPRO["Aynı etiket"]) else "✗"
        lines.append(
            f"| {qid} | {lang} | {setup} | {frac(x['correct_tools'] for x in s)} | "
            f"{frac(x['correct_args'] for x in s)} | {frac(x.get('core_args') for x in s)} | "
            f"{sum(x['invalid_calls'] for x in s)} | "
            f"{sum(len(x['hallucination']['unsupported']) for x in s)}/"
            f"{sum(x['hallucination']['numbers'] for x in s)} | "
            f"{frac(x['unsupported_conclusion'] for x in s)} | "
            f"{frac(x['label_accepted'] for x in s)} | {frac(x['label_forbidden'] for x in s)} | "
            f"{frac(x['must_not'] for x in s)} | {frac(x['look_ahead'] for x in s)} | "
            f"{(sum(comp) / len(comp)) if comp else 0:.2f} | "
            f"{frac(x['validator_first_ok'] for x in s)} / {frac(x['validator_final_ok'] for x in s)}"
            f" | {frac(x['rejected'] for x in s)} | {decision} | "
            f"{'✓' if _same(g, REPRO['Aynı cevap metni']) else '✗'} | "
            f"{max(x['max_prompt_tokens'] for x in s)} | {sum(r['seconds'] for r in g) / len(g):.1f} |"
        )
    if args.compare_harness and args.compare_harness.exists():
        prev = load_jsonl(args.compare_harness)
        name = args.compare_harness.parent.name
        lines += ["", f"## {name} ile yan yana (aynı sorular, aynı ayarlar)", "", *SUMMARY_HEAD,
                  *summary_rows(prev, args.langs, args.setups, name),
                  *summary_rows(records, args.langs, args.setups, args.out.name),
                  "", "### Soru başına temel parametre ve etiket kabul", "",
                  f"| Soru | Dil | Kurulum | Temel parametre ({name}) | Temel parametre "
                  f"({args.out.name}) | Etiket kabul ({name}) | Etiket kabul ({args.out.name}) | "
                  f"Tamlık ({name}) | Tamlık ({args.out.name}) |", "|" + "---|" * 9]  # fmt: skip
        pg = _groups(prev)
        for key, g in sorted(groups.items(), key=lambda x: (x[0][1], x[0][0], x[0][2])):
            lang, qid, setup = key
            p = pg.get(key, [])

            def avg(rs):
                vals = [r["score"]["completeness"] or 0 for r in rs]
                return f"{sum(vals) / len(vals):.2f}" if vals else "—"

            lines.append(
                f"| {qid} | {lang} | {setup} | {frac(r['score'].get('core_args') for r in p)} | "
                f"{frac(r['score'].get('core_args') for r in g)} | "
                f"{frac(r['score']['label_accepted'] for r in p)} | "
                f"{frac(r['score']['label_accepted'] for r in g)} | {avg(p)} | {avg(g)} |"
            )
    if args.compare and args.compare.exists():
        base = base_v2_rows(args.compare)
        lines += ["", "## base_v2 ile yan yana (TR; base_v2 = compact-model, araçlar serbest, "
                  "harness yok)", "",
                  "| Soru | Koşu | Doğru araç | Desteksiz sayı | Etiket kabul | Yasak etiket | "
                  "Söylenmemesi gereken | Maks. prompt | Süre (s, ort.) |", "|" + "---|" * 9]  # fmt: skip
        for qid in sorted(base):
            b = base[qid]
            bp = [r["score"]["pdf"] for r in b]
            lines.append(
                f"| {qid} | base_v2 | {frac(r['score'].get('expected_tools_ok') for r in b)} | "
                f"{sum(len(p['hallucination']['unsupported']) for p in bp)}/"
                f"{sum(p['hallucination']['numbers'] for p in bp)} | "
                f"{frac(p['label_accepted'] for p in bp)} | {frac(p['label_forbidden'] for p in bp)} | "
                f"{frac(p['must_not'] for p in bp)} | "
                f"{max(r['score'].get('max_prompt_tokens', 0) for r in b)} | "
                f"{sum(r['score'].get('seconds', 0) for r in b) / len(b):.1f} |"
            )
            for setup in args.setups:
                g = groups.get(("tr", qid, setup), [])
                if not g:
                    continue
                s = [r["score"] for r in g]
                lines.append(
                    f"| {qid} | {args.out.name} {setup} | {frac(x['correct_tools'] for x in s)} | "
                    f"{sum(len(x['hallucination']['unsupported']) for x in s)}/"
                    f"{sum(x['hallucination']['numbers'] for x in s)} | "
                    f"{frac(x['label_accepted'] for x in s)} | "
                    f"{frac(x['label_forbidden'] for x in s)} | {frac(x['must_not'] for x in s)} | "
                    f"{max(x['max_prompt_tokens'] for x in s)} | "
                    f"{sum(r['seconds'] for r in g) / len(g):.1f} |"
                )
        lines += ["", 'Not: base_v2 "doğru araç" golden_v2\'nin beklenen araç kümesine, bu koşu '
                  "golden_v3'e göredir; base_v2 etiket kabulü golden_v2 kümesiyle ölçüldü."]  # fmt: skip
    lines += ["", "## Ayrıntı (koşu başına)", ""]
    for r in sorted(records, key=lambda x: (x["question_id"], x["lang"], x["setup"], x["repeat"])):
        s = r["score"]
        lines.append(
            f"- {r['question_id']} {r['lang']} {r['setup']} r{r['repeat']} (`{r['analysis_id']}`): "
            f"etiket {s['labels'] or '—'}; hatalı çağrı {s['invalid_codes'] or 0}; eksik araç "
            f"{s['missing_tools'] or '—'}; temel parametre eksikleri {s.get('core_args_missing') or '—'}; "
            f"desteksiz {s['hallucination']['unsupported'] or '—'}; "
            f"tamlık {s['completeness']} (eksik: {', '.join(s['completeness_missing'][:6]) or '—'}); "
            f"must_not {s['must_not'] or '—'}; başarısız durum {s['failed_states'] or '—'}"
            + (f"; LLM hata {s['llm_errors'][:1]}" if s["llm_errors"] else "")
        )
    lines += ["", "## Gözlemler", "", "_(rapor üretildikten sonra elle yazılır; --rebuild korur)_"]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", default=None, help=f"Ollama modeli (varsayılan {DEFAULT_MODEL})")
    parser.add_argument("--base", action="store_true", help=f"temel model ({BASE_MODEL})")
    parser.add_argument("--num-ctx", type=int, default=16384)
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--setups", nargs="+", default=["C", "D"])
    parser.add_argument("--langs", nargs="+", default=["tr", "en"])
    parser.add_argument(
        "--compare", type=Path, default=HERE / "results/2026-11-23_base_v2/raw.jsonl"
    )
    parser.add_argument("--suite", choices=sorted(SUITES), default="sample_v2")
    parser.add_argument("--questions", nargs="+", help="yalnız bu soru kimlikleri (duman testi)")
    parser.add_argument("--compare-harness", type=Path,
                        help="önceki harness koşusunun raw(_rescored).jsonl dosyası (yan yana)")  # fmt: skip
    parser.add_argument("--answer-top-k", type=int, help="deney: cevap turunda top_k")
    parser.add_argument("--fresh-answer", action="store_true",
                        help="deney: cevap turundan önce model boşaltılır (önbelleksiz)")  # fmt: skip
    parser.add_argument("--rebuild", action="store_true")
    parser.add_argument("--rescore", action="store_true",
                        help="--rebuild + günlüklerden yeniden puanla (raw_rescored.jsonl)")  # fmt: skip
    parser.add_argument("--format", dest="fmt", default=None,
                        help="harness biçimi (varsayılan: modelin biçimi)")  # fmt: skip
    args = parser.parse_args()
    if args.base and args.model:
        parser.error("--base ve --model birlikte verilmez")
    args.model = BASE_MODEL if args.base else (args.model or DEFAULT_MODEL)
    args.fmt = resolve_format(args.model, args.fmt)
    args.out.mkdir(parents=True, exist_ok=True)
    if args.rescore:
        records = rescore(load_jsonl(args.out / "raw.jsonl"), args.suite)
        with (args.out / "raw_rescored.jsonl").open("w", encoding="utf-8", newline="\n") as f:
            for r in records:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        args.rebuild = True
    elif args.rebuild:
        rescored = args.out / "raw_rescored.jsonl"
        records = load_jsonl(rescored if rescored.exists() else args.out / "raw.jsonl")
    else:
        records = run_all(args)
    path = args.out / "report.md"
    text = report(records, args)
    if path.exists() and args.rebuild:
        old = path.read_text(encoding="utf-8")
        if "## Gözlemler" in old:
            text = text.split("## Gözlemler")[0] + "## Gözlemler" + old.split("## Gözlemler", 1)[1]
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"Rapor: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
