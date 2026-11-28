# Teknik dönüş olayları (olay çalışması)

- **Hesap:** `bist.analytics.events`. Saf fonksiyonlardır, veri okumaz.
- **Araç:** `detect_reversal_events` ([tools.md](tools.md)).
- **Parametreler:** Tek yerdedir, `EventParams` (`DEFAULT_EVENT_PARAMS`); zarfın `params.event_params`
  alanında görünür. İndikatör parametreleri `IndicatorParams` ([indicators.md](indicators.md)).

PDF §8: Teknik olay, zaman damgalı bir araştırma olayıdır. Sistem olayı, o andaki piyasa durumunu
ve sabit ufuklardaki ileri getiriyi kaydeder.

## Olaylar (olay günü t; düzeltilmiş OHLC)

| Olay | Yön | Tanım |
|---|---|---|
| `bb_lower_touch` | ↑ | L_t ≤ BB_alt_t. Ardışık dokunuş günleri tek olaydır; olay günü ilk gündür. |
| `bb_upper_touch` | ↓ | H_t ≥ BB_üst_t; ardışık günler tek olay. |
| `bb_middle_test` | olaya göre | L_t ≤ BB_orta_t ≤ H_t ve önceki 5 kapanışın (`middle_side_days`) hepsi bandın aynı tarafında. Yukarıdan gelirse ↑ (destek testi), aşağıdan gelirse ↓ (direnç testi). Ardışık günler tek olay. |
| `rsi_trough` | ↑ | Teyitli dönüş: RSI_{t−1}, t−5..t−1 aralığının en düşüğü ve ≤ 35 (`rsi_low`); RSI_t > RSI_{t−1}. |
| `rsi_peak` | ↓ | Ayna tanım: en yüksek, ≥ 65 (`rsi_high`), RSI_t < RSI_{t−1}. |
| `supertrend_flip_up` / `_down` | ↑ / ↓ | Supertrend yönü t−1'de down (up), t'de up (down). |
| `kama_cross_up` / `_down` | ↑ / ↓ | C_{t−1} ≤ KAMA_{t−1} ve C_t > KAMA_t (aşağı yönde tersi). |
| `cloud_breakout_up` / `_down` | ↑ / ↓ | C_{t−1} ≤ bulut_üst_{t−1} ve C_t > bulut_üst_t (aşağı yönde: C_{t−1} ≥ bulut_alt_{t−1} ve C_t < bulut_alt_t). |

## Durum kaydı ve koşul sözlüğü (t günü itibarıyla)

Koşullar sabit bir sözlükten seçilir; serbest metin veya DSL yoktur. Değer bilinmiyorsa (ısınma,
hacim yok) koşul `null` olur ve o olay ilgili hücreye girmez.

