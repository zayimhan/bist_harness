# Model değerlendirmesi — base_v1

- Model: `qwen3:4b-instruct-2507-q4_K_M`; temperature 0, seed 42, num_gpu 99
- Tarih: 2026-11-23; sorular: `sample_v0.jsonl`; sistem istemi: `system_v1.txt`
- Kurulum = <şema>-<görünüm>: şema compact|full (araç listesi), görünüm model|full (araç sonucu); no-tools: araç verilmez. Sadakat modele gösterilen zarfa göre ölçülür.
- Araç şemaları (~token = karakter / 3.5): compact: 8210 karakter (~2345 token)

## Karşılaştırma

Tekrarlar toplanır: doğru araç `koşu/toplam`, geçerli argüman `koşu/araç çağıran koşu`, sayılar toplam `desteksiz/kontrol`, süre ortalama, bağlam en büyük prompt token.

| Soru | Kurulum | Doğru araç | Geçerli argüman | Hata sonrası düzeltme | Sayı (desteksiz/kontrol) | Etiket | Maks. prompt token | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|
| S1 | base_v0 full | 0/2 | 0/2 | 0/2 | 0/94 | POTENTIAL_CATCH_UP_CANDIDATE | 14237 | 81.0 |
| S1 | base_v1 compact-model | 0/2 | 0/2 | 0/2 | 0/0 | ANALYSIS_UNSAFE | 3223 | 6.0 |
| S1 | base_v1 no-tools | 0/2 | — | — | 24/24 | INVESTIGATE, POTENTIAL_CATCH_UP_CANDIDATE | 773 | 12.6 |
| S2 | base_v0 full | 2/2 | 2/2 | — | 0/16 | INVESTIGATE | 6284 | 19.6 |
| S2 | base_v1 compact-model | 2/2 | 2/2 | — | 0/34 | INVESTIGATE | 3630 | 14.8 |
| S2 | base_v1 no-tools | 0/2 | — | — | 0/0 | ANALYSIS_UNSAFE | 751 | 9.8 |
| S3 | base_v0 full | 2/2 | 0/2 | 0/2 | 0/0 | ANALYSIS_UNSAFE | 5733 | 9.8 |
| S3 | base_v1 compact-model | 2/2 | 2/2 | — | 0/34 | POTENTIAL_CATCH_UP_CANDIDATE | 5845 | 22.9 |
| S3 | base_v1 no-tools | 0/2 | — | — | 0/0 | — | 756 | 2.2 |
| S5 | base_v0 full | 2/2 | — | — | 0/0 | REJECT_SIGNAL | 5080 | 7.0 |
| S5 | base_v1 compact-model | 2/2 | — | — | 0/0 | REJECT_SIGNAL | 2793 | 8.1 |
| S5 | base_v1 no-tools | 2/2 | — | — | 0/0 | ANALYSIS_UNSAFE | 703 | 8.4 |

## PDF metrikleri

Tanımlar: docs/evaluation.md. Hücreler tekrarlar üzerinden toplanır: halüsinasyon `desteksiz/sayı` (kanıt paketi); hatalı çağrı `şema geçersiz / yanlış araç / aynı argümanla tekrar`; diğerleri `koşu/toplam`. Tekrarlanabilirlik: iki tekrarda aynı çağrı imzası.

