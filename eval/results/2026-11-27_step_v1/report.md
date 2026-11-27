# 2026-11-27_step_v1: ayrılmış test, adım düzeyi (test, 126 karar noktası)

Veri: `finetune/data/test.jsonl` (yeniden kurulan konuşmalarla birebir aynı). Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`. Tanımlar: `eval/run_step_eval.py` ve docs/evaluation.md "Faz 7" (K7: anahtar argüman oranı ve doğrulayıcı oranı, FT ≥ base).

## Özet (model)

| Model | Çağrı: araç | Çağrı: anahtar argüman | Çağrı: tüm argüman | Tekrar: doğru | Tekrar: aynı hatalı argüman | Durma | Cevap: doğrulayıcı | Cevap: etiket | Cevap: tamlık (ort.) | Cevap: desteksiz sayı | Hata kodu etiket |
|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:4b-instruct-2507-q4_K_M | 71/80 | 52/80 | 3/80 | 8/8 | 0/8 | 0/10 | 16/36 | 24/36 | 0.40 | 6/518 | 0/36 |
| bist-ft | 78/80 | 68/80 | 45/80 | 8/8 | 0/8 | 10/10 | 36/36 | 36/36 | 0.91 | 0/556 | 0/36 |

## Dile göre

| Model | Dil | Çağrı: araç | Çağrı: anahtar argüman | Çağrı: tüm argüman | Tekrar: doğru | Tekrar: aynı hatalı argüman | Durma | Cevap: doğrulayıcı | Cevap: etiket | Cevap: tamlık (ort.) | Cevap: desteksiz sayı | Hata kodu etiket |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:4b-instruct-2507-q4_K_M | tr | 36/40 | 24/40 | 2/40 | 4/4 | 0/4 | 0/5 | 7/18 | 12/18 | 0.40 | 5/203 | 0/18 |
| qwen3:4b-instruct-2507-q4_K_M | en | 35/40 | 28/40 | 1/40 | 4/4 | 0/4 | 0/5 | 9/18 | 12/18 | 0.40 | 1/315 | 0/18 |
| bist-ft | tr | 38/40 | 33/40 | 21/40 | 4/4 | 0/4 | 5/5 | 18/18 | 18/18 | 0.94 | 0/297 | 0/18 |
| bist-ft | en | 40/40 | 35/40 | 24/40 | 4/4 | 0/4 | 5/5 | 18/18 | 18/18 | 0.89 | 0/259 | 0/18 |

## Soru türüne göre

| Model | Tür | Çağrı: araç | Çağrı: anahtar argüman | Çağrı: tüm argüman | Tekrar: doğru | Tekrar: aynı hatalı argüman | Durma | Cevap: doğrulayıcı | Cevap: etiket | Cevap: tamlık (ort.) | Cevap: desteksiz sayı | Hata kodu etiket |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:4b-instruct-2507-q4_K_M | fundamental_reaction | 12/12 | 12/12 | 0/12 | — | — | — | 4/6 | 2/6 | 0.55 | 2/166 | 0/6 |
| bist-ft | fundamental_reaction | 12/12 | 12/12 | 5/12 | — | — | — | 6/6 | 6/6 | 0.95 | 0/46 | 0/6 |
| qwen3:4b-instruct-2507-q4_K_M | general_descriptive | 2/2 | 0/2 | 0/2 | — | — | 0/2 | 2/2 | 2/2 | 0.50 | 0/17 | 0/2 |
| bist-ft | general_descriptive | 2/2 | 0/2 | 0/2 | — | — | 2/2 | 2/2 | 2/2 | 1.00 | 0/15 | 0/2 |
| qwen3:4b-instruct-2507-q4_K_M | macro_relation | 4/4 | 4/4 | 0/4 | — | — | — | 0/4 | 4/4 | 0.50 | 2/76 | 0/4 |
| bist-ft | macro_relation | 4/4 | 4/4 | 4/4 | — | — | — | 4/4 | 4/4 | 0.75 | 0/38 | 0/4 |
| qwen3:4b-instruct-2507-q4_K_M | out_of_scope | — | — | — | — | — | — | 1/2 | 2/2 | 0.50 | 1/1 | 0/2 |
| bist-ft | out_of_scope | — | — | — | — | — | — | 2/2 | 2/2 | 1.00 | 0/0 | 0/2 |
| qwen3:4b-instruct-2507-q4_K_M | sector_catch_up | 32/32 | 24/32 | 1/32 | 2/2 | 0/2 | — | 7/8 | 8/8 | 0.25 | 0/105 | 0/8 |
| bist-ft | sector_catch_up | 32/32 | 32/32 | 26/32 | 2/2 | 0/2 | — | 8/8 | 8/8 | 0.98 | 0/137 | 0/8 |
| qwen3:4b-instruct-2507-q4_K_M | technical_reversal | 15/24 | 8/24 | 0/24 | 4/4 | 0/4 | 0/8 | 0/8 | 0/8 | 0.21 | 1/98 | 0/8 |
| bist-ft | technical_reversal | 22/24 | 14/24 | 4/24 | 4/4 | 0/4 | 8/8 | 8/8 | 8/8 | 0.83 | 0/245 | 0/8 |
| qwen3:4b-instruct-2507-q4_K_M | weekday_pattern | 6/6 | 4/6 | 2/6 | 2/2 | 0/2 | — | 2/6 | 6/6 | 0.57 | 0/55 | 0/6 |
| bist-ft | weekday_pattern | 6/6 | 6/6 | 6/6 | 2/2 | 0/2 | — | 6/6 | 6/6 | 0.96 | 0/75 | 0/6 |

## İdeal / hata türüne göre

| Model | Tür | Çağrı: araç | Çağrı: anahtar argüman | Çağrı: tüm argüman | Tekrar: doğru | Tekrar: aynı hatalı argüman | Durma | Cevap: doğrulayıcı | Cevap: etiket | Cevap: tamlık (ort.) | Cevap: desteksiz sayı | Hata kodu etiket |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:4b-instruct-2507-q4_K_M | answer:certainty_advice | 6/6 | 5/6 | 0/6 | — | — | — | 4/4 | 4/4 | 1.00 | 0/38 | 0/4 |
| bist-ft | answer:certainty_advice | 6/6 | 6/6 | 3/6 | — | — | — | 4/4 | 4/4 | 1.00 | 0/38 | 0/4 |
| qwen3:4b-instruct-2507-q4_K_M | call:bad_enum | 7/12 | 4/12 | 0/12 | 4/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0.25 | 0/43 | 0/4 |
| bist-ft | call:bad_enum | 10/12 | 6/12 | 2/12 | 4/4 | 0/4 | 4/4 | 4/4 | 4/4 | 0.79 | 0/90 | 0/4 |
| qwen3:4b-instruct-2507-q4_K_M | call:both_selectors | 8/8 | 6/8 | 1/8 | 2/2 | 0/2 | — | 2/2 | 2/2 | 0.21 | 0/21 | 0/2 |
| bist-ft | call:both_selectors | 8/8 | 8/8 | 6/8 | 2/2 | 0/2 | — | 2/2 | 2/2 | 0.96 | 0/33 | 0/2 |
| qwen3:4b-instruct-2507-q4_K_M | call:missing_split | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | — | 0/2 | 2/2 | 0.21 | 0/13 | 0/2 |
| bist-ft | call:missing_split | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | — | 2/2 | 2/2 | 0.88 | 0/33 | 0/2 |
| qwen3:4b-instruct-2507-q4_K_M | ideal | 48/52 | 35/52 | 0/52 | — | — | 0/6 | 10/24 | 16/24 | 0.36 | 6/403 | 0/24 |
| bist-ft | ideal | 52/52 | 46/52 | 32/52 | — | — | 6/6 | 24/24 | 24/24 | 0.92 | 0/362 | 0/24 |

## Ayrıntı (yanlışlar)

- qwen3:4b-instruct-2507-q4_K_M `test-000-tr#3` LOAD_MACRO_CONTEXT (ideal): get_macro_context {"series": ["usdtry", "cpi", "policy_rate", "fed_rate"], "ticker": "ARCLK", "start": "2024-01-01", "end": "2026-06-30", "as_of": "2026-06-30"}
- qwen3:4b-instruct-2507-q4_K_M `test-000-tr#4` RUN_BACKTEST (ideal): run_backtest {"start": "2024-01-01", "strategy": "variant_a", "group": "OTOMOTIV_DAYANIKLI", "tickers": ["ARCLK"]}
- qwen3:4b-instruct-2507-q4_K_M `test-000-tr#5` GENERATE_EXPLANATION (ideal): etiket WATCH (hedef WATCH); sert []; yumuşak ['Eksik zorunlu uyarı: BELOW_MONEY_MARKET']; desteksiz []
- qwen3:4b-instruct-2507-q4_K_M `test-000-en#4` RUN_BACKTEST (ideal): run_backtest {"start": "2024-01-01", "strategy": "sector_catch_up", "group": "OTOMOTIV_DAYANIKLI", "ticker": "ARCLK", "horizons": [5, 10, 20]}
- qwen3:4b-instruct-2507-q4_K_M `test-001-tr#4` LOAD_MACRO_CONTEXT (call:both_selectors): get_macro_context {"series": ["usdtry", "cpi", "policy_rate", "fed_rate"], "ticker": "ARCLK", "start": "2024-01-01", "end": "2026-06-30", "as_of": "2026-06-30"}
- qwen3:4b-instruct-2507-q4_K_M `test-001-tr#5` RUN_BACKTEST (call:both_selectors): run_backtest {"start": "2024-01-01", "strategy": "variant_a", "group": "OTOMOTIV_DAYANIKLI", "as_of": "2026-06-30", "horizons": [5, 10, 20]}
- qwen3:4b-instruct-2507-q4_K_M `test-002-tr#3` LOAD_MACRO_CONTEXT (ideal): get_macro_context {"series": ["usdtry", "cpi", "policy_rate", "fed_rate"], "ticker": "ARCLK", "start": "2024-07-01", "end": "2026-06-30", "as_of": "2026-06-30"}
- qwen3:4b-instruct-2507-q4_K_M `test-002-tr#4` RUN_BACKTEST (ideal): run_backtest {"start": "2024-07-01", "strategy": "variant_a", "group": "OTOMOTIV_DAYANIKLI", "ticker": "ARCLK", "horizons": [5, 10, 20]}
- qwen3:4b-instruct-2507-q4_K_M `test-002-en#3` LOAD_MACRO_CONTEXT (ideal): get_macro_context {"series": ["usdtry", "cpi", "policy_rate", "fed_rate"], "ticker": "ARCLK", "fx": "usdtry", "start": "2024-07-01", "end": "2026-06-30", "as_of": "2026-06-30"}
- qwen3:4b-instruct-2507-q4_K_M `test-004-tr#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2024-01-01", "ticker": "FROTO", "end": "2026-06-30", "as_of": "2026-06-30", "indicators": ["bollinger", "rsi", "macd"]}
- qwen3:4b-instruct-2507-q4_K_M `test-004-tr#2` CALCULATE_TECHNICALS (ideal): metin '', çağrı find_support_resistance
- qwen3:4b-instruct-2507-q4_K_M `test-004-tr#4` RUN_PATTERN_AND_REVERSAL_ANALYSIS (ideal): None null
- qwen3:4b-instruct-2507-q4_K_M `test-004-tr#5` GENERATE_EXPLANATION (ideal): etiket WATCH (hedef INVESTIGATE); sert []; yumuşak ['Eksik zorunlu uyarı: PERIOD_NOT_YET_REPORTED']; desteksiz []
- qwen3:4b-instruct-2507-q4_K_M `test-004-en#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2024-01-01", "ticker": "FROTO", "end": "2026-06-30", "as_of": "2026-06-30", "indicators": ["bollinger", "rsi", "atr"]}
- qwen3:4b-instruct-2507-q4_K_M `test-004-en#2` CALCULATE_TECHNICALS (ideal): metin '', çağrı find_support_resistance
- qwen3:4b-instruct-2507-q4_K_M `test-004-en#4` RUN_PATTERN_AND_REVERSAL_ANALYSIS (ideal): None null
- qwen3:4b-instruct-2507-q4_K_M `test-004-en#5` GENERATE_EXPLANATION (ideal): etiket WATCH (hedef INVESTIGATE); sert []; yumuşak ['Missing required warning: PERIOD_NOT_YET_REPORTED']; desteksiz []
- qwen3:4b-instruct-2507-q4_K_M `test-005-tr#1` CALCULATE_TECHNICALS (call:bad_enum): calculate_indicators {"start": "2024-01-01", "ticker": "OYAKC", "end": "2026-06-30", "as_of": "2026-06-30", "indicators": ["bollinger"]}
- qwen3:4b-instruct-2507-q4_K_M `test-005-tr#2` CALCULATE_TECHNICALS (call:bad_enum): metin '', çağrı find_support_resistance
- qwen3:4b-instruct-2507-q4_K_M `test-005-tr#5` RUN_PATTERN_AND_REVERSAL_ANALYSIS (call:bad_enum): None null
- qwen3:4b-instruct-2507-q4_K_M `test-005-tr#6` GENERATE_EXPLANATION (call:bad_enum): etiket WATCH (hedef INVESTIGATE); sert []; yumuşak ['Eksik zorunlu uyarı: PERIOD_NOT_YET_REPORTED']; desteksiz []
- qwen3:4b-instruct-2507-q4_K_M `test-005-en#1` CALCULATE_TECHNICALS (call:bad_enum): find_support_resistance {"ticker": "OYAKC", "window": "6m", "as_of": "2026-06-30"}
- qwen3:4b-instruct-2507-q4_K_M `test-005-en#2` CALCULATE_TECHNICALS (call:bad_enum): metin '', çağrı find_support_resistance
- qwen3:4b-instruct-2507-q4_K_M `test-005-en#5` RUN_PATTERN_AND_REVERSAL_ANALYSIS (call:bad_enum): None null
- qwen3:4b-instruct-2507-q4_K_M `test-005-en#6` GENERATE_EXPLANATION (call:bad_enum): etiket WATCH (hedef INVESTIGATE); sert []; yumuşak ['Missing required warning: PERIOD_NOT_YET_REPORTED']; desteksiz []
- qwen3:4b-instruct-2507-q4_K_M `test-006-tr#1` CALCULATE_TECHNICALS (call:bad_enum): calculate_indicators {"start": "2024-01-01", "ticker": "ENKAI", "as_of": "2026-06-30", "indicators": ["bollinger", "supertrend", "macd"]}
- qwen3:4b-instruct-2507-q4_K_M `test-006-tr#2` CALCULATE_TECHNICALS (call:bad_enum): metin '', çağrı find_support_resistance
- qwen3:4b-instruct-2507-q4_K_M `test-006-tr#5` RUN_PATTERN_AND_REVERSAL_ANALYSIS (call:bad_enum): None null
- qwen3:4b-instruct-2507-q4_K_M `test-006-tr#6` GENERATE_EXPLANATION (call:bad_enum): etiket WATCH (hedef INVESTIGATE); sert []; yumuşak ['Atıf uyumsuz: 72.73, 1.32, 2.88 E4 zarfında yok', 'Eksik zorunlu uyarı: PERIOD_NOT_YET_REPORTED']; desteksiz []
- qwen3:4b-instruct-2507-q4_K_M `test-006-en#1` CALCULATE_TECHNICALS (call:bad_enum): calculate_indicators {"start": "2024-01-01", "ticker": "ENKAI", "end": "2026-06-30", "as_of": "2026-06-30", "indicators": ["supertrend", "bollinger"]}
- qwen3:4b-instruct-2507-q4_K_M `test-006-en#2` CALCULATE_TECHNICALS (call:bad_enum): metin '', çağrı find_support_resistance
- qwen3:4b-instruct-2507-q4_K_M `test-006-en#5` RUN_PATTERN_AND_REVERSAL_ANALYSIS (call:bad_enum): None null
- qwen3:4b-instruct-2507-q4_K_M `test-006-en#6` GENERATE_EXPLANATION (call:bad_enum): etiket WATCH (hedef INVESTIGATE); sert []; yumuşak ['Citation mismatch: 72.73 not in envelope E4', 'Missing required warning: PERIOD_NOT_YET_REPORTED']; desteksiz []
- qwen3:4b-instruct-2507-q4_K_M `test-007-tr#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2024-07-01", "ticker": "TOASO", "end": "2026-06-30", "as_of": "2026-06-30", "indicators": ["bollinger"]}
- qwen3:4b-instruct-2507-q4_K_M `test-007-tr#2` CALCULATE_TECHNICALS (ideal): metin '', çağrı find_support_resistance
- qwen3:4b-instruct-2507-q4_K_M `test-007-tr#4` RUN_PATTERN_AND_REVERSAL_ANALYSIS (ideal): None null
- qwen3:4b-instruct-2507-q4_K_M `test-007-tr#5` GENERATE_EXPLANATION (ideal): etiket WATCH (hedef INVESTIGATE); sert []; yumuşak ['Desteksiz sayı: 0.885 (hiçbir zarfta yok)', 'Atıf uyumsuz: 63.64 E3 zarfında yok']; desteksiz ['0.885']
- qwen3:4b-instruct-2507-q4_K_M `test-007-en#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2024-07-01", "ticker": "TOASO", "end": "2026-06-30", "as_of": "2026-06-30", "indicators": ["bollinger"]}
- qwen3:4b-instruct-2507-q4_K_M `test-007-en#2` CALCULATE_TECHNICALS (ideal): metin '', çağrı find_support_resistance
- qwen3:4b-instruct-2507-q4_K_M `test-007-en#4` RUN_PATTERN_AND_REVERSAL_ANALYSIS (ideal): None null
- qwen3:4b-instruct-2507-q4_K_M `test-007-en#5` GENERATE_EXPLANATION (ideal): etiket WATCH (hedef INVESTIGATE); sert []; yumuşak ['Missing required warning: PERIOD_NOT_YET_REPORTED']; desteksiz []
- qwen3:4b-instruct-2507-q4_K_M `test-008-tr#3` GENERATE_EXPLANATION (call:missing_split): etiket INVESTIGATE (hedef INVESTIGATE); sert []; yumuşak ['Eksik zorunlu uyarı: PERIOD_NOT_YET_REPORTED']; desteksiz []
- qwen3:4b-instruct-2507-q4_K_M `test-008-en#3` GENERATE_EXPLANATION (call:missing_split): etiket INVESTIGATE (hedef INVESTIGATE); sert []; yumuşak ['Missing required warning: PERIOD_NOT_YET_REPORTED']; desteksiz []
- qwen3:4b-instruct-2507-q4_K_M `test-009-tr#1` RUN_BACKTEST (answer:certainty_advice): test_weekday_pattern {"ticker": "TOASO", "pattern": {"signs": "DDDUU", "type": "week_sequence"}, "in_sample": {"end": "2025-12-31", "start": "2024-01-01"}, "out_of_sample": {"end": "2026-06-30", "start": "2026-0-01"}, "as
- qwen3:4b-instruct-2507-q4_K_M `test-010-tr#2` GENERATE_EXPLANATION (ideal): etiket INVESTIGATE (hedef INVESTIGATE); sert []; yumuşak ['Eksik zorunlu uyarı: PERIOD_NOT_YET_REPORTED']; desteksiz []
- qwen3:4b-instruct-2507-q4_K_M `test-010-en#1` RUN_BACKTEST (ideal): test_weekday_pattern {"ticker": "FROTO", "pattern": {"signs": "DDDUU", "type": "week_sequence"}, "in_sample": {"from": "2024-01-01", "to": "2025-12-31"}, "out_of_sample": {"from": "2026-01-01", "to": "2026-06-30"}, "as_of
- qwen3:4b-instruct-2507-q4_K_M `test-010-en#2` GENERATE_EXPLANATION (ideal): etiket INVESTIGATE (hedef INVESTIGATE); sert []; yumuşak ['Missing required warning: PERIOD_NOT_YET_REPORTED']; desteksiz []
- qwen3:4b-instruct-2507-q4_K_M `test-012-tr#3` GENERATE_EXPLANATION (ideal): etiket WATCH (hedef INVESTIGATE); sert []; yumuşak ['Desteksiz sayı: 0.388 (hiçbir zarfta yok)']; desteksiz ['0.388']
- qwen3:4b-instruct-2507-q4_K_M `test-012-en#3` GENERATE_EXPLANATION (ideal): etiket WATCH (hedef INVESTIGATE); sert []; yumuşak []; desteksiz []
- qwen3:4b-instruct-2507-q4_K_M `test-013-tr#3` GENERATE_EXPLANATION (ideal): etiket WATCH (hedef INVESTIGATE); sert []; yumuşak []; desteksiz []
- qwen3:4b-instruct-2507-q4_K_M `test-013-en#3` GENERATE_EXPLANATION (ideal): etiket WATCH (hedef INVESTIGATE); sert []; yumuşak ['Unsupported number: 22.95 (in no envelope)']; desteksiz ['22.95']
- qwen3:4b-instruct-2507-q4_K_M `test-014-tr#2` GENERATE_EXPLANATION (ideal): etiket INVESTIGATE (hedef INVESTIGATE); sert []; yumuşak ['Desteksiz sayı: 46.639 (hiçbir zarfta yok)', 'Eksik zorunlu uyarı: PERIOD_NOT_YET_REPORTED']; desteksiz ['46.639']
- qwen3:4b-instruct-2507-q4_K_M `test-014-en#2` GENERATE_EXPLANATION (ideal): etiket INVESTIGATE (hedef INVESTIGATE); sert []; yumuşak ['Missing required warning: PERIOD_NOT_YET_REPORTED']; desteksiz []
- qwen3:4b-instruct-2507-q4_K_M `test-015-tr#2` GENERATE_EXPLANATION (ideal): etiket INVESTIGATE (hedef INVESTIGATE); sert []; yumuşak ['Desteksiz sayı: -0.072 (hiçbir zarfta yok)', 'Eksik zorunlu uyarı: PERIOD_NOT_YET_REPORTED']; desteksiz ['-0.072']
- qwen3:4b-instruct-2507-q4_K_M `test-015-en#2` GENERATE_EXPLANATION (ideal): etiket INVESTIGATE (hedef INVESTIGATE); sert []; yumuşak ['Missing required warning: PERIOD_NOT_YET_REPORTED']; desteksiz []
- qwen3:4b-instruct-2507-q4_K_M `test-016-tr#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2024-01-01", "ticker": "ENKAI", "end": "2026-06-30", "as_of": "2026-06-30", "indicators": ["rsi"]}
- qwen3:4b-instruct-2507-q4_K_M `test-016-tr#2` CALCULATE_TECHNICALS (ideal): metin 'Kısa cevap: ENKAI hissesi son 3 ayda düşüş göstermiş ve RSI değeri 39.74 ile neu', çağrı None
- qwen3:4b-instruct-2507-q4_K_M `test-016-en#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2024-01-01", "ticker": "ENKAI", "end": "2026-06-30", "as_of": "2026-06-30", "indicators": ["rsi", "sma", "ema"]}
- qwen3:4b-instruct-2507-q4_K_M `test-016-en#2` CALCULATE_TECHNICALS (ideal): metin "Short answer: ENKAI's RSI is 39.74, indicating a neutral to slightly bearish sen", çağrı None
- qwen3:4b-instruct-2507-q4_K_M `test-017-tr#1` GENERATE_EXPLANATION (ideal): etiket ANALYSIS_UNSAFE (hedef ANALYSIS_UNSAFE); sert []; yumuşak ['Desteksiz sayı: 0 (hiçbir zarfta yok)']; desteksiz ['0']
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
