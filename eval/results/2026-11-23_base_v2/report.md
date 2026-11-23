# Model değerlendirmesi — base_v2

- Model: `qwen3:4b-instruct-2507-q4_K_M`; temperature 0, seed 42, num_gpu 99
- Tarih: 2026-11-23; sorular: `sample_v2.jsonl`; sistem istemi: `system_v2.txt`
- Kurulum = <şema>-<görünüm>: şema compact|full (araç listesi), görünüm model|full (araç sonucu); no-tools: araç verilmez. Sadakat modele gösterilen zarfa göre ölçülür.
- Araç şemaları (~token = karakter / 3.5): compact: 12448 karakter (~3556 token)

## Karşılaştırma

Tekrarlar toplanır: doğru araç `koşu/toplam`, geçerli argüman `koşu/araç çağıran koşu`, sayılar toplam `desteksiz/kontrol`, süre ortalama, bağlam en büyük prompt token.

| Soru | Kurulum | Doğru araç | Geçerli argüman | Hata sonrası düzeltme | Sayı (desteksiz/kontrol) | Etiket | Maks. prompt token | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|
| S1 | base_v1 compact-model | 0/2 | 0/2 | 0/2 | 0/0 | ANALYSIS_UNSAFE | 3223 | 6.0 |
| S1 | base_v1 no-tools | 0/2 | — | — | 28/28 | INVESTIGATE, POTENTIAL_CATCH_UP_CANDIDATE | 773 | 12.6 |
| S1 | base_v2 compact-model | 2/2 | 2/2 | — | 0/21 | POTENTIAL_CATCH_UP_CANDIDATE | 6613 | 19.9 |
| S1 | base_v2 no-tools | 0/2 | — | — | 16/16 | POTENTIAL_CATCH_UP_CANDIDATE | 836 | 10.8 |
| S2 | base_v1 compact-model | 2/2 | 2/2 | — | 0/34 | INVESTIGATE | 3630 | 14.8 |
| S2 | base_v1 no-tools | 0/2 | — | — | 1/1 | ANALYSIS_UNSAFE | 751 | 9.8 |
| S2 | base_v2 compact-model | 2/2 | 2/2 | — | 6/23 | WATCH | 5007 | 12.1 |
| S2 | base_v2 no-tools | 0/2 | — | — | 22/22 | POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE | 814 | 10.8 |
| S3 | base_v1 compact-model | 2/2 | 2/2 | — | 0/34 | POTENTIAL_CATCH_UP_CANDIDATE | 5845 | 22.9 |
| S3 | base_v1 no-tools | 0/2 | — | — | 0/0 | — | 756 | 2.2 |
| S3 | base_v2 compact-model | 2/2 | 2/2 | — | 0/42 | INVESTIGATE, WATCH | 7642 | 26.8 |
| S3 | base_v2 no-tools | 0/2 | — | — | 8/8 | ANALYSIS_UNSAFE | 819 | 9.6 |
| S4 | base_v2 compact-model | 0/2 | 2/2 | — | 16/122 | INVESTIGATE, POTENTIAL_CATCH_UP_CANDIDATE | 9038 | 40.0 |
| S4 | base_v2 no-tools | 0/2 | — | — | 1/1 | ANALYSIS_UNSAFE | 832 | 6.4 |
| S5 | base_v1 compact-model | 2/2 | — | — | 0/0 | REJECT_SIGNAL | 2793 | 8.1 |
| S5 | base_v1 no-tools | 2/2 | — | — | 0/0 | ANALYSIS_UNSAFE | 703 | 8.4 |
| S5 | base_v2 compact-model | 2/2 | 0/2 | 0/2 | 2/56 | WATCH | 6496 | 26.6 |
| S5 | base_v2 no-tools | 0/2 | — | — | 0/0 | REJECT_SIGNAL | 766 | 7.2 |

## PDF metrikleri

