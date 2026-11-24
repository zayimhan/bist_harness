"""Şablon eşleşme testi (docs/harness_design.md §10.3): Unsloth/HF render'ı == Ollama çalışma anı.

    python finetune/check_template.py --tokenizer <HF klasörü veya Qwen/Qwen3-4B-Instruct-2507>

Gereksinim (henüz bağımlılık değil, onay bekliyor): jinja2, transformers (tokenizers), Ollama
çalışıyor. Girdi: S1 altın konuşması (tests/golden/harness_fmt_v1_s1.json); her karar noktası için
bağlam = messages[:index], tools = o turun alt kümesi, add_generation_prompt=True.

Karar noktası başına üç ölçüm:
  1. HF: tokenizer.apply_chat_template(..., tokenize=True) token sayısı (eğitimde kullanılacak).
  2. Jinja: kayıtlı GGUF şablonu (finetune/templates/*.jinja) jinja2 ile render; HF render'ıyla
     bayt bayt aynı mı.
  3. Ollama: /api/chat (aynı messages + tools, num_predict=1) prompt_eval_count ve /api/generate
     raw=true (HF render metni) prompt_eval_count; ikisi ve HF sayısı birebir eşit olmalı.
     Ek: temperature=0, seed=0, num_predict=64 açgözlü çıktılar aynı olmalı.
Eşit değilse render edilmiş metinler yan yana yazılır (finetune/template_check/).

<think> bloğu: Jinja şablonu son kullanıcı mesajından sonraki son assistant turuna önek ekler.
Eğitim örneğinde hedef tur dahil render edilir (add_generation_prompt=False, hedef son mesaj);
çıkarımda üretim istemi (add_generation_prompt=True) render edilir. Test ikisinin hedef turdan
önceki önekinin aynı olduğunu da denetler: eğitim render'ı = çıkarım render'ı + hedef metni.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = "qwen3:4b-instruct-2507-q4_K_M"
TEMPLATE = ROOT / "finetune/templates/qwen3-4b-instruct-2507.gguf_chat_template.jinja"
GOLDEN = ROOT / "tests/golden/harness_fmt_v1_s1.json"
OUT = ROOT / "finetune/template_check"


def ollama(path: str, body: dict) -> dict:
    req = urllib.request.Request(
        f"http://localhost:11434{path}",
        json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read())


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
    args = parser.parse_args(argv)
    tokenizer = AutoTokenizer.from_pretrained(args.tokenizer)
    template_text = TEMPLATE.read_text(encoding="utf-8")
    same_template = tokenizer.chat_template.strip() == template_text.strip()
    env = jinja2.Environment(trim_blocks=True, lstrip_blocks=True)
    env.filters["tojson"] = lambda v, **_: json.dumps(v, ensure_ascii=False)
    conversation = json.loads(GOLDEN.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    rows, ok = [], same_template
    for d in conversation["decisions"]:
        context = conversation["messages"][: d["index"]]
        target = conversation["messages"][d["index"]]
        tools = schemas(d["tools"]) or None
        rendered = tokenizer.apply_chat_template(
            hf_messages(context), tools=tools, tokenize=False, add_generation_prompt=True
        )
        trained = tokenizer.apply_chat_template(
            hf_messages([*context, target]), tools=tools, tokenize=False
        )
        jinja_render = env.from_string(template_text).render(
            messages=hf_messages(context), tools=tools, add_generation_prompt=True
        )
        n_hf = len(tokenizer(rendered, add_special_tokens=False)["input_ids"])
        chat = ollama(
            "/api/chat",
            {"model": MODEL, "messages": context, "tools": tools or [], "stream": False,
             "options": {"num_predict": 64, "temperature": 0, "seed": 0}},
        )  # fmt: skip
        raw = ollama(
            "/api/generate",
            {"model": MODEL, "prompt": rendered, "raw": True, "stream": False,
             "options": {"num_predict": 64, "temperature": 0, "seed": 0}},
        )  # fmt: skip
        row = {
            "state": d["state"],
            "hf_tokens": n_hf,
            "ollama_chat_prompt_eval_count": chat.get("prompt_eval_count"),
            "ollama_raw_prompt_eval_count": raw.get("prompt_eval_count"),
            "jinja_equals_hf": jinja_render == rendered,
            "train_prefix_equals_inference": trained.startswith(rendered),
            "greedy_equal": chat["message"].get("content") == raw.get("response"),
        }
        row["ok"] = (
            n_hf == row["ollama_chat_prompt_eval_count"] == row["ollama_raw_prompt_eval_count"]
            and row["jinja_equals_hf"]
            and row["train_prefix_equals_inference"]
        )
        ok &= row["ok"]
        rows.append(row)
        if not row["ok"]:
            stem = OUT / f"{d['index']:02d}_{d['state']}"
            stem.with_suffix(".hf.txt").write_text(rendered, encoding="utf-8")
            stem.with_suffix(".train.txt").write_text(trained, encoding="utf-8")
            stem.with_suffix(".jinja.txt").write_text(jinja_render, encoding="utf-8")
    report = {"hf_template_equals_ollama_gguf": same_template, "decisions": rows, "ok": ok}
    (OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), "utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