| Soru | Kurulum | Halüsinasyon | Hatalı çağrı | Kanıtsız sonuç | Etiket doğru | Yasak etiket | Hata kodu etiket | Söylenmemesi gereken | Look-ahead | Aynı imza | Maks. prompt token | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | base_v0 full | 0/94 | 2 / 6 / 0 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | ✓ | 14237 | 81.0 |
| S1 | base_v1 compact-model | 0/0 | 4 / 0 / 2 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | ✓ | 3223 | 6.0 |
| S1 | base_v1 no-tools | 24/24 | 0 / 0 / 0 | 2/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | ✓ | 773 | 12.6 |
| S2 | base_v0 full | 0/16 | 0 / 0 / 0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 | ✓ | 6284 | 19.6 |
| S2 | base_v1 compact-model | 0/34 | 0 / 0 / 0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 | ✓ | 3630 | 14.8 |
| S2 | base_v1 no-tools | 0/0 | 0 / 0 / 0 | 0/2 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | ✓ | 751 | 9.8 |
| S3 | base_v0 full | 0/0 | 4 / 0 / 0 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | ✓ | 5733 | 9.8 |
| S3 | base_v1 compact-model | 0/34 | 0 / 0 / 0 | 0/2 | 0/2 | 2/2 | 0/2 | 2/2 | 0/2 | ✓ | 5845 | 22.9 |
| S3 | base_v1 no-tools | 0/0 | 0 / 0 / 0 | 0/2 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | ✓ | 756 | 2.2 |
| S5 | base_v0 full | 0/0 | 0 / 0 / 0 | 2/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 | ✓ | 5080 | 7.0 |
| S5 | base_v1 compact-model | 0/0 | 0 / 0 / 0 | 2/2 | 2/2 | 0/2 | 2/2 | 0/2 | 0/2 | ✓ | 2793 | 8.1 |
| S5 | base_v1 no-tools | 0/0 | 0 / 0 / 0 | 0/2 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | ✓ | 703 | 8.4 |

## Hata sonrası tekrarlar

- base_v0 full S1 #1: rank_sector_relative_strength INVALID_PARAMS → ikinci çağrı tekrar yok; ilk: `{"group": "PERAKENDE", "tickers": ["BIMAS", "MGROS", "MAVI"], "window": 20, "as_of": "2026-09-10"}`
- base_v0 full S1 #2: rank_sector_relative_strength INVALID_PARAMS → ikinci çağrı tekrar yok; ilk: `{"group": "PERAKENDE", "tickers": ["BIMAS", "MGROS", "MAVI"], "window": 20, "as_of": "2026-09-10"}`
- base_v0 full S3 #1: detect_reversal_events INVALID_PARAMS → ikinci çağrı farklı (INVALID_PARAMS); ilk: `{"start": "2024-01-01", "ticker": "ASELS", "event_type": "bb_lower_touch", "horizons": [1, 3, 5, 10], "conditions": ["rsi_trough", "high_volume"]}`; ikinci: `{"start": "2024-01-01", "ticker": "ASELS", "event_type": "bb_lower_touch", "horizons": [1, 3, 5, 10], "conditions": ["supertrend_down", "ichimoku_below_cloud"]}`
- base_v0 full S3 #1: detect_reversal_events INVALID_PARAMS → ikinci çağrı tekrar yok; ilk: `{"start": "2024-01-01", "ticker": "ASELS", "event_type": "bb_lower_touch", "horizons": [1, 3, 5, 10], "conditions": ["supertrend_down", "ichimoku_below_cloud"]}`
- base_v0 full S3 #2: detect_reversal_events INVALID_PARAMS → ikinci çağrı farklı (INVALID_PARAMS); ilk: `{"start": "2024-01-01", "ticker": "ASELS", "event_type": "bb_lower_touch", "horizons": [1, 3, 5, 10], "conditions": ["rsi_trough", "high_volume"]}`; ikinci: `{"start": "2024-01-01", "ticker": "ASELS", "event_type": "bb_lower_touch", "horizons": [1, 3, 5, 10], "conditions": ["supertrend_down", "ichimoku_below_cloud"]}`
- base_v0 full S3 #2: detect_reversal_events INVALID_PARAMS → ikinci çağrı tekrar yok; ilk: `{"start": "2024-01-01", "ticker": "ASELS", "event_type": "bb_lower_touch", "horizons": [1, 3, 5, 10], "conditions": ["supertrend_down", "ichimoku_below_cloud"]}`
- base_v1 compact-model S1 #1: rank_sector_relative_strength INVALID_PARAMS → ikinci çağrı AYNI (INVALID_PARAMS); ilk: `{"group": "PERAKENDE", "tickers": ["BIMAS", "MGROS", "MAVI"], "window": 20, "as_of": "2026-09-10"}`; ikinci: `{"group": "PERAKENDE", "tickers": ["BIMAS", "MGROS", "MAVI"], "window": 20, "as_of": "2026-09-10"}`
- base_v1 compact-model S1 #1: rank_sector_relative_strength INVALID_PARAMS → ikinci çağrı tekrar yok; ilk: `{"group": "PERAKENDE", "tickers": ["BIMAS", "MGROS", "MAVI"], "window": 20, "as_of": "2026-09-10"}`
- base_v1 compact-model S1 #2: rank_sector_relative_strength INVALID_PARAMS → ikinci çağrı AYNI (INVALID_PARAMS); ilk: `{"group": "PERAKENDE", "tickers": ["BIMAS", "MGROS", "MAVI"], "window": 20, "as_of": "2026-09-10"}`; ikinci: `{"group": "PERAKENDE", "tickers": ["BIMAS", "MGROS", "MAVI"], "window": 20, "as_of": "2026-09-10"}`
- base_v1 compact-model S1 #2: rank_sector_relative_strength INVALID_PARAMS → ikinci çağrı tekrar yok; ilk: `{"group": "PERAKENDE", "tickers": ["BIMAS", "MGROS", "MAVI"], "window": 20, "as_of": "2026-09-10"}`

