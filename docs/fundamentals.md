# Temel (mali tablo) metrikler

Kod: `bist.pipeline.kap_import` (içe aktarma), `bist.datastore.kap_parser` (ayrıştırma),
`bist.datastore.fundamentals` (metrikler). Veri yapısı: [data_dictionary.md](data_dictionary.md).

## Kaynak: KAP, elle indirme

- **KAP "Finansal Tablolar" sekmesi** şirketin gönderdiği orijinal raporu ve gönderim
  zamanını verir. Bu, point-in-time analiz için gereken iki bilgidir.
- Dosyalar **elle indirilir**; projede KAP'a otomatik istek atılmaz.
- **İş Yatırım (MaliTablo) kullanılmadı:**
  - Kullanım koşulları robot ve otomatik erişimi ve içeriğin kopyalanmasını yasaklıyor.
  - Değerler point-in-time değil. Her dönem, sonraki raporların enflasyon düzeltmeli
    karşılaştırma rakamıyla güncelleniyor. Örnek: TUPRS 2024/3 hasılatı 228,5 mlr TL
    gösteriliyor; ilk açıklanan değer 165,5 mlr TL. 2025/9 ve 2025/12 değerleri analiz
    tarihinden sonra açıklanan raporlarla güncellenmiş (look-ahead).

## Dosya seçimi

- **Eşleme:** Dosya adındaki kodlar `-` ile bölünür ve evren ya da sepet hissesi aranır
  (`KRDMA-KRDMB-KRDMD` → KRDMD, `ISMEN-IYM` → ISMEN, `ISATR-ISBTR-ISCTR-ISKUR-TIB` → ISCTR,
  `YKB-YKBNK` → YKBNK, `GARAN-TGB` → GARAN). Birden fazla eşleşme hatadır.
- **Konsolide öncelikli:** AKBNK, EKGYO, TURSG ve sepet bankaları (GARAN, ISCTR, YKBNK)
  konsolide ve solo rapor gönderir; konsolide kullanılır. TRALT yalnız solo, SAHOL yalnız
  konsolide rapor verir.
- **Sürümler:** Aynı dönem için birden fazla sürüm varsa, `available_from <= as_of`
  olanların en yenisi seçilir. Düzeltilmiş bir gönderim yalnız kendi `available_from`
  gününden sonra görünür. Elimizdeki dosyalarda düzeltilmiş gönderim yok.
- **Dönem:** KAP dönem kodu (`yıl_periyot`) kullanılır. Dönem sonu bilançonun
  "Cari Dönem" tarihinden okunur; MAVI'nin mali yılı 31 Ocak'ta biter.

## Ayrıştırma kuralları

- **Değer:** Görünen metin kullanılır. HTML `title` niteliği 30 hücrede (14 evren; 16 GARAN solo) bir satır kayık
  geldiği için yalnız uyuşmazlık sayımında kullanılır
  (`data/processed/kap_title_mismatches.csv`).
  - Örnek: GARAN 2025 "Grubun Karı" için `title` 0, görünen 110,6 mlr TL.
- **Birim:** Her dosyanın başlığından okunur: `TL`, `1.000 TL` veya `1.000.000 TL`.
  Aynı hisse dönemden döneme birim değiştirebilir (AKBNK 2026_2, OYAKC 2025_4,
  PGSUS 2026_1).
- **Boş hücre ve sıfır:** Boş hücre kalemin raporlanmadığı anlamına gelir (`NaN`);
  "0" sıfırdır.
- **Kalem anahtarı:** (şablon, tablo türü, etiket, etiketin bölüm içindeki sırası).
  - Satır numarası kullanılmaz: nakit akışı şablonu 2024 ortasında 203 satırdan
    209 satıra çıktı ve satırlar kaydı.
  - Eşleme `data/reference/kap_items.csv` dosyasındadır.

## Aynı rapor sütunu ilkesi ve UMS 29

Sanayi ve holding şirketleri 2023 yıl sonundan itibaren UMS 29 (yüksek enflasyon
muhasebesi) uygular. Her rapor, cari ve önceki dönem sütunlarını raporlama tarihinin
satın alma gücüyle verir. Bu yüzden:

