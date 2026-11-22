"""Proje genel ayarları: evren, sektörler, tarihler, yollar.

Tüm modüller tarihleri ve hisse listesini BURADAN okur; hiçbir yerde
sabit tarih/hisse yazılmaz (tekrarlanabilirlik).
"""
from pathlib import Path

# --- Tarihler -------------------------------------------------------------
DATA_START = "2024-01-01"
ANALYSIS_DATE = "2026-09-10"      # Bu tarihten sonraki HİÇBİR veri kullanılmaz.

# --- Yollar ---------------------------------------------------------------
ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"            # indirilen ham veriler (dondurulmuş)
PROCESSED_DIR = DATA_DIR / "processed"
LOG_DIR = ROOT / "logs"

# --- Evren (PDF Bölüm 5) ---------------------------------------------------
# ticker -> PDF'deki sadeleştirilmiş sektör etiketi
UNIVERSE = {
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

# --- Karşılaştırma (peer) grupları ----------------------------------------
# PDF etiketlerinde çoğu sektörde tek hisse var; sektör-göreli analiz için
# en az 2 hisse gerekir. Bu yüzden benzer sektörleri birleştiren gruplar
# tanımlıyoruz. Örnek test sorusu "Perakende (BIMAS, MGROS, MAVI)" diyor,
# MAVI'yi bu yüzden perakendeye ekledik.
PEER_GROUPS = {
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
MIN_PEER_GROUP_SIZE = 3   # bunun altı -> "soft warning: peer group too small"

# --- Endeksler -------------------------------------------------------------
INDICES = {"XU100": "XU100.IS"}

# --- Kurallar ---------------------------------------------------------------
ALLOWED_ACTIONS = [
    "HOLD", "WATCH", "INVESTIGATE", "POTENTIAL_CATCH_UP_CANDIDATE",
    "TECHNICAL_REVERSAL_CANDIDATE", "FUNDAMENTAL_IMPROVEMENT_CANDIDATE",
    "REJECT_SIGNAL", "ANALYSIS_UNSAFE",
]
GATE_OUTPUTS = ["PASS", "PASS_WITH_WARNINGS", "INVESTIGATE", "ANALYSIS_UNSAFE", "HARD_BLOCK"]

BIST_DAILY_LIMIT = 0.10   # BIST günlük fiyat marjı ±%10 -> üstü split/veri hatası şüphesi
TRANSACTION_COST = 0.002  # tek yön komisyon+kayma varsayımı (%0.2)


def yahoo_symbol(ticker: str) -> str:
    return INDICES.get(ticker, f"{ticker}.IS")


def peer_groups_of(ticker: str) -> list[str]:
    return [g for g, members in PEER_GROUPS.items() if ticker in members]
