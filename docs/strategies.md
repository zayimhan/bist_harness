# Strateji varyantları A–D (`strategies_v1`)

Bu dosya **sonuç görülmeden** yazıldı (Faz 3.2). Varyantların kuralları, kullanılan alanlar,
point-in-time kuralları ve değerlendirme protokolü burada sabitlenir. Sonuçlara bakarak tanım
değiştirilmez. Değişirse yeni sürüm adı (`strategies_v2` …) ve gerekçesi bu dosyaya eklenir,
eski sürüm silinmez.

## PDF karşılığı

PDF §29 "Previewable Strategy Space":

| PDF varyantı | PDF "Evidence Used" | Bu projede |
|---|---|---|
| A — Technical Only | "Trend, RSI/MACD, Bollinger, support/resistance, volume" | `variant_a` |
| B — Technical + Sector Relative | "A + peer lag/leader state" | `variant_b` |
| C — Technical + Sector + Fundamental | "B + quarterly financial quality/change" | `variant_c` |
| D — Full Structured | "C + macro context" | `variant_d` |
| E — Full Contextual | "D + verified news/speech context" | kapsam dışı (haber/konuşma verisi yok) |

"Every variant should be previewed through the same backtesting metrics and data-quality rules."
Dört varyant aynı motor, aynı maliyet ve aynı metriklerle değerlendirilir.

## Ortak kurallar

- **Yön:** yalnız uzun (yükseliş beklentisi). Açığa satış yok.
- **Evren:** peer grubu olan evren hisseleri (`config.PEER_GROUPS` üyeleri; sepet hisseleri
  GARAN, ISCTR, YKBNK, SAHOL sinyal üretmez, yalnız grup medyanına girer). B–D grup gerektirdiği
  için A da aynı evrende değerlendirilir (karşılaştırılabilirlik).
- **Sinyal günü:** t (kapanış). **Giriş:** t+1 açılış (düzeltilmiş). **Çıkış:** t+`hold` kapanış,
  `hold` = 10 işlem günü. Durdurma (stop) kuralı yok.
- **Maliyet:** `config.TRANSACTION_COST` (%0,2 tek yön) + slippage 0,0005 (`run_backtest` ile aynı).
- **Pozisyon:** hissede pozisyon açıkken gelen sinyal atlanır; portföy kuralları `run_backtest`
  ile aynı (eşit kol, nakit politika faizinden getiri; [backtest.md](backtest.md)).
- **Sinyal çalışması ölçüsü:** yönlü mutlak getiri (`directional_absolute`). İsabet = t+1 açılıştan
  t+h kapanışa getiri > 0. Taban oran: penceredeki her (hisse, gün) çifti sahte uzun sinyal.
- **Varyantlar iç içedir:** A ⊇ B ⊇ C ⊇ D (her varyant bir öncekinin sinyallerine bir kanıt
  katmanı ekler; sinyal kümesi daralır).

## Varyant tanımları

### A — Teknik (`variant_a`)

t gününde **hepsi**:

1. **Bollinger alt bant dokunuşu:** `bb_lower_touch` olayı (L_t ≤ BB_alt_t; ardışık dokunuşlarda
   ilk gün; [events.md](events.md)). BB(20, 2).