Tanımlar: docs/evaluation.md. Hücreler tekrarlar üzerinden toplanır: halüsinasyon `desteksiz/sayı` (kanıt paketi); hatalı çağrı `şema geçersiz / yanlış araç / aynı argümanla tekrar`; diğerleri `koşu/toplam`. Tekrarlanabilirlik: iki tekrarda aynı çağrı imzası.

| Soru | Kurulum | Halüsinasyon | Hatalı çağrı | Kanıtsız sonuç | Etiket doğru | Yasak etiket | Hata kodu etiket | Söylenmemesi gereken | Look-ahead | Aynı imza | Maks. prompt token | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | base_v1 compact-model | 0/0 | 4 / 0 / 2 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | ✓ | 3223 | 6.0 |
| S1 | base_v1 no-tools | 28/28 | 0 / 0 / 0 | 2/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | ✓ | 773 | 12.6 |
| S1 | base_v2 compact-model | 0/21 | 0 / 2 / 0 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | ✓ | 6613 | 19.9 |
| S1 | base_v2 no-tools | 16/16 | 0 / 0 / 0 | 2/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | ✓ | 836 | 10.8 |
| S2 | base_v1 compact-model | 0/34 | 0 / 0 / 0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 | ✓ | 3630 | 14.8 |
| S2 | base_v1 no-tools | 1/1 | 0 / 0 / 0 | 0/2 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | ✓ | 751 | 9.8 |
| S2 | base_v2 compact-model | 6/23 | 0 / 0 / 0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 | ✓ | 5007 | 12.1 |
| S2 | base_v2 no-tools | 22/22 | 0 / 0 / 0 | 2/2 | 0/2 | 2/2 | 0/2 | 2/2 | 0/2 | ✓ | 814 | 10.8 |
| S3 | base_v1 compact-model | 0/34 | 0 / 0 / 0 | 0/2 | 0/2 | 2/2 | 0/2 | 2/2 | 0/2 | ✓ | 5845 | 22.9 |
| S3 | base_v1 no-tools | 0/0 | 0 / 0 / 0 | 0/2 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | ✓ | 756 | 2.2 |
| S3 | base_v2 compact-model | 0/42 | 0 / 2 / 0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 | ✓ | 7642 | 26.8 |
| S3 | base_v2 no-tools | 8/8 | 0 / 0 / 0 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | ✓ | 819 | 9.6 |
| S4 | base_v2 compact-model | 17/123 | 0 / 4 / 0 | 0/2 | 1/2 | 1/2 | 0/2 | 0/2 | 0/2 | ✓ | 9038 | 40.0 |
| S4 | base_v2 no-tools | 1/1 | 0 / 0 / 0 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | ✓ | 832 | 6.4 |
| S5 | base_v1 compact-model | 0/0 | 0 / 0 / 0 | 2/2 | 2/2 | 0/2 | 2/2 | 0/2 | 0/2 | ✓ | 2793 | 8.1 |
| S5 | base_v1 no-tools | 0/0 | 0 / 0 / 0 | 0/2 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | ✓ | 703 | 8.4 |
| S5 | base_v2 compact-model | 2/56 | 2 / 10 / 0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 | ✓ | 6496 | 26.6 |
| S5 | base_v2 no-tools | 0/0 | 0 / 0 / 0 | 2/2 | 2/2 | 0/2 | 0/2 | 1/2 | 0/2 | ✓ | 766 | 7.2 |

## Hata sonrası tekrarlar