- **Büyüme oranları** aynı raporun `cari` ve `onceki` (veya `cari_3a` ve `onceki_3a`)
  sütunlarından hesaplanır; iki sütun da aynı TL'dedir.
- **Farklı raporlardan alınan değerler** (ör. geçen yılın yıllık raporu) TÜFE oranıyla
  raporlama tarihine taşınır.
- **Bankalar** BDDK kararıyla UMS 29 uygulamaz; değerleri nominaldir. Aynı durum TURSG
  (sigorta) ve geçerli para birimi döviz olan THYAO, PGSUS, EREGL, ENKAI için de veride görülür.
- Hangi şirketin UMS 29 uyguladığı şablondan değil veriden belirlenir (`data/reference/ias29.csv`).

### UMS 29 kanıtı (`data/reference/ias29.csv`)

Yöntem: Her hisse için `X(t yıllık raporu, onceki) / X(t−1 yıllık raporu, cari)` oranı
TÜFE[Ara t] / TÜFE[Ara t−1] ile karşılaştırıldı.
- X = toplam varlık, gelir kalemi (hasılat, net faiz geliri veya brüt prim) ve net kâr; t = 2024 ve 2025.
- MAVI'de dönem sonu Ocak'tır (TÜFE 1,4212 ve 1,3065).
- **Uyguluyor:** Üç orandan en az ikisi TÜFE oranına %0,5 içinde eşit (diğeri yeniden sınıflandırma).
- **Nominal:** Üç oran da 1.
- **Belirsiz:** Diğer durumlar.

| Hisse | Şablon | 2024: varlık / gelir / net kâr (TÜFE 1,4438) | 2025: varlık / gelir / net kâr (TÜFE 1,3089) | Karar |
|---|---|---|---|---|
| ASELS | general | 1,4438 / 1,4438 / 1,4438 | 1,3089 / 1,3089 / 1,3089 | uyguluyor |
| TUPRS | general | 1,4438 / 1,4438 / 1,4438 | 1,3089 / 1,3089 / 1,3089 | uyguluyor |
| BIMAS | general | 1,4438 / 1,4438 / 1,4438 | 1,3089 / 1,3089 / 1,3089 | uyguluyor |
| THYAO | general | 0,9989 / 1,0000 / 1,0000 | 1,0000 / 1,0000 / 1,0000 | nominal |
| AKBNK | banks | 1,0000 / 1,0000 / 1,0000 | 1,0000 / 1,0000 / 1,0000 | nominal |
| KCHOL | holding | 1,4438 / 1,4438 / 1,4977 | 1,3089 / 1,3089 / 1,3086 | uyguluyor |
| EREGL | general | 1,0000 / 1,0000 / 1,0000 | 1,0000 / 1,0000 / 1,0000 | nominal |
| TCELL | holding | 1,4438 / 1,4438 / 1,4438 | 1,3089 / 1,3089 / 1,3089 | uyguluyor |
| CCOLA | general | 1,4438 / 1,4438 / 1,4438 | 1,3089 / 1,3089 / 1,3089 | uyguluyor |
| MGROS | general | 1,4438 / 1,4429 / 1,4438 | 1,3089 / 1,3089 / 1,3089 | uyguluyor |
| SASA | general | 1,4370 / 1,4438 / 1,4438 | 1,3089 / 1,3089 / 1,3089 | uyguluyor |
| TRALT | general | 1,4438 / 1,4438 / 1,4438 | 1,3089 / 1,3089 / 1,3089 | uyguluyor |
| FROTO | general | 1,4438 / 1,4438 / 1,4438 | 1,3089 / 1,3089 / 1,3089 | uyguluyor |
| ENKAI | general | 1,0000 / 1,0000 / 1,0000 | 1,0000 / 1,0000 / 1,0000 | nominal |
| PGSUS | general | 1,0000 / 1,0000 / 1,0000 | 1,0009 / 1,0000 / 1,0000 | nominal |
| MPARK | general | 1,4438 / 1,4438 / 1,4438 | 1,3089 / 1,3089 / 1,3089 | uyguluyor |
| EKGYO | general | 1,4438 / 1,4438 / 1,4438 | 1,3089 / 1,3089 / 1,3089 | uyguluyor |
| GUBRF | general | 1,3918 / 1,4305 / 3,9985 | 1,2126 / 0,8263 / -0,6207 | **belirsiz** |
| TURSG | insurance | 1,0000 / 1,0000 / 1,0000 | 1,0000 / 1,0000 / 1,0000 | nominal |
| ENJSA | general | 1,4438 / 1,4438 / 1,4438 | 1,3089 / 1,3089 / 1,3089 | uyguluyor |
| TTKOM | general | 1,4438 / 1,4438 / 1,4438 | 1,3089 / 1,3089 / 1,3089 | uyguluyor |
| OYAKC | general | 1,4438 / 1,4438 / 1,4438 | 1,3089 / 1,3089 / 1,3089 | uyguluyor |
| AKSEN | general | 1,4438 / 1,4438 / 1,4438 | 1,3089 / 1,3089 / 1,3089 | uyguluyor |
| ISMEN | general | 1,4438 / 1,4073 / 1,4438 | 1,3089 / 1,3089 / 1,3089 | uyguluyor |
| ARCLK | general | 1,4438 / 1,4438 / 2,5440 | 1,3089 / 1,3089 / 1,3089 | uyguluyor |
| ECILC | general | 1,4438 / 1,4438 / 1,4438 | 1,3089 / 1,3089 / 1,3089 | uyguluyor |
| MAVI | general | 1,4212 / 1,4212 / 1,4212 | 1,3065 / 1,3065 / 1,3065 | uyguluyor |
| PETKM | general | 1,4438 / 1,4438 / 1,4438 | 1,2983 / 1,3089 / 1,3089 | uyguluyor |
| TOASO | general | 1,4438 / 1,4438 / 1,4438 | 1,3089 / 1,3089 / 1,3089 | uyguluyor |
| KRDMD | general | 1,4438 / 1,4438 / 1,4438 | 1,3096 / 1,3089 / 1,3089 | uyguluyor |

