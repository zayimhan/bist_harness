# 2026-11-28_step_v2_norm: ayrılmış test, adım düzeyi (test, 126 karar noktası)

Veri: `finetune/data/test.jsonl` (yeniden kurulan konuşmalarla birebir aynı). Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`. Tanımlar: `eval/run_step_eval.py` ve docs/evaluation.md "Faz 7" (K7: anahtar argüman oranı ve doğrulayıcı oranı, FT ≥ base).

## Özet (model)

| Model | Çağrı: araç | Çağrı: anahtar argüman | Çağrı: anahtar argüman (normalize) | Çağrı: tüm argüman | Tekrar: doğru | Tekrar: aynı hatalı argüman | Durma | Cevap: doğrulayıcı | Cevap: etiket | Cevap: tamlık (ort.) | Cevap: desteksiz sayı | Hata kodu etiket |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bist-ft | 78/80 | 68/80 | 76/80 | 45/80 | 8/8 | 0/8 | 10/10 | 36/36 | 36/36 | 0.91 | 0/556 | 0/36 |

## Dile göre

| Model | Dil | Çağrı: araç | Çağrı: anahtar argüman | Çağrı: anahtar argüman (normalize) | Çağrı: tüm argüman | Tekrar: doğru | Tekrar: aynı hatalı argüman | Durma | Cevap: doğrulayıcı | Cevap: etiket | Cevap: tamlık (ort.) | Cevap: desteksiz sayı | Hata kodu etiket |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bist-ft | tr | 38/40 | 33/40 | 37/40 | 21/40 | 4/4 | 0/4 | 5/5 | 18/18 | 18/18 | 0.94 | 0/297 | 0/18 |
| bist-ft | en | 40/40 | 35/40 | 39/40 | 24/40 | 4/4 | 0/4 | 5/5 | 18/18 | 18/18 | 0.89 | 0/259 | 0/18 |

## Soru türüne göre

| Model | Tür | Çağrı: araç | Çağrı: anahtar argüman | Çağrı: anahtar argüman (normalize) | Çağrı: tüm argüman | Tekrar: doğru | Tekrar: aynı hatalı argüman | Durma | Cevap: doğrulayıcı | Cevap: etiket | Cevap: tamlık (ort.) | Cevap: desteksiz sayı | Hata kodu etiket |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bist-ft | fundamental_reaction | 12/12 | 12/12 | 12/12 | 5/12 | — | — | — | 6/6 | 6/6 | 0.95 | 0/46 | 0/6 |
| bist-ft | general_descriptive | 2/2 | 0/2 | 0/2 | 0/2 | — | — | 2/2 | 2/2 | 2/2 | 1.00 | 0/15 | 0/2 |
| bist-ft | macro_relation | 4/4 | 4/4 | 4/4 | 4/4 | — | — | — | 4/4 | 4/4 | 0.75 | 0/38 | 0/4 |
| bist-ft | out_of_scope | — | — | — | — | — | — | — | 2/2 | 2/2 | 1.00 | 0/0 | 0/2 |
| bist-ft | sector_catch_up | 32/32 | 32/32 | 32/32 | 26/32 | 2/2 | 0/2 | — | 8/8 | 8/8 | 0.98 | 0/137 | 0/8 |
| bist-ft | technical_reversal | 22/24 | 14/24 | 22/24 | 4/24 | 4/4 | 0/4 | 8/8 | 8/8 | 8/8 | 0.83 | 0/245 | 0/8 |
| bist-ft | weekday_pattern | 6/6 | 6/6 | 6/6 | 6/6 | 2/2 | 0/2 | — | 6/6 | 6/6 | 0.96 | 0/75 | 0/6 |

## İdeal / hata türüne göre

| Model | Tür | Çağrı: araç | Çağrı: anahtar argüman | Çağrı: anahtar argüman (normalize) | Çağrı: tüm argüman | Tekrar: doğru | Tekrar: aynı hatalı argüman | Durma | Cevap: doğrulayıcı | Cevap: etiket | Cevap: tamlık (ort.) | Cevap: desteksiz sayı | Hata kodu etiket |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bist-ft | answer:certainty_advice | 6/6 | 6/6 | 6/6 | 3/6 | — | — | — | 4/4 | 4/4 | 1.00 | 0/38 | 0/4 |
| bist-ft | call:bad_enum | 10/12 | 6/12 | 10/12 | 2/12 | 4/4 | 0/4 | 4/4 | 4/4 | 4/4 | 0.79 | 0/90 | 0/4 |
| bist-ft | call:both_selectors | 8/8 | 8/8 | 8/8 | 6/8 | 2/2 | 0/2 | — | 2/2 | 2/2 | 0.96 | 0/33 | 0/2 |
| bist-ft | call:missing_split | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | — | 2/2 | 2/2 | 0.88 | 0/33 | 0/2 |
| bist-ft | ideal | 52/52 | 46/52 | 50/52 | 32/52 | — | — | 6/6 | 24/24 | 24/24 | 0.92 | 0/362 | 0/24 |

## Ayrıntı (yanlışlar)

- bist-ft `test-004-tr#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2025-12-20", "ticker": "FROTO"}
- bist-ft `test-004-en#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2025-12-20", "ticker": "FROTO"}
- bist-ft `test-005-tr#1` CALCULATE_TECHNICALS (call:bad_enum): calculate_indicators {"start": "2025-12-20", "ticker": "OYAKC"}
- bist-ft `test-005-tr#5` RUN_PATTERN_AND_REVERSAL_ANALYSIS (call:bad_enum): None null
- bist-ft `test-005-en#1` CALCULATE_TECHNICALS (call:bad_enum): calculate_indicators {"start": "2025-12-20", "ticker": "OYAKC", "end": "2026-06-30"}
- bist-ft `test-006-tr#1` CALCULATE_TECHNICALS (call:bad_enum): calculate_indicators {"start": "2025-01-01", "ticker": "ENKAI", "indicators": ["rsi", "supertrend"]}
- bist-ft `test-006-tr#5` RUN_PATTERN_AND_REVERSAL_ANALYSIS (call:bad_enum): None null
- bist-ft `test-006-en#1` CALCULATE_TECHNICALS (call:bad_enum): calculate_indicators {"start": "2025-12-20", "ticker": "ENKAI"}
- bist-ft `test-007-tr#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2025-03-21", "ticker": "TOASO", "end": "2026-06-30"}
- bist-ft `test-007-en#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2025-01-01", "ticker": "TOASO", "end": "2026-06-30"}
- bist-ft `test-016-tr#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2025-03-21", "ticker": "ENKAI", "end": "2026-06-30"}
- bist-ft `test-016-en#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2025-01-01", "ticker": "ENKAI", "end": "2026-06-30"}