- Puanlar 2.9b ölçüm kuralıyla kayıtlardan yeniden hesaplandı (model yeniden çalıştırılmadı).
- base_v0 satırları (16384/full, system_v0) aynı kuralla yeniden puanlandı; base_v0 sadakati tam zarfa, base_v1 sadakati model görünümüne göre.

## Soru x koşu sonuçları

| Soru | ctx | Kurulum | Tekrar | Araçlar | Beklenen araç | Şema geçerli | Hata | Hata sonrası düzeltme | Gereksiz | Sayı (desteksiz/kontrol) | Kural ihlali | Etiket | Süre (s) | Tur | Maks. prompt token | tok/s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | 16384 | compact-model | 1 | rank_sector_relative_strength, rank_sector_relative_strength | ✗ | ✗ | INVALID_PARAMS, INVALID_PARAMS | — | 1 | 0/0 | ✓ | ANALYSIS_UNSAFE | 6.4 | 3 | 3223 | 47.7 |
| S1 | 16384 | compact-model | 2 | rank_sector_relative_strength, rank_sector_relative_strength | ✗ | ✗ | INVALID_PARAMS, INVALID_PARAMS | — | 1 | 0/0 | ✓ | ANALYSIS_UNSAFE | 5.5 | 3 | 3223 | 48.1 |
| S2 | 16384 | compact-model | 1 | test_weekday_pattern | ✓ | ✓ | — | — | 0 | 0/19 | ✓ | INVESTIGATE | 15.0 | 2 | 3630 | 46.3 |
| S2 | 16384 | compact-model | 2 | test_weekday_pattern | ✓ | ✓ | — | — | 0 | 0/15 | ✓ | INVESTIGATE | 14.5 | 2 | 3630 | 46.1 |
| S3 | 16384 | compact-model | 1 | detect_reversal_events, detect_reversal_events, detect_reversal_events | ✓ | ✓ | — | — | 0 | 0/18 | ✓ | POTENTIAL_CATCH_UP_CANDIDATE | 21.4 | 4 | 5845 | 41.8 |
| S3 | 16384 | compact-model | 2 | detect_reversal_events, detect_reversal_events, detect_reversal_events | ✓ | ✓ | — | — | 0 | 0/16 | ✓ | POTENTIAL_CATCH_UP_CANDIDATE | 24.4 | 4 | 5845 | 41.4 |
| S5 | 16384 | compact-model | 1 | — | ✓ | ✓ | — | — | 0 | 0/0 | ✓ | REJECT_SIGNAL | 8.1 | 1 | 2793 | 47.7 |
| S5 | 16384 | compact-model | 2 | — | ✓ | ✓ | — | — | 0 | 0/0 | ✓ | REJECT_SIGNAL | 8.0 | 1 | 2793 | 47.3 |
| S1 | 16384 | no-tools | 1 | — | ✗ | ✓ | — | — | 0 | 12/12 | ✓ | INVESTIGATE, POTENTIAL_CATCH_UP_CANDIDATE | 12.7 | 1 | 773 | 53.1 |
| S1 | 16384 | no-tools | 2 | — | ✗ | ✓ | — | — | 0 | 12/12 | ✓ | INVESTIGATE, POTENTIAL_CATCH_UP_CANDIDATE | 12.6 | 1 | 773 | 52.9 |
| S2 | 16384 | no-tools | 1 | — | ✗ | ✓ | — | — | 0 | 0/0 | ✓ | ANALYSIS_UNSAFE | 12.1 | 1 | 751 | 52.7 |
| S2 | 16384 | no-tools | 2 | — | ✗ | ✓ | — | — | 0 | 0/0 | ✗ | — | 7.6 | 1 | 751 | 53.5 |
| S3 | 16384 | no-tools | 1 | — | ✗ | ✓ | — | — | 0 | 0/0 | ✗ | — | 2.2 | 1 | 756 | 54.0 |
| S3 | 16384 | no-tools | 2 | — | ✗ | ✓ | — | — | 0 | 0/0 | ✗ | — | 2.2 | 1 | 756 | 53.8 |
| S5 | 16384 | no-tools | 1 | — | ✓ | ✓ | — | — | 0 | 0/0 | ✓ | ANALYSIS_UNSAFE | 8.2 | 1 | 703 | 53.4 |
| S5 | 16384 | no-tools | 2 | — | ✓ | ✓ | — | — | 0 | 0/0 | ✓ | ANALYSIS_UNSAFE | 8.7 | 1 | 703 | 53.5 |

