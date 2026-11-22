# BIST 100 Agentic Financial Analytics Harness (CSE-481)

## Kurulum (Windows, proje klasöründe)
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Adım 1 – Piyasa verisi
```
python -m data_pipeline.fetch_market          # 30 hisse + XU100 indir, dondur
python -m data_pipeline.check_market_quality  # kalite raporu
```
Çıktılar: `data/raw/prices/*.parquet`, `data/raw/prices/manifest.json`,
`data/processed/market_quality_report.csv`

## Klasör yapısı
```
config.py              evren, peer grupları, tarihler, izinli eylemler
data_pipeline/         veri indirme, okuma (look-ahead korumalı), kalite
tools/                 (adım 2) MCP araçları – deterministik hesaplar
harness/               (adım 3) durum makinesi, risk gate, log/replay
finetune/              (adım 4-5) eğitim verisi üretimi, Colab QLoRA notebook
```

## Kurallar
- Analiz tarihi `config.ANALYSIS_DATE` (10.09.2026). Sonrası hiçbir modülde okunamaz.
- Fiyat verisine yalnızca `data_pipeline.market_data.load_prices` ile erişilir.
