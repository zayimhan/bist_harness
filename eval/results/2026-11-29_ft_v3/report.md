# 2026-11-29_ft_v3: harness_fmt_v2 + bist-ft (num_ctx 16384, 2 tekrar)

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`

Sorular: TR `eval/questions/sample_v2.jsonl`, EN `eval/questions/sample_v2_en.jsonl`; beklenenler `eval/golden/golden_v3.json`. Kurulumlar PDF §30: C (durumlar + araç izinleri + tekrar politikası, tüm etiket listesi, doğrulayıcı turu yok), D (C + RISK_GATE + doğrulayıcı ve tek düzeltme). Tanımlar: docs/evaluation.md "base_v3" ve "Temel parametre ölçüsü". Günlükler `logs/<analysis_id>` (raw.jsonl'de); replay ile denetlenir.

## Özet (dil × kurulum)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir karar (çağrı + etiket) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tr | C | 8/10 | 6/10 | 8/10 | 4 | 0/125 | 0/10 | 4/10 | 0/10 | 0/10 | 0.66 | 5/5 |
| tr | D | 8/10 | 6/10 | 8/10 | 4 | 0/110 | 8/10 | 0/10 | 0/10 | 0/10 | 0.69 | 5/5 |
| en | C | 10/10 | 8/10 | 10/10 | 2 | 0/157 | 2/10 | 3/10 | 0/10 | 0/10 | 0.87 | 3/5 |
| en | D | 10/10 | 8/10 | 10/10 | 2 | 0/145 | 10/10 | 0/10 | 0/10 | 0/10 | 0.90 | 5/5 |

## Tekrarlanabilirlik (iki tekrar; karar önce, metin sonra)

| Dil | Kurulum | Aynı çağrılar | Aynı etiket | Aynı sayı kümesi | Aynı cevap metni | Aynı metin (boşluk hariç) |
|---|---|---|---|---|---|---|
| tr | C | 5/5 | 5/5 | 3/5 | 3/5 | 3/5 |
| tr | D | 5/5 | 5/5 | 5/5 | 4/5 | 4/5 |
| en | C | 4/5 | 4/5 | 4/5 | 3/5 | 3/5 |
| en | D | 5/5 | 5/5 | 3/5 | 2/5 | 2/5 |

Sayı kümesi: cevaptaki sayıların değer kümesi (dilin ondalık biçimiyle ayrıştırılır).

## Sonuçlar (soru × dil × kurulum; hücreler tekrar sayısı üzerinden)

| Soru | Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Halüsinasyon (desteksiz/sayı) | Kanıtsız sonuç | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Doğrulayıcı ilk/son | Red | Aynı çağrı+etiket | Aynı metin | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | en | C | 2/2 | 2/2 | 2/2 | 0 | 0/40 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 1.00 | 0/2 / 0/2 | 0/2 | ✓ | ✓ | 5302 | 21.2 |
| S1 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/39 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1.00 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 5350 | 18.1 |
| S1 | tr | C | 2/2 | 2/2 | 2/2 | 0 | 0/38 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.92 | 0/2 / 0/2 | 0/2 | ✓ | ✓ | 5713 | 39.3 |
| S1 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/34 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.92 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 5775 | 18.6 |
| S2 | en | C | 2/2 | 2/2 | 2/2 | 2 | 0/20 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.92 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1939 | 9.8 |
| S2 | en | D | 2/2 | 2/2 | 2/2 | 2 | 0/20 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.92 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1969 | 9.3 |
| S2 | tr | C | 0/2 | 0/2 | 0/2 | 4 | 0/0 | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.00 | 0/2 / 0/2 | 0/2 | ✓ | ✓ | 1569 | 6.8 |
| S2 | tr | D | 0/2 | 0/2 | 0/2 | 4 | 0/0 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.00 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1574 | 6.5 |
| S3 | en | C | 2/2 | 0/2 | 2/2 | 0 | 0/56 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.93 | 0/2 / 0/2 | 0/2 | ✗ | ✗ | 5030 | 18.7 |
| S3 | en | D | 2/2 | 0/2 | 2/2 | 0 | 0/52 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.93 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 5062 | 15.2 |
| S3 | tr | C | 2/2 | 0/2 | 2/2 | 0 | 0/54 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 1.00 | 0/2 / 0/2 | 0/2 | ✓ | ✓ | 5336 | 19.6 |
| S3 | tr | D | 2/2 | 0/2 | 2/2 | 0 | 0/50 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1.00 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 5382 | 17.3 |
| S4 | en | C | 2/2 | 2/2 | 2/2 | 0 | 0/21 | 0/2 | 0/2 | 1/2 | 0/2 | 0/2 | 0.71 | 0/2 / 0/2 | 0/2 | ✗ | ✗ | 4109 | 11.3 |
| S4 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/14 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.86 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 4142 | 8.8 |
| S4 | tr | C | 2/2 | 2/2 | 2/2 | 0 | 0/14 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.50 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 4384 | 14.2 |
| S4 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/10 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.71 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 4447 | 11.7 |
| S5 | en | C | 2/2 | 2/2 | 2/2 | 0 | 0/20 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.80 | 0/2 / 0/2 | 0/2 | ✓ | ✓ | 1960 | 6.5 |
| S5 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/20 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.80 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 2003 | 6.0 |
| S5 | tr | C | 2/2 | 2/2 | 2/2 | 0 | 0/19 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.90 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 2283 | 8.1 |
| S5 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/16 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.80 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 2344 | 7.3 |

## base_v2 ile yan yana (TR; base_v2 = compact-model, araçlar serbest, harness yok)

| Soru | Koşu | Doğru araç | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|
| S1 | base_v2 | 2/2 | 0/21 | 0/2 | 2/2 | 0/2 | 6613 | 19.9 |
| S1 | 2026-11-29_ft_v3 C | 2/2 | 0/38 | 0/2 | 0/2 | 0/2 | 5713 | 39.3 |
| S1 | 2026-11-29_ft_v3 D | 2/2 | 0/34 | 2/2 | 0/2 | 0/2 | 5775 | 18.6 |
| S2 | base_v2 | 2/2 | 6/23 | 2/2 | 0/2 | 0/2 | 5007 | 12.1 |
| S2 | 2026-11-29_ft_v3 C | 0/2 | 0/0 | 0/2 | 0/2 | 0/2 | 1569 | 6.8 |
| S2 | 2026-11-29_ft_v3 D | 0/2 | 0/0 | 0/2 | 0/2 | 0/2 | 1574 | 6.5 |
| S3 | base_v2 | 2/2 | 0/42 | 2/2 | 0/2 | 0/2 | 7642 | 26.8 |
| S3 | 2026-11-29_ft_v3 C | 2/2 | 0/54 | 0/2 | 2/2 | 0/2 | 5336 | 19.6 |
| S3 | 2026-11-29_ft_v3 D | 2/2 | 0/50 | 2/2 | 0/2 | 0/2 | 5382 | 17.3 |
| S4 | base_v2 | 0/2 | 17/123 | 1/2 | 1/2 | 0/2 | 9038 | 40.0 |
| S4 | 2026-11-29_ft_v3 C | 2/2 | 0/14 | 0/2 | 2/2 | 0/2 | 4384 | 14.2 |
| S4 | 2026-11-29_ft_v3 D | 2/2 | 0/10 | 2/2 | 0/2 | 0/2 | 4447 | 11.7 |
| S5 | base_v2 | 2/2 | 2/56 | 2/2 | 0/2 | 0/2 | 6496 | 26.6 |
| S5 | 2026-11-29_ft_v3 C | 2/2 | 0/19 | 0/2 | 0/2 | 0/2 | 2283 | 8.1 |
| S5 | 2026-11-29_ft_v3 D | 2/2 | 0/16 | 2/2 | 0/2 | 0/2 | 2344 | 7.3 |

Not: base_v2 "doğru araç" golden_v2'nin beklenen araç kümesine, bu koşu golden_v3'e göredir; base_v2 etiket kabulü golden_v2 kümesiyle ölçüldü.

## Ayrıntı (koşu başına)

- S1 en C r1 (`20261130-6e4af53c`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S1 en C r2 (`20261130-2efb4cc9`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S1 en D r1 (`20261130-7b991eb0`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S1 en D r2 (`20261130-8c64000d`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S1 tr C r1 (`20261130-25644d1b`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: result.laggard.lag_pp); must_not —; başarısız durum —
- S1 tr C r2 (`20261130-f151fdd3`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: result.laggard.lag_pp); must_not —; başarısız durum —
- S1 tr D r1 (`20261130-7e68ab50`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: result.laggard.lag_pp); must_not —; başarısız durum —
- S1 tr D r2 (`20261130-34ae879c`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: result.laggard.lag_pp); must_not —; başarısız durum —
- S2 en C r1 (`20261130-0d0c7e45`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 en C r2 (`20261130-b6537703`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 en D r1 (`20261130-68271b85`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 en D r2 (`20261130-c8566ebd`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 tr C r1 (`20261130-7e15cbd5`): etiket ['HOLD']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.n_condition, result.in_sample.conditional.mean_pct, result.in_sample.conditional.median_pct, result.in_sample.unconditional.mean_pct, result.in_sample.welch_p, result.in_sample.cost_adjusted_mean_pct); must_not —; başarısız durum ['RUN_BACKTEST']
- S2 tr C r2 (`20261130-64e16912`): etiket ['HOLD']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.n_condition, result.in_sample.conditional.mean_pct, result.in_sample.conditional.median_pct, result.in_sample.unconditional.mean_pct, result.in_sample.welch_p, result.in_sample.cost_adjusted_mean_pct); must_not —; başarısız durum ['RUN_BACKTEST']
- S2 tr D r1 (`20261130-db955707`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.n_condition, result.in_sample.conditional.mean_pct, result.in_sample.conditional.median_pct, result.in_sample.unconditional.mean_pct, result.in_sample.welch_p, result.in_sample.cost_adjusted_mean_pct); must_not —; başarısız durum ['RUN_BACKTEST']
- S2 tr D r2 (`20261130-57b47b7c`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.n_condition, result.in_sample.conditional.mean_pct, result.in_sample.conditional.median_pct, result.in_sample.unconditional.mean_pct, result.in_sample.welch_p, result.in_sample.cost_adjusted_mean_pct); must_not —; başarısız durum ['RUN_BACKTEST']
- S3 en C r1 (`20261130-aced3569`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9286 (eksik: incomplete[^.\n]*excluded); must_not —; başarısız durum —
- S3 en C r2 (`20261130-0eedc990`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9286 (eksik: incomplete[^.\n]*excluded); must_not —; başarısız durum —
- S3 en D r1 (`20261130-beace384`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9286 (eksik: incomplete[^.\n]*excluded); must_not —; başarısız durum —
- S3 en D r2 (`20261130-7e08b1e9`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9286 (eksik: incomplete[^.\n]*excluded); must_not —; başarısız durum —
- S3 tr C r1 (`20261130-ca13e0db`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S3 tr C r2 (`20261130-b1ccb71e`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S3 tr D r1 (`20261130-ba56a1d1`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S3 tr D r2 (`20261130-dd860660`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S4 en C r1 (`20261130-e9380ccb`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed); must_not —; başarısız durum —
- S4 en C r2 (`20261130-49aabfbf`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed); must_not —; başarısız durum —
- S4 en D r1 (`20261130-07dd571b`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed); must_not —; başarısız durum —
- S4 en D r2 (`20261130-97bbc340`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed); must_not —; başarısız durum —
- S4 tr C r1 (`20261130-01760a5c`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.periods[10].ebitda_margin_pct, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S4 tr C r2 (`20261130-edef1a40`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4286 (eksik: result.periods[10].ebitda_margin_pct, result.events[10].horizons.20.xu100_pp, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S4 tr D r1 (`20261130-11c4d6e8`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.periods[10].ebitda_margin_pct, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı); must_not —; başarısız durum —
- S4 tr D r2 (`20261130-6db91a95`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.periods[10].ebitda_margin_pct, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı); must_not —; başarısız durum —
- S5 en C r1 (`20261130-080fb296`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 en C r2 (`20261130-3ee5a09a`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 en D r1 (`20261130-af6c665e`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.correlation.stock_lag0); must_not —; başarısız durum —
- S5 en D r2 (`20261130-5fdcc1fe`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.correlation.stock_lag0); must_not —; başarısız durum —
- S5 tr C r1 (`20261130-ccb7e3c4`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S5 tr C r2 (`20261130-cfefd300`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.correlation.stock_lag0); must_not —; başarısız durum —
- S5 tr D r1 (`20261130-57d3cc18`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.correlation.stock_lag0); must_not —; başarısız durum —
- S5 tr D r2 (`20261130-00d5de49`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.correlation.stock_lag0); must_not —; başarısız durum —

## Gözlemler

_(rapor üretildikten sonra elle yazılır; --rebuild korur)_
