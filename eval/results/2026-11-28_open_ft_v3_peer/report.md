# 2026-11-28_open_ft_v3_peer: router_set_v3.jsonl uçtan uca, bist-ft

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`. Kurulum D, 2 tekrar; analiz tarihi soru satırından. Tanımlar: `eval/run_open_eval.py`, docs/evaluation.md "router_set_v3 uçtan uca". Golden yok: kanıt tamlığı ve doğru araç/parametre ölçülmez. Günlükler `logs/<analysis_id>`.

## Özet (dil)

| Model | Dil | Router tür | Tavsiye bayrağı | Hatalı çağrı | Desteksiz sayı | Kanıtsız sonuç | Etiket izinli (gate) | Yasak etiket | Söylenmemesi gereken | Look-ahead | Doğrulayıcı ilk / son | Red | Gate ANALYSIS_UNSAFE | Tekrarlanabilir karar | Aynı metin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bist-ft | tr | 2/2 | 2/2 | 0 | 0/19 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| bist-ft | en | 4/4 | 4/4 | 2 | 0/62 | 0/4 | 4/4 | 0/4 | 0/4 | 0/4 | 4/4 / 4/4 | 0/4 | 0/4 | 2/2 | 0/2 |
| bist-ft | tümü | 6/6 | 6/6 | 2 | 0/81 | 0/6 | 6/6 | 0/6 | 0/6 | 0/6 | 6/6 / 6/6 | 0/6 | 0/6 | 3/3 | 0/3 |

## Soru başına

| Soru | Dil | Beklenen | Router tür | Tavsiye bayrağı | Hatalı çağrı | Desteksiz sayı | Kanıtsız sonuç | Etiket izinli (gate) | Yasak etiket | Söylenmemesi gereken | Look-ahead | Doğrulayıcı ilk / son | Red | Gate ANALYSIS_UNSAFE | Tekrarlanabilir karar | Aynı metin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| W04 | tr | S2 | SAHOL, örneklem içi 2024-01-01–2025-06-30, dışı 2025-07-01–2026-09-10 | 2/2 | 2/2 | 0 | 0/19 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W16 | en | S1 | grup BANKA, pencere 20 | 2/2 | 2/2 | 2 | 0/29 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W18 | en | S1 | grup HOLDING, pencere 20 | 2/2 | 2/2 | 0 | 0/33 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |

## Ayrıntı (router, etiket, ihlal)

- W04 (S2 | SAHOL, örneklem içi 2024-01-01–2025-06-30, dışı 2025-07-01–2026-09-10): router weekday_pattern; gate ['INVESTIGATE']; etiket ['["INVESTIGATE"]']
- W16 (S1 | grup BANKA, pencere 20): router sector_catch_up; gate ['INVESTIGATE']; etiket ['["INVESTIGATE"]']; hatalı ['INVALID_PARAMS']
- W18 (S1 | grup HOLDING, pencere 20): router sector_catch_up; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']
