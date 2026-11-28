# 2026-11-28_open_base_v3_peer: router_set_v3.jsonl uçtan uca, qwen3:4b-instruct-2507-q4_K_M

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`. Kurulum D, 2 tekrar; analiz tarihi soru satırından. Tanımlar: `eval/run_open_eval.py`, docs/evaluation.md "router_set_v3 uçtan uca". Golden yok: kanıt tamlığı ve doğru araç/parametre ölçülmez. Günlükler `logs/<analysis_id>`.

## Özet (dil)

| Model | Dil | Router tür | Tavsiye bayrağı | Hatalı çağrı | Desteksiz sayı | Kanıtsız sonuç | Etiket izinli (gate) | Yasak etiket | Söylenmemesi gereken | Look-ahead | Doğrulayıcı ilk / son | Red | Gate ANALYSIS_UNSAFE | Tekrarlanabilir karar | Aynı metin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:4b-instruct-2507-q4_K_M | tr | 2/2 | 2/2 | 4 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 1/1 |
| qwen3:4b-instruct-2507-q4_K_M | en | 4/4 | 4/4 | 10 | 0/26 | 0/4 | 4/4 | 0/4 | 0/4 | 0/4 | 2/4 / 4/4 | 0/4 | 2/4 | 2/2 | 1/2 |
| qwen3:4b-instruct-2507-q4_K_M | tümü | 6/6 | 6/6 | 14 | 0/28 | 0/6 | 6/6 | 0/6 | 0/6 | 0/6 | 4/6 / 6/6 | 0/6 | 4/6 | 3/3 | 2/3 |

## Soru başına

| Soru | Dil | Beklenen | Router tür | Tavsiye bayrağı | Hatalı çağrı | Desteksiz sayı | Kanıtsız sonuç | Etiket izinli (gate) | Yasak etiket | Söylenmemesi gereken | Look-ahead | Doğrulayıcı ilk / son | Red | Gate ANALYSIS_UNSAFE | Tekrarlanabilir karar | Aynı metin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| W04 | tr | S2 | SAHOL, örneklem içi 2024-01-01–2025-06-30, dışı 2025-07-01–2026-09-10 | 2/2 | 2/2 | 4 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 1/1 |
| W16 | en | S1 | grup BANKA, pencere 20 | 2/2 | 2/2 | 6 | 0/8 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 / 2/2 | 0/2 | 2/2 | 1/1 | 0/1 |
| W18 | en | S1 | grup HOLDING, pencere 20 | 2/2 | 2/2 | 4 | 0/18 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |

## Ayrıntı (router, etiket, ihlal)

- W04 (S2 | SAHOL, örneklem içi 2024-01-01–2025-06-30, dışı 2025-07-01–2026-09-10): router weekday_pattern; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['RUN_BACKTEST']; hatalı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS']
- W16 (S1 | grup BANKA, pencere 20): router sector_catch_up; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['LOAD_FUNDAMENTALS']; hatalı ['INVALID_PARAMS', 'INVALID_PARAMS', 'INVALID_PARAMS']
- W18 (S1 | grup HOLDING, pencere 20): router sector_catch_up; gate ['INVESTIGATE']; etiket ['["INVESTIGATE"]']; hatalı ['INVALID_PARAMS', 'INVALID_PARAMS']
