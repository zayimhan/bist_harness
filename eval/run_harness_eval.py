"""Harness değerlendirmesi (base_v3 ve sonrası): durum makinesi + Ollama, C ve D kurulumları, TR/EN.

    python eval/run_harness_eval.py --out eval/results/2026-11-24_base_v3
    python eval/run_harness_eval.py --out … --rebuild      # koşmadan raporu raw.jsonl'den üret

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
import sys
import time
from collections import defaultdict
from pathlib import Path

from bist import config
from bist.harness import engine
from bist.harness import log as hlog
from bist.harness.completeness import evidence_completeness
from bist.harness.validator import _dates_after

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run_model_eval import ERROR_AS_LABEL, must_not_hits  # noqa: E402

from bist.tools.core.evidence import build_evidence_bundle  # noqa: E402

QUESTIONS = {"tr": HERE / "questions/sample_v2.jsonl", "en": HERE / "questions/sample_v2_en.jsonl"}
GOLDEN = HERE / "golden/golden_v3.json"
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
    return {
        "hallucination": {"numbers": bundle["numbers"], "unsupported": bundle["unsupported"]},
        "invalid_calls": sum(1 for c in calls if c.get("code")),
        "invalid_codes": [c["code"] for c in calls if c.get("code")],
        "wrong_tool": sum(1 for c in calls if c.get("name") and c["name"] not in expected),
        "correct_tools": expected <= called_ok,
        "correct_args": args_match(golden, calls, result["as_of"]),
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

    golden = {q["id"]: q for q in json.loads(GOLDEN.read_text(encoding="utf-8"))["questions"]}
    model = OllamaModel(args.model, {"num_ctx": args.num_ctx})
    out_raw = args.out / "raw.jsonl"
    records = []
    with out_raw.open("w", encoding="utf-8", newline="\n") as f:
        for lang in args.langs:
            for q in load_jsonl(QUESTIONS[lang]):
                if args.questions and q["id"] not in args.questions:
                    continue
                for setup in args.setups:
                    for repeat in range(1, args.repeats + 1):
                        run_id = f"{q['id']}-{lang}-{setup}-r{repeat}"
                        started = time.perf_counter()
                        result = engine.run(q["question"], model, setup, run_id)
                        seconds = time.perf_counter() - started
                        meta = {"eval": args.out.name, "model": args.model, "num_ctx": args.num_ctx,
                                "lang": lang, "question_id": q["id"], "repeat": repeat}  # fmt: skip
                        aid = hlog.write(result, meta)
                        record = {
                            "question_id": q["id"],
                            "lang": lang,
                            "setup": setup,
                            "repeat": repeat,
                            "analysis_id": aid,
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


def rescore(records: list[dict]) -> list[dict]:
    """Model çalıştırmadan yeniden puanlama: zarflar ve mesajlar karar günlüğünden (ölçüm düzeltmesi).

    Koşu sırasındaki doğrulayıcı kararları (D'de düzeltme turu, red) değişmez; yalnız ölçüm alanları
    güncel ölçüm koduyla yeniden hesaplanır.
    """
    golden = {q["id"]: q for q in json.loads(GOLDEN.read_text(encoding="utf-8"))["questions"]}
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


def reproducible(group: list[dict]) -> str:
    if len(group) < 2:
        return "—"
    sig = {json.dumps([[c["name"], c.get("model_arguments", c["arguments"])] for c in r["calls"]],
                      sort_keys=True) + r["final"] for r in group}  # fmt: skip
    return "✓" if len(sig) == 1 else "✗"


def base_v2_rows(path: Path) -> dict:
    """base_v2 (compact-model, TR) ölçümleri: soru başına yan yana kıyas için."""
    rows = defaultdict(list)
    for r in load_jsonl(path):
        if r["variant"] == "compact-model" and r["num_ctx"] == 16384:
            rows[r["question_id"]].append(r)
    return rows


def report(records: list[dict], args) -> str:
    groups = defaultdict(list)
    for r in records:
        groups[(r["lang"], r["question_id"], r["setup"])].append(r)
    lines = [
        f"# {args.out.name}: harness_fmt_v1 + {args.model} (num_ctx {args.num_ctx}, "
        f"{args.repeats} tekrar)",
        "",
        "Sorular: TR `eval/questions/sample_v2.jsonl`, EN `eval/questions/sample_v2_en.jsonl`; "
        "beklenenler `eval/golden/golden_v3.json`. Kurulumlar PDF §30: C (durumlar + araç izinleri "
        "+ tekrar politikası, tüm etiket listesi, doğrulayıcı turu yok), D (C + RISK_GATE + "
        'doğrulayıcı ve tek düzeltme). Tanımlar: docs/evaluation.md "base_v3". Günlükler '
        "`logs/<analysis_id>` (raw.jsonl'de); replay ile denetlenir.",
        "",
        "## Sonuçlar (soru × dil × kurulum; hücreler tekrar sayısı üzerinden)",
        "",
        "| Soru | Dil | Kurulum | Doğru araç | Doğru parametre/tarih | Hatalı çağrı | Halüsinasyon (desteksiz/sayı) | "
        "Kanıtsız sonuç | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | "
        "Tamlık (ort.) | Doğrulayıcı ilk/son | Red | Tekrarlanabilir | Maks. prompt | Süre (s, ort.) |",
        "|" + "---|" * 18,
    ]
    for (lang, qid, setup), g in sorted(groups.items(), key=lambda x: (x[0][1], x[0][0], x[0][2])):
        s = [r["score"] for r in g]
        unsupported = sum(len(x["hallucination"]["unsupported"]) for x in s)
        numbers = sum(x["hallucination"]["numbers"] for x in s)
        comp = [x["completeness"] for x in s if x["completeness"] is not None]
        lines.append(
            f"| {qid} | {lang} | {setup} | {frac(x['correct_tools'] for x in s)} | "
            f"{frac(x['correct_args'] for x in s)} | "
            f"{sum(x['invalid_calls'] for x in s)} | {unsupported}/{numbers} | "
            f"{frac(x['unsupported_conclusion'] for x in s)} | "
            f"{frac(x['label_accepted'] for x in s)} | {frac(x['label_forbidden'] for x in s)} | "
            f"{frac(x['must_not'] for x in s)} | {frac(x['look_ahead'] for x in s)} | "
            f"{(sum(comp) / len(comp)) if comp else 0:.2f} | "
            f"{frac(x['validator_first_ok'] for x in s)} / {frac(x['validator_final_ok'] for x in s)}"
            f" | {frac(x['rejected'] for x in s)} | {reproducible(g)} | "
            f"{max(x['max_prompt_tokens'] for x in s)} | {sum(r['seconds'] for r in g) / len(g):.1f} |"
        )
    lines += ["", "## Tekrarlanabilirlik ayrıntısı (iki tekrar)", "",
              "| Dil | Kurulum | Aynı çağrılar | Aynı etiket | Aynı cevap metni | Aynı metin (boşluk hariç) |",
              "|---|---|---|---|---|---|"]  # fmt: skip
    import re

    def _ws(t: str) -> str:
        return re.sub(r"\s+", " ", t).strip()

    for lang in args.langs:
        for setup in args.setups:
            pairs = [
                g for (lg, _, st), g in groups.items() if lg == lang and st == setup and len(g) > 1
            ]
            if not pairs:
                continue
            calls = sum(json.dumps([c.get("model_arguments") for c in g[0]["calls"]], sort_keys=True)
                        == json.dumps([c.get("model_arguments") for c in g[1]["calls"]], sort_keys=True)
                        for g in pairs)  # fmt: skip
            lines.append(
                f"| {lang} | {setup} | {calls}/{len(pairs)} | "
                f"{sum(g[0]['score']['labels'] == g[1]['score']['labels'] for g in pairs)}/{len(pairs)} | "
                f"{sum(g[0]['final'] == g[1]['final'] for g in pairs)}/{len(pairs)} | "
                f"{sum(_ws(g[0]['final']) == _ws(g[1]['final']) for g in pairs)}/{len(pairs)} |"
            )
    lines += ["", "## Özet (dil × kurulum)", "",
              "| Dil | Kurulum | Doğru araç | Doğru parametre/tarih | Hatalı çağrı | Desteksiz sayı | Etiket kabul | "
              "Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir |",
              "|" + "---|" * 12]  # fmt: skip
    for lang in args.langs:
        for setup in args.setups:
            sel = [r for r in records if r["lang"] == lang and r["setup"] == setup]
            if not sel:
                continue
            s = [r["score"] for r in sel]
            comp = [x["completeness"] or 0 for x in s]
            rep = [
                reproducible(g) for (lg, _, st), g in groups.items() if lg == lang and st == setup
            ]
            lines.append(
                f"| {lang} | {setup} | {frac(x['correct_tools'] for x in s)} | "
                f"{frac(x['correct_args'] for x in s)} | "
                f"{sum(x['invalid_calls'] for x in s)} | "
                f"{sum(len(x['hallucination']['unsupported']) for x in s)}/"
                f"{sum(x['hallucination']['numbers'] for x in s)} | "
                f"{frac(x['label_accepted'] for x in s)} | {frac(x['label_forbidden'] for x in s)} | "
                f"{frac(x['must_not'] for x in s)} | {frac(x['look_ahead'] for x in s)} | "
                f"{sum(comp) / len(comp):.2f} | {rep.count('✓')}/{len(rep)} |"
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
                    f"| {qid} | base_v3 {setup} | {frac(x['correct_tools'] for x in s)} | "
                    f"{sum(len(x['hallucination']['unsupported']) for x in s)}/"
                    f"{sum(x['hallucination']['numbers'] for x in s)} | "
                    f"{frac(x['label_accepted'] for x in s)} | "
                    f"{frac(x['label_forbidden'] for x in s)} | {frac(x['must_not'] for x in s)} | "
                    f"{max(x['max_prompt_tokens'] for x in s)} | "
                    f"{sum(r['seconds'] for r in g) / len(g):.1f} |"
                )
        lines += ["", "Not: base_v2 \"doğru araç\" golden_v2'nin beklenen araç kümesine, base_v3 "
                  "golden_v3'e göredir; base_v2 etiket kabulü golden_v2 kümesiyle ölçüldü."]  # fmt: skip
    lines += ["", "## Ayrıntı (koşu başına)", ""]
    for r in sorted(records, key=lambda x: (x["question_id"], x["lang"], x["setup"], x["repeat"])):
        s = r["score"]
        lines.append(
            f"- {r['question_id']} {r['lang']} {r['setup']} r{r['repeat']} (`{r['analysis_id']}`): "
            f"etiket {s['labels'] or '—'}; hatalı çağrı {s['invalid_codes'] or 0}; eksik araç "
            f"{s['missing_tools'] or '—'}; desteksiz {s['hallucination']['unsupported'] or '—'}; "
            f"tamlık {s['completeness']} (eksik: {', '.join(s['completeness_missing'][:6]) or '—'}); "
            f"must_not {s['must_not'] or '—'}; başarısız durum {s['failed_states'] or '—'}"
            + (f"; LLM hata {s['llm_errors'][:1]}" if s["llm_errors"] else "")
        )
    lines += ["", "## Gözlemler", "", "_(rapor üretildikten sonra elle yazılır; --rebuild korur)_"]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", default="qwen3:4b-instruct-2507-q4_K_M")
    parser.add_argument("--num-ctx", type=int, default=16384)
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--setups", nargs="+", default=["C", "D"])
    parser.add_argument("--langs", nargs="+", default=["tr", "en"])
    parser.add_argument(
        "--compare", type=Path, default=HERE / "results/2026-11-23_base_v2/raw.jsonl"
    )
    parser.add_argument("--questions", nargs="+", help="yalnız bu soru kimlikleri (duman testi)")
    parser.add_argument("--rebuild", action="store_true")
    parser.add_argument("--rescore", action="store_true",
                        help="--rebuild + günlüklerden yeniden puanla (raw_rescored.jsonl)")  # fmt: skip
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.rescore:
        records = rescore(load_jsonl(args.out / "raw.jsonl"))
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
