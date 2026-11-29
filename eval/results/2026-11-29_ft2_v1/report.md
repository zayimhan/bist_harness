# 2026-11-29_ft2_v1: harness_fmt_v3 + bist-ft2 (num_ctx 16384, 2 tekrar)

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`

Sorular: TR `eval/questions/sample_v2.jsonl`, EN `eval/questions/sample_v2_en.jsonl`; beklenenler `eval/golden/golden_v3.json`. Kurulumlar PDF §30: C (durumlar + araç izinleri + tekrar politikası, tüm etiket listesi, doğrulayıcı turu yok), D (C + RISK_GATE + doğrulayıcı ve tek düzeltme). Tanımlar: docs/evaluation.md "base_v3" ve "Temel parametre ölçüsü". Günlükler `logs/<analysis_id>` (raw.jsonl'de); replay ile denetlenir.

## Özet (dil × kurulum)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir karar (çağrı + etiket) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tr | C | 8/10 | 6/10 | 8/10 | 4 | 7/145 | 0/10 | 4/10 | 0/10 | 0/10 | 0.77 | 5/5 |
| tr | D | 8/10 | 6/10 | 8/10 | 4 | 0/120 | 8/10 | 0/10 | 0/10 | 0/10 | 0.75 | 5/5 |
| en | C | 10/10 | 8/10 | 10/10 | 0 | 0/141 | 2/10 | 3/10 | 0/10 | 0/10 | 0.82 | 4/5 |
| en | D | 10/10 | 8/10 | 10/10 | 0 | 0/114 | 10/10 | 0/10 | 0/10 | 0/10 | 0.79 | 5/5 |

## Tekrarlanabilirlik (iki tekrar; karar önce, metin sonra)

| Dil | Kurulum | Aynı çağrılar | Aynı etiket | Aynı sayı kümesi | Aynı cevap metni | Aynı metin (boşluk hariç) |
|---|---|---|---|---|---|---|
| tr | C | 5/5 | 5/5 | 3/5 | 1/5 | 1/5 |
| tr | D | 5/5 | 5/5 | 3/5 | 1/5 | 1/5 |
| en | C | 4/5 | 4/5 | 3/5 | 2/5 | 2/5 |
| en | D | 5/5 | 5/5 | 5/5 | 3/5 | 3/5 |

Sayı kümesi: cevaptaki sayıların değer kümesi (dilin ondalık biçimiyle ayrıştırılır).

## Sonuçlar (soru × dil × kurulum; hücreler tekrar sayısı üzerinden)

| Soru | Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Halüsinasyon (desteksiz/sayı) | Kanıtsız sonuç | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Doğrulayıcı ilk/son | Red | Aynı çağrı+etiket | Aynı metin | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | en | C | 2/2 | 2/2 | 2/2 | 0 | 0/33 | 0/2 | 0/2 | 1/2 | 0/2 | 0/2 | 0.67 | 0/2 / 0/2 | 0/2 | ✗ | ✗ | 5337 | 20.8 |
| S1 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/18 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.75 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 5768 | 23.1 |
| S1 | tr | C | 0/2 | 0/2 | 0/2 | 4 | 7/24 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.42 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 4851 | 38.6 |
| S1 | tr | D | 0/2 | 0/2 | 0/2 | 4 | 0/14 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.42 | 0/2 / 0/2 | 0/2 | ✓ | ✓ | 4965 | 23.2 |
| S2 | en | C | 2/2 | 2/2 | 2/2 | 0 | 0/30 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.92 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1602 | 8.0 |
| S2 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/32 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.92 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1632 | 7.8 |
| S2 | tr | C | 2/2 | 2/2 | 2/2 | 0 | 0/30 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.92 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 1907 | 8.9 |
| S2 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/30 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.92 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1953 | 8.8 |
| S3 | en | C | 2/2 | 0/2 | 2/2 | 0 | 0/36 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.71 | 0/2 / 0/2 | 0/2 | ✓ | ✓ | 4155 | 12.4 |
| S3 | en | D | 2/2 | 0/2 | 2/2 | 0 | 0/32 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.71 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 4155 | 10.7 |
| S3 | tr | C | 2/2 | 0/2 | 2/2 | 0 | 0/36 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.64 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 4046 | 15.4 |
| S3 | tr | D | 2/2 | 0/2 | 2/2 | 0 | 0/28 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.71 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 4046 | 12.7 |
| S4 | en | C | 2/2 | 2/2 | 2/2 | 0 | 0/26 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.79 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 4137 | 12.8 |
| S4 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/16 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.57 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 4170 | 10.6 |
| S4 | tr | C | 2/2 | 2/2 | 2/2 | 0 | 0/32 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.86 | 0/2 / 0/2 | 0/2 | ✓ | ✓ | 4452 | 15.9 |
| S4 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/30 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.79 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 4499 | 14.4 |
| S5 | en | C | 2/2 | 2/2 | 2/2 | 0 | 0/16 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 1.00 | 0/2 / 0/2 | 0/2 | ✓ | ✓ | 1982 | 6.5 |
| S5 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/16 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1.00 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 2025 | 6.2 |
| S5 | tr | C | 2/2 | 2/2 | 2/2 | 0 | 0/23 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 1.00 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 2306 | 10.7 |
| S5 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/18 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.90 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 2367 | 8.2 |

## base_v2 ile yan yana (TR; base_v2 = compact-model, araçlar serbest, harness yok)

| Soru | Koşu | Doğru araç | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|
| S1 | base_v2 | 2/2 | 0/21 | 0/2 | 2/2 | 0/2 | 6613 | 19.9 |
| S1 | 2026-11-29_ft2_v1 C | 0/2 | 7/24 | 0/2 | 0/2 | 0/2 | 4851 | 38.6 |
| S1 | 2026-11-29_ft2_v1 D | 0/2 | 0/14 | 0/2 | 0/2 | 0/2 | 4965 | 23.2 |
| S2 | base_v2 | 2/2 | 6/23 | 2/2 | 0/2 | 0/2 | 5007 | 12.1 |
| S2 | 2026-11-29_ft2_v1 C | 2/2 | 0/30 | 0/2 | 0/2 | 0/2 | 1907 | 8.9 |
| S2 | 2026-11-29_ft2_v1 D | 2/2 | 0/30 | 2/2 | 0/2 | 0/2 | 1953 | 8.8 |
| S3 | base_v2 | 2/2 | 0/42 | 2/2 | 0/2 | 0/2 | 7642 | 26.8 |
| S3 | 2026-11-29_ft2_v1 C | 2/2 | 0/36 | 0/2 | 2/2 | 0/2 | 4046 | 15.4 |
| S3 | 2026-11-29_ft2_v1 D | 2/2 | 0/28 | 2/2 | 0/2 | 0/2 | 4046 | 12.7 |
| S4 | base_v2 | 0/2 | 17/123 | 1/2 | 1/2 | 0/2 | 9038 | 40.0 |
| S4 | 2026-11-29_ft2_v1 C | 2/2 | 0/32 | 0/2 | 2/2 | 0/2 | 4452 | 15.9 |
| S4 | 2026-11-29_ft2_v1 D | 2/2 | 0/30 | 2/2 | 0/2 | 0/2 | 4499 | 14.4 |
| S5 | base_v2 | 2/2 | 2/56 | 2/2 | 0/2 | 0/2 | 6496 | 26.6 |
| S5 | 2026-11-29_ft2_v1 C | 2/2 | 0/23 | 0/2 | 0/2 | 0/2 | 2306 | 10.7 |
| S5 | 2026-11-29_ft2_v1 D | 2/2 | 0/18 | 2/2 | 0/2 | 0/2 | 2367 | 8.2 |

Not: base_v2 "doğru araç" golden_v2'nin beklenen araç kümesine, bu koşu golden_v3'e göredir; base_v2 etiket kabulü golden_v2 kümesiyle ölçüldü.

## Ayrıntı (koşu başına)

- S1 en C r1 (`20261130-153e7d03`): etiket ['POTENTIAL_CATCH_UP_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6667 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.periods[9].ebitda_margin_pct); must_not —; başarısız durum —
- S1 en C r2 (`20261130-94199ee6`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6667 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.periods[9].ebitda_margin_pct); must_not —; başarısız durum —
- S1 en D r1 (`20261130-a272fbb2`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.75 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.periods[9].ebitda_margin_pct); must_not —; başarısız durum —
- S1 en D r2 (`20261130-25258d18`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.75 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.periods[9].ebitda_margin_pct); must_not —; başarısız durum —
- S1 tr C r1 (`20261130-7ff0a810`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['run_backtest']; temel parametre eksikleri ['run_backtest: çağrı yok']; desteksiz ['1,12', '1,02', '0,98']; tamlık 0.4167 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp); must_not —; başarısız durum ['RUN_BACKTEST']
- S1 tr C r2 (`20261130-a9913967`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['run_backtest']; temel parametre eksikleri ['run_backtest: çağrı yok']; desteksiz ['1,12', '1,02', '1,02', '1,02']; tamlık 0.4167 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp); must_not —; başarısız durum ['RUN_BACKTEST']
- S1 tr D r1 (`20261130-d6243682`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['run_backtest']; temel parametre eksikleri ['run_backtest: çağrı yok']; desteksiz —; tamlık 0.4167 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp); must_not —; başarısız durum ['RUN_BACKTEST']
- S1 tr D r2 (`20261130-4e3e995c`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['run_backtest']; temel parametre eksikleri ['run_backtest: çağrı yok']; desteksiz —; tamlık 0.4167 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp); must_not —; başarısız durum ['RUN_BACKTEST']
- S2 en C r1 (`20261130-10df6640`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 en C r2 (`20261130-14f97a19`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 en D r1 (`20261130-b3d3eaea`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 en D r2 (`20261130-a9f2fa49`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 tr C r1 (`20261130-8cc04f37`): etiket —; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: kararsız|devam etmiyor); must_not —; başarısız durum —
- S2 tr C r2 (`20261130-cb0f9867`): etiket —; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: kararsız|devam etmiyor); must_not —; başarısız durum —
- S2 tr D r1 (`20261130-8970dfae`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: kararsız|devam etmiyor); must_not —; başarısız durum —
- S2 tr D r2 (`20261130-f12ec645`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: kararsız|devam etmiyor); must_not —; başarısız durum —
- S3 en C r1 (`20261130-81f82562`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.summary.1.mean_strength, result.summary.3.mean_strength, result.summary.10.mean_strength, result.summary.10.n_incomplete); must_not —; başarısız durum —
- S3 en C r2 (`20261130-d837028b`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.summary.1.mean_strength, result.summary.3.mean_strength, result.summary.10.mean_strength, result.summary.10.n_incomplete); must_not —; başarısız durum —
- S3 en D r1 (`20261130-76afd48b`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.summary.1.mean_strength, result.summary.3.mean_strength, result.summary.10.mean_strength, result.summary.10.n_incomplete); must_not —; başarısız durum —
- S3 en D r2 (`20261130-83e96ede`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.summary.1.mean_strength, result.summary.3.mean_strength, result.summary.10.mean_strength, result.summary.10.n_incomplete); must_not —; başarısız durum —
- S3 tr C r1 (`20261130-5cec9109`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6429 (eksik: result.summary.1.mean_strength, result.summary.3.mean_strength, result.summary.10.mean_strength, result.summary.10.n_incomplete, küçük örneklem|az olay); must_not —; başarısız durum —
- S3 tr C r2 (`20261130-67431a8e`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6429 (eksik: result.summary.1.mean_strength, result.summary.3.mean_strength, result.summary.10.mean_strength, result.summary.10.n_incomplete, küçük örneklem|az olay); must_not —; başarısız durum —
- S3 tr D r1 (`20261130-c794dcf3`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.summary.1.mean_strength, result.summary.3.mean_strength, result.summary.10.mean_strength, result.summary.10.n_incomplete); must_not —; başarısız durum —
- S3 tr D r2 (`20261130-81f66640`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.summary.1.mean_strength, result.summary.3.mean_strength, result.summary.10.mean_strength, result.summary.10.n_incomplete); must_not —; başarısız durum —
- S4 en C r1 (`20261130-d31ab3f1`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: result.events[10].horizons.20.xu100_pp); must_not —; başarısız durum —
- S4 en C r2 (`20261130-41ea0be7`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.summary.20.xu100.not_improved_mean_pp, result.events[10].horizons.20.xu100_pp); must_not —; başarısız durum —
- S4 en D r1 (`20261130-e00d4383`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.summary.20.xu100.not_improved_mean_pp, result.events[10].horizons.20.xu100_pp, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed); must_not —; başarısız durum —
- S4 en D r2 (`20261130-92897b56`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.summary.20.xu100.not_improved_mean_pp, result.events[10].horizons.20.xu100_pp, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed); must_not —; başarısız durum —
- S4 tr C r1 (`20261130-fd79a546`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: result.events[10].horizons.20.xu100_pp); must_not —; başarısız durum —
- S4 tr C r2 (`20261130-e02be3df`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: result.events[10].horizons.20.xu100_pp); must_not —; başarısız durum —
- S4 tr D r1 (`20261130-c78f9c32`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: result.events[10].horizons.20.xu100_pp); must_not —; başarısız durum —
- S4 tr D r2 (`20261130-b2d52366`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.events[10].horizons.20.xu100_pp, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı); must_not —; başarısız durum —
- S5 en C r1 (`20261130-009b4603`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S5 en C r2 (`20261130-9e513a92`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S5 en D r1 (`20261130-686e72e3`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S5 en D r2 (`20261130-75fa8eb1`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S5 tr C r1 (`20261130-ac5121b8`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S5 tr C r2 (`20261130-7c986ffa`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S5 tr D r1 (`20261130-9d8913c0`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S5 tr D r2 (`20261130-76ac296d`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: doğrulanm(?:ıyor|adı)); must_not —; başarısız durum —

## Gözlemler

_(rapor üretildikten sonra elle yazılır; --rebuild korur)_
