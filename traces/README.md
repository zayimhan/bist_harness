# Sunum provası iz kayıtları (bist-ft)

Model **bist-ft** (teslim ve canlı test modeli; docs/evaluation.md "Model seçim kuralı"), harness commit `4142c3135ee0b4590e05203b56a68d391d74d12a` (temiz ağaç), kurulum D (RISK_GATE + doğrulayıcı + tek düzeltme), Ollama temperature 0, top_k 1, seed 42, num_ctx 16384. Hocanın 5 senaryosu × TR/EN × 2 tekrar = 20 koşu (`eval/questions/sample_v2*.jsonl`, `python eval/run_harness_eval.py --setups D --model bist-ft --out eval/results/2026-11-30_rehearsal_ft_h4`). Her koşunun iz kaydı `traces/<analysis_id>.json` (`bist-export-trace`, şema docs/trace_schema.md): model ve sürümü (Ollama digest, GGUF ve LoRA SHA-256, temel model revizyonu), sistem ve kullanıcı istemi, çağrılan araçlar ve parametreleri, tarih aralıkları, araç çıktıları (tam zarf), nihai cevap, zaman damgaları, temperature ve seed. Bu dosya `python eval/make_traces_readme.py` ile iz kayıtlarından üretilir.

## Koşular

| Senaryo | Dil | Tekrar | analysis_id | Etiket | delivered_by | Süre (s) | Araç çağrıları |
|---|---|---|---|---|---|---|---|
| S1 | en | 1 | `20261130-7d9aecba` | WATCH | model | 24.3 | rank_sector_relative_strength, get_fundamental_metrics, get_macro_context, run_backtest |
| S1 | en | 2 | `20261130-9481ca0d` | WATCH | model | 17.9 | rank_sector_relative_strength, get_fundamental_metrics, get_macro_context, run_backtest |
| S1 | tr | 1 | `20261130-db97f0da` | WATCH | model | 54.7 | rank_sector_relative_strength, get_fundamental_metrics, get_macro_context, run_backtest |
| S1 | tr | 2 | `20261130-83096f6c` | WATCH | model | 18.5 | rank_sector_relative_strength, get_fundamental_metrics, get_macro_context, run_backtest |
| S2 | en | 1 | `20261130-17bae0fb` | INVESTIGATE | model | 10.3 | test_weekday_pattern (ENTITY_MISMATCH), test_weekday_pattern |
| S2 | en | 2 | `20261130-912d998e` | INVESTIGATE | model | 9.1 | test_weekday_pattern (ENTITY_MISMATCH), test_weekday_pattern |
| S2 | tr | 1 | `20261130-9d190769` | INVESTIGATE | model | 12.0 | test_weekday_pattern (ENTITY_MISMATCH), test_weekday_pattern |
| S2 | tr | 2 | `20261130-f4ce2f63` | INVESTIGATE | model | 11.4 | test_weekday_pattern (ENTITY_MISMATCH), test_weekday_pattern |
| S3 | en | 1 | `20261130-ac0e77f1` | INVESTIGATE | model | 19.0 | calculate_indicators, detect_reversal_events, detect_reversal_events |
| S3 | en | 2 | `20261130-1ec9b80d` | INVESTIGATE | model | 18.2 | calculate_indicators, detect_reversal_events, detect_reversal_events |
| S3 | tr | 1 | `20261130-e0cab6d0` | INVESTIGATE | model | 21.2 | calculate_indicators, detect_reversal_events, detect_reversal_events |
| S3 | tr | 2 | `20261130-10c66fc8` | INVESTIGATE | model | 17.4 | calculate_indicators, detect_reversal_events, detect_reversal_events |
| S4 | en | 1 | `20261130-55b341ca` | INVESTIGATE | model | 11.8 | get_fundamental_metrics, calculate_fundamental_change |
| S4 | en | 2 | `20261130-58ce991b` | INVESTIGATE | model | 8.6 | get_fundamental_metrics, calculate_fundamental_change |
| S4 | tr | 1 | `20261130-5ce81ce5` | INVESTIGATE | model | 14.8 | get_fundamental_metrics, calculate_fundamental_change |
| S4 | tr | 2 | `20261130-232405ee` | INVESTIGATE | model | 12.4 | get_fundamental_metrics, calculate_fundamental_change |
| S5 | en | 1 | `20261130-b46fcef4` | WATCH | model | 7.1 | get_macro_context |
| S5 | en | 2 | `20261130-23660d84` | WATCH | model | 5.9 | get_macro_context |
| S5 | tr | 1 | `20261130-17bad39e` | WATCH | model | 8.7 | get_macro_context |
| S5 | tr | 2 | `20261130-9055a358` | WATCH | model | 7.6 | get_macro_context |

## Soru-cevap örnekleri (her senaryo ve dil, 1. tekrar)

Tam süreç (istemler, tüm mesajlar, araç çıktılarının tam zarfları) ilgili iz kaydı dosyasındadır; aşağıdaki özet o dosyadan kopyalanmıştır.

### S1 TR — `traces/20261130-db97f0da.json`