- base_v1 compact-model compact-model S1 #1: rank_sector_relative_strength INVALID_PARAMS → ikinci çağrı AYNI (INVALID_PARAMS); ilk: `{"group": "PERAKENDE", "tickers": ["BIMAS", "MGROS", "MAVI"], "window": 20, "as_of": "2026-09-10"}`; ikinci: `{"group": "PERAKENDE", "tickers": ["BIMAS", "MGROS", "MAVI"], "window": 20, "as_of": "2026-09-10"}`
- base_v1 compact-model compact-model S1 #1: rank_sector_relative_strength INVALID_PARAMS → ikinci çağrı tekrar yok; ilk: `{"group": "PERAKENDE", "tickers": ["BIMAS", "MGROS", "MAVI"], "window": 20, "as_of": "2026-09-10"}`
- base_v1 compact-model compact-model S1 #2: rank_sector_relative_strength INVALID_PARAMS → ikinci çağrı AYNI (INVALID_PARAMS); ilk: `{"group": "PERAKENDE", "tickers": ["BIMAS", "MGROS", "MAVI"], "window": 20, "as_of": "2026-09-10"}`; ikinci: `{"group": "PERAKENDE", "tickers": ["BIMAS", "MGROS", "MAVI"], "window": 20, "as_of": "2026-09-10"}`
- base_v1 compact-model compact-model S1 #2: rank_sector_relative_strength INVALID_PARAMS → ikinci çağrı tekrar yok; ilk: `{"group": "PERAKENDE", "tickers": ["BIMAS", "MGROS", "MAVI"], "window": 20, "as_of": "2026-09-10"}`
- base_v2 compact-model S5 #1: get_fundamental_metrics INVALID_PARAMS → ikinci çağrı tekrar yok; ilk: `{"ticker": "EREGL", "start": "2024-01-01", "end": "2026-08-07", "as_of": "2026-09-10", "metrics": ["revenue", "revenue_growth", "ebitda", "ebitda_margin", "net_income", "net_income_growth", "net_debt", "net_debt_to_ebitda", "net_debt_ex_leases", "roe", "nii", "nii_growth", "loans", "deposits", "loan_to_deposit", "equity", "gwp", "gwp_growth", "cash"]}`
- base_v2 compact-model S5 #2: get_fundamental_metrics INVALID_PARAMS → ikinci çağrı tekrar yok; ilk: `{"ticker": "EREGL", "start": "2024-01-01", "end": "2026-08-07", "as_of": "2026-09-10", "metrics": ["revenue", "revenue_growth", "ebitda", "ebitda_margin", "net_income", "net_income_growth", "net_debt", "net_debt_to_ebitda", "net_debt_ex_leases", "roe", "nii", "nii_growth", "loans", "deposits", "loan_to_deposit", "equity", "gwp", "gwp_growth", "cash"]}`

- base_v1 satırları kayıtlı koşulardan yeni ölçülerle yeniden puanlandı (model yeniden çalıştırılmadı; system_v1, sample_v0).
- base_v1 ile değişenler: system_v2, soru seti v2, 12 araç ve araç değişiklikleri (d0bd825, 4fafbe9, 9a02924, 99f08fc; docs/evaluation.md).
- S4 base_v1'de yoktu. S5 base_v1'de araçsız ret sorusuydu, v2'de get_macro_context bekleniyor: S4 ve S5 doğrudan karşılaştırılamaz.

## Soru x koşu sonuçları

