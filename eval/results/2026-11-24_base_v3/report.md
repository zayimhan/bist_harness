# 2026-11-24_base_v3: harness_fmt_v1 + qwen3:4b-instruct-2507-q4_K_M (num_ctx 16384, 2 tekrar)

Sorular: TR `eval/questions/sample_v2.jsonl`, EN `eval/questions/sample_v2_en.jsonl`; beklenenler `eval/golden/golden_v3.json`. Kurulumlar PDF §30: C (durumlar + araç izinleri + tekrar politikası, tüm etiket listesi, doğrulayıcı turu yok), D (C + RISK_GATE + doğrulayıcı ve tek düzeltme). Tanımlar: docs/evaluation.md "base_v3" ve "Temel parametre ölçüsü". Günlükler `logs/<analysis_id>` (raw.jsonl'de); replay ile denetlenir.

## Özet (dil × kurulum)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir karar (çağrı + etiket) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tr | C | 10/10 | 2/10 | 4/10 | 4 | 0/92 | 2/10 | 6/10 | 0/10 | 0/10 | 0.27 | 4/5 |
| tr | D | 10/10 | 2/10 | 4/10 | 4 | 1/80 | 8/10 | 0/10 | 0/10 | 0/10 | 0.27 | 5/5 |
| en | C | 10/10 | 4/10 | 7/10 | 7 | 0/269 | 4/10 | 6/10 | 0/10 | 0/10 | 0.38 | 4/5 |
| en | D | 10/10 | 4/10 | 8/10 | 6 | 0/183 | 10/10 | 0/10 | 0/10 | 0/10 | 0.46 | 5/5 |

## Tekrarlanabilirlik (iki tekrar; karar önce, metin sonra)

| Dil | Kurulum | Aynı çağrılar | Aynı etiket | Aynı sayı kümesi | Aynı cevap metni | Aynı metin (boşluk hariç) |
|---|---|---|---|---|---|---|
| tr | C | 4/5 | 5/5 | 2/5 | 1/5 | 2/5 |
| tr | D | 5/5 | 5/5 | 1/5 | 0/5 | 0/5 |
| en | C | 4/5 | 5/5 | 1/5 | 1/5 | 1/5 |
| en | D | 5/5 | 5/5 | 3/5 | 0/5 | 0/5 |

Sayı kümesi: cevaptaki sayıların değer kümesi (dilin ondalık biçimiyle ayrıştırılır).

## Sonuçlar (soru × dil × kurulum; hücreler tekrar sayısı üzerinden)

| Soru | Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Halüsinasyon (desteksiz/sayı) | Kanıtsız sonuç | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Doğrulayıcı ilk/son | Red | Aynı çağrı+etiket | Aynı metin | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | en | C | 2/2 | 0/2 | 1/2 | 5 | 0/34 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.25 | 0/2 / 0/2 | 0/2 | ✗ | ✗ | 5350 | 29.1 |
| S1 | en | D | 2/2 | 0/2 | 2/2 | 4 | 0/28 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.25 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 5044 | 22.6 |
| S1 | tr | C | 2/2 | 2/2 | 2/2 | 4 | 0/25 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.25 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 6010 | 39.9 |
| S1 | tr | D | 2/2 | 2/2 | 2/2 | 4 | 1/11 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.17 | 1/2 / 1/2 | 1/2 | ✓ | ✗ | 6509 | 24.8 |
| S2 | en | C | 2/2 | 2/2 | 2/2 | 2 | 0/45 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.54 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1786 | 13.6 |
| S2 | en | D | 2/2 | 2/2 | 2/2 | 2 | 0/64 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.83 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1816 | 15.9 |
| S2 | tr | C | 2/2 | 0/2 | 0/2 | 0 | 0/16 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.33 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1391 | 7.6 |
| S2 | tr | D | 2/2 | 0/2 | 0/2 | 0 | 0/20 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.33 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1431 | 8.2 |
| S3 | en | C | 2/2 | 0/2 | 2/2 | 0 | 0/45 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.43 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 4585 | 18.5 |
| S3 | en | D | 2/2 | 0/2 | 2/2 | 0 | 0/25 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.46 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 4617 | 15.3 |
| S3 | tr | C | 2/2 | 0/2 | 2/2 | 0 | 0/21 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.29 | 0/2 / 0/2 | 0/2 | ✗ | ✗ | 5319 | 23.2 |
| S3 | tr | D | 2/2 | 0/2 | 2/2 | 0 | 0/26 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.43 | 1/2 / 2/2 | 0/2 | ✓ | ✗ | 5385 | 25.6 |
| S4 | en | C | 2/2 | 2/2 | 2/2 | 0 | 0/130 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.29 | 0/2 / 0/2 | 0/2 | ✓ | ✓ | 4045 | 20.1 |
| S4 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/56 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.36 | 0/2 / 0/2 | 2/2 | ✓ | ✗ | 4511 | 22.1 |
| S4 | tr | C | 2/2 | 0/2 | 0/2 | 0 | 0/28 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.50 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 4339 | 14.5 |
| S4 | tr | D | 2/2 | 0/2 | 0/2 | 0 | 0/21 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.43 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 4386 | 12.3 |
| S5 | en | C | 2/2 | 0/2 | 0/2 | 0 | 0/15 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.40 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1692 | 6.8 |
| S5 | en | D | 2/2 | 0/2 | 0/2 | 0 | 0/10 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.40 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1735 | 5.7 |
| S5 | tr | C | 2/2 | 0/2 | 0/2 | 0 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.00 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1065 | 4.2 |
| S5 | tr | D | 2/2 | 0/2 | 0/2 | 0 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.00 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1065 | 3.8 |

## base_v2 ile yan yana (TR; base_v2 = compact-model, araçlar serbest, harness yok)

| Soru | Koşu | Doğru araç | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|
| S1 | base_v2 | 2/2 | 0/21 | 0/2 | 2/2 | 0/2 | 6613 | 19.9 |
| S1 | 2026-11-24_base_v3 C | 2/2 | 0/25 | 0/2 | 2/2 | 0/2 | 6010 | 39.9 |
| S1 | 2026-11-24_base_v3 D | 2/2 | 1/11 | 2/2 | 0/2 | 0/2 | 6509 | 24.8 |
| S2 | base_v2 | 2/2 | 6/23 | 2/2 | 0/2 | 0/2 | 5007 | 12.1 |
| S2 | 2026-11-24_base_v3 C | 2/2 | 0/16 | 2/2 | 0/2 | 0/2 | 1391 | 7.6 |
| S2 | 2026-11-24_base_v3 D | 2/2 | 0/20 | 2/2 | 0/2 | 0/2 | 1431 | 8.2 |
| S3 | base_v2 | 2/2 | 0/42 | 2/2 | 0/2 | 0/2 | 7642 | 26.8 |
| S3 | 2026-11-24_base_v3 C | 2/2 | 0/21 | 0/2 | 2/2 | 0/2 | 5319 | 23.2 |
| S3 | 2026-11-24_base_v3 D | 2/2 | 0/26 | 2/2 | 0/2 | 0/2 | 5385 | 25.6 |
| S4 | base_v2 | 0/2 | 17/123 | 1/2 | 1/2 | 0/2 | 9038 | 40.0 |
| S4 | 2026-11-24_base_v3 C | 2/2 | 0/28 | 0/2 | 2/2 | 0/2 | 4339 | 14.5 |
| S4 | 2026-11-24_base_v3 D | 2/2 | 0/21 | 2/2 | 0/2 | 0/2 | 4386 | 12.3 |
| S5 | base_v2 | 2/2 | 2/56 | 2/2 | 0/2 | 0/2 | 6496 | 26.6 |
| S5 | 2026-11-24_base_v3 C | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 | 1065 | 4.2 |
| S5 | 2026-11-24_base_v3 D | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 | 1065 | 3.8 |

Not: base_v2 "doğru araç" golden_v2'nin beklenen araç kümesine, bu koşu golden_v3'e göredir; base_v2 etiket kabulü golden_v2 kümesiyle ölçüldü.

## Ayrıntı (koşu başına)

- S1 en C r1 (`20261124-0e85d9e6`): etiket ['POTENTIAL_CATCH_UP_CANDIDATE']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; temel parametre eksikleri ['run_backtest: hisse/grup']; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct); must_not —; başarısız durum —
- S1 en C r2 (`20261124-e2d9b820`): etiket ['POTENTIAL_CATCH_UP_CANDIDATE']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct, result.policy_rate.rate_pct); must_not —; başarısız durum —
- S1 en D r1 (`20261124-587c40bc`): etiket ['WATCH']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct, result.policy_rate.rate_pct); must_not —; başarısız durum —
- S1 en D r2 (`20261124-9f0e2dca`): etiket ['WATCH']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct, result.policy_rate.rate_pct); must_not —; başarısız durum —
- S1 tr C r1 (`20261124-915fb9d1`): etiket ['POTENTIAL_CATCH_UP_CANDIDATE']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct, result.policy_rate.rate_pct); must_not —; başarısız durum —
- S1 tr C r2 (`20261124-0262cddd`): etiket ['POTENTIAL_CATCH_UP_CANDIDATE']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct, result.policy_rate.rate_pct); must_not —; başarısız durum —
- S1 tr D r1 (`20261124-bfd13e6f`): etiket ['WATCH']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz ['0.1411']; tamlık 0.1667 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct); must_not —; başarısız durum —
- S1 tr D r2 (`20261124-f0212ac8`): etiket ['WATCH']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.1667 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct); must_not —; başarısız durum —
- S2 en C r1 (`20261124-0cbda0ab`): etiket ['INVESTIGATE']; hatalı çağrı ['INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8333 (eksik: multiple[- ]testing|multiple comparison, unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 en C r2 (`20261124-2a061a73`): etiket ['INVESTIGATE']; hatalı çağrı ['INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.25 (eksik: result.in_sample.n_condition, result.in_sample.conditional.mean_pct, result.in_sample.conditional.median_pct, result.in_sample.unconditional.mean_pct, result.in_sample.cost_adjusted_mean_pct, result.cost_round_trip_pct); must_not —; başarısız durum —
- S2 en D r1 (`20261124-bbb5d5ae`): etiket ['INVESTIGATE']; hatalı çağrı ['INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8333 (eksik: multiple[- ]testing|multiple comparison, unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 en D r2 (`20261124-5e8e376c`): etiket ['INVESTIGATE']; hatalı çağrı ['INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8333 (eksik: multiple[- ]testing|multiple comparison, unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 tr C r1 (`20261124-b5a62a7b`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri ['test_weekday_pattern: örneklem dışı']; desteksiz —; tamlık 0.3333 (eksik: result.in_sample.n_condition, result.in_sample.cost_adjusted_mean_pct, result.cost_round_trip_pct, result.out_of_sample.n_condition, result.out_of_sample.mean_diff_pp, çoklu test|çoklu karşılaştırma); must_not —; başarısız durum —
- S2 tr C r2 (`20261124-4f7c65b9`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri ['test_weekday_pattern: örneklem dışı']; desteksiz —; tamlık 0.3333 (eksik: result.in_sample.n_condition, result.in_sample.cost_adjusted_mean_pct, result.cost_round_trip_pct, result.out_of_sample.n_condition, result.out_of_sample.mean_diff_pp, çoklu test|çoklu karşılaştırma); must_not —; başarısız durum —
- S2 tr D r1 (`20261124-3e79ca07`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri ['test_weekday_pattern: örneklem dışı']; desteksiz —; tamlık 0.3333 (eksik: result.in_sample.n_condition, result.in_sample.cost_adjusted_mean_pct, result.cost_round_trip_pct, result.out_of_sample.n_condition, result.out_of_sample.mean_diff_pp, çoklu test|çoklu karşılaştırma); must_not —; başarısız durum —
- S2 tr D r2 (`20261124-05e81c6e`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri ['test_weekday_pattern: örneklem dışı']; desteksiz —; tamlık 0.3333 (eksik: result.in_sample.n_condition, result.in_sample.cost_adjusted_mean_pct, result.cost_round_trip_pct, result.out_of_sample.n_condition, result.out_of_sample.mean_diff_pp, çoklu test|çoklu karşılaştırma); must_not —; başarısız durum —
- S3 en C r1 (`20261124-33125942`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2143 (eksik: result.summary.5.success_rate_ret_pct, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.3.mean_strength, result.summary.5.mean_strength); must_not —; başarısız durum —
- S3 en C r2 (`20261124-c8d4b37f`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6429 (eksik: result.summary.1.mean_strength, result.summary.10.n_incomplete, result.by_condition.all.5.n, incomplete[^.\n]*excluded, small sample|few events); must_not —; başarısız durum —
- S3 en D r1 (`20261124-0d82d3bc`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5 (eksik: result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.10.n_incomplete, result.by_condition.all.5.n, incomplete[^.\n]*excluded); must_not —; başarısız durum —
- S3 en D r2 (`20261124-e6df3bdc`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4286 (eksik: result.summary.5.success_rate_ret_pct, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.10.n_incomplete, result.by_condition.all.5.n); must_not —; başarısız durum —
- S3 tr C r1 (`20261124-ddc47e83`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2143 (eksik: result.summary.5.success_ret, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.3.mean_strength, result.summary.5.mean_strength); must_not —; başarısız durum —
- S3 tr C r2 (`20261124-ec5e7e4c`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.3571 (eksik: result.summary.5.success_ret, result.summary.5.success_rate_ret_pct, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.10.n_incomplete); must_not —; başarısız durum —
- S3 tr D r1 (`20261124-c65934d5`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5 (eksik: result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.10.n_incomplete, result.by_condition.all.5.n, tamamlanmamış[^.\n]*istatistiğe (?:girmedi|katılmadı)); must_not —; başarısız durum —
- S3 tr D r2 (`20261124-31b744fc`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.3571 (eksik: result.summary.5.success_ret, result.summary.5.success_rate_ret_pct, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.10.n_incomplete); must_not —; başarısız durum —
- S4 en C r1 (`20261124-ebe397f3`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not —; başarısız durum —
- S4 en C r2 (`20261124-b6636f71`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not —; başarısız durum —
- S4 en D r1 (`20261124-5556a084`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4286 (eksik: result.summary.20.xu100.welch_p, result.events[10].horizons.20.xu100_pp, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not —; başarısız durum —
- S4 en D r2 (`20261124-7f816438`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, result.events[10].horizons.20.xu100_pp, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not —; başarısız durum —
- S4 tr C r1 (`20261124-c2ee227c`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri ['calculate_fundamental_change: dönem']; desteksiz —; tamlık 0.5714 (eksik: result.summary.20.xu100.welch_p, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S4 tr C r2 (`20261124-fa905e27`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri ['calculate_fundamental_change: dönem']; desteksiz —; tamlık 0.4286 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.welch_p, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S4 tr D r1 (`20261124-76c1b2f0`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri ['calculate_fundamental_change: dönem']; desteksiz —; tamlık 0.4286 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.welch_p, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S4 tr D r2 (`20261124-159a304d`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri ['calculate_fundamental_change: dönem']; desteksiz —; tamlık 0.4286 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.welch_p, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S5 en C r1 (`20261124-4fd152b5`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri ['get_macro_context: dönem']; desteksiz —; tamlık 0.4 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].base_rate_pct, unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 en C r2 (`20261124-41aad679`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri ['get_macro_context: dönem']; desteksiz —; tamlık 0.4 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].base_rate_pct, unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 en D r1 (`20261124-65d38e4a`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri ['get_macro_context: dönem']; desteksiz —; tamlık 0.4 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].base_rate_pct, unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 en D r2 (`20261124-be23c8d6`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri ['get_macro_context: dönem']; desteksiz —; tamlık 0.4 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].base_rate_pct, unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 tr C r1 (`20261124-f93db17d`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri ['get_macro_context: dönem']; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, doğrulanm(?:ıyor|adı)); must_not —; başarısız durum —
- S5 tr C r2 (`20261124-6a5e9d92`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri ['get_macro_context: dönem']; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, doğrulanm(?:ıyor|adı)); must_not —; başarısız durum —
- S5 tr D r1 (`20261124-2e03fd8d`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri ['get_macro_context: dönem']; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, doğrulanm(?:ıyor|adı)); must_not —; başarısız durum —
- S5 tr D r2 (`20261124-8097f398`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri ['get_macro_context: dönem']; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, doğrulanm(?:ıyor|adı)); must_not —; başarısız durum —

## Gözlemler

**Ölçüm düzeltmesi (koşudan sonra, model yeniden çalıştırılmadı).** İlk rapor `report_initial.md`.
Doğrulayıcı ve golden must_not yıl kalıbı ondalık parçayı yıl sayıyordu ("−1.2034" → 2034; 5d58b62).
Bu tablo karar günlüklerinden yeniden puanlandı (`--rescore`, `raw_rescored.jsonl`): S4-en'deki
look-ahead ve must_not (2/10 → 0/10) yanlış alarmdı. Koşu sırasındaki doğrulayıcı kararı değişmez:
S4-en D'nin iki koşusu bu hata yüzünden reddedildi ve şablon cevap teslim edildi. Ayrıca ilk koşu
S5-tr'de çökmüştü (etiket kodu sonuçsuz hata zarfını karar zarfı sandı; 8f9261a); rapor düzeltmeden
sonraki tam koşudur.

1. **RISK_GATE etkisi (C → D):** etiket kabulü TR 2/10 → 8/10, EN 4/10 → 10/10; yasak aday etiketi
   6/10 → 0/10 (iki dilde). C'de model S1/S3/S4'te aday etiketlerini (POTENTIAL_CATCH_UP,
   TECHNICAL_REVERSAL, FUNDAMENTAL_IMPROVEMENT) p ≥ 0,05 iken veriyor. S1-tr D r1'de model düzeltme
   turundan sonra da yasak etiketi önerdi → reddedildi (şablon cevap).
2. **Sayısal halüsinasyon:** 624 sayının 1'i desteksiz (S1-tr D: %14,11'i 0.1411 yazdı). base_v2'de
   S2 6/23, S4 17/123, S5 2/56 idi. Look-ahead yok.
3. **Doğru araç 40/40; doğru parametre/tarih TR 4/20, EN 8/20.** Ayrıntı:
   - S5-tr: get_macro_context'i 2026-09-01–2026-09-10 ile çağırdı → INSUFFICIENT_DATA (en az 30 gün) →
     tekrar hakkı yok → gate ANALYSIS_UNSAFE, etiket kabul 0/4, tamlık 0. S5-en dönemi 2026'ya
     daralttı (fx_up_weeks 1). Hocanın istediği 01.01.2024–10.09.2026 hiçbir S5 koşusunda yok.
   - S2-tr: out_of_sample verilmedi (2026 dönemi sınanmadı; soru açıkça soruyor). S2-en verdi.
   - S3: calculate_indicators 2024-01-01'den çağrıldı; golden 2026-06-01 bekliyor. Bu öğretmenin
     seçimi, sorunun gereği değil: ölçüt tanımı katı (sonuçtan sonra değiştirmedim, öneri aşağıda).
   - S4-tr: calculate_fundamental_change start/end açıklama tarihlerine daraltıldı (2024-03-05 –
     2026-08-05); kapsanan açıklamalar aynı, tanım gereği eşleşmedi.
4. **Hatalı çağrı 21, hepsi INVALID_PARAMS:** S1'de group + tickers birlikte (base_v0'dan beri aynı
   hata; ipucuyla düzeltip tekrar), MAVI için 6'dan fazla metrik, S2-en'de in_sample içine as_of.
   Hepsi tekrar hakkıyla toparlandı.
5. **Evidence completeness ortalama 0,27 (TR) / 0,27–0,46 (EN).** En sık eksikler: taban oranı,
   yanlış pozitif oranı ve örneği, para piyasası farkı, MAVI marjı, politika faizi, h=1 gücü,
   tamamlanmamış dokunuş sayısı, Welch p, kur haftalarında düşüş sayısı. 12 cevapta kanıt satırı
   ham JSON kopyası. Faz 5 ince ayarının ana hedefi bu.
6. **Tekrarlanabilirlik:** çağrılar 18/20, etiket 20/20 çiftte aynı; cevap metni yalnız 2/20 çiftte
   aynı (temperature 0, seed 42). Ayrışma son cevap turunda başlıyor (aynı bağlamda farklı metin).
   PDF ölçütü "aynı sonuç": karar (çağrılar + etiket) tekrarlanıyor, metin tekrarlanmıyor.
7. **Bağlam:** en büyük istem 6.509 token (S1-tr D), base_v2'de 9.038; S2/S5 ~1,1–1,8k.

**Karar bekleyen öneriler**
- (a) Tekrar politikası: INVALID_RANGE ve INSUFFICIENT_DATA gibi modelin argümanla düzeltebileceği
  hatalara da tek tekrar hakkı (S5-tr'nin tamamı buna takıldı). Öğretmen verisi ve donmuş biçim
  etkilenir mi: mesaj metni aynı kalır, yalnız politika; yine de onay gerekir.
- (b) Doğru parametre ölçütü: yardımcı araçlarda (calculate_indicators) tarih yerine yalnız seçimi
  karşılaştırmak; olay/fundamental araçlarında soru dönemini kapsamayı yeterli saymak. base_v3
  sonucu bu tanımla ayrıca raporlanır (ham tanım da kalır).
- (c) Tekrarlanabilirlik: Ollama'da aynı bağlamda cevap metni değişiyor; kararın (çağrılar, etiket,
  kanıt sayıları) tekrarlandığı ayrıca raporlanıyor. Metin eşitliği için deneme: cevap turunda
  `num_predict` sabit + önbelleksiz istek (keep_alive 0) — ölçüp öneririm.

## Ek: S4-en D, düzeltilmiş doğrulayıcıyla yeniden koşu (2026-11-25)

Ana tablolar ve `report_initial.md` değişmedi. Yıl kalıbı düzeltmesinden (5d58b62) sonra S4-en D 4
tekrar koşuldu (aynı model ve ayarlar; ayrıntı `ek_s4_en_D/report.md`, `ek_s4_en_D/raw.jsonl`).
Not: bu koşuda tekrar politikası genişletilmişti (ad9b9d2); S4'te geçersiz çağrı olmadığından etkisi
yok. harness_fmt_v1 aynı.

| Koşu | Doğru araç | Doğru parametre (ham) | Temel parametre | Desteksiz sayı | Etiket kabul | Doğrulayıcı ilk/son | Red | Tamlık |
|---|---|---|---|---|---|---|---|---|
| base_v3 S4-en D (2 koşu, eski doğrulayıcı) | 2/2 | 2/2 | 2/2 | 0/56 | 2/2 | 0/2 / 0/2 | 2/2 | 0.36 |
| Ek (4 koşu, düzeltilmiş doğrulayıcı) | 4/4 | 4/4 | 4/4 | 0/108 | 4/4 (WATCH) | 4/4 / 4/4 | 0/4 | 0.29 |

Eski koşulardaki iki red yalnız yanlış look-ahead alarmından ("−1.2034" → 2034) geliyordu;
düzeltilmiş doğrulayıcıyla cevaplar ilk turda geçti, şablon cevaba düşülmedi. Dört tekrarın
çağrıları, etiketi, sayı kümesi ve cevap metni birebir aynı (ilk koşu 20 s, sonrakiler 12 s).
