"""Proje genelindeki sabitler: tarihler, dosya yolları, hisse evreni ve kurallar.

Diğer modüller tarih, hisse listesi ve yol bilgisini yalnızca buradan okur.
Değerler modül içinde kopyalanmaz; her zaman `config.X` olarak erişilir ki
testler tek noktadan değiştirebilsin.
"""

from __future__ import annotations

from pathlib import Path

# --- Tarihler ----------------------------------------------------------------
DATA_START = "2024-01-01"
ANALYSIS_DATE = "2026-09-10"  # Bu tarihten sonraki hiçbir veri kullanılamaz.

# --- Yollar ------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"  # İndirilen, dondurulmuş ham veri
REFERENCE_DIR = DATA_DIR / "reference"  # Elle hazırlanan tablolar (KAP, PPK, FOMC)
PROCESSED_DIR = DATA_DIR / "processed"  # Kalite raporları, türetilmiş tablolar
PRICE_DIR = RAW_DIR / "prices"
MACRO_DIR = RAW_DIR / "macro"
LOG_DIR = ROOT_DIR / "logs"

# --- Çalışma evreni (PDF Bölüm 5) -------------------------------------------
# ticker -> PDF'deki sadeleştirilmiş sektör etiketi
UNIVERSE: dict[str, str] = {
    "ASELS": "Technology / Defense",
    "TUPRS": "Petroleum / Refining",
    "BIMAS": "Retail Trade",
    "THYAO": "Transportation / Airlines",
    "AKBNK": "Banking",
    "KCHOL": "Holding / Investment",
    "EREGL": "Basic Metals / Steel",
    "TCELL": "Telecommunications",
    "CCOLA": "Food & Beverage",
    "MGROS": "Retail Trade",
    "SASA": "Chemicals / Plastics",
    "TRALT": "Mining",
    "FROTO": "Automotive",
    "ENKAI": "Construction",
    "PGSUS": "Transportation / Airlines",
    "MPARK": "Healthcare",
    "EKGYO": "Real Estate Investment Trust",
    "GUBRF": "Chemicals / Fertilizer",
    "TURSG": "Insurance",
    "ENJSA": "Electric Utilities",
    "TTKOM": "Telecommunications",
    "OYAKC": "Cement",
    "AKSEN": "Electric Utilities",
    "ISMEN": "Brokerage / Capital Markets",
    "ARCLK": "Durables / Machinery",
    "ECILC": "Healthcare / Pharmaceuticals",
    "MAVI": "Retail / Apparel",
    "PETKM": "Petrochemicals",
    "TOASO": "Automotive",
    "KRDMD": "Basic Metals / Steel",
}

# Endeks kısa adı -> Yahoo sembolü
INDICES: dict[str, str] = {"XU100": "XU100.IS"}

# --- Karşılaştırma (peer) grupları ------------------------------------------
# PDF etiketlerinde çoğu sektörde tek hisse var; sektör-göreli analiz için
# benzer sektörler birleştirildi. Soruda hisse listesi verilirse o öncelikli.
PEER_GROUPS: dict[str, list[str]] = {
    "RETAIL": ["BIMAS", "MGROS", "MAVI"],
    "AIRLINES": ["THYAO", "PGSUS"],
    "STEEL": ["EREGL", "KRDMD"],
    "TELECOM": ["TCELL", "TTKOM"],
    "AUTOMOTIVE": ["FROTO", "TOASO"],
    "ELECTRIC": ["ENJSA", "AKSEN"],
    "CHEMICALS": ["SASA", "GUBRF", "PETKM"],
    "ENERGY_REFINING": ["TUPRS", "PETKM"],
    "HEALTHCARE": ["MPARK", "ECILC"],
    "FINANCIALS": ["AKBNK", "TURSG", "ISMEN"],
    "INDUSTRIAL": ["ASELS", "ARCLK", "ENKAI", "OYAKC"],
    "CONSUMER_HOLDING": ["KCHOL", "CCOLA", "EKGYO", "TRALT"],
}
MIN_PEER_GROUP_SIZE = 3  # Altı: "peer group too small" uyarısı

# --- Makro seriler ----------------------------------------------------------
# Kısa ad -> EVDS3 seri kodu. 2026-11-22'de `python -m bist.pipeline.evds check`
# ile doğrulandı.
EVDS_SERIES: dict[str, str] = {
    "usdtry": "TP.DK.USD.S.YTL",  # TCMB döviz satış kuru, günlük
    "eurtry": "TP.DK.EUR.S.YTL",
    "cpi_2003": "TP.FG.J0",  # TÜFE (2003=100), aylık; 2025 sonuna kadar
    "cpi_2025": "TP.TUKFIY2025.GENEL",  # TÜFE (2025=100), aylık; 2026'dan itibaren
}
# Kısa ad -> FRED seri kodu (anahtar gerektirmez).
FRED_SERIES: dict[str, str] = {
    "fed_upper": "DFEDTARU",  # Fed politika faizi hedef aralığı üst sınırı
    "fed_lower": "DFEDTARL",  # alt sınır
}
# Makro verilerin indirme başlangıcı: dönem başındaki değeri bilmek için 1 yıl öncesi.
MACRO_START = "2023-01-01"

# --- Kurallar ----------------------------------------------------------------
ALLOWED_ACTIONS = (
    "HOLD",
    "WATCH",
    "INVESTIGATE",
    "POTENTIAL_CATCH_UP_CANDIDATE",
    "TECHNICAL_REVERSAL_CANDIDATE",
    "FUNDAMENTAL_IMPROVEMENT_CANDIDATE",
    "REJECT_SIGNAL",
    "ANALYSIS_UNSAFE",
)
GATE_OUTPUTS = ("PASS", "PASS_WITH_WARNINGS", "INVESTIGATE", "ANALYSIS_UNSAFE", "HARD_BLOCK")

BIST_DAILY_LIMIT = 0.10  # Günlük fiyat marjı ±%10; üstü bölünme/veri hatası şüphesi
TRANSACTION_COST = 0.002  # Tek yön komisyon + kayma varsayımı (%0,2)


def all_symbols() -> list[str]:
    """Evrendeki hisseler ve endeksler (indirme sırasıyla)."""
    return [*UNIVERSE, *INDICES]


def yahoo_symbol(symbol: str) -> str:
    """Kısa adı Yahoo Finance sembolüne çevirir: THYAO -> THYAO.IS."""
    return INDICES.get(symbol, f"{symbol}.IS")


def peer_groups_of(ticker: str) -> list[str]:
    """Hissenin üye olduğu peer gruplarının adları."""
    return [name for name, members in PEER_GROUPS.items() if ticker in members]
