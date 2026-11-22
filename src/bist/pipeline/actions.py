"""Yahoo Finance temettü ve bölünme listelerini indirir ve dondurur.

Yahoo, fiyat geçmişini indirme gününe göre düzeltir. Analiz tarihinden
SONRA olan bölünme ve temettüler bu yüzden eski fiyatlara da yansır. Bu liste,
bist.datastore.corrections'ın o etkiyi geri alabilmesi için analiz tarihinden
sonrasını da içerir (yalnızca düzeltmeyi geri almak için kullanılır).

Kullanım:
    python -m bist.pipeline.actions            # eksik olanları indir
    python -m bist.pipeline.actions --force

Çıktı: data/raw/actions/<SEMBOL>.parquet (kolonlar: dividend, split) ve manifest.json
"""

from __future__ import annotations

import argparse
import logging
import time

import pandas as pd
import yfinance as yf

from bist import config
from bist.pipeline.manifest import FileRecord, sha256_of, update_manifest, utc_now

log = logging.getLogger(__name__)

COLUMNS = {"Dividends": "dividend", "Stock Splits": "split"}


def normalize(history: pd.DataFrame) -> pd.DataFrame:
    """Yalnız temettü veya bölünme olan günleri tutar; DATA_START öncesini atar."""
    frame = history[list(COLUMNS)].rename(columns=COLUMNS)
    frame.index = pd.to_datetime(frame.index).tz_localize(None).normalize()
    frame.index.name = "date"
    frame = frame[(frame["dividend"] != 0) | (frame["split"] != 0)]
    return frame.loc[config.DATA_START :].sort_index()


def download(symbol: str) -> pd.DataFrame:
    history = yf.Ticker(config.yahoo_symbol(symbol)).history(
        period="max", auto_adjust=False, actions=True
    )
    if history is None or history.empty:
        raise RuntimeError(f"{symbol}: Yahoo boş yanıt döndü")
    return normalize(history)


def freeze(symbol: str, frame: pd.DataFrame) -> None:
    config.ACTIONS_DIR.mkdir(parents=True, exist_ok=True)
    path = config.ACTIONS_DIR / f"{symbol}.parquet"
    frame.to_parquet(path)
    record = FileRecord(
        source=f"Yahoo Finance ({config.yahoo_symbol(symbol)}) via yfinance {yf.__version__}",
        rows=len(frame),
        first_date=f"{frame.index.min():%Y-%m-%d}" if len(frame) else "",
        last_date=f"{frame.index.max():%Y-%m-%d}" if len(frame) else "",
        sha256=sha256_of(path),
        downloaded_at_utc=utc_now(),
        extra={},
    )
    update_manifest(config.ACTIONS_DIR, symbol, record, data_start=config.DATA_START)


def run(force: bool = False) -> list[str]:
    """Evren ve sepet hisseleri için listeleri indirir. İndirilemeyenleri döndürür."""
    failed: list[str] = []
    for symbol in config.all_stocks():
        if (config.ACTIONS_DIR / f"{symbol}.parquet").exists() and not force:
            log.info("atlandı (zaten var): %s", symbol)
            continue
        try:
            frame = download(symbol)
        except Exception as exc:  # ağ hataları kütüphaneye göre değişiyor
            log.error("%s: %r", symbol, exc)
            failed.append(symbol)
            continue
        freeze(symbol, frame)
        after = frame.loc[pd.Timestamp(config.ANALYSIS_DATE) + pd.Timedelta(days=1) :]
        log.info(
            "ok: %s %d olay (%d tanesi analiz tarihinden sonra)", symbol, len(frame), len(after)
        )
        time.sleep(0.5)
    return failed


def main() -> None:
    parser = argparse.ArgumentParser(description="Temettü ve bölünme listelerini indir")
    parser.add_argument("--force", action="store_true", help="var olanları da yeniden indir")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    failed = run(force=args.force)
    if failed:
        log.warning("İndirilemeyenler: %s", ", ".join(failed))


if __name__ == "__main__":
    main()
