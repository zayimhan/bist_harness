# Takvim örüntüleri

- **Hesap:** `bist.analytics.calendar_patterns`. Saf fonksiyonlardır.
- **Araç:** `test_weekday_pattern` ([tools.md](tools.md)).

**Getiri:** Düzeltilmiş kapanıştan kapanışa (`adj_close`), ortak işlem takviminde
(`datastore.trading_calendar`). Hissenin o gün verisi yoksa o günün ve ertesi günün getirisi `NaN`
olur; sahte gün eklenmez.

## Şablonlar (sabit sözlük, serbest DSL yok)

| Şablon | Parametreler | Ne ölçülür |
|---|---|---|
| `weekday_effect` | — | Her hafta günü için n, ortalama, medyan, yükseliş oranı. Her gün için "o gün vs diğer günler" Welch t-testi (Holm düzeltmeli). 5 gün için Kruskal–Wallis |
| `week_sequence` | `signs` (5 karakter, Pzt..Cum: `U` yükseliş, `D` düşüş, `A` fark etmez, sonuca dahil değil), `condition_days` (opsiyonel) | Koşul = ilk k gün; sonuç = koşuldan sonraki **U/D işaretli** günlerin bileşik getirisi (ör. DDDUU: Çar kapanışı → Cum kapanışı; UDAAA: yalnız Salı) |
| `streak_reversal` | `n` = 3, `m` = 2, `direction` = `down` (bist-ft2, 2026-11-29: `up`) | `down`: n. ardışık düşüş günü (her seride bir olay) sonrası m günlük bileşik getiri, beklenen yön yükseliş. `up`: n. ardışık yükseliş günü (getiri > 0) sonrası m günlük bileşik getiri, beklenen yön **düşüş** (karşılaştırma işareti −1: binom alternatifi "less", maliyet sonrası ortalama işarete göre). `direction` verilmezse çıktı ve parametre yankısı önceki sürümle bayt bayt aynı (`down` zarfa yazılmaz) |
| `large_move_reversal` | `threshold_pct` = 3, `horizons` = [1, 3, 5], `primary_horizon` = 3 (2026-11-29: verilmezse 3 ufuklardaysa 3, değilse en küçük ufuk) | Günlük getiri ≤ −x% olan günden sonra h günlük bileşik getiri |

**`week_sequence` koşulu.** k, varsayılan olarak baştaki aynı işaretli bloğun uzunluğudur:
DDDUU → k = 3 (DDD koşul, UU sonuç). Farklı bir bölünme için `condition_days` verilir. İki ayrı
sayı raporlanır:
- `n_condition`: Koşulun gerçekleştiği hafta sayısı.
- `n_full_pattern`: Koşul ve sonuç işaretlerinin gün gün tuttuğu hafta sayısı.

**`A` günleri sonuca girmez (2026-11-29).** Sonuç getirisi yalnız koşuldan sonra gelen `U`/`D`
işaretli günlerin bileşik getirisidir; `A` günleri ne koşulu ne sonucu kısıtlar ve getirileri
toplanmaz. UDAAA: koşul Pzt yükselişi, sonuç yalnız Salı getirisi (önceden Sal–Cum bileşikti; soru
"Pazartesi yükselip Salı düşen hafta" iken sonuç A günlerini de içeriyordu). DAAAU: koşul Pzt, sonuç
yalnız Cuma. `outcome_days` yalnız sonuca giren günleri listeler; `outcome_signs` k'dan sonraki
işaretlerin tamamıdır (A dahil). Koşuldan sonra U/D işaretli gün yoksa (ör. UAAAA) çağrı
INVALID_PARAMS alır. `A` içermeyen işaretlerde (DDDUU dahil) sonuç ve zarf değişmez.

İstatistikler koşul haftalarındaki **sonuç getirisi** üzerindendir. Sonuç işaretleri yalnız beklenen
yönü belirler: hepsi U ise yükseliş, hepsi D ise düşüş, karışıksa iki yönlü.

## Tam hafta kuralı

`week_sequence`'ta yalnız **5 iş günü tam olan** haftalar kullanılır:
- Takvimde Pzt–Cum beş işlem günü bulunmalıdır.
- Hissenin beş günün hepsinde getirisi olmalıdır.

Tatil haftaları ve veri eksik haftalar dışarıda kalır ve sayılır (`n_partial_weeks_excluded`,
`PARTIAL_WEEKS_EXCLUDED`). Tatil haftasında "Perşembe" başka bir günle birleşebileceği için bu
haftaların dizilere katılması örüntüyü bozar. Türkiye'de resmî ve dinî bayramlar nedeniyle yılda
8–10 hafta dışarıda kalır.

## Koşulsuz karşılaştırma

Koşullu sonuç tek başına anlamsızdır. Örneğin yükselen bir piyasada Perşembe–Cuma çoğunlukla zaten
pozitiftir. Bu yüzden her sonuç aynı dönemin **koşulsuz** değeriyle karşılaştırılır:

