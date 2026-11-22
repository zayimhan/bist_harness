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

Durum kuralları:
    HARD_BLOCK         > MAX_MISSING_DAYS eksik gün veya tutarsız OHLC
    INVESTIGATE        düzeltme sonrası hâlâ marj üstü hareket var
    PASS_WITH_WARNINGS diğer uyarılar
    PASS               sorun yok
"""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass

import pandas as pd

from bist import config
from bist.datastore import correction_log, load_prices, trading_calendar
from bist.pipeline import checks

log = logging.getLogger(__name__)

MAX_MISSING_DAYS = 20  # Bunun üstü veriyi kullanılamaz kılar.
VOLUME_UNRELIABLE_DAYS = 20  # Bunun üstünde eksik hacim: hacim analizi güvenilmez.
LIMIT_TOLERANCE = 0.005  # Marj kontrolünde yuvarlama payı.
MAX_LISTED_DATES = 5  # Raporda tek tek yazılacak en fazla tarih.
REBASE_REPORT_THRESHOLD = 1e-6  # Bundan küçük yeniden bazlama raporlanmaz.


@dataclass(frozen=True)
class PriceQuality:
    symbol: str
    status: str
    rows: int
    first_date: str
    last_date: str
    missing_days: int
    extra_days: int
    missing_volume_days: int
    bad_ohlc_rows: int
    limit_breaches: int
    issues: str
    corrections: str


def _format_dates(dates: pd.DatetimeIndex) -> str:
    shown = ", ".join(f"{d:%Y-%m-%d}" for d in dates[:MAX_LISTED_DATES])
    return shown + (" ..." if len(dates) > MAX_LISTED_DATES else "")


def assess(symbol: str, calendar: pd.DatetimeIndex) -> PriceQuality:
    """Tek sembolün temizlenmiş fiyat serisini denetler."""
    frame = load_prices(symbol)
    fixes = correction_log(symbol)
    issues: list[str] = []

    missing = calendar.difference(frame.index)
    extra = frame.index.difference(calendar)
    missing_volume = int(frame["volume"].isna().sum())
    bad_ohlc = int(
        (
            (frame["high"] < frame["low"])
            | (frame["close"] > frame["high"] * 1.001)
            | (frame["close"] < frame["low"] * 0.999)
        ).sum()
    )
    returns = frame["adj_close"].pct_change()
    breaches = returns[returns.abs() > config.BIST_DAILY_LIMIT + LIMIT_TOLERANCE]
    last = frame.index.max()

    if len(missing):
        issues.append(f"eksik gün: {_format_dates(missing)}")
    if len(extra):
        issues.append(f"takvim dışı gün: {_format_dates(extra)}")
    if missing_volume > VOLUME_UNRELIABLE_DAYS:
        issues.append(f"hacim güvenilmez ({missing_volume} gün eksik)")
    elif missing_volume:
        issues.append(f"{missing_volume} gün hacim eksik")
    if bad_ohlc:
        issues.append(f"{bad_ohlc} tutarsız OHLC satırı")
    if len(breaches):
        moves = ", ".join(f"{d:%Y-%m-%d} ({r:+.1%})" for d, r in breaches.items())
        issues.append(f"marj üstü hareket: {moves}")
    if last != pd.Timestamp(config.ANALYSIS_DATE):
        issues.append(f"son tarih {last:%Y-%m-%d}, analiz tarihi değil")
    if symbol not in config.INDICES and not fixes.actions_available:
        issues.append("temettü/bölünme listesi yok: python -m bist.pipeline.actions")

    corrections = list(fixes.corporate_actions)
    if fixes.post_analysis_split_factor != 1.0:
        corrections.append(
            f"analiz sonrası bölünme geri alındı (x{fixes.post_analysis_split_factor:g})"
        )
    if abs(fixes.adj_rebase_factor - 1) > REBASE_REPORT_THRESHOLD:
        corrections.append(f"adj_close yeniden bazlandı (x{fixes.adj_rebase_factor:.4f})")
    if fixes.placeholder_rows_dropped:
        dropped = pd.DatetimeIndex(fixes.placeholder_rows_dropped)
        corrections.append(f"yer tutucu satır atıldı: {_format_dates(dropped)}")

    if len(missing) > MAX_MISSING_DAYS or bad_ohlc:
        status = config.Gate.HARD_BLOCK
    elif len(breaches):
        status = config.Gate.INVESTIGATE
    elif issues:
        status = config.Gate.PASS_WITH_WARNINGS
    else:
        status = config.Gate.PASS

    return PriceQuality(
        symbol=symbol,
        status=str(status),
        rows=len(frame),
        first_date=f"{frame.index.min():%Y-%m-%d}",
        last_date=f"{last:%Y-%m-%d}",
        missing_days=len(missing),
        extra_days=len(extra),
        missing_volume_days=missing_volume,
        bad_ohlc_rows=bad_ohlc,
        limit_breaches=len(breaches),
        issues="; ".join(issues),
        corrections="; ".join(corrections),
    )


def build_report() -> pd.DataFrame:
    calendar = trading_calendar()
    return pd.DataFrame([asdict(assess(s, calendar)) for s in config.all_symbols()])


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
