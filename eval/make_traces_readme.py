"""traces/README.md: sunum provası özeti ve soru-cevap örnekleri (iz kayıtlarından).

    python eval/make_traces_readme.py eval/results/<prova> [--prev eval/results/<önceki prova>]

Girdi: provanın `raw.jsonl`'i (run_harness_eval) ve `traces/<analysis_id>.json` iz kayıtları
(bist-export-trace). Çıktı `traces/README.md`: koşu tablosu, soru-cevap örnekleri (her senaryo ve
dil için 1. tekrarın sorusu, araç çağrıları, parametreleri, tarih aralıkları, zaman damgaları ve
teslim edilen nihai yanıt), tekrarlar arası ve koşular arası farklar, tekrarlanabilirlik notu.
Metin ve sayılar yalnız iz kayıtlarından kopyalanır; hiçbir şey yeniden hesaplanmaz.
"""

# ruff: noqa: E501  (README şablon metinleri: uzun Türkçe cümleler)
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACES = ROOT / "traces"
NUM = re.compile(r"[−-]?\d+(?:[.,]\d+)*")


def load_rows(run: Path) -> list[dict]:
    return [json.loads(x) for x in (run / "raw.jsonl").read_text("utf-8").splitlines() if x]


def trace_of(aid: str) -> dict:
    return json.loads((TRACES / f"{aid}.json").read_text("utf-8"))


def calls(r: dict) -> list:
    return [(c["name"], json.dumps(c.get("arguments"), sort_keys=True, ensure_ascii=False),
             c.get("code")) for c in r["calls"]]  # fmt: skip


def label(r: dict) -> str | None:
    m = re.search(r"(?:Etiket|Label):\s*([A-Z_]+)", r["delivered"])
    return m.group(1) if m else None


def numbers(r: dict) -> list[str]:
    return sorted(set(NUM.findall(r["delivered"])))


def diff(a: dict, b: dict) -> str:
    out = []
    if calls(a) != calls(b):
        out.append("araç çağrıları farklı")
    if label(a) != label(b):
        out.append(f"etiket {label(a)} / {label(b)}")
    na, nb = numbers(a), numbers(b)
    if na != nb:
        out.append(f"sayı kümesi farklı (yalnız 1.: {sorted(set(na) - set(nb))[:6]}; yalnız 2.: "
                   f"{sorted(set(nb) - set(na))[:6]})")  # fmt: skip
    if a["delivered"] != b["delivered"]:
        out.append("metin farklı")
    return "; ".join(out) or "aynı (çağrılar, etiket, sayılar, metin)"


def qa_section(rows: list[dict]) -> list[str]:
    """Her senaryo ve dil için 1. tekrar: süreç özeti ve nihai yanıt (iz kaydından)."""
    lines = ["## Soru-cevap örnekleri (her senaryo ve dil, 1. tekrar)", "",
             "Tam süreç (istemler, tüm mesajlar, araç çıktılarının tam zarfları) ilgili iz kaydı "
             "dosyasındadır; aşağıdaki özet o dosyadan kopyalanmıştır.", ""]  # fmt: skip
    firsts = sorted((r for r in rows if r["repeat"] == 1),
                    key=lambda r: (r["question_id"], r["lang"] != "tr"))  # fmt: skip
    for r in firsts:
        t = trace_of(r["analysis_id"])
        m, o, fa = t["model"], t["ollama_options"]["tool_turns"] or {}, t["final_answer"]
        lines += [
            f"### {r['question_id']} {r['lang'].upper()} — `traces/{r['analysis_id']}.json`", "",
            f"**Soru:** {t['question']}", "",
            f"- Model: {m['name']} (Ollama digest `{(m['ollama_digest'] or '')[:12]}`, GGUF "
            f"`{(m['gguf_sha256'] or '')[:12]}`, LoRA `{(m['lora_adapter_sha256'] or '')[:12]}`); "
            f"temperature {o.get('temperature')}, top_k {o.get('top_k')}, seed {o.get('seed')}, "
            f"num_ctx {o.get('num_ctx')}; harness `{(t['harness']['commit'] or '')[:7]}`, kurulum "
            f"{t['harness']['setup']}, analiz tarihi {t['harness']['as_of']}",
            f"- Zaman: {t['timing']['started_at']} → {t['timing']['finished_at']} (UTC)",
            "- Araç çağrıları:",
        ]  # fmt: skip
        for c in t["tool_calls"]:
            args = json.dumps({k: v for k, v in (c["arguments"] or {}).items() if k != "as_of"},
                              ensure_ascii=False)  # fmt: skip
            status = c["code"] or (c["envelope"] or {}).get("gate", "")
            when = f", {c['started_at']}" if c.get("started_at") else ""
            lines.append(f"  - [{c['source']}] `{c['tool']}` {c['eid'] or '—'} ({status}{when}): "
                         f"`{args}`; tarih aralığı `{json.dumps(c['date_range'])}`")  # fmt: skip
        lines += ["", f"**Nihai yanıt** (delivered_by: {fa['delivered_by']}"
                  f"{', ' + fa['delivered_reason'] if fa['delivered_reason'] else ''}):", "",
                  "```", fa["delivered"].strip(), "```", ""]  # fmt: skip
    return lines