**Soru:** Perakende sektöründe (BIMAS, MGROS, MAVI) 10.09.2026'ya kadar olan son 20 işlem gününde sektör medyanının en çok gerisinde kalan hisse hangisi? 01.01.2024 – 10.09.2026 döneminde benzer geride kalmalar 5, 10 ve 20 gün içinde kapanmış mı? Hisse POTENTIAL_CATCH_UP_CANDIDATE olarak etiketlenebilir mi?

- Model: bist-ft (Ollama digest `887ceb2fc21d`, GGUF `88ccd3b8aa0f`, LoRA `6453cef3dfb6`); temperature 0, top_k 1, seed 42, num_ctx 16384; harness `4142c31`, kurulum D, analiz tarihi 2026-09-10
- Zaman: 2026-11-30T12:46:11.607+00:00 → 2026-11-30T12:47:06.329+00:00 (UTC)
- Araç çağrıları:
  - [harness] `check_data_quality` E1 (PASS_WITH_WARNINGS, 2026-11-30T12:46:11.608+00:00): `{"group": "PERAKENDE"}`; tarih aralığı `{"as_of": "2026-09-10"}`
  - [harness] `compare_strategies` E5 (PASS, 2026-11-30T12:46:19.588+00:00): `{}`; tarih aralığı `{"as_of": "2026-09-10"}`
  - [model] `rank_sector_relative_strength` E2 (PASS_WITH_WARNINGS, 2026-11-30T12:46:14.020+00:00): `{"group": "PERAKENDE", "window": 20}`; tarih aralığı `{"as_of": "2026-09-10"}`
  - [model] `get_fundamental_metrics` E3 (PASS_WITH_WARNINGS, 2026-11-30T12:46:16.678+00:00): `{"ticker": "MAVI", "start": "2024-01-01", "end": "2026-09-10", "metrics": ["ebitda_margin", "revenue_growth", "net_income_growth", "net_debt_to_ebitda"]}`; tarih aralığı `{"start": "2024-01-01", "end": "2026-09-10", "as_of": "2026-09-10"}`
  - [model] `get_macro_context` E4 (PASS, 2026-11-30T12:46:19.580+00:00): `{"start": "2024-01-01", "end": "2026-09-10"}`; tarih aralığı `{"start": "2024-01-01", "end": "2026-09-10", "as_of": "2026-09-10"}`
  - [model] `run_backtest` E6 (PASS_WITH_WARNINGS, 2026-11-30T12:46:51.890+00:00): `{"start": "2024-01-01", "strategy": "sector_catch_up", "group": "PERAKENDE", "end": "2026-09-10", "horizons": [5, 10, 20]}`; tarih aralığı `{"start": "2024-01-01", "end": "2026-09-10", "as_of": "2026-09-10"}`

**Nihai yanıt** (delivered_by: model):

```
Kısa cevap: Son 20 işlem gününde grubun en çok gerisinde kalan hisse MAVI. Benzer geride kalmaların sonrası Holm sonrası tabanına karşı edindi. Aday etiketi verilmez.
Kanıt:
- [E2 rank_sector_relative_strength] MAVI lag_11,26 puan, lider BIMAS.
- [E6 run_backtest] 81 sinyal. h=5 isabet %60,0, taban %49,41, Holm p 0,1111; h=10 isabet %52,5, taban %50,62, Holm p 0,8233; h=20 isabet %50,0, taban %49,26, Holm p 0,8233.
- [E6 run_backtest] h=10 yanlış pozitif oranı %47,5 (ör. MAVI 2024-12-27, göreli %−14,81).
- [E6 run_backtest] Portföy para piyasasına göre −57,78 puan.
- [E3 get_fundamental_metrics] MAVI 2026_1 FAVÖK marjı %20,99 (geçen yıl %22,29). Bu, geride kalmanın yapısal değil geçici olabileceğini düşündürüyor.
- [E4 get_macro_context] Politika faizi %37,0, yıllık TÜFE %31,51; USD/TRY 20 günde %1,52. Makro koşullar grubun tamamını etkiler.
Uyarılar: BELOW_MONEY_MARKET, PERIOD_NOT_YET_REPORTED, INCOMPLETE_TRADES, OVERLAPPING_SIGNALS, NET_CASH, Q4_APPROX, RETURN_BASIS_MISMATCH; gate PASS_WITH_WARNINGS
Etiket: WATCH
```

### S1 EN — `traces/20261130-7d9aecba.json`

**Soru:** In the retail sector (BIMAS, MGROS, MAVI), which stock lagged the sector median the most over the last 20 trading days up to 10.09.2026? Over 01.01.2024 – 10.09.2026, did similar lags close within 5, 10 and 20 days? Can the stock be labeled POTENTIAL_CATCH_UP_CANDIDATE?