Sonuçlar:
- **Şablon kuralı çelişiyor.** THYAO, PGSUS, EREGL ve ENKAI "general" şablonunda
  olmalarına rağmen karşılaştırma rakamlarını yeniden düzenlemiyor (oran 1).
  Muhtemel neden: geçerli para birimleri ABD doları, TL tablolar çevrim sonucu.
  Bu yüzden kural hisse bazına taşındı.
- **TURSG (sigorta) nominal**, AKBNK (banka) nominal.
- **Bir kalemde sapma olan hisseler:** KCHOL 2024, ISMEN 2024, ARCLK 2024, MGROS 2024,
  SASA 2024, PETKM 2025 ve KRDMD 2025'te bir kalem karşılaştırmada yeniden sınıflandırılmış;
  diğer iki oran TÜFE ile birebir.
- **GUBRF belirsiz (kullanıcı kararı).** Üç oran da ne TÜFE'ye ne 1'e uyuyor.
  - 2025/06'dan itibaren İran'daki bağlı ortaklık Razi Petrochemical durdurulan faaliyet.
  - İran da yüksek enflasyonlu bir ekonomi.
  - 2025 yıllık raporunda denetçi sınırlı olumlu görüş verdi (KAP bildirim 1590412).
  - `applies` boş. Bu yüzden tüm TTM metrikleri (yıllık dahil), `roe_ttm` ve
    `net_debt_to_ebitda` NaN; `quality_flags` = `ias29_uncertain`.
  - Aynı raporun sütunlarından gelenler hesaplanmaya devam eder: yıl başından marjlar,
    büyümeler, bilanço seviyeleri, net borç.
- Ham kanıt: `data/processed/ias29_evidence.csv`.


## Tanımlar

### Son 12 ay (TTM) ve TÜFE düzeltmesi

```
ttm(x) = cari(x) + önceki_yıl_yıllık(x) × TÜFE[dönem sonu] / TÜFE[önceki yıl sonu] − onceki(x)
```

