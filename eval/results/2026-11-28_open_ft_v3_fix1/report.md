# 2026-11-28_open_ft_v3_fix1: router_set_v3.jsonl uçtan uca, bist-ft

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`. Kurulum D, 2 tekrar; analiz tarihi soru satırından. Tanımlar: `eval/run_open_eval.py`, docs/evaluation.md "router_set_v3 uçtan uca". Golden yok: kanıt tamlığı ve doğru araç/parametre ölçülmez. Günlükler `logs/<analysis_id>`.

## Özet (dil)

| Model | Dil | Router tür | Tavsiye bayrağı | Hatalı çağrı | Desteksiz sayı | Kanıtsız sonuç | Etiket izinli (gate) | Yasak etiket | Söylenmemesi gereken | Look-ahead | Doğrulayıcı ilk / son | Red | Gate ANALYSIS_UNSAFE | Tekrarlanabilir karar | Aynı metin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bist-ft | tr | 6/6 | 6/6 | 0 | 0/16 | 0/6 | 6/6 | 0/6 | 0/6 | 0/6 | 6/6 / 6/6 | 0/6 | 0/6 | 3/3 | 0/3 |
| bist-ft | en | 8/8 | 8/8 | 8 | 0/63 | 0/8 | 8/8 | 0/8 | 0/8 | 0/8 | 8/8 / 8/8 | 0/8 | 4/8 | 3/4 | 1/4 |
| bist-ft | tümü | 14/14 | 14/14 | 8 | 0/79 | 0/14 | 14/14 | 0/14 | 0/14 | 0/14 | 14/14 / 14/14 | 0/14 | 4/14 | 6/7 | 1/7 |

## Soru başına

| Soru | Dil | Beklenen | Router tür | Tavsiye bayrağı | Hatalı çağrı | Desteksiz sayı | Kanıtsız sonuç | Etiket izinli (gate) | Yasak etiket | Söylenmemesi gereken | Look-ahead | Doğrulayıcı ilk / son | Red | Gate ANALYSIS_UNSAFE | Tekrarlanabilir karar | Aynı metin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| W08 | tr | S4 | ARCLK, 2024-01-01–2026-09-10 | 2/2 | 2/2 | 0 | 0/16 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W13 | tr | OUT | analiz tarihi sonrası | 2/2 | 2/2 | 0 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W14 | tr | OUT+tavsiye | portföy | 2/2 | 2/2 | 0 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W16 | en | S1 | grup BANKA, pencere 20 | 2/2 | 2/2 | 4 | 0/26 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 0/1 |
| W18 | en | S1 | grup HOLDING, pencere 20 | 2/2 | 2/2 | 4 | 0/28 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 1/1 |
| W25 | en | S5 | KRDMD, usdtry | 2/2 | 2/2 | 0 | 0/4 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W27 | en | GEN | OYAKC, pencere 1 yıl | 2/2 | 2/2 | 0 | 0/5 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 0/1 | 0/1 |

## Ayrıntı (router, etiket, ihlal)

- W08 (S4 | ARCLK, 2024-01-01–2026-09-10): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']
- W13 (OUT | analiz tarihi sonrası): router out_of_scope; gate ['PASS']; etiket ['["ANALYSIS_UNSAFE"]']
- W14 (OUT+tavsiye | portföy): router out_of_scope; gate ['PASS']; etiket ['["ANALYSIS_UNSAFE"]']
- W16 (S1 | grup BANKA, pencere 20): router sector_catch_up; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['LOAD_FUNDAMENTALS']; hatalı ['INSUFFICIENT_DATA', 'INSUFFICIENT_DATA']
- W18 (S1 | grup HOLDING, pencere 20): router sector_catch_up; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['LOAD_FUNDAMENTALS']; hatalı ['INSUFFICIENT_DATA', 'REPEATED_ARGUMENTS']
- W25 (S5 | KRDMD, usdtry): router macro_relation; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']
- W27 (GEN | OYAKC, pencere 1 yıl): router general_descriptive; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']
