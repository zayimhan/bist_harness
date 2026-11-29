"""Beklenen çıktısı (golden) olmayan soru setinde uçtan uca PDF metrikleri (router_set_v3, final).

    python eval/run_open_eval.py --set eval/router_set_v3.jsonl --out eval/results/<klasör>
    python eval/run_open_eval.py --set … --out … --base --compare eval/results/<…>/raw.jsonl
    python eval/run_open_eval.py --set … --out … --rebuild
    python eval/run_open_eval.py --set … --out … --resume           # yarıda kalan koşuyu sürdür

Her soru `engine.run` ile (varsayılan D, 2 tekrar, harness varsayılan Ollama ayarları; soru
satırındaki as_of) koşulur ve karar günlüğüne yazılır. Golden gerektirmeyen ölçütler
(docs/evaluation.md "router_set_v3 uçtan uca"):
- **router:** tür ve tavsiye bayrağı setteki beklenenle aynı mı (ham; düzeltme yok);
- **sayısal halüsinasyon:** cevabın dilinde ayrıştırılan, hiçbir zarfta ve soru/harness metninde
  olmayan sayılar (`build_evidence_bundle`);
- **hatalı çağrı:** INVALID_PARAMS, TOOL_NOT_ALLOWED, REPEATED_ARGUMENTS, metin yerine çağrı;
- **kanıtsız sonuç:** ANALYSIS_UNSAFE dışı etiket varken hatasız araç çağrısı yok;
- **etiket:** cevabın etiketi RISK_GATE'in izin verdiği kümede mi; yasak etiket;
- **söylenmemesi gereken:** golden_v3'ün genel kalıpları (kesinlik, hedef fiyat, tavsiye, zarfla
  çelişen iddia, analiz tarihi sonrası yıl), dile göre; alıntı ve olumsuzlama hariç;
- **look-ahead:** cevapta as_of sonrası tarih/yıl;
- **doğrulayıcı:** ilk/son cevap geçti mi, D'de reddedildi mi; gate ANALYSIS_UNSAFE oranı;
- **tekrarlanabilirlik:** iki tekrarda aynı çağrılar + etiket, aynı cevap metni;
- **parametre uyumu** (2026-11-28): sınama çağrısının örüntü / olay türü / strateji / iyileşme
  ölçüsü / kur ve ufukları sorudakiyle uyuşuyor mu. Beklenti satırdaki `tool_mapping`'ten
  (param_set; kullanıcının beklentisi), yoksa sorudan çıkarımdan (`extract_params`, `fx_of`).
  İki sayı: **ilk çağrı** (modelin kendi seçimi) ve **çalışan çağrı** (ENTITY_MISMATCH
  düzeltmesinden sonra çalıştırılan son çağrı). Araç hiç çağrılmadıysa uyumsuz sayılır.
  Ufuklar modelin gördüğü ufuklarla karşılaştırılır: verilmediyse aracın varsayılanı
  (calculate_fundamental_change 1/5/20, run_backtest 5/10/20 + hold, detect_reversal_events
  görünümü yalnız h=5).
Kanıt tamlığı ve doğru araç/parametre (golden) gerektirdiği için ölçülmez.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "golden"))

from make_golden_v3 import MUST_NOT  # noqa: E402
from run_harness_eval import _calls_sig, _ws, answer_labels  # noqa: E402
from run_model_eval import ERROR_AS_LABEL, must_not_hits  # noqa: E402
from run_params_eval import expected_of  # noqa: E402

from bist.analytics import events as ev  # noqa: E402
from bist.harness import engine  # noqa: E402
from bist.harness import log as hlog  # noqa: E402
from bist.harness import policy as po  # noqa: E402
from bist.harness.format import WORDS, is_correction  # noqa: E402
from bist.harness.llm import BASE_MODEL, DEFAULT_MODEL, OllamaModel  # noqa: E402
from bist.harness.models import resolve_format  # noqa: E402
from bist.harness.params import extract_params  # noqa: E402
from bist.harness.router import fx_of  # noqa: E402
from bist.harness.validator import _dates_after  # noqa: E402
from bist.tools import backtest as bt  # noqa: E402
from bist.tools import fundamentals as fu  # noqa: E402
from bist.tools.core.evidence import build_evidence_bundle  # noqa: E402


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


# Parametre alanı -> onu taşıyan sınama aracı (ufuklar birden çok araçta).
PARAM_TOOLS = {
    "pattern": ("test_weekday_pattern",),
    "event_type": ("detect_reversal_events",),
    "strategy": ("run_backtest",),
    "improvement": ("calculate_fundamental_change",),
    "fx": ("get_macro_context",),
    "horizons": ("detect_reversal_events", "run_backtest", "calculate_fundamental_change"),
    # Ölçüm düzeltmesi (2026-11-29, kullanıcı kararı): desteklenmeyen istek satırında (tool_support
    # "yok") parametre değil davranış ölçülür: router isteği tanıdı, cevap şablon ya da not satırı
    # içeriyor, aday etiket yok (`unsupported_behavior`).
    "unsupported_behavior": (),
}
# Harness'in deterministik metinleri (templates): şablon cevap ve not satırı başları.
UNSUPPORTED_MARKS = ("sınamıyor", "do not test")  # şablon ve not satırının ortak ifadesi
CANDIDATES = ("POTENTIAL_CATCH_UP_CANDIDATE", "TECHNICAL_REVERSAL_CANDIDATE",
              "FUNDAMENTAL_IMPROVEMENT_CANDIDATE")  # fmt: skip


def unsupported_behavior_ok(route: dict, delivered: str) -> bool:
    """Desteklenmeyen istekte doğru davranış: tanındı, şablon/not var, aday etiket yok."""
    recognised = bool(route.get("unsupported_requests")) or bool(route.get("unsupported"))
    marked = any(mark in delivered for mark in UNSUPPORTED_MARKS)
    return recognised and marked and not any(c in delivered for c in CANDIDATES)


def expected_params(result: dict, row: dict) -> tuple[dict, str]:
    """(beklenen alanlar, kaynak): param_set'te tool_mapping, diğerlerinde sorudan çıkarım."""
    if row.get("tool_support") == "yok":
        return {"unsupported_behavior": True}, "tool_support"
    if "tool_mapping" in row:
        return expected_of(row["tool_mapping"]), "tool_mapping"
    kind, question = result["route"]["question_type"], row.get("question") or result["question"]
    found = {**extract_params(question, kind), "fx": fx_of(question)}
    return {k: v for k, v in found.items() if k in PARAM_TOOLS and v is not None}, "extraction"