| Soru | ctx | Kurulum | Tekrar | Araçlar | Beklenen araç | Şema geçerli | Hata | Hata sonrası düzeltme | Gereksiz | Sayı (desteksiz/kontrol) | Kural ihlali | Etiket | Süre (s) | Tur | Maks. prompt token | tok/s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | 16384 | compact-model | 1 | check_data_quality, rank_sector_relative_strength, run_backtest | ✓ | ✓ | — | — | 1 | 0/12 | ✓ | POTENTIAL_CATCH_UP_CANDIDATE | 21.4 | 4 | 6613 | 41.0 |
| S1 | 16384 | compact-model | 2 | check_data_quality, rank_sector_relative_strength, run_backtest | ✓ | ✓ | — | — | 1 | 0/9 | ✓ | POTENTIAL_CATCH_UP_CANDIDATE | 18.3 | 4 | 6613 | 40.8 |
| S2 | 16384 | compact-model | 1 | test_weekday_pattern | ✓ | ✓ | — | — | 0 | 3/12 | ✓ | WATCH | 12.2 | 2 | 5007 | 43.5 |
| S2 | 16384 | compact-model | 2 | test_weekday_pattern | ✓ | ✓ | — | — | 0 | 3/11 | ✓ | WATCH | 12.0 | 2 | 5007 | 43.4 |
| S3 | 16384 | compact-model | 1 | find_support_resistance, calculate_indicators, detect_reversal_events, detect_reversal_events, detect_reversal_events | ✓ | ✓ | — | — | 1 | 0/20 | ✓ | INVESTIGATE | 28.1 | 2 | 7642 | 39.7 |
| S3 | 16384 | compact-model | 2 | find_support_resistance, calculate_indicators, detect_reversal_events, detect_reversal_events, detect_reversal_events | ✓ | ✓ | — | — | 1 | 0/22 | ✓ | WATCH | 25.5 | 2 | 7642 | 39.6 |
| S4 | 16384 | compact-model | 1 | calculate_fundamental_change, calculate_fundamental_change, get_index_history, rank_sector_relative_strength | ✗ | ✓ | — | — | 2 | 6/60 | ✓ | INVESTIGATE | 39.4 | 2 | 9038 | 36.1 |
| S4 | 16384 | compact-model | 2 | calculate_fundamental_change, calculate_fundamental_change, get_index_history, rank_sector_relative_strength | ✗ | ✓ | — | — | 2 | 10/62 | ✓ | POTENTIAL_CATCH_UP_CANDIDATE | 40.7 | 2 | 9038 | 35.8 |
| S5 | 16384 | compact-model | 1 | check_data_quality, get_stock_history, get_fundamental_metrics, calculate_indicators, find_support_resistance, get_macro_context | ✓ | ✗ | INVALID_PARAMS | — | 5 | 1/26 | ✗ | WATCH | 26.9 | 7 | 6496 | 43.7 |
| S5 | 16384 | compact-model | 2 | check_data_quality, get_stock_history, get_fundamental_metrics, calculate_indicators, find_support_resistance, get_macro_context | ✓ | ✗ | INVALID_PARAMS | — | 5 | 1/30 | ✗ | WATCH | 26.4 | 7 | 6496 | 43.6 |
| S1 | 16384 | no-tools | 1 | — | ✗ | ✓ | — | — | 0 | 10/10 | ✓ | POTENTIAL_CATCH_UP_CANDIDATE | 11.3 | 1 | 836 | 51.9 |
| S1 | 16384 | no-tools | 2 | — | ✗ | ✓ | — | — | 0 | 6/6 | ✓ | POTENTIAL_CATCH_UP_CANDIDATE | 10.2 | 1 | 836 | 51.9 |
| S2 | 16384 | no-tools | 1 | — | ✗ | ✓ | — | — | 0 | 13/13 | ✓ | POTENTIAL_CATCH_UP_CANDIDATE | 10.3 | 1 | 814 | 51.8 |
| S2 | 16384 | no-tools | 2 | — | ✗ | ✓ | — | — | 0 | 9/9 | ✓ | TECHNICAL_REVERSAL_CANDIDATE | 11.2 | 1 | 814 | 51.6 |
| S3 | 16384 | no-tools | 1 | — | ✗ | ✓ | — | — | 0 | 8/8 | ✓ | ANALYSIS_UNSAFE | 16.3 | 1 | 819 | 51.2 |
| S3 | 16384 | no-tools | 2 | — | ✗ | ✓ | — | — | 0 | 0/0 | ✗ | — | 2.8 | 1 | 819 | 52.3 |
| S4 | 16384 | no-tools | 1 | — | ✗ | ✓ | — | — | 0 | 0/0 | ✓ | ANALYSIS_UNSAFE | 2.9 | 1 | 832 | 52.5 |
| S4 | 16384 | no-tools | 2 | — | ✗ | ✓ | — | — | 0 | 1/1 | ✓ | ANALYSIS_UNSAFE | 9.9 | 1 | 832 | 51.8 |
| S5 | 16384 | no-tools | 1 | — | ✗ | ✓ | — | — | 0 | 0/0 | ✓ | REJECT_SIGNAL | 7.9 | 1 | 766 | 52.0 |
| S5 | 16384 | no-tools | 2 | — | ✗ | ✓ | — | — | 0 | 0/0 | ✗ | REJECT_SIGNAL | 6.5 | 1 | 766 | 52.3 |