def build(run: Path, prev_run: Path | None) -> str:
    rows = load_rows(run)
    prev = {}
    if prev_run:
        for r in load_rows(prev_run):
            if r["setup"] == "D":
                prev[(r["question_id"], r["lang"], r["repeat"])] = r
    commit = trace_of(rows[0]["analysis_id"])["harness"]["commit"]
    lines = [
        "# Sunum provası iz kayıtları (bist-ft)", "",
        f"Model **bist-ft** (teslim ve canlı test modeli; docs/evaluation.md \"Model seçim kuralı\"), "
        f"harness commit `{commit}` (temiz ağaç), kurulum D (RISK_GATE + doğrulayıcı + tek düzeltme), "
        "Ollama temperature 0, top_k 1, seed 42, num_ctx 16384. Hocanın 5 senaryosu × TR/EN × 2 "
        f"tekrar = {len(rows)} koşu (`eval/questions/sample_v2*.jsonl`, `python "
        f"eval/run_harness_eval.py --setups D --model bist-ft --out {run.as_posix()}`). Her koşunun iz "
        "kaydı `traces/<analysis_id>.json` (`bist-export-trace`, şema docs/trace_schema.md): model ve "
        "sürümü (Ollama digest, GGUF ve LoRA SHA-256, temel model revizyonu), sistem ve kullanıcı "
        "istemi, çağrılan araçlar ve parametreleri, tarih aralıkları, araç çıktıları (tam zarf), nihai "
        "cevap, zaman damgaları, temperature ve seed. Bu dosya `python eval/make_traces_readme.py` ile "
        "iz kayıtlarından üretilir.", "",
        "## Koşular", "",
        "| Senaryo | Dil | Tekrar | analysis_id | Etiket | delivered_by | Süre (s) | Araç çağrıları |",
        "|---|---|---|---|---|---|---|---|",
    ]  # fmt: skip
    for r in sorted(rows, key=lambda r: (r["question_id"], r["lang"], r["repeat"])):
        t = trace_of(r["analysis_id"])
        by, reason = t["final_answer"]["delivered_by"], t["final_answer"]["delivered_reason"]
        tools = ", ".join(c["tool"] + (f" ({c['code']})" if c.get("code") else "")
                          for c in t["tool_calls"] if c["source"] == "model")  # fmt: skip
        lines.append(f"| {r['question_id']} | {r['lang']} | {r['repeat']} | `{r['analysis_id']}` | "
                     f"{label(r)} | {by}{f' ({reason})' if reason else ''} | {r['seconds']} | "
                     f"{tools} |")  # fmt: skip
    lines += ["", *qa_section(rows)]
    keys = sorted({(r["question_id"], r["lang"]) for r in rows})
    pairs = [sorted((r for r in rows if (r["question_id"], r["lang"]) == k), key=lambda r: r["repeat"])
             for k in keys]  # fmt: skip
    lines += ["## İki tekrar arasındaki fark (aynı koşu içinde)", "",
              "| Senaryo | Dil | Fark |", "|---|---|---|"]  # fmt: skip
    lines += [f"| {k[0]} | {k[1]} | {diff(a, b)} |" for k, (a, b) in zip(keys, pairs, strict=True)]
    if prev:
        lines += ["", f"## Ayrı koşular arası: bu prova ile `{prev_run.as_posix()}` (H4 öncesi ilk "
                  "prova, e935f16; aynı model ve Ollama ayarları)", "",
                  "Harness farkı yalnız H4 (ENTITY_MISMATCH sonrası tam düzeltilmiş çağrı satırı); "
                  "diğer farklar ayrı koşular arası model belirlenimsizliğidir.", "",
                  "| Senaryo | Dil | Fark (1. tekrarlar) |", "|---|---|---|"]  # fmt: skip
        for k in keys:
            a = next(r for r in rows if (r["question_id"], r["lang"], r["repeat"]) == (*k, 1))
            if (*k, 1) in prev:
                lines.append(f"| {k[0]} | {k[1]} | {diff(prev[(*k, 1)], a)} |")
    same_calls = sum(calls(a) == calls(b) and label(a) == label(b) for a, b in pairs)
    same_text = sum(a["delivered"] == b["delivered"] for a, b in pairs)
    lines += ["", "## Tekrarlanabilirlik notu", "",
              f"Ayarlar temperature 0, top_k 1, seed 42. Bu provada iki tekrar arasında aynı araç "
              f"çağrıları ve etiket: {same_calls}/{len(pairs)} senaryo-dil; birebir aynı metin: "
              f"{same_text}/{len(pairs)} (fark tablosu yukarıda). Aynı koşu içindeki küçük metin "
              "farkları Ollama'nın toplu işleme ve önbellek durumundan gelebilir. Ayrı koşular arasında "
              "(Ollama yeniden başlatma, GPU durumu) aynı girdide model metni değişebiliyor: 2026-11-30 "
              "ölçümünde S3 TR'de modele giden ilk 15 mesaj önceki ölçümle birebir aynıyken "
              "bist-ft2'nin cevabı farklıydı (docs/evaluation.md \"Harness düzeltmesi sonrası "
              "sonuçlar\"). Sayılar her durumda araç zarflarından gelir ve doğrulayıcı denetler; "
              "değişebilen, modelin cümle kuruluşu ve seçtiği kanıt satırlarıdır.", "",
              "## Harness tarafından teslim edilen koşular", ""]  # fmt: skip
    harness = [
        r for r in rows if trace_of(r["analysis_id"])["final_answer"]["delivered_by"] == "harness"
    ]
    if harness:
        for r in harness:
            reason = trace_of(r["analysis_id"])["final_answer"]["delivered_reason"]
            lines.append(f"- {r['question_id']} {r['lang']} r{r['repeat']} (`{r['analysis_id']}`): "
                         f"{reason}")  # fmt: skip
    else:
        lines.append(f"Yok: {len(rows)} koşunun hepsinde teslim edilen metin modelin cevabıdır "
                     "(`delivered_by: model`).")  # fmt: skip
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="traces/README.md üretimi")
    parser.add_argument("run", type=Path)
    parser.add_argument("--prev", type=Path)
    args = parser.parse_args(argv)
    (TRACES / "README.md").write_text(build(args.run, args.prev), encoding="utf-8", newline="\n")
    # Arayüzün "Hazır örnekler" grubu için dizin: senaryo, dil, tekrar (iz kaydı dosyalarıyla eşleşir).
    rows = sorted(
        load_rows(args.run), key=lambda r: (r["question_id"], r["lang"] != "tr", r["repeat"])
    )
    index = [
        {
            "analysis_id": r["analysis_id"],
            "scenario": r["question_id"],
            "lang": r["lang"],
            "repeat": r["repeat"],
        }
        for r in rows
    ]
    (TRACES / "index.json").write_text(
        json.dumps(index, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"README: {TRACES / 'README.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