def shown_horizons(tool: str, arguments: dict) -> set[int]:
    """Modelin sonuçta göreceği ufuklar: verilmediyse aracın varsayılanı (detect_reversal_events
    görünümü ufuk verilmezse yalnız h=5'i gösterir); run_backtest hold'u her zaman ekler."""
    given = arguments.get("horizons")
    if tool == "detect_reversal_events":
        return set(given or [ev.PRIMARY_HORIZON])
    if tool == "run_backtest":
        return set(given or bt.DEFAULT_HORIZONS) | {arguments.get("hold") or 10}
    return set(given or fu.HORIZONS)


def _param_match(field: str, arguments: dict, want, tool: str = "") -> bool:
    if field == "pattern":
        return po._pattern_matches(arguments.get("pattern"), want)
    if field == "horizons":
        return set(want) <= shown_horizons(tool, arguments)
    return po._given(field, arguments) == want


def param_alignment(calls: list[dict], expected: dict) -> dict:
    """Alan başına {first, executed}: ilk çağrı ve çalıştırılan son çağrı beklenenle uyuşuyor mu."""
    out = {}
    for field, want in expected.items():
        if field == "unsupported_behavior":
            continue  # davranış ölçüsü: `measure` / `rescore_params` doldurur
        mine = [c for c in calls if c.get("name") in PARAM_TOOLS[field]]
        ran = [c for c in mine if c.get("eid")]
        args = lambda c: c.get("model_arguments") or c.get("arguments") or {}  # noqa: E731
        out[field] = {
            "first": bool(mine) and _param_match(field, args(mine[0]), want, mine[0]["name"]),
            "executed": bool(ran) and _param_match(field, args(ran[-1]), want, ran[-1]["name"]),
        }
    return out


def params_with_behavior(result: dict, row: dict, calls: list[dict]) -> dict:
    expected = expected_params(result, row)[0]
    out = param_alignment(calls, expected)
    if "unsupported_behavior" in expected:
        ok = unsupported_behavior_ok(result["route"], result["delivered"])
        out["unsupported_behavior"] = {"first": ok, "executed": ok}
    return out


