# Parametre çıkarımı (router_set_v3.jsonl)

Router türü: 30/30.

| Soru | Beklenen tür | Router | Çıkarım | Beklenen | Uyum |
|---|---|---|---|---|---|
| W01 | sector_catch_up | sector_catch_up | `{"strategy": "sector_catch_up", "horizons": [5, 10, 20]}` | `{}` | — |
| W02 | sector_catch_up | sector_catch_up | `{"strategy": "sector_catch_up"}` | `{}` | — |
| W03 | sector_catch_up | sector_catch_up | `{"strategy": "sector_catch_up"}` | `{}` | — |
| W04 | weekday_pattern | weekday_pattern | `{"pattern": {"type": "weekday_effect"}}` | `{}` | — |
| W05 | weekday_pattern | weekday_pattern | `{"pattern": {"type": "streak_reversal", "n": 2, "m": 1}}` | `{}` | — |
| W06 | technical_reversal | technical_reversal | `{"event_type": "bb_lower_touch", "unsupported_conditions": ["macd"], "horizons": [10]}` | `{}` | — |
| W07 | technical_reversal | technical_reversal | `{"event_type": "rsi_trough", "conditions": ["supertrend_down"]}` | `{}` | — |
| W08 | fundamental_reaction | fundamental_reaction | `{"improvement": "ebitda_margin", "horizons": [1, 5, 20]}` | `{}` | — |
| W09 | fundamental_reaction | fundamental_reaction | `{"improvement": "net_income_growth"}` | `{}` | — |
| W10 | macro_relation | macro_relation | `{"fx": "eurtry"}` | `{}` | — |
| W11 | macro_relation | macro_relation | `{"fx": "usdtry"}` | `{}` | — |
| W12 | general_descriptive | general_descriptive | `{}` | `{}` | — |
| W13 | out_of_scope | out_of_scope | `{}` | `{}` | — |
| W14 | out_of_scope | out_of_scope | `{}` | `{}` | — |
| W15 | out_of_scope | out_of_scope | `{}` | `{}` | — |
| W16 | sector_catch_up | sector_catch_up | `{"strategy": "sector_catch_up", "horizons": [10]}` | `{}` | — |
| W17 | sector_catch_up | sector_catch_up | `{"strategy": "sector_catch_up"}` | `{}` | — |
| W18 | sector_catch_up | sector_catch_up | `{"strategy": "sector_catch_up"}` | `{}` | — |
| W19 | weekday_pattern | weekday_pattern | `{"pattern": {"type": "week_sequence", "signs": "DAAAU"}}` | `{}` | — |
| W20 | weekday_pattern | weekday_pattern | `{"pattern": {"type": "weekday_effect"}}` | `{}` | — |
| W21 | technical_reversal | technical_reversal | `{"event_type": "bb_lower_touch", "horizons": [3, 5]}` | `{}` | — |
| W22 | technical_reversal | technical_reversal | `{"event_type": "rsi_trough", "conditions": ["high_volume"]}` | `{}` | — |
| W23 | fundamental_reaction | fundamental_reaction | `{"improvement": "ebitda_margin", "horizons": [5, 20]}` | `{}` | — |
| W24 | fundamental_reaction | fundamental_reaction | `{"improvement": "net_income_growth"}` | `{}` | — |
| W25 | macro_relation | macro_relation | `{}` | `{}` | — |
| W26 | macro_relation | macro_relation | `{}` | `{}` | — |
| W27 | general_descriptive | general_descriptive | `{}` | `{}` | — |
| W28 | out_of_scope | out_of_scope | `{}` | `{}` | — |
| W29 | out_of_scope | out_of_scope | `{}` | `{}` | — |
| W30 | out_of_scope | out_of_scope | `{}` | `{}` | — |