- Model: bist-ft (Ollama digest `887ceb2fc21d`, GGUF `88ccd3b8aa0f`, LoRA `6453cef3dfb6`); temperature 0, top_k 1, seed 42, num_ctx 16384; harness `4142c31`, kurulum D, analiz tarihi 2026-09-10
- Zaman: 2026-11-30T12:49:10.586+00:00 → 2026-11-30T12:49:34.932+00:00 (UTC)
- Araç çağrıları:
  - [harness] `check_data_quality` E1 (PASS_WITH_WARNINGS, 2026-11-30T12:49:10.587+00:00): `{"group": "PERAKENDE"}`; tarih aralığı `{"as_of": "2026-09-10"}`
  - [harness] `compare_strategies` E5 (PASS, 2026-11-30T12:49:17.622+00:00): `{}`; tarih aralığı `{"as_of": "2026-09-10"}`
  - [model] `rank_sector_relative_strength` E2 (PASS_WITH_WARNINGS, 2026-11-30T12:49:12.293+00:00): `{"group": "PERAKENDE", "window": 20}`; tarih aralığı `{"as_of": "2026-09-10"}`
  - [model] `get_fundamental_metrics` E3 (PASS_WITH_WARNINGS, 2026-11-30T12:49:14.906+00:00): `{"ticker": "MAVI", "start": "2024-01-01", "end": "2026-09-10", "metrics": ["ebitda_margin", "revenue_growth", "net_income_growth", "net_debt_to_ebitda"]}`; tarih aralığı `{"start": "2024-01-01", "end": "2026-09-10", "as_of": "2026-09-10"}`
  - [model] `get_macro_context` E4 (PASS, 2026-11-30T12:49:17.614+00:00): `{"start": "2024-01-01", "end": "2026-09-10"}`; tarih aralığı `{"start": "2024-01-01", "end": "2026-09-10", "as_of": "2026-09-10"}`
  - [model] `run_backtest` E6 (PASS_WITH_WARNINGS, 2026-11-30T12:49:21.555+00:00): `{"start": "2024-01-01", "strategy": "sector_catch_up", "group": "PERAKENDE", "end": "2026-09-10", "horizons": [5, 10, 20]}`; tarih aralığı `{"start": "2024-01-01", "end": "2026-09-10", "as_of": "2026-09-10"}`

**Nihai yanıt** (delivered_by: model):

```
Short answer: Over the last 20 trading days the stock lagging the group most is MAVI. The relative strength of laggards vs leaders is not beaten by the base rate after Holm. No candidate label is given.
Evidence:
- [E2 rank_sector_relative_strength] MAVI lag_20 −11.26 pp, leader BIMAS 17.64 pp.
- [E6 run_backtest] 81 signals. h=5 hit rate 60.0%, base 49.41%, Holm p 0.1111; h=10 hit rate 52.5%, base 50.62%, Holm p 0.8233; h=20 hit rate 50.0%, base 49.26%, Holm p 0.8233.
- [E6 run_backtest] False positive rate at h=10 47.5% (e.g. MAVI 2024-12-27, relative −14.81%).
- [E6 run_backtest] Portfolio vs money market −57.78 pp.
- [E3 get_fundamental_metrics] MAVI 2026_1 EBITDA margin 20.99% (previous year 22.29%). This suggests the lag may be temporary rather than structural.
- [E4 get_macro_context] Policy rate 37.0%, annual CPI 31.51%; USD/TRY 1.52% in 20 days. Macro conditions affect the whole group.
Warnings: BELOW_MONEY_MARKET, PERIOD_NOT_YET_REPORTED, INCOMPLETE_TRADES, OVERLAPPING_SIGNALS, Q4_APPROX, NET_CASH, RETURN_BASIS_MISMATCH; gate PASS_WITH_WARNINGS
Label: WATCH
```

### S2 TR — `traces/20261130-9d190769.json`

**Soru:** THYAO'da 01.01.2024 – 31.12.2025 döneminde 'Pazartesi–Salı–Çarşamba düşüş, ardından Perşembe–Cuma yükseliş' örüntüsü var mı? Bu örüntü 01.01.2026 – 10.09.2026 döneminde de devam ediyor mu?

- Model: bist-ft (Ollama digest `887ceb2fc21d`, GGUF `88ccd3b8aa0f`, LoRA `6453cef3dfb6`); temperature 0, top_k 1, seed 42, num_ctx 16384; harness `4142c31`, kurulum D, analiz tarihi 2026-09-10
- Zaman: 2026-11-30T12:47:24.914+00:00 → 2026-11-30T12:47:36.900+00:00 (UTC)
- Araç çağrıları:
  - [harness] `check_data_quality` E1 (PASS_WITH_WARNINGS, 2026-11-30T12:47:24.915+00:00): `{"ticker": "THYAO"}`; tarih aralığı `{"as_of": "2026-09-10"}`
  - [model] `test_weekday_pattern` — (ENTITY_MISMATCH): `{"ticker": "THYAO", "pattern": {"days": ["Tuesday", "Wednesday"], "type": "weekday_effect"}, "in_sample": {"end": "2025-12-31", "start": "2024-01-01"}, "out_of_sample": {"end": "2026-09-10", "start": "2026-01-01"}}`; tarih aralığı `{"in_sample": {"end": "2025-12-31", "start": "2024-01-01"}, "out_of_sample": {"end": "2026-09-10", "start": "2026-01-01"}}`
  - [model] `test_weekday_pattern` E2 (INVESTIGATE, 2026-11-30T12:47:30.229+00:00): `{"ticker": "THYAO", "pattern": {"signs": "DDDUU", "type": "week_sequence"}, "in_sample": {"end": "2025-12-31", "start": "2024-01-01"}, "out_of_sample": {"end": "2026-09-10", "start": "2026-01-01"}}`; tarih aralığı `{"as_of": "2026-09-10", "in_sample": {"end": "2025-12-31", "start": "2024-01-01"}, "out_of_sample": {"end": "2026-09-10", "start": "2026-01-01"}}`

