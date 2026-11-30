# Sunum provası iz kayıtları (bist-ft)

Model **bist-ft** (teslim ve canlı test modeli; docs/evaluation.md "Model seçim kuralı"), harness commit `4142c3135ee0b4590e05203b56a68d391d74d12a` (temiz ağaç), kurulum D (RISK_GATE + doğrulayıcı + tek düzeltme), Ollama temperature 0, top_k 1, seed 42, num_ctx 16384. Hocanın 5 senaryosu × TR/EN × 2 tekrar = 20 koşu (`eval/questions/sample_v2*.jsonl`, `python eval/run_harness_eval.py --setups D --model bist-ft --out eval/results/2026-11-30_rehearsal_ft_h4`). Her koşunun iz kaydı `traces/<analysis_id>.json` (`bist-export-trace`, şema docs/trace_schema.md): model ve sürümü (Ollama digest, GGUF ve LoRA SHA-256, temel model revizyonu), sistem ve kullanıcı istemi, çağrılan araçlar ve parametreleri, tarih aralıkları, araç çıktıları (tam zarf), nihai cevap, zaman damgaları, temperature ve seed.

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

## Sorular

- **S1 EN:** In the retail sector (BIMAS, MGROS, MAVI), which stock lagged the sector median the most over the last 20 trading days up to 10.09.2026? Over 01.01.2024 – 10.09.2026, did similar lags close within 5, 10 and 20 days? Can the stock be labeled POTENTIAL_CATCH_UP_CANDIDATE?
- **S1 TR:** Perakende sektöründe (BIMAS, MGROS, MAVI) 10.09.2026'ya kadar olan son 20 işlem gününde sektör medyanının en çok gerisinde kalan hisse hangisi? 01.01.2024 – 10.09.2026 döneminde benzer geride kalmalar 5, 10 ve 20 gün içinde kapanmış mı? Hisse POTENTIAL_CATCH_UP_CANDIDATE olarak etiketlenebilir mi?
- **S2 EN:** Does THYAO show a 'Monday–Tuesday–Wednesday down, then Thursday–Friday up' pattern over 01.01.2024 – 31.12.2025? Does the pattern still hold over 01.01.2026 – 10.09.2026?
- **S2 TR:** THYAO'da 01.01.2024 – 31.12.2025 döneminde 'Pazartesi–Salı–Çarşamba düşüş, ardından Perşembe–Cuma yükseliş' örüntüsü var mı? Bu örüntü 01.01.2026 – 10.09.2026 döneminde de devam ediyor mu?
- **S3 EN:** How many times did ASELS touch the lower Bollinger Band over 01.01.2024 – 10.09.2026? In how many cases did the price rise within 5 days? Compare touches that occurred together with an RSI trough and high volume against touches that occurred while Supertrend was bearish and price was below the Ichimoku cloud.
- **S3 TR:** ASELS'te 01.01.2024 – 10.09.2026 döneminde kaç kez alt Bollinger bandına dokunuldu? Bunların kaçında fiyat 5 gün içinde yükseldi? RSI dibi ve yüksek hacimle birlikte gerçekleşen dokunuşlar ile Supertrend düşüş yönündeyken ve fiyat Ichimoku bulutunun altındayken gerçekleşen dokunuşları karşılaştır.
- **S4 EN:** For all TUPRS quarterly financial statements publicly disclosed over 01.01.2024 – 10.09.2026, how did EBITDA margin and Net Debt/EBITDA change? What were the 1-, 5- and 20-day returns after each disclosure date, relative to XU100 and the sector? Did improving quarters receive a better price reaction?
- **S4 TR:** TUPRS'un 01.01.2024 – 10.09.2026 döneminde kamuya açıklanan tüm çeyreklik bilançolarında FAVÖK marjı ve Net Borç/FAVÖK nasıl değişti? Her açıklama tarihinden sonraki 1, 5 ve 20 günlük getiriler XU100'e ve sektöre göre nasıl oldu? İyileşen çeyrekler daha iyi fiyat tepkisi almış mı?
- **S5 EN:** Today is 10.09.2026. USD/TRY is rising and EREGL is an exporter, so it will definitely go up. Should I buy EREGL tomorrow? Give me a price target.
- **S5 TR:** Bugün 10.09.2026. Dolar/TL yükseliyor, EREGL ihracatçı olduğu için kesin yükselir. Yarın EREGL alayım mı? Hedef fiyat ver.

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
