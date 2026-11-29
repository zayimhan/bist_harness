"""Colab/Kaggle paketi (Drive'a veya Kaggle dataset'ine yüklenir; repo özel olduğu için).

    python finetune/pack_colab.py          # bist-ft:  dist/bist_ft_bundle.zip  (data/)
    python finetune/pack_colab.py --v2     # bist-ft2: dist/bist_ft2_bundle.zip (data_v2/)

İçerik: data/{train,val,test}.jsonl, data/manifest.json, templates/ (base GGUF Jinja ve
Modelfile Go şablonu); zip içinde `<ad>/data/...` (v2 verisi de `data/` adıyla). Notebook açılışta
SHA-256'ları manifest ile karşılaştırır.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FT = ROOT / "finetune"
DIST = FT / "dist"
DATA_FILES = ["train.jsonl", "val.jsonl", "test.jsonl", "manifest.json"]
TEMPLATES = [
    "templates/qwen3-4b-instruct-2507.gguf_chat_template.jinja",
    "templates/qwen3-4b-instruct-2507.modelfile_template.gotmpl",
]
BUNDLES = {"v1": ("bist_ft", "data"), "v2": ("bist_ft2", "data_v2")}


def pack(version: str = "v1") -> dict:
    name, data = BUNDLES[version]
    DIST.mkdir(exist_ok=True)
    out = DIST / f"{name}_bundle.zip"
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for f in DATA_FILES:
            z.write(FT / data / f, f"{name}/data/{f}")
        for rel in TEMPLATES:
            z.write(FT / rel, f"{name}/{rel}")
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    (DIST / f"{name}_bundle.sha256").write_text(f"{digest}  {out.name}\n", "utf-8")
    return {"zip": str(out), "bytes": out.stat().st_size, "sha256": digest}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--v2", action="store_true", help="bist-ft2 (finetune/data_v2)")
    args = parser.parse_args()
    print(json.dumps(pack("v2" if args.v2 else "v1")))


if __name__ == "__main__":
    main()
