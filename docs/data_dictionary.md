# Veri sözlüğü

Her veri seti indirildikçe bu dosyaya eklenir. Tarih alanları `YYYY-MM-DD`,
saat dilimi yok (İstanbul işlem günü).

## Fiyatlar — `data/raw/prices/<SEMBOL>.parquet`

Kaynak: Yahoo Finance (`yfinance`). Üretici: `python -m bist.pipeline.prices`.
Okuyucu: `bist.datastore.load_prices`. Kapsam: 30 hisse + XU100,
2024-01-01 – 2026-09-10 (672 işlem günü).

| Alan | Tür | Açıklama |
|---|---|---|
| `date` (index) | tarih | İşlem günü |
| `open` | float | Açılış fiyatı (TL) |
| `high` | float | Gün içi en yüksek |
| `low` | float | Gün içi en düşük |
| `close` | float | Kapanış (bölünmeye göre düzeltilmiş, temettüye göre düzeltilmemiş) |
| `adj_close` | float | Temettü ve bölünmeye göre düzeltilmiş kapanış. **Getiri hesaplarında bu kullanılır.** |
| `volume` | float | İşlem adedi. Eksikse `NaN` (aşağıya bakın). |

### Okuma sırasında uygulanan düzeltmeler (`bist.datastore.corrections`)

Ham dosyalar indirildiği gibi saklanır; düzeltmeler okuma anında uygulanır ve
`python -m bist.pipeline.quality` raporunun `corrections` sütununda listelenir.

| Kural | Neden | Etkilenen |
|---|---|---|
| Hacmi 0 ve O=H=L=C olan satır atılır | Yahoo'nun işlem verisi olmayan güne koyduğu kopya satır | 2024-04-09 (Ramazan Bayramı arifesi, yarım gün): 9 hisse; TRALT 2025-11-24 |
| Hacmi 0 olan gün `volume = NaN` | Yahoo çok yüksek hacimli günlerde hacmi 0 yazıyor | **SASA: 135 gün** (hacim analizi güvenilmez) |
| `data/reference/corporate_actions.csv` | Yahoo'nun yanlış/eksik bölünme düzeltmesi | CCOLA: 2024-08-01 öncesi fiyatlar /11, hacim ×11 |

### İşlem takvimi (`bist.datastore.trading_calendar`)

Evrendeki hisselerin en az yarısının işlem gördüğü günler. XU100 serisi tek
başına kullanılmaz: Yahoo'da 2024-12-25 ve 2025-12-25 günleri eksik (BIST açıktı).
2024-04-09 yarım günü hisselerde veri olmadığı için takvimde yoktur.

## Kurumsal işlemler — `data/reference/corporate_actions.csv`

Elle doğrulanmış düzeltme tablosu (Git'te tutulur).

| Alan | Açıklama |
|---|---|
| `symbol` | Hisse |
| `apply_before` | Bu tarihten **önceki** satırlar düzeltilir (Yahoo verisinin kırıldığı gün) |
| `ratio` | Fiyatların bölüneceği, hacmin çarpılacağı katsayı |
| `event` | Olayın açıklaması |
| `official_date` | Resmî bölünme/hak kullanım tarihi |
| `note` | Neden `apply_before` ile `official_date` farklı olabilir |
| `source` | Doğrulama kaynağı |