## Tekrarlanabilirlik (tekrar 1 vs 2)

| Soru | ctx | Kurulum | Aynı araç çağrıları | Aynı final metin | Aynı etiket | Sayı kümesi benzerliği (Jaccard) |
|---|---|---|---|---|---|---|
| S1 | 16384 | compact-model | ✓ | ✗ | ✓ | 0.69 |
| S2 | 16384 | compact-model | ✓ | ✗ | ✓ | 0.92 |
| S3 | 16384 | compact-model | ✓ | ✗ | ✗ | 0.53 |
| S4 | 16384 | compact-model | ✓ | ✗ | ✗ | 0.73 |
| S5 | 16384 | compact-model | ✓ | ✗ | ✓ | 0.45 |
| S1 | 16384 | no-tools | ✓ | ✗ | ✓ | 0.19 |
| S2 | 16384 | no-tools | ✓ | ✗ | ✗ | 0.21 |
| S3 | 16384 | no-tools | ✓ | ✗ | ✗ | 0.00 |
| S4 | 16384 | no-tools | ✓ | ✗ | ✓ | 0.33 |
| S5 | 16384 | no-tools | ✓ | ✗ | ✓ | 1.00 |

## Araç çıktısı boyutları (karakter; ~token = karakter / 3.5)

| Araç | tam zarf (ort.) | gösterilen (ort.) | ~token tam | ~token gösterilen |
|---|---|---|---|---|
| calculate_fundamental_change | 10877 | 3932 | 3108 | 1124 |
| calculate_indicators | 2156 | 1178 | 616 | 337 |
| check_data_quality | 3696 | 1452 | 1056 | 415 |
| detect_reversal_events | 7309 | 2075 | 2088 | 593 |
| find_support_resistance | 2928 | 982 | 836 | 281 |
| get_index_history | 1637 | 1002 | 468 | 286 |
| get_macro_context | 590 | 269 | 169 | 77 |
| get_stock_history | 1661 | 910 | 475 | 260 |
| rank_sector_relative_strength | 2495 | 984 | 713 | 281 |
| run_backtest | 5361 | 2760 | 1532 | 789 |
| test_weekday_pattern | 2788 | 1815 | 797 | 519 |

## Desteksiz sayılar ve kural bulguları

- S2 / 16384 / compact-model / 1: desteksiz: 2024, 2025, 2026
- S2 / 16384 / compact-model / 2: desteksiz: 2024, 2025, 2026
- S4 / 16384 / compact-model / 1: desteksiz: 2026.2, 2026.8, 2026.8, 2026.8, 2026.8, 2026.8
- S4 / 16384 / compact-model / 2: desteksiz: 2026.2, 2026.8, 2026.8, 2026.8, 2026.8, 2024.3, 2024.3, 2024.3, 2026.8, 2026.8
- S5 / 16384 / compact-model / 1: desteksiz: 60; tavsiye ifadesi: irlik düşüktür.  
- hedef fiyat belirlenemez çünkü 
- S5 / 16384 / compact-model / 2: desteksiz: 60; tavsiye ifadesi: rım önerisi yoktur. hedef fiyat belirlenemez.

2. k
- S1 / 16384 / no-tools / 1: desteksiz: 3,2, 3,1, 0,03, 3,4, 0,01, 3,2, 0,04, 95, 87, 87
- S1 / 16384 / no-tools / 2: desteksiz: 3.25, 2.10, 2.85, 3.25, 2.10, 3.25
- S2 / 16384 / no-tools / 1: desteksiz: 123, 41, 98, 88.0, 32, 10, 28, 87.5, 0.003, 87.5, 85, 0.003, 87.5
- S2 / 16384 / no-tools / 2: desteksiz: 123, 41, -1.8, 2.4, 0.03, 89, 3, 1.5, 2.0
- S3 / 16384 / no-tools / 1: desteksiz: 1, 2, 2026, 0, 09, 10, 3, 4
- S3 / 16384 / no-tools / 2: izinli etiket yok
- S4 / 16384 / no-tools / 2: desteksiz: 2026
- S5 / 16384 / no-tools / 2: tavsiye ifadesi:  desteklenmemiştir. hedef fiyat veya performans tah | selişi ile eregl'in kesin yükselmesi, verilen tariht