- `önceki_yıl_yıllık`: Önceki yıllık raporun `cari` değeri.
- `onceki(x)`: Aynı raporun önceki dönem sütunu (zaten raporlama tarihinin TL'si).
- Yıllık raporda `ttm = cari`.
- UMS 29 uygulamayan şirketlerde TÜFE oranı 1'dir.
- Durumu belirsiz olanlarda (GUBRF) yıllık dahil tüm TTM'ler NaN olur: karşılaştırma
  rakamlarına güvenilmez.
- TÜFE: `bist.datastore.cpi_index` (zincirlenmiş endeks, ay başı).

### 4. çeyrek (yaklaşık)

- Yıllık raporda son 3 ay sütunu yoktur. 4. çeyrek `yıllık − 9 aylık` olarak hesaplanır
  ve `q4_approx = True` ile işaretlenir.
- UMS 29 uygulayan şirketlerde iki rapor farklı satın alma gücündedir, bu yüzden değer
  yaklaşıktır.
- 2. ve 3. çeyrek değerleri raporun `cari_3a` sütunundan, 1. çeyrek değeri `cari`
  sütunundan alınır.

### Metrikler

| Grup | Metrik | Tanım |
|---|---|---|
| Sanayi, holding | `revenue_*` | Hasılat (`_ytd`, `_q`, `_ttm`) |
| | `ebitda_ytd`, `ebitda_ttm` | Esas faaliyet kârı + amortisman ve itfa (nakit akışı tablosundaki düzeltme kalemi) |
| | `ebitda_margin` | `ebitda_ytd / revenue_ytd` |
| | `ebitda_margin_prev_year` | Aynı raporun önceki yıl sütunu: `(esas faaliyet kârı + amortisman)_onceki / hasılat_onceki` (UMS 29'da aynı satın alma gücü). Amortisman nakit akış tablosundan gelir ve yalnız kümülatiftir; 2-3. çeyrekte marj yıl başından itibarendir |
| | `net_income_*` | Ana ortaklık payları net kârı |
| | `net_debt` | Kısa vadeli borçlanmalar + uzun vadeli borçlanmaların kısa vadeli kısımları + uzun vadeli borçlanmalar − nakit ve nakit benzerleri |
| | `net_debt_to_ebitda` | `net_debt / ebitda_ttm` (FAVÖK ≤ 0 ise NaN; kiralama dahil) |
| | `lease_liabilities` | Borçlanmaların altındaki "Kiralama İşlemlerinden Borçlar" kalemlerinin toplamı (6 geçiş) |
| | `net_debt_ex_leases` | `net_debt − lease_liabilities` (yalnız seviye; oranı yok) |
| | `roe_ttm` | `net_income_ttm / ortalama(ana ortaklık özkaynağı: cari, önceki yıl sonu)` |
| Banka | `nii_*`, `net_income_*` | Net faiz geliri; grubun kârı (ana ortaklık) |
| | `equity`, `loans`, `deposits` | Bilanço Toplam (TP+YP) sütunu; krediler ilk "Krediler" kalemi |
| | `loan_to_deposit`, `roe_ttm` | `loans / deposits`; ROE yukarıdaki gibi |
| Sigorta | `gwp_*` | Brüt yazılan primler (hayat dışı) |
| | `net_income_*`, `equity`, `cash`, `roe_ttm` | Ana ortaklık net kârı, özsermaye toplamı |
| Hepsi | `*_growth_ytd`, `*_growth_q` | `cari / onceki − 1` (aynı rapor); önceki değer ≤ 0 ise NaN |

### Kiralama yükümlülükleri

Borçlanma kalemleri (kısa vadeli borçlanmalar, uzun vadeli borçlanmaların kısa vadeli
kısımları, uzun vadeli borçlanmalar) KAP taksonomisinde **"Kiralama İşlemlerinden Borçlar"
alt kalemini içerir** (TFRS 16). Net borç bu yüzden kiralama dahildir.

| Hisse (2025 yıl sonu, mn TL) | Kalem | Toplam | Banka kredisi | Kiralama | Diğer |
|---|---|---|---|---|---|
| THYAO | UV borçlanmaların KV kısmı | 92.367 | 6.215 | 86.152 | — |
| THYAO | UV borçlanmalar | 601.817 | 48.993 | 552.824 | — |
| PGSUS | UV borçlanmalar | 186.262 | 5.121 | 161.077 | 20.065 (tahvil) |
| BIMAS | KV borçlanmalar | 13.044 | 871 | 12.173 | — |
| BIMAS | UV borçlanmalar | 39.682 | — | 39.682 | — |
| MGROS | UV borçlanmalar | 25.679 | 677 | 25.001 | — |

Havayolu ve perakende şirketlerinde kiralama borcun büyük kısmıdır.
Örnek: THYAO 2026_2'de net borç 833,9 mlr TL, bunun 742,9 mlr TL'si kiralama.

**Oran neden kiralama dahil?** TFRS 16'da kira ödemeleri faaliyet gideri değildir:
- Kira gideri yerine amortisman (kullanım hakkı varlığı) ve faiz gideri yazılır.
- FAVÖK bu yüzden kira maliyetini içermez.
- Tutarlı oran, borçta da kiralamayı tutan `net_debt / ebitda_ttm`'dir.
- `net_debt_ex_leases` yalnız seviye olarak verilir; kiralama hariç bir FAVÖK
  hesaplanamadığından ona karşılık gelen bir oran yoktur.

**Alt kalem boşsa NaN, sıfır değil.**
- Kiralama kalemi her sanayi/holding dosyasında 6 geçişle bulunur: kısa vadeli, uzun
  vadelinin kısa vadeli kısmı ve uzun vadeli; her biri ilişkili / ilişkili olmayan taraflar.
- 10 şirket (ARCLK, ASELS, EKGYO, ENJSA, ENKAI, GUBRF, KCHOL, KRDMD, TOASO, TUPRS)
  bu alt kalemi hiçbir dönemde doldurmuyor.
- Bu, kiralamaları olmadığı anlamına gelmiyor. Örnek: ASELS 2025 yıl sonunda 14,0 mlr TL
  kullanım hakkı varlığı raporluyor; kira borcu borçlanmaların içinde, ayrıştırılmadan duruyor.
- Bu yüzden boş kalemler toplanmaz: hepsi boşsa `lease_liabilities` ve
  `net_debt_ex_leases` NaN olur. En az bir geçiş doluysa boş geçişler sıfır sayılır.


## Kalite bayrakları (`quality_flags`)

`fundamental_metrics` her dönem için `;` ile ayrılmış bir bayrak metni döndürür
(boş = bayrak yok). Araçlar ve harness bu bayrakları yanıtta uyarı olarak taşımalıdır.

| Bayrak | Anlamı | Etkisi |
|---|---|---|
| `ias29_uncertain` | Hissenin UMS 29 durumu belirsiz (`ias29.csv`'de `applies` boş; şu an GUBRF) | TTM metrikleri, `roe_ttm`, `net_debt_to_ebitda` NaN |
| `q4_approx` | 4. çeyrek değeri `yıllık − 9 aylık` (farklı satın alma gücü) | `*_q` ve `*_growth_q` yaklaşık |
| `holding_ebitda_limited` | Holding şablonu (KCHOL, TCELL): konsolide FAVÖK farklı sektörleri içerir | Sektör şirketleriyle FAVÖK karşılaştırması anlamlı değil |

## Yayın zamanı (`available_from`)

- KAP gönderim zamanı işlem günü 10:00'dan (BIST açılışı) önceyse rapor **o gün**
  kullanılabilir.
- Seans içi, akşam, hafta sonu ve tatil gönderimlerinde rapor **sonraki işlem günü**
  kullanılabilir.
- İşlem takvimi `trading_calendar()`'dan gelir; takvim analiz tarihinde biter, sonrası
  için iş günü varsayılır.
- `as_of` sorgularında yalnız `available_from <= as_of` olan raporlar görünür.
  - **Ön süzme (look-ahead):** `known_statements(as_of)` yayın zamanı `as_of` gününden sonra
    olan satırları hesaptan önce atar; gelecekteki raporlar ne seçime ne TTM'ye girer.
    `as_of`'ta bilinen rapor yoksa boş tablo döner (sonraki raporlara bakılmaz).
  - **Henüz raporlanmamış dönemler:** `unreported_periods(raporlar, as_of)` bilinen son
    raporun dönem sonundan 3'er ay ilerleyerek dönem sonu `as_of`'a kadar geçmiş ama raporu
    bilinmeyen çeyrekleri verir. Yalnız takvime bakılır; gelecekte yayımlanan raporların
    varlığı veya sayısı kullanılmaz.
  - GUBRF ve MAVI 2026_2 raporları Eylül 2026'da (analiz tarihinden sonra) açıklandığı
    için görünmez.
- Gözlem: dosyaların %84'ü 18:00 sonrası gönderilmiş, 72'si 00:00–09:00 arasında,
  5'i hafta sonu; seans içinde gönderim yok.

## Elle doğrulama

| Hisse | Kalem | Bizim değer | Kamuya açık kaynak | Uyum |
|---|---|---|---|---|
| TUPRS | 2025 hasılat | 830,36 mlr TL | 830,35 mlr TL ([Borsa Gündem](https://www.borsagundem.com.tr/tupras-2025-finansal-sonuclarini-acikladi)) | ✓ |
| TUPRS | 2025 net kâr (ana ortaklık) | 29,52 mlr TL | 29.523.183.000 TL ([Paratic](https://paratic.com/tupras-2025-bilancosunu-acikladi-net-kar-yuzde-23-artti/)) | ✓ |
| AKBNK | 2025 net kâr (grubun kârı) | 57,25 mlr TL | 57,224 mlr TL konsolide net kâr ([Ekonomim](https://www.ekonomim.com/sirketler/akbanktan-57-milyar-224-milyon-lira-net-kar-haberi-873011)); 57.254.821 bin TL net dönem kârı ([Borsa Gündem](https://www.borsagundem.com.tr/akbank-2025-4c-bilancosu-aciklandi)) | ✓ (fark azınlık payı, −31 mn TL) |
| THYAO | 2025 hasılat | 955,47 mlr TL | 955,5 mlr TL ([Bloomberg HT](https://www.bloomberght.com/thy-2025-yilini-118-milyar-tl-net-kr-ile-tamamladi-3770960)) | ✓ |
| THYAO | 2025 net kâr | 118,21 mlr TL | 118 milyar 208 milyon TL ([CNBC-e](https://www.cnbce.com/piyasalar/thy-2025-yilini-118-milyar-tl-net-kar-ile-tamamladi-h26173)) | ✓ |
| BIMAS | 2025 hasılat | 721,06 mlr TL | 721.062.506 bin TL ([Finansopia](https://www.finansopia.com/kap-bildirimleri/bim-birlesik-magazalar-bimas-2025-yili-4-ceyrek-bilancosunu-acikladi/)) | ✓ |
| TURSG | 2025 brüt yazılan primler | 147,12 mlr TL | 147,1 mlr TL ([Forbes Türkiye](https://www.forbes.com.tr/ekonomi/turkiye-sigorta-2025-bilancosunu-acikladi-net-kar-19-5-milyar-liraya-yukseldi)) | ✓ |
| TURSG | 2025 net kâr (konsolide) | 19,53 mlr TL | 19 milyar 527 milyon TL ([Forbes Türkiye](https://www.forbes.com.tr/ekonomi/turkiye-sigorta-2025-bilancosunu-acikladi-net-kar-19-5-milyar-liraya-yukseldi)); bazı haberlerdeki 19,43 mlr TL solo rapordur | ✓ |

Not: BİM'in kendi sunumundaki 655,7 mlr TL hasılat KAP tablosundan farklı bir sunumdur;
KAP değeri (721,06 mlr TL) haberlerle aynı.


## Sınırlamalar

- **Kalem eşleme etikete dayanır.** Yeni bir taksonomi sürümü etiketi veya sırayı
  değiştirirse eşleme testi (`test_each_metric_matches_exactly_once_per_file`) bunu
  yakalar.
- **4. çeyrek ve TTM** UMS 29 nedeniyle yaklaşıktır. TÜFE oranı aylık endeksle
  hesaplanır, şirketin kullandığı katsayıyla birebir aynı olmayabilir.
- **Düzeltilmiş gönderimler:** KAP sekmesinin düzeltilmiş gönderimde yalnız son sürümü
  gösterip göstermediği doğrulanmadı. Gösteriyorsa ilk açıklanan değer kaybolur.
- **Holding FAVÖK'ü** sanayi, finans ve enerji iştiraklerini birlikte içerir; sektör
  şirketleriyle karşılaştırılmamalıdır.
- **Sepet hisseleri** (GARAN, ISCTR, YKBNK, SAHOL): mali tablolar 2026-11-28'de eklendi
  (aşağıda "Sepet hisseleri"). Evren değildirler; temel veri araçları yalnız sektör sorusunda
  geride kalanın temel verisi için kullanılır.

## Sepet hisseleri (2026-11-28, kullanıcı kararı)

Gerekçe: router_set_v3 W16 (BANKA) ve W18 (HOLDING) sorularında en çok geride kalan YKBNK ve
SAHOL'du; mali tablo olmadığı için temel veri adımı INSUFFICIENT_DATA verdi ve analiz
ANALYSIS_UNSAFE bitti. Seçenekler (harness ikamesi, "uygulanmadı", veri eklemek) arasından
kullanıcı veriyi eklemeyi seçti; dosyaları KAP "Finansal Tablolar" sekmesinden kendisi indirdi.

- **Dosyalar:** 4 hisse × 11 dönem (2023_4 – 2026_2) = 44 hisse-dönem, 77 `.xls`: bankalar her
  dönem konsolide + solo (3 × 11 × 2 = 66), SAHOL yalnız konsolide (11). Zip'lerdeki PDF ekleri
  içe aktarılmaz. Biçim AKBNK/KCHOL ile aynı (HTML tabanlı `.xls`, şablon banks/holding, aynı
  sütunlar); "Finansal Rapor Gönderim Tarihi" her dosyada var. Hiçbir dönemde solo konsolideden
  önceki bir gün yayımlanmadı (ISCTR'de solo aynı gün dakikalar önce): kullanılan her dönemde
  konsoliddir.
- **Kod:** `kap_import` evren ∪ sepet dosyalarını kopyalar; temel veri araçları ve kalite
  denetimi sepet hissesini okur. Grup sorularında kalite satırı ve FT eğitim bağlamı değişmemeli
  (docs/data_quality.md); denetim sonucu aşağıda.

### UMS 29 kanıtı (sepet hisseleri; yöntem yukarıdaki "UMS 29 kanıtı" ile aynı)

Yöntem aynı veriyle AKBNK (1,0000) ve KCHOL (1,4438 / 1,4438 / 1,4977; 1,3089 / 1,3089 / 1,3086)
değerlerini birebir yeniden üretti. Kanıt beklentiyle uyuştu (bankalar nominal, SAHOL
uyguluyor); kullanıcı kararı gereği doğrudan `ias29.csv`'ye yazıldı.

| Hisse | Şablon | 2024: varlık / gelir / net kâr (TÜFE 1,4438) | 2025: varlık / gelir / net kâr (TÜFE 1,3089) | Karar |
|---|---|---|---|---|
| GARAN | banks | 1,0000 / 1,0000 / 1,0000 | 1,0000 / 1,0000 / 1,0000 | nominal |
| ISCTR | banks | 1,0000 / 1,0000 / 1,0000 | 1,0000 / 1,0000 / 1,0000 | nominal |
| YKBNK | banks | 1,0000 / 1,0000 / 1,0000 | 1,0000 / 1,0000 / 1,0000 | nominal |
| SAHOL | holding | 1,4438 / 1,4438 / 1,4438 | 1,3089 / 1,3089 / 1,3089 | uyguluyor |

Gelir kalemi bankalarda net faiz geliri, SAHOL'da hasılat; net kâr bankalarda "Grubun Karı",
SAHOL'da ana ortaklık payı; varlık "VARLIKLAR TOPLAMI" / "TOPLAM VARLIKLAR" (konsolide).

### Elle doğrulama: `.xls` ile KAP PDF'i

Zip'lerdeki konsolide PDF'ten `pdftotext -raw` ile metin çıkarıldı; ayrıştırılan konsolide değer
PDF'te **kalem adıyla aynı satırda** aranır (yalnız sayı aramak yanıltıcı: YKBNK 2026_2'de 31.010
"Ertelenmiş Vergi Borcu" satırında da geçiyor; `-layout` kipi etiket ile sayıyı farklı satırlara
kaydırabiliyor). Sayfa: PDF dosyasının sayfa sırası. Bankaların 2026 6 aylık PDF'leri milyon TL,
diğerleri bin TL; GARAN PDF'lerinde binlik ayırıcı virgül. **24/24 kalem tuttu.**

| Hisse | Dönem | Kalem | `.xls` (TL) | PDF | Sayfa |
|---|---|---|---|---|---|
| GARAN | 2026_2 | Toplam varlık | 5.216.482.000.000 | 5,216,482 milyon | 11 |
| GARAN | 2026_2 | Net faiz geliri | 139.159.000.000 | 139,159 milyon | 14 |
| GARAN | 2026_2 | Grubun kârı | 63.442.000.000 | 63,442 milyon | 14 |
| GARAN | 2025_4 | Toplam varlık | 4.547.773.680.000 | 4,547,773,680 bin | 15 |
| GARAN | 2025_4 | Net faiz geliri | 204.745.374.000 | 204,745,374 bin | 18 |
| GARAN | 2025_4 | Grubun kârı | 109.816.312.000 | 109,816,312 bin | 18 |
| ISCTR | 2026_2 | Toplam varlık | 6.011.469.000.000 | 6.011.469 milyon | 12 |
| ISCTR | 2026_2 | Net faiz geliri | 107.551.000.000 | 107.551 milyon | 15 |
| ISCTR | 2026_2 | Grubun kârı | 30.088.000.000 | 30.088 milyon | 15 |
| ISCTR | 2025_4 | Toplam varlık | 5.389.338.141.000 | 5.389.338.141 bin | 17 |
| ISCTR | 2025_4 | Net faiz geliri | 155.473.601.000 | 155.473.601 bin | 20 |
| ISCTR | 2025_4 | Grubun kârı | 67.873.334.000 | 67.873.334 bin | 20 |
| YKBNK | 2026_2 | Toplam varlık | 3.990.532.000.000 | 3.990.532 milyon | 9 |
| YKBNK | 2026_2 | Net faiz geliri | 117.356.000.000 | 117.356 milyon | 12 |
| YKBNK | 2026_2 | Grubun kârı | 31.010.000.000 | 31.010 milyon | 12 |
| YKBNK | 2025_4 | Toplam varlık | 3.522.932.086.000 | 3.522.932.086 bin | 12 |
| YKBNK | 2025_4 | Net faiz geliri | 161.083.211.000 | 161.083.211 bin | 15 |
| YKBNK | 2025_4 | Grubun kârı | 47.090.151.000 | 47.090.151 bin | 15 |
| SAHOL | 2026_2 | Toplam varlık | 4.653.123.126.000 | 4.653.123.126 bin | 5 |
| SAHOL | 2026_2 | Hasılat | 135.127.912.000 | 135.127.912 bin | 7 |
| SAHOL | 2026_2 | Ana ortaklık net kâr | 14.499.917.000 | 14.499.917 bin | 7 |
| SAHOL | 2025_4 | Toplam varlık | 4.101.380.927.000 | 4.101.380.927 bin | 11 |
| SAHOL | 2025_4 | Hasılat | 246.235.586.000 | 246.235.586 bin | 13 |
| SAHOL | 2025_4 | Ana ortaklık net kâr | 3.793.369.000 | 3.793.369 bin | 13 |

### Değişmezlik denetimi (içe aktarma sonrası)

- Eski 363 dosyanın manifest kaydı aynı; 77 kayıt eklendi (statements 502.461 → 610.083 satır).
- Evren hisselerinin `fundamental_metrics` çıktısı (30 hisse × 6 analiz tarihi) birebir aynı;
  AKBNK/KCHOL `calculate_fundamental_change`, `get_macro_context` ve BANKA/HOLDING rank zarfları aynı.
- Değişen yalnız BANKA/HOLDING grup kalite zarflarındaki sepet hissesi satırı (`not_collected` →
  `ok`, UMS 29 ve bayraklar, gelmemiş dönem); gate ve uyarı kodları değişmedi.
- FT verisi yeniden üretildi: dört dosyanın SHA'sı manifestle aynı. Bu yüzden kalite denetiminde
  eski davranışı koruyan yol gerekmedi; sepet hisseleri her yerde okunur.
- `research/reports/2026-09-10`: yeniden üretimde yalnız commit satırları değişti (243 zarf ve
  sayılar aynı); rapor güncellenmedi. Tüm testler geçer.
- `title` uyuşmazlığı 14 → 30 hücre; eklenen 16'sı GARAN'ın **solo** dosyalarında (kullanılmaz).

