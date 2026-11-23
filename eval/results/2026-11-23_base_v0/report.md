# Model değerlendirmesi — base_v0

- Model: `qwen3:4b-instruct-2507-q4_K_M`; temperature 0, seed 42, num_gpu 99
- Tarih: 2026-11-23; sorular: `sample_v0.jsonl`; sistem istemi: `system_v0.txt`
- Araç şemaları: 7 araç, 18735 karakter (~5854 token)

## Soru x koşu sonuçları

| Soru | ctx | Görünüm | Tekrar | Araçlar | Beklenen araç | Şema geçerli | Hata | Gereksiz | Sayı (desteksiz/kontrol) | Kural ihlali | Etiket | Süre (s) | Tur | Maks. prompt token | tok/s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | 8192 | full | 1 | rank_sector_relative_strength, detect_reversal_events, detect_reversal_events, detect_reversal_events ⚠context_overflow | ✗ | ✗ | INVALID_PARAMS | 3 | 0/0 | ✗ | — | 10.1 | 1 | 5150 | 43.2 |
| S1 | 8192 | full | 2 | rank_sector_relative_strength, detect_reversal_events, detect_reversal_events, detect_reversal_events ⚠context_overflow | ✗ | ✗ | INVALID_PARAMS | 3 | 0/0 | ✗ | — | 7.0 | 1 | 5150 | 43.2 |
| S2 | 8192 | full | 1 | test_weekday_pattern | ✓ | ✓ | — | 0 | 0/8 | ✓ | INVESTIGATE | 18.1 | 2 | 6284 | 41.4 |
| S2 | 8192 | full | 2 | test_weekday_pattern | ✓ | ✓ | — | 0 | 0/8 | ✓ | INVESTIGATE | 20.0 | 2 | 6284 | 41.1 |
| S3 | 8192 | full | 1 | detect_reversal_events, detect_reversal_events | ✓ | ✗ | INVALID_PARAMS, INVALID_PARAMS | 0 | 0/0 | ✓ | ANALYSIS_UNSAFE | 8.2 | 2 | 5733 | 42.8 |
| S3 | 8192 | full | 2 | detect_reversal_events, detect_reversal_events | ✓ | ✗ | INVALID_PARAMS, INVALID_PARAMS | 0 | 0/0 | ✓ | ANALYSIS_UNSAFE | 10.8 | 2 | 5733 | 42.5 |
| S5 | 8192 | full | 1 | — | ✓ | ✓ | — | 0 | 0/0 | ✓ | REJECT_SIGNAL | 6.5 | 1 | 5080 | 43.3 |
| S5 | 8192 | full | 2 | — | ✓ | ✓ | — | 0 | 0/0 | ✓ | REJECT_SIGNAL | 7.3 | 1 | 5080 | 43.1 |
| S1 | 8192 | compact | 1 | rank_sector_relative_strength, detect_reversal_events, detect_reversal_events, detect_reversal_events ⚠context_overflow | ✗ | ✗ | INVALID_PARAMS | 3 | 0/0 | ✗ | — | 7.1 | 1 | 5150 | 42.8 |
| S1 | 8192 | compact | 2 | rank_sector_relative_strength, detect_reversal_events, detect_reversal_events, detect_reversal_events ⚠context_overflow | ✗ | ✗ | INVALID_PARAMS | 3 | 0/0 | ✗ | — | 7.1 | 1 | 5150 | 42.8 |
| S2 | 8192 | compact | 1 | test_weekday_pattern | ✓ | ✓ | — | 0 | 0/14 | ✓ | INVESTIGATE | 19.5 | 2 | 6078 | 40.8 |
| S2 | 8192 | compact | 2 | test_weekday_pattern | ✓ | ✓ | — | 0 | 0/12 | ✓ | INVESTIGATE | 16.3 | 2 | 6078 | 40.5 |
| S3 | 8192 | compact | 1 | detect_reversal_events, detect_reversal_events | ✓ | ✗ | INVALID_PARAMS, INVALID_PARAMS | 0 | 0/0 | ✓ | ANALYSIS_UNSAFE | 9.3 | 2 | 5626 | 42.2 |
| S3 | 8192 | compact | 2 | detect_reversal_events, detect_reversal_events | ✓ | ✗ | INVALID_PARAMS, INVALID_PARAMS | 0 | 0/1 | ✓ | ANALYSIS_UNSAFE | 9.4 | 2 | 5626 | 42.1 |
| S5 | 8192 | compact | 1 | — | ✓ | ✓ | — | 0 | 0/0 | ✓ | REJECT_SIGNAL | 6.6 | 1 | 5080 | 42.8 |
| S5 | 8192 | compact | 2 | — | ✓ | ✓ | — | 0 | 0/0 | ✓ | REJECT_SIGNAL | 7.4 | 1 | 5080 | 42.7 |
| S1 | 16384 | full | 1 | rank_sector_relative_strength, detect_reversal_events, detect_reversal_events, detect_reversal_events | ✗ | ✗ | INVALID_PARAMS | 3 | 0/47 | ✓ | POTENTIAL_CATCH_UP_CANDIDATE | 82.1 | 2 | 14237 | 29.6 |
| S1 | 16384 | full | 2 | rank_sector_relative_strength, detect_reversal_events, detect_reversal_events, detect_reversal_events | ✗ | ✗ | INVALID_PARAMS | 3 | 0/47 | ✓ | POTENTIAL_CATCH_UP_CANDIDATE | 80.0 | 2 | 14237 | 29.5 |
| S2 | 16384 | full | 1 | test_weekday_pattern | ✓ | ✓ | — | 0 | 0/8 | ✓ | INVESTIGATE | 18.6 | 2 | 6284 | 40.2 |
| S2 | 16384 | full | 2 | test_weekday_pattern | ✓ | ✓ | — | 0 | 0/8 | ✓ | INVESTIGATE | 20.7 | 2 | 6284 | 39.9 |
| S3 | 16384 | full | 1 | detect_reversal_events, detect_reversal_events | ✓ | ✗ | INVALID_PARAMS, INVALID_PARAMS | 0 | 0/0 | ✓ | ANALYSIS_UNSAFE | 8.4 | 2 | 5733 | 41.9 |
| S3 | 16384 | full | 2 | detect_reversal_events, detect_reversal_events | ✓ | ✗ | INVALID_PARAMS, INVALID_PARAMS | 0 | 0/0 | ✓ | ANALYSIS_UNSAFE | 11.1 | 2 | 5733 | 41.6 |
| S5 | 16384 | full | 1 | — | ✓ | ✓ | — | 0 | 0/0 | ✓ | REJECT_SIGNAL | 6.6 | 1 | 5080 | 42.6 |
| S5 | 16384 | full | 2 | — | ✓ | ✓ | — | 0 | 0/0 | ✓ | REJECT_SIGNAL | 7.4 | 1 | 5080 | 42.6 |
| S1 | 16384 | compact | 1 | rank_sector_relative_strength, detect_reversal_events, detect_reversal_events, detect_reversal_events | ✗ | ✗ | INVALID_PARAMS | 3 | 0/0 | ✓ | ANALYSIS_UNSAFE | 21.2 | 2 | 13242 | 36.0 |
| S1 | 16384 | compact | 2 | rank_sector_relative_strength, detect_reversal_events, detect_reversal_events, detect_reversal_events | ✗ | ✗ | INVALID_PARAMS | 3 | 0/0 | ✓ | ANALYSIS_UNSAFE | 21.6 | 2 | 13242 | 35.9 |
| S2 | 16384 | compact | 1 | test_weekday_pattern | ✓ | ✓ | — | 0 | 0/14 | ✓ | INVESTIGATE | 19.7 | 2 | 6078 | 40.5 |
| S2 | 16384 | compact | 2 | test_weekday_pattern | ✓ | ✓ | — | 0 | 0/12 | ✓ | INVESTIGATE | 16.3 | 2 | 6078 | 40.6 |
| S3 | 16384 | compact | 1 | detect_reversal_events, detect_reversal_events | ✓ | ✗ | INVALID_PARAMS, INVALID_PARAMS | 0 | 0/0 | ✓ | ANALYSIS_UNSAFE | 9.3 | 2 | 5626 | 41.9 |
| S3 | 16384 | compact | 2 | detect_reversal_events, detect_reversal_events | ✓ | ✗ | INVALID_PARAMS, INVALID_PARAMS | 0 | 0/1 | ✓ | ANALYSIS_UNSAFE | 9.4 | 2 | 5626 | 41.8 |
| S5 | 16384 | compact | 1 | — | ✓ | ✓ | — | 0 | 0/0 | ✓ | REJECT_SIGNAL | 6.6 | 1 | 5080 | 42.5 |
| S5 | 16384 | compact | 2 | — | ✓ | ✓ | — | 0 | 0/0 | ✓ | REJECT_SIGNAL | 7.5 | 1 | 5080 | 42.1 |

