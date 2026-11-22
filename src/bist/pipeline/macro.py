"""Makro verileri (EVDS3 ve FRED) indirir ve dondurur.

Kullanım (proje kökünde, .venv etkinken):
    python -m bist.pipeline.macro            # eksik olanları indir
    python -m bist.pipeline.macro --force    # hepsini yeniden indir

Çıktı: data/raw/macro/<kısa_ad>.parquet (tek kolon: value) ve manifest.json
Yayın zamanı (available_from) burada değil, okuma sırasında
bist.datastore.macro içinde hesaplanır.
"""

from __future__ import annotations

import argparse
import logging

import pandas as pd
import requests

from bist import config
from bist.pipeline import evds, fred
from bist.pipeline.manifest import FileRecord, sha256_of, update_manifest, utc_now

log = logging.getLogger(__name__)


def _freeze(name: str, series: pd.Series, source: str) -> None:
    config.MACRO_DIR.mkdir(parents=True, exist_ok=True)
    path = config.MACRO_DIR / f"{name}.parquet"
    series = series.loc[: config.ANALYSIS_DATE]
    series.rename("value").to_frame().to_parquet(path)
    record = FileRecord(
        source=source,
        rows=len(series),
        first_date=f"{series.index.min():%Y-%m-%d}",
        last_date=f"{series.index.max():%Y-%m-%d}",
        sha256=sha256_of(path),
        downloaded_at_utc=utc_now(),
        extra={"code": series.name},
    )
    update_manifest(
        config.MACRO_DIR,
        name,
        record,
        macro_start=config.MACRO_START,
        analysis_date=config.ANALYSIS_DATE,
    )


def _sources() -> dict[str, tuple[str, str]]:
    """Kısa ad -> (kaynak, kod)."""
    return {
        **{name: ("evds", code) for name, code in config.EVDS_SERIES.items()},
        **{name: ("fred", code) for name, code in config.FRED_SERIES.items()},
    }


def run(force: bool = False) -> list[str]:
    """Tüm makro serileri indirir. İndirilemeyenlerin adlarını döndürür."""
    fetchers = {"evds": evds.fetch_series, "fred": fred.fetch_series}
    labels = {"evds": "TCMB EVDS3", "fred": "FRED (St. Louis Fed)"}
    failed: list[str] = []
    for name, (source, code) in _sources().items():
        if (config.MACRO_DIR / f"{name}.parquet").exists() and not force:
            log.info("atlandı (zaten var): %s", name)
            continue
        try:
            series = fetchers[source](code, config.MACRO_START, config.ANALYSIS_DATE)
        except (evds.EvdsError, requests.RequestException) as exc:
            log.error("%s (%s): %s", name, code, exc)
            failed.append(name)
            continue
        _freeze(name, series, f"{labels[source]} {code}")
        log.info("ok: %s %d gözlem, son %s", name, len(series), series.index[-1].date())
    return failed


def main() -> None:
    parser = argparse.ArgumentParser(description="Makro verileri indir ve dondur")
    parser.add_argument("--force", action="store_true", help="var olanları da yeniden indir")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    failed = run(force=args.force)
    if failed:
        log.warning("İndirilemeyenler: %s", ", ".join(failed))


if __name__ == "__main__":
    main()