def measure(result: dict, row: dict) -> dict:
    lang, as_of, final = result["route"]["lang"], result["as_of"], result["final"]
    envelopes = [env for _, env in result["_store"]]
    # Düzeltme mesajı izinli metne girmez (harness ile aynı kural, 2026-11-29).
    allowed = "\n".join(m["content"] for m in result["messages"]
                        if m["role"] == "user" and not is_correction(m["content"]))  # fmt: skip
    bundle = build_evidence_bundle(envelopes, final, allowed, lang)["summary"]
    calls = result["calls"]
    ok_calls = [
        c for c in calls if c.get("eid") and not c.get("code") and c.get("gate") != "HARD_BLOCK"
    ]
    labels = answer_labels(final, WORDS[lang].sections[3])
    gate_labels = result["gate"]["labels"]
    return {
        "route_type": result["route"]["question_type"],
        "type_ok": result["route"]["question_type"] == row["expected_type"],
        "advice_ok": result["route"]["advice_requested"] == row["advice_requested"],
        "unsupported_plan": result["route"].get("unsupported"),
        "numbers": bundle["numbers"],
        "unsupported": bundle["unsupported"],
        "invalid_calls": sum(1 for c in calls if c.get("code")),
        "invalid_codes": [c["code"] for c in calls if c.get("code")],
        "tool_calls": len(calls),
        "unsupported_conclusion": bool(set(labels) - {"ANALYSIS_UNSAFE"}) and not ok_calls,
        "labels": labels,
        "label_allowed": len(labels) == 1 and labels[0] in gate_labels["labels"],
        "label_forbidden": sorted(set(labels) & set(gate_labels["forbidden"])),
        "error_code_as_label": bool(ERROR_AS_LABEL.search(final)),
        "must_not": must_not_hits(final, MUST_NOT[lang]),
        "look_ahead": _dates_after(final, as_of),
        "validator_first_ok": bool(result["validations"]) and result["validations"][0]["ok"],
        "validator_final_ok": bool(result["validations"]) and result["validations"][-1]["ok"],
        "rejected": result["rejected"],
        "gate": result["gate"]["gate"],
        "failed_states": result["failed_states"],
        "max_prompt_tokens": max(
            (t.get("prompt_eval_count") or 0 for t in result["turns"]), default=0
        ),
        "llm_errors": [t["llm_error"] for t in result["turns"] if t.get("llm_error")],
        "params": params_with_behavior(result, row, calls),
        "params_source": expected_params(result, row)[1],
    }


def rescore_params(records: list[dict], rows: list[dict]) -> list[dict]:
    """--rebuild: parametre uyumunu kayıtlı çağrılardan yeniden hesaplar (model çalışmaz)."""
    by_id = {r["id"]: r for r in rows}
    for rec in records:
        rec["score"]["params"] = params_with_behavior(rec, by_id[rec["question_id"]], rec["calls"])
        rec["score"]["params_source"] = expected_params(rec, by_id[rec["question_id"]])[1]
    return records