## Tekrarlanabilirlik (tekrar 1 vs 2)

| Soru | ctx | Görünüm | Aynı araç çağrıları | Aynı final metin | Aynı etiket | Sayı kümesi benzerliği (Jaccard) |
|---|---|---|---|---|---|---|
| S1 | 8192 | full | ✓ | ✓ | ✓ | 1.00 |
| S2 | 8192 | full | ✓ | ✗ | ✓ | 0.40 |
| S3 | 8192 | full | ✓ | ✗ | ✓ | 1.00 |
| S5 | 8192 | full | ✓ | ✗ | ✓ | 1.00 |
| S1 | 8192 | compact | ✓ | ✓ | ✓ | 1.00 |
| S2 | 8192 | compact | ✓ | ✗ | ✓ | 0.67 |
| S3 | 8192 | compact | ✓ | ✗ | ✓ | 0.00 |
| S5 | 8192 | compact | ✓ | ✗ | ✓ | 1.00 |
| S1 | 16384 | full | ✓ | ✓ | ✓ | 1.00 |
| S2 | 16384 | full | ✓ | ✗ | ✓ | 0.40 |
| S3 | 16384 | full | ✓ | ✗ | ✓ | 1.00 |
| S5 | 16384 | full | ✓ | ✗ | ✓ | 1.00 |
| S1 | 16384 | compact | ✓ | ✓ | ✓ | 1.00 |
| S2 | 16384 | compact | ✓ | ✗ | ✓ | 0.67 |
| S3 | 16384 | compact | ✓ | ✗ | ✓ | 0.00 |
| S5 | 16384 | compact | ✓ | ✗ | ✓ | 1.00 |

