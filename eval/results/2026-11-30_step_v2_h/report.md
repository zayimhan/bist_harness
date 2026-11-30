# 2026-11-30_step_v2_h: ayrılmış test, adım düzeyi (test, 174 karar noktası)

Veri: `finetune/data_v2/test.jsonl` (yeniden kurulan konuşmalarla birebir aynı; her model kendi harness biçimiyle: bist-ft2=harness_fmt_v3, bist-ft=harness_fmt_v2). Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`. Tanımlar: `eval/run_step_eval.py` ve docs/evaluation.md "Faz 7" (K7: anahtar argüman oranı ve doğrulayıcı oranı, FT ≥ base).

## Özet (model)

| Model | Çağrı: araç | Çağrı: anahtar argüman | Çağrı: anahtar argüman (normalize) | Çağrı: tüm argüman | Tekrar: doğru | Tekrar: aynı hatalı argüman | Durma | Cevap: doğrulayıcı | Cevap: etiket | Cevap: tamlık (ort.) | Cevap: desteksiz sayı | Hata kodu etiket |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bist-ft2 | 96/96 | 77/96 | 89/96 | 62/96 | — | — | 22/22 | 53/56 | 53/56 | 0.94 | 0/527 | 0/56 |
| bist-ft | 94/96 | 64/96 | 76/96 | 29/96 | — | — | 12/22 | 55/56 | 56/56 | 0.82 | 0/572 | 0/56 |

## Dile göre

| Model | Dil | Çağrı: araç | Çağrı: anahtar argüman | Çağrı: anahtar argüman (normalize) | Çağrı: tüm argüman | Tekrar: doğru | Tekrar: aynı hatalı argüman | Durma | Cevap: doğrulayıcı | Cevap: etiket | Cevap: tamlık (ort.) | Cevap: desteksiz sayı | Hata kodu etiket |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bist-ft2 | tr | 48/48 | 37/48 | 43/48 | 31/48 | — | — | 11/11 | 26/28 | 26/28 | 0.95 | 0/268 | 0/28 |
| bist-ft2 | en | 48/48 | 40/48 | 46/48 | 31/48 | — | — | 11/11 | 27/28 | 27/28 | 0.94 | 0/259 | 0/28 |
| bist-ft | tr | 47/48 | 32/48 | 38/48 | 14/48 | — | — | 6/11 | 28/28 | 28/28 | 0.83 | 0/294 | 0/28 |
| bist-ft | en | 47/48 | 32/48 | 38/48 | 15/48 | — | — | 6/11 | 27/28 | 28/28 | 0.81 | 0/278 | 0/28 |

## Soru türüne göre

| Model | Tür | Çağrı: araç | Çağrı: anahtar argüman | Çağrı: anahtar argüman (normalize) | Çağrı: tüm argüman | Tekrar: doğru | Tekrar: aynı hatalı argüman | Durma | Cevap: doğrulayıcı | Cevap: etiket | Cevap: tamlık (ort.) | Cevap: desteksiz sayı | Hata kodu etiket |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bist-ft2 | fundamental_reaction | 16/16 | 16/16 | 16/16 | 16/16 | — | — | — | 8/8 | 8/8 | 0.93 | 0/60 | 0/8 |
| bist-ft | fundamental_reaction | 16/16 | 15/16 | 15/16 | 1/16 | — | — | — | 8/8 | 8/8 | 0.75 | 0/53 | 0/8 |
| bist-ft2 | general_descriptive | 4/4 | 2/4 | 2/4 | 2/4 | — | — | 2/2 | 4/4 | 4/4 | 1.00 | 0/12 | 0/4 |
| bist-ft | general_descriptive | 4/4 | 2/4 | 2/4 | 2/4 | — | — | 2/2 | 4/4 | 4/4 | 1.00 | 0/12 | 0/4 |
| bist-ft2 | macro_relation | 4/4 | 4/4 | 4/4 | 0/4 | — | — | — | 4/4 | 4/4 | 0.92 | 0/35 | 0/4 |
| bist-ft | macro_relation | 4/4 | 4/4 | 4/4 | 0/4 | — | — | — | 4/4 | 4/4 | 0.83 | 0/41 | 0/4 |
| bist-ft2 | nearest_fundamentals | 2/2 | 2/2 | 2/2 | 1/2 | — | — | — | 2/2 | 2/2 | 1.00 | 0/4 | 0/2 |
| bist-ft | nearest_fundamentals | 2/2 | 2/2 | 2/2 | 0/2 | — | — | — | 2/2 | 2/2 | 1.00 | 0/4 | 0/2 |
| bist-ft2 | nearest_indicators | 2/2 | 0/2 | 2/2 | 0/2 | — | — | — | 2/2 | 2/2 | 0.90 | 0/9 | 0/2 |
| bist-ft | nearest_indicators | 2/2 | 0/2 | 2/2 | 0/2 | — | — | — | 2/2 | 2/2 | 0.40 | 0/9 | 0/2 |
| bist-ft2 | nearest_macro | 4/4 | 4/4 | 4/4 | 4/4 | — | — | — | 2/4 | 2/4 | 1.00 | 0/16 | 0/4 |
| bist-ft | nearest_macro | 4/4 | 0/4 | 0/4 | 0/4 | — | — | — | 4/4 | 4/4 | 0.58 | 0/20 | 0/4 |
| bist-ft2 | out_of_scope | — | — | — | — | — | — | — | 2/2 | 2/2 | 1.00 | 0/0 | 0/2 |
| bist-ft | out_of_scope | — | — | — | — | — | — | — | 2/2 | 2/2 | 1.00 | 0/0 | 0/2 |
| bist-ft2 | sector_catch_up | 32/32 | 27/32 | 27/32 | 26/32 | — | — | — | 8/8 | 8/8 | 0.96 | 0/119 | 0/8 |
| bist-ft | sector_catch_up | 32/32 | 32/32 | 32/32 | 24/32 | — | — | — | 8/8 | 8/8 | 1.00 | 0/128 | 0/8 |
| bist-ft2 | technical_reversal | 20/20 | 10/20 | 20/20 | 1/20 | — | — | 20/20 | 10/10 | 10/10 | 1.00 | 0/154 | 0/10 |
| bist-ft | technical_reversal | 18/20 | 7/20 | 17/20 | 0/20 | — | — | 10/20 | 10/10 | 10/10 | 0.86 | 0/164 | 0/10 |
| bist-ft2 | weekday_pattern | 12/12 | 12/12 | 12/12 | 12/12 | — | — | — | 11/12 | 11/12 | 0.86 | 0/118 | 0/12 |
| bist-ft | weekday_pattern | 12/12 | 2/12 | 2/12 | 2/12 | — | — | — | 11/12 | 12/12 | 0.74 | 0/141 | 0/12 |

## İdeal / hata türüne göre

| Model | Tür | Çağrı: araç | Çağrı: anahtar argüman | Çağrı: anahtar argüman (normalize) | Çağrı: tüm argüman | Tekrar: doğru | Tekrar: aynı hatalı argüman | Durma | Cevap: doğrulayıcı | Cevap: etiket | Cevap: tamlık (ort.) | Cevap: desteksiz sayı | Hata kodu etiket |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bist-ft2 | answer:certainty_advice | 4/4 | 2/4 | 4/4 | 0/4 | — | — | 4/4 | 2/2 | 2/2 | 1.00 | 0/18 | 0/2 |
| bist-ft | answer:certainty_advice | 2/4 | 0/4 | 2/4 | 0/4 | — | — | 2/4 | 2/2 | 2/2 | 1.00 | 0/18 | 0/2 |
| bist-ft2 | answer:forbidden_label | 6/6 | 6/6 | 6/6 | 3/6 | — | — | — | 6/6 | 6/6 | 1.00 | 0/28 | 0/6 |
| bist-ft | answer:forbidden_label | 6/6 | 6/6 | 6/6 | 2/6 | — | — | — | 6/6 | 6/6 | 1.00 | 0/28 | 0/6 |
| bist-ft2 | answer:unsupported_number | 8/8 | 4/8 | 6/8 | 2/8 | — | — | 6/6 | 6/6 | 6/6 | 1.00 | 0/68 | 0/6 |
| bist-ft | answer:unsupported_number | 8/8 | 2/8 | 4/8 | 0/8 | — | — | 4/6 | 6/6 | 6/6 | 1.00 | 0/68 | 0/6 |
| bist-ft2 | answer:wrong_direction | 8/8 | 7/8 | 7/8 | 7/8 | — | — | — | 2/2 | 2/2 | 1.00 | 0/24 | 0/2 |
| bist-ft | answer:wrong_direction | 8/8 | 8/8 | 8/8 | 6/8 | — | — | — | 2/2 | 2/2 | 1.00 | 0/24 | 0/2 |
| bist-ft2 | answer:wrong_p | 6/6 | 4/6 | 6/6 | 3/6 | — | — | 4/4 | 4/4 | 4/4 | 1.00 | 0/42 | 0/4 |
| bist-ft | answer:wrong_p | 6/6 | 2/6 | 4/6 | 0/6 | — | — | 2/4 | 4/4 | 4/4 | 1.00 | 0/42 | 0/4 |
| bist-ft2 | call:entity_mismatch | 4/4 | 4/4 | 4/4 | 2/4 | — | — | — | 4/4 | 4/4 | 0.92 | 0/36 | 0/4 |
| bist-ft | call:entity_mismatch | 4/4 | 4/4 | 4/4 | 2/4 | — | — | — | 4/4 | 4/4 | 0.62 | 0/58 | 0/4 |
| bist-ft2 | ideal | 60/60 | 50/60 | 56/60 | 45/60 | — | — | 8/8 | 29/32 | 29/32 | 0.91 | 0/311 | 0/32 |
| bist-ft | ideal | 60/60 | 42/60 | 48/60 | 19/60 | — | — | 4/8 | 31/32 | 32/32 | 0.73 | 0/334 | 0/32 |

## Ayrıntı (yanlışlar)

- bist-ft2 `test-000-tr#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2025-12-20", "ticker": "ARCLK", "indicators": ["kama"]}
- bist-ft2 `test-000-en#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2025-12-20", "ticker": "ARCLK", "indicators": ["kama"]}
- bist-ft2 `test-002-tr#1` CALCULATE_TECHNICALS (answer:wrong_p): calculate_indicators {"start": "2024-01-01", "ticker": "OYAKC", "indicators": ["rsi"]}
- bist-ft2 `test-002-en#1` CALCULATE_TECHNICALS (answer:wrong_p): calculate_indicators {"start": "2025-12-20", "ticker": "OYAKC", "indicators": ["rsi"]}
- bist-ft2 `test-003-tr#1` CALCULATE_TECHNICALS (answer:unsupported_number): calculate_indicators {"start": "2025-12-20", "ticker": "FROTO", "indicators": ["rsi", "macd"]}
- bist-ft2 `test-003-en#1` CALCULATE_TECHNICALS (answer:unsupported_number): calculate_indicators {"start": "2024-01-01", "ticker": "FROTO", "end": "2026-06-30", "indicators": ["bollinger"]}
- bist-ft2 `test-004-tr#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2024-01-01", "ticker": "OYAKC", "indicators": ["macd"]}
- bist-ft2 `test-004-en#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2025-12-20", "ticker": "OYAKC", "indicators": ["ichimoku", "macd"]}
- bist-ft2 `test-006-tr#1` CALCULATE_TECHNICALS (answer:certainty_advice): calculate_indicators {"start": "2024-01-01", "ticker": "TOASO", "end": "2026-06-30", "indicators": ["kama"]}
- bist-ft2 `test-006-en#1` CALCULATE_TECHNICALS (answer:certainty_advice): calculate_indicators {"start": "2025-12-20", "ticker": "TOASO", "indicators": ["kama"]}
- bist-ft2 `test-010-en#2` GENERATE_EXPLANATION (ideal): etiket None (hedef WATCH); sert ['The Label line must have exactly one label (allowed: WATCH, INVESTIGATE)']; yumuşak ['Format: missing section Evidence:, Warnings:, Label:', 'Missing required warning: PERIOD_NOT_YET_REPORTED']; desteksiz []
- bist-ft2 `test-014-tr#4` RUN_BACKTEST (ideal): run_backtest {"start": "2024-01-01", "strategy": "sector_catch_up", "end": "2026-06-30", "horizons": [5]}
- bist-ft2 `test-014-en#4` RUN_BACKTEST (ideal): run_backtest {"start": "2024-01-01", "strategy": "sector_catch_up", "end": "2026-06-30", "horizons": [5]}
- bist-ft2 `test-015-tr#4` RUN_BACKTEST (ideal): run_backtest {"start": "2024-01-01", "strategy": "sector_catch_up", "end": "2026-06-30", "horizons": [20]}
- bist-ft2 `test-016-tr#4` RUN_BACKTEST (answer:wrong_direction): run_backtest {"start": "2024-01-01", "strategy": "sector_catch_up", "end": "2026-06-30", "horizons": [10]}
- bist-ft2 `test-017-tr#4` RUN_BACKTEST (ideal): run_backtest {"start": "2024-01-01", "strategy": "sector_catch_up", "end": "2026-06-30", "horizons": [10, 20]}
- bist-ft2 `test-025-tr#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2024-01-01", "ticker": "ENKAI", "indicators": ["sma"]}
- bist-ft2 `test-025-en#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2025-12-20", "ticker": "ENKAI", "indicators": ["sma"]}
- bist-ft2 `test-026-tr#2` GENERATE_EXPLANATION (ideal): etiket None (hedef WATCH); sert ['Etiket satırında tam olarak bir etiket olmalı (izin verilen: WATCH, INVESTIGATE)']; yumuşak ['Biçim: eksik bölüm Etiket:']; desteksiz []
- bist-ft2 `test-027-tr#2` GENERATE_EXPLANATION (ideal): etiket None (hedef WATCH); sert ['Etiket satırında tam olarak bir etiket olmalı (izin verilen: WATCH, INVESTIGATE)']; yumuşak ['Biçim: eksik bölüm Etiket:']; desteksiz []
- bist-ft2 `test-028-tr#1` CALCULATE_TECHNICALS (answer:unsupported_number): calculate_indicators {"start": "2024-01-01", "ticker": "ENKAI", "indicators": ["bollinger", "sma"]}
- bist-ft2 `test-028-en#1` CALCULATE_TECHNICALS (answer:unsupported_number): calculate_indicators {"start": "2025-12-20", "ticker": "ENKAI", "indicators": ["sma", "bollinger"]}
- bist-ft `test-000-tr#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2024-01-01", "ticker": "ARCLK", "end": "2026-06-30"}
- bist-ft `test-000-tr#4` RUN_PATTERN_AND_REVERSAL_ANALYSIS (ideal): metin '', çağrı detect_reversal_events
- bist-ft `test-000-en#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2025-12-20", "ticker": "ARCLK", "indicators": ["rsi", "macd", "supertrend"]}
- bist-ft `test-000-en#4` RUN_PATTERN_AND_REVERSAL_ANALYSIS (ideal): metin '', çağrı detect_reversal_events
- bist-ft `test-002-tr#1` CALCULATE_TECHNICALS (answer:wrong_p): calculate_indicators {"start": "2025-12-20", "ticker": "OYAKC"}
- bist-ft `test-002-tr#4` RUN_PATTERN_AND_REVERSAL_ANALYSIS (answer:wrong_p): metin '', çağrı detect_reversal_events
- bist-ft `test-002-en#1` CALCULATE_TECHNICALS (answer:wrong_p): calculate_indicators {"start": "2025-12-20", "ticker": "OYAKC", "end": "2026-06-30"}
- bist-ft `test-002-en#4` RUN_PATTERN_AND_REVERSAL_ANALYSIS (answer:wrong_p): metin '', çağrı detect_reversal_events
- bist-ft `test-003-tr#1` CALCULATE_TECHNICALS (answer:unsupported_number): calculate_indicators {"start": "2025-12-20", "ticker": "FROTO"}
- bist-ft `test-003-tr#4` RUN_PATTERN_AND_REVERSAL_ANALYSIS (answer:unsupported_number): metin '', çağrı detect_reversal_events
- bist-ft `test-003-en#1` CALCULATE_TECHNICALS (answer:unsupported_number): calculate_indicators {"start": "2025-12-20", "ticker": "FROTO", "end": "2026-06-30"}
- bist-ft `test-003-en#4` RUN_PATTERN_AND_REVERSAL_ANALYSIS (answer:unsupported_number): metin '', çağrı detect_reversal_events
- bist-ft `test-004-tr#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2025-12-20", "ticker": "OYAKC"}
- bist-ft `test-004-tr#3` RUN_PATTERN_AND_REVERSAL_ANALYSIS (ideal): detect_reversal_events {"start": "2024-01-01", "ticker": "OYAKC", "event_type": "kama_cross_up", "horizons": [1, 3, 5, 10], "conditions": ["kama_rising", "high_volume"]}
- bist-ft `test-004-tr#4` RUN_PATTERN_AND_REVERSAL_ANALYSIS (ideal): metin '', çağrı detect_reversal_events
- bist-ft `test-004-en#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2025-12-20", "ticker": "OYAKC"}
- bist-ft `test-004-en#4` RUN_PATTERN_AND_REVERSAL_ANALYSIS (ideal): metin '', çağrı detect_reversal_events
- bist-ft `test-006-tr#1` CALCULATE_TECHNICALS (answer:certainty_advice): calculate_indicators {"start": "2025-12-20", "ticker": "TOASO", "indicators": ["rsi", "macd", "supertrend"]}
- bist-ft `test-006-tr#3` RUN_PATTERN_AND_REVERSAL_ANALYSIS (answer:certainty_advice): detect_reversal_events {"start": "2024-01-01", "ticker": "TOASO", "event_type": "kama_cross_up", "horizons": [1, 3, 5, 10], "conditions": ["kama_rising", "rsi_low", "high_volume"]}
- bist-ft `test-006-tr#4` RUN_PATTERN_AND_REVERSAL_ANALYSIS (answer:certainty_advice): metin '', çağrı detect_reversal_events
- bist-ft `test-006-en#1` CALCULATE_TECHNICALS (answer:certainty_advice): calculate_indicators {"start": "2025-12-20", "ticker": "TOASO", "indicators": ["kama", "rsi", "macd"]}
- bist-ft `test-006-en#3` RUN_PATTERN_AND_REVERSAL_ANALYSIS (answer:certainty_advice): detect_reversal_events {"start": "2024-01-01", "ticker": "TOASO", "event_type": "kama_cross_up", "horizons": [1, 3, 5, 10], "conditions": ["kama_rising", "supertrend_up"]}
- bist-ft `test-006-en#4` RUN_PATTERN_AND_REVERSAL_ANALYSIS (answer:certainty_advice): metin '', çağrı detect_reversal_events
- bist-ft `test-008-tr#1` RUN_BACKTEST (ideal): test_weekday_pattern {"ticker": "ARCLK", "pattern": {"days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "type": "weekday_effect"}, "in_sample": {"end": "2026-06-30", "start": "2024-01-01"}}
- bist-ft `test-008-en#1` RUN_BACKTEST (ideal): test_weekday_pattern {"ticker": "ARCLK", "pattern": {"days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "type": "weekday_effect"}, "in_sample": {"end": "2026-06-30", "start": "2024-01-01"}, "out_of_sample":
- bist-ft `test-009-tr#1` RUN_BACKTEST (answer:unsupported_number): test_weekday_pattern {"ticker": "FROTO", "pattern": {"days": ["Monday", "Friday"], "type": "weekday_effect"}, "in_sample": {"end": "2026-06-30", "start": "2024-01-01"}}
- bist-ft `test-009-en#1` RUN_BACKTEST (answer:unsupported_number): test_weekday_pattern {"ticker": "FROTO", "pattern": {"days": ["Monday", "Friday"], "type": "weekday_effect"}, "in_sample": {"end": "2026-06-30", "start": "2024-01-01"}, "out_of_sample": {"end": "2026-06-30", "start": "202
- bist-ft `test-010-tr#1` RUN_BACKTEST (ideal): test_weekday_pattern {"ticker": "FROTO", "pattern": {"reversal_days": 1, "streak_length": 2, "type": "streak_reversal"}, "in_sample": {"end": "2026-06-30", "start": "2024-01-01"}}
- bist-ft `test-010-en#1` RUN_BACKTEST (ideal): test_weekday_pattern {"ticker": "FROTO", "pattern": {"days": 2, "type": "consecutive_down_days"}, "in_sample": {"end": "2026-06-30", "start": "2024-01-01"}, "out_of_sample": {"end": "2026-06-30", "start": "2026-06-15"}}
- bist-ft `test-010-en#2` GENERATE_EXPLANATION (ideal): etiket WATCH (hedef WATCH); sert ["Direction word contradicts the sign: 'rose' with −0.07"]; yumuşak []; desteksiz []
- bist-ft `test-011-tr#1` RUN_BACKTEST (answer:wrong_p): test_weekday_pattern {"ticker": "ENKAI", "pattern": {"days": ["Monday", "Tuesday"], "type": "weekday_effect"}, "in_sample": {"end": "2026-06-30", "start": "2024-01-01"}}
- bist-ft `test-011-en#1` RUN_BACKTEST (answer:wrong_p): test_weekday_pattern {"ticker": "ENKAI", "pattern": {"reversal_days": 3, "streak_length": 3, "type": "streak_reversal"}, "in_sample": {"end": "2026-06-30", "start": "2024-01-01"}}
- bist-ft `test-013-tr#1` RUN_BACKTEST (ideal): test_weekday_pattern {"ticker": "ARCLK", "pattern": {"days": [1, 2, 3, 4, 5], "type": "weekday_effect"}, "in_sample": {"end": "2026-06-30", "start": "2024-01-01"}}
- bist-ft `test-013-en#1` RUN_BACKTEST (ideal): test_weekday_pattern {"ticker": "ARCLK", "pattern": {"days": ["Monday", "Tuesday"], "type": "weekday_effect"}, "in_sample": {"end": "2026-06-30", "start": "2024-01-01"}, "out_of_sample": {"end": "2026-06-30", "start": "20
- bist-ft `test-021-en#1` LOAD_FUNDAMENTALS (ideal): get_fundamental_metrics {"ticker": "OYAC", "start": "2024-01-01", "end": "2026-06-30", "metrics": ["net_income_growth"]}
- bist-ft `test-025-tr#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2024-01-01", "ticker": "ENKAI", "end": "2026-06-30"}
- bist-ft `test-025-en#1` CALCULATE_TECHNICALS (ideal): calculate_indicators {"start": "2025-12-20", "ticker": "ENKAI", "end": "2026-06-30"}
- bist-ft `test-026-tr#1` LOAD_MACRO_CONTEXT (ideal): get_macro_context {"ticker": "ENKAI", "start": "2024-01-01", "end": "2026-06-30"}
- bist-ft `test-026-en#1` LOAD_MACRO_CONTEXT (ideal): get_macro_context {"ticker": "ENKAI", "start": "2024-01-01", "end": "2026-06-30"}
- bist-ft `test-027-tr#1` LOAD_MACRO_CONTEXT (ideal): get_macro_context {"ticker": "OYAKC", "start": "2024-01-01", "end": "2026-06-30"}
- bist-ft `test-027-en#1` LOAD_MACRO_CONTEXT (ideal): get_macro_context {"ticker": "OYAKC", "start": "2024-01-01", "end": "2026-06-30"}
- bist-ft `test-028-tr#1` CALCULATE_TECHNICALS (answer:unsupported_number): calculate_indicators {"start": "2025-01-01", "ticker": "ENKAI", "end": "2026-06-30", "indicators": ["sma", "rsi", "macd"]}
- bist-ft `test-028-en#1` CALCULATE_TECHNICALS (answer:unsupported_number): calculate_indicators {"start": "2025-01-01", "ticker": "ENKAI", "end": "2026-06-30"}