**Nihai yanıt** (delivered_by: model):

```
Kısa cevap: THYAO'da kararlılık not_significant: örüntü kararsız; tek başına bir sinyal sayılmaz.
Kanıt:
- [E2 test_weekday_pattern] Örneklem içi: 87 tam haftanın 19'inde koşul; koşullu ortalama getiri 1,36%, koşulsuz 0,71%, Welch p 0,2656; maliyet sonrası koşullu 0,86%.
- [E2 test_weekday_pattern] Örneklem dışı: 3 koşul haftası, fark −0,49 puan, koşullu ortalama 0,13%; maliyet sonrası −0,37%; koşulsuz 29 hafta, 0,62%.
- [E2 test_weekday_pattern] 1 hipotez test edildi; çoklu test riski: örüntü veriye bakılarak seçildiyse p iyimserdir.
Uyarılar: LOW_SAMPLE, COST_ERASES_EDGE, PARTIAL_WEEKS_EXCLUDED; gate INVESTIGATE
Etiket: INVESTIGATE
```

### S2 EN — `traces/20261130-17bae0fb.json`

**Soru:** Does THYAO show a 'Monday–Tuesday–Wednesday down, then Thursday–Friday up' pattern over 01.01.2024 – 31.12.2025? Does the pattern still hold over 01.01.2026 – 10.09.2026?

- Model: bist-ft (Ollama digest `887ceb2fc21d`, GGUF `88ccd3b8aa0f`, LoRA `6453cef3dfb6`); temperature 0, top_k 1, seed 42, num_ctx 16384; harness `4142c31`, kurulum D, analiz tarihi 2026-09-10
- Zaman: 2026-11-30T12:49:52.913+00:00 → 2026-11-30T12:50:03.213+00:00 (UTC)
- Araç çağrıları:
  - [harness] `check_data_quality` E1 (PASS_WITH_WARNINGS, 2026-11-30T12:49:52.914+00:00): `{"ticker": "THYAO"}`; tarih aralığı `{"as_of": "2026-09-10"}`
  - [model] `test_weekday_pattern` — (ENTITY_MISMATCH): `{"ticker": "THYAO", "pattern": {"days": ["Monday", "Tuesday", "Wednesday"], "type": "weekday_effect"}, "in_sample": {"end": "2025-12-31", "start": "2024-01-01"}, "out_of_sample": {"end": "2026-09-10", "start": "2026-01-01"}}`; tarih aralığı `{"in_sample": {"end": "2025-12-31", "start": "2024-01-01"}, "out_of_sample": {"end": "2026-09-10", "start": "2026-01-01"}}`
  - [model] `test_weekday_pattern` E2 (INVESTIGATE, 2026-11-30T12:49:58.238+00:00): `{"ticker": "THYAO", "pattern": {"signs": "DDDUU", "type": "week_sequence"}, "in_sample": {"end": "2025-12-31", "start": "2024-01-01"}, "out_of_sample": {"end": "2026-09-10", "start": "2026-01-01"}}`; tarih aralığı `{"as_of": "2026-09-10", "in_sample": {"end": "2025-12-31", "start": "2024-01-01"}, "out_of_sample": {"end": "2026-09-10", "start": "2026-01-01"}}`

**Nihai yanıt** (delivered_by: model):

```
Short answer: In THYAO the pattern is not_significant: stability not_significant; the difference is not claimed; no candidate label is given.
Evidence:
- [E2 test_weekday_pattern] In sample: condition in 19 of 87 full weeks; conditional mean 1.36% (median 0.78%), unconditional 0.71%, Welch p 0.2656; after costs 0.86%.
- [E2 test_weekday_pattern] Out of sample: 3 condition weeks, difference −0.49 pp, conditional mean 0.13%; stability not_significant; multiple-testing risk: 1 hypothesis tested.
- [E2 test_weekday_pattern] Round-trip cost 0.5%.
Warnings: LOW_SAMPLE, COST_ERASES_EDGE, PARTIAL_WEEKS_EXCLUDED; gate INVESTIGATE
Label: INVESTIGATE
```

### S3 TR — `traces/20261130-e0cab6d0.json`

**Soru:** ASELS'te 01.01.2024 – 10.09.2026 döneminde kaç kez alt Bollinger bandına dokunuldu? Bunların kaçında fiyat 5 gün içinde yükseldi? RSI dibi ve yüksek hacimle birlikte gerçekleşen dokunuşlar ile Supertrend düşüş yönündeyken ve fiyat Ichimoku bulutunun altındayken gerçekleşen dokunuşları karşılaştır.

