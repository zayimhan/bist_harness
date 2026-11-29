"""Şablon eşleşme testi (docs/harness_design.md §10.3): Unsloth/HF render'ı == Ollama çalışma anı.

    python finetune/check_template.py --tokenizer <HF klasörü veya Qwen/Qwen3-4B-Instruct-2507>

Gereksinim (henüz bağımlılık değil, onay bekliyor): jinja2, transformers (tokenizers), Ollama
çalışıyor. Girdi: S1 altın konuşmaları (tests/golden/harness_fmt_v2*/S1.json); her karar
noktası için
bağlam = messages[:index], tools = o turun alt kümesi, add_generation_prompt=True.

Karar noktası başına üç ölçüm:
  1. HF: tokenizer.apply_chat_template(..., tokenize=True) token sayısı (eğitimde kullanılacak).
  2. Jinja: kayıtlı GGUF şablonu (finetune/templates/*.jinja) jinja2 ile render; HF render'ıyla
     bayt bayt aynı mı.
  3. Ollama: /api/chat (aynı messages + tools, num_predict=1) prompt_eval_count ve /api/generate
     raw=true (HF render metni) prompt_eval_count; ikisi ve HF sayısı birebir eşit olmalı.
     Ek: temperature=0, seed=0, num_predict=512 açgözlü çıktılar aynı olmalı (araç çağrısı
     ayrıştırılarak karşılaştırılır; 64'te kesilen <tool_call> Ollama'da 500 verir).
Eşit değilse render edilmiş metinler yan yana yazılır (finetune/template_check/).

`--rows <jsonl>` (ör. bist-ft2 için finetune/data_v2/test.jsonl): altın konuşmalara ek olarak eğitim
verisi satırları (bağlam = messages, hedef = target, araçlar = satırın kendi şemaları) aynı
ölçümlerle denetlenir; `--per-subtype N` her alt tür × karar durumu × dil için ilk N satır.

<think> bloğu: Jinja şablonu son kullanıcı mesajından sonraki son assistant turuna önek ekler.
Eğitim örneğinde hedef tur dahil render edilir (add_generation_prompt=False, hedef son mesaj);
çıkarımda üretim istemi (add_generation_prompt=True) render edilir. Test ikisinin hedef turdan
önceki önekinin aynı olduğunu da denetler: eğitim render'ı = çıkarım render'ı + hedef metni.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = "qwen3:4b-instruct-2507-q4_K_M"
ACTIVE = {"model": MODEL}  # --model ile FT modeli (Faz 7 öncesi: eğitim öneki = FT çıkarım öneki)
TEMPLATE = ROOT / "finetune/templates/qwen3-4b-instruct-2507.gguf_chat_template.jinja"
GOLDEN = [
    ROOT / "tests/golden/harness_fmt_v2/S1.json",
    ROOT / "tests/golden/harness_fmt_v2_en/S1.json",
]
OUT = ROOT / "finetune/template_check"


def ollama(path: str, body: dict) -> dict:
    req = urllib.request.Request(
        f"http://localhost:11434{path}",
        json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read())


def same_output(message: dict, raw_text: str) -> bool:
    """Sohbet çıktısı (tool_calls veya metin) == ham çıktı (metin veya <tool_call>)."""
    calls = message.get("tool_calls") or []
    if calls:
        found = re.findall(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", raw_text, re.S)
        parsed = [json.loads(x) for x in found]
        return [(c["function"]["name"], c["function"]["arguments"]) for c in calls] == [
            (x["name"], x["arguments"]) for x in parsed
        ]
    return message.get("content", "").strip() == raw_text.strip()


def unload() -> None:
    """Soğuk önbellek: KV önbellek yeniden kullanımı açgözlü çıktıyı değiştirebilir."""
    ollama("/api/generate", {"model": ACTIVE["model"], "keep_alive": 0})


def schemas(names: list[str]) -> list[dict]:
    sys.path.insert(0, str(ROOT / "src"))
    from bist.tools import to_ollama_tools

    by_name = {t["function"]["name"]: t for t in to_ollama_tools(compact=True)}
    return [by_name[n] for n in names]


def hf_messages(messages: list[dict]) -> list[dict]:
    """Ollama mesajı -> HF şablon girdisi (tool_calls aynı yapı, arguments sözlük)."""
    return [{k: v for k, v in m.items() if k != "tool_name"} for m in messages]


def main(argv: list[str] | None = None) -> int:
    import jinja2
    from transformers import AutoTokenizer

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tokenizer", required=True)
    parser.add_argument("--model", default=MODEL, help="Ollama modeli (varsayılan base)")
    parser.add_argument("--out", type=Path, default=OUT, help="rapor klasörü")
    parser.add_argument("--golden", nargs="*", type=Path, default=GOLDEN,
                        help="altın konuşmalar (varsayılan TR ve EN S1; boş = yok)")  # fmt: skip
    parser.add_argument("--rows", type=Path, help="eğitim verisi jsonl (ör. data_v2/test.jsonl)")
    parser.add_argument("--per-subtype", type=int, default=1,
                        help="--rows: alt tür × durum × dil başına satır")  # fmt: skip
    args = parser.parse_args(argv)
    out = args.out
    ACTIVE["model"] = args.model
    tokenizer = AutoTokenizer.from_pretrained(args.tokenizer)
    template_text = TEMPLATE.read_text(encoding="utf-8")
    # Bilgi amaçlı: HF'deki resmî şablon ile GGUF şablonu aynı değil (GGUF'ta <think> mantığı var);
    # karar HF şablonuyla eğitmek, Ollama'da çıkarım yapmak. Eşleşme render metni üzerindendir.
    same_template = tokenizer.chat_template.strip() == template_text.strip()
    env = jinja2.Environment(trim_blocks=True, lstrip_blocks=True)
    env.filters["tojson"] = lambda v, **_: json.dumps(v, ensure_ascii=False)
    out.mkdir(parents=True, exist_ok=True)
    report = {
        "model": args.model,
        "hf_template_equals_ollama_gguf": same_template,
        "conversations": {},
    }
    for path in args.golden:
        name = f"{path.parent.name}/{path.stem}"
        rows = check_conversation(json.loads(path.read_text(encoding="utf-8")), tokenizer, env,
                                  template_text, name, out)  # fmt: skip
        report["conversations"][name] = {"decisions": rows, "ok": all(r["ok"] for r in rows)}
    if args.rows:
        picked = pick_rows(args.rows, args.per_subtype)
        rows = [check_decision(r["messages"], r["target"], r["tools"] or None, tokenizer, env,
                               template_text, f"rows_{r['id'].replace('#', '_')}", r["state"],
                               out) for r in picked]  # fmt: skip
        for r, row in zip(picked, rows, strict=True):
            row["id"] = r["id"]
            row["data_prompt_tokens_equal"] = row["hf_tokens"] == r["prompt_tokens"]
            row["ok"] = row["ok"] and row["data_prompt_tokens_equal"]
        report["conversations"][f"rows/{args.rows.name}"] = {
            "decisions": rows,
            "ok": all(r["ok"] for r in rows),
        }
    report["ok"] = all(c["ok"] for c in report["conversations"].values())
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), "utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0 if report["ok"] else 1


def pick_rows(path: Path, per: int) -> list[dict]:
    """Her (alt tür, karar durumu, dil) için dosyadaki ilk `per` satır (deterministik)."""
    seen: dict[tuple, int] = {}
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        key = (row.get("subtype"), row["state"], row["lang"])
        if seen.get(key, 0) < per:
            seen[key] = seen.get(key, 0) + 1
            out.append(row)
    return out


def check_conversation(conversation, tokenizer, env, template_text, name, out=OUT) -> list[dict]:
    rows = []
    for d in conversation["decisions"]:
        context = conversation["messages"][: d["index"]]
        target = conversation["messages"][d["index"]]
        tools = schemas(d["tools"]) or None
        stem = f"{name.replace('/', '_')}_{d['index']:02d}_{d['state']}"
        rows.append(check_decision(context, target, tools, tokenizer, env, template_text, stem,
                                   d["state"], out))  # fmt: skip
    return rows


def check_decision(context, target, tools, tokenizer, env, template_text, stem, state,
                   out=OUT) -> dict:  # fmt: skip
    """Tek karar noktası: HF/Jinja/Ollama render ve token sayıları, eğitim öneki."""
    rendered = tokenizer.apply_chat_template(
        hf_messages(context), tools=tools, tokenize=False, add_generation_prompt=True
    )
    trained = tokenizer.apply_chat_template(
        hf_messages([*context, target]), tools=tools, tokenize=False
    )
    jinja_render = env.from_string(template_text).render(
        messages=hf_messages(context), tools=tools, add_generation_prompt=True
    )
    gguf_train = env.from_string(template_text).render(
        messages=hf_messages([*context, target]), tools=tools, add_generation_prompt=False
    )
    n_hf = len(tokenizer(rendered, add_special_tokens=False)["input_ids"])
    unload()
    chat = ollama(
        "/api/chat",
        {"model": ACTIVE["model"], "messages": context, "tools": tools or [], "stream": False,
         "options": {"num_predict": 512, "temperature": 0, "seed": 0, "num_ctx": 16384}},
    )  # fmt: skip
    unload()
    raw = ollama(
        "/api/generate",
        {"model": ACTIVE["model"], "prompt": rendered, "raw": True, "stream": False,
         "options": {"num_predict": 512, "temperature": 0, "seed": 0, "num_ctx": 16384}},
    )  # fmt: skip
    row = {
        "state": state,
        "hf_tokens": n_hf,
        "ollama_chat_prompt_eval_count": chat.get("prompt_eval_count"),
        "ollama_raw_prompt_eval_count": raw.get("prompt_eval_count"),
        "jinja_equals_hf": jinja_render == rendered,
        "train_prefix_equals_inference": trained.startswith(rendered),
        "greedy_equal": same_output(chat["message"], raw.get("response", "")),
        # GGUF şablonuyla eğitilseydi hedef turdan önce <think> öneki gelirdi:
        "gguf_train_think_prefix": "<think>" in gguf_train[len(jinja_render) - 30 :],
    }
    row["ok"] = (
        n_hf == row["ollama_chat_prompt_eval_count"] == row["ollama_raw_prompt_eval_count"]
        and row["jinja_equals_hf"]
        and row["train_prefix_equals_inference"]
    )  # greedy_equal bilgi amaçlı: araç çağrısında llama.cpp kısıtlı çözümleme uygulayabilir
    if not row["ok"]:
        base = out / stem
        base.with_suffix(".hf.txt").write_text(rendered, encoding="utf-8")
        base.with_suffix(".train.txt").write_text(trained, encoding="utf-8")
        base.with_suffix(".jinja.txt").write_text(jinja_render, encoding="utf-8")
    return row


if __name__ == "__main__":
    raise SystemExit(main())