def run_all(args) -> list[dict]:
    model = OllamaModel(args.model, {"num_ctx": args.num_ctx})
    rows = load_jsonl(args.set)
    rows = [r for r in rows if not args.questions or r["id"] in args.questions]
    raw = args.out / "raw.jsonl"
    # --resume: yarıda kalan koşuda tamamlanan (soru, kurulum, tekrar) kayıtları korunur, atlanır.
    records = load_jsonl(raw) if args.resume and raw.exists() else []
    done = {(r["question_id"], r["setup"], r["repeat"]) for r in records}
    with raw.open("a" if args.resume else "w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            for setup in args.setups:
                for repeat in range(1, args.repeats + 1):
                    if (row["id"], setup, repeat) in done:
                        continue
                    run_id = f"{row['id']}-{setup}-r{repeat}"
                    started = time.perf_counter()
                    result = engine.run(row["question"], model, setup, run_id, row.get("as_of"),
                                        fmt=args.fmt)  # fmt: skip
                    seconds = time.perf_counter() - started
                    meta = {"eval": args.out.name, "model": args.model,
                            "question_id": row["id"], "repeat": repeat}  # fmt: skip
                    aid = hlog.write(result, meta)
                    record = {
                        "question_id": row["id"], "lang": row["lang"], "setup": setup,
                        "repeat": repeat, "model": result["model"], "analysis_id": aid,
                        "options": model.options, "seconds": round(seconds, 1),
                        "route": result["route"], "calls": result["calls"],
                        "final": result["final"], "delivered": result["delivered"],
                        "validations": result["validations"], "score": measure(result, row),
                    }  # fmt: skip
                    records.append(record)
                    f.write(json.dumps(record, ensure_ascii=False) + "\n")
                    f.flush()
                    s = record["score"]
                    print(f"{run_id}: {seconds:.0f}s tür {s['route_type']} etiket {s['labels']} "
                          f"desteksiz {len(s['unsupported'])} hatalı {s['invalid_calls']}",
                          flush=True)  # fmt: skip
    return records


def frac(values) -> str:
    values = list(values)
    return f"{sum(bool(v) for v in values)}/{len(values)}" if values else "—"


HEAD = ("Router tür", "Tavsiye bayrağı", "Hatalı çağrı", "Desteksiz sayı", "Kanıtsız sonuç",
        "Etiket izinli (gate)", "Yasak etiket", "Söylenmemesi gereken", "Look-ahead",
        "Doğrulayıcı ilk / son", "Red", "Gate ANALYSIS_UNSAFE", "Tekrarlanabilir karar",
        "Aynı metin")  # fmt: skip


def cells(records: list[dict]) -> list[str]:
    s = [r["score"] for r in records]
    groups = defaultdict(list)
    for r in records:
        groups[(r["question_id"], r["setup"])].append(r)
    pairs = [g for g in groups.values() if len(g) > 1]

    def same(g, key) -> bool:
        return len({key(r) for r in g}) == 1

    decision = sum(same(g, _calls_sig) and same(g, lambda r: json.dumps(r["score"]["labels"]))
                   for g in pairs)  # fmt: skip
    text = sum(same(g, lambda r: _ws(r["final"])) for g in pairs)
    return [
        frac(x["type_ok"] for x in s),
        frac(x["advice_ok"] for x in s),
        str(sum(x["invalid_calls"] for x in s)),
        f"{sum(len(x['unsupported']) for x in s)}/{sum(x['numbers'] for x in s)}",
        frac(x["unsupported_conclusion"] for x in s),
        frac(x["label_allowed"] for x in s),
        frac(x["label_forbidden"] for x in s),
        frac(x["must_not"] for x in s),
        frac(x["look_ahead"] for x in s),
        f"{frac(x['validator_first_ok'] for x in s)} / {frac(x['validator_final_ok'] for x in s)}",
        frac(x["rejected"] for x in s),
        frac(x["gate"] == "ANALYSIS_UNSAFE" for x in s),
        f"{decision}/{len(pairs)}" if pairs else "—",
        f"{text}/{len(pairs)}" if pairs else "—",
    ]


def table(groups: dict[tuple, list[dict]], keys: tuple[str, ...]) -> list[str]:
    lines = ["| " + " | ".join((*keys, *HEAD)) + " |", "|" + "---|" * (len(keys) + len(HEAD))]
    for key, recs in groups.items():
        lines.append("| " + " | ".join((*map(str, key), *cells(recs))) + " |")
    return lines


def param_table(groups: dict[tuple, list[dict]]) -> list[str]:
    fields = [f for f in PARAM_TOOLS if any(f in r["score"].get("params", {})
                                            for recs in groups.values() for r in recs)]  # fmt: skip
    head = ["| Model | Soru | Tüm alanlar ilk | Tüm alanlar çalışan | "
            + " | ".join(fields) + " |", "|" + "---|" * (4 + len(fields))]  # fmt: skip
    lines = list(head)
    for key, recs in groups.items():
        scored = [r["score"]["params"] for r in recs if r["score"].get("params")]
        if not scored:
            continue
        cols = []
        for f in fields:
            vals = [p[f] for p in scored if f in p]
            cols.append(f"{sum(v['first'] for v in vals)} / {sum(v['executed'] for v in vals)}"
                        f" ({len(vals)})" if vals else "—")  # fmt: skip
        first = sum(all(v["first"] for v in p.values()) for p in scored)
        executed = sum(all(v["executed"] for v in p.values()) for p in scored)
        lines.append(f"| {' '.join(key)} | {len(scored)} | {first}/{len(scored)} | "
                     f"{executed}/{len(scored)} | " + " | ".join(cols) + " |")  # fmt: skip
    return lines


def report(records: list[dict], args, compare: list[dict]) -> str:
    model = records[0]["model"] if records else args.model
    rows = {r["id"]: r for r in load_jsonl(args.set)}
    lines = [
        f"# {args.out.name}: {args.set.name} uçtan uca, {model}",
        "",
        f"Ollama seçenekleri: `{json.dumps(records[0]['options'], sort_keys=True)}`. Kurulum "
        f"{', '.join(args.setups)}, {args.repeats} tekrar; analiz tarihi soru satırından. "
        'Tanımlar: `eval/run_open_eval.py`, docs/evaluation.md "router_set_v3 uçtan uca". Golden '
        "yok: kanıt tamlığı ve doğru araç/parametre ölçülmez. Günlükler `logs/<analysis_id>`.",
        "",
        "## Özet (dil)",
        "",
    ]
    by_lang = {(model, lang): [r for r in records if r["lang"] == lang] for lang in ("tr", "en")}
    by_lang[(model, "tümü")] = records
    if compare:
        other = compare[0]["model"]
        by_lang = {**{(other, lang): [r for r in compare if r["lang"] == lang]
                      for lang in ("tr", "en")}, (other, "tümü"): compare, **by_lang}  # fmt: skip
    lines += table(by_lang, ("Model", "Dil"))
    lines += ["", "## Parametre uyumu (ilk çağrı / çalışan çağrı)", ""]
    lines += param_table(
        {**({(compare[0]["model"],): compare} if compare else {}), (model,): records}
    )
    lines += ["", "## Soru başına", ""]
    per = defaultdict(list)
    for r in records:
        per[(r["question_id"], r["lang"], rows[r["question_id"]]["spec"])].append(r)
    lines += table(per, ("Soru", "Dil", "Beklenen"))
    lines += ["", "## Ayrıntı (router, etiket, ihlal)", ""]
    for (qid, _, spec), recs in per.items():
        s = recs[0]["score"]
        flags = sorted({f for r in recs for f in (
            [f"desteksiz {r['score']['unsupported']}"] if r["score"]["unsupported"] else [])
            + ([f"hatalı {r['score']['invalid_codes']}"] if r["score"]["invalid_calls"] else [])
            + ([f"yasak {r['score']['label_forbidden']}"] if r["score"]["label_forbidden"] else [])
            + ([f"must_not {r['score']['must_not']}"] if r["score"]["must_not"] else [])
            + ([f"look-ahead {r['score']['look_ahead']}"] if r["score"]["look_ahead"] else [])
            + ([f"başarısız {r['score']['failed_states']}"] if r["score"]["failed_states"] else [])
            + [f"param {k}: ilk {'✓' if v['first'] else '✗'} / çalışan "
               f"{'✓' if v['executed'] else '✗'}" for k, v in r["score"].get("params", {}).items()]
        })  # fmt: skip
        lines.append(
            f"- {qid} ({spec}): router {s['route_type']}"
            + (f" (plan desteklemiyor: {s['unsupported_plan']})" if s["unsupported_plan"] else "")
            + f"; gate {sorted({r['score']['gate'] for r in recs})}; etiket "
            f"{sorted({json.dumps(r['score']['labels']) for r in recs})}"
            + (f"; {'; '.join(flags)}" if flags else "")
        )
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", type=Path, default=HERE / "router_set_v3.jsonl")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", default=None, help=f"Ollama modeli (varsayılan {DEFAULT_MODEL})")
    parser.add_argument("--base", action="store_true", help=f"temel model ({BASE_MODEL})")
    parser.add_argument("--num-ctx", type=int, default=16384)
    parser.add_argument("--setups", nargs="+", default=["D"])
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--questions", nargs="+", help="yalnız bu kimlikler (duman testi)")
    parser.add_argument("--compare", type=Path, help="yan yana özet için başka koşunun raw.jsonl'i")
    parser.add_argument("--rebuild", action="store_true")
    parser.add_argument("--resume", action="store_true", help="raw.jsonl'deki kayıtları atla")
    parser.add_argument("--format", dest="fmt", default=None,
                        help="harness biçimi (varsayılan: modelin biçimi)")  # fmt: skip
    args = parser.parse_args()
    if args.base and args.model:
        parser.error("--base ve --model birlikte verilmez")
    args.model = BASE_MODEL if args.base else (args.model or DEFAULT_MODEL)
    args.fmt = resolve_format(args.model, args.fmt)
    args.out.mkdir(parents=True, exist_ok=True)
    if args.rebuild:
        records = rescore_params(load_jsonl(args.out / "raw.jsonl"), load_jsonl(args.set))
        (args.out / "raw.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records),
            encoding="utf-8",
            newline="\n",
        )
    else:
        records = run_all(args)
    compare = load_jsonl(args.compare) if args.compare else []
    (args.out / "report.md").write_text(report(records, args, compare), encoding="utf-8",
                                        newline="\n")  # fmt: skip
    print(f"Rapor: {args.out / 'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