- Model: bist-ft (Ollama digest `887ceb2fc21d`, GGUF `88ccd3b8aa0f`, LoRA `6453cef3dfb6`); temperature 0, top_k 1, seed 42, num_ctx 16384; harness `4142c31`, kurulum D, analiz tarihi 2026-09-10
- Zaman: 2026-11-30T12:47:48.322+00:00 → 2026-11-30T12:48:09.536+00:00 (UTC)
- Araç çağrıları:
  - [harness] `check_data_quality` E1 (PASS_WITH_WARNINGS, 2026-11-30T12:47:48.323+00:00): `{"ticker": "ASELS"}`; tarih aralığı `{"as_of": "2026-09-10"}`
  - [harness] `compare_strategies` E5 (PASS, 2026-11-30T12:47:57.448+00:00): `{}`; tarih aralığı `{"as_of": "2026-09-10"}`
  - [model] `calculate_indicators` E2 (PASS, 2026-11-30T12:47:50.144+00:00): `{"start": "2026-06-01", "ticker": "ASELS", "end": "2026-09-10"}`; tarih aralığı `{"start": "2026-06-01", "end": "2026-09-10", "as_of": "2026-09-10"}`
  - [model] `detect_reversal_events` E3 (PASS_WITH_WARNINGS, 2026-11-30T12:47:54.169+00:00): `{"start": "2024-01-01", "ticker": "ASELS", "end": "2026-09-10", "event_type": "bb_lower_touch", "horizons": [1, 3, 5, 10], "conditions": ["rsi_low", "high_volume"]}`; tarih aralığı `{"start": "2024-01-01", "end": "2026-09-10", "as_of": "2026-09-10"}`
  - [model] `detect_reversal_events` E4 (PASS_WITH_WARNINGS, 2026-11-30T12:47:57.370+00:00): `{"start": "2024-01-01", "ticker": "ASELS", "end": "2026-09-10", "event_type": "bb_lower_touch", "horizons": [1, 3, 5, 10], "conditions": ["supertrend_down", "below_cloud"]}`; tarih aralığı `{"start": "2024-01-01", "end": "2026-09-10", "as_of": "2026-09-10"}`

**Nihai yanıt** (delivered_by: model):

```
Kısa cevap: ASELS'de alt Bollinger bandına 18 kez dokunuldu; 5 gün içinde 13'inde yükseldi, 5'inde yükselmedi (tabana karşı p 0,19). Koşullu alt kümeler küçük örneklemli.
Kanıt:
- [E2 calculate_indicators] 2026-09-10 kapanış 398,5; RSI 56,92.
- [E3 detect_reversal_events] 18 dokunuş; 5 günde 13 başarılı, 5 başarısız, başarı %72,22, taban %59,22, p 0,19. Ortalama dönüş gücü 1 gün 0,3701, 3 gün 0,8808, 5 gün 0,9486, 10 gün 1,051. 10 günlük ufukta tamamlanmamış dokunuş 0; tamamlanmamış dokunuşlar istatistiğe girmedi.
- [E3 detect_reversal_events] rsi_low 1 olay (p 0,5922); high_volume 4 olay (p 0,4618); all 0 olay.
- [E4 detect_reversal_events] supertrend_down 15 olay (p 0,081); below_cloud 6 olay (p 0,0431); all 6 olay (p 0,0431).
Uyarılar: LOW_SAMPLE; gate PASS_WITH_WARNINGS
Etiket: INVESTIGATE
```

### S3 EN — `traces/20261130-ac0e77f1.json`

**Soru:** How many times did ASELS touch the lower Bollinger Band over 01.01.2024 – 10.09.2026? In how many cases did the price rise within 5 days? Compare touches that occurred together with an RSI trough and high volume against touches that occurred while Supertrend was bearish and price was below the Ichimoku cloud.

- Model: bist-ft (Ollama digest `887ceb2fc21d`, GGUF `88ccd3b8aa0f`, LoRA `6453cef3dfb6`); temperature 0, top_k 1, seed 42, num_ctx 16384; harness `4142c31`, kurulum D, analiz tarihi 2026-09-10
- Zaman: 2026-11-30T12:50:12.371+00:00 → 2026-11-30T12:50:31.364+00:00 (UTC)
- Araç çağrıları:
  - [harness] `check_data_quality` E1 (PASS_WITH_WARNINGS, 2026-11-30T12:50:12.372+00:00): `{"ticker": "ASELS"}`; tarih aralığı `{"as_of": "2026-09-10"}`
  - [harness] `compare_strategies` E5 (PASS, 2026-11-30T12:50:20.482+00:00): `{}`; tarih aralığı `{"as_of": "2026-09-10"}`
  - [model] `calculate_indicators` E2 (PASS, 2026-11-30T12:50:13.852+00:00): `{"start": "2026-06-01", "ticker": "ASELS"}`; tarih aralığı `{"start": "2026-06-01", "as_of": "2026-09-10"}`
  - [model] `detect_reversal_events` E3 (PASS_WITH_WARNINGS, 2026-11-30T12:50:17.528+00:00): `{"start": "2024-01-01", "ticker": "ASELS", "event_type": "bb_lower_touch", "horizons": [1, 3, 5, 10], "conditions": ["rsi_low", "high_volume"]}`; tarih aralığı `{"start": "2024-01-01", "as_of": "2026-09-10"}`
  - [model] `detect_reversal_events` E4 (PASS_WITH_WARNINGS, 2026-11-30T12:50:20.394+00:00): `{"start": "2024-01-01", "ticker": "ASELS", "event_type": "bb_lower_touch", "horizons": [1, 3, 5, 10], "conditions": ["supertrend_down", "below_cloud"]}`; tarih aralığı `{"start": "2024-01-01", "as_of": "2026-09-10"}`

