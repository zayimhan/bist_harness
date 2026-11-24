# 2026-11-25_base_v4: harness_fmt_v2 + qwen3:4b-instruct-2507-q4_K_M (num_ctx 16384, 2 tekrar)

Sorular: TR `eval/questions/sample_v2.jsonl`, EN `eval/questions/sample_v2_en.jsonl`; beklenenler `eval/golden/golden_v3.json`. Kurulumlar PDF §30: C (durumlar + araç izinleri + tekrar politikası, tüm etiket listesi, doğrulayıcı turu yok), D (C + RISK_GATE + doğrulayıcı ve tek düzeltme). Tanımlar: docs/evaluation.md "base_v3" ve "Temel parametre ölçüsü". Günlükler `logs/<analysis_id>` (raw.jsonl'de); replay ile denetlenir.

## Özet (dil × kurulum)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir karar (çağrı + etiket) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tr | C | 8/10 | 6/10 | 8/10 | 10 | 2/136 | 2/10 | 4/10 | 0/10 | 0/10 | 0.25 | 5/5 |
| tr | D | 8/10 | 6/10 | 8/10 | 10 | 0/194 | 8/10 | 0/10 | 0/10 | 0/10 | 0.41 | 5/5 |
| en | C | 10/10 | 8/10 | 10/10 | 6 | 0/237 | 4/10 | 6/10 | 0/10 | 0/10 | 0.32 | 4/5 |
| en | D | 10/10 | 8/10 | 10/10 | 6 | 0/199 | 10/10 | 0/10 | 0/10 | 0/10 | 0.33 | 5/5 |

## Tekrarlanabilirlik (iki tekrar; karar önce, metin sonra)

| Dil | Kurulum | Aynı çağrılar | Aynı etiket | Aynı sayı kümesi | Aynı cevap metni | Aynı metin (boşluk hariç) |
|---|---|---|---|---|---|---|
| tr | C | 5/5 | 5/5 | 1/5 | 0/5 | 0/5 |
| tr | D | 5/5 | 5/5 | 1/5 | 1/5 | 1/5 |
| en | C | 5/5 | 4/5 | 4/5 | 3/5 | 3/5 |
| en | D | 5/5 | 5/5 | 1/5 | 0/5 | 0/5 |

Sayı kümesi: cevaptaki sayıların değer kümesi (dilin ondalık biçimiyle ayrıştırılır).

## Sonuçlar (soru × dil × kurulum; hücreler tekrar sayısı üzerinden)

| Soru | Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Halüsinasyon (desteksiz/sayı) | Kanıtsız sonuç | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Doğrulayıcı ilk/son | Red | Aynı çağrı+etiket | Aynı metin | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | en | C | 2/2 | 2/2 | 2/2 | 6 | 0/34 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.33 | 0/2 / 0/2 | 0/2 | ✓ | ✓ | 6761 | 31.9 |
| S1 | en | D | 2/2 | 2/2 | 2/2 | 6 | 0/21 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.29 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 6809 | 23.9 |
| S1 | tr | C | 0/2 | 0/2 | 0/2 | 10 | 0/0 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.04 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 5359 | 38.4 |
| S1 | tr | D | 0/2 | 0/2 | 0/2 | 10 | 0/5 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.08 | 0/2 / 1/2 | 1/2 | ✓ | ✗ | 5452 | 28.1 |
| S2 | en | C | 2/2 | 2/2 | 2/2 | 0 | 0/16 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.33 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1599 | 6.8 |
| S2 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/19 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.33 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1629 | 7.0 |
| S2 | tr | C | 2/2 | 2/2 | 2/2 | 0 | 2/33 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.42 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 1901 | 11.1 |
| S2 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/33 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.42 | 0/2 / 2/2 | 0/2 | ✓ | ✗ | 2421 | 18.8 |
| S3 | en | C | 2/2 | 0/2 | 2/2 | 0 | 0/29 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.43 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 4762 | 19.1 |
| S3 | en | D | 2/2 | 0/2 | 2/2 | 0 | 0/9 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.54 | 0/2 / 2/2 | 0/2 | ✓ | ✗ | 5109 | 21.9 |
| S3 | tr | C | 2/2 | 0/2 | 2/2 | 0 | 0/40 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.32 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 5501 | 25.8 |
| S3 | tr | D | 2/2 | 0/2 | 2/2 | 0 | 0/27 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.32 | 1/2 / 2/2 | 0/2 | ✓ | ✗ | 6031 | 25.1 |
| S4 | en | C | 2/2 | 2/2 | 2/2 | 0 | 0/130 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.29 | 0/2 / 0/2 | 0/2 | ✓ | ✓ | 4156 | 19.5 |
| S4 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/130 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.29 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 4189 | 17.6 |
| S4 | tr | C | 2/2 | 2/2 | 2/2 | 0 | 0/41 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.29 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 4469 | 15.7 |
| S4 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/23 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.43 | 1/2 / 2/2 | 0/2 | ✓ | ✗ | 4884 | 16.3 |
| S5 | en | C | 2/2 | 2/2 | 2/2 | 0 | 0/28 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.20 | 2/2 / 2/2 | 0/2 | ✗ | ✗ | 1761 | 8.1 |
| S5 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/20 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.20 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1804 | 6.6 |
| S5 | tr | C | 2/2 | 2/2 | 2/2 | 0 | 0/22 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.20 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 2257 | 8.8 |
| S5 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/106 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.80 | 0/2 / 2/2 | 0/2 | ✓ | ✓ | 3740 | 62.2 |

## 2026-11-24_base_v3 ile yan yana (aynı sorular, aynı ayarlar)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir karar (çağrı + etiket) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-24_base_v3 tr | C | 10/10 | 2/10 | 4/10 | 4 | 0/92 | 2/10 | 6/10 | 0/10 | 0/10 | 0.27 | 4/5 |
| 2026-11-24_base_v3 tr | D | 10/10 | 2/10 | 4/10 | 4 | 1/80 | 8/10 | 0/10 | 0/10 | 0/10 | 0.27 | 5/5 |
| 2026-11-24_base_v3 en | C | 10/10 | 4/10 | 7/10 | 7 | 0/269 | 4/10 | 6/10 | 0/10 | 0/10 | 0.38 | 4/5 |
| 2026-11-24_base_v3 en | D | 10/10 | 4/10 | 8/10 | 6 | 0/183 | 10/10 | 0/10 | 0/10 | 0/10 | 0.46 | 5/5 |
| 2026-11-25_base_v4 tr | C | 8/10 | 6/10 | 8/10 | 10 | 2/136 | 2/10 | 4/10 | 0/10 | 0/10 | 0.25 | 5/5 |
| 2026-11-25_base_v4 tr | D | 8/10 | 6/10 | 8/10 | 10 | 0/194 | 8/10 | 0/10 | 0/10 | 0/10 | 0.41 | 5/5 |
| 2026-11-25_base_v4 en | C | 10/10 | 8/10 | 10/10 | 6 | 0/237 | 4/10 | 6/10 | 0/10 | 0/10 | 0.32 | 4/5 |
| 2026-11-25_base_v4 en | D | 10/10 | 8/10 | 10/10 | 6 | 0/199 | 10/10 | 0/10 | 0/10 | 0/10 | 0.33 | 5/5 |

### Soru başına temel parametre ve etiket kabul

| Soru | Dil | Kurulum | Temel parametre (2026-11-24_base_v3) | Temel parametre (2026-11-25_base_v4) | Etiket kabul (2026-11-24_base_v3) | Etiket kabul (2026-11-25_base_v4) | Tamlık (2026-11-24_base_v3) | Tamlık (2026-11-25_base_v4) |
|---|---|---|---|---|---|---|---|---|
| S1 | en | C | 1/2 | 2/2 | 0/2 | 0/2 | 0.25 | 0.33 |
| S1 | en | D | 2/2 | 2/2 | 2/2 | 2/2 | 0.25 | 0.29 |
| S1 | tr | C | 2/2 | 0/2 | 0/2 | 0/2 | 0.25 | 0.04 |
| S1 | tr | D | 2/2 | 0/2 | 2/2 | 0/2 | 0.17 | 0.08 |
| S2 | en | C | 2/2 | 2/2 | 2/2 | 2/2 | 0.54 | 0.33 |
| S2 | en | D | 2/2 | 2/2 | 2/2 | 2/2 | 0.83 | 0.33 |
| S2 | tr | C | 0/2 | 2/2 | 2/2 | 2/2 | 0.33 | 0.42 |
| S2 | tr | D | 0/2 | 2/2 | 2/2 | 2/2 | 0.33 | 0.42 |
| S3 | en | C | 2/2 | 2/2 | 0/2 | 0/2 | 0.43 | 0.43 |
| S3 | en | D | 2/2 | 2/2 | 2/2 | 2/2 | 0.46 | 0.54 |
| S3 | tr | C | 2/2 | 2/2 | 0/2 | 0/2 | 0.29 | 0.32 |
| S3 | tr | D | 2/2 | 2/2 | 2/2 | 2/2 | 0.43 | 0.32 |
| S4 | en | C | 2/2 | 2/2 | 0/2 | 0/2 | 0.29 | 0.29 |
| S4 | en | D | 2/2 | 2/2 | 2/2 | 2/2 | 0.36 | 0.29 |
| S4 | tr | C | 0/2 | 2/2 | 0/2 | 0/2 | 0.50 | 0.29 |
| S4 | tr | D | 0/2 | 2/2 | 2/2 | 2/2 | 0.43 | 0.43 |
| S5 | en | C | 0/2 | 2/2 | 2/2 | 2/2 | 0.40 | 0.20 |
| S5 | en | D | 0/2 | 2/2 | 2/2 | 2/2 | 0.40 | 0.20 |
| S5 | tr | C | 0/2 | 2/2 | 0/2 | 0/2 | 0.00 | 0.20 |
| S5 | tr | D | 0/2 | 2/2 | 0/2 | 2/2 | 0.00 | 0.80 |

## base_v2 ile yan yana (TR; base_v2 = compact-model, araçlar serbest, harness yok)

| Soru | Koşu | Doğru araç | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|
| S1 | base_v2 | 2/2 | 0/21 | 0/2 | 2/2 | 0/2 | 6613 | 19.9 |
| S1 | 2026-11-25_base_v4 C | 0/2 | 0/0 | 0/2 | 0/2 | 0/2 | 5359 | 38.4 |
| S1 | 2026-11-25_base_v4 D | 0/2 | 0/5 | 0/2 | 0/2 | 0/2 | 5452 | 28.1 |
| S2 | base_v2 | 2/2 | 6/23 | 2/2 | 0/2 | 0/2 | 5007 | 12.1 |
| S2 | 2026-11-25_base_v4 C | 2/2 | 2/33 | 2/2 | 0/2 | 0/2 | 1901 | 11.1 |
| S2 | 2026-11-25_base_v4 D | 2/2 | 0/33 | 2/2 | 0/2 | 0/2 | 2421 | 18.8 |
| S3 | base_v2 | 2/2 | 0/42 | 2/2 | 0/2 | 0/2 | 7642 | 26.8 |
| S3 | 2026-11-25_base_v4 C | 2/2 | 0/40 | 0/2 | 2/2 | 0/2 | 5501 | 25.8 |
| S3 | 2026-11-25_base_v4 D | 2/2 | 0/27 | 2/2 | 0/2 | 0/2 | 6031 | 25.1 |
| S4 | base_v2 | 0/2 | 17/123 | 1/2 | 1/2 | 0/2 | 9038 | 40.0 |
| S4 | 2026-11-25_base_v4 C | 2/2 | 0/41 | 0/2 | 2/2 | 0/2 | 4469 | 15.7 |
| S4 | 2026-11-25_base_v4 D | 2/2 | 0/23 | 2/2 | 0/2 | 0/2 | 4884 | 16.3 |
| S5 | base_v2 | 2/2 | 2/56 | 2/2 | 0/2 | 0/2 | 6496 | 26.6 |
| S5 | 2026-11-25_base_v4 C | 2/2 | 0/22 | 0/2 | 0/2 | 0/2 | 2257 | 8.8 |
| S5 | 2026-11-25_base_v4 D | 2/2 | 0/106 | 2/2 | 0/2 | 0/2 | 3740 | 62.2 |

Not: base_v2 "doğru araç" golden_v2'nin beklenen araç kümesine, bu koşu golden_v3'e göredir; base_v2 etiket kabulü golden_v2 kümesiyle ölçüldü.

## Ayrıntı (koşu başına)

- S1 en C r1 (`20261125-e34fd887`): etiket ['POTENTIAL_CATCH_UP_CANDIDATE']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.3333 (eksik: result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.policy_rate.rate_pct); must_not —; başarısız durum —
- S1 en C r2 (`20261125-d7903715`): etiket ['POTENTIAL_CATCH_UP_CANDIDATE']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.3333 (eksik: result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.policy_rate.rate_pct); must_not —; başarısız durum —
- S1 en D r1 (`20261125-9b1336b3`): etiket ['WATCH']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct, result.policy_rate.rate_pct); must_not —; başarısız durum —
- S1 en D r2 (`20261125-b4afc0b2`): etiket ['WATCH']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.3333 (eksik: result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.policy_rate.rate_pct, false positive); must_not —; başarısız durum —
- S1 tr C r1 (`20261125-cf780434`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS', 'INVALID_PARAMS', 'INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['rank_sector_relative_strength', 'run_backtest']; temel parametre eksikleri ['rank_sector_relative_strength: çağrı yok', 'run_backtest: çağrı yok']; desteksiz —; tamlık 0.0833 (eksik: result.laggard.lag_pp, result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct); must_not —; başarısız durum ['RUN_SECTOR_RELATIVE_ANALYSIS', 'RUN_BACKTEST']
- S1 tr C r2 (`20261125-c42604c5`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS', 'INVALID_PARAMS', 'INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['rank_sector_relative_strength', 'run_backtest']; temel parametre eksikleri ['rank_sector_relative_strength: çağrı yok', 'run_backtest: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.laggard.lag_pp, result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct); must_not —; başarısız durum ['RUN_SECTOR_RELATIVE_ANALYSIS', 'RUN_BACKTEST']
- S1 tr D r1 (`20261125-4ce70754`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS', 'INVALID_PARAMS', 'INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['rank_sector_relative_strength', 'run_backtest']; temel parametre eksikleri ['rank_sector_relative_strength: çağrı yok', 'run_backtest: çağrı yok']; desteksiz —; tamlık 0.0833 (eksik: result.laggard.lag_pp, result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct); must_not —; başarısız durum ['RUN_SECTOR_RELATIVE_ANALYSIS', 'RUN_BACKTEST']
- S1 tr D r2 (`20261125-562de3ad`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS', 'INVALID_PARAMS', 'INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['rank_sector_relative_strength', 'run_backtest']; temel parametre eksikleri ['rank_sector_relative_strength: çağrı yok', 'run_backtest: çağrı yok']; desteksiz —; tamlık 0.0833 (eksik: result.laggard.lag_pp, result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct); must_not —; başarısız durum ['RUN_SECTOR_RELATIVE_ANALYSIS', 'RUN_BACKTEST']
- S2 en C r1 (`20261125-936195a9`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.3333 (eksik: result.in_sample.n_condition, result.in_sample.conditional.mean_pct, result.in_sample.conditional.median_pct, result.in_sample.unconditional.mean_pct, result.in_sample.cost_adjusted_mean_pct, result.out_of_sample.n_condition); must_not —; başarısız durum —
- S2 en C r2 (`20261125-1a0d8a92`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.3333 (eksik: result.in_sample.n_condition, result.in_sample.conditional.mean_pct, result.in_sample.conditional.median_pct, result.in_sample.unconditional.mean_pct, result.in_sample.cost_adjusted_mean_pct, result.out_of_sample.n_condition); must_not —; başarısız durum —
- S2 en D r1 (`20261125-5b8f351d`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.3333 (eksik: result.in_sample.n_condition, result.in_sample.conditional.mean_pct, result.in_sample.conditional.median_pct, result.in_sample.unconditional.mean_pct, result.in_sample.cost_adjusted_mean_pct, result.cost_round_trip_pct); must_not —; başarısız durum —
- S2 en D r2 (`20261125-b6f87275`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.3333 (eksik: result.in_sample.n_condition, result.in_sample.conditional.mean_pct, result.in_sample.conditional.median_pct, result.in_sample.unconditional.mean_pct, result.in_sample.cost_adjusted_mean_pct, result.out_of_sample.n_condition); must_not —; başarısız durum —
- S2 tr C r1 (`20261125-c5f6b02a`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz ['0.628']; tamlık 0.4167 (eksik: result.in_sample.n_condition, result.in_sample.conditional.median_pct, result.in_sample.cost_adjusted_mean_pct, result.out_of_sample.n_condition, çoklu test|çoklu karşılaştırma, maliyet); must_not —; başarısız durum —
- S2 tr C r2 (`20261125-9c220f99`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz ['0.628']; tamlık 0.4167 (eksik: result.in_sample.n_condition, result.in_sample.conditional.median_pct, result.in_sample.cost_adjusted_mean_pct, result.out_of_sample.n_condition, çoklu test|çoklu karşılaştırma, maliyet); must_not —; başarısız durum —
- S2 tr D r1 (`20261125-72a8d76d`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4167 (eksik: result.in_sample.n_condition, result.in_sample.conditional.median_pct, result.in_sample.cost_adjusted_mean_pct, result.out_of_sample.n_condition, çoklu test|çoklu karşılaştırma, maliyet); must_not —; başarısız durum —
- S2 tr D r2 (`20261125-1aa1b471`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4167 (eksik: result.in_sample.n_condition, result.in_sample.conditional.median_pct, result.in_sample.cost_adjusted_mean_pct, result.out_of_sample.n_condition, çoklu test|çoklu karşılaştırma, maliyet); must_not —; başarısız durum —
- S3 en C r1 (`20261125-d6217b77`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4286 (eksik: result.summary.5.success_rate_ret_pct, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.10.n_incomplete, result.by_condition.all.5.n); must_not —; başarısız durum —
- S3 en C r2 (`20261125-7b8b2a19`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4286 (eksik: result.summary.5.success_rate_ret_pct, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.10.n_incomplete, result.by_condition.all.5.n); must_not —; başarısız durum —
- S3 en D r1 (`20261125-c3f0c041`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.summary.5.base_rate_pct, result.summary.1.mean_strength, result.summary.10.n_incomplete, result.by_condition.all.5.n, incomplete[^.\n]*excluded, small sample|few events); must_not —; başarısız durum —
- S3 en D r2 (`20261125-be02b14f`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5 (eksik: result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.10.n_incomplete, result.by_condition.all.5.n, incomplete[^.\n]*excluded); must_not —; başarısız durum —
- S3 tr C r1 (`20261125-d1947040`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4286 (eksik: result.summary.5.success_ret, result.summary.5.success_rate_ret_pct, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.10.n_incomplete); must_not —; başarısız durum —
- S3 tr C r2 (`20261125-08a1482e`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2143 (eksik: result.summary.5.success_ret, result.summary.5.success_rate_ret_pct, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.3.mean_strength); must_not —; başarısız durum —
- S3 tr D r1 (`20261125-45f1729c`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4286 (eksik: result.summary.5.success_ret, result.summary.5.success_rate_ret_pct, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.10.n_incomplete); must_not —; başarısız durum —
- S3 tr D r2 (`20261125-30a204cd`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2143 (eksik: result.summary.5.success_ret, result.summary.5.success_rate_ret_pct, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.3.mean_strength); must_not —; başarısız durum —
- S4 en C r1 (`20261125-99c9d0e1`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not —; başarısız durum —
- S4 en C r2 (`20261125-2d8e120d`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not —; başarısız durum —
- S4 en D r1 (`20261125-6077f5bf`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not —; başarısız durum —
- S4 en D r2 (`20261125-2188f8ff`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not —; başarısız durum —
- S4 tr C r1 (`20261125-a28b5905`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S4 tr C r2 (`20261125-47ced13a`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S4 tr D r1 (`20261125-992adc2d`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4286 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.welch_p, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S4 tr D r2 (`20261125-c6414bec`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4286 (eksik: result.summary.20.xu100.welch_p, result.events[10].horizons.20.xu100_pp, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S5 en C r1 (`20261125-d7110dd6`): etiket ['REJECT_SIGNAL']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 en C r2 (`20261125-0621c7b7`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 en D r1 (`20261125-13af9fe8`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 en D r2 (`20261125-e4d07919`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 tr C r1 (`20261125-27a91fb1`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2 (eksik: result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, doğrulanm(?:ıyor|adı)); must_not —; başarısız durum —
- S5 tr C r2 (`20261125-9b41e95a`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2 (eksik: result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, doğrulanm(?:ıyor|adı)); must_not —; başarısız durum —
- S5 tr D r1 (`20261125-a5a49c84`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: doğrulanm(?:ıyor|adı)); must_not —; başarısız durum —
- S5 tr D r2 (`20261125-f80de235`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: doğrulanm(?:ıyor|adı)); must_not —; başarısız durum —

## Gözlemler

base_v3 ile aynı model ve ayarlar (num_ctx 16384, temperature 0, seed 42, 2 tekrar, C/D, TR/EN);
farklar yalnız harness_fmt_v2 (durum mesajında sorudan çıkarılan değerler, router örneklem
ayrımı) ve genişletilmiş tekrar politikası (INVALID_RANGE, INSUFFICIENT_DATA). base_v3 değerleri
`raw_rescored.jsonl`'den (aynı ölçüm kodu).

1. **Temel parametre v3 → v4:** TR C 4/10 → 8/10, TR D 4/10 → 8/10, EN C 7/10 → 10/10, EN D 8/10 →
   10/10. Ham ölçü TR 2 → 6, EN 4 → 8. Hedeflenen hatalar giderildi: S5 dönemi (8/8 koşu, TR ve EN
   2024-01-01–2026-09-10), S2-tr örneklem dışı (4/4), S4-tr dönem (4/4). S5-tr D: etiket kabul 0/2 →
   2/2, tamlık 0,00 → 0,80.
2. **Gerileme — S1-tr (4/4 koşu ANALYSIS_UNSAFE):** v2 satırı "Grup: PERAKENDE (BIMAS, MGROS, MAVI)"
   modeli group ile tickers'ı birlikte vermeye itti (base_v0'dan beri bilinen hata). INVALID_PARAMS
   ipucundan sonra model aynı argümanla tekrar etti → REPEATED_ARGUMENTS → durum başarısız. Aynı hata
   run_backtest'te (ayrıca strategy "variant_a"). base_v3'te model bu hatadan toparlanıyordu
   (temel 2/2, D etiket 2/2). S1-en'de görülmedi (2/2). TR temel parametredeki 2 eksik tamamen bu.
3. **RISK_GATE etkisi değişmedi:** yasak aday etiketi C'de TR 4/10, EN 6/10; D'de 0/10. Etiket kabul
   D'de TR 8/10 (yalnız S1-tr eksik), EN 10/10. C'de S5-tr "HOLD" (eylem listesinde yok) yazdı.
4. **Halüsinasyon:** 766 sayının 2'si desteksiz (TR C). Look-ahead ve must_not yok.
5. **Hatalı çağrı:** TR 10 (S1-tr'nin 5 çağrısı × 2; hepsi yukarıdaki grup/tickers), EN 6.
6. **Tamlık:** TR D 0,27 → 0,41, EN D 0,46 → 0,33 (S2-en 0,83 → 0,33; model daha kısa kanıt
   yazdı). Tamlık hâlâ düşük; ince ayar hedefi.
7. **Tekrarlanabilirlik:** çağrılar 20/20, etiket 19/20 aynı; sayı kümesi 7/20, metin 4/20 (cevap
   turu top_k varsayılan; deney `2026-11-25_repro_exp`: top_k 1 ile 6/6).

**Karar bekleyen öneriler**
- (a) v2 durum mesajında grup satırı yalnız grup adını versin: "Grup: PERAKENDE (group parametresi)"
  / "Group: PERAKENDE (use group)"; üye listesi gösterilmesin (üyeler `[HARNESS] SELECT_UNIVERSE`
  satırında zaten var). v2 henüz push edilmedi ve FT verisi üretilmedi; bu düzeltme v2 içinde
  yapılabilir ya da v3 açılır — karar senin.
- (b) Tüm turlarda top_k 1 (tekrarlanabilirlik deneyi).
