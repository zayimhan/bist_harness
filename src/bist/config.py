"""Proje genelindeki sabitler: tarihler, dosya yolları, hisse evreni ve kurallar.

Diğer modüller tarih, hisse listesi ve yol bilgisini yalnızca buradan okur.
Değerler modül içinde kopyalanmaz; her zaman `config.X` olarak erişilir ki
testler tek noktadan değiştirebilsin.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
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
ACTIONS_DIR = RAW_DIR / "actions"  # Yahoo temettü/bölünme listeleri
KAP_DIR = RAW_DIR / "kap"  # KAP mali tablo dosyaları (elle indirilir) + statements.parquet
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

# Yalnızca sektör sepeti için fiyatı indirilen, evren DIŞI hisseler.
# Analiz evreni değildir: model bunlar hakkında soru cevaplamaz; yalnız peer
# grubunun medyanına katkı verirler.
PEER_ONLY: dict[str, str] = {
    "GARAN": "Banking",
    "ISCTR": "Banking",
    "YKBNK": "Banking",
    "SAHOL": "Holding / Investment",
}

# Endeks kısa adı -> Yahoo sembolü (XBANK, XUSIN Yahoo'da doğrulandı; diğer
# sektör endeksleri Yahoo'da yok).
INDICES: dict[str, str] = {
    "XU100": "XU100.IS",
    "XBANK": "XBANK.IS",
    "XUSIN": "XUSIN.IS",
}

# --- Karşılaştırma (peer) grupları ------------------------------------------
# Gruplar evrendeki sektör etiketlerine göre kurulur; her UNIVERSE hissesi en
# fazla bir gruptadır. Grup benchmark'ı: grubun (hisse hariç) medyan getirisi.
# Grubu olmayan hisseler (ASELS, CCOLA, ENKAI, EKGYO, OYAKC, TRALT, TURSG,
# ISMEN) için sektör-göreli analiz yapılmaz. Soruda liste verilirse o öncelikli.
PEER_GROUPS: dict[str, list[str]] = {
    # Mevduat bankaları; evrende yalnız AKBNK var, sepet PDF örneğindeki bankalarla.
    "BANKA": ["AKBNK", "GARAN", "ISCTR", "YKBNK"],
    # Çok sektörlü büyük holdingler; SAHOL yalnız sepet için.
    "HOLDING": ["KCHOL", "SAHOL"],
    # Gıda ve giyim perakendesi: aynı tüketici talebi ve enflasyon geçişi.
    "PERAKENDE": ["BIMAS", "MGROS", "MAVI"],
    # Petrol türevi girdiye dayalı rafineri, petrokimya, elyaf ve gübre.
    "KIMYA_PETROKIMYA": ["TUPRS", "PETKM", "SASA", "GUBRF"],
    # Otomotiv ve beyaz eşya: ihracat ağırlıklı dayanıklı tüketim üreticileri.
    "OTOMOTIV_DAYANIKLI": ["FROTO", "TOASO", "ARCLK"],
    # Havayolu taşımacılığı: yakıt ve döviz duyarlılığı ortak.
    "HAVAYOLU": ["THYAO", "PGSUS"],
    # Yassı ve uzun çelik üreticileri.
    "DEMIR_CELIK": ["EREGL", "KRDMD"],
    # Mobil ve sabit hat telekom operatörleri.
    "TELEKOM": ["TCELL", "TTKOM"],
    # Elektrik dağıtım/perakende ve üretim şirketleri.
    "ELEKTRIK": ["ENJSA", "AKSEN"],
    # Hastane işletmeciliği ve ilaç.
    "SAGLIK": ["MPARK", "ECILC"],
}
MIN_PEER_GROUP_SIZE = 3  # Altı: "peer group too small" uyarısı

# Grubun sektör endeksi (Yahoo'da varsa); olmayan gruplar ve grubu olmayan
# hisseler DEFAULT_BENCHMARK ile karşılaştırılır.
GROUP_BENCHMARKS: dict[str, str] = {"BANKA": "XBANK"}
DEFAULT_BENCHMARK = "XU100"


# --- Makro seriler ----------------------------------------------------------
class Publication(StrEnum):
    """Bir gözlemin piyasada bilinir hale geldiği an (bkz. bist.datastore.macro)."""

    SAME_DAY = "same_day"  # Gözlem günü ilan edilir (kur, Fed hedef aralığı)
    MONTHLY_CPI = "monthly_cpi"  # TÜİK: ertesi ayın 3'ü, hafta sonu -> pazartesi


@dataclass(frozen=True)
class MacroSeries:
    source: str  # "evds" veya "fred"
    code: str
    publication: Publication
    description: str


# EVDS kodları 2026-11-22'de `python -m bist.pipeline.evds check` ile doğrulandı.
MACRO_SERIES: dict[str, MacroSeries] = {
    "usdtry": MacroSeries(
        "evds", "TP.DK.USD.S.YTL", Publication.SAME_DAY, "TCMB USD/TRY döviz satış kuru"
    ),
    "eurtry": MacroSeries(
        "evds", "TP.DK.EUR.S.YTL", Publication.SAME_DAY, "TCMB EUR/TRY döviz satış kuru"
    ),
    "cpi_2003": MacroSeries(
        "evds", "TP.FG.J0", Publication.MONTHLY_CPI, "TÜFE (2003=100); 2025 sonuna kadar"
    ),
    "cpi_2025": MacroSeries(
        "evds",
        "TP.TUKFIY2025.GENEL",
        Publication.MONTHLY_CPI,
        "TÜFE (2025=100); 2026'dan itibaren resmî",
    ),
    "fed_upper": MacroSeries(
        "fred", "DFEDTARU", Publication.SAME_DAY, "Fed hedef aralığı üst sınırı (%)"
    ),
    "fed_lower": MacroSeries(
        "fred", "DFEDTARL", Publication.SAME_DAY, "Fed hedef aralığı alt sınırı (%)"
    ),
}
# Makro verilerin indirme başlangıcı: dönem başındaki değeri bilmek için 1 yıl öncesi.
MACRO_START = "2023-01-01"


# --- Kurallar ----------------------------------------------------------------
class Action(StrEnum):
    """Modelin verebileceği eğitim amaçlı analitik durumlar (PDF Bölüm 17)."""

    HOLD = "HOLD"
    WATCH = "WATCH"
    INVESTIGATE = "INVESTIGATE"
    POTENTIAL_CATCH_UP_CANDIDATE = "POTENTIAL_CATCH_UP_CANDIDATE"
    TECHNICAL_REVERSAL_CANDIDATE = "TECHNICAL_REVERSAL_CANDIDATE"
    FUNDAMENTAL_IMPROVEMENT_CANDIDATE = "FUNDAMENTAL_IMPROVEMENT_CANDIDATE"
    REJECT_SIGNAL = "REJECT_SIGNAL"
    ANALYSIS_UNSAFE = "ANALYSIS_UNSAFE"


class Gate(StrEnum):
    """Veri kalitesi / risk kapısı çıktıları (PDF Bölüm 26)."""

    PASS = "PASS"
    PASS_WITH_WARNINGS = "PASS_WITH_WARNINGS"
    INVESTIGATE = "INVESTIGATE"
    ANALYSIS_UNSAFE = "ANALYSIS_UNSAFE"
    HARD_BLOCK = "HARD_BLOCK"

    @classmethod
    def worst(cls, statuses) -> Gate:
        """En ağır durum (tanım sırası hafiften ağıra); boşsa PASS."""
        order = list(cls)
        return max((cls(s) for s in statuses), key=order.index, default=cls.PASS)


# Eksik hacim günü bu sayıyı aşarsa hacim analizi güvenilmez (kalite raporu ve araçlar).
VOLUME_UNRELIABLE_DAYS = 20
BIST_DAILY_LIMIT = 0.10  # Günlük fiyat marjı ±%10; üstü bölünme/veri hatası şüphesi
TRANSACTION_COST = 0.002  # Tek yön komisyon + kayma varsayımı (%0,2)


def all_symbols() -> list[str]:
    """Fiyatı indirilen tüm semboller: evren, sepet hisseleri ve endeksler."""
    return [*UNIVERSE, *PEER_ONLY, *INDICES]


def all_stocks() -> list[str]:
    """Fiyatı indirilen hisseler (evren + sepet hisseleri), endeksler hariç."""
    return [*UNIVERSE, *PEER_ONLY]


def yahoo_symbol(symbol: str) -> str:
    """Kısa adı Yahoo Finance sembolüne çevirir: THYAO -> THYAO.IS."""
    return INDICES.get(symbol, f"{symbol}.IS")


def peer_group_of(ticker: str) -> str | None:
    """Hissenin peer grubunun adı; grubu yoksa None."""
    return next((name for name, members in PEER_GROUPS.items() if ticker in members), None)


def benchmark_of(ticker: str) -> str:
    """Hissenin karşılaştırılacağı endeks: grubun sektör endeksi veya DEFAULT_BENCHMARK."""
    group = peer_group_of(ticker)
    return GROUP_BENCHMARKS.get(group, DEFAULT_BENCHMARK) if group else DEFAULT_BENCHMARK
