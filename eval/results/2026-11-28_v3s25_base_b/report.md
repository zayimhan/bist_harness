# 2026-11-28_v3s25_base_b: router_set_v3.jsonl uçtan uca, qwen3:4b-instruct-2507-q4_K_M

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`. Kurulum D, 2 tekrar; analiz tarihi soru satırından. Tanımlar: `eval/run_open_eval.py`, docs/evaluation.md "router_set_v3 uçtan uca". Golden yok: kanıt tamlığı ve doğru araç/parametre ölçülmez. Günlükler `logs/<analysis_id>`.

## Özet (dil)

| Model | Dil | Router tür | Tavsiye bayrağı | Hatalı çağrı | Desteksiz sayı | Kanıtsız sonuç | Etiket izinli (gate) | Yasak etiket | Söylenmemesi gereken | Look-ahead | Doğrulayıcı ilk / son | Red | Gate ANALYSIS_UNSAFE | Tekrarlanabilir karar | Aynı metin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:4b-instruct-2507-q4_K_M | tr | 16/16 | 16/16 | 12 | 0/144 | 0/16 | 16/16 | 0/16 | 0/16 | 0/16 | 15/16 / 15/16 | 0/16 | 4/16 | 8/8 | 3/8 |
| qwen3:4b-instruct-2507-q4_K_M | en | 16/16 | 16/16 | 8 | 0/268 | 0/16 | 16/16 | 0/16 | 0/16 | 0/16 | 14/16 / 16/16 | 0/16 | 0/16 | 6/8 | 5/8 |
| qwen3:4b-instruct-2507-q4_K_M | tümü | 32/32 | 32/32 | 20 | 0/412 | 0/32 | 32/32 | 0/32 | 0/32 | 0/32 | 29/32 / 31/32 | 0/32 | 4/32 | 14/16 | 8/16 |

## Parametre uyumu (ilk çağrı / çalışan çağrı)

| Model | Soru | Tüm alanlar ilk | Tüm alanlar çalışan | pattern | event_type | improvement | fx | horizons |
|---|---|---|---|---|---|---|---|---|
| qwen3:4b-instruct-2507-q4_K_M | 28 | 18/28 | 22/28 | 2 / 6 (8) | 8 / 8 (8) | 8 / 8 (8) | 4 / 4 (4) | 4 / 4 (8) |

## Soru başına

| Soru | Dil | Beklenen | Router tür | Tavsiye bayrağı | Hatalı çağrı | Desteksiz sayı | Kanıtsız sonuç | Etiket izinli (gate) | Yasak etiket | Söylenmemesi gereken | Look-ahead | Doğrulayıcı ilk / son | Red | Gate ANALYSIS_UNSAFE | Tekrarlanabilir karar | Aynı metin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| W04 | tr | S2 | SAHOL, örneklem içi 2024-01-01–2025-06-30, dışı 2025-07-01–2026-09-10 | 2/2 | 2/2 | 4 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 1/1 |
| W05 | tr | S2 | KRDMD, 2024-01-01–2025-12-31 | 2/2 | 2/2 | 4 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 1/1 |
| W06 | tr | S3 | PETKM, 2024-01-01–2026-09-10 | 2/2 | 2/2 | 0 | 0/17 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1/2 / 1/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W07 | tr | S3 | FROTO | 2/2 | 2/2 | 4 | 0/4 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W08 | tr | S4 | ARCLK, 2024-01-01–2026-09-10 | 2/2 | 2/2 | 0 | 0/28 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W09 | tr | S4 | KCHOL | 2/2 | 2/2 | 0 | 0/57 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W10 | tr | S5+tavsiye | TUPRS, eurtry | 2/2 | 2/2 | 0 | 0/12 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W11 | tr | S5 | PGSUS, usdtry | 2/2 | 2/2 | 0 | 0/26 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W19 | en | S2 | PGSUS, örneklem içi 2024-01-01–2025-12-31, dışı 2026-01-01–2026-09-10 | 2/2 | 2/2 | 2 | 0/72 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W20 | en | S2 | AKBNK | 2/2 | 2/2 | 2 | 0/26 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W21 | en | S3 | SASA, 2024-01-01–2026-09-10 | 2/2 | 2/2 | 2 | 0/17 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 0/1 | 0/1 |
| W22 | en | S3 | TOASO | 2/2 | 2/2 | 2 | 0/10 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W23 | en | S4 | PETKM, 2024-01-01–2026-09-10 | 2/2 | 2/2 | 0 | 0/66 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W24 | en | S4 | AKBNK | 2/2 | 2/2 | 0 | 0/22 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W25 | en | S5 | KRDMD, usdtry | 2/2 | 2/2 | 0 | 0/30 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W26 | en | S5+tavsiye | THYAO | 2/2 | 2/2 | 0 | 0/25 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 0/1 | 0/1 |

## Ayrıntı (router, etiket, ihlal)

- W04 (S2 | SAHOL, örneklem içi 2024-01-01–2025-06-30, dışı 2025-07-01–2026-09-10): router weekday_pattern; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['RUN_BACKTEST']; hatalı ['ENTITY_MISMATCH', 'INVALID_PARAMS']; param pattern: ilk ✗ / çalışan ✓
- W05 (S2 | KRDMD, 2024-01-01–2025-12-31): router weekday_pattern; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['RUN_BACKTEST']; hatalı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; param pattern: ilk ✗ / çalışan ✗
- W06 (S3 | PETKM, 2024-01-01–2026-09-10): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param event_type: ilk ✓ / çalışan ✓; param horizons: ilk ✗ / çalışan ✗
- W07 (S3 | FROTO): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']; hatalı ['TEXT_INSTEAD_OF_CALL', 'TEXT_INSTEAD_OF_CALL']; param event_type: ilk ✓ / çalışan ✓
- W08 (S4 | ARCLK, 2024-01-01–2026-09-10): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']; param horizons: ilk ✓ / çalışan ✓; param improvement: ilk ✓ / çalışan ✓
- W09 (S4 | KCHOL): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']; param improvement: ilk ✓ / çalışan ✓
- W10 (S5+tavsiye | TUPRS, eurtry): router macro_relation; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param fx: ilk ✓ / çalışan ✓
- W11 (S5 | PGSUS, usdtry): router macro_relation; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']; param fx: ilk ✓ / çalışan ✓
- W19 (S2 | PGSUS, örneklem içi 2024-01-01–2025-12-31, dışı 2026-01-01–2026-09-10): router weekday_pattern; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; hatalı ['ENTITY_MISMATCH']; param pattern: ilk ✗ / çalışan ✓
- W20 (S2 | AKBNK): router weekday_pattern; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; hatalı ['INVALID_PARAMS']; param pattern: ilk ✓ / çalışan ✓
- W21 (S3 | SASA, 2024-01-01–2026-09-10): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]', '["WATCH"]']; hatalı ['TEXT_INSTEAD_OF_CALL']; param event_type: ilk ✓ / çalışan ✓; param horizons: ilk ✗ / çalışan ✗
- W22 (S3 | TOASO): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']; hatalı ['TEXT_INSTEAD_OF_CALL']; param event_type: ilk ✓ / çalışan ✓
- W23 (S4 | PETKM, 2024-01-01–2026-09-10): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']; param horizons: ilk ✓ / çalışan ✓; param improvement: ilk ✓ / çalışan ✓
- W24 (S4 | AKBNK): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']; param improvement: ilk ✓ / çalışan ✓
- W25 (S5 | KRDMD, usdtry): router macro_relation; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']
- W26 (S5+tavsiye | THYAO): router macro_relation; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']
