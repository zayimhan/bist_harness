# Parametre çıkarımı (param_set_v1.jsonl)

Router türü: 20/20.
- pattern (denetlenen): 6/6
- event_type (denetlenen): 4/4
- strategy (denetlenen): 3/3
- improvement (denetlenen): 3/3
- fx (denetlenen): 2/2
- horizons (yalnız ölçülen): 7/7
- tür ve tüm alanlar doğru: 20/20

| Soru | Beklenen tür | Router | Çıkarım | Beklenen | Uyum |
|---|---|---|---|---|---|
| P01 | weekday_pattern | weekday_pattern | `{"pattern": {"type": "weekday_effect"}}` | `{"pattern": {"type": "weekday_effect"}}` | pattern ✓ |
| P02 | weekday_pattern | weekday_pattern | `{"pattern": {"type": "weekday_effect"}}` | `{"pattern": {"type": "weekday_effect"}}` | pattern ✓ |
| P03 | weekday_pattern | weekday_pattern | `{"pattern": {"type": "week_sequence", "signs": "UUDDD"}}` | `{"pattern": {"type": "week_sequence", "signs": "UUDDD"}}` | pattern ✓ |
| P04 | weekday_pattern | weekday_pattern | `{"pattern": {"type": "week_sequence", "signs": "ADUAA", "condition_days": 2}}` | `{"pattern": {"type": "week_sequence", "signs": "ADUAA", "condition_days": 2}}` | pattern ✓ |
| P05 | weekday_pattern | weekday_pattern | `{"pattern": {"type": "streak_reversal", "n": 3, "m": 2}}` | `{"pattern": {"type": "streak_reversal", "n": 3, "m": 2}}` | pattern ✓ |
| P06 | weekday_pattern | weekday_pattern | `{"pattern": {"type": "large_move_reversal", "threshold_pct": 5.0, "horizons": [1, 5]}}` | `{"pattern": {"type": "large_move_reversal", "threshold_pct": 5, "horizons": [1, 5]}}` | pattern ✓ |
| P07 | technical_reversal | technical_reversal | `{"event_type": "rsi_trough", "horizons": [3, 10]}` | `{"event_type": "rsi_trough", "horizons": [3, 10]}` | event_type ✓, horizons ✓ |
| P08 | technical_reversal | technical_reversal | `{"event_type": "bb_lower_touch", "unsupported_conditions": ["macd"], "horizons": [5]}` | `{"event_type": "bb_lower_touch", "horizons": [5]}` | event_type ✓, horizons ✓ |
| P09 | technical_reversal | technical_reversal | `{"event_type": "supertrend_flip_up", "horizons": [5]}` | `{"event_type": "supertrend_flip_up", "horizons": [5]}` | event_type ✓, horizons ✓ |
| P10 | technical_reversal | technical_reversal | `{}` | `{}` | — |
| P11 | technical_reversal | technical_reversal | `{"event_type": "cloud_breakout_up", "horizons": [10]}` | `{"event_type": "cloud_breakout_up", "horizons": [10]}` | event_type ✓, horizons ✓ |
| P12 | sector_catch_up | sector_catch_up | `{"strategy": "sector_catch_up", "horizons": [10, 20]}` | `{"strategy": "sector_catch_up", "horizons": [10, 20]}` | strategy ✓, horizons ✓ |
| P13 | technical_reversal | technical_reversal | `{"event_type": "bb_lower_touch", "strategy": "reversal_event", "hold": 10}` | `{"strategy": "reversal_event"}` | strategy ✓ |
| P14 | sector_catch_up | sector_catch_up | `{"strategy": "sector_catch_up"}` | `{"strategy": "sector_catch_up"}` | strategy ✓ |
| P15 | macro_relation | macro_relation | `{"fx": "eurtry"}` | `{"fx": "eurtry"}` | fx ✓ |
| P16 | macro_relation | macro_relation | `{}` | `{}` | — |
| P17 | macro_relation | macro_relation | `{"fx": "usdtry"}` | `{"fx": "usdtry"}` | fx ✓ |
| P18 | fundamental_reaction | fundamental_reaction | `{"improvement": "net_debt_to_ebitda", "horizons": [5]}` | `{"improvement": "net_debt_to_ebitda", "horizons": [5]}` | improvement ✓, horizons ✓ |
| P19 | fundamental_reaction | fundamental_reaction | `{"improvement": "revenue_growth"}` | `{"improvement": "revenue_growth"}` | improvement ✓ |
| P20 | fundamental_reaction | fundamental_reaction | `{"improvement": "net_income_growth", "horizons": [1, 5, 20]}` | `{"improvement": "net_income_growth", "horizons": [1, 5, 20]}` | improvement ✓, horizons ✓ |
