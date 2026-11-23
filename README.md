# BIST 100 Agentic Financial Analytics Harness (CSE-481)

30 BIST 100 hissesi üzerinde çalışan, deterministik araçları çağıran ve yalnızca
araç çıktısındaki kanıtla konuşan, ince ayarlı ve tamamen yerel çalışan bir
finansal analiz asistanı. Eğitim amaçlıdır; yatırım tavsiyesi vermez.

- Mimari ve katman kuralları: [docs/architecture.md](docs/architecture.md)
- Kod ve commit kuralları: [docs/conventions.md](docs/conventions.md)
- Veri sözlüğü: [docs/data_dictionary.md](docs/data_dictionary.md)
- Mali tablo metrikleri: [docs/fundamentals.md](docs/fundamentals.md)
- Araçlar (zarf, hata kodları, araç listesi): [docs/tools.md](docs/tools.md)
- Teknik indikatörler (formüller, varsayılanlar): [docs/indicators.md](docs/indicators.md)
- Dönüş olayları ve olay çalışması: [docs/events.md](docs/events.md)
- Sektör-göreli güç: [docs/relative.md](docs/relative.md)
- Backtest (zamanlama, maliyet, portföy, uyarılar): [docs/backtest.md](docs/backtest.md)
- Takvim örüntüleri: [docs/patterns.md](docs/patterns.md)

## Kurulum (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[pipeline,llm,dev]"
```

Sonuçları birebir tekrarlamak için kilitli sürümler: `pip install -r requirements-lock.txt`
ardından `pip install -e . --no-deps`.

Proje kökünde bir `.env` dosyası oluşturun (repoya girmez):

```
HF_TOKEN=...
EVDS_API_KEY=...
```

## Veri hazırlığı (internet gerekir, bir kez)

```powershell
python -m bist.pipeline.prices     # fiyatlar: 30 hisse + 4 sepet hissesi + XU100, XBANK, XUSIN
python -m bist.pipeline.actions    # temettü/bölünme listeleri (düzeltmeler için)
python -m bist.pipeline.quality    # Faz 1 kalite raporu (fiyat, bütünlük, makro, KAP, referans)
python -m bist.pipeline.evds check # EVDS3 seri kodlarını doğrula
python -m bist.pipeline.macro      # makro: kur, TÜFE (EVDS3), Fed (FRED)
```

Mali tablolar KAP'ın "Finansal Tablolar" sekmesinden **elle** indirilir (her dönem bir
alt klasör, ör. `FinancialTable\2024_1\`; ayrıntı: [docs/fundamentals.md](docs/fundamentals.md)).
İçe aktarma ağ kullanmaz:

```powershell
python -m bist.pipeline.kap_import C:\Users\<kullanıcı>\Downloads\FinancialTable   # <kullanıcı>'yı değiştir
python -m bist.pipeline.kap_import   # yalnız data/raw/kap'ı yeniden ayrıştır
python -m bist.pipeline.quality      # içe aktarmadan sonra kalite raporunu yenile
```

## Araçları denemek

```powershell
python -c "from bist.tools import call_tool, to_json; print(to_json(call_tool('get_stock_history', {'ticker': 'THYAO', 'start': '2026-06-01'})))"
```

## Geliştirme

```powershell
ruff format . ; ruff check . ; pytest
```

## Klasörler

```
src/bist/
  config.py      tarihler, evren, sepet hisseleri, peer grupları, benchmark, kurallar
  pipeline/      internetten indirme ve dondurma (yalnız veri hazırlığı)
  datastore/     çevrimdışı okuma + analiz tarihi kilidi
  analytics/     saf hesap fonksiyonları (indikatörler, olaylar, göreli güç, backtest, takvim)
  tools/         deterministik analiz araçları (Faz 2)
  harness/       durum makinesi, kapılar, karar günlüğü (Faz 4)
data/            raw/ (dondurulmuş), reference/ (elle), processed/ (türetilmiş)
docs/            mimari, kurallar, veri sözlüğü
tests/           pytest testleri (mimari kuralı dahil)
```
