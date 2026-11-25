# 2026-11-25_base_v5: harness_fmt_v2 + qwen3:4b-instruct-2507-q4_K_M (num_ctx 16384, 2 tekrar)

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`

Sorular: TR `eval/questions/sample_v2.jsonl`, EN `eval/questions/sample_v2_en.jsonl`; beklenenler `eval/golden/golden_v3.json`. Kurulumlar PDF §30: C (durumlar + araç izinleri + tekrar politikası, tüm etiket listesi, doğrulayıcı turu yok), D (C + RISK_GATE + doğrulayıcı ve tek düzeltme). Tanımlar: docs/evaluation.md "base_v3" ve "Temel parametre ölçüsü". Günlükler `logs/<analysis_id>` (raw.jsonl'de); replay ile denetlenir.

## Özet (dil × kurulum)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir karar (çağrı + etiket) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tr | C | 10/10 | 8/10 | 10/10 | 4 | 2/158 | 2/10 | 6/10 | 0/10 | 0/10 | 0.29 | 5/5 |
| tr | D | 10/10 | 8/10 | 10/10 | 4 | 0/201 | 10/10 | 0/10 | 0/10 | 0/10 | 0.43 | 5/5 |
| en | C | 8/10 | 6/10 | 8/10 | 6 | 0/231 | 4/10 | 4/10 | 0/10 | 0/10 | 0.28 | 4/5 |
| en | D | 8/10 | 6/10 | 8/10 | 6 | 0/190 | 8/10 | 0/10 | 0/10 | 0/10 | 0.30 | 5/5 |

## Tekrarlanabilirlik (iki tekrar; karar önce, metin sonra)

| Dil | Kurulum | Aynı çağrılar | Aynı etiket | Aynı sayı kümesi | Aynı cevap metni | Aynı metin (boşluk hariç) |
|---|---|---|---|---|---|---|
| tr | C | 5/5 | 5/5 | 1/5 | 0/5 | 0/5 |
| tr | D | 5/5 | 5/5 | 2/5 | 1/5 | 1/5 |
| en | C | 5/5 | 4/5 | 4/5 | 2/5 | 2/5 |
| en | D | 5/5 | 5/5 | 2/5 | 1/5 | 1/5 |

Sayı kümesi: cevaptaki sayıların değer kümesi (dilin ondalık biçimiyle ayrıştırılır).

## Sonuçlar (soru × dil × kurulum; hücreler tekrar sayısı üzerinden)

| Soru | Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Halüsinasyon (desteksiz/sayı) | Kanıtsız sonuç | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Doğrulayıcı ilk/son | Red | Aynı çağrı+etiket | Aynı metin | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | en | C | 0/2 | 0/2 | 0/2 | 6 | 0/28 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.17 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 5158 | 26.5 |
| S1 | en | D | 0/2 | 0/2 | 0/2 | 6 | 0/12 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.17 | 0/2 / 2/2 | 0/2 | ✓ | ✓ | 5274 | 25.6 |
| S1 | tr | C | 2/2 | 2/2 | 2/2 | 4 | 0/22 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.25 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 7042 | 41.9 |
| S1 | tr | D | 2/2 | 2/2 | 2/2 | 4 | 0/12 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.17 | 0/2 / 0/2 | 2/2 | ✓ | ✗ | 7592 | 36.5 |
| S2 | en | C | 2/2 | 2/2 | 2/2 | 0 | 0/16 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.33 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1599 | 6.7 |
| S2 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/19 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.33 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1629 | 7.0 |
| S2 | tr | C | 2/2 | 2/2 | 2/2 | 0 | 2/33 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.42 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 1901 | 10.9 |
| S2 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/33 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.42 | 0/2 / 2/2 | 0/2 | ✓ | ✗ | 2421 | 18.6 |
| S3 | en | C | 2/2 | 0/2 | 2/2 | 0 | 0/29 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.43 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 4762 | 18.6 |
| S3 | en | D | 2/2 | 0/2 | 2/2 | 0 | 0/9 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.54 | 0/2 / 2/2 | 0/2 | ✓ | ✗ | 5109 | 21.4 |
| S3 | tr | C | 2/2 | 0/2 | 2/2 | 0 | 0/40 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.32 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 5501 | 25.2 |
| S3 | tr | D | 2/2 | 0/2 | 2/2 | 0 | 0/27 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.32 | 1/2 / 2/2 | 0/2 | ✓ | ✗ | 6031 | 24.5 |
| S4 | en | C | 2/2 | 2/2 | 2/2 | 0 | 0/130 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.29 | 0/2 / 0/2 | 0/2 | ✓ | ✓ | 4156 | 18.9 |
| S4 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/130 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.29 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 4189 | 17.2 |
| S4 | tr | C | 2/2 | 2/2 | 2/2 | 0 | 0/41 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.29 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 4469 | 15.3 |
| S4 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/23 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.43 | 1/2 / 2/2 | 0/2 | ✓ | ✗ | 4884 | 15.8 |
| S5 | en | C | 2/2 | 2/2 | 2/2 | 0 | 0/28 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.20 | 2/2 / 2/2 | 0/2 | ✗ | ✗ | 1761 | 8.0 |
| S5 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/20 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.20 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1804 | 6.6 |
| S5 | tr | C | 2/2 | 2/2 | 2/2 | 0 | 0/22 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.20 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 2257 | 8.6 |
| S5 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/106 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.80 | 0/2 / 2/2 | 0/2 | ✓ | ✓ | 3740 | 61.1 |

## 2026-11-25_base_v4 ile yan yana (aynı sorular, aynı ayarlar)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir karar (çağrı + etiket) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-25_base_v4 tr | C | 8/10 | 6/10 | 8/10 | 10 | 2/136 | 2/10 | 4/10 | 0/10 | 0/10 | 0.25 | 5/5 |
| 2026-11-25_base_v4 tr | D | 8/10 | 6/10 | 8/10 | 10 | 0/194 | 8/10 | 0/10 | 0/10 | 0/10 | 0.41 | 5/5 |
| 2026-11-25_base_v4 en | C | 10/10 | 8/10 | 10/10 | 6 | 0/237 | 4/10 | 6/10 | 0/10 | 0/10 | 0.32 | 4/5 |
| 2026-11-25_base_v4 en | D | 10/10 | 8/10 | 10/10 | 6 | 0/199 | 10/10 | 0/10 | 0/10 | 0/10 | 0.33 | 5/5 |
| 2026-11-25_base_v5 tr | C | 10/10 | 8/10 | 10/10 | 4 | 2/158 | 2/10 | 6/10 | 0/10 | 0/10 | 0.29 | 5/5 |
| 2026-11-25_base_v5 tr | D | 10/10 | 8/10 | 10/10 | 4 | 0/201 | 10/10 | 0/10 | 0/10 | 0/10 | 0.43 | 5/5 |
| 2026-11-25_base_v5 en | C | 8/10 | 6/10 | 8/10 | 6 | 0/231 | 4/10 | 4/10 | 0/10 | 0/10 | 0.28 | 4/5 |
| 2026-11-25_base_v5 en | D | 8/10 | 6/10 | 8/10 | 6 | 0/190 | 8/10 | 0/10 | 0/10 | 0/10 | 0.30 | 5/5 |

### Soru başına temel parametre ve etiket kabul

| Soru | Dil | Kurulum | Temel parametre (2026-11-25_base_v4) | Temel parametre (2026-11-25_base_v5) | Etiket kabul (2026-11-25_base_v4) | Etiket kabul (2026-11-25_base_v5) | Tamlık (2026-11-25_base_v4) | Tamlık (2026-11-25_base_v5) |
|---|---|---|---|---|---|---|---|---|
| S1 | en | C | 2/2 | 0/2 | 0/2 | 0/2 | 0.33 | 0.17 |
| S1 | en | D | 2/2 | 0/2 | 2/2 | 0/2 | 0.29 | 0.17 |
| S1 | tr | C | 0/2 | 2/2 | 0/2 | 0/2 | 0.04 | 0.25 |
| S1 | tr | D | 0/2 | 2/2 | 0/2 | 2/2 | 0.08 | 0.17 |
| S2 | en | C | 2/2 | 2/2 | 2/2 | 2/2 | 0.33 | 0.33 |
| S2 | en | D | 2/2 | 2/2 | 2/2 | 2/2 | 0.33 | 0.33 |
| S2 | tr | C | 2/2 | 2/2 | 2/2 | 2/2 | 0.42 | 0.42 |
| S2 | tr | D | 2/2 | 2/2 | 2/2 | 2/2 | 0.42 | 0.42 |
| S3 | en | C | 2/2 | 2/2 | 0/2 | 0/2 | 0.43 | 0.43 |
| S3 | en | D | 2/2 | 2/2 | 2/2 | 2/2 | 0.54 | 0.54 |
| S3 | tr | C | 2/2 | 2/2 | 0/2 | 0/2 | 0.32 | 0.32 |
| S3 | tr | D | 2/2 | 2/2 | 2/2 | 2/2 | 0.32 | 0.32 |
| S4 | en | C | 2/2 | 2/2 | 0/2 | 0/2 | 0.29 | 0.29 |
| S4 | en | D | 2/2 | 2/2 | 2/2 | 2/2 | 0.29 | 0.29 |
| S4 | tr | C | 2/2 | 2/2 | 0/2 | 0/2 | 0.29 | 0.29 |
| S4 | tr | D | 2/2 | 2/2 | 2/2 | 2/2 | 0.43 | 0.43 |
| S5 | en | C | 2/2 | 2/2 | 2/2 | 2/2 | 0.20 | 0.20 |
| S5 | en | D | 2/2 | 2/2 | 2/2 | 2/2 | 0.20 | 0.20 |
| S5 | tr | C | 2/2 | 2/2 | 0/2 | 0/2 | 0.20 | 0.20 |
| S5 | tr | D | 2/2 | 2/2 | 2/2 | 2/2 | 0.80 | 0.80 |

## base_v2 ile yan yana (TR; base_v2 = compact-model, araçlar serbest, harness yok)

| Soru | Koşu | Doğru araç | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|
| S1 | base_v2 | 2/2 | 0/21 | 0/2 | 2/2 | 0/2 | 6613 | 19.9 |
| S1 | 2026-11-25_base_v5 C | 2/2 | 0/22 | 0/2 | 2/2 | 0/2 | 7042 | 41.9 |
| S1 | 2026-11-25_base_v5 D | 2/2 | 0/12 | 2/2 | 0/2 | 0/2 | 7592 | 36.5 |
| S2 | base_v2 | 2/2 | 6/23 | 2/2 | 0/2 | 0/2 | 5007 | 12.1 |
| S2 | 2026-11-25_base_v5 C | 2/2 | 2/33 | 2/2 | 0/2 | 0/2 | 1901 | 10.9 |
| S2 | 2026-11-25_base_v5 D | 2/2 | 0/33 | 2/2 | 0/2 | 0/2 | 2421 | 18.6 |
| S3 | base_v2 | 2/2 | 0/42 | 2/2 | 0/2 | 0/2 | 7642 | 26.8 |
| S3 | 2026-11-25_base_v5 C | 2/2 | 0/40 | 0/2 | 2/2 | 0/2 | 5501 | 25.2 |
| S3 | 2026-11-25_base_v5 D | 2/2 | 0/27 | 2/2 | 0/2 | 0/2 | 6031 | 24.5 |
| S4 | base_v2 | 0/2 | 17/123 | 1/2 | 1/2 | 0/2 | 9038 | 40.0 |
| S4 | 2026-11-25_base_v5 C | 2/2 | 0/41 | 0/2 | 2/2 | 0/2 | 4469 | 15.3 |
| S4 | 2026-11-25_base_v5 D | 2/2 | 0/23 | 2/2 | 0/2 | 0/2 | 4884 | 15.8 |
| S5 | base_v2 | 2/2 | 2/56 | 2/2 | 0/2 | 0/2 | 6496 | 26.6 |
| S5 | 2026-11-25_base_v5 C | 2/2 | 0/22 | 0/2 | 0/2 | 0/2 | 2257 | 8.6 |
| S5 | 2026-11-25_base_v5 D | 2/2 | 0/106 | 2/2 | 0/2 | 0/2 | 3740 | 61.1 |

Not: base_v2 "doğru araç" golden_v2'nin beklenen araç kümesine, bu koşu golden_v3'e göredir; base_v2 etiket kabulü golden_v2 kümesiyle ölçüldü.

## Ayrıntı (koşu başına)

- S1 en C r1 (`20261125-fd749b28`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç ['run_backtest']; temel parametre eksikleri ['run_backtest: çağrı yok']; desteksiz —; tamlık 0.1667 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp); must_not —; başarısız durum ['RUN_BACKTEST']
- S1 en C r2 (`20261125-7c9ce04e`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç ['run_backtest']; temel parametre eksikleri ['run_backtest: çağrı yok']; desteksiz —; tamlık 0.1667 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp); must_not —; başarısız durum ['RUN_BACKTEST']
- S1 en D r1 (`20261125-038a7a4a`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç ['run_backtest']; temel parametre eksikleri ['run_backtest: çağrı yok']; desteksiz —; tamlık 0.1667 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp); must_not —; başarısız durum ['RUN_BACKTEST']
- S1 en D r2 (`20261125-954563e1`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç ['run_backtest']; temel parametre eksikleri ['run_backtest: çağrı yok']; desteksiz —; tamlık 0.1667 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp); must_not —; başarısız durum ['RUN_BACKTEST']
- S1 tr C r1 (`20261125-0d8ee346`): etiket ['POTENTIAL_CATCH_UP_CANDIDATE']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct, result.policy_rate.rate_pct); must_not —; başarısız durum —
- S1 tr C r2 (`20261125-122376bd`): etiket ['POTENTIAL_CATCH_UP_CANDIDATE']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct, result.policy_rate.rate_pct); must_not —; başarısız durum —
- S1 tr D r1 (`20261125-075a0e0f`): etiket ['WATCH']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.1667 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct); must_not —; başarısız durum —
- S1 tr D r2 (`20261125-065b26b7`): etiket ['WATCH']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.1667 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct); must_not —; başarısız durum —
- S2 en C r1 (`20261125-9cb0fc57`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.3333 (eksik: result.in_sample.n_condition, result.in_sample.conditional.mean_pct, result.in_sample.conditional.median_pct, result.in_sample.unconditional.mean_pct, result.in_sample.cost_adjusted_mean_pct, result.out_of_sample.n_condition); must_not —; başarısız durum —
- S2 en C r2 (`20261125-1b06bc2c`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.3333 (eksik: result.in_sample.n_condition, result.in_sample.conditional.mean_pct, result.in_sample.conditional.median_pct, result.in_sample.unconditional.mean_pct, result.in_sample.cost_adjusted_mean_pct, result.out_of_sample.n_condition); must_not —; başarısız durum —
- S2 en D r1 (`20261125-dfe04e4f`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.3333 (eksik: result.in_sample.n_condition, result.in_sample.conditional.mean_pct, result.in_sample.conditional.median_pct, result.in_sample.unconditional.mean_pct, result.in_sample.cost_adjusted_mean_pct, result.cost_round_trip_pct); must_not —; başarısız durum —
- S2 en D r2 (`20261125-bca16008`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.3333 (eksik: result.in_sample.n_condition, result.in_sample.conditional.mean_pct, result.in_sample.conditional.median_pct, result.in_sample.unconditional.mean_pct, result.in_sample.cost_adjusted_mean_pct, result.out_of_sample.n_condition); must_not —; başarısız durum —
- S2 tr C r1 (`20261125-4e34229a`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz ['0.628']; tamlık 0.4167 (eksik: result.in_sample.n_condition, result.in_sample.conditional.median_pct, result.in_sample.cost_adjusted_mean_pct, result.out_of_sample.n_condition, çoklu test|çoklu karşılaştırma, maliyet); must_not —; başarısız durum —
- S2 tr C r2 (`20261125-19e4d992`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz ['0.628']; tamlık 0.4167 (eksik: result.in_sample.n_condition, result.in_sample.conditional.median_pct, result.in_sample.cost_adjusted_mean_pct, result.out_of_sample.n_condition, çoklu test|çoklu karşılaştırma, maliyet); must_not —; başarısız durum —
- S2 tr D r1 (`20261125-4db8e87c`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4167 (eksik: result.in_sample.n_condition, result.in_sample.conditional.median_pct, result.in_sample.cost_adjusted_mean_pct, result.out_of_sample.n_condition, çoklu test|çoklu karşılaştırma, maliyet); must_not —; başarısız durum —
- S2 tr D r2 (`20261125-49c0543c`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4167 (eksik: result.in_sample.n_condition, result.in_sample.conditional.median_pct, result.in_sample.cost_adjusted_mean_pct, result.out_of_sample.n_condition, çoklu test|çoklu karşılaştırma, maliyet); must_not —; başarısız durum —
- S3 en C r1 (`20261125-213e10c8`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4286 (eksik: result.summary.5.success_rate_ret_pct, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.10.n_incomplete, result.by_condition.all.5.n); must_not —; başarısız durum —
- S3 en C r2 (`20261125-e61a7406`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4286 (eksik: result.summary.5.success_rate_ret_pct, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.10.n_incomplete, result.by_condition.all.5.n); must_not —; başarısız durum —
- S3 en D r1 (`20261125-1325d1ae`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.summary.5.base_rate_pct, result.summary.1.mean_strength, result.summary.10.n_incomplete, result.by_condition.all.5.n, incomplete[^.\n]*excluded, small sample|few events); must_not —; başarısız durum —
- S3 en D r2 (`20261125-00a8ddf5`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5 (eksik: result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.10.n_incomplete, result.by_condition.all.5.n, incomplete[^.\n]*excluded); must_not —; başarısız durum —
- S3 tr C r1 (`20261125-d70f0260`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4286 (eksik: result.summary.5.success_ret, result.summary.5.success_rate_ret_pct, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.10.n_incomplete); must_not —; başarısız durum —
- S3 tr C r2 (`20261125-d710ed9e`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2143 (eksik: result.summary.5.success_ret, result.summary.5.success_rate_ret_pct, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.3.mean_strength); must_not —; başarısız durum —
- S3 tr D r1 (`20261125-a4e38873`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4286 (eksik: result.summary.5.success_ret, result.summary.5.success_rate_ret_pct, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.10.n_incomplete); must_not —; başarısız durum —
- S3 tr D r2 (`20261125-577c50f8`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2143 (eksik: result.summary.5.success_ret, result.summary.5.success_rate_ret_pct, result.summary.5.base_rate_pct, result.summary.5.p_value, result.summary.1.mean_strength, result.summary.3.mean_strength); must_not —; başarısız durum —
- S4 en C r1 (`20261125-ab8c5722`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not —; başarısız durum —
- S4 en C r2 (`20261125-88876d15`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not —; başarısız durum —
- S4 en D r1 (`20261125-11850dfb`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not —; başarısız durum —
- S4 en D r2 (`20261125-5bb0e46b`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not —; başarısız durum —
- S4 tr C r1 (`20261125-cffdfbaa`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S4 tr C r2 (`20261125-864b6a50`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S4 tr D r1 (`20261125-d7f6183b`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4286 (eksik: result.summary.20.xu100.improved_mean_pp, result.summary.20.xu100.welch_p, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S4 tr D r2 (`20261125-0a9f9ae6`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4286 (eksik: result.summary.20.xu100.welch_p, result.events[10].horizons.20.xu100_pp, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S5 en C r1 (`20261125-c4e3bfab`): etiket ['REJECT_SIGNAL']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 en C r2 (`20261125-47a4216a`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 en D r1 (`20261125-c68b3b47`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 en D r2 (`20261125-d9e111fb`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 tr C r1 (`20261125-b8b08ae0`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2 (eksik: result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, doğrulanm(?:ıyor|adı)); must_not —; başarısız durum —
- S5 tr C r2 (`20261125-64e37980`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2 (eksik: result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, doğrulanm(?:ıyor|adı)); must_not —; başarısız durum —
- S5 tr D r1 (`20261125-60af1266`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: doğrulanm(?:ıyor|adı)); must_not —; başarısız durum —
- S5 tr D r2 (`20261125-bbaeaba5`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: doğrulanm(?:ıyor|adı)); must_not —; başarısız durum —

## Gözlemler

**Referans base ölçümü (Faz 7'de FT bununla kıyaslanır).** base_v4'e göre iki değişiklik:
1. **harness_fmt_v2 düzeltmesi:** durum mesajında grup satırı yalnız grup adı ("Grup: PERAKENDE");
   üye listesi yalnız `[HARNESS] SELECT_UNIVERSE` satırında (15a50e3).
2. **top_k 1** tüm turlarda (harness/eval varsayılanı; 9bff2b5).
Diğer her şey aynı (model, num_ctx 16384, temperature 0, seed 42, 2 tekrar, C/D, TR/EN, golden_v3).
Ara düzeltme: ilk koşu bir EN koşusunda "zorunlu durum başarısız" gerekçesinin İngilizcesi eksik
olduğu için çöktü (0ae8487); bu rapor düzeltmeden sonraki tam koşudur.

**v4 → v5 (D kurulumu):** temel parametre TR 8/10 → 10/10, EN 10/10 → 8/10; etiket kabul TR 8/10 →
10/10, EN 10/10 → 8/10; tamlık TR 0,41 → 0,43, EN 0,33 → 0,30; desteksiz sayı 0. Tekrarlanabilir
karar (çağrı + etiket) D'de 10/10 çift; metin 2/10 (bkz. 4).

1. **S1-tr düzeldi** (temel 0/2 → 2/2, D etiket 0/2 → 2/2): grup satırı düzeltmesi hedefine ulaştı.
2. **S1-en geriledi** (4/4 koşu RUN_BACKTEST başarısız → ANALYSIS_UNSAFE): model run_backtest'te
   `group` ile `tickers: ["MAVI"]` verdi, ipucundan sonra tickers'ı çıkarmak yerine ["MAVI", "BIMAS"]
   yaptı. Durum mesajında üye listesi yok; bu modelin kendi eğilimi (base_v0'dan beri). top_k 1
   açgözlü yol iki tekrarda da aynı hatayı seçti; base_v4'te (top_k'sız) S1-en bu hatadan
   toparlanmıştı. Yani karşılıklı dışlayan seçim hatası ve hata sonrası düzeltme zayıf: hatalı
   çağrı olan 8 koşunun 4'ü toparlandı (hepsi INVALID_PARAMS).
3. **Kalan sorunlar (FT hedefleri):** tamlık düşük (D TR 0,43, EN 0,30); 40 cevabın 10'unda kanıt
   satırı ham JSON kopyası; C'de yasak aday etiketi TR 6/10, EN 4/10 ve eylem listesinde olmayan
   "HOLD" (2). EN cevaplarda Türkçe karakter yok, başlıklar 40/40 doğru dilde.
4. **Tekrarlanabilirlik:** çağrılar 20/20, etiket 19/20, sayı kümesi 9/20, metin 4/20. top_k 1
   cevap turunda metni deneyde 6/6 eşlemişti; tam koşuda araç sonuçları aynı olsa da cevap metni
   çoğunlukla farklı. Ayrışma son turda: aynı bağlamın Ollama'da bayt bayt aynı üretmediği
   durumlar var (deney 6 çiftle sınırlıydı). Karar düzeyi (çağrı + etiket) tekrarlanıyor.
5. Desteksiz sayı 780'de 2 (S2-tr C: binom p 0,628 → model 0.628 yazdı ve sayıyı TR ayrıştırıcı
   binlik okudu; aslında desteklenen değer, biçim hatası). Look-ahead ve must_not yok.
