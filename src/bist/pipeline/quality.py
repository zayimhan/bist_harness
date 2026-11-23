"""Faz 1 veri kalite raporu: fiyatlar + bütünlük, makro, KAP, referans tabloları.

Kullanım:
    python -m bist.pipeline.quality

Çıktılar (data/processed/):
    price_quality_report.csv      fiyat kalitesi (aşağıdaki kurallar)
    integrity_report.csv          manifest SHA-256 kontrolü
    macro_quality_report.csv      makro seriler: son gözlem, bilinen son gözlem, boşluklar
    fundamentals_coverage.csv     hisse x dönem KAP rapor kapsamı ve görünürlük
    reference_checks.csv          data/reference tablolarının şema/değer kontrolleri
    quality_summary.csv           kontrol başına kapı durumu ve uyarılar
Fiyat dışı kontroller: bist.pipeline.checks. Genel durum en ağır config.Gate'tir.

Fiyat kontrolü:

Kontroller (sembol başına, işlem takvimine göre):
    - Eksik / fazla işlem günü
    - Eksik hacim (Yahoo'nun 0 yazdığı günler)
    - OHLC tutarsızlığı
    - |günlük getiri| > BIST ±%10 marjı (düzeltme sonrası kalırsa veri hatası şüphesi)
    - Son tarihin analiz tarihine eşitliği
    - Hisseler için temettü/bölünme listesinin varlığı
Uygulanan düzeltmeler (bkz. bist.datastore.corrections) ayrı sütunda raporlanır.

Durum kuralları: bist.datastore.quality (check_data_quality aracıyla ortak).
"""

from __future__ import annotations

import logging
from dataclasses import asdict

import pandas as pd

from bist import config
from bist.datastore import trading_calendar
from bist.datastore.quality import assess_prices
from bist.pipeline import checks

log = logging.getLogger(__name__)


def build_report() -> pd.DataFrame:
    calendar = trading_calendar()
    return pd.DataFrame([asdict(assess_prices(s, calendar)) for s in config.all_symbols()])


OUTPUTS = {
    "prices": "price_quality_report.csv",
    "integrity": "integrity_report.csv",
    "macro": "macro_quality_report.csv",
    "fundamentals": "fundamentals_coverage.csv",
    "reference": "reference_checks.csv",
}


def price_check() -> checks.CheckResult:
    """Fiyat raporu kontrol sonucu olarak (durum = en ağır sembol durumu)."""
    report = build_report()
    flagged = report[report["status"] != config.Gate.PASS]
    warnings = [f"fiyat {r.symbol}: {r.status} ({r.issues})" for r in flagged.itertuples()]
    return checks.CheckResult("prices", checks.worst(report["status"]), report, warnings)


def run_all() -> list[checks.CheckResult]:
    """Tüm kalite kontrolleri: fiyat + bist.pipeline.checks."""
    return [price_check(), *(check() for check in checks.ALL_CHECKS)]


def summary(results: list[checks.CheckResult]) -> pd.DataFrame:
    """Kontrol başına durum, uyarı sayısı ve uyarı metni."""
    return pd.DataFrame(
        [
            {
                "check": r.name,
                "status": str(r.status),
                "warnings": len(r.warnings),
                "details": " | ".join(r.warnings),
            }
            for r in results
        ]
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    results = run_all()
    out_dir = config.PROCESSED_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    for result in results:
        result.table.to_csv(out_dir / OUTPUTS[result.name], index=False, encoding="utf-8-sig")
    table = summary(results)
    table.to_csv(out_dir / "quality_summary.csv", index=False, encoding="utf-8-sig")
    print(table[["check", "status", "warnings"]].to_string(index=False))
    for result in results:
        for warning in result.warnings:
            print(f"  - {warning}")
    print("Genel durum:", checks.worst([r.status for r in results]))
    log.info("Raporlar: %s", out_dir)


if __name__ == "__main__":
    main()
