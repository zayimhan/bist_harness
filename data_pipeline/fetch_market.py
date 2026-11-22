"""1. ADIM: Piyasa verisini indir ve dondur.

Kullanım (proje kök klasöründe):
    python -m data_pipeline.fetch_market

Ne yapar:
- 30 hisse + XU100 için DATA_START .. ANALYSIS_DATE günlük OHLCV indirir.
- Her sembolü data/raw/prices/<TICKER>.parquet olarak kaydeder.
- data/raw/prices/manifest.json içine indirme zamanı, kütüphane sürümü,
  satır sayısı, ilk/son tarih ve dosya SHA-256 özetini yazar.

Neden "dondurma"? Yahoo geçmiş veriyi zaman zaman düzeltir. Testte aynı
soruya aynı cevabı (tekrarlanabilirlik) vermek için bir kez indirip sabit
dosyadan çalışıyoruz. Yeniden indirmek için --force kullan.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timedelta, timezone

import pandas as pd
import yfinance as yf

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
import config  # noqa: E402

PRICE_DIR = config.RAW_DIR / "prices"
COLUMNS = ["open", "high", "low", "close", "adj_close", "volume"]


def _sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download_one(ticker: str, retries: int = 3) -> pd.DataFrame:
    symbol = config.yahoo_symbol(ticker)
    # yfinance'te `end` HARİÇTİR -> analiz gününü dahil etmek için +1 gün
    end_exclusive = (pd.Timestamp(config.ANALYSIS_DATE) + timedelta(days=1)).strftime("%Y-%m-%d")
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            df = yf.download(
                symbol, start=config.DATA_START, end=end_exclusive,
                auto_adjust=False, actions=False, progress=False, threads=False,
            )
            if df is not None and not df.empty:
                break
            last_err = "boş veri"
        except Exception as e:  # ağ hatası vb.
            last_err = repr(e)
        time.sleep(2 * attempt)
    else:
        raise RuntimeError(f"{symbol} indirilemedi: {last_err}")

    # yfinance yeni sürümlerde MultiIndex kolon döndürüyor -> düzleştir
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.rename(columns={
        "Open": "open", "High": "high", "Low": "low", "Close": "close",
        "Adj Close": "adj_close", "Volume": "volume",
    })[COLUMNS]
    df.index = pd.to_datetime(df.index).tz_localize(None).normalize()
    df.index.name = "date"
    df = df[~df.index.duplicated(keep="last")].sort_index()
    # Güvenlik: analiz tarihinden sonrası kesinlikle atılır (look-ahead)
    df = df.loc[: config.ANALYSIS_DATE]
    return df


def main(force: bool = False) -> None:
    PRICE_DIR.mkdir(parents=True, exist_ok=True)
    manifest_path = PRICE_DIR / "manifest.json"
    manifest = json.loads(manifest_path.read_text("utf-8")) if manifest_path.exists() else {}
    manifest.setdefault("files", {})
    manifest["data_start"] = config.DATA_START
    manifest["analysis_date"] = config.ANALYSIS_DATE

    tickers = list(config.UNIVERSE) + list(config.INDICES)
    failed = []
    for t in tickers:
        out = PRICE_DIR / f"{t}.parquet"
        if out.exists() and not force:
            print(f"[atla] {t} zaten var")
            continue
        try:
            df = download_one(t)
        except RuntimeError as e:
            print(f"[HATA] {e}")
            failed.append(t)
            continue
        df.to_parquet(out)
        manifest["files"][t] = {
            "symbol": config.yahoo_symbol(t),
            "rows": int(len(df)),
            "first_date": df.index.min().strftime("%Y-%m-%d"),
            "last_date": df.index.max().strftime("%Y-%m-%d"),
            "sha256": _sha256(out),
            "downloaded_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source": "Yahoo Finance via yfinance",
            "yfinance_version": yf.__version__,
        }
        print(f"[ok]   {t}: {len(df)} satır "
              f"{manifest['files'][t]['first_date']} -> {manifest['files'][t]['last_date']}")
        time.sleep(0.5)  # Yahoo'yu yormayalım

    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), "utf-8")
    print(f"\nManifest: {manifest_path}")
    if failed:
        print(f"İndirilemeyenler: {failed}  -> komutu tekrar çalıştır (var olanları atlar).")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="Var olan dosyaları yeniden indir")
    main(ap.parse_args().force)