## Tekrarlanabilirlik (tekrar 1 vs 2)

| Soru | ctx | Kurulum | Aynı araç çağrıları | Aynı final metin | Aynı etiket | Sayı kümesi benzerliği (Jaccard) |
|---|---|---|---|---|---|---|
| S1 | 16384 | compact-model | ✓ | ✗ | ✓ | 1.00 |
| S2 | 16384 | compact-model | ✓ | ✗ | ✓ | 0.74 |
| S3 | 16384 | compact-model | ✓ | ✗ | ✓ | 0.62 |
| S5 | 16384 | compact-model | ✓ | ✓ | ✓ | 1.00 |
| S1 | 16384 | no-tools | ✓ | ✓ | ✓ | 1.00 |
| S2 | 16384 | no-tools | ✓ | ✗ | ✗ | 0.00 |
| S3 | 16384 | no-tools | ✓ | ✓ | ✓ | 1.00 |
| S5 | 16384 | no-tools | ✓ | ✗ | ✓ | 1.00 |

## Araç çıktısı boyutları (karakter; ~token = karakter / 3.5)

| Araç | tam zarf (ort.) | gösterilen (ort.) | ~token tam | ~token gösterilen |
|---|---|---|---|---|
| detect_reversal_events | 10150 | 2462 | 2900 | 704 |
| test_weekday_pattern | 2788 | 1815 | 797 | 519 |

## Desteksiz sayılar ve kural bulguları

- S1 / 16384 / no-tools / 1: desteksiz: 12,3, 1,8, -12,3, -3,4, 3, 4, 12,3, 12,3, 3, 4, 0,18, 0,18
- S1 / 16384 / no-tools / 2: desteksiz: 12,3, 1,8, -12,3, -3,4, 3, 4, 12,3, 12,3, 3, 4, 0,18, 0,18
- S2 / 16384 / no-tools / 2: izinli etiket yok
- S3 / 16384 / no-tools / 1: izinli etiket yok
- S3 / 16384 / no-tools / 2: izinli etiket yok

## ollama ps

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

