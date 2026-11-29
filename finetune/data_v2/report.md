# bist-ft2 veri raporu (finetune/data_v2)

Biçim harness_fmt_v3, seed 42, commit `c09a7fe3bb464e9e34a4d783386390ef74c3ad41`; en çok 8192 token/örnek, cevap ≤ 600 token (B8). Tasarım docs/finetune_v2_design.md.

## Örnek sayıları

| | train | val | test |
|---|---|---|---|
| örnek (karar noktası) | 1228 | 174 | 174 |
| senaryo (TR+EN) | 192 | 28 | 28 |
| dolmayan kota | — | | |

## Tür (örnek)

| | train | val | test |
|---|---|---|---|
| fundamental_reaction | 174 | 24 | 24 |
| general_descriptive | 62 | 10 | 10 |
| macro_relation | 72 | 8 | 8 |
| nearest_fundamentals | 24 | 4 | 4 |
| nearest_indicators | 24 | 4 | 4 |
| nearest_macro | 48 | 8 | 8 |
| out_of_scope | 10 | 2 | 2 |
| sector_catch_up | 290 | 40 | 40 |
| technical_reversal | 380 | 50 | 50 |
| weekday_pattern | 144 | 24 | 24 |

## Alt tür (örnek)

| | train | val | test |
|---|---|---|---|
| backtest_event | 80 | 10 | 10 |
| comparison | 32 | 4 | 4 |
| event | 150 | 20 | 20 |
| event_cond | 150 | 20 | 20 |
| fundamental | 174 | 24 | 24 |
| general | 30 | 6 | 6 |
| large_move | 16 | 4 | 4 |
| macro | 48 | 4 | 4 |
| macro_advice | 24 | 4 | 4 |
| nearest_inflation | 24 | 4 | 4 |
| nearest_ma_cross | 24 | 4 | 4 |
| nearest_rate | 24 | 4 | 4 |
| nearest_valuation | 24 | 4 | 4 |
| out_of_scope | 10 | 2 | 2 |
| sector | 290 | 40 | 40 |
| streak_down | 20 | 4 | 4 |
| streak_up | 20 | 4 | 4 |
| week_sequence | 32 | 4 | 4 |
| weekday_effect | 32 | 4 | 4 |
| weekday_effect_all | 24 | 4 | 4 |

## Varyant (örnek)

| | train | val | test |
|---|---|---|---|
| answer:certainty_advice | 60 | 10 | 10 |
| answer:forbidden_label | 52 | 6 | 12 |
| answer:unsupported_number | 48 | 0 | 20 |
| answer:wrong_correlation | 12 | 0 | 0 |
| answer:wrong_direction | 66 | 10 | 10 |
| answer:wrong_p | 38 | 0 | 14 |
| call:bad_enum | 20 | 10 | 0 |
| call:both_selectors | 20 | 0 | 0 |
| call:entity_mismatch | 56 | 14 | 8 |
| call:too_many_metrics | 50 | 0 | 0 |
| ideal | 806 | 124 | 100 |

## Dil (örnek)

| | train | val | test |
|---|---|---|---|
| en | 614 | 87 | 87 |
| tr | 614 | 87 | 87 |

## Parametre çeşitliliği (eğitim bölümü, öğretilen çağrılar)

| Araç.alan | bist-ft (finetune/data) | bist-ft2 (data_v2) |
|---|---|---|
| test_weekday_pattern.pattern | 1 değer (44 çağrı): week_sequence:DDDUU 44 | 9 değer (72 çağrı): weekday_effect 28, streak_reversal 10, streak_reversal:up 10, week_sequence:UDAAA 8 |
| detect_reversal_events.event_type | 1 değer (104 çağrı): "bb_lower_touch" 104 | 10 değer (60 çağrı): "bb_middle_test" 8, "bb_upper_touch" 8, "kama_cross_up" 8, "cloud_breakout_up" 6 |
| detect_reversal_events.conditions | 2 değer (104 çağrı): ["rsi_low", "high_volume"] 52, ["supertrend_down", "below_cloud"] 52 | 12 değer (60 çağrı): — 30, ["high_volume"] 6, ["supertrend_up"] 4, ["rsi_low"] 4 |
| detect_reversal_events.horizons | 1 değer (104 çağrı): [1, 3, 5, 10] 104 | 12 değer (60 çağrı): [3, 5, 10] 10, [1, 5, 10] 10, [3, 5] 6, [5] 6 |
| run_backtest.strategy | 1 değer (52 çağrı): "sector_catch_up" 52 | 2 değer (74 çağrı): "sector_catch_up" 58, "reversal_event" 16 |
| run_backtest.horizons | 1 değer (52 çağrı): [5, 10, 20] 52 | 7 değer (74 çağrı): — 16, [5, 10] 14, [10, 20] 10, [5] 10 |
| run_backtest.hold | 1 değer (52 çağrı): — 52 | 4 değer (74 çağrı): — 58, 10 8, 5 6, 15 2 |
| calculate_fundamental_change.improvement | 2 değer (44 çağrı): — 36, "net_income_growth" 8 | 4 değer (58 çağrı): "revenue_growth" 20, "ebitda_margin" 18, "net_income_growth" 14, "net_debt_to_ebitda" 6 |
| calculate_fundamental_change.horizons | 1 değer (44 çağrı): — 44 | 6 değer (58 çağrı): [1] 18, [1, 5] 12, [20] 10, [5, 20] 8 |
| get_macro_context.fx | 1 değer (80 çağrı): — 80 | 3 değer (118 çağrı): — 82, "eurtry" 20, "usdtry" 16 |
| get_macro_context.ticker | 2 değer (80 çağrı): — 52, verildi 28 | 2 değer (118 çağrı): — 82, verildi 36 |
| calculate_indicators.indicators | 1 değer (64 çağrı): — 64 | 5 değer (98 çağrı): — 76, ["sma", "ema"] 12, ["ema", "ichimoku"] 6, ["ichimoku", "macd", "supertrend"] 2 |
| rank_sector_relative_strength.tickers | 1 değer (52 çağrı): — 52 | 9 değer (74 çağrı): — 58, ["PETKM", "TCELL"] 2, ["TRALT", "SASA"] 2, ["KRDMD", "ENJSA"] 2 |

## Uzunluk

- Örnek token: min 561, medyan 2176, p90 4504, p99 5915, maks 6543
- Öğretilen cevap token (B8): min 60, medyan 230, p90 378, p99 482, maks 505

## Elenenler

Toplam 94 konuşma.

| Neden | Sayı |
|---|---|
| uygun değil | 47 |
| sızıntı | 43 |
| eş dil elendi | 3 |
| başarısız durum | 1 |

Alt tür başına elenen: fundamental 42, macro 18, backtest_event 16, macro_advice 8, event_cond 2, weekday_effect_all 2, out_of_scope 2, event 2, large_move 2
