# Veri sözlüğü

Her veri seti indirildikçe bu dosyaya eklenir. Tarih alanları `YYYY-MM-DD`,
saat dilimi yok (İstanbul işlem günü).

## Fiyatlar — `data/raw/prices/<SEMBOL>.parquet`

Kaynak: Yahoo Finance (`yfinance`). Üretici: `python -m bist.pipeline.prices`.
Okuyucu: `bist.datastore.load_prices`. Kapsam: 30 hisse (`UNIVERSE`), 4 sepet hissesi
(`PEER_ONLY`) ve 3 endeks (XU100, XBANK, XUSIN), 2024-01-01 – 2026-09-10 (672 işlem günü).

### Sepet hisseleri (`config.PEER_ONLY`)

GARAN, ISCTR, YKBNK (banka) ve SAHOL (holding) **analiz evreni değildir**: model bunlar
hakkında soru cevaplamaz. Yalnızca peer grubunun medyan getirisine katkı vermeleri için
fiyatları ve temettü/bölünme listeleri indirilir; aynı okuma düzeltmeleri uygulanır.
İşlem takvimini etkilemezler. Kalite raporu (2026-11-22): dördü de PASS, düzeltme yok.
ISCTR'nin 2024-02-27 bedelsiz bölünmesi (x2,5) Yahoo'da zaten düzeltilmiş, marj üstü hareket yok.

### Peer grupları ve benchmark kuralı (`config.PEER_GROUPS`, `config.benchmark_of`)

| Grup | Üyeler (*sepet*) | Benchmark |
|---|---|---|
| BANKA | AKBNK, *GARAN*, *ISCTR*, *YKBNK* | XBANK |
| HOLDING | KCHOL, *SAHOL* | XU100 |
| PERAKENDE | BIMAS, MGROS, MAVI | XU100 |
| KIMYA_PETROKIMYA | TUPRS, PETKM, SASA, GUBRF | XU100 |
| OTOMOTIV_DAYANIKLI | FROTO, TOASO, ARCLK | XU100 |
| HAVAYOLU | THYAO, PGSUS | XU100 |
| DEMIR_CELIK | EREGL, KRDMD | XU100 |
| TELEKOM | TCELL, TTKOM | XU100 |
| ELEKTRIK | ENJSA, AKSEN | XU100 |
| SAGLIK | MPARK, ECILC | XU100 |

- Sektör-göreli karşılaştırma: grubun **hisse hariç** medyan getirisi.
- Endeks karşılaştırması: `GROUP_BENCHMARKS` (yalnız BANKA → XBANK), diğerleri `DEFAULT_BENCHMARK` = XU100.
- Grubu olmayan hisseler (ASELS, CCOLA, ENKAI, EKGYO, OYAKC, TRALT, TURSG, ISMEN):
  sektör-göreli analiz yapılmaz, yalnız XU100 ile karşılaştırılır.
- `MIN_PEER_GROUP_SIZE` = 3; 2 üyeli gruplar Faz 2'de "peer group too small" uyarısı alır.
- XUSIN (BIST Sınai) indirilir fakat şimdilik hiçbir grubun benchmark'ı değildir
  (sanayi grupları dar sektörler; ileride bağlam göstergesi olarak kullanılabilir).
- Yahoo'da diğer sektör endeksleri (XHOLD, XGIDA, XTCRT, XULAS, XKMYA, XMANA ...) yok.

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
| Analiz tarihinden sonraki bölünmeler geri alınır | Yahoo, indirme günündeki bölünmeleri tüm geçmişe uygular | `data/raw/actions/` listesine göre |
| `adj_close`, analiz tarihinde `close`'a eşitlenir | Analiz tarihinden sonraki temettüler geçmiş `adj_close` seviyesine yansıyor (look-ahead) | BIMAS, GUBRF, MGROS, TRALT, TUPRS (%0,6–1,8) |

Yeniden bazlama getirileri değiştirmez; yalnızca `adj_close` seviyesini analiz
tarihinde bilinen fiyatla tutarlı yapar.

**Benchmark notu:** XU100 bir fiyat endeksidir (temettü içermez), hisse getirileri
ise temettü dahil `adj_close` ile hesaplanır. Hisse–endeks göreli getirisi bu
yüzden temettü verimi kadar (yıllık birkaç puan) hisse lehine sapar; raporlarda
belirtilmelidir.

