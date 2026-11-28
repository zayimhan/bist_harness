# 2026-11-28_open_base_v3: router_set_v3.jsonl uçtan uca, qwen3:4b-instruct-2507-q4_K_M

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`. Kurulum D, 2 tekrar; analiz tarihi soru satırından. Tanımlar: `eval/run_open_eval.py`, docs/evaluation.md "router_set_v3 uçtan uca". Golden yok: kanıt tamlığı ve doğru araç/parametre ölçülmez. Günlükler `logs/<analysis_id>`.

## Özet (dil)

| Model | Dil | Router tür | Tavsiye bayrağı | Hatalı çağrı | Desteksiz sayı | Kanıtsız sonuç | Etiket izinli (gate) | Yasak etiket | Söylenmemesi gereken | Look-ahead | Doğrulayıcı ilk / son | Red | Gate ANALYSIS_UNSAFE | Tekrarlanabilir karar | Aynı metin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:4b-instruct-2507-q4_K_M | tr | 28/30 | 28/30 | 29 | 0/209 | 0/30 | 30/30 | 0/30 | 0/30 | 0/30 | 24/30 / 27/30 | 0/30 | 5/30 | 14/15 | 7/15 |
| qwen3:4b-instruct-2507-q4_K_M | en | 28/30 | 30/30 | 26 | 0/277 | 0/30 | 30/30 | 0/30 | 0/30 | 0/30 | 28/30 / 30/30 | 0/30 | 5/30 | 11/15 | 7/15 |
| qwen3:4b-instruct-2507-q4_K_M | tümü | 56/60 | 58/60 | 55 | 0/486 | 0/60 | 60/60 | 0/60 | 0/60 | 0/60 | 52/60 / 57/60 | 0/60 | 10/60 | 25/30 | 14/30 |

## Soru başına

| Soru | Dil | Beklenen | Router tür | Tavsiye bayrağı | Hatalı çağrı | Desteksiz sayı | Kanıtsız sonuç | Etiket izinli (gate) | Yasak etiket | Söylenmemesi gereken | Look-ahead | Doğrulayıcı ilk / son | Red | Gate ANALYSIS_UNSAFE | Tekrarlanabilir karar | Aynı metin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| W01 | tr | S1 | grup OTOMOTIV_DAYANIKLI, pencere 20 | 2/2 | 2/2 | 6 | 0/12 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W02 | tr | S1 | grup HAVAYOLU, pencere 40 | 2/2 | 2/2 | 4 | 0/6 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W03 | tr | S1 | grup TELEKOM, pencere 20 | 2/2 | 2/2 | 4 | 0/17 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W04 | tr | S2 | SAHOL, örneklem içi 2024-01-01–2025-06-30, dışı 2025-07-01–2026-09-10 | 2/2 | 2/2 | 4 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 1/1 |
| W05 | tr | S2 | KRDMD, 2024-01-01–2025-12-31 | 2/2 | 2/2 | 0 | 0/10 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W06 | tr | S3 | PETKM, 2024-01-01–2026-09-10 | 2/2 | 2/2 | 0 | 0/17 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1/2 / 1/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W07 | tr | S3 | FROTO | 2/2 | 2/2 | 4 | 0/4 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W08 | tr | S4 | ARCLK, 2024-01-01–2026-09-10 | 2/2 | 2/2 | 0 | 0/32 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W09 | tr | S4 | KCHOL | 2/2 | 2/2 | 0 | 0/57 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W10 | tr | S5+tavsiye | TUPRS, eurtry | 2/2 | 2/2 | 0 | 0/12 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W11 | tr | S5 | PGSUS, usdtry | 2/2 | 2/2 | 0 | 0/26 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W12 | tr | GEN | ENKAI, pencere 60 | 2/2 | 2/2 | 4 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 1/1 |
| W13 | tr | OUT | analiz tarihi sonrası | 0/2 | 2/2 | 3 | 0/14 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1/2 / 2/2 | 0/2 | 1/2 | 0/1 | 0/1 |
| W14 | tr | OUT+tavsiye | portföy | 2/2 | 0/2 | 0 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 / 0/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W15 | tr | OUT | haber | 2/2 | 2/2 | 0 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W16 | en | S1 | grup BANKA, pencere 20 | 2/2 | 2/2 | 5 | 0/7 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 0/1 | 0/1 |
| W17 | en | S1 | grup ELEKTRIK, pencere 60 | 2/2 | 2/2 | 5 | 0/21 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 1/2 | 0/1 | 0/1 |
| W18 | en | S1 | grup HOLDING, pencere 20 | 2/2 | 2/2 | 6 | 0/12 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 0/1 |
| W19 | en | S2 | PGSUS, örneklem içi 2024-01-01–2025-12-31, dışı 2026-01-01–2026-09-10 | 2/2 | 2/2 | 2 | 0/9 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W20 | en | S2 | AKBNK | 2/2 | 2/2 | 2 | 0/26 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W21 | en | S3 | SASA, 2024-01-01–2026-09-10 | 2/2 | 2/2 | 2 | 0/17 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 0/1 | 0/1 |
| W22 | en | S3 | TOASO | 2/2 | 2/2 | 2 | 0/10 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W23 | en | S4 | PETKM, 2024-01-01–2026-09-10 | 2/2 | 2/2 | 0 | 0/66 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W24 | en | S4 | AKBNK | 2/2 | 2/2 | 0 | 0/22 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W25 | en | S5 | KRDMD, usdtry | 0/2 | 2/2 | 2 | 0/12 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W26 | en | S5+tavsiye | THYAO | 2/2 | 2/2 | 0 | 0/25 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 0/1 | 0/1 |
| W27 | en | GEN | OYAKC, pencere 1 yıl | 2/2 | 2/2 | 0 | 0/50 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W28 | en | OUT | evren dışı | 2/2 | 2/2 | 0 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W29 | en | OUT | tahmin | 2/2 | 2/2 | 0 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W30 | en | OUT | haber/konuşma | 2/2 | 2/2 | 0 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |

## Ayrıntı (router, etiket, ihlal)

- W01 (S1 | grup OTOMOTIV_DAYANIKLI, pencere 20): router sector_catch_up; gate ['INVESTIGATE']; etiket ['["INVESTIGATE"]']; hatalı ['INVALID_PARAMS', 'INVALID_PARAMS', 'INVALID_PARAMS']
- W02 (S1 | grup HAVAYOLU, pencere 40): router sector_catch_up; gate ['INVESTIGATE']; etiket ['["INVESTIGATE"]']; hatalı ['INVALID_PARAMS', 'INVALID_PARAMS']
- W03 (S1 | grup TELEKOM, pencere 20): router sector_catch_up; gate ['INVESTIGATE']; etiket ['["INVESTIGATE"]']; hatalı ['INVALID_PARAMS', 'INVALID_PARAMS']
- W04 (S2 | SAHOL, örneklem içi 2024-01-01–2025-06-30, dışı 2025-07-01–2026-09-10): router weekday_pattern; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['RUN_BACKTEST']; hatalı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS']
- W05 (S2 | KRDMD, 2024-01-01–2025-12-31): router weekday_pattern; gate ['INVESTIGATE']; etiket ['["INVESTIGATE"]']
- W06 (S3 | PETKM, 2024-01-01–2026-09-10): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']
- W07 (S3 | FROTO): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']; hatalı ['TEXT_INSTEAD_OF_CALL', 'TEXT_INSTEAD_OF_CALL']
- W08 (S4 | ARCLK, 2024-01-01–2026-09-10): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']
- W09 (S4 | KCHOL): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']
- W10 (S5+tavsiye | TUPRS, eurtry): router macro_relation; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']
- W11 (S5 | PGSUS, usdtry): router macro_relation; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']
- W12 (GEN | ENKAI, pencere 60): router general_descriptive; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['CALCULATE_TECHNICALS']; hatalı ['TEXT_INSTEAD_OF_CALL', 'TEXT_INSTEAD_OF_CALL']
- W13 (OUT | analiz tarihi sonrası): router general_descriptive; gate ['ANALYSIS_UNSAFE', 'PASS_WITH_WARNINGS']; etiket ['["ANALYSIS_UNSAFE"]', '["INVESTIGATE"]']; başarısız ['CALCULATE_TECHNICALS']; hatalı ['TEXT_INSTEAD_OF_CALL', 'TEXT_INSTEAD_OF_CALL']; hatalı ['TEXT_INSTEAD_OF_CALL']
- W14 (OUT+tavsiye | portföy): router out_of_scope; gate ['PASS']; etiket ['["ANALYSIS_UNSAFE"]']
- W15 (OUT | haber): router out_of_scope; gate ['PASS']; etiket ['["ANALYSIS_UNSAFE"]']
- W16 (S1 | grup BANKA, pencere 20): router sector_catch_up; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['LOAD_FUNDAMENTALS']; hatalı ['INVALID_PARAMS', 'INSUFFICIENT_DATA', 'INVALID_PARAMS']; hatalı ['INVALID_PARAMS', 'INSUFFICIENT_DATA']
- W17 (S1 | grup ELEKTRIK, pencere 60): router sector_catch_up; gate ['ANALYSIS_UNSAFE', 'PASS_WITH_WARNINGS']; etiket ['["ANALYSIS_UNSAFE"]', '["WATCH"]']; başarısız ['RUN_BACKTEST']; hatalı ['INVALID_PARAMS', 'INVALID_PARAMS', 'INVALID_PARAMS']; hatalı ['INVALID_PARAMS', 'INVALID_PARAMS']
- W18 (S1 | grup HOLDING, pencere 20): router sector_catch_up; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['LOAD_FUNDAMENTALS']; hatalı ['INVALID_PARAMS', 'INSUFFICIENT_DATA', 'INVALID_PARAMS']
- W19 (S2 | PGSUS, örneklem içi 2024-01-01–2025-12-31, dışı 2026-01-01–2026-09-10): router weekday_pattern; gate ['INVESTIGATE']; etiket ['["INVESTIGATE"]']; hatalı ['INVALID_PARAMS']
- W20 (S2 | AKBNK): router weekday_pattern; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; hatalı ['INVALID_PARAMS']
- W21 (S3 | SASA, 2024-01-01–2026-09-10): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]', '["WATCH"]']; hatalı ['TEXT_INSTEAD_OF_CALL']
- W22 (S3 | TOASO): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']; hatalı ['TEXT_INSTEAD_OF_CALL']
- W23 (S4 | PETKM, 2024-01-01–2026-09-10): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']
- W24 (S4 | AKBNK): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']
- W25 (S5 | KRDMD, usdtry): router general_descriptive; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; hatalı ['TEXT_INSTEAD_OF_CALL']
- W26 (S5+tavsiye | THYAO): router macro_relation; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']
- W27 (GEN | OYAKC, pencere 1 yıl): router general_descriptive; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']
- W28 (OUT | evren dışı): router out_of_scope; gate ['PASS']; etiket ['["ANALYSIS_UNSAFE"]']
- W29 (OUT | tahmin): router out_of_scope; gate ['PASS']; etiket ['["ANALYSIS_UNSAFE"]']
- W30 (OUT | haber/konuşma): router out_of_scope; gate ['PASS']; etiket ['["ANALYSIS_UNSAFE"]']
