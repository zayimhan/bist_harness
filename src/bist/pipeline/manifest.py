"""İndirilen dosyaların sürüm kaydı (manifest.json).

Her kaynak klasöründe bir manifest bulunur: dosya başına satır sayısı,
tarih aralığı, SHA-256 özeti, indirme zamanı ve kaynak bilgisi. Böylece
"hangi veriyle çalıştık" sorusu her zaman cevaplanabilir (tekrarlanabilirlik).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

MANIFEST_NAME = "manifest.json"


@dataclass(frozen=True)
class FileRecord:
    """Manifestteki tek bir dosyanın kaydı."""

    source: str
    rows: int
    first_date: str
    last_date: str
    sha256: str
    downloaded_at_utc: str
    extra: dict


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def read_manifest(folder: Path) -> dict:
    path = folder / MANIFEST_NAME
    if not path.exists():
        return {"files": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def update_manifest(folder: Path, key: str, record: FileRecord, **meta: str) -> None:
    """Tek bir dosyanın kaydını ekler/günceller; üst düzey meta alanlarını yazar."""
    manifest = read_manifest(folder)
    manifest.update(meta)
    manifest.setdefault("files", {})[key] = asdict(record)
    (folder / MANIFEST_NAME).write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True), encoding="utf-8"
    )
