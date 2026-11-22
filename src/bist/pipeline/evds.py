"""TCMB EVDS3 web servis istemcisi.

EVDS3 kuralları (Ocak 2026'dan beri):
    - Taban adres: https://evds3.tcmb.gov.tr/igmevdsms-dis
    - API anahtarı adreste değil, `key` HTTP başlığında gönderilir.
    - Anahtar proje kökündeki .env dosyasından okunur: EVDS_API_KEY=...

Seri kodlarını doğrulamak için:
    python -m bist.pipeline.evds check
    python -m bist.pipeline.evds check TP.DK.USD.S.YTL TP.FG.J0
"""

from __future__ import annotations

import argparse
import os
import re

import pandas as pd
import requests
from dotenv import load_dotenv

from bist import config

BASE_URL = "https://evds3.tcmb.gov.tr/igmevdsms-dis"
TIMEOUT_SECONDS = 30
_MONTHLY_DATE = re.compile(r"^(\d{4})-(\d{1,2})$")

# `check` komutunun varsayılan olarak denediği kodlar (config'deki seçimler + alternatifler).
CANDIDATE_CODES = [
    *config.EVDS_SERIES.values(),
    "TP.DK.USD.S",
    "TP.DK.EUR.S",
]


class EvdsError(RuntimeError):
    """EVDS'den beklenen veri alınamadı."""


def api_key() -> str:
    load_dotenv(config.ROOT_DIR / ".env")
    key = os.getenv("EVDS_API_KEY")
    if not key:
        raise EvdsError("EVDS_API_KEY bulunamadı: proje kökündeki .env dosyasına ekleyin")
    return key


def _parse_date(text: str) -> pd.Timestamp:
    """EVDS tarihleri: günlük '02-01-2024', aylık '2024-1' (ayın ilk günü olarak)."""
    monthly = _MONTHLY_DATE.match(text)
    if monthly:
        return pd.Timestamp(year=int(monthly[1]), month=int(monthly[2]), day=1)
    return pd.to_datetime(text, format="%d-%m-%Y")


def parse_items(payload: dict, code: str) -> pd.Series:
    """EVDS JSON yanıtını tarih indeksli bir seriye çevirir; boş değerleri atar."""
    column = code.replace(".", "_")
    rows = {
        _parse_date(item["Tarih"]): float(item[column])
        for item in payload.get("items", [])
        if item.get(column) not in (None, "")
    }
    series = pd.Series(rows, name=code, dtype=float).sort_index()
    series.index.name = "date"
    return series


def fetch_series(code: str, start: str, end: str) -> pd.Series:
    """Tek bir EVDS serisini [start, end] aralığı için indirir."""
    start_text = pd.Timestamp(start).strftime("%d-%m-%Y")
    end_text = pd.Timestamp(end).strftime("%d-%m-%Y")
    url = f"{BASE_URL}/series={code}&startDate={start_text}&endDate={end_text}&type=json"
    response = requests.get(url, headers={"key": api_key()}, timeout=TIMEOUT_SECONDS)
    if response.status_code != 200:
        raise EvdsError(f"{code}: HTTP {response.status_code} {response.text[:200]}")
    if "json" not in response.headers.get("Content-Type", ""):
        # Yanlış adres EVDS'nin web sayfasını (HTML) döndürür; sessizce geçmeyelim.
        raise EvdsError(f"{code}: JSON yerine {response.headers.get('Content-Type')} döndü")
    series = parse_items(response.json(), code)
    if series.empty:
        raise EvdsError(f"{code}: veri yok (kod yanlış veya aralık boş)")
    return series


def check(codes: list[str]) -> None:
    """Kodları dener ve her biri için kısa bir özet yazar."""
    for code in codes:
        try:
            series = fetch_series(code, config.MACRO_START, config.ANALYSIS_DATE)
        except (EvdsError, requests.RequestException) as exc:
            print(f"HATA  {code}: {exc}")
            continue
        print(
            f"OK    {code}: {len(series)} gözlem, "
            f"{series.index.min():%Y-%m-%d} .. {series.index.max():%Y-%m-%d}, "
            f"son değer {series.iloc[-1]:,.4f}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="EVDS3 seri kodu kontrolü")
    parser.add_argument("command", choices=["check"])
    parser.add_argument("codes", nargs="*", help="denenecek kodlar (boşsa varsayılanlar)")
    args = parser.parse_args()
    check(args.codes or CANDIDATE_CODES)


if __name__ == "__main__":
    main()
