"""Colab paketi: finetune/dist/bist_ft_bundle.zip (Drive'a yüklenir; repo özel olduğu için).

    python finetune/pack_colab.py

İçerik: data/{train,val,test}.jsonl, data/manifest.json, templates/ (base GGUF Jinja ve
Modelfile Go şablonu). Notebook açılışta SHA-256'ları manifest ile karşılaştırır.
"""

from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FT = ROOT / "finetune"
DIST = FT / "dist"
FILES = [
    "data/train.jsonl",
    "data/val.jsonl",
    "data/test.jsonl",
    "data/manifest.json",
    "templates/qwen3-4b-instruct-2507.gguf_chat_template.jinja",
    "templates/qwen3-4b-instruct-2507.modelfile_template.gotmpl",
]


def main() -> None:
    DIST.mkdir(exist_ok=True)
    out = DIST / "bist_ft_bundle.zip"
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for rel in FILES:
            z.write(FT / rel, f"bist_ft/{rel}")
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    (DIST / "bist_ft_bundle.sha256").write_text(f"{digest}  bist_ft_bundle.zip\n", "utf-8")
    print(json.dumps({"zip": str(out), "bytes": out.stat().st_size, "sha256": digest}))


if __name__ == "__main__":
    main()
