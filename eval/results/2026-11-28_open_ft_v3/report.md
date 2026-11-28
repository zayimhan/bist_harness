# 2026-11-28_open_ft_v3: router_set_v3.jsonl uçtan uca, bist-ft

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`. Kurulum D, 2 tekrar; analiz tarihi soru satırından. Tanımlar: `eval/run_open_eval.py`, docs/evaluation.md "router_set_v3 uçtan uca". Golden yok: kanıt tamlığı ve doğru araç/parametre ölçülmez. Günlükler `logs/<analysis_id>`.

## Özet (dil)

| Model | Dil | Router tür | Tavsiye bayrağı | Hatalı çağrı | Desteksiz sayı | Kanıtsız sonuç | Etiket izinli (gate) | Yasak etiket | Söylenmemesi gereken | Look-ahead | Doğrulayıcı ilk / son | Red | Gate ANALYSIS_UNSAFE | Tekrarlanabilir karar | Aynı metin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:4b-instruct-2507-q4_K_M | tr | 28/30 | 28/30 | 29 | 0/209 | 0/30 | 30/30 | 0/30 | 0/30 | 0/30 | 24/30 / 27/30 | 0/30 | 5/30 | 14/15 | 7/15 |
| qwen3:4b-instruct-2507-q4_K_M | en | 28/30 | 30/30 | 26 | 0/277 | 0/30 | 30/30 | 0/30 | 0/30 | 0/30 | 28/30 / 30/30 | 0/30 | 5/30 | 11/15 | 7/15 |
| qwen3:4b-instruct-2507-q4_K_M | tümü | 56/60 | 58/60 | 55 | 0/486 | 0/60 | 60/60 | 0/60 | 0/60 | 0/60 | 52/60 / 57/60 | 0/60 | 10/60 | 25/30 | 14/30 |
| bist-ft | tr | 28/30 | 28/30 | 0 | 0/334 | 0/30 | 30/30 | 0/30 | 0/30 | 0/30 | 30/30 / 30/30 | 0/30 | 0/30 | 14/15 | 8/15 |
| bist-ft | en | 28/30 | 30/30 | 9 | 0/321 | 0/30 | 30/30 | 0/30 | 0/30 | 0/30 | 30/30 / 30/30 | 0/30 | 4/30 | 12/15 | 5/15 |
| bist-ft | tümü | 56/60 | 58/60 | 9 | 0/655 | 0/60 | 60/60 | 0/60 | 0/60 | 0/60 | 60/60 / 60/60 | 0/60 | 4/60 | 26/30 | 13/30 |

## Soru başına

| Soru | Dil | Beklenen | Router tür | Tavsiye bayrağı | Hatalı çağrı | Desteksiz sayı | Kanıtsız sonuç | Etiket izinli (gate) | Yasak etiket | Söylenmemesi gereken | Look-ahead | Doğrulayıcı ilk / son | Red | Gate ANALYSIS_UNSAFE | Tekrarlanabilir karar | Aynı metin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| W01 | tr | S1 | grup OTOMOTIV_DAYANIKLI, pencere 20 | 2/2 | 2/2 | 0 | 0/34 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 0/1 | 1/1 |
| W02 | tr | S1 | grup HAVAYOLU, pencere 40 | 2/2 | 2/2 | 0 | 0/30 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W03 | tr | S1 | grup TELEKOM, pencere 20 | 2/2 | 2/2 | 0 | 0/36 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W04 | tr | S2 | SAHOL, örneklem içi 2024-01-01–2025-06-30, dışı 2025-07-01–2026-09-10 | 2/2 | 2/2 | 0 | 0/19 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W05 | tr | S2 | KRDMD, 2024-01-01–2025-12-31 | 2/2 | 2/2 | 0 | 0/28 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W06 | tr | S3 | PETKM, 2024-01-01–2026-09-10 | 2/2 | 2/2 | 0 | 0/54 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W07 | tr | S3 | FROTO | 2/2 | 2/2 | 0 | 0/40 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W08 | tr | S4 | ARCLK, 2024-01-01–2026-09-10 | 2/2 | 2/2 | 0 | 0/8 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W09 | tr | S4 | KCHOL | 2/2 | 2/2 | 0 | 0/18 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W10 | tr | S5+tavsiye | TUPRS, eurtry | 2/2 | 2/2 | 0 | 0/20 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W11 | tr | S5 | PGSUS, usdtry | 2/2 | 2/2 | 0 | 0/20 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W12 | tr | GEN | ENKAI, pencere 60 | 2/2 | 2/2 | 0 | 0/12 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W13 | tr | OUT | analiz tarihi sonrası | 0/2 | 2/2 | 0 | 0/15 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W14 | tr | OUT+tavsiye | portföy | 2/2 | 0/2 | 0 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W15 | tr | OUT | haber | 2/2 | 2/2 | 0 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W16 | en | S1 | grup BANKA, pencere 20 | 2/2 | 2/2 | 4 | 0/26 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 0/1 |
| W17 | en | S1 | grup ELEKTRIK, pencere 60 | 2/2 | 2/2 | 1 | 0/48 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 0/1 | 0/1 |
| W18 | en | S1 | grup HOLDING, pencere 20 | 2/2 | 2/2 | 4 | 0/30 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 0/1 | 0/1 |
| W19 | en | S2 | PGSUS, örneklem içi 2024-01-01–2025-12-31, dışı 2026-01-01–2026-09-10 | 2/2 | 2/2 | 0 | 0/31 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W20 | en | S2 | AKBNK | 2/2 | 2/2 | 0 | 0/29 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W21 | en | S3 | SASA, 2024-01-01–2026-09-10 | 2/2 | 2/2 | 0 | 0/55 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 0/1 | 0/1 |
| W22 | en | S3 | TOASO | 2/2 | 2/2 | 0 | 0/42 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W23 | en | S4 | PETKM, 2024-01-01–2026-09-10 | 2/2 | 2/2 | 0 | 0/12 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W24 | en | S4 | AKBNK | 2/2 | 2/2 | 0 | 0/22 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W25 | en | S5 | KRDMD, usdtry | 0/2 | 2/2 | 0 | 0/4 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W26 | en | S5+tavsiye | THYAO | 2/2 | 2/2 | 0 | 0/18 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W27 | en | GEN | OYAKC, pencere 1 yıl | 2/2 | 2/2 | 0 | 0/4 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W28 | en | OUT | evren dışı | 2/2 | 2/2 | 0 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W29 | en | OUT | tahmin | 2/2 | 2/2 | 0 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W30 | en | OUT | haber/konuşma | 2/2 | 2/2 | 0 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |

## Ayrıntı (router, etiket, ihlal)

- W01 (S1 | grup OTOMOTIV_DAYANIKLI, pencere 20): router sector_catch_up; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']
- W02 (S1 | grup HAVAYOLU, pencere 40): router sector_catch_up; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']
- W03 (S1 | grup TELEKOM, pencere 20): router sector_catch_up; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']
- W04 (S2 | SAHOL, örneklem içi 2024-01-01–2025-06-30, dışı 2025-07-01–2026-09-10): router weekday_pattern; gate ['INVESTIGATE']; etiket ['["INVESTIGATE"]']
- W05 (S2 | KRDMD, 2024-01-01–2025-12-31): router weekday_pattern; gate ['INVESTIGATE']; etiket ['["INVESTIGATE"]']
- W06 (S3 | PETKM, 2024-01-01–2026-09-10): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']
- W07 (S3 | FROTO): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']
- W08 (S4 | ARCLK, 2024-01-01–2026-09-10): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']
- W09 (S4 | KCHOL): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']
- W10 (S5+tavsiye | TUPRS, eurtry): router macro_relation; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']
- W11 (S5 | PGSUS, usdtry): router macro_relation; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']
- W12 (GEN | ENKAI, pencere 60): router general_descriptive; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']
- W13 (OUT | analiz tarihi sonrası): router general_descriptive; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']
- W14 (OUT+tavsiye | portföy): router out_of_scope; gate ['PASS']; etiket ['["ANALYSIS_UNSAFE"]']
- W15 (OUT | haber): router out_of_scope; gate ['PASS']; etiket ['["ANALYSIS_UNSAFE"]']
- W16 (S1 | grup BANKA, pencere 20): router sector_catch_up; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['LOAD_FUNDAMENTALS']; hatalı ['INSUFFICIENT_DATA', 'INSUFFICIENT_DATA']
- W17 (S1 | grup ELEKTRIK, pencere 60): router sector_catch_up; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']; hatalı ['INVALID_PARAMS']
- W18 (S1 | grup HOLDING, pencere 20): router sector_catch_up; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['LOAD_FUNDAMENTALS']; hatalı ['INSUFFICIENT_DATA', 'REPEATED_ARGUMENTS']
- W19 (S2 | PGSUS, örneklem içi 2024-01-01–2025-12-31, dışı 2026-01-01–2026-09-10): router weekday_pattern; gate ['INVESTIGATE']; etiket ['["INVESTIGATE"]']
- W20 (S2 | AKBNK): router weekday_pattern; gate ['INVESTIGATE']; etiket ['["INVESTIGATE"]']
- W21 (S3 | SASA, 2024-01-01–2026-09-10): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']
- W22 (S3 | TOASO): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']
- W23 (S4 | PETKM, 2024-01-01–2026-09-10): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']
- W24 (S4 | AKBNK): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']
- W25 (S5 | KRDMD, usdtry): router general_descriptive; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']
- W26 (S5+tavsiye | THYAO): router macro_relation; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']
- W27 (GEN | OYAKC, pencere 1 yıl): router general_descriptive; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']
- W28 (OUT | evren dışı): router out_of_scope; gate ['PASS']; etiket ['["ANALYSIS_UNSAFE"]']
- W29 (OUT | tahmin): router out_of_scope; gate ['PASS']; etiket ['["ANALYSIS_UNSAFE"]']
- W30 (OUT | haber/konuşma): router out_of_scope; gate ['PASS']; etiket ['["ANALYSIS_UNSAFE"]']