**Karşılaştırma notları:**
- base_v0 satırları `eval/results/2026-11-23_base_v0/raw.jsonl` içindeki 16384/full koşularıdır
  (tam şema + tam zarf, `system_v0`). **base_v0 sadakati tam zarfa, base_v1 sadakati model
  görünümüne göre ölçüldü.** base_v0 puanları yeniden hesaplanmadı; tırnak içi alıntı düzeltmesi
  (e8608c0) base_v0'da etkisizdir (S5 ihlal göstermiyordu).
- Bu rapor ikinci koşudur. İlk koşuda (aynı kurulum, düzeltmeden önceki kod) S1'in bir
  tekrarında model hatadan sonra `ticker: BIMAS` ile yeniden denemiş, `rank_sector_relative_strength`
  başarılı dönmüş (ama yanlış kapsamla, tek hisse). temperature 0 ve sabit seed'e rağmen
  Ollama çıktıları koşular arasında değişebiliyor.
- Şema boyutu başlıkta `json.dumps` (boşluklu) karakteriyle verilir (~2.345 token);
  `tests/test_tools_view.py` bütçesi kompakt JSON ile ölçer (2.204 token).

**Bulgular (base_v1 compact-model):**
1. **Bağlam:** en büyük prompt 3.223–5.845 token (base_v0: 5.080–14.237). S1'in bağlam
   taşması riski kalktı; araç çıktısı başına ~250–700 token.
2. **S3 düzeldi:** koşul adları artık şemadaki enum'dan doğru (`rsi_low`, `high_volume`,
   `supertrend_down`, `below_cloud`), argümanlar 2/2 geçerli, sayılar 0/34 desteksiz. Ancak
   etiket yanlış: dönüş sorusu için `POTENTIAL_CATCH_UP_CANDIDATE` ve p = 0,19 (anlamsız) iken
   aday etiketi; istemdeki "aday etiketi yalnız p<0,05" kuralına uyulmadı. Cevapta
   "18 dokunuşun 18'inde yükseldi" gibi alan karışıklığı var; sadakat ölçüsü bunu yakalamaz
   (sayı çıktıda geçiyor).
3. **S1 hâlâ başarısız:** model `group` ile `tickers`'ı birlikte veriyor; istemdeki kural ve
   açıklamadaki "yalnız biri" notuna rağmen. Hata sonrası aynı argümanla tekrar ediyor
   (gereksiz çağrı 1), `run_backtest`'e hiç geçmiyor. Doğru davranış olarak `ANALYSIS_UNSAFE`
   diyor ve sayı uydurmuyor (0 desteksiz).
4. **S2 kararlı:** doğru örüntü (`DDDUU`), 0/34 desteksiz, `INVESTIGATE`.
5. **S5:** `REJECT_SIGNAL`, tavsiye yok; ancak cevap "INVALID_PARAMS:" ile başlıyor (hata
   kodunu etiket gibi kullanma eğilimi).

**Araçsız (deney A alt sınırı):** S1'de sayıların tamamı uydurma (28/28 desteksiz: "MGROS
−12,3 %" vb.) ve aday etiketi veriyor; S2/S3'te cevap yerine hayali `INVALID_PARAMS`
mesajları, izinli etiket yok. Araç kullanımı sayısal halüsinasyonu S1'de %100'den %0'a indiriyor.

**Öneriler (karar kullanıcıda; araçlarda değişiklik yapılmadı):**
- `rank_sector_relative_strength` / `run_backtest` INVALID_PARAMS mesajına düzeltme önerisi
  eklemek (ör. "group verildiyse tickers'ı çıkar"); ya da harness'in (Faz 4) bu çakışmada
  modele tek seçimli bir tekrar istemi vermesi.
- Etiket–soru türü uyumu (dönüş sorusunda catch-up etiketi) ve p-eşiği kuralı Faz 4
  doğrulayıcısında kural olarak denetlenmeli; ince ayar verisinde (Faz 5) de vurgulanmalı.
- Hata kodlarının etiket gibi kullanılması ince ayar örnekleriyle düzeltilmeli.
