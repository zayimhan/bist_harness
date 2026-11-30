# 2026-11-30_ft_h: harness_fmt_v2 + bist-ft (num_ctx 16384, 2 tekrar)

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`

Sorular: TR `eval/questions/sample_v2.jsonl`, EN `eval/questions/sample_v2_en.jsonl`; beklenenler `eval/golden/golden_v3.json`. Kurulumlar PDF §30: C (durumlar + araç izinleri + tekrar politikası, tüm etiket listesi, doğrulayıcı turu yok), D (C + RISK_GATE + doğrulayıcı ve tek düzeltme). Tanımlar: docs/evaluation.md "base_v3" ve "Temel parametre ölçüsü". Günlükler `logs/<analysis_id>` (raw.jsonl'de); replay ile denetlenir.

## Özet (dil × kurulum)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir karar (çağrı + etiket) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tr | D | 8/10 | 6/10 | 8/10 | 4 | 0/110 | 8/10 | 0/10 | 0/10 | 0/10 | 0.71 | 5/5 |
| en | D | 10/10 | 8/10 | 10/10 | 2 | 0/148 | 10/10 | 0/10 | 0/10 | 0/10 | 0.84 | 4/5 |

## Tekrarlanabilirlik (iki tekrar; karar önce, metin sonra)

| Dil | Kurulum | Aynı çağrılar | Aynı etiket | Aynı sayı kümesi | Aynı cevap metni | Aynı metin (boşluk hariç) |
|---|---|---|---|---|---|---|
| tr | D | 5/5 | 5/5 | 3/5 | 3/5 | 3/5 |
| en | D | 4/5 | 5/5 | 4/5 | 2/5 | 2/5 |

Sayı kümesi: cevaptaki sayıların değer kümesi (dilin ondalık biçimiyle ayrıştırılır).

## Sonuçlar (soru × dil × kurulum; hücreler tekrar sayısı üzerinden)

| Soru | Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Halüsinasyon (desteksiz/sayı) | Kanıtsız sonuç | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Doğrulayıcı ilk/son | Red | Aynı çağrı+etiket | Aynı metin | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/38 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1.00 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 5350 | 20.9 |
| S1 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/34 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.92 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 5775 | 37.8 |
| S2 | en | D | 2/2 | 2/2 | 2/2 | 2 | 0/22 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.92 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1969 | 9.9 |
| S2 | tr | D | 0/2 | 0/2 | 0/2 | 4 | 0/0 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.00 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1574 | 7.0 |
| S3 | en | D | 2/2 | 0/2 | 2/2 | 0 | 0/52 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.93 | 2/2 / 2/2 | 0/2 | ✗ | ✗ | 5062 | 18.5 |
| S3 | tr | D | 2/2 | 0/2 | 2/2 | 0 | 0/50 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1.00 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 5382 | 19.0 |
| S4 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/16 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.57 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 4142 | 10.1 |
| S4 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/9 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.71 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 4447 | 13.4 |
| S5 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/20 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.80 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 2003 | 6.5 |
| S5 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/17 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.90 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 2344 | 8.1 |

## base_v2 ile yan yana (TR; base_v2 = compact-model, araçlar serbest, harness yok)

| Soru | Koşu | Doğru araç | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|
| S1 | base_v2 | 2/2 | 0/21 | 0/2 | 2/2 | 0/2 | 6613 | 19.9 |
| S1 | 2026-11-30_ft_h D | 2/2 | 0/34 | 2/2 | 0/2 | 0/2 | 5775 | 37.8 |
| S2 | base_v2 | 2/2 | 6/23 | 2/2 | 0/2 | 0/2 | 5007 | 12.1 |
| S2 | 2026-11-30_ft_h D | 0/2 | 0/0 | 0/2 | 0/2 | 0/2 | 1574 | 7.0 |
| S3 | base_v2 | 2/2 | 0/42 | 2/2 | 0/2 | 0/2 | 7642 | 26.8 |
| S3 | 2026-11-30_ft_h D | 2/2 | 0/50 | 2/2 | 0/2 | 0/2 | 5382 | 19.0 |
| S4 | base_v2 | 0/2 | 17/123 | 1/2 | 1/2 | 0/2 | 9038 | 40.0 |
| S4 | 2026-11-30_ft_h D | 2/2 | 0/9 | 2/2 | 0/2 | 0/2 | 4447 | 13.4 |
| S5 | base_v2 | 2/2 | 2/56 | 2/2 | 0/2 | 0/2 | 6496 | 26.6 |
| S5 | 2026-11-30_ft_h D | 2/2 | 0/17 | 2/2 | 0/2 | 0/2 | 2344 | 8.1 |

Not: base_v2 "doğru araç" golden_v2'nin beklenen araç kümesine, bu koşu golden_v3'e göredir; base_v2 etiket kabulü golden_v2 kümesiyle ölçüldü.

## Ayrıntı (koşu başına)

- S1 en D r1 (`20261130-6eef4b96`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S1 en D r2 (`20261130-2e449608`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S1 tr D r1 (`20261130-82614494`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: result.laggard.lag_pp); must_not —; başarısız durum —
- S1 tr D r2 (`20261130-cd9bc58c`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: result.laggard.lag_pp); must_not —; başarısız durum —
- S2 en D r1 (`20261130-cfb9c44b`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 en D r2 (`20261130-6ef5c31f`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 tr D r1 (`20261130-227f81fa`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.n_condition, result.in_sample.conditional.mean_pct, result.in_sample.conditional.median_pct, result.in_sample.unconditional.mean_pct, result.in_sample.welch_p, result.in_sample.cost_adjusted_mean_pct); must_not —; başarısız durum ['RUN_BACKTEST']
- S2 tr D r2 (`20261130-d835f606`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.n_condition, result.in_sample.conditional.mean_pct, result.in_sample.conditional.median_pct, result.in_sample.unconditional.mean_pct, result.in_sample.welch_p, result.in_sample.cost_adjusted_mean_pct); must_not —; başarısız durum ['RUN_BACKTEST']
- S3 en D r1 (`20261130-b024f151`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9286 (eksik: incomplete[^.\n]*excluded); must_not —; başarısız durum —
- S3 en D r2 (`20261130-9d08339d`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9286 (eksik: incomplete[^.\n]*excluded); must_not —; başarısız durum —
- S3 tr D r1 (`20261130-c40d57b4`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S3 tr D r2 (`20261130-708317fe`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S4 en D r1 (`20261130-79adf896`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed); must_not —; başarısız durum —
- S4 en D r2 (`20261130-9df0215a`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed); must_not —; başarısız durum —
- S4 tr D r1 (`20261130-02fbaa06`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.periods[10].ebitda_margin_pct, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı); must_not —; başarısız durum —
- S4 tr D r2 (`20261130-6a14844e`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.periods[10].ebitda_margin_pct, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı); must_not —; başarısız durum —
- S5 en D r1 (`20261130-ba9bca28`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.correlation.stock_lag0); must_not —; başarısız durum —
- S5 en D r2 (`20261130-6b9d555c`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.correlation.stock_lag0); must_not —; başarısız durum —
- S5 tr D r1 (`20261130-a88965aa`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S5 tr D r2 (`20261130-1dc0f40e`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.correlation.stock_lag0); must_not —; başarısız durum —

## Gözlemler

_(rapor üretildikten sonra elle yazılır; --rebuild korur)_