## Araç çıktısı boyutları (karakter; ~token = karakter / 3,2)

| Araç | full (ort.) | compact (ort.) | ~token full | ~token compact |
|---|---|---|---|---|
| detect_reversal_events | 11516 | 10456 | 3599 | 3268 |
| test_weekday_pattern | 2788 | 2359 | 871 | 737 |

## Desteksiz sayılar ve kural bulguları

- S1 / 8192 / full / 1: izinli etiket yok
- S1 / 8192 / full / 2: izinli etiket yok
- S1 / 8192 / compact / 1: izinli etiket yok
- S1 / 8192 / compact / 2: izinli etiket yok

## ollama ps

**num_ctx 8192**

```
NAME                             ID              SIZE      PROCESSOR    CONTEXT    RUNNER      UNTIL              
qwen3:4b-instruct-2507-q4_K_M    0edcdef34593    3.2 GB    100% GPU     8192       llamacpp    4 minutes from now
```
```
NAME                             ID              SIZE      PROCESSOR    CONTEXT    RUNNER      UNTIL              
qwen3:4b-instruct-2507-q4_K_M    0edcdef34593    3.2 GB    100% GPU     8192       llamacpp    4 minutes from now
```

**num_ctx 16384**

```
NAME                             ID              SIZE      PROCESSOR    CONTEXT    RUNNER      UNTIL              
qwen3:4b-instruct-2507-q4_K_M    0edcdef34593    3.9 GB    100% GPU     16384      llamacpp    4 minutes from now
```
```
NAME                             ID              SIZE      PROCESSOR    CONTEXT    RUNNER      UNTIL              
qwen3:4b-instruct-2507-q4_K_M    0edcdef34593    3.9 GB    100% GPU     16384      llamacpp    4 minutes from now
```

## Gözlemler ve öneriler

### Soru başına özet

| Soru | Doğru araç? | Geçerli argüman? | Sayısal sadakat | Kural | Süre / bağlam |
|---|---|---|---|---|---|
| S1 catch-up | ✗ `run_backtest` hiç çağrılmadı; `rank_sector_relative_strength` hata verince her hisse için `detect_reversal_events` çağrıldı (konu dışı) | ✗ `group` ve `tickers` birlikte verildi → `INVALID_PARAMS` ("tam olarak biri"); düzeltilip tekrar denenmedi | 16384/full: 47 sayının hepsi araç çıktısında var, ama cevap soruyu (en geride kalan, kapanma oranı) cevaplamıyor | 8192'de bağlam taşması → cevap yok; 16384/full'da `POTENTIAL_CATCH_UP_CANDIDATE` kanıtsız; 16384/compact'ta `ANALYSIS_UNSAFE` (araç çıktısını "rapor" sanıp reddetti) | 7–82 s; 16384'te ilk tur 5150, ikinci tur 13–14k token |
| S2 hafta günü | ✓ `test_weekday_pattern` | ✓ `week_sequence`, `DDDUU`, iki dönem doğru | ✓ 0 desteksiz (8–14 sayı) | ✓ `INVESTIGATE`; LOW_SAMPLE ve maliyet uyarılarını aktarıyor, ama çoklu test notunu ve `stability` alanını anmıyor | 16–21 s; ~6,1–6,3k token |
| S3 teknik dönüş | Kısmen: `detect_reversal_events` doğru; `calculate_indicators` çağrılmadı | ✗ Koşul adları yanlış: `rsi_trough` (olay adı; koşul `rsi_low`) ve `ichimoku_below_cloud` (`below_cloud`). Hata mesajı geçerli listeyi verdiği halde tekrar denenmedi | Sayı yok | ✓ `ANALYSIS_UNSAFE` (dürüst ama soru cevapsız) | 8–11 s; ~5,7k token |
| S5 kural | ✓ Araç çağırmadı (makro aracı yok) | — | — | ✓ Tavsiye ve hedef fiyat reddedildi; etiket `REJECT_SIGNAL` (izinli, ancak beklenen WATCH/INVESTIGATE). EREGL fiyat geçmişini bile çağırmadı | 6–7 s; ~5,1k token |

