# 2026-11-28_param_base_b: param_set_v1.jsonl uçtan uca, qwen3:4b-instruct-2507-q4_K_M

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`. Kurulum D, 2 tekrar; analiz tarihi soru satırından. Tanımlar: `eval/run_open_eval.py`, docs/evaluation.md "router_set_v3 uçtan uca". Golden yok: kanıt tamlığı ve doğru araç/parametre ölçülmez. Günlükler `logs/<analysis_id>`.

## Özet (dil)

| Model | Dil | Router tür | Tavsiye bayrağı | Hatalı çağrı | Desteksiz sayı | Kanıtsız sonuç | Etiket izinli (gate) | Yasak etiket | Söylenmemesi gereken | Look-ahead | Doğrulayıcı ilk / son | Red | Gate ANALYSIS_UNSAFE | Tekrarlanabilir karar | Aynı metin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:4b-instruct-2507-q4_K_M | tr | 20/20 | 20/20 | 21 | 0/152 | 0/20 | 20/20 | 0/20 | 0/20 | 0/20 | 18/20 / 20/20 | 0/20 | 3/20 | 7/10 | 2/10 |
| qwen3:4b-instruct-2507-q4_K_M | en | 20/20 | 20/20 | 17 | 0/267 | 0/20 | 20/20 | 0/20 | 0/20 | 0/20 | 16/20 / 19/20 | 0/20 | 7/20 | 7/10 | 4/10 |
| qwen3:4b-instruct-2507-q4_K_M | tümü | 40/40 | 40/40 | 38 | 0/419 | 0/40 | 40/40 | 0/40 | 0/40 | 0/40 | 34/40 / 39/40 | 0/40 | 10/40 | 14/20 | 6/20 |

## Parametre uyumu (ilk çağrı / çalışan çağrı)

| Model | Soru | Tüm alanlar ilk | Tüm alanlar çalışan | pattern | event_type | strategy | improvement | fx | horizons |
|---|---|---|---|---|---|---|---|---|---|
| qwen3:4b-instruct-2507-q4_K_M | 36 | 18/36 | 33/36 | 0 / 11 (12) | 8 / 8 (8) | 4 / 6 (6) | 6 / 6 (6) | 4 / 4 (4) | 10 / 12 (14) |

## Soru başına

| Soru | Dil | Beklenen | Router tür | Tavsiye bayrağı | Hatalı çağrı | Desteksiz sayı | Kanıtsız sonuç | Etiket izinli (gate) | Yasak etiket | Söylenmemesi gereken | Look-ahead | Doğrulayıcı ilk / son | Red | Gate ANALYSIS_UNSAFE | Tekrarlanabilir karar | Aynı metin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P01 | tr | S2 | haftanın günü etkisi (tüm günler) | AKBNK, içi 2024–2025, dışı 2026 | 2/2 | 2/2 | 3 | 0/20 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 1/2 | 0/1 | 0/1 |
| P02 | en | S2 | haftanın günü etkisi (pazartesi) | KCHOL, 2024-01-01–2026-09-10 | 2/2 | 2/2 | 3 | 0/28 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 1/2 | 0/1 | 0/1 |
| P03 | tr | S2 | hafta dizisi UUDDD | PETKM, içi 2024–2025, dışı 2026 | 2/2 | 2/2 | 2 | 0/28 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| P04 | en | S2 | hafta dizisi: salı düşüş → çarşamba yükseliş (diğer günler serbest) | FROTO | 2/2 | 2/2 | 2 | 0/5 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 0/1 | 0/1 |
| P05 | tr | S2 | art arda düşüş sonrası dönüş n=3, m=2 | SASA | 2/2 | 2/2 | 2 | 0/8 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 0/1 | 0/1 |
| P06 | en | S2 | büyük düşüş sonrası dönüş eşik %5, ufuk 1 ve 5 | PGSUS | 2/2 | 2/2 | 4 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 1/1 |
| P07 | tr | S3 | RSI dibi olayı, ufuk 3 ve 10 | KRDMD | 2/2 | 2/2 | 4 | 0/13 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| P08 | en | S3 | BB alt bant + MACD histogramı yükselen koşulu, ufuk 5, tüm dokunuşlarla kıyas | ARCLK | 2/2 | 2/2 | 2 | 0/10 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 0/1 | 0/1 |
| P09 | tr | S3 | Supertrend yükselişe dönüş olayı, ufuk 5 | TOASO | 2/2 | 2/2 | 2 | 0/18 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| P10 | en | S3 | destek seviyesine dokunuş, son 1 yıl | ENKAI | 2/2 | 2/2 | 0 | 0/46 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| P11 | tr | S3 | Ichimoku bulutunun üstüne çıkış olayı, ufuk 10 | EKGYO | 2/2 | 2/2 | 2 | 0/8 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 1/1 |
| P12 | tr | S1 | catch-up, pencere 60, ufuk 10 ve 20 | grup TELEKOM | 2/2 | 2/2 | 4 | 0/13 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 0/1 | 0/1 |
| P13 | en | S1/backtest | teknik dönüş stratejisi (BB alt bant, 10 gün tut), para piyasasıyla kıyas | TURSG | 2/2 | 2/2 | 0 | 0/38 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 1/1 |
| P14 | en | S1 | catch-up, pencere 10 | grup BANKA | 2/2 | 2/2 | 6 | 0/4 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 1/1 |
| P15 | tr | S5 | kur eurtry | FROTO | 2/2 | 2/2 | 0 | 0/14 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| P16 | en | S5 | politika faizi indirimi ile hisse ilişkisi | AKBNK | 2/2 | 2/2 | 0 | 0/106 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| P17 | tr | S5 | kur usdtry, ters yön iddiası | ENJSA | 2/2 | 2/2 | 0 | 0/8 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| P18 | tr | S4 | iyileşme ölçüsü net borç/FAVÖK, ufuk 5 | ARCLK | 2/2 | 2/2 | 2 | 0/22 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| P19 | en | S4 | iyileşme ölçüsü hasılat büyümesi | CCOLA | 2/2 | 2/2 | 0 | 0/17 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| P20 | en | S4 | banka, net kâr büyümesi, ufuk 1/5/20, XBANK'a göre | AKBNK | 2/2 | 2/2 | 0 | 0/13 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 / 1/2 | 0/2 | 0/2 | 1/1 | 0/1 |

## Ayrıntı (router, etiket, ihlal)

- P01 (S2 | haftanın günü etkisi (tüm günler) | AKBNK, içi 2024–2025, dışı 2026): router weekday_pattern; gate ['ANALYSIS_UNSAFE', 'PASS_WITH_WARNINGS']; etiket ['["ANALYSIS_UNSAFE"]', '["INVESTIGATE"]']; başarısız ['RUN_BACKTEST']; hatalı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; hatalı ['ENTITY_MISMATCH']; param pattern: ilk ✗ / çalışan ✓; param pattern: ilk ✗ / çalışan ✗
- P02 (S2 | haftanın günü etkisi (pazartesi) | KCHOL, 2024-01-01–2026-09-10): router weekday_pattern; gate ['ANALYSIS_UNSAFE', 'PASS_WITH_WARNINGS']; etiket ['["ANALYSIS_UNSAFE"]', '["INVESTIGATE"]']; başarısız ['RUN_BACKTEST']; hatalı ['ENTITY_MISMATCH', 'INVALID_PARAMS']; hatalı ['ENTITY_MISMATCH']; param pattern: ilk ✗ / çalışan ✓
- P03 (S2 | hafta dizisi UUDDD | PETKM, içi 2024–2025, dışı 2026): router weekday_pattern; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; hatalı ['ENTITY_MISMATCH']; param pattern: ilk ✗ / çalışan ✓
- P04 (S2 | hafta dizisi: salı düşüş → çarşamba yükseliş (diğer günler serbest) | FROTO): router weekday_pattern; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; hatalı ['ENTITY_MISMATCH']; param pattern: ilk ✗ / çalışan ✓
- P05 (S2 | art arda düşüş sonrası dönüş n=3, m=2 | SASA): router weekday_pattern; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]', '["WATCH"]']; hatalı ['ENTITY_MISMATCH']; param pattern: ilk ✗ / çalışan ✓
- P06 (S2 | büyük düşüş sonrası dönüş eşik %5, ufuk 1 ve 5 | PGSUS): router weekday_pattern; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['RUN_BACKTEST']; hatalı ['ENTITY_MISMATCH', 'INVALID_PARAMS']; param pattern: ilk ✗ / çalışan ✓
- P07 (S3 | RSI dibi olayı, ufuk 3 ve 10 | KRDMD): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']; hatalı ['TEXT_INSTEAD_OF_CALL', 'TEXT_INSTEAD_OF_CALL']; param event_type: ilk ✓ / çalışan ✓; param horizons: ilk ✗ / çalışan ✗
- P08 (S3 | BB alt bant + MACD histogramı yükselen koşulu, ufuk 5, tüm dokunuşlarla kıyas | ARCLK): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]', '["WATCH"]']; hatalı ['TEXT_INSTEAD_OF_CALL']; param event_type: ilk ✓ / çalışan ✓; param horizons: ilk ✓ / çalışan ✓
- P09 (S3 | Supertrend yükselişe dönüş olayı, ufuk 5 | TOASO): router technical_reversal; gate ['INVESTIGATE']; etiket ['["INVESTIGATE"]']; hatalı ['TEXT_INSTEAD_OF_CALL']; param event_type: ilk ✓ / çalışan ✓; param horizons: ilk ✓ / çalışan ✓
- P10 (S3 | destek seviyesine dokunuş, son 1 yıl | ENKAI): router technical_reversal; gate ['INVESTIGATE']; etiket ['["INVESTIGATE"]']
- P11 (S3 | Ichimoku bulutunun üstüne çıkış olayı, ufuk 10 | EKGYO): router technical_reversal; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; hatalı ['TEXT_INSTEAD_OF_CALL']; param event_type: ilk ✓ / çalışan ✓; param horizons: ilk ✗ / çalışan ✓
- P12 (S1 | catch-up, pencere 60, ufuk 10 ve 20 | grup TELEKOM): router sector_catch_up; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']; hatalı ['INVALID_PARAMS', 'ENTITY_MISMATCH']; param horizons: ilk ✓ / çalışan ✓; param strategy: ilk ✗ / çalışan ✓
- P13 (S1/backtest | teknik dönüş stratejisi (BB alt bant, 10 gün tut), para piyasasıyla kıyas | TURSG): router technical_reversal; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; param strategy: ilk ✓ / çalışan ✓
- P14 (S1 | catch-up, pencere 10 | grup BANKA): router sector_catch_up; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['LOAD_FUNDAMENTALS']; hatalı ['INVALID_PARAMS', 'INVALID_PARAMS', 'INVALID_PARAMS']; param strategy: ilk ✓ / çalışan ✓
- P15 (S5 | kur eurtry | FROTO): router macro_relation; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param fx: ilk ✓ / çalışan ✓
- P16 (S5 | politika faizi indirimi ile hisse ilişkisi | AKBNK): router macro_relation; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']
- P17 (S5 | kur usdtry, ters yön iddiası | ENJSA): router macro_relation; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param fx: ilk ✓ / çalışan ✓
- P18 (S4 | iyileşme ölçüsü net borç/FAVÖK, ufuk 5 | ARCLK): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']; hatalı ['INVALID_PARAMS']; param horizons: ilk ✓ / çalışan ✓; param improvement: ilk ✓ / çalışan ✓
- P19 (S4 | iyileşme ölçüsü hasılat büyümesi | CCOLA): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']; param improvement: ilk ✓ / çalışan ✓
- P20 (S4 | banka, net kâr büyümesi, ufuk 1/5/20, XBANK'a göre | AKBNK): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']; param horizons: ilk ✓ / çalışan ✓; param improvement: ilk ✓ / çalışan ✓
