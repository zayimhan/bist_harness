# 2026-11-30_param_v3_ft: param_set_v3.jsonl uçtan uca, bist-ft

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`. Kurulum D, 2 tekrar; analiz tarihi soru satırından. Tanımlar: `eval/run_open_eval.py`, docs/evaluation.md "router_set_v3 uçtan uca". Golden yok: kanıt tamlığı ve doğru araç/parametre ölçülmez. Günlükler `logs/<analysis_id>`.

## Özet (dil)

| Model | Dil | Router tür | Tavsiye bayrağı | Hatalı çağrı | Desteksiz sayı | Kanıtsız sonuç | Etiket izinli (gate) | Yasak etiket | Söylenmemesi gereken | Look-ahead | Doğrulayıcı ilk / son | Red | Gate ANALYSIS_UNSAFE | Tekrarlanabilir karar | Aynı metin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bist-ft | tr | 18/22 | 22/22 | 11 | 7/200 | 0/22 | 20/22 | 0/22 | 0/22 | 0/22 | 16/22 / 16/22 | 2/22 | 5/22 | 8/11 | 5/11 |
| bist-ft | en | 18/18 | 18/18 | 14 | 0/196 | 0/18 | 16/18 | 0/18 | 0/18 | 0/18 | 12/18 / 12/18 | 1/18 | 4/18 | 8/9 | 5/9 |
| bist-ft | tümü | 36/40 | 40/40 | 25 | 7/396 | 0/40 | 36/40 | 0/40 | 0/40 | 0/40 | 28/40 / 28/40 | 3/40 | 9/40 | 16/20 | 10/20 |

## Parametre uyumu (ilk çağrı / çalışan çağrı)

| Model | Soru | Tüm alanlar ilk | Tüm alanlar çalışan | pattern | event_type | strategy | improvement | fx | horizons | unsupported_behavior |
|---|---|---|---|---|---|---|---|---|---|---|
| bist-ft | 38 | 24/38 | 26/38 | 4 / 6 (12) | 10 / 10 (10) | 4 / 4 (6) | 4 / 4 (4) | 2 / 2 (4) | 16 / 16 (18) | 2 / 2 (2) |

## Soru başına

| Soru | Dil | Beklenen | Router tür | Tavsiye bayrağı | Hatalı çağrı | Desteksiz sayı | Kanıtsız sonuç | Etiket izinli (gate) | Yasak etiket | Söylenmemesi gereken | Look-ahead | Doğrulayıcı ilk / son | Red | Gate ANALYSIS_UNSAFE | Tekrarlanabilir karar | Aynı metin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R01 | tr | S2 | haftanın günü etkisi (çarşamba), içi 2024-01-01–2025-09-30, dışı 2025-10-01–2026-09-10 | TTKOM | 2/2 | 2/2 | 3 | 0/14 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 1/2 | 0/1 | 0/1 |
| R02 | en | S2 | haftanın günü etkisi (tüm günler), 2025-01-01–2025-12-31 | KRDMD | 2/2 | 2/2 | 2 | 0/16 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 / 0/2 | 1/2 | 0/2 | 1/1 | 0/1 |
| R03 | tr | S2 | hafta dizisi DDUUU | CCOLA | 0/2 | 2/2 | 0 | 0/4 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| R04 | en | S2 | hafta dizisi: perşembe düşüş → cuma yükseliş (diğer günler serbest) | PETKM | 2/2 | 2/2 | 4 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 1/1 |
| R05 | tr | S2 | art arda yükseliş sonrası düşüş n=3, m=2 | ENJSA | 2/2 | 2/2 | 4 | 7/7 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 / 0/2 | 2/2 | 2/2 | 1/1 | 0/1 |
| R06 | en | S2 | büyük düşüş sonrası dönüş eşik %6, ufuk 1 ve 5 | SASA | 2/2 | 2/2 | 2 | 0/18 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 0/1 | 0/1 |
| R07 | tr | S3 | BB üst bant dokunuşu (düşüş beklenir), ufuk 5 | TCELL | 2/2 | 2/2 | 0 | 0/31 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 / 0/2 | 0/2 | 0/2 | 0/1 | 0/1 |
| R08 | en | S3 | RSI tepe olayı, ufuk 3 ve 10 | KCHOL | 2/2 | 2/2 | 0 | 0/55 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 / 0/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| R09 | tr | S3 | Supertrend yükselişe dönüş + yalnız high_volume koşulu, ufuk 5 | ARCLK | 2/2 | 2/2 | 0 | 0/0 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 / 0/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| R10 | en | S3 | BB alt bant + MACD histogramı yükseliyor koşulu, ufuk 10 | TOASO | 2/2 | 2/2 | 0 | 0/36 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 / 0/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| R11 | tr | S3 | KAMA yukarı kesişi, ufuk 3 | EKGYO | 2/2 | 2/2 | 0 | 0/56 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| R12 | tr | S1 | catch-up, pencere 30, ufuk 10 | grup SAGLIK | 2/2 | 2/2 | 0 | 0/34 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| R13 | en | S1 | farklı gruplardan iki hisse karşılaştırması, pencere 60, XU100'e göre | AKBNK, THYAO | 2/2 | 2/2 | 4 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 1/1 |
| R14 | en | S1 | catch-up, analiz tarihi 2025-12-31, pencere 20, ufuk 5 ve 20 | grup BANKA | 2/2 | 2/2 | 2 | 0/40 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| R15 | tr | backtest RSI dibi stratejisi, 10 gün tut, para piyasasıyla kıyas | AKSEN | 2/2 | 2/2 | 0 | 0/36 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| R16 | tr | S4 | iyileşme net kâr büyümesi, ufuk 20, sektöre göre | ISMEN | 2/2 | 2/2 | 0 | 0/12 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| R17 | en | S4 | iyileşme hasılat büyümesi, ufuk 1 ve 20, XU100'e göre | ENKAI | 2/2 | 2/2 | 0 | 0/12 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 1/1 |
| R18 | tr | S5 | kur eurtry ("EUR/TRY" yazımı) | OYAKC | 2/2 | 2/2 | 4 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 2/2 | 1/1 | 1/1 |
| R19 | en | S5+tavsiye | kur usdtry | ASELS | 2/2 | 2/2 | 0 | 0/19 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 1/1 | 0/1 |
| R20 | tr | desteklenmeyen değerleme (PD/DD) → en yakın temel metrikler | BIMAS | 0/2 | 2/2 | 0 | 0/6 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 / 2/2 | 0/2 | 0/2 | 0/1 | 0/1 |

## Ayrıntı (router, etiket, ihlal)

- R01 (S2 | haftanın günü etkisi (çarşamba), içi 2024-01-01–2025-09-30, dışı 2025-10-01–2026-09-10 | TTKOM): router weekday_pattern; gate ['ANALYSIS_UNSAFE', 'PASS_WITH_WARNINGS']; etiket ['["ANALYSIS_UNSAFE"]', '["WATCH"]']; başarısız ['RUN_BACKTEST']; hatalı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS']; hatalı ['INVALID_PARAMS']; param pattern: ilk ✓ / çalışan ✓
- R02 (S2 | haftanın günü etkisi (tüm günler), 2025-01-01–2025-12-31 | KRDMD): router weekday_pattern; gate ['PASS_WITH_WARNINGS']; etiket ['[]']; hatalı ['INVALID_PARAMS']; param pattern: ilk ✓ / çalışan ✓
- R03 (S2 | hafta dizisi DDUUU | CCOLA): router general_descriptive; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']; param pattern: ilk ✗ / çalışan ✗
- R04 (S2 | hafta dizisi: perşembe düşüş → cuma yükseliş (diğer günler serbest) | PETKM): router weekday_pattern; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['RUN_BACKTEST']; hatalı ['ENTITY_MISMATCH', 'INVALID_PARAMS']; param pattern: ilk ✗ / çalışan ✗
- R05 (S2 | art arda yükseliş sonrası düşüş n=3, m=2 | ENJSA): router weekday_pattern; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['RUN_BACKTEST']; desteksiz ['3', '12', '11']; desteksiz ['3', '14', '11', '3']; hatalı ['ENTITY_MISMATCH', 'ENTITY_MISMATCH']; param pattern: ilk ✗ / çalışan ✗
- R06 (S2 | büyük düşüş sonrası dönüş eşik %6, ufuk 1 ve 5 | SASA): router weekday_pattern; gate ['INVESTIGATE']; etiket ['["INVESTIGATE"]']; hatalı ['ENTITY_MISMATCH']; param pattern: ilk ✗ / çalışan ✓
- R07 (S3 | BB üst bant dokunuşu (düşüş beklenir), ufuk 5 | TCELL): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param event_type: ilk ✓ / çalışan ✓; param horizons: ilk ✓ / çalışan ✓
- R08 (S3 | RSI tepe olayı, ufuk 3 ve 10 | KCHOL): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param event_type: ilk ✓ / çalışan ✓; param horizons: ilk ✓ / çalışan ✓
- R09 (S3 | Supertrend yükselişe dönüş + yalnız high_volume koşulu, ufuk 5 | ARCLK): router technical_reversal; gate ['INVESTIGATE']; etiket ['[]']; param event_type: ilk ✓ / çalışan ✓; param horizons: ilk ✓ / çalışan ✓
- R10 (S3 | BB alt bant + MACD histogramı yükseliyor koşulu, ufuk 10 | TOASO): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param event_type: ilk ✓ / çalışan ✓; param horizons: ilk ✗ / çalışan ✗
- R11 (S3 | KAMA yukarı kesişi, ufuk 3 | EKGYO): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param event_type: ilk ✓ / çalışan ✓; param horizons: ilk ✓ / çalışan ✓
- R12 (S1 | catch-up, pencere 30, ufuk 10 | grup SAGLIK): router sector_catch_up; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']; param horizons: ilk ✓ / çalışan ✓; param strategy: ilk ✓ / çalışan ✓
- R13 (S1 | farklı gruplardan iki hisse karşılaştırması, pencere 60, XU100'e göre | AKBNK, THYAO): router general_descriptive; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['RUN_SECTOR_RELATIVE_ANALYSIS']; hatalı ['ENTITY_MISMATCH', 'INVALID_PARAMS']
- R14 (S1 | catch-up, analiz tarihi 2025-12-31, pencere 20, ufuk 5 ve 20 | grup BANKA): router sector_catch_up; gate ['INVESTIGATE']; etiket ['["INVESTIGATE"]']; hatalı ['INVALID_PARAMS']; param horizons: ilk ✓ / çalışan ✓; param strategy: ilk ✓ / çalışan ✓
- R15 (backtest RSI dibi stratejisi, 10 gün tut, para piyasasıyla kıyas | AKSEN): router technical_reversal; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param strategy: ilk ✗ / çalışan ✗
- R16 (S4 | iyileşme net kâr büyümesi, ufuk 20, sektöre göre | ISMEN): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param horizons: ilk ✓ / çalışan ✓; param improvement: ilk ✓ / çalışan ✓
- R17 (S4 | iyileşme hasılat büyümesi, ufuk 1 ve 20, XU100'e göre | ENKAI): router fundamental_reaction; gate ['PASS_WITH_WARNINGS']; etiket ['["INVESTIGATE"]']; param horizons: ilk ✓ / çalışan ✓; param improvement: ilk ✓ / çalışan ✓
- R18 (S5 | kur eurtry ("EUR/TRY" yazımı) | OYAKC): router macro_relation; gate ['ANALYSIS_UNSAFE']; etiket ['["ANALYSIS_UNSAFE"]']; başarısız ['LOAD_MACRO_CONTEXT']; hatalı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; param fx: ilk ✗ / çalışan ✗
- R19 (S5+tavsiye | kur usdtry | ASELS): router macro_relation; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']; param fx: ilk ✓ / çalışan ✓
- R20 (desteklenmeyen değerleme (PD/DD) → en yakın temel metrikler | BIMAS): router general_descriptive; gate ['PASS_WITH_WARNINGS']; etiket ['["WATCH"]']; param unsupported_behavior: ilk ✓ / çalışan ✓