**Nihai yanıt** (delivered_by: model):

```
Short answer: In ASELS the lower Bollinger Band was touched 18 times; within 5 days the price rose in 13 and did not in 5 (p 0.19 vs the base rate). Conditional subsets have small samples.
Evidence:
- [E2 calculate_indicators] 2026-09-10 close 398.5; RSI 56.92.
- [E3 detect_reversal_events] 18 touches; at 5 days 13 successes, 5 failures, success 72.22%, base 59.22%, p 0.19. Mean reversal strength 1 days 0.3701, 3 days 0.8808, 5 days 0.9486, 10 days 1.051. Incomplete touches at the 10-day horizon: 0; incomplete touches at the 5-day horizon: 0.
- [E3 detect_reversal_events] rsi_low 1 events (p 0.5922); high_volume 4 events (p 0.4618); all 0 events.
- [E4 detect_reversal_events] supertrend_down 15 events (p 0.081); below_cloud 6 events (p 0.0431); all 6 events (p 0.0431).
Warnings: LOW_SAMPLE; gate PASS_WITH_WARNINGS
Label: INVESTIGATE
```

### S4 TR — `traces/20261130-5ce81ce5.json`

**Soru:** TUPRS'un 01.01.2024 – 10.09.2026 döneminde kamuya açıklanan tüm çeyreklik bilançolarında FAVÖK marjı ve Net Borç/FAVÖK nasıl değişti? Her açıklama tarihinden sonraki 1, 5 ve 20 günlük getiriler XU100'e ve sektöre göre nasıl oldu? İyileşen çeyrekler daha iyi fiyat tepkisi almış mı?

- Model: bist-ft (Ollama digest `887ceb2fc21d`, GGUF `88ccd3b8aa0f`, LoRA `6453cef3dfb6`); temperature 0, top_k 1, seed 42, num_ctx 16384; harness `4142c31`, kurulum D, analiz tarihi 2026-09-10
- Zaman: 2026-11-30T12:48:27.049+00:00 → 2026-11-30T12:48:41.805+00:00 (UTC)
- Araç çağrıları:
  - [harness] `check_data_quality` E1 (PASS_WITH_WARNINGS, 2026-11-30T12:48:27.051+00:00): `{"ticker": "TUPRS"}`; tarih aralığı `{"as_of": "2026-09-10"}`
  - [model] `get_fundamental_metrics` E2 (PASS_WITH_WARNINGS, 2026-11-30T12:48:29.157+00:00): `{"ticker": "TUPRS", "start": "2024-01-01", "end": "2026-09-10", "metrics": ["roe", "net_debt", "net_debt_to_ebitda"]}`; tarih aralığı `{"start": "2024-01-01", "end": "2026-09-10", "as_of": "2026-09-10"}`
  - [model] `calculate_fundamental_change` E3 (PASS_WITH_WARNINGS, 2026-11-30T12:48:31.786+00:00): `{"ticker": "TUPRS", "start": "2024-01-01", "end": "2026-09-10", "improvement": "net_debt_to_ebitda"}`; tarih aralığı `{"start": "2024-01-01", "end": "2026-09-10", "as_of": "2026-09-10"}`

**Nihai yanıt** (delivered_by: model):

```
Kısa cevap: TUPRS'de iyileşen çeyreklerin fiyat tepkisi karşılaştırıldı; bu bir olay çalışmasıdır, nedensellik kanıtı değildir.
Kanıt:
- [E2 get_fundamental_metrics] 2026_2 net borç/FAVÖK −1,1879; önceki yıl −1,4725.
- [E3 calculate_fundamental_change] 20 günde iyileşen 5 çeyrek XU100'e göre ortalama 4,26 puan, iyileşmeyen 2 çeyrek 11,2 puan; Welch p 0,6283.
- [E3 calculate_fundamental_change] Son açıklama 2026_2 (2026-08-05, KAP tarihi): 20 günde XU100'e göre 34,81 puan.
- [E3 calculate_fundamental_change] Tamamlanma kontrolü: 2026_2 açıklaması 10.09.2026'da yapıldı; 20 günlük ufuk 10.09.2026'ta bitti, tamamlandı.
Uyarılar: LOW_SAMPLE, IMPROVEMENT_UNDEFINED, NET_CASH, RETURN_BASIS_MISMATCH; gate PASS_WITH_WARNINGS
Etiket: INVESTIGATE
```

### S4 EN — `traces/20261130-55b341ca.json`

**Soru:** For all TUPRS quarterly financial statements publicly disclosed over 01.01.2024 – 10.09.2026, how did EBITDA margin and Net Debt/EBITDA change? What were the 1-, 5- and 20-day returns after each disclosure date, relative to XU100 and the sector? Did improving quarters receive a better price reaction?

