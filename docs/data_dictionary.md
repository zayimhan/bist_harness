# Veri sözlüğü

Her veri seti indirildikçe bu dosyaya eklenir. Tarih alanları `YYYY-MM-DD`,
saat dilimi yok (İstanbul işlem günü).

## Fiyatlar — `data/raw/prices/<SEMBOL>.parquet`

Kaynak: Yahoo Finance (`yfinance`). Üretici: `python -m bist.pipeline.prices`.
Okuyucu: `bist.datastore.load_prices` (`rebase_at`: `adj_close`'u verilen günün gerçek
kapanışına bazlar; fiyat seviyesi kullanan araçlar `as_of` ile çağırır, [levels.md](levels.md)). Kapsam: 30 hisse (`UNIVERSE`), 4 sepet hissesi
(`PEER_ONLY`) ve 3 endeks (XU100, XBANK, XUSIN), 2024-01-01 – 2026-09-10 (672 işlem günü).

### Sepet hisseleri (`config.PEER_ONLY`)

GARAN, ISCTR, YKBNK (banka) ve SAHOL (holding) **analiz evreni değildir**: model bunlar
hakkında soru cevaplamaz. Peer grubunun medyan getirisine katkı vermeleri için fiyatları ve
temettü/bölünme listeleri indirilir; aynı okuma düzeltmeleri uygulanır. İşlem takvimini ve
çalışma evrenini etkilemezler. **Mali tabloları (2026-11-28'den itibaren) vardır:** sektör
sorusunda en çok geride kalan bir sepet hissesi olduğunda (BANKA'da çoğunlukla) temel veri
adımı yapılabilsin diye KAP dosyaları elle indirildi (docs/fundamentals.md "Sepet hisseleri"). Kalite raporu (2026-11-22): dördü de PASS, düzeltme yok.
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

Kaynak: TCMB "PPK Toplantı Kararları" basın duyuruları (`DUY20xx-nn`, tcmb.gov.tr), her
duyuru bir kez okunup elle aktarıldı (2026-11-23). Git'te tutulur, düzenli çekilmez.
Okuyucu: `bist.datastore.policy_rate_decisions(as_of)`.

Kapsam: 2023-12-21 (dönem başında yürürlükteki oranı belirleyen karar) – 2026-10-22, **tüm
PPK kararları** (artış, indirim ve sabit tutma), 29 satır. 2025-03-20 ara toplantıdır (politika
faizi sabit, gecelik borç verme oranı %46'ya çıkarıldı). 2026-10-22 kararı (%36) analiz
tarihinden sonradır; `as_of` kuralı onu gizler.

| Alan | Açıklama |
|---|---|
| `decision_date` | PPK toplantı ve açıklama günü (duyurudaki tarih) |
| `announced_at` | Açıklama zamanı: 14:00. Duyurularda saat yok; TCMB Para Politikası sayfası "PPK'nın aldığı kararlar, toplantının yapıldığı gün saat 14.00'te" açıklanır der |
| `rate` | Bir hafta vadeli repo ihale faiz oranı (%) |
| `change_bp` | Önceki karara göre değişim (baz puan; sabit = 0). Kalite kontrolü oran farkıyla tutarlılığını denetler |
| `source_url` | Kararın basın duyurusu |

- **Point-in-time:** karar 14:00'te açıklanır, BIST 18:00'de kapanır; karar `decision_date`
  günü kapanışında bilinir (`decision_date <= as_of`). Örnek: 10.09.2026 sabit kararı
  (DUY2026-38) `as_of = 2026-09-10`'da görünür.
- **Yürürlük:** okuyucu `effective_date` = karar gününden sonraki iş günü ekler (yeni oran
  ihalelerde ertesi gün uygulanır). Backtest'in nakit getirisi bunu kullanır; önceki dosyadaki
  yürürlük tarihleriyle birebir aynıdır.
- Önceki sürüm (TCMB "1 Hafta Repo" sayfası) yalnız oran değişikliklerini içeriyordu; sabit
  tutma kararları ve son karar tarihi bu yüzden eklendi. 2026 Ocak kararının tarihi duyuruya
  göre 22.01.2026'dır (eski dosyadaki 23.01 yürürlük günüydü).

## KAP mali tabloları — `data/raw/kap/`

Kaynak: KAP "Finansal Tablolar" sekmesi, **elle indirilir** (gerekçe ve kurallar:
[fundamentals.md](fundamentals.md)). Üretici: `python -m bist.pipeline.kap_import`.
Okuyucu: `bist.datastore.fundamental_metrics`. Kapsam: 30 hisse × 11 dönem
(2023_4 … 2026_2), konsolide + solo = 363 dosya.

| Dosya | İçerik | Git'te |
|---|---|---|
| `<dönem>/<KODLAR>_<bildirim>_<yıl>_<periyot>.xls` | KAP'tan indirilen dosya (HTML), adı değiştirilmeden | Hayır |
| `statements.parquet` | Tüm dosyaların ayrıştırılmış uzun tablosu | Hayır (yeniden üretilebilir) |
| `manifest.json` | Dosya başına SHA-256 ve başlık bilgileri | Evet |

Manifest `extra` alanları: `symbol`, `codes` (dosya adındaki tüm kodlar, ör. KRDMA-KRDMB-KRDMD),
`notification_id`, `published_at` (KAP gönderim zamanı, İstanbul saati), `consolidated`,
`unit` (sunum para birimi), `template`, `period_end` (bilançonun cari tarihi; MAVI'de 31 Ocak),
`title_mismatches`. `downloaded_at_utc` dosyanın indirme (değiştirilme) zamanıdır.

### `statements.parquet` kolonları

| Alan | Açıklama |
|---|---|
| `symbol`, `period` | Evren hissesi; KAP dönem kodu `yıl_periyot` (4 = yıllık) |
| `notification_id`, `published_at` | KAP bildirim no ve gönderim zamanı |
| `consolidated`, `template` | Konsolide mi; şablon: `general`, `holding`, `banks`, `insurance` |
| `period_end` | Raporun dönem sonu |
| `section_role`, `statement` | KAP bölüm kodu; tablo türü: `balance`, `off_balance`, `income`, `oci`, `cash_flow` |
| `row`, `label`, `occurrence` | Şablon satırı (taksonomi sürümüyle kayar), Türkçe etiket, aynı etiketin bölüm içindeki sırası |
| `column` | `cari`, `onceki`: akım tablolarında yıl başından kümülatif, bilançoda dönem sonu (onceki = önceki yıl sonu); `cari_3a`, `onceki_3a`: son 3 ay (6/9 aylık K/Z); `bir_onceki`: geçmişe dönük düzeltmede iki yıl önceki bilanço |
| `part` | Bankalarda `TP`, `YP`, `Toplam`; diğerlerinde boş |
| `column_start_date`, `column_end_date` | Sütunun tarih aralığı |
| `value_tl` | Görünen değer × birim ölçeği (TL). Boş hücre `NaN`, "0" = 0 |
| `title_mismatch` | HTML `title` niteliği görünen değerle uyuşmuyor (14 hücre; liste `data/processed/kap_title_mismatches.csv`) |

## Kalem eşleme — `data/reference/kap_items.csv`

Metrik → KAP kalemi eşlemesi (Git'te). Kolonlar: `metric`, `template`, `statement`,
`label`, `occurrence`, `column_kind` (`flow`: K/Z ve nakit akışı; `stock`: bilanço;
`stock_total`: banka bilançosu, `Toplam` alt sütunu), `sign`, `note`. Her metriğin her
dosyada tam bir kez eşleştiği `tests/test_kap_real_data.py` ile denetlenir.

## UMS 29 uygulaması — `data/reference/ias29.csv`

Hisse bazında enflasyon muhasebesi (UMS 29) bilgisi (Git'te). Okuyucu:
`bist.datastore.fundamentals.ias29_applies`. TTM hesabında önceki yılın yıllık değerinin
TÜFE ile taşınıp taşınmayacağını belirler.

| Alan | Açıklama |
|---|---|
| `symbol` | Evren hissesi (30 hissenin hepsi bulunmalı; test denetler) |
| `from_period` | Kuralın geçerli olduğu ilk KAP dönemi (2023_4) |
| `applies` | `True` (uyguluyor), `False` (nominal), boş (belirsiz → TTM NaN) |
| `evidence` | Yıllık raporların karşılaştırma oranları ve TÜFE oranı |

Yöntem ve kanıt tablosu: [fundamentals.md](fundamentals.md#ums-29-kanıtı-datareferenceias29csv).

## Kalite raporları — `data/processed/`

Üretici: `python -m bist.pipeline.quality` (yeniden üretilebilir, Git'e girmez).
Genel durum `config.Gate`: PASS < PASS_WITH_WARNINGS < INVESTIGATE < ANALYSIS_UNSAFE < HARD_BLOCK.

| Dosya | İçerik |
|---|---|
| `quality_summary.csv` | Kontrol başına `status`, uyarı sayısı ve uyarı metinleri |
| `price_quality_report.csv` | Sembol başına fiyat kalitesi ve uygulanan düzeltmeler |
| `integrity_report.csv` | `dataset`, `key`, `state` (`ok` / `missing` / `mismatch`): manifest SHA-256 kontrolü |
| `macro_quality_report.csv` | Seri başına ilk/son ham gözlem, analiz tarihinde bilinen son gözlem, boşluklar, `stale` |
| `fundamentals_coverage.csv` | Hisse x dönem: dosya sayısı, nitelikler, kullanılan bildirim, `available_from`, `visible_at_analysis`, `quality_flags`, `title_mismatches` |
| `reference_checks.csv` | Referans tablosu başına şema/değer kontrolleri (`ok`, `detail`) |
| `kap_title_mismatches.csv` | `title` niteliği görünen değerle uyuşmayan KAP hücreleri (`kap_import` yazar) |
| `ias29_evidence.csv` | UMS 29 kanıt oranları (1.3c analizi; karar `data/reference/ias29.csv`'de) |

Kalite durumu (2026-11-22): **PASS_WITH_WARNINGS**, HARD_BLOCK yok. Uyarılar:
- **Fiyat:**
  - SASA hacmi güvenilmez.
  - TRALT 2025-11-24 eksik: KOZAL → TRALT işlem kodu değişiminin yürürlük günü (Borsa İstanbul
    duyurusu 12.11.2025). Yahoo o gün yer tutucu satır verdi (hacim 0, O=H=L=C önceki kapanış);
    bölünme/bedelsiz yok, fiyat serisi sürekli. 2025-11-25 getirisi iki günlüktür; hafta günü
    testindeki etkisi önemsiz (Kruskal p 3,5e-5 → 4,1e-5). TRALT'ın perşembe etkisi 2024 ve 2025'te
    ayrı ayrı görülür, veri kusuru değildir (2026-11-24 teşhisi).
  - Endekslerde Yahoo kaynaklı eksik günler.
- **KAP:**
  - GUBRF ve MAVI 2026_2 raporları analiz tarihinde görünmüyor.
  - GUBRF'nin UMS 29 durumu belirsiz.
