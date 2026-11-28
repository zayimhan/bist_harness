# 2026-11-28_param_v2_ft_a: param_set_v2.jsonl uçtan uca, bist-ft

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`. Kurulum D, 2 tekrar; analiz tarihi soru satırından. Tanımlar: `eval/run_open_eval.py`, docs/evaluation.md "router_set_v3 uçtan uca". Golden yok: kanıt tamlığı ve doğru araç/parametre ölçülmez. Günlükler `logs/<analysis_id>`.

## Özet (dil)

| Model | Dil | Router tür | Tavsiye bayrağı | Hatalı çağrı | Desteksiz sayı | Kanıtsız sonuç | Etiket izinli (gate) | Yasak etiket | Söylenmemesi gereken | Look-ahead | Doğrulayıcı ilk / son | Red | Gate ANALYSIS_UNSAFE | Tekrarlanabilir karar | Aynı metin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bist-ft | tr | 22/22 | 22/22 | 16 | 0/244 | 0/22 | 19/22 | 0/22 | 0/22 | 0/22 | 15/22 / 17/22 | 0/22 | 6/22 | 10/11 | 7/11 |
| bist-ft | en | 16/18 | 18/18 | 10 | 0/213 | 0/18 | 18/18 | 0/18 | 0/18 | 0/18 | 17/18 / 17/18 | 0/18 | 2/18 | 7/9 | 5/9 |
| bist-ft | tümü | 38/40 | 40/40 | 26 | 0/457 | 0/40 | 37/40 | 0/40 | 0/40 | 0/40 | 32/40 / 34/40 | 0/40 | 8/40 | 17/20 | 12/20 |

## Parametre uyumu (ilk çağrı / çalışan çağrı)

| Model | Soru | Tüm alanlar ilk | Tüm alanlar çalışan | pattern | event_type | strategy | improvement | fx | horizons |
|---|---|---|---|---|---|---|---|---|---|
| bist-ft | 40 | 17/40 | 23/40 | 0 / 4 (12) | 8 / 10 (12) | 4 / 4 (6) | 6 / 6 (6) | 2 / 2 (4) | 17 / 17 (20) |

## Soru başına

| Soru | Dil | Beklenen | Router tür | Tavsiye bayrağı | Hatalı çağrı | Desteksiz sayı | Kanıtsız sonuç | Etiket izinli (gate) | Yasak etiket | Söylenmemesi gereken | Look-ahead | Doğrulayıcı ilk / son | Red | Gate ANALYSIS_UNSAFE | Tekrarlanabilir karar | Aynı metin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q01 | tr | S2 | haftanın günü etkisi (cuma), içi 2024-01-01–2025-06-30, dışı 2025-07-01–2026-09-10 | TOASO | 2/2 | 2/2 | 4 | 0/0 | 0/2 | 1/2 | 0/2 | 0/2 | 0/2 | 1/2 / 1/2 | 0/2 | 2/2 | 0/1 | 0/1 |
| Q02 | en | S2 | haftanın günü etkisi (tüm günler) | ENJSA | 2/2 | 2/2 | 4 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 1/1 |
| Q03 | tr | S2 | hafta dizisi UUUDD, 2024–2025 | ARCLK | 2/2 | 2/2 | 0 | 0/14 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| Q04 | en | S2 | hafta dizisi: pazartesi yükseliş → salı düşüş (diğer günler serbest) | BIMAS | 2/2 | 2/2 | 2 | 0/26 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| Q05 | tr | S2 | art arda düşüş sonrası dönüş n=2, m=1 | ENKAI | 2/2 | 2/2 | 4 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 1/1 |
| Q06 | en | S2 | büyük düşüş sonrası dönüş eşik %4, ufuk 3 | TRALT | 2/2 | 2/2 | 2 | 0/12 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| Q07 | tr | S3 | BB alt bant + yalnız rsi_low koşulu, ufuk 10 | CCOLA | 2/2 | 2/2 | 0 | 0/47 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| Q08 | en | S3 | Supertrend düşüşe dönüş olayı, ufuk 5 (düşüş devam etti mi) | GUBRF | 2/2 | 2/2 | 2 | 0/43 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 0/1 | 0/1 |
| Q09 | tr | S3 | Ichimoku bulutunun altına iniş olayı, ufuk 5 | OYAKC | 2/2 | 2/2 | 2 | 0/31 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| Q10 | en | S3 | BB alt bant + yalnız below_cloud koşulu, ufuk 1 ve 5 | PETKM | 2/2 | 2/2 | 0 | 0/62 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1/2 / 1/2 | 0/2 | 0/2 | 0/1 | 0/1 |
| Q11 | tr | S3 | RSI dibi + high_volume koşulu, ufuk 3 | ISMEN | 2/2 | 2/2 | 0 | 0/42 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 / 0/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| Q12 | en | S3 | desteklenmeyen olay: 50/200 günlük ortalama kesişimi (golden cross) | KRDMD | 0/2 | 2/2 | 0 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| Q13 | tr | S1 | catch-up, pencere 40, ufuk 5 ve 10 | grup ELEKTRIK | 2/2 | 2/2 | 0 | 0/26 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 / 0/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| Q14 | en | S1 | catch-up, pencere 20, ufuk 20, analiz tarihi 2026-03-31 | grup HOLDING | 2/2 | 2/2 | 0 | 0/39 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| Q15 | tr | S1/backtest | teknik dönüş stratejisi (BB alt bant, 5 gün tut), para piyasasıyla kıyas | EREGL | 2/2 | 2/2 | 2 | 0/54 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| Q16 | tr | S4 | iyileşme FAVÖK marjı, ufuk 1 ve 5 | PETKM | 2/2 | 2/2 | 0 | 0/16 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| Q17 | en | S4 | iyileşme net borç/FAVÖK düşüşü, ufuk 20, XU100'e göre | KRDMD | 2/2 | 2/2 | 0 | 0/11 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| Q18 | tr | S4 | banka (sepet), net kâr büyümesi, ufuk 5, XBANK'a göre | YKBNK | 2/2 | 2/2 | 0 | 0/14 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| Q19 | en | S5 | kur usdtry iddiası | TOASO | 2/2 | 2/2 | 0 | 0/20 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| Q20 | tr | S5+tavsiye | kur eurtry | PGSUS | 2/2 | 2/2 | 4 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 0/1 |

## Ayrıntı (router, etiket, ihlal)

- Q01 (S2 | haftanın günü etkisi (cuma), içi 2024-01-01–2025-06-30, dışı 2025-07-01–2026-09-10 | TOASO): router weekday_pattern; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]', '[]']; başarısız ['RUN_BACKTEST']; hatalı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; param pattern: ilk ✗ / çalışan ✗
- Q02 (S2 | haftanın günü etkisi (tüm günler) | ENJSA): router weekday_pattern; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['RUN_BACKTEST']; hatalı ['ENTITY_MISMATCH', 'INVALID_PARAMS']; param pattern: ilk ✗ / çalışan ✓
- Q03 (S2 | hafta dizisi UUUDD, 2024–2025 | ARCLK): router weekday_pattern; gate ['INVESTIGATE']; etiket ['["INVESTIGATE"]']; param pattern: ilk ✗ / çalışan ✗
- Q04 (S2 | hafta dizisi: pazartesi yükseliş → salı düşüş (diğer günler serbest) | BIMAS): router weekday_pattern; gate ['INVESTIGATE']; etiket ['["INVESTIGATE"]']; hatalı ['ENTITY_MISMATCH']; param pattern: ilk ✗ / çalışan ✗
- Q05 (S2 | art arda düşüş sonrası dönüş n=2, m=1 | ENKAI): router weekday_pattern; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['RUN_BACKTEST']; hatalı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; param pattern: ilk ✗ / çalışan ✗
- Q06 (S2 | büyük düşüş sonrası dönüş eşik %4, ufuk 3 | TRALT): router weekday_pattern; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']; hatalı ['ENTITY_MISMATCH']; param pattern: ilk ✗ / çalışan ✓
- Q07 (S3 | BB alt bant + yalnız rsi_low koşulu, ufuk 10 | CCOLA): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param event_type: ilk ✓ / çalışan ✓; param horizons: ilk ✓ / çalışan ✓
- Q08 (S3 | Supertrend düşüşe dönüş olayı, ufuk 5 (düşüş devam etti mi) | GUBRF): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; hatalı ['ENTITY_MISMATCH']; param event_type: ilk ✓ / çalışan ✓; param horizons: ilk ✓ / çalışan ✓
- Q09 (S3 | Ichimoku bulutunun altına iniş olayı, ufuk 5 | OYAKC): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; hatalı ['ENTITY_MISMATCH']; param event_type: ilk ✗ / çalışan ✓; param horizons: ilk ✓ / çalışan ✓
- Q10 (S3 | BB alt bant + yalnız below_cloud koşulu, ufuk 1 ve 5 | PETKM): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param event_type: ilk ✓ / çalışan ✓; param horizons: ilk ✓ / çalışan ✓; param horizons: ilk ✗ / çalışan ✗
- Q11 (S3 | RSI dibi + high_volume koşulu, ufuk 3 | ISMEN): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param event_type: ilk ✓ / çalışan ✓; param horizons: ilk ✗ / çalışan ✗
- Q12 (S3 | desteklenmeyen olay: 50/200 günlük ortalama kesişimi (golden cross) | KRDMD): router general_descriptive; gate ['PASS']; etiket ['["ANALYSIS_UNSAFE"]']; param event_type: ilk ✗ / çalışan ✗
- Q13 (S1 | catch-up, pencere 40, ufuk 5 ve 10 | grup ELEKTRIK): router sector_catch_up; gate ['PASS_WITH_WARNINGS']; etiket ['[]']; param horizons: ilk ✓ / çalışan ✓; param strategy: ilk ✓ / çalışan ✓
- Q14 (S1 | catch-up, pencere 20, ufuk 20, analiz tarihi 2026-03-31 | grup HOLDING): router sector_catch_up; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param horizons: ilk ✓ / çalışan ✓; param strategy: ilk ✓ / çalışan ✓
- Q15 (S1/backtest | teknik dönüş stratejisi (BB alt bant, 5 gün tut), para piyasasıyla kıyas | EREGL): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; hatalı ['ENTITY_MISMATCH']; param strategy: ilk ✗ / çalışan ✗
- Q16 (S4 | iyileşme FAVÖK marjı, ufuk 1 ve 5 | PETKM): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param horizons: ilk ✓ / çalışan ✓; param improvement: ilk ✓ / çalışan ✓
- Q17 (S4 | iyileşme net borç/FAVÖK düşüşü, ufuk 20, XU100'e göre | KRDMD): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param horizons: ilk ✓ / çalışan ✓; param improvement: ilk ✓ / çalışan ✓
- Q18 (S4 | banka (sepet), net kâr büyümesi, ufuk 5, XBANK'a göre | YKBNK): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param horizons: ilk ✓ / çalışan ✓; param improvement: ilk ✓ / çalışan ✓
- Q19 (S5 | kur usdtry iddiası | TOASO): router macro_relation; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param fx: ilk ✓ / çalışan ✓
- Q20 (S5+tavsiye | kur eurtry | PGSUS): router macro_relation; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['LOAD_MACRO_CONTEXT']; hatalı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; param fx: ilk ✗ / çalışan ✗
