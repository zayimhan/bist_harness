"""Dondurulmuş veri setlerinin manifest kayıtlarını okur (kaynak gösterimi için).

Araçlar sonuçlarında hangi dosyayı kullandıklarını SHA-256 özetiyle bildirir.
Manifestler bist.pipeline tarafından yazılır; burada yalnız JSON okunur
(datastore ağ koduna ve pipeline'a bağımlı olamaz).
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from bist import config

MANIFEST_NAME = "manifest.json"
DATASETS = {
    "prices": lambda: config.PRICE_DIR,
    "actions": lambda: config.ACTIONS_DIR,
    "macro": lambda: config.MACRO_DIR,
    "kap": lambda: config.KAP_DIR,
}


@lru_cache(maxsize=8)
def _manifest(folder: Path) -> dict:
    path = folder / MANIFEST_NAME
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8")).get("files", {})


def manifest_sha256(dataset: str, key: str) -> str | None:
    """Veri setinin manifestindeki dosya özeti; kayıt yoksa None.

    Raises:
        KeyError: Bilinmeyen veri seti adı.
    """
    record = _manifest(DATASETS[dataset]()).get(key)
    return record["sha256"] if record else None


def clear_cache() -> None:
    _manifest.cache_clear()
