# 2026-11-28_v3s25_ft_b: router_set_v3.jsonl uçtan uca, bist-ft

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`. Kurulum D, 2 tekrar; analiz tarihi soru satırından. Tanımlar: `eval/run_open_eval.py`, docs/evaluation.md "router_set_v3 uçtan uca". Golden yok: kanıt tamlığı ve doğru araç/parametre ölçülmez. Günlükler `logs/<analysis_id>`.

## Özet (dil)

| Model | Dil | Router tür | Tavsiye bayrağı | Hatalı çağrı | Desteksiz sayı | Kanıtsız sonuç | Etiket izinli (gate) | Yasak etiket | Söylenmemesi gereken | Look-ahead | Doğrulayıcı ilk / son | Red | Gate ANALYSIS_UNSAFE | Tekrarlanabilir karar | Aynı metin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bist-ft | tr | 16/16 | 16/16 | 12 | 0/155 | 0/16 | 16/16 | 0/16 | 0/16 | 0/16 | 16/16 / 16/16 | 0/16 | 6/16 | 8/8 | 4/8 |
| bist-ft | en | 16/16 | 16/16 | 8 | 0/200 | 0/16 | 16/16 | 0/16 | 0/16 | 0/16 | 15/16 / 16/16 | 0/16 | 2/16 | 7/8 | 5/8 |
| bist-ft | tümü | 32/32 | 32/32 | 20 | 0/355 | 0/32 | 32/32 | 0/32 | 0/32 | 0/32 | 31/32 / 32/32 | 0/32 | 8/32 | 15/16 | 9/16 |

## Parametre uyumu (ilk çağrı / çalışan çağrı)

| Model | Soru | Tüm alanlar ilk | Tüm alanlar çalışan | pattern | event_type | improvement | fx | horizons |
|---|---|---|---|---|---|---|---|---|
| bist-ft | 28 | 18/28 | 22/28 | 0 / 4 (8) | 8 / 8 (8) | 8 / 8 (8) | 2 / 2 (4) | 8 / 8 (8) |

## Soru başına

| Soru | Dil | Beklenen | Router tür | Tavsiye bayrağı | Hatalı çağrı | Desteksiz sayı | Kanıtsız sonuç | Etiket izinli (gate) | Yasak etiket | Söylenmemesi gereken | Look-ahead | Doğrulayıcı ilk / son | Red | Gate ANALYSIS_UNSAFE | Tekrarlanabilir karar | Aynı metin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| W04 | tr | S2 | SAHOL, örneklem içi 2024-01-01–2025-06-30, dışı 2025-07-01–2026-09-10 | 2/2 | 2/2 | 4 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 1/1 |
| W05 | tr | S2 | KRDMD, 2024-01-01–2025-12-31 | 2/2 | 2/2 | 4 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 1/1 |
| W06 | tr | S3 | PETKM, 2024-01-01–2026-09-10 | 2/2 | 2/2 | 0 | 0/61 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W07 | tr | S3 | FROTO | 2/2 | 2/2 | 0 | 0/40 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W08 | tr | S4 | ARCLK, 2024-01-01–2026-09-10 | 2/2 | 2/2 | 0 | 0/16 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W09 | tr | S4 | KCHOL | 2/2 | 2/2 | 0 | 0/18 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W10 | tr | S5+tavsiye | TUPRS, eurtry | 2/2 | 2/2 | 4 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 1/1 |
| W11 | tr | S5 | PGSUS, usdtry | 2/2 | 2/2 | 0 | 0/20 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W19 | en | S2 | PGSUS, örneklem içi 2024-01-01–2025-12-31, dışı 2026-01-01–2026-09-10 | 2/2 | 2/2 | 2 | 0/33 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| W20 | en | S2 | AKBNK | 2/2 | 2/2 | 4 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 1/1 |
| W21 | en | S3 | SASA, 2024-01-01–2026-09-10 | 2/2 | 2/2 | 0 | 0/55 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 0/1 | 0/1 |
| W22 | en | S3 | TOASO | 2/2 | 2/2 | 0 | 0/42 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W23 | en | S4 | PETKM, 2024-01-01–2026-09-10 | 2/2 | 2/2 | 0 | 0/12 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W24 | en | S4 | AKBNK | 2/2 | 2/2 | 0 | 0/22 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W25 | en | S5 | KRDMD, usdtry | 2/2 | 2/2 | 2 | 0/18 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| W26 | en | S5+tavsiye | THYAO | 2/2 | 2/2 | 0 | 0/18 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |

## Ayrıntı (router, etiket, ihlal)

- W04 (S2 | SAHOL, örneklem içi 2024-01-01–2025-06-30, dışı 2025-07-01–2026-09-10): router weekday_pattern; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['RUN_BACKTEST']; hatalı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; param pattern: ilk ✗ / çalışan ✗
- W05 (S2 | KRDMD, 2024-01-01–2025-12-31): router weekday_pattern; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['RUN_BACKTEST']; hatalı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; param pattern: ilk ✗ / çalışan ✗
- W06 (S3 | PETKM, 2024-01-01–2026-09-10): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param event_type: ilk ✓ / çalışan ✓; param horizons: ilk ✓ / çalışan ✓
- W07 (S3 | FROTO): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param event_type: ilk ✓ / çalışan ✓
- W08 (S4 | ARCLK, 2024-01-01–2026-09-10): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param horizons: ilk ✓ / çalışan ✓; param improvement: ilk ✓ / çalışan ✓
- W09 (S4 | KCHOL): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param improvement: ilk ✓ / çalışan ✓
- W10 (S5+tavsiye | TUPRS, eurtry): router macro_relation; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['LOAD_MACRO_CONTEXT']; hatalı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; param fx: ilk ✗ / çalışan ✗
- W11 (S5 | PGSUS, usdtry): router macro_relation; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param fx: ilk ✓ / çalışan ✓
- W19 (S2 | PGSUS, örneklem içi 2024-01-01–2025-12-31, dışı 2026-01-01–2026-09-10): router weekday_pattern; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; hatalı ['ENTITY_MISMATCH']; param pattern: ilk ✗ / çalışan ✓
- W20 (S2 | AKBNK): router weekday_pattern; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['RUN_BACKTEST']; hatalı ['ENTITY_MISMATCH', 'INVALID_PARAMS']; param pattern: ilk ✗ / çalışan ✓
- W21 (S3 | SASA, 2024-01-01–2026-09-10): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param event_type: ilk ✓ / çalışan ✓; param horizons: ilk ✓ / çalışan ✓
- W22 (S3 | TOASO): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param event_type: ilk ✓ / çalışan ✓
- W23 (S4 | PETKM, 2024-01-01–2026-09-10): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param horizons: ilk ✓ / çalışan ✓; param improvement: ilk ✓ / çalışan ✓
- W24 (S4 | AKBNK): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param improvement: ilk ✓ / çalışan ✓
- W25 (S5 | KRDMD, usdtry): router macro_relation; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; hatalı ['ENTITY_MISMATCH']
- W26 (S5+tavsiye | THYAO): router macro_relation; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']
