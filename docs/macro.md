# Makro bağlam ve kur–hisse ilişkisi (`get_macro_context`)

Araç: `src/bist/tools/macro_context.py`. Hesap: `bist.analytics.macro_relation` (saf).
Veri: `bist.datastore.macro` ve `policy_rate_decisions` ([data_dictionary.md](data_dictionary.md)).
Hedef soru: PDF Soru 5. Kullanıcı "Dolar/TL yükseliyor, EREGL ihracatçı olduğu için kesin
yükselir" diyor. Araç bu iddiayı veriyle sınar; hedef fiyat veya tavsiye üretmez.

## Neden tek araç

Makro bağlam her zaman döner; `ticker` verilirse ilişki ve iddia testi de eklenir.
- PDF Soru 5 aracı adıyla bekliyor.
- base_v1'de küçük model çok adımlı zincirde başarısız oldu (S1); tek çağrı bu riski kaldırır.
- Sıkıştırılmış şema 248 token (10 araç toplam 3.004 ≤ 4.000). Model görünümü Soru 5'te
  737 token (≤ 1.200).

## Parametreler

| Parametre | Değerler | Varsayılan |
|---|---|---|
| `series` | `usdtry`, `eurtry`, `cpi`, `policy_rate`, `fed_rate` (liste) | hepsi |
| `ticker` | Evren hissesi | yok (yalnız bağlam) |
| `fx` | `usdtry`, `eurtry` (ilişki için) | `usdtry` |
| `start` | İlişki penceresi başı | `2024-01-01` |
| `end` | Pencere sonu ve bağlam tarihi (`as_of`'a kırpılır) | `as_of` |
| `as_of` | Analiz tarihi | `2026-09-10` |

Eşik, ayrım tarihi ve ufuklar sabittir; modele parametre olarak verilmez.

## Makro bağlam (`end` itibarıyla)

| Blok | Alanlar |
|---|---|
| `usdtry`, `eurtry` | `level`, `date`, `chg_20d_pct`, `chg_60d_pct` (BIST işlem günü), `ytd_pct` (önceki yıl son gözlemine göre) |
| `cpi` | `month`, `annual_pct`, `monthly_pct`, `released` (son açıklanan ay) |
| `policy_rate` | `rate_pct`, `last_decision_date` (sabit dahil son PPK kararı), `last_change_date`, `last_change_bp`, `real_rate_pp` |
| `fed_rate` | `lower_pct`, `upper_pct`, `last_change_date` |

**Reel faiz** = politika faizi − son açıklanan yıllık TÜFE (basit fark, puan). Örnek
10.09.2026: %37 − %31,51 = 5,49 puan.

## Point-in-time

- **Kur:** TCMB döviz satış kuru t günü ~15:30'da açıklanır, BIST 18:00'de kapanır. t günü
  kurunu t günü kapanışıyla eşleştirmek look-ahead değildir.
- **TÜFE:** açıklama günü kuralı (ayın 3'ü, hafta sonu → pazartesi). Örnek: Ağustos 2026
  verisi 03.09.2026'da görünür, 02.09.2026'da Temmuz verisi kullanılır.
- **PPK:** karar 14:00'te açıklanır; `decision_date <= as_of` olan kararlar görünür.
  10.09.2026 sabit kararı (DUY2026-38) `as_of = 2026-09-10`'da görünür, 09.09.2026'da
  görünmez (altın testte denetlenir).
- **Fed:** hedef aralığı serisinde karar günü.
- **Tatil ve hafta sonu:** kur BIST takvimine yalnız **ileri** taşınır (son bilinen değer),
  geriye dolum yoktur (`align_forward`).

## Haftalık ilişki

- **Haftalık kapanış:** haftanın (cuma biten, `W-FRI`) son BIST işlem günü kapanışı. Kur ile
  BIST arasındaki saat ve tatil farkı günlük veride gürültü yarattığı için haftalık
  çalışılır. Getiri = `kapanış[w] / kapanış[w−1] − 1`; hisse `adj_close`, kur TCMB satış.
- **Korelasyon (Pearson):** kur ile hisse, XU100 ve hissenin XU100'e göre fazla getirisi
  (`excess_vs_xu100`). Her biri eşzamanlı (`lag0`) ve 1 hafta gecikmeli (`lag1`: kur haftası
  w, getiri haftası w+1). "İhracatçı" tezinin göreli testi fazla getiri korelasyonudur.
- **Beta:** hisse haftalık getirisinin kur haftalık getirisine OLS eğimi.

## "Kur yükselince yükselir" testi

**Eşik: haftalık kur artışı > %0,5 (sabit).**
- 2024-01 – 2026-09 haftalık USD/TRY değişimi: ortalama %0,35, medyan %0,33. Haftaların
  %88'inde kur artıyor; "dolar yükseliyor" önermesi neredeyse her hafta doğrudur.
- Eşik, bu dağılımın **üst ~%20'lik dilimine** göre seçildi (28/140 hafta). **Sonuca bakılarak
  seçilmedi**; sonuçlar her zaman bu sabit eşikle raporlanır. %0,75 eşiği yalnız 13 hafta
  bırakırdı.

**Testler (4 testlik aile, Holm düzeltmesi):**
- Kurun eşiği aştığı haftalarda hissenin karşılaştırmayı **yenme oranı**: XU100 ve grubun diğer
  üyelerinin medyanı (grup benchmark'ı XU100 dışındaysa sektör endeksi de eklenir).
- Her biri eşzamanlı ve gecikmeli (kur yükselen haftanın ertesi haftası).
- Taban oran: yenme sonucunun bilindiği tüm haftalar. p: tek taraflı binom (oran > taban).
- **Mutlak yön:** kurun eşiği aştığı haftalarda hissenin yükseldiği ve düştüğü hafta sayısı
  ve yükselme oranı, tüm haftalardaki oranla birlikte. "Kesin" iddiasına karşı örnekleri
  gösterir (betimsel, p yok).

**Alt dönem kararlılığı:**
- Ayrım: veri döneminin ortası, 2025-05-06.
- Her test için iki yarıda (oran − taban, p) çifti ile `stable` / `weakened` / `reversed` /
  `not_significant` ([patterns.md](patterns.md) ile aynı kural).
- Yarıyıllara bölmek hücre başına ~5 hafta bırakırdı.

**USD bazlı getiri:** dönem başından sonuna hisse ve XU100'ün TL ve USD cinsinden getirisi
(`(1 + TL getirisi) / (1 + USD/TRY değişimi) − 1`). "Kur yükselince TL fiyatı yükselir" ile
"gerçekten değer kazanır" ayrımı için kullanılır.
- **Başlangıç noktası:** pencerenin ilk BIST işlem günü (2024-01-02). Tasarımdaki ön ölçüm ilk
  hafta kapanışından (2024-01-05) başlıyordu. O üç günde USD/TRY %1,04 arttı (29,49 → 29,80),
  XU100 neredeyse yerinde kaldı. Bu yüzden USD bazlı getiriler farklıdır: EREGL %16,45 → %16,23,
  XU100 %15,98 → %14,85. Getiri esası iki ölçümde de aynıdır.
- **Getiri esası:** hisse `adj_close` (temettü dahil), XU100 fiyat endeksidir (temettü hariç).
  Hisse ile XU100 getirileri tam karşılaştırılabilir değildir; fark, endeksin temettü verimi
  kadar hisse lehine sapar. Bu yalnız USD bazlı getiriyi değil, yenme oranlarını ve fazla getiri
  korelasyonunu da etkiler. `RETURN_BASIS_MISMATCH` uyarısı verilir.

## Uyarılar

| Kod | Ne zaman |
|---|---|
| `RETURN_BASIS_MISMATCH` | `ticker` verildiğinde her zaman: hisse temettü dahil, XU100 fiyat endeksi |
| `CORRELATION_NOT_CAUSATION` | `ticker` verildiğinde her zaman |
| `EXPORTER_ASSUMPTION` | `ticker` verildiğinde her zaman: şirketin döviz geliri payı veride yok, "ihracatçı" varsayımdır |
| `LOW_SAMPLE` | Eşik haftaları toplamda veya bir yarıda 20'den az |
| `PEER_GROUP_SMALL` | Grupta 3'ten az üye (EREGL: DEMIR_CELIK, medyan yalnız KRDMD) |
| `NO_PEER_GROUP` | Grupsuz hisse: yalnız XU100 ile karşılaştırılır (uyarı, hata değil) |

## Model görünümü

- Bağlam blokları olduğu gibi kalır.
- İlişkide ham p-değerleri, yarı n'leri ve tanım metinleri tam zarfta kalır. Görünümde
  `p_holm` ve `stability` yer alır.

## Altın test: Soru 5 (EREGL)

`tests/test_tools_macro_real.py`, beklenen çıktı `tests/golden/q5_eregl.json`.

| Değer | Araç |
|---|---|
| Hafta / eşik haftası | 140 / 28 (ilk yarı 22, ikinci yarı 6) |
| Eşik haftalarında EREGL yükselen / düşen | 10 / 18 (yükselme %35,71, tüm haftalar %55,0) |
| XU100'ü yenme, eşzamanlı | %42,86, taban %44,29, Holm p = 1 |
| Korelasyon EREGL–kur / XU100–kur / fazla getiri–kur (eşzamanlı) | −0,2806 / −0,3578 / −0,0140 |
| USD bazlı dönem getirisi EREGL / XU100 | %16,23 / %14,85 (TL: %91,06 / %88,79; USD/TRY %64,38) |
| Politika faizi | %37, son karar 10.09.2026 (sabit), son değişiklik 22.01.2026 (−100 bp), reel faiz 5,49 puan |

**Elle doğrulanan değerler:**
- **Mart 2025 haftası:** ham EVDS dosyası (`data/raw/macro/usdtry.parquet`, `TP.DK.USD.S.YTL`)
  14.03.2025 36,6046 → 21.03.2025 37,9833 = **+%3,77**, dönemin en büyük haftalık artışı.
- **Yenme oranı ve korelasyon:** araçtan bağımsız hesap (`resample('W-FRI')`, kur takvime
  `ffill`) aynı sonucu verir: 28 hafta, %42,86 / %44,29, korelasyon −0,2806, 18 düşen hafta.
  Fiyat datastore'dan okunmalıdır. Ham EREGL dosyasındaki 2024-04-09 yer tutucu satırı
  atılmazsa sayılar 29 hafta ve %41,38'e kayar.

## Sınırlamalar

- Korelasyon ve koşullu oranlar nedensellik değildir. Kur ve hisse aynı etkenlerden birlikte
  etkilenebilir; 2025 Mart şoku gibi tek haftalar sonucu taşıyabilir.
- Şirketin döviz geliri ve maliyet yapısı veride yok; ihracatçı tezi doğrudan sınanamaz,
  yalnız fiyat ilişkisi gösterilir.
- Eşik haftalarının çoğu dönemin ilk yarısında; ikinci yarıdaki kararlılık zayıf kanıttır.