| Koşul | Tanım |
|---|---|
| `rsi_low` / `rsi_high` | RSI_t son 5 günün (t dahil) en düşüğü ve ≤ 35 / en yükseği ve ≥ 65 |
| `high_volume` | volume_ratio = hacim_t / medyan(hacim_{t−20..t−1}) ≥ 1,5 (ham hacim) |
| `supertrend_up` / `supertrend_down` | Supertrend yönü |
| `above_cloud` / `in_cloud` / `below_cloud` | C_t'nin Ichimoku bulutuna göre konumu |
| `kama_rising` / `kama_flat` / `kama_falling` | kama_slope_5d = KAMA_t / KAMA_{t−5} − 1; \|eğim\| < %0,5 → flat |
| `market_up` / `market_down` | XU100 kapanışı XU100 SMA50'nin üstünde/altında (XU100'ün eksik günlerinde t'ye kadarki son değer) |
| `high_vol` / `low_vol` | atr_pct_t = ATR_t / C_t, kendi geçmişinin t'ye kadar genişleyen medyanının üstünde/altında |
| `macd_hist_rising` / `macd_hist_falling` (bist-ft2, 2026-11-29) | MACD histogramı (12/26/9, düzeltilmiş kapanış, ısınma DATA_START'tan; docs/indicators.md) hist_t > hist_{t−1} / hist_t < hist_{t−1}; eşitse ikisi de değil. Yalnız t ve t−1 kullanılır (look-ahead yok). "MACD pozitif", "sinyal kesişimi" gibi diğer MACD durumları koşul değildir (harness `macd_condition` desteklenmeyen kalır) |

**`rsi_trough` (olay) ile `rsi_low` (koşul) farkı:**

| | Ne zaman doğru | Kullanım |
|---|---|---|
| `rsi_trough` olayı | Dip **dün** (t−1) oluştu ve **bugün** (t) RSI yükseldi: dip teyit edildi | Olay ailesi: olay günü t |
| `rsi_low` koşulu | RSI **bugün** son 5 günün en düşüğü ve ≤ 35: henüz dönüş yok | Başka bir olayın (ör. Bollinger alt bant dokunuşu) anındaki durum |

İkisi de geleceğe bakmaz. "Yerel dip" (t'nin iki yanındaki değerlere göre en düşük) tanımı geleceği
kullandığı için **kullanılmaz**.

## Ölçümler (ufuk h ∈ {1, 3, 5, 10} işlem günü)

| Ölçüm | Tanım |
|---|---|
| `ret_h` | C_{t+h} / C_t − 1 (düzeltilmiş kapanış) |
| `mfe_h` | Lehte en büyük hareket, kapanış bazlı. ↑ olayda max(C_{t+1..t+h})/C_t − 1, ↓ olayda 1 − min(C_{t+1..t+h})/C_t (pozitif = lehte) |
| `strength_h` | reversal_strength = yön × ret_h / atr_pct_t (oynaklığa göre normalize; pozitif = beklenen yönde) |

**Başarı tanımları:**

| Tanım | Kural | Not |
|---|---|---|
| **Varsayılan** (`success_ret`) | Yönlü ret_h > 0: ↑ olayda ret_h > 0, ↓ olayda ret_h < 0 | Özet ve p-değeri bu tanıma ve **h = 5**'e göre |
| İkinci (`success_mfe`) | mfe_h > 0: ufuk içinde herhangi bir kapanışta lehte hareket | PDF'teki "5 gün içinde yükseldi" ifadesine karşılık gelir; daha gevşektir |

High/low yerine kapanış kullanılmasının nedeni: gün içi en yüksek fiyatla mfe neredeyse her zaman
pozitif çıkar ve bilgi taşımaz.

## Taban oran ve anlamlılık

- **Taban oran:** Pencerenin **tüm işlem günleri** aynı yönde sahte olay sayılır ve aynı istatistikler
  hesaplanır.
  - Olay başarısının, piyasanın o dönemdeki genel eğiliminden fazla olup olmadığını gösterir.
    Örnek: yükselen bir piyasada her günün 5 günlük getirisi çoğunlukla pozitiftir.
  - Rastgele örnekleme yerine tüm günler kullanılır; sonuç deterministiktir.
  - `bb_middle_test`'te taban oran, olayların yön dağılımına göre ağırlıklandırılır.
- **Fark:** `baseline` alanı ufuk başına `success_rate_diff_pct` ve `mean_return_diff_pct` verir
  (olay − taban).
- **p-değeri:** Her hücrede (summary, by_condition, by_regime), h = 5 başarı oranının taban orana karşı
  **tek taraflı binom testi** (`scipy.stats.binomtest`, alternative = "greater"). Yanında her zaman
  `n` vardır.
- **`LOW_SAMPLE`:** Bir hücrede h = 5 için n < 10 ise uyarı verilir. Özet hücresinde n < 10 ise gate
  `INVESTIGATE` olur.

**Örtüşen olaylar ve p-değerleri.** İki olay arasında 5 işlem gününden az fark varsa ileri getiri
pencereleri çakışır (`n_overlapping`, h = 5). Bu olaylar bağımsız değildir. Binom testi bağımsızlık
varsaydığı için **p-değerleri iyimser olabilir**. Ayrıca çok sayıda olay × koşul × ufuk
kombinasyonu denendiğinde bazı düşük p-değerleri şansla çıkar (çoklu test riski, PDF §12). p-değerleri
kanıtın gücü için bir gösterge olarak okunmalıdır; tek başına karar ölçütü değildir.

## Look-ahead önlemleri

- **Olaylar ve durum kaydı yalnız t ve öncesi veriyle hesaplanır.** Özellik testi: t sonrası fiyat ve
  hacimler rastgele değiştirildiğinde t'ye kadarki olay kümesi, durumlar ve koşullar değişmez
  (`test_events_and_states_do_not_use_future_prices`).
- **`rsi_trough` olayı t−1'deki dibin t gününde teyidiyle oluşur.** Olay tarihi t'dir; işlem t
  kapanışında mümkündür.
- **İleri getiriler yalnız as_of'a kadarki veriyle ölçülür.** t+h > as_of ise olay o ufuk için
  **tamamlanmamış** sayılır: istatistiğe girmez, `n_incomplete` ile sayılır ve `INCOMPLETE_FORWARD`
  uyarısı verilir.
- **Başarı ve başarısızlık sayıları** ufuk başına araçtan gelir: `success_ret` ve
  `failure_ret = n − success_ret` (yalnız tamamlanmış olaylar). Model görünümünün `summary`
  bölümünde ikisi de vardır (Q3: "success/failure count"; model sayı hesaplamaz).
- **Ichimoku bulutu t−26 verisiyle çizilir; chikou kullanılmaz** ([indicators.md](indicators.md)).
- **Isınma:** İndikatörler DATA_START'tan itibaren hesaplanır. İndikatörü henüz tanımlı olmayan
  günlerde olay oluşmaz.
