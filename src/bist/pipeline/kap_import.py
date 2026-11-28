"""KAP "Finansal Tablolar" sekmesinden elle indirilen dosyaları içe aktarır.

KAP sitesine otomatik istek atılmaz: dosyalar kullanıcı tarafından indirilir
(her dönem bir alt klasör, ör. FinancialTable/2024_1/). Bu adım ağ kullanmaz.

Kullanım:
    python -m bist.pipeline.kap_import <kaynak_klasör>   # kopyala + yeniden ayrıştır
    python -m bist.pipeline.kap_import                   # yalnız data/raw/kap'ı yeniden ayrıştır

Adımlar:
    1. Kaynaktaki her <yıl>_<periyot> klasöründen evren (config.UNIVERSE) ve sepet
       (config.PEER_ONLY; 2026-11-28'den itibaren) hisselerinin dosyaları (konsolide + solo)
       data/raw/kap/<dönem>/ altına adı değişmeden kopyalanır.
    2. data/raw/kap altındaki tüm dosyalar ayrıştırılır (bist.datastore.kap_parser):
       data/raw/kap/statements.parquet (uzun tablo) ve manifest.json yazılır.
    3. `title` niteliği ile görünen değeri uyuşmayan hücreler
       data/processed/kap_title_mismatches.csv dosyasına yazılır (değer olarak görünen kullanılır).
"""

from __future__ import annotations

import argparse
import logging
import re
import shutil
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from bist import config
from bist.datastore.kap_parser import LONG_COLUMNS, KapFileMeta, parse_file_name, parse_kap_file
from bist.pipeline.manifest import MANIFEST_NAME, FileRecord, sha256_of, update_manifest

log = logging.getLogger(__name__)

PERIOD_DIR = re.compile(r"^\d{4}_[1-4]$")
STATEMENTS_FILE = "statements.parquet"
MISMATCH_FILE = "kap_title_mismatches.csv"
SOURCE = "KAP Finansal Tablolar sekmesi (elle indirildi)"
FILE_COLUMNS = [
    "symbol",
    "period",
    "notification_id",
    "published_at",
    "consolidated",
    "template",
    "period_end",
]


def kap_symbols() -> set[str]:
    """Mali tablosu alınan hisseler: evren ve sepet hisseleri (docs/fundamentals.md)."""
    return set(config.UNIVERSE) | set(config.PEER_ONLY)


def symbol_of(file_name: str) -> str | None:
    """Dosya adındaki kodlardan evren ya da sepet hissesi; ikisinde de değilse None.

    Raises:
        ValueError: Bir dosya birden fazla hisseye eşleşirse.
    """
    codes, _, _ = parse_file_name(file_name)
    matches = [code for code in codes if code in kap_symbols()]
    if len(matches) > 1:
        raise ValueError(f"{file_name}: birden fazla hisse {matches}")
    return matches[0] if matches else None


def copy_universe_files(source: Path) -> list[Path]:
    """Kaynak klasörden evren ve sepet dosyalarını data/raw/kap/<dönem>/ altına kopyalar."""
    copied: list[Path] = []
    for period_dir in sorted(p for p in source.iterdir() if PERIOD_DIR.match(p.name)):
        target_dir = config.KAP_DIR / period_dir.name
        target_dir.mkdir(parents=True, exist_ok=True)
        found = set()
        for path in sorted(period_dir.glob("*.xls")):
            symbol = symbol_of(path.name)
            if symbol is None:
                continue
            found.add(symbol)
            target = target_dir / path.name
            shutil.copy2(path, target)  # değiştirilme zamanı korunur (indirme zamanı)
            copied.append(target)
        missing = sorted(kap_symbols() - found)
        if missing:
            log.warning("%s: dosyası olmayan hisseler: %s", period_dir.name, ", ".join(missing))
        log.info("%s: %d dosya kopyalandı", period_dir.name, len(found))
    return copied


def _record(path: Path, meta: KapFileMeta, symbol: str, rows: int) -> FileRecord:
    modified = datetime.fromtimestamp(path.stat().st_mtime, UTC).isoformat(timespec="seconds")
    return FileRecord(
        source=SOURCE,
        rows=rows,
        first_date=f"{meta.period_end:%Y-%m-%d}",
        last_date=f"{meta.period_end:%Y-%m-%d}",
        sha256=sha256_of(path),
        downloaded_at_utc=modified,
        extra={
            "symbol": symbol,
            "codes": list(meta.codes),
            "notification_id": meta.notification_id,
            "published_at": f"{meta.published_at:%Y-%m-%d %H:%M:%S}",
            "consolidated": meta.consolidated,
            "unit": meta.unit,
            "template": meta.template,
            "period_end": f"{meta.period_end:%Y-%m-%d}",
            "title_mismatches": meta.title_mismatches,
        },
    )


def build_statements() -> pd.DataFrame:
    """data/raw/kap altındaki tüm dosyaları ayrıştırır; parquet, manifest ve logu yazar."""
    files = sorted(config.KAP_DIR.glob("*/*.xls"))
    if not files:
        raise FileNotFoundError(f"{config.KAP_DIR} altında KAP dosyası yok")
    (config.KAP_DIR / MANIFEST_NAME).unlink(missing_ok=True)
    frames = []
    for path in files:
        symbol = symbol_of(path.name)
        if symbol is None:
            log.warning("evren ve sepet dışı dosya atlandı: %s", path.name)
            continue
        meta, frame = parse_kap_file(path)
        if meta.period != path.parent.name:
            raise ValueError(f"{path.name}: {path.parent.name} klasöründe ama dönemi {meta.period}")
        frame = frame.assign(
            symbol=symbol,
            period=meta.period,
            notification_id=meta.notification_id,
            published_at=meta.published_at,
            consolidated=meta.consolidated,
            template=meta.template,
            period_end=meta.period_end,
        )
        frames.append(frame[FILE_COLUMNS + LONG_COLUMNS])
        update_manifest(
            config.KAP_DIR,
            f"{meta.period}/{path.name}",
            _record(path, meta, symbol, len(frame)),
            data_start=config.DATA_START,
        )
    statements = pd.concat(frames, ignore_index=True)
    out = config.KAP_DIR / STATEMENTS_FILE
    statements.to_parquet(out, index=False)
    update_manifest(
        config.KAP_DIR,
        STATEMENTS_FILE,
        FileRecord(
            source="bist.pipeline.kap_import (yukarıdaki dosyaların ayrıştırılması)",
            rows=len(statements),
            first_date=f"{statements['period_end'].min():%Y-%m-%d}",
            last_date=f"{statements['period_end'].max():%Y-%m-%d}",
            sha256=sha256_of(out),
            downloaded_at_utc="",
            extra={"files": len(frames)},
        ),
    )
    mismatches = statements[statements["title_mismatch"]]
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    mismatches.to_csv(config.PROCESSED_DIR / MISMATCH_FILE, index=False, encoding="utf-8-sig")
    return statements


def main() -> None:
    parser = argparse.ArgumentParser(description="KAP mali tablo dosyalarını içe aktar")
    parser.add_argument("source", nargs="?", type=Path, help="dönem klasörlerini içeren klasör")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if args.source:
        copy_universe_files(args.source)
    statements = build_statements()
    files = statements.groupby(FILE_COLUMNS[:3]).ngroups
    log.info(
        "%d dosya, %d satır; title uyuşmazlığı %d hücre (%s)",
        files,
        len(statements),
        int(statements["title_mismatch"].sum()),
        config.PROCESSED_DIR / MISMATCH_FILE,
    )


if __name__ == "__main__":
    main()