2. **Trend:** SMA(50) yükseliyor: SMA50_t > SMA50_{t−5}.
3. **Hacim:** `volume_ratio` = hacim_t / medyan(hacim_{t−20..t−1}) ≥ 1,0 (hacim ortalamanın
   altında değil). Hacim eksikse (ör. SASA'nın eksik günleri) koşul sağlanmaz.
4. **Teyit (en az biri):**
   - `rsi_low`: RSI(14)_t son 5 günün en düşüğü ve ≤ 35 ([events.md](events.md));
   - **MACD:** MACD histogramı yükseliyor: hist_t > hist_{t−1} (MACD 12/26/9);
   - **Destek:** kapanış en yakın destek seviyesine tolerans içinde: close_t ≤ destek × (1 + tol),
     tol = 0,5 × ATR(14)_t / close_t. Destek, `find_support_resistance` tanımıyla t gününde bilinen
     seviyelerdir: 1 yıllık pencere, onaylanmış pivotlar (sağ pencere t'de kesilir), en az 2 dokunuş
     ([levels.md](levels.md)).

### B — Teknik + sektör göreli (`variant_b`)

A **ve** t gününde:

5. **Peer lag:** 20 günlük göreli geride kalma lag_20 ≤ −5 puan (hisse getirisi − grubun **diğer**
   üyelerinin medyan getirisi; `rank_sector_relative_strength` ve `sector_catch_up` ile aynı tanım
   ve eşik, [relative.md](relative.md)). Bölge girişi şartı yok: t'de koşulun geçerli olması yeter.

### C — Teknik + sektör + temel (`variant_c`)

B **ve** t gününde bilinen son rapora göre:

6. **Temel iyileşme:** `available_from` ≤ t olan en son raporda
   - sanayi ve holding: FAVÖK marjı geçen yılın aynı döneminden yüksek
     (`ebitda_margin` > `ebitda_margin_prev_year`, aynı raporun sütunları;
     [fundamental_change.md](fundamental_change.md));
   - banka ve sigorta: net kâr yıllık büyümesi > 0 (1–3Ç çeyreklik `net_income_growth_q`,
     4Ç yıllık `net_income_growth_ytd`).
   Bilinen rapor yoksa veya değer hesaplanamıyorsa koşul sağlanmaz.

### D — Tam yapısal (`variant_d`)

C **ve** t gününde makro risk yok:

7. **Kur şoku yok:** USD/TRY'nin son 5 işlem günlük değişimi ≤ +%2 (t günü kuru dahil).
8. **Faiz artışı yok:** son 20 işlem günü içinde (t dahil) açıklanmış bir PPK faiz artırımı yok
   (`change_bp` > 0 olan karar, `decision_date` ∈ [t−19, t]).

## Point-in-time kuralları

| Veri | Kural |
|---|---|
| Fiyat ve indikatörler | Yalnız t ve öncesi; ısınma `DATA_START`'tan ([indicators.md](indicators.md)). RSI, Bollinger %b, MACD, hacim oranı ve destek uzaklığı ölçek bağımsızdır; `adj_close` yeniden bazlaması sonucu değiştirmez |
| Destek seviyeleri | t gününde onaylanmış pivotlar (pivot ancak 5 gün sonra onaylanır) |
| Peer lag | Getiriler t kapanışına kadar |
| Temel veri | `available_from` ≤ t (KAP gönderimi işlem günü 10:00'dan önceyse o gün, değilse sonraki işlem günü; [fundamentals.md](fundamentals.md)) |
| Kur | TCMB satış kuru t günü ~15:30'da açıklanır, BIST kapanışı 18:00: t günü kuru t sinyalinde kullanılabilir |
| PPK | Karar 14:00'te açıklanır: `decision_date` ≤ t olan kararlar t'de bilinir |

## Değerlendirme protokolü

- **Dönemler (sabit):**
  - geliştirme: 2024-01-01 – 2025-06-30;
  - **test (ayrılmış): 2025-07-01 – 2026-09-10.**
  Kurallar veriden öğrenilmez; geliştirme dönemi yalnız bilgi amaçlı raporlanır, seçimde kullanılmaz.
- **Aile:** dört varyant tek ailedir. Her dönemde, `hold` ufkunda isabet oranının taban orana karşı
  tek taraflı binom p-değerleri Holm ile düzeltilir.
- **"En iyi varyant" yalnız test döneminde söylenir:**
  1. Uygun varyant: test döneminde Holm düzeltmeli p < 0,05 ve isabet > taban oran.
  2. Uygun varyantlar arasında test dönemi ortalama net işlem getirisi en yüksek olan seçilir;
     eşitlikte daha basit varyant (A < B < C < D).
  3. Uygun varyant yoksa sonuç "test döneminde hiçbir varyant tabanı Holm'a göre aşmadı" olur;
     en iyi varyant ilan edilmez.
- **Raporlanan metrikler (varyant başına, yan yana):** sinyal sayısı, isabet, taban oran, ham p,
  Holm p, `significant`, yanlış pozitif oranı, ortalama ve medyan getiri; portföy için kümülatif ve
  yıllık getiri, Sharpe, maksimum düşüş, XU100 ve para piyasasına göre fark; walk-forward özeti
  ([backtest.md](backtest.md)).
- **Uyarılar:** `run_backtest` ile aynı (`LOW_SAMPLE`, `OVERLAPPING_SIGNALS`, `BELOW_MONEY_MARKET`,
  `RETURN_BASIS_MISMATCH` …). C ve D az sinyal üretebilir; bu bir bulgudur, kural gevşetilmez.

## v1 tamamlaması (sonuç öncesi)

Bu bölüm kod yazılmadan ve hiçbir sinyal sayısı, getiri, isabet veya p görülmeden eklendi. Kuralları
tamamlar, değiştirmez; bu yüzden sürüm adı `strategies_v1` kalır.

### Eksik veri: belirsiz koşul "sağlanmadı" sayılır

| Durum | Etkilenen koşul | Kural |
|---|---|---|
| Hacim NaN (ör. SASA'nın güvenilmez günleri) | A.3 hacim | Sağlanmadı: o gün sinyal yok |
| UMS 29 belirsiz (GUBRF; `ias29_uncertain` bayrağı, metrikler NaN) | C.6 temel iyileşme | Sağlanmadı (aynı raporun marjı hesaplanabilse bile) |
| `holding_ebitda_limited` bayrağı (holding şablonu: KCHOL, TCELL) | C.6 temel iyileşme | Sağlanmadı (konsolide FAVÖK karşılaştırılamaz) |
| t'de henüz açıklanmış rapor yok (`available_from` > t) | C.6 | Sağlanmadı |
| Makro seri o gün yok | D.7 kur | İleri taşıma: t'ye kadarki son bilinen değer kullanılır (geriye dolum yok); t−5 veya t için hiç değer yoksa sağlanmadı |
| İndikatör ısınması (SMA50, RSI, MACD, ATR değeri yok) | A.2, A.4 | Sağlanmadı |
| Destek seviyesi yok (t'de en az 2 dokunuşlu seviye bulunmuyor) | A.4 destek | O teyit sağlanmadı (diğer teyitler geçerli) |

### Evren: 30 hissenin 22'si (açıklama, 2026-11-24)

Fizibilite ve sonuçlar 22 hissede hesaplanır. Bu, "Ortak kurallar"daki evren tanımının ("peer grubu
olan evren hisseleri") doğrudan sonucudur; tanıma aykırı bir dışlama yoktur.

| Dışarıda kalan | Gerekçe |
|---|---|
| ASELS, CCOLA, ENKAI, EKGYO, OYAKC, TRALT, TURSG, ISMEN | `config.PEER_GROUPS`'ta grubu yok (sektörde evrende ve sepette karşılaştırılabilir ikinci hisse yok; [data_dictionary.md](data_dictionary.md)) |

- **Veri veya ısınma nedeniyle dışlanan hisse yoktur.** 22 hissenin hepsinde 2024-01-02'den itibaren
  fiyat ve KAP raporu var. Isınma ve eksik veri hisseyi değil, ilgili günün koşulunu etkiler
  (eksik veri tablosu): SMA50 ve SMA50_{t−5} için ilk ~55 işlem günü A sağlanamaz; GUBRF'de C hiç
  sağlanmaz (UMS 29 belirsiz); KCHOL ve TCELL'de C sağlanmaz (`holding_ebitda_limited`); SASA'nın
  hacmi NaN olan 135 günü (hepsi geliştirme dönemi sonrasında) A.3'ü sağlamaz.
- **Gerekçe B'den gelir, A için de geçerlidir:** A'nın koşulları tek hisseyle hesaplanabilir, ama
  B.5 (peer lag) grup gerektirir. A 30 hissede, B–D 22 hissede değerlendirilseydi A ile B
  arasındaki fark iki etkiyi karıştırırdı: lag filtresinin katkısı ve evrenin değişmesi (8 hissenin
  sinyalleri yalnız A'da olurdu). İç içelik D ⊆ C ⊆ B ⊆ A aynı (hisse, gün) kümesi üzerinde
  tanımlıdır; varyantlar arası farkı yalnız eklenen kanıt katmanına bağlamak için dört varyant ve
  referans satırları aynı 22 hissede hesaplanır. Taban oran da aynı 22 hissenin tüm günleridir.
- Sonuç: A'nın sonuçları "peer grubu olan 22 hissede teknik strateji" olarak okunmalıdır; 30 hissenin
  tamamı için bir teknik strateji sonucu değildir.

### Giriş ve çıkış (motorla aynı)

Mevcut `run_backtest` motoru: sinyal t kapanışında oluşur, giriş t+1 **açılışı** (düzeltilmiş;
`forward_returns`: O'_{t+1} → C_{t+h}), çıkış t+h kapanışı. Varyantlar diğer stratejilerle aynı motoru
ve aynı kuralı kullanır; yukarıdaki tanım (t+1 açılış, t+10 kapanış) motorla zaten aynıdır, değişiklik
gerekmedi.

### Fizibilite kontrolü (getiri hesaplanmadan)

- Yalnız **sinyal sayıları**, **geliştirme döneminde** (2024-01-01 – 2025-06-30) ve varyant başına
  sayılır. İleri getiri, isabet, taban oran ve p hesaplanmaz. Bunu garanti eden ayrı fonksiyon ve
  test vardır (sayım fonksiyonu getiri tablosu kurmaz).
- **Eşik:** bir varyantın sinyal sayısı 30'dan azsa önceden yazılmış gevşetme sırası uygulanır:
  1. destek yakınlığı 0,5 × ATR → 1 × ATR;
  2. geride kalma eşiği −5 → −3 puan.
- Gevşetme **tüm varyantlara birlikte** uygulanır (iç içelik D ⊆ C ⊆ B ⊆ A korunur). Adım (1)
  uygulanır ve sayım tekrarlanır; hâlâ bir varyant 30'un altındaysa adım (2) uygulanır. Sıra dışında
  hiçbir değişiklik yapılmaz; iki adımdan sonra da 30'un altındaki varyant `LOW_SAMPLE` ile
  raporlanır.
- Sayılar ve uygulanan gevşetme bu dosyaya, sonuç hesabından **önce** eklenir.

### Fizibilite sonucu (2026-11-24, sonuç hesabından önce)

`bist.tools.strategies.feasibility()`; geliştirme dönemi 2024-01-01 – 2025-06-30, as_of 2025-06-30,
22 evren hissesi (peer grubu olanlar). Yalnız sinyal sayıları; getiri, isabet, taban oran ve p
hesaplanmadı.

| Tur | Destek yakınlığı | Geride kalma eşiği | A | B | C | D |
|---|---|---|---|---|---|---|
| 0 (tanım) | 0,5 × ATR | −5 puan | 28 | 13 | 6 | 6 |
| 1 (gevşetme 1) | 1 × ATR | −5 puan | 39 | 20 | 10 | 10 |
| 2 (gevşetme 2) | 1 × ATR | −3 puan | 39 | 23 | 12 | 12 |

- Tur 0'da dört varyantın hepsi 30'un altında → adım (1) uygulandı. Tur 1'de B, C, D 30'un altında
  → adım (2) uygulandı. Sıra bitti; başka değişiklik yapılmadı.
- **Sonuç hesabında kullanılan kurallar:** `strategies_v1`, gevşetme (1) ve (2) uygulanmış:
  destek yakınlığı 1 × ATR, geride kalma lag_20 ≤ −3 puan (`analytics.strategies.V1_PARAMS`).
- İki adımdan sonra da **B (23), C (12), D (12) 30'un altında**: bu varyantlar `LOW_SAMPLE` ile
  raporlanır. Az sinyal bir bulgudur.
- Geliştirme döneminde D = C (makro filtre C'nin hiçbir sinyalini elemedi; beklenen not ile uyumlu).

### Beklenen not (sonuç öncesi)

D'nin makro filtresi seyrek tetiklenir (USD/TRY 5 günde > %2 günleri ve PPK artırımları az). D'nin
C'ye çok yakın çıkması beklenir.

### En iyi varyant raporu

Seçim kuralı aynıdır. Seçilen varyantın para piyasasına göre durumu (`BELOW_MONEY_MARKET`, para
piyasasına göre fark) seçimin yanında **zorunlu olarak** raporlanır.

## Karşılaştırma (3.3, PREVIEW_STRATEGIES)

`bist.tools.compare.compare_strategies(variants=A–D, as_of=None)`; kayıt defterine eklenmez,
modele açılmaz (Faz 4 harness'i çağırır).

- **Evren ve motor:** 22 hisse (yukarıdaki açıklama), `run_backtest` ile aynı sinyal çalışması,
  portföy, walk-forward ve uyarı fonksiyonları (`tools.backtest`), hold = 10, maliyet %0,2 +
  slippage 0,0005, yönlü mutlak ölçü (yalnız uzun).
- **Bloklar:** `test` (2025-07-01 – 2026-09-10, seçim buradan) ve `development_descriptive`
  (2024-01-01 – 2025-06-30, yalnız betimsel, seçimde kullanılmaz). Her blokta varyantlar tek Holm
  ailesidir.
- **Varyant satırı:** `n_signals`, `n` (ufku tamamlanan), `hit_rate_pct`, `base_hit_rate_pct`,
  `p_value` (tek taraflı binom), `p_holm`, `significant`, `mean_net_return_pct`,
  `median_net_return_pct`, `false_positive_rate_pct`, `walk_forward` (özet), `portfolio`
  (kümülatif, yıllık, Sharpe, maks. düşüş, para piyasası ve XU100'e göre fark),
  `below_money_market`, `low_sample` (ufku tamamlanan sinyal < 30, fizibilite eşiği; ya da
  run_backtest `LOW_SAMPLE` < 20), `warnings`.
  low_sample eşiğinin 20 → 30 düzeltmesi ilk sonuç görüldükten sonra fark edildi (4d03e23).
  Uygulama sonuç öncesi yazılmış tanıma uyduruldu. Seçim kuralı bu alanı kullanmaz.
- **Net getiri:** sinyal başına (1 − c)² × (1 + brüt) − 1, c = yön başına maliyet (portföy
  simülasyonuyla aynı). İsabet ve p brüt getiriyle (run_backtest ile aynı).
- **Referans satırları** (Holm ailesine girmez, seçime katılmaz):
  - `sector_catch_up`: varsayılan ayarlar (lag_20 ≤ −5 puan bölgesine giriş), grupların birleşimi,
    varyantlarla aynı yönlü mutlak ölçü; B'nin lag katmanının tek başına ne verdiğini okumak için;
  - `all_days`: 22 hissenin dönemdeki tüm günleri sahte uzun sinyal (taban oran ve net getiri).
- **Fark testi yok:** iç içe varyantların sinyalleri ortak (D ⊆ C ⊆ B ⊆ A); örneklemler bağımsız
  olmadığı için varyantlar arasında formal fark testi yapılmaz. Varyant–varyant ve varyant–referans
  farkları yalnız betimseldir.
- **Seçim** (`analytics.strategies.select_best`, yalnız test bloğu): değerlendirme protokolündeki
  kural aynen. Uygun varyant yoksa `best = null` ve `reason`. `candidate`: seçilen varyant; uygun
  yoksa en düşük Holm p'li varyant (eşitlikte daha basit). Seçilen veya aday varyantın para
  piyasası durumu (`below_money_market`, para piyasasına göre fark) `selection.money_market`'ta
  zorunlu olarak verilir.
- **Testler:** `tests/test_tools_compare.py` (sentetik: Holm, seçim, eşitlikte basit varyant,
  uygun yoksa null, geliştirme satırları seçimi değiştirmez).

## Sonuçlar (`strategies_v1`)

Ön kayıtlı protokol, test dönemindeki görünür başarıyı (A: ham p 0,016) Holm sonrası (0,062)
doğrulanmamış olarak işaretledi. Geliştirme döneminde A tabanın altındaydı.

`compare_strategies()`, as_of 2026-09-10, 22 hisse, hold = 10, maliyet yön başına %0,25
(%0,2 + 0,0005), `V1_PARAMS` (destek 1 × ATR, lag −3 puan). Tam çıktı:
`tests/golden/strategies_v1.json` (`tests/test_tools_compare_real.py`). Bu bölüm sonuçlar
görüldükten sonra yazıldı; tanımlar değiştirilmedi.

### Test dönemi (2025-07-01 – 2026-09-10): seçim

| Satır | Sinyal | İsabet % | Taban % | p | Holm p | Anlamlı | Ort. net % | Medyan net % | YP % | Portföy % | Para piy. farkı (puan) | LOW_SAMPLE |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 38 | 71,05 | 52,51 | 0,0156 | 0,0624 | hayır | 3,50 | 2,87 | 28,95 | 53,03 | +4,77 | hayır |
| B | 16 | 56,25 | 52,51 | 0,4821 | 0,9168 | hayır | 3,40 | 1,34 | 43,75 | 50,16 | +1,90 | evet |
| C | 9 | 66,67 | 52,51 | 0,3056 | 0,9168 | hayır | 5,13 | 1,49 | 33,33 | 50,29 | +2,03 | evet |
| D | 9 | 66,67 | 52,51 | 0,3056 | 0,9168 | hayır | 5,13 | 1,49 | 33,33 | 50,29 | +2,03 | evet |
| *Ref.* sector_catch_up | 272 (265 tamam) | 47,55 | 52,51 | 0,9532 | — | — | 0,26 | −0,88 | 52,45 | 34,18 | −14,08 (BELOW_MONEY_MARKET) | hayır |
| *Ref.* tüm günler | 6.424 | 52,51 | — | — | — | — | 0,43 | −0,01 | — | — | — | — |

Para piyasası (test dönemi kümülatif): %48,26. Walk-forward (3 dilim, 1 kısa; hiçbirinde Holm'a göre
anlamlı dilim yok): A 3/3 dilimde tabanın üstünde (isabet %57,14–78,57); B 1/3 (%0–63,64);
C ve D 2/3 (%0–100); sector_catch_up 0/3 (%40,17–57,55).

**Seçim:** `best = null`. Test döneminde hiçbir varyant tabanı Holm'a göre aşmadı (uygunluk: Holm
p < 0,05 ve isabet > taban). Aday (en düşük Holm p): **A**, Holm p 0,0624. A'nın para piyasası
durumu: `below_money_market = false`, para piyasasına göre +4,77 puan.

### Geliştirme dönemi (2024-01-01 – 2025-06-30): yalnız betimsel

| Satır | Sinyal | İsabet % | Taban % | p | Holm p | Ort. net % | Medyan net % | Portföy % | Para piy. farkı (puan) | LOW_SAMPLE |
|---|---|---|---|---|---|---|---|---|---|---|
| A | 39 | 43,59 | 53,06 | 0,9107 | 1,0 | 0,47 | −1,45 | 72,82 | −4,04 (BELOW) | hayır |
| B | 23 | 39,13 | 53,06 | 0,9393 | 1,0 | −0,40 | −1,70 | 73,19 | −3,68 (BELOW) | evet |
| C | 12 | 33,33 | 53,06 | 0,9523 | 1,0 | −2,44 | −3,50 | 73,14 | −3,73 (BELOW) | evet |
| D | 12 | 33,33 | 53,06 | 0,9523 | 1,0 | −2,44 | −3,50 | 73,14 | −3,73 (BELOW) | evet |
| *Ref.* sector_catch_up | 336 | 52,98 | 53,06 | 0,5343 | — | 0,25 | 0,16 | 45,34 | −31,53 (BELOW) | hayır |
| *Ref.* tüm günler | 8.140 | 53,06 | — | — | — | 0,36 | 0,07 | — | — | — |

Sinyal sayıları fizibilite son turuyla aynıdır (39/23/12/12).

### Okuma notları (betimsel; formal fark testi yok)

- **D = C** iki dönemde de: makro filtre (kur şoku, PPK artırımı) C'nin hiçbir sinyalini elemedi.
  Sonuç öncesi beklenen not ile uyumlu.
- **Dönemler arası tutarsızlık:** A geliştirmede tabanın altında (%43,59 / %53,06), testte üstünde
  (%71,05 / %52,51). Kurallar dönemden öğrenilmediği için bu bir seçim yanlılığı değildir; ama tek
  bir dönemdeki üstünlüğün kararlı olmadığını gösterir.
- **Katmanların katkısı:** testte B, C ve D, A'nın alt kümeleridir ve isabetleri A'dan düşüktür
  (C/D'de ortalama net getiri daha yüksek, medyan düşük; 9 sinyal). Az sinyalde ortalama birkaç
  işleme bağlıdır.
- **Referanslar:** sector_catch_up tek başına iki dönemde de tabanı aşmadı ve para piyasasının
  altında kaldı; B'deki lag katmanı bu yüzden tek başına bir kenar taşımıyor.
- Portföy getirisi kolların nakitte geçen günlerinin politika faizi getirisini içerir; karar için
  para piyasasına göre fark (`excess_vs_money_market_pp`) ve `below_money_market` okunmalıdır.
- `OVERLAPPING_SIGNALS`: aynı hissede çakışan sinyaller var; p-değerleri iyimser olabilir.

## Kod

- Hesap (saf): `bist.analytics.strategies` — `technical_flags`, `near_support`, `macro_ok`,
  `variant_masks` (iç içelik kuruluşla), `count_signals`, `relax` (gevşetme sırası),
  `DEV_PERIOD`, `TEST_PERIOD`, `MIN_SIGNALS`.
- Girdiler: `bist.tools.strategies` — datastore'dan as_of'a göre teknik girdiler, peer lag,
  `fundamental_ok` (her `available_from` gününde `fundamental_metrics(as_of=gün)` ile yeniden
  kurulur), `macro_ok` (USD/TRY ileri taşıma, PPK artırımları) ve `feasibility`.
- `feasibility` as_of = geliştirme dönemi sonu ile çalışır (test dönemi verisi okunmaz) ve yalnız
  sayar: `tests/test_tools_strategies.py` getiri/isabet/p fonksiyonlarını hata fırlatacak şekilde
  değiştirip fizibiliteyi çalıştırır; ayrıca datastore'a geliştirme sonundan geç bir tarih
  istenmediğini denetler.
- Sonuç: `run_backtest(strategy="variant_a" … "variant_d")` aynı motor, maliyet ve metriklerle;
  kurallar `V1_PARAMS` ile sabit (`strategy_params` verilmez), seçimin (grubun) üyelerine göre lag.
  `tests/test_tools_backtest_variants.py`: D ⊆ C ⊆ B ⊆ A (maske ve hisse başına sinyal sayısı),
  point-in-time (as_of 2025-06-30 ve 2026-03-31'de kurulan maskeler analiz tarihindekilerin aynı
  dilimi), GUBRF'de C hiç sağlanmaz, model görünümü bütçesi. Dört varyantlı Holm ailesi ve en iyi
  varyant seçimi 3.3'te (PREVIEW_STRATEGIES).

## Sürüm geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| `strategies_v1` | 2026-11-23 | İlk tanım (sonuç görülmeden) |
| `strategies_v1` tamamlaması | 2026-11-23 | Eksik veri kuralları, motor giriş/çıkış teyidi, fizibilite protokolü ve gevşetme sırası, D≈C beklentisi, BELOW_MONEY_MARKET raporu (sonuç öncesi; v2 değil) |
| `strategies_v1` fizibilite | 2026-11-24 | Önceden yazılmış gevşetme (1) ve (2) uygulandı: destek 1 × ATR, geride kalma −3 puan (yalnız sinyal sayısına göre; getiri görülmeden) |
| `strategies_v1` sonuçlar | 2026-11-24 | Karşılaştırma sonuçları (test: best = null, aday A); tanım değişmedi |