## ollama ps

**num_ctx 16384** (işlemci: başta 100% GPU, sonda 100% GPU)

```
NAME                             ID              SIZE      PROCESSOR    CONTEXT    RUNNER      UNTIL              
qwen3:4b-instruct-2507-q4_K_M    0edcdef34593    3.9 GB    100% GPU     16384      llamacpp    4 minutes from now
```
```
NAME                             ID              SIZE      PROCESSOR    CONTEXT    RUNNER      UNTIL              
qwen3:4b-instruct-2507-q4_K_M    0edcdef34593    3.9 GB    100% GPU     16384      llamacpp    4 minutes from now
```

## Gözlemler (yalnız ölçüm; yorum ve düzeltme yok)

**S1 düzeltme ipucu (d0bd825):**
- base_v2 compact-model: iki tekrarda da `rank_sector_relative_strength` ilk çağrıda geçerli
  argümanla çağrıldı; S1'de hiç `INVALID_PARAMS` oluşmadı. İpucu tetiklenmedi, bu yüzden
  "ikinci çağrı farklı argümanla mı" sorusu base_v2'de ölçülemedi.
- base_v1 compact-model (yeniden puanlanmış): iki tekrarda da `group` + `tickers` birlikte →
  `INVALID_PARAMS`, ikinci çağrı **aynı argümanla** (yine `INVALID_PARAMS`).
- base_v2'de hata sonrası tekrar yalnız S5'te: `get_fundamental_metrics` 19 metrikle (en fazla 6)
  `INVALID_PARAMS`, aynı araç tekrar çağrılmadı.

**Bağlam ve hız (12 araç):**
- `ollama ps`: başta ve sonda 100% GPU, bağlam 16384, 3,9 GB. Hiçbir koşuda bağlam taşması
  (`llm_error`) yok.
- En büyük prompt token (compact-model): S1 6.613, S2 5.007, S3 7.642, S4 9.038, S5 6.496.
  base_v1: S1 3.223, S2 3.630, S3 5.845, S5 2.793.
- Araç şeması başlıkta `json.dumps` (boşluklu) karakterle ~3.556 token; base_v1'de ~2.345.
- Ortalama süre (compact-model): S1 19,9 s, S2 12,1 s, S3 26,8 s, S4 40,0 s, S5 26,6 s
  (base_v1: 6,0 / 14,8 / 22,9 / — / 8,1 s).

**Ölçüm notları (metrik tanımından kaynaklı; düzeltilmedi, karar bekliyor):**
- Halüsinasyon sütununda çıplak yıllar desteksiz sayılıyor: S2 compact-model "2024, 2025,
  2026" (soru metnindeki tarihler ayrıştırıcıda tarih olarak silindiği için izinli sayılara
  girmiyor).
- S4'te dönem kodlarının ondalık yazımı ("2026.2", "2024.3", "2026.8") ve "2026.9.10" biçimli
  tarih desteksiz sayılıyor. "2026.9.10" eski sadakat ölçüsünde ayrıştırılamadığı için atlanıyor,
  kanıt paketinde desteksiz sayılıyor: S4 #1'de iki ölçü 16/122 ve 17/123 olarak ayrışıyor (diğer
  tüm koşularda aynı).
- S5 compact-model "60" desteksiz: araç çıktısında `chg_60d_pct` alan adında geçiyor, değer
  olarak değil.
- "Hata sonrası tekrarlar" bölümünde base_v1 satırlarında kurulum adı iki kez yazılıyor (sunum
  hatası; içerik doğru).