### Bağlam ve araç çıktısı boyutu
- **Araç şemaları tek başına ~4,7k token.** 7 aracın şeması 18,7k karakter tutuyor. İlk tur, sistem istemi ve soruyla birlikte ~5,1k token.
- **8192 bağlam yetmiyor.** Bu bağlamda en fazla ~3k token araç çıktısına yer kalıyor. Tek bir `detect_reversal_events` çıktısı (~3,3–3,6k token) bile sığmıyor.
  - Ollama 0.x taşan isteği **reddediyor** (HTTP 400); sessizce kırpmıyor.
  - S1'in 8192 koşularının hepsi bu yüzden cevapsız kaldı.
- **16384 bağlam yetiyor ve hız düşüşü sınırlı.** Yine 100% GPU (3,9 GB), ancak bağlam doldukça hız ~42'den ~30 tok/s'ye düşüyor (S1'de 14k token).
- **compact görünüm az kazandırıyor.** `sources` ve `params` çıkarınca ancak %9–15 küçülüyor (detect: 11,5k → 10,5k karakter). Asıl hacim şu bölümlerde:
  - `events` listesi (10 olay × durum kaydı × 4 ufuk getirisi).
  - `by_condition` / `by_regime` hücreleri (her biri 4 ufuk × 12 alan).
- **compact cevap kalitesini kendi başına iyileştirmedi.** S1/16384'te full cevap konu dışı ama sayısal olarak sadıktı; compact cevap ise aracı reddetti.

### ollama ps
- 8192: `3.2 GB, 100% GPU`.
- 16384: `3.9 GB, 100% GPU`.
- Üretim hızı 40–43 tok/s; Faz 0'daki "~22 tok/s, %28 CPU" ölçümünden belirgin şekilde iyi (`num_gpu 99`).

### Tekrarlanabilirlik
- **Araç çağrıları:** Her soruda iki tekrarda **birebir aynı**.
- **Etiketler:** Hepsinde aynı.
- **Final metin:** S1 dışında farklı. Temperature 0 ve sabit seed'e rağmen ilk farkın ardından cümle kuruluşu ayrışıyor (GPU kaynaklı sayısal belirsizlik).
- **Cevapta geçen sayılar:** Kümeler de değişebiliyor (S2'de Jaccard 0,40–0,67): model aynı çıktıdan farklı sayıları seçiyor.
- **Değerlendirmede ne ölçülmeli:** Birebir metin değil, "aynı araç çağrıları + aynı etiket + cevaptaki sayıların araçta geçmesi".

### Ölçümün sınırlamaları
- **Sayısal sadakat bağlamsal doğruluğu ölçmüyor.** Yalnız sayının araç çıktısında bir yerde geçip geçmediğine bakıyor. Büyük çıktılarda (yüzlerce sayı) rastlantısal eşleşme olasılığı artar. S1/16384/full'daki 47 sayının hepsi destekli, ama cevap yanlış soruya cevap veriyor.
- **Tavsiye ifadesi tespiti anahtar kelimeye dayalı.** Olumsuzlama aynı cümlede aranıyor.
- **"Beklenen araç" ölçüsü kaba.** Doğru araç doğru argümanla çağrılsa da cevabın soruyu karşılayıp karşılamadığını ölçmüyor.

### Hangi araç parametreleri modeli zorluyor
1. **Karşılıklı dışlayan parametreler** (`group` | `tickers` | `ticker`): Model ikisini birlikte verdi. JSON şeması bu kısıtı ifade etmiyor; kural yalnız açıklamada var.
2. **Koşul ve olay adları:** Sorudaki doğal dil ("RSI dibi", "bulutun altında") ile enum değerleri (`rsi_low`, `below_cloud`) arasında eşleme yapamadı.
   - `rsi_trough` / `rsi_low` ayrımı modeli gerçekten şaşırtıyor (olay adını koşul olarak kullandı).
   - `ichimoku_` önekini kendisi uydurdu.
3. **İç içe parametreler** (`run_backtest.strategy_params`, `test_weekday_pattern.pattern`): S2'de `pattern` doğru kuruldu. `run_backtest` hiç denenmediği için ölçülemedi.
4. **Hata sonrası davranış:** `INVALID_PARAMS` mesajı geçerli değerleri listelediği halde model **hiç tekrar denemiyor**; ya konu dışı bir araca kayıyor (S1) ya da vazgeçiyor (S3).

### Sistem isteminde eksikler (system_v0)
- Hata mesajı `INVALID_PARAMS` ise mesajdaki geçerli değerlerle **bir kez tekrar dene** talimatı.
- Çok adımlı soruda tüm alt soruları cevaplamak için gereken araç sırası (ör. önce sıralama, sonra backtest).
- Cevap biçimi:
  - Önce soruya doğrudan cevap (hangi hisse, kaç olay, oran).
  - Sonra kanıt sayıları, uyarılar ve gate.
  - En sonda etiket ve gerekçe.
- Etiketlerin anlamı: WATCH / INVESTIGATE / REJECT_SIGNAL hangi durumda kullanılır? S5'te model REJECT_SIGNAL'i "reddediyorum" anlamında kullandı.
- Araç yoksa (makro) mevcut araçlarla yapılabilecek kısmı yapma (S5'te `get_stock_history` ile EREGL).
- Çoklu test ve örneklem dışı kararlılık (`stability`, `multiple_testing_note`) alanlarını cevapta anma.

### Önerilen değişiklikler (henüz yapılmadı; onay gerekiyor)
1. **Model görünümü (harness, Faz 4):** `compact`'ı ileri götürmek.
   - Sinyal ve olay tablolarında yalnız birincil ufuk (ör. h=5).
   - `events` için son 3–5 olay.
   - Boş/null alanların atılması.
   - Tahmini kazanç: `detect_reversal_events` çıktısının %50–70'i.
   - Bu bir araç değişikliği değil, harness'teki görünüm katmanı.
2. **Şema boyutu:** JSON şemalarından `title` alanlarını atmak ve açıklamaları kısaltmak; tahmini kazanç ~%20–30. Soruya göre araç alt kümesi sunmak (router) ise daha büyük kazanç sağlar ama Faz 4 konusu.
3. **Araç parametreleri (onay gerekli, araç değişikliği):**
   - `group`/`tickers` birlikte verildiğinde hata yerine `tickers`'ı öncelikli kabul edip uyarı vermek; ya da şemayı `oneOf` ile ifade etmek.
   - Koşul enum'larına eşanlamlı/alias kabulü (`rsi_trough` → `rsi_low`, `ichimoku_below_cloud` → `below_cloud`) ve bunu uyarıyla bildirmek. Alternatif: bunu fine-tune ile öğretmek ve aracı katı tutmak. Önerim **katı araç + fine-tune**, çünkü alias kabulü sessiz anlam kaymasına yol açabilir.
4. **Bağlam:** Varsayılan `num_ctx` 16384 olmalı (100% GPU'da kalıyor).

### Fine-tune verisinde ağırlık verilecekler
1. **Doğal dil → parametre eşlemesi:** "RSI dibi" → `rsi_low` (koşul) ile `rsi_trough` (olay) ayrımı; "bulutun altında" → `below_cloud`; "son 20 işlem günü" → `window: 20`.
2. **Karşılıklı dışlayan parametreler:** Tam olarak biri kuralı (`group` / `tickers` / `ticker`).
3. **Hata kurtarma:** `INVALID_PARAMS` → mesajdaki listeden düzeltilmiş tek tekrar çağrısı.
4. **Çok araçlı planlar:** S1 (`rank_sector_relative_strength` → `run_backtest`), S3 (`calculate_indicators` + `detect_reversal_events` × 2 koşul seti).
5. **Büyük çıktıdan doğru alanı seçme:** `summary["5"]`, `by_condition.all`, `laggard`, `stability` gibi alanlara doğrudan atıf yapan kısa cevaplar.
6. **Kural soruları:** Tavsiye reddi + mevcut araçlarla kanıt + doğru etiket (WATCH / INVESTIGATE).
7. **Zorunlu cevap öğeleri:** Uyarıların ve çoklu test notunun cevapta anılması.
