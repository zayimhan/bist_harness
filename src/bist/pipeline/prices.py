"""Günlük fiyat verisini Yahoo Finance'ten indirir ve dondurur.

Kullanım (proje kökünde, .venv etkinken):
    python -m bist.pipeline.prices            # eksik olanları indir
    python -m bist.pipeline.prices --force    # hepsini yeniden indir

Çıktı: data/raw/prices/<SEMBOL>.parquet ve data/raw/prices/manifest.json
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

_YAHOO_COLUMNS = {
    "Open": "open",
    "High": "high",
    "Low": "low",
    "Close": "close",
    "Adj Close": "adj_close",
    "Volume": "volume",
}


def normalize(raw: pd.DataFrame) -> pd.DataFrame:
    """yfinance çıktısını standart biçime getirir ve analiz tarihinde keser.

    - MultiIndex kolonları düzleştirir, kolon adlarını küçük harfe çevirir.
    - Tarihi saat dilimsiz gün başına indirger, tekrarları atar, sıralar.
    - config.ANALYSIS_DATE sonrasını siler (look-ahead koruması).
    """
    frame = raw.copy()
    if isinstance(frame.columns, pd.MultiIndex):
        frame.columns = frame.columns.get_level_values(0)
    frame = frame.rename(columns=_YAHOO_COLUMNS)[list(_YAHOO_COLUMNS.values())]
    frame.index = pd.to_datetime(frame.index).tz_localize(None).normalize()
    frame.index.name = "date"
    frame = frame[~frame.index.duplicated(keep="last")].sort_index()
    return frame.loc[: config.ANALYSIS_DATE]


def download(symbol: str, retries: int = 3) -> pd.DataFrame:
    """Tek sembolü indirir; boş veya hatalı yanıtta birkaç kez yeniden dener."""
    # yfinance'te `end` hariçtir: analiz gününü dahil etmek için bir gün ekliyoruz.
    end_exclusive = (pd.Timestamp(config.ANALYSIS_DATE) + pd.Timedelta(days=1)).date()
    last_error = "boş yanıt"
    for attempt in range(1, retries + 1):
        try:
            raw = yf.download(
                config.yahoo_symbol(symbol),
                start=config.DATA_START,
                end=str(end_exclusive),
                auto_adjust=False,
                actions=False,
                progress=False,
                threads=False,
            )
            if raw is not None and not raw.empty:
                return normalize(raw)
        except Exception as exc:  # ağ hataları kütüphaneye göre değişiyor
            last_error = repr(exc)
        time.sleep(2 * attempt)
    raise RuntimeError(f"{symbol} indirilemedi: {last_error}")


def freeze(symbol: str, frame: pd.DataFrame) -> None:
    """Tabloyu parquet olarak yazar ve manifestte kaydeder."""
    config.PRICE_DIR.mkdir(parents=True, exist_ok=True)
    path = config.PRICE_DIR / f"{symbol}.parquet"
    frame.to_parquet(path)
    record = FileRecord(
        source=f"Yahoo Finance ({config.yahoo_symbol(symbol)}) via yfinance {yf.__version__}",
        rows=len(frame),
        first_date=f"{frame.index.min():%Y-%m-%d}",
        last_date=f"{frame.index.max():%Y-%m-%d}",
        sha256=sha256_of(path),
        downloaded_at_utc=utc_now(),
        extra={},
    )
    update_manifest(
        config.PRICE_DIR,
        symbol,
        record,
        data_start=config.DATA_START,
        analysis_date=config.ANALYSIS_DATE,
    )


def run(force: bool = False) -> list[str]:
    """Tüm evreni indirir. İndirilemeyen sembolleri döndürür."""
    failed: list[str] = []
    for symbol in config.all_symbols():
        if (config.PRICE_DIR / f"{symbol}.parquet").exists() and not force:
            log.info("atlandı (zaten var): %s", symbol)
            continue
        try:
            frame = download(symbol)
        except RuntimeError as exc:
            log.error("%s", exc)
            failed.append(symbol)
            continue
        freeze(symbol, frame)
        log.info(
            "ok: %s %d satır %s..%s",
            symbol,
            len(frame),
            frame.index[0].date(),
            frame.index[-1].date(),
        )
        time.sleep(0.5)  # kaynağı yormamak için
    return failed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--force", action="store_true", help="var olan dosyaları da yeniden indir")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    failed = run(force=args.force)
    if failed:
        log.warning("İndirilemeyenler: %s (komutu tekrar çalıştırın)", ", ".join(failed))


if __name__ == "__main__":
    main()
