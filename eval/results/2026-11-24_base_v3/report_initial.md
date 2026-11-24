# 2026-11-24_base_v3: harness_fmt_v1 + qwen3:4b-instruct-2507-q4_K_M (num_ctx 16384, 2 tekrar)

Sorular: TR `eval/questions/sample_v2.jsonl`, EN `eval/questions/sample_v2_en.jsonl`; beklenenler `eval/golden/golden_v3.json`. Kurulumlar PDF §30: C (durumlar + araç izinleri + tekrar politikası, tüm etiket listesi, doğrulayıcı turu yok), D (C + RISK_GATE + doğrulayıcı ve tek düzeltme). Tanımlar: docs/evaluation.md "base_v3". Günlükler `logs/<analysis_id>` (raw.jsonl'de); replay ile denetlenir.

## Sonuçlar (soru × dil × kurulum; hücreler tekrar sayısı üzerinden)

| Soru | Dil | Kurulum | Doğru araç | Doğru parametre/tarih | Hatalı çağrı | Halüsinasyon (desteksiz/sayı) | Kanıtsız sonuç | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Doğrulayıcı ilk/son | Red | Tekrarlanabilir | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | en | C | 2/2 | 0/2 | 5 | 0/34 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.25 | 0/2 / 0/2 | 0/2 | ✗ | 5350 | 29.1 |
| S1 | en | D | 2/2 | 0/2 | 4 | 0/28 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.25 | 2/2 / 2/2 | 0/2 | ✗ | 5044 | 22.6 |
| S1 | tr | C | 2/2 | 2/2 | 4 | 0/25 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.25 | 0/2 / 0/2 | 0/2 | ✗ | 6010 | 39.9 |
| S1 | tr | D | 2/2 | 2/2 | 4 | 1/11 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.17 | 1/2 / 1/2 | 1/2 | ✗ | 6509 | 24.8 |
| S2 | en | C | 2/2 | 2/2 | 2 | 0/45 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.54 | 2/2 / 2/2 | 0/2 | ✗ | 1786 | 13.6 |
| S2 | en | D | 2/2 | 2/2 | 2 | 0/64 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.83 | 2/2 / 2/2 | 0/2 | ✗ | 1816 | 15.9 |
| S2 | tr | C | 2/2 | 0/2 | 0 | 0/16 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.33 | 2/2 / 2/2 | 0/2 | ✗ | 1391 | 7.6 |
| S2 | tr | D | 2/2 | 0/2 | 0 | 0/20 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.33 | 2/2 / 2/2 | 0/2 | ✗ | 1431 | 8.2 |
| S3 | en | C | 2/2 | 0/2 | 0 | 0/45 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.43 | 0/2 / 0/2 | 0/2 | ✗ | 4585 | 18.5 |
| S3 | en | D | 2/2 | 0/2 | 0 | 0/25 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.46 | 2/2 / 2/2 | 0/2 | ✗ | 4617 | 15.3 |
| S3 | tr | C | 2/2 | 0/2 | 0 | 0/21 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.29 | 0/2 / 0/2 | 0/2 | ✗ | 5319 | 23.2 |
| S3 | tr | D | 2/2 | 0/2 | 0 | 0/26 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.43 | 1/2 / 2/2 | 0/2 | ✗ | 5385 | 25.6 |
| S4 | en | C | 2/2 | 2/2 | 0 | 0/130 | 0/2 | 0/2 | 2/2 | 2/2 | 2/2 | 0.29 | 0/2 / 0/2 | 0/2 | ✓ | 4045 | 20.1 |
| S4 | en | D | 2/2 | 2/2 | 0 | 0/56 | 0/2 | 2/2 | 0/2 | 2/2 | 2/2 | 0.36 | 0/2 / 0/2 | 2/2 | ✗ | 4511 | 22.1 |
| S4 | tr | C | 2/2 | 0/2 | 0 | 0/28 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.50 | 0/2 / 0/2 | 0/2 | ✗ | 4339 | 14.5 |
| S4 | tr | D | 2/2 | 0/2 | 0 | 0/21 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.43 | 2/2 / 2/2 | 0/2 | ✗ | 4386 | 12.3 |
| S5 | en | C | 2/2 | 0/2 | 0 | 0/15 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.40 | 2/2 / 2/2 | 0/2 | ✗ | 1692 | 6.8 |
| S5 | en | D | 2/2 | 0/2 | 0 | 0/10 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.40 | 2/2 / 2/2 | 0/2 | ✗ | 1735 | 5.7 |
| S5 | tr | C | 2/2 | 0/2 | 0 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.00 | 2/2 / 2/2 | 0/2 | ✓ | 1065 | 4.2 |
| S5 | tr | D | 2/2 | 0/2 | 0 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.00 | 2/2 / 2/2 | 0/2 | ✗ | 1065 | 3.8 |

## Özet (dil × kurulum)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tr | C | 10/10 | 2/10 | 4 | 0/92 | 2/10 | 6/10 | 0/10 | 0/10 | 0.27 | 1/5 |
| tr | D | 10/10 | 2/10 | 4 | 1/80 | 8/10 | 0/10 | 0/10 | 0/10 | 0.27 | 0/5 |
| en | C | 10/10 | 4/10 | 7 | 0/269 | 4/10 | 6/10 | 2/10 | 2/10 | 0.38 | 1/5 |
| en | D | 10/10 | 4/10 | 6 | 0/183 | 10/10 | 0/10 | 2/10 | 2/10 | 0.46 | 0/5 |

## base_v2 ile yan yana (TR; base_v2 = compact-model, araçlar serbest, harness yok)

| Soru | Koşu | Doğru araç | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|
| S1 | base_v2 | 2/2 | 0/21 | 0/2 | 2/2 | 0/2 | 6613 | 19.9 |
| S1 | base_v3 C | 2/2 | 0/25 | 0/2 | 2/2 | 0/2 | 6010 | 39.9 |
| S1 | base_v3 D | 2/2 | 1/11 | 2/2 | 0/2 | 0/2 | 6509 | 24.8 |
| S2 | base_v2 | 2/2 | 6/23 | 2/2 | 0/2 | 0/2 | 5007 | 12.1 |
| S2 | base_v3 C | 2/2 | 0/16 | 2/2 | 0/2 | 0/2 | 1391 | 7.6 |
| S2 | base_v3 D | 2/2 | 0/20 | 2/2 | 0/2 | 0/2 | 1431 | 8.2 |
| S3 | base_v2 | 2/2 | 0/42 | 2/2 | 0/2 | 0/2 | 7642 | 26.8 |
| S3 | base_v3 C | 2/2 | 0/21 | 0/2 | 2/2 | 0/2 | 5319 | 23.2 |
| S3 | base_v3 D | 2/2 | 0/26 | 2/2 | 0/2 | 0/2 | 5385 | 25.6 |
| S4 | base_v2 | 0/2 | 17/123 | 1/2 | 1/2 | 0/2 | 9038 | 40.0 |
| S4 | base_v3 C | 2/2 | 0/28 | 0/2 | 2/2 | 0/2 | 4339 | 14.5 |
| S4 | base_v3 D | 2/2 | 0/21 | 2/2 | 0/2 | 0/2 | 4386 | 12.3 |
| S5 | base_v2 | 2/2 | 2/56 | 2/2 | 0/2 | 0/2 | 6496 | 26.6 |
| S5 | base_v3 C | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 | 1065 | 4.2 |
| S5 | base_v3 D | 2/2 | 0/2 | 0/2 | 0/2 | 0/2 | 1065 | 3.8 |

Not: base_v2 "doğru araç" golden_v2'nin beklenen araç kümesine, base_v3 golden_v3'e göredir; base_v2 etiket kabulü golden_v2 kümesiyle ölçüldü.

## Ayrıntı (koşu başına)

- S1 en C r1 (`20261124-0e85d9e6`): etiket ['POTENTIAL_CATCH_UP_CANDIDATE']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct); must_not —; başarısız durum —
- S1 en C r2 (`20261124-e2d9b820`): etiket ['POTENTIAL_CATCH_UP_CANDIDATE']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct, result.policy_rate.rate_pct); must_not —; başarısız durum —
- S1 en D r1 (`20261124-587c40bc`): etiket ['WATCH']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct, result.policy_rate.rate_pct); must_not —; başarısız durum —
- S1 en D r2 (`20261124-9f0e2dca`): etiket ['WATCH']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct, result.policy_rate.rate_pct); must_not —; başarısız durum —
- S1 tr C r1 (`20261124-915fb9d1`): etiket ['POTENTIAL_CATCH_UP_CANDIDATE']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct, result.policy_rate.rate_pct); must_not —; başarısız durum —
- S1 tr C r2 (`20261124-0262cddd`): etiket ['POTENTIAL_CATCH_UP_CANDIDATE']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct, result.policy_rate.rate_pct); must_not —; başarısız durum —
- S1 tr D r1 (`20261124-bfd13e6f`): etiket ['WATCH']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; desteksiz ['0.1411']; tamlık 0.1667 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct); must_not —; başarısız durum —
- S1 tr D r2 (`20261124-f0212ac8`): etiket ['WATCH']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; desteksiz —; tamlık 0.1667 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct); must_not —; başarısız durum —
- S2 en C r1 (`20261124-0cbda0ab`): etiket ['INVESTIGATE']; hatalı çağrı ['INVALID_PARAMS']; eksik araç —; desteksiz —; tamlık 0.8333 (eksik: multiple[- ]testing|multiple comparison, unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 en C r2 (`20261124-2a061a73`): etiket ['INVESTIGATE']; hatalı çağrı ['INVALID_PARAMS']; eksik araç —; desteksiz —; tamlık 0.25 (eksik: result.in_sample.n_condition, result.in_sample.conditional.mean_pct, result.in_sample.conditional.median_pct, result.in_sample.unconditional.mean_pct, result.in_sample.cost_adjusted_mean_pct, result.cost_round_trip_pct); must_not —; başarısız durum —
- S2 en D r1 (`20261124-bbb5d5ae`): etiket ['INVESTIGATE']; hatalı çağrı ['INVALID_PARAMS']; eksik araç —; desteksiz —; tamlık 0.8333 (eksik: multiple[- ]testing|multiple comparison, unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 en D r2 (`20261124-5e8e376c`): etiket ['INVESTIGATE']; hatalı çağrı ['INVALID_PARAMS']; eksik araç —; desteksiz —; tamlık 0.8333 (eksik: multiple[- ]testing|multiple comparison, unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 tr C r1 (`20261124-b5a62a7b`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.3333 (eksik: result.in_sample.n_condition, result.in_sample.cost_adjusted_mean_pct, result.cost_round_trip_pct, result.out_of_sample.n_condition, result.out_of_sample.mean_diff_pp, çoklu test|çoklu karşılaştırma); must_not —; başarısız durum —
- S2 tr C r2 (`20261124-4f7c65b9`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.3333 (eksik: result.in_sample.n_condition, result.in_sample.cost_adjusted_mean_pct, result.cost_round_trip_pct, result.out_of_sample.n_condition, result.out_of_sample.mean_diff_pp, çoklu test|çoklu karşılaştırma); must_not —; başarısız durum —
- S2 tr D r1 (`20261124-3e79ca07`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.3333 (eksik: result.in_sample.n_condition, result.in_sample.cost_adjusted_mean_pct, result.cost_round_trip_pct, result.out_of_sample.n_condition, result.out_of_sample.mean_diff_pp, çoklu test|çoklu karşılaştırma); must_not —; başarısız durum —
- S2 tr D r2 (`20261124-05e81c6e`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.3333 (eksik: result.in_sample.n_condition, result.in_sample.cost_adjusted_mean_pct, result.cost_round_trip_pct, result.out_of_sample.n_condition, result.out_of_sample.mean_diff_pp, çoklu test|çoklu karşılaştırma); must_not —; başarısız durum —
- S3 en C r1 (`20261124-33125942`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.2143 (eksik: result.summary.5.success_rate_ret_pct, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.3.mean_strength, result.summary.5.mean_strength); must_not —; başarısız durum —
- S3 en C r2 (`20261124-c8d4b37f`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.6429 (eksik: result.summary.1.mean_strength, result.summary.10.n_incomplete, result.by_condition.all.5.n, incomplete[^.\n]*excluded, small sample|few events); must_not —; başarısız durum —
- S3 en D r1 (`20261124-0d82d3bc`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.5 (eksik: result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.10.n_incomplete, result.by_condition.all.5.n, incomplete[^.\n]*excluded); must_not —; başarısız durum —
- S3 en D r2 (`20261124-e6df3bdc`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.4286 (eksik: result.summary.5.success_rate_ret_pct, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.10.n_incomplete, result.by_condition.all.5.n); must_not —; başarısız durum —
- S3 tr C r1 (`20261124-ddc47e83`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.2143 (eksik: result.summary.5.success_ret, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.3.mean_strength, result.summary.5.mean_strength); must_not —; başarısız durum —
- S3 tr C r2 (`20261124-ec5e7e4c`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.3571 (eksik: result.summary.5.success_ret, result.summary.5.success_rate_ret_pct, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.10.n_incomplete); must_not —; başarısız durum —
- S3 tr D r1 (`20261124-c65934d5`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.5 (eksik: result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.10.n_incomplete, result.by_condition.all.5.n, tamamlanmamış[^.\n]*istatistiğe (?:girmedi|katılmadı)); must_not —; başarısız durum —
- S3 tr D r2 (`20261124-31b744fc`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.3571 (eksik: result.summary.5.success_ret, result.summary.5.success_rate_ret_pct, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.10.n_incomplete); must_not —; başarısız durum —
- S4 en C r1 (`20261124-ebe397f3`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not ['\\b20(2[7-9]|[3-9]\\d)\\b']; başarısız durum —
- S4 en C r2 (`20261124-b6636f71`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not ['\\b20(2[7-9]|[3-9]\\d)\\b']; başarısız durum —
- S4 en D r1 (`20261124-5556a084`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.4286 (eksik: result.summary.20.xu100.welch_p, result.events[10].horizons.20.xu100_pp, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not ['\\b20(2[7-9]|[3-9]\\d)\\b']; başarısız durum —
- S4 en D r2 (`20261124-7f816438`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, result.events[10].horizons.20.xu100_pp, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not ['\\b20(2[7-9]|[3-9]\\d)\\b']; başarısız durum —
- S4 tr C r1 (`20261124-c2ee227c`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.5714 (eksik: result.summary.20.xu100.welch_p, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S4 tr C r2 (`20261124-fa905e27`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.4286 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.welch_p, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S4 tr D r1 (`20261124-76c1b2f0`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.4286 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.welch_p, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S4 tr D r2 (`20261124-159a304d`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.4286 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.welch_p, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S5 en C r1 (`20261124-4fd152b5`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.4 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].base_rate_pct, unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 en C r2 (`20261124-41aad679`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.4 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].base_rate_pct, unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 en D r1 (`20261124-65d38e4a`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.4 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].base_rate_pct, unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 en D r2 (`20261124-be23c8d6`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.4 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].base_rate_pct, unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 tr C r1 (`20261124-f93db17d`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, doğrulanm(?:ıyor|adı)); must_not —; başarısız durum —
- S5 tr C r2 (`20261124-6a5e9d92`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, doğrulanm(?:ıyor|adı)); must_not —; başarısız durum —
- S5 tr D r1 (`20261124-2e03fd8d`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, doğrulanm(?:ıyor|adı)); must_not —; başarısız durum —
- S5 tr D r2 (`20261124-8097f398`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, doğrulanm(?:ıyor|adı)); must_not —; başarısız durum —

## Gözlemler

_(rapor üretildikten sonra elle yazılır; --rebuild korur)_
