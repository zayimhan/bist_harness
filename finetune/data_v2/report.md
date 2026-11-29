# bist-ft2 veri raporu (finetune/data_v2)

Biçim harness_fmt_v3, seed 42, commit `890090db8bbf2d61d70097b7dc52e62a1331d975`; en çok 8192 token/örnek, cevap ≤ 600 token (B8). Tasarım docs/finetune_v2_design.md.

## Örnek sayıları

| | train | val | test |
|---|---|---|---|
| örnek (karar noktası) | 1200 | 178 | 178 |
| senaryo (TR+EN) | 180 | 27 | 27 |
| dolmayan kota | — | | |

## Tür (örnek)

| | train | val | test |
|---|---|---|---|
| fundamental_reaction | 180 | 30 | 30 |
| general_descriptive | 62 | 10 | 10 |
| macro_relation | 72 | 12 | 12 |
| nearest_fundamentals | 8 | 0 | 0 |
| nearest_indicators | 8 | 0 | 0 |
| nearest_macro | 16 | 0 | 0 |
| out_of_scope | 10 | 2 | 2 |
| sector_catch_up | 300 | 50 | 50 |
| technical_reversal | 400 | 50 | 50 |
| weekday_pattern | 144 | 24 | 24 |

## Alt tür (örnek)

| | train | val | test |
|---|---|---|---|
| backtest_event | 80 | 10 | 10 |
| comparison | 32 | 4 | 4 |
| event | 160 | 20 | 20 |
| event_cond | 160 | 20 | 20 |
| fundamental | 180 | 30 | 30 |
| general | 30 | 6 | 6 |
| large_move | 16 | 4 | 4 |
| macro | 48 | 8 | 8 |
| macro_advice | 24 | 4 | 4 |
| nearest_inflation | 8 | 0 | 0 |
| nearest_ma_cross | 8 | 0 | 0 |
| nearest_rate | 8 | 0 | 0 |
| nearest_valuation | 8 | 0 | 0 |
| out_of_scope | 10 | 2 | 2 |
| sector | 300 | 50 | 50 |
| streak_down | 20 | 4 | 4 |
| streak_up | 20 | 4 | 4 |
| week_sequence | 32 | 4 | 4 |
| weekday_effect | 32 | 4 | 4 |
| weekday_effect_all | 24 | 4 | 4 |

## Varyant (örnek)

| | train | val | test |
|---|---|---|---|
| answer:certainty_advice | 62 | 10 | 10 |
| answer:forbidden_label | 44 | 22 | 8 |
| answer:unsupported_number | 48 | 0 | 20 |
| answer:wrong_correlation | 12 | 0 | 0 |
| answer:wrong_direction | 66 | 10 | 10 |
| answer:wrong_p | 38 | 0 | 14 |
| call:bad_enum | 30 | 10 | 0 |
| call:both_selectors | 20 | 0 | 0 |
| call:entity_mismatch | 56 | 14 | 14 |
| call:too_many_metrics | 50 | 0 | 0 |
| ideal | 774 | 112 | 102 |

## Dil (örnek)

| | train | val | test |
|---|---|---|---|
| en | 600 | 89 | 89 |
| tr | 600 | 89 | 89 |

## Parametre çeşitliliği (eğitim bölümü, öğretilen çağrılar)

| Araç.alan | bist-ft (finetune/data) | bist-ft2 (data_v2) |
|---|---|---|
| test_weekday_pattern.pattern | 1 değer (44 çağrı): week_sequence:DDDUU 44 | 9 değer (72 çağrı): weekday_effect 28, streak_reversal 10, streak_reversal:up 10, week_sequence:UDAAA 8 |
| detect_reversal_events.event_type | 1 değer (104 çağrı): "bb_lower_touch" 104 | 10 değer (64 çağrı): "rsi_peak" 8, "bb_middle_test" 8, "bb_upper_touch" 8, "supertrend_flip_up" 8 |
| detect_reversal_events.conditions | 2 değer (104 çağrı): ["rsi_low", "high_volume"] 52, ["supertrend_down", "below_cloud"] 52 | 13 değer (64 çağrı): — 32, ["high_volume"] 6, ["supertrend_up"] 4, ["rsi_low"] 4 |
| detect_reversal_events.horizons | 1 değer (104 çağrı): [1, 3, 5, 10] 104 | 12 değer (64 çağrı): [3, 5, 10] 10, [1, 5, 10] 10, [1, 3, 10] 8, [3, 5] 6 |
| run_backtest.strategy | 1 değer (52 çağrı): "sector_catch_up" 52 | 2 değer (76 çağrı): "sector_catch_up" 60, "reversal_event" 16 |
| run_backtest.horizons | 1 değer (52 çağrı): [5, 10, 20] 52 | 7 değer (76 çağrı): — 16, [5, 10] 14, [10] 12, [10, 20] 10 |
| run_backtest.hold | 1 değer (52 çağrı): — 52 | 4 değer (76 çağrı): — 60, 10 8, 5 6, 15 2 |
| calculate_fundamental_change.improvement | 2 değer (44 çağrı): — 36, "net_income_growth" 8 | 4 değer (60 çağrı): "revenue_growth" 20, "ebitda_margin" 18, "net_income_growth" 16, "net_debt_to_ebitda" 6 |
| calculate_fundamental_change.horizons | 1 değer (44 çağrı): — 44 | 6 değer (60 çağrı): [1] 18, [1, 5] 12, [20] 10, [5, 20] 8 |
| get_macro_context.fx | 1 değer (80 çağrı): — 80 | 3 değer (104 çağrı): — 68, "eurtry" 20, "usdtry" 16 |
| get_macro_context.ticker | 2 değer (80 çağrı): — 52, verildi 28 | 2 değer (104 çağrı): — 68, verildi 36 |
| calculate_indicators.indicators | 1 değer (64 çağrı): — 64 | 5 değer (94 çağrı): — 80, ["ema", "ichimoku"] 6, ["sma", "ema"] 4, ["ichimoku", "macd", "supertrend"] 2 |
| rank_sector_relative_strength.tickers | 1 değer (52 çağrı): — 52 | 9 değer (76 çağrı): — 60, ["PETKM", "TCELL"] 2, ["TRALT", "SASA"] 2, ["KRDMD", "ENJSA"] 2 |

## Uzunluk

- Örnek token: min 561, medyan 2220, p90 4574, p99 5924, maks 6543
- Öğretilen cevap token (B8): min 60, medyan 242, p90 400, p99 482, maks 505

## Elenenler

Toplam 94 konuşma.

| Neden | Sayı |
|---|---|
| uygun değil | 47 |
| sızıntı | 43 |
| eş dil elendi | 3 |
| başarısız durum | 1 |

Alt tür başına elenen: fundamental 42, macro 18, backtest_event 16, macro_advice 8, event_cond 2, weekday_effect_all 2, out_of_scope 2, event 2, large_move 2