### İşlem takvimi (`bist.datastore.trading_calendar`)

Evrendeki hisselerin en az yarısının işlem gördüğü günler. XU100 serisi tek
başına kullanılmaz: Yahoo'da 2024-12-25 ve 2025-12-25 günleri eksik (BIST açıktı).
XBANK ve XUSIN'de bunlara ek olarak 2024-02-19 eksik (XU100'de ve hisselerde var);
üç endekste de 2024-04-09 yarım günü takvim dışı satır olarak bulunur.
Takvim yalnız `UNIVERSE` hisselerinden hesaplanır.
2024-04-09 yarım günü hisselerde veri olmadığı için takvimde yoktur.

## Temettü ve bölünme listeleri — `data/raw/actions/<SEMBOL>.parquet`

Kaynak: Yahoo Finance. Üretici: `python -m bist.pipeline.actions`. Yalnız hisseler
(evren + sepet hisseleri).
2024-01-01'den indirme gününe kadar **analiz tarihinden sonrasını da** içerir;
bu kısım yalnızca Yahoo'nun geçmişe uyguladığı düzeltmeleri geri almak için kullanılır.

| Alan | Açıklama |
|---|---|
| `date` (index) | Hak kullanım / temettü dağıtım günü |
| `dividend` | Hisse başına temettü (TL), yoksa 0 |
| `split` | Bölünme oranı (ör. 2.0 = 1 lot → 2 lot), yoksa 0 |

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

## Makro seriler — `data/raw/macro/<ad>.parquet`

Üretici: `python -m bist.pipeline.macro`. Okuyucu: `bist.datastore.macro`.
Dosyada tek kolon (`value`) vardır; `available_from` (bilginin piyasada
bilindiği ilk gün) okuma sırasında hesaplanır ve `as_of` sorguları buna göre süzülür.

| Ad | Kaynak / kod | Sıklık | Birim | `available_from` |
|---|---|---|---|---|
| `usdtry` | EVDS3 `TP.DK.USD.S.YTL` | Günlük | TL | Aynı gün (TCMB 15:30) |
| `eurtry` | EVDS3 `TP.DK.EUR.S.YTL` | Günlük | TL | Aynı gün |
| `cpi_2003` | EVDS3 `TP.FG.J0` | Aylık (ayın 1'i) | Endeks, 2003=100 | Ertesi ayın 3'ü (hafta sonu → pazartesi) |
| `cpi_2025` | EVDS3 `TP.TUKFIY2025.GENEL` | Aylık | Endeks, 2025=100 | Aynı kural |
| `fed_upper`, `fed_lower` | FRED `DFEDTARU`, `DFEDTARL` | Günlük | Yüzde | Aynı gün |

`bist.datastore.cpi_inflation()` aylık ve yıllık TÜFE değişimini verir:
2025 Aralık'a kadar 2003=100, 2026 Ocak'tan itibaren 2025=100 serisinin aylık
değişimleri zincirlenir.

Doğrulama: hesaplanan yıllık TÜFE resmî açıklamalarla aynı (Ocak 2024 %64,86;
Aralık 2024 %44,38; Aralık 2025 %30,89).

Notlar:
- EVDS günlük kur serileri 2023-01-01 istenmesine rağmen 2023-12-18'den başlıyor;
  analiz dönemi (2024-01-01 sonrası) tam kapsanıyor.
- Ham dosyalarda analiz tarihinden sonra açıklanan gözlemler bulunabilir
  (ör. Eylül 2026 TÜFE, 2026-10'da açıklandı); `available_from` kuralı bunları gizler.

Bilinen sınırlama: TÜFE yayın günü kural ile hesaplanır; resmî tatil
kaymaları modellenmez (en fazla birkaç günlük sapma).

## TCMB politika faizi — `data/reference/policy_rate_decisions.csv`

Kaynak: TCMB "1 Hafta Repo" sayfası (elle aktarıldı, Git'te tutulur).
Okuyucu: `bist.datastore.policy_rate_decisions(as_of)`.

| Alan | Açıklama |
|---|---|
| `effective_date` | Kararın yürürlük tarihi (PPK toplantısının ertesi iş günü; karar bir önceki gün 14:00'te açıklanır, yani bu tarih temkinli bir yayın zamanıdır) |
| `rate` | Bir hafta vadeli repo ihale faiz oranı (%) |
| `note` | Açıklama |
| `source` | Kaynak sayfa |