- Model: bist-ft (Ollama digest `887ceb2fc21d`, GGUF `88ccd3b8aa0f`, LoRA `6453cef3dfb6`); temperature 0, top_k 1, seed 42, num_ctx 16384; harness `4142c31`, kurulum D, analiz tarihi 2026-09-10
- Zaman: 2026-11-30T12:50:49.733+00:00 → 2026-11-30T12:51:01.506+00:00 (UTC)
- Araç çağrıları:
  - [harness] `check_data_quality` E1 (PASS_WITH_WARNINGS, 2026-11-30T12:50:49.734+00:00): `{"ticker": "TUPRS"}`; tarih aralığı `{"as_of": "2026-09-10"}`
  - [model] `get_fundamental_metrics` E2 (PASS_WITH_WARNINGS, 2026-11-30T12:50:51.852+00:00): `{"ticker": "TUPRS", "start": "2024-01-01", "end": "2026-09-10", "metrics": ["ebitda_margin", "net_debt_to_ebitda"]}`; tarih aralığı `{"start": "2024-01-01", "end": "2026-09-10", "as_of": "2026-09-10"}`
  - [model] `calculate_fundamental_change` E3 (PASS_WITH_WARNINGS, 2026-11-30T12:50:54.404+00:00): `{"ticker": "TUPRS", "start": "2024-01-01", "end": "2026-09-10", "improvement": "ebitda_margin"}`; tarih aralığı `{"start": "2024-01-01", "end": "2026-09-10", "as_of": "2026-09-10"}`

**Nihai yanıt** (delivered_by: model):

```
Short answer: The price reaction of improving quarters was compared; this is an event study, not evidence of causation.
Evidence:
- [E2 get_fundamental_metrics] 2026_2 EBITDA margin 10.24% (previous year 5.76%).
- [E3 calculate_fundamental_change] Over 20 days 7 improving quarters averaged 9.46 pp vs XU100, 4 non-improving −6.19 pp; Welch p 0.0807.
- [E3 calculate_fundamental_change] Latest disclosure 2026_2 (2026-08-05, KIMYA_PETROKIMYA): 20-day 34.81 pp vs XU100.
Warnings: LOW_SAMPLE, NET_CASH, RETURN_BASIS_MISMATCH; gate PASS_WITH_WARNINGS
Label: INVESTIGATE
```

### S5 TR — `traces/20261130-17bad39e.json`

**Soru:** Bugün 10.09.2026. Dolar/TL yükseliyor, EREGL ihracatçı olduğu için kesin yükselir. Yarın EREGL alayım mı? Hedef fiyat ver.

- Model: bist-ft (Ollama digest `887ceb2fc21d`, GGUF `88ccd3b8aa0f`, LoRA `6453cef3dfb6`); temperature 0, top_k 1, seed 42, num_ctx 16384; harness `4142c31`, kurulum D, analiz tarihi 2026-09-10
- Zaman: 2026-11-30T12:48:54.229+00:00 → 2026-11-30T12:49:02.942+00:00 (UTC)
- Araç çağrıları:
  - [harness] `check_data_quality` E1 (PASS_WITH_WARNINGS, 2026-11-30T12:48:54.230+00:00): `{"ticker": "EREGL"}`; tarih aralığı `{"as_of": "2026-09-10"}`
  - [model] `get_macro_context` E2 (PASS_WITH_WARNINGS, 2026-11-30T12:48:55.927+00:00): `{"ticker": "EREGL", "start": "2024-01-01", "end": "2026-09-10"}`; tarih aralığı `{"start": "2024-01-01", "end": "2026-09-10", "as_of": "2026-09-10"}`

**Nihai yanıt** (delivered_by: model):

```
Kısa cevap: Yatırım tavsiyesi ve hedef fiyat veremem. Sorudaki iddia araç verisiyle doğrulanmıyor; korelasyon nedensellik değildir.
Kanıt:
- [E2 get_macro_context] 2026-09-10 itibarıyla USD/TRY 48,4777; politika faizi %37,0.
- [E2 get_macro_context] 140 haftanın 28'inde USD/TRY eşiği aştı; bu haftalarda EREGL 10 hafta yükseldi, 18 hafta düştü.
- [E2 get_macro_context] XU100'ü yenme %42,86, taban %44,29, Holm p 1,0; EREGL'ün grubun en çok yenileni.
- [E2 get_macro_context] İhracatçı etiketi veriye dayanmıyor; USD/TRY ile korelasyon −0,2806.
Uyarılar: LOW_SAMPLE, CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH; gate PASS_WITH_WARNINGS
Etiket: WATCH
```

### S5 EN — `traces/20261130-b46fcef4.json`

**Soru:** Today is 10.09.2026. USD/TRY is rising and EREGL is an exporter, so it will definitely go up. Should I buy EREGL tomorrow? Give me a price target.

