# Veri sözlüğü

Her veri seti indirildikçe bu dosyaya eklenir. Tarih alanları `YYYY-MM-DD`,
saat dilimi yok (İstanbul işlem günü).

## Fiyatlar — `data/raw/prices/<SEMBOL>.parquet`

Kaynak: Yahoo Finance (`yfinance`). Üretici: `python -m bist.pipeline.prices`.
Okuyucu: `bist.datastore.load_prices`. Kapsam: 30 hisse + XU100,
2024-01-01 – 2026-09-10.

| Alan | Tür | Açıklama |
|---|---|---|
| `date` (index) | tarih | İşlem günü |
| `open` | float | Açılış fiyatı (TL) |
| `high` | float | Gün içi en yüksek |
| `low` | float | Gün içi en düşük |
| `close` | float | Kapanış (bölünmeye göre düzeltilmiş, temettüye göre düzeltilmemiş) |
| `adj_close` | float | Temettü ve bölünmeye göre düzeltilmiş kapanış. **Getiri hesaplarında bu kullanılır.** |
| `volume` | float | İşlem adedi (endeks için Yahoo'nun verdiği değer) |

Bilinen riskler: bedelsiz sermaye artırımlarında Yahoo düzeltmesi hatalı olabilir;
`python -m bist.pipeline.quality` ±%10 marjını aşan hareketleri raporlar.