| Şablon | Koşulsuz değer |
|---|---|
| `week_sequence` | Tüm tam haftalarda aynı günlerin bileşik getirisi |
| `streak_reversal`, `large_move_reversal` | Dönemdeki tüm günlerden sonraki aynı uzunluktaki getiri |
| `weekday_effect` | Diğer günler |

**Raporlanan testler:**
- `mean_diff_pp`: Koşullu − koşulsuz ortalama.
- `welch_p`: Koşulu sağlayan ve sağlamayan gözlemlerin Welch t-testi, iki taraflı.
- `binomial_p`: Koşullu yükseliş oranının koşulsuz orana karşı tek taraflı binom testi; beklenen
  yönde.

**Maliyet:** `cost_adjusted_mean_pct` = koşullu ortalama − 2 × (`TRANSACTION_COST` + `slippage`),
yani bir alım ve bir satım (gidiş-dönüş %0,5). Düşüş beklenen örüntüde yön ters çevrilir. Maliyet
ortalamanın işaretini değiştiriyorsa `COST_ERASES_EDGE` uyarısı verilir.

## Çoklu test

- **`n_tests_in_family`:** Aynı çağrıda yapılan test sayısı. `weekday_effect`'te 5, `large_move_reversal`'da
  ufuk sayısı; bu ikisinde Holm düzeltmeli p (`welch_p_holm`) de verilir. Diğerlerinde 1.
- **`multiple_testing_note`:** Her çıktıda bulunur. Tek hipotezde bile, örüntü **veriye bakılarak
  seçildiyse** (çok sayıda dizi, eşik veya gün denendiyse) p-değeri iyimserdir. 2⁵ = 32 farklı
  U/D dizisi olduğu için birkaç tanesinin şansla "anlamlı" çıkması beklenir (PDF §12).
- **Örneklem dışı sonuç belirleyicidir.**

## Kararlılık (`stability`)

Birincil etki ve p-değeri her dönem için ayrı hesaplanır:

| Şablon | Birincil etki | Birincil p |
|---|---|---|
| `week_sequence`, `streak_reversal` | `mean_diff` | `welch_p` |
| `large_move_reversal` | `primary_horizon`'da `mean_diff` | `primary_horizon`'da `welch_p` |
| `weekday_effect` | Her gün için diğer günlere göre fark | `welch_p_holm` |

| Sonuç | Kural (sırayla) |
|---|---|
| `not_significant` | Örneklem içinde p ≥ 0,05 (veya hesaplanamadı) |
| `reversed` | Örneklem dışında etkinin işareti ters |
| `stable` | Aynı yön ve örneklem dışında da p < 0,05 |
| `weakened` | Aynı yön ama örneklem dışında p ≥ 0,05 |

Örneklem dışı dönem verilmezse `stability` null olur; ancak örneklem içi anlamsızsa yine
`not_significant`'tır.

## Uyarılar

| Kod | Durum |
|---|---|
| `LOW_SAMPLE` | Koşulun gerçekleştiği gözlem (hafta, olay, gün) sayısı < 20; örneklem içinde ise gate `INVESTIGATE` |
| `PARTIAL_WEEKS_EXCLUDED` | Tam olmayan haftalar dışarıda bırakıldı |
| `END_CLIPPED` | Dönem as_of'ta kesildi |
| `COST_ERASES_EDGE` | Maliyet sonrası ortalamanın işareti değişiyor |

## Sınırlamalar

- **Örneklemler küçüktür.** 2,7 yılda ~115 tam hafta vardır; DDD gibi bir koşul ~20 kez gerçekleşir.
- **Örtüşme:** Ardışık olay pencereleri çakışabilir; gözlemler tam bağımsız değildir.
- **Getiriler nominal TL'dir.** Yüksek enflasyon döneminde koşulsuz ortalama zaten pozitiftir; bu
  yüzden karşılaştırma koşulsuz değere göre yapılır.
- **Takvim örüntüleri kalıcı değildir** (PDF §12). Bulunan bir örüntü piyasa yapısı, tatil düzeni veya
  likidite değişince kaybolabilir. Bu yüzden örneklem dışı test zorunludur.

**`primary_horizon` varsayılanı (2026-11-29, bist-ft2 hazırlığı):** alan kompakt şemada gizlidir
(gelişmiş). Önceden varsayılan sabit 3'tü; ufuk listesinde 3 yoksa (ör. "1 ve 5 gün") çağrı
INVALID_PARAMS alıyor, model nedenini şemada göremiyordu. Yeni kural: verilmezse 3 ufuklardaysa 3,
değilse en küçük ufuk. Açıkça verilen ve ufuklarda olmayan değer yine INVALID_PARAMS. Önceden geçerli
olan her çağrının zarfı aynı kalır (test).