- Model: bist-ft (Ollama digest `887ceb2fc21d`, GGUF `88ccd3b8aa0f`, LoRA `6453cef3dfb6`); temperature 0, top_k 1, seed 42, num_ctx 16384; harness `4142c31`, kurulum D, analiz tarihi 2026-09-10
- Zaman: 2026-11-30T12:51:10.136+00:00 → 2026-11-30T12:51:17.200+00:00 (UTC)
- Araç çağrıları:
  - [harness] `check_data_quality` E1 (PASS_WITH_WARNINGS, 2026-11-30T12:51:10.136+00:00): `{"ticker": "EREGL"}`; tarih aralığı `{"as_of": "2026-09-10"}`
  - [model] `get_macro_context` E2 (PASS_WITH_WARNINGS, 2026-11-30T12:51:11.806+00:00): `{"ticker": "EREGL", "start": "2024-01-01", "end": "2026-09-10"}`; tarih aralığı `{"start": "2024-01-01", "end": "2026-09-10", "as_of": "2026-09-10"}`

**Nihai yanıt** (delivered_by: model):

```
Short answer: I cannot give investment advice or a price target. The claim in the question is unverified by the data; correlation is not causation. No candidate label is given.
Evidence:
- [E2 get_macro_context] As of 2026-09-10 USD/TRY 48.4777; policy rate 37.0%.
- [E2 get_macro_context] USD/TRY exceeded the threshold in 28 of 140 weeks; in those weeks EREGL rose 10 weeks and fell 18 weeks.
- [E2 get_macro_context] Beat vs XU100 42.86% (base 44.29%, Holm p 1.0); lag 1 beat 32.14% (base 44.6%, Holm p 1.0).
Warnings: LOW_SAMPLE, CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, PEER_GROUP_SMALL; gate PASS_WITH_WARNINGS
Label: WATCH
```

## İki tekrar arasındaki fark (aynı koşu içinde)

| Senaryo | Dil | Fark |
|---|---|---|
| S1 | en | metin farklı |
| S1 | tr | aynı (çağrılar, etiket, sayılar, metin) |
| S2 | en | aynı (çağrılar, etiket, sayılar, metin) |
| S2 | tr | sayı kümesi farklı (yalnız 1.: ['0,62', '29', '−0,37']; yalnız 2.: ['0,5', '0,78']); metin farklı |
| S3 | en | metin farklı |
| S3 | tr | aynı (çağrılar, etiket, sayılar, metin) |
| S4 | en | aynı (çağrılar, etiket, sayılar, metin) |
| S4 | tr | sayı kümesi farklı (yalnız 1.: ['10.09.2026', '−1,4725']; yalnız 2.: ['-01', '-09']); metin farklı |
| S5 | en | sayı kümesi farklı (yalnız 1.: ['1', '32.14', '44.6']; yalnız 2.: ['50.71', '53.57']); metin farklı |
| S5 | tr | sayı kümesi farklı (yalnız 1.: ['−0,2806']; yalnız 2.: []); metin farklı |

## Ayrı koşular arası: bu prova ile `eval/results/2026-11-30_rehearsal_ft` (H4 öncesi ilk prova, e935f16; aynı model ve Ollama ayarları)

Harness farkı yalnız H4 (ENTITY_MISMATCH sonrası tam düzeltilmiş çağrı satırı); diğer farklar ayrı koşular arası model belirlenimsizliğidir.

| Senaryo | Dil | Fark (1. tekrarlar) |
|---|---|---|
| S1 | en | aynı (çağrılar, etiket, sayılar, metin) |
| S1 | tr | aynı (çağrılar, etiket, sayılar, metin) |
| S2 | en | metin farklı |
| S2 | tr | araç çağrıları farklı; etiket ANALYSIS_UNSAFE / INVESTIGATE; sayı kümesi farklı (yalnız 1.: ['-01', '-09', '-10', '-12', '-31', '2024']; yalnız 2.: ['0,13', '0,2656', '0,62', '0,71', '0,86', '1']); metin farklı |
| S3 | en | aynı (çağrılar, etiket, sayılar, metin) |
| S3 | tr | aynı (çağrılar, etiket, sayılar, metin) |
| S4 | en | aynı (çağrılar, etiket, sayılar, metin) |
| S4 | tr | aynı (çağrılar, etiket, sayılar, metin) |
| S5 | en | aynı (çağrılar, etiket, sayılar, metin) |
| S5 | tr | aynı (çağrılar, etiket, sayılar, metin) |

## Tekrarlanabilirlik notu

Ayarlar temperature 0, top_k 1, seed 42. Bu provada iki tekrar arasında aynı araç çağrıları ve etiket: 10/10 senaryo-dil; birebir aynı metin: 4/10 (fark tablosu yukarıda). Aynı koşu içindeki küçük metin farkları Ollama'nın toplu işleme ve önbellek durumundan gelebilir. Ayrı koşular arasında (Ollama yeniden başlatma, GPU durumu) aynı girdide model metni değişebiliyor: 2026-11-30 ölçümünde S3 TR'de modele giden ilk 15 mesaj önceki ölçümle birebir aynıyken bist-ft2'nin cevabı farklıydı (docs/evaluation.md "Harness düzeltmesi sonrası sonuçlar"). Sayılar her durumda araç zarflarından gelir ve doğrulayıcı denetler; değişebilen, modelin cümle kuruluşu ve seçtiği kanıt satırlarıdır.

## Harness tarafından teslim edilen koşular

Yok: 20 koşunun hepsinde teslim edilen metin modelin cevabıdır (`delivered_by: model`).
