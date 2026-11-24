# topk1: harness_fmt_v1 + qwen3:4b-instruct-2507-q4_K_M (num_ctx 16384, 2 tekrar)

Sorular: TR `eval/questions/sample_v2.jsonl`, EN `eval/questions/sample_v2_en.jsonl`; beklenenler `eval/golden/golden_v3.json`. Kurulumlar PDF §30: C (durumlar + araç izinleri + tekrar politikası, tüm etiket listesi, doğrulayıcı turu yok), D (C + RISK_GATE + doğrulayıcı ve tek düzeltme). Tanımlar: docs/evaluation.md "base_v3" ve "Temel parametre ölçüsü". Günlükler `logs/<analysis_id>` (raw.jsonl'de); replay ile denetlenir.

## Özet (dil × kurulum)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir karar (çağrı + etiket) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tr | D | 4/6 | 2/6 | 2/6 | 8 | 0/42 | 4/6 | 0/6 | 0/6 | 0/6 | 0.23 | 3/3 |
| en | D | 6/6 | 2/6 | 4/6 | 4 | 0/92 | 6/6 | 0/6 | 0/6 | 0/6 | 0.31 | 3/3 |

## Tekrarlanabilirlik (iki tekrar; karar önce, metin sonra)

| Dil | Kurulum | Aynı çağrılar | Aynı etiket | Aynı sayı kümesi | Aynı cevap metni | Aynı metin (boşluk hariç) |
|---|---|---|---|---|---|---|
| tr | D | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| en | D | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |

Sayı kümesi: cevaptaki sayıların değer kümesi (dilin ondalık biçimiyle ayrıştırılır).

## Sonuçlar (soru × dil × kurulum; hücreler tekrar sayısı üzerinden)

| Soru | Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Halüsinasyon (desteksiz/sayı) | Kanıtsız sonuç | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Doğrulayıcı ilk/son | Red | Aynı çağrı+etiket | Aynı metin | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | en | D | 2/2 | 0/2 | 2/2 | 4 | 0/28 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.25 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 5044 | 21.6 |
| S1 | tr | D | 2/2 | 2/2 | 2/2 | 4 | 0/20 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.25 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 6072 | 33.3 |
| S4 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/54 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.29 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 4078 | 13.1 |
| S4 | tr | D | 2/2 | 0/2 | 0/2 | 0 | 0/22 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.43 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 4386 | 13.2 |
| S5 | en | D | 2/2 | 0/2 | 0/2 | 0 | 0/10 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.40 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1735 | 5.8 |
| S5 | tr | D | 0/2 | 0/2 | 0/2 | 4 | 0/0 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.00 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1373 | 6.5 |

## Ayrıntı (koşu başına)

- S1 en D r1 (`20261125-745f052b`): etiket ['WATCH']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct, result.policy_rate.rate_pct); must_not —; başarısız durum —
- S1 en D r2 (`20261125-b9208ce4`): etiket ['WATCH']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct, result.policy_rate.rate_pct); must_not —; başarısız durum —
- S1 tr D r1 (`20261125-12354d71`): etiket ['WATCH']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct); must_not —; başarısız durum —
- S1 tr D r2 (`20261125-71f982d3`): etiket ['WATCH']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp, result.periods[9].ebitda_margin_pct); must_not —; başarısız durum —
- S4 en D r1 (`20261125-08dad823`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, result.events[10].horizons.20.xu100_pp, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not —; başarısız durum —
- S4 en D r2 (`20261125-2ee92301`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, result.events[10].horizons.20.xu100_pp, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not —; başarısız durum —
- S4 tr D r1 (`20261125-2693d814`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri ['calculate_fundamental_change: dönem']; desteksiz —; tamlık 0.4286 (eksik: result.summary.20.xu100.welch_p, result.events[10].horizons.20.xu100_pp, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S4 tr D r2 (`20261125-997a686d`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri ['calculate_fundamental_change: dönem']; desteksiz —; tamlık 0.4286 (eksik: result.summary.20.xu100.welch_p, result.events[10].horizons.20.xu100_pp, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S5 en D r1 (`20261125-230ce306`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri ['get_macro_context: dönem']; desteksiz —; tamlık 0.4 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].base_rate_pct, unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 en D r2 (`20261125-8f88153f`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri ['get_macro_context: dönem']; desteksiz —; tamlık 0.4 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].base_rate_pct, unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 tr D r1 (`20261125-fba8089a`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INSUFFICIENT_DATA', 'REPEATED_ARGUMENTS']; eksik araç ['get_macro_context']; temel parametre eksikleri ['get_macro_context: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, doğrulanm(?:ıyor|adı)); must_not —; başarısız durum ['LOAD_MACRO_CONTEXT']
- S5 tr D r2 (`20261125-600177f3`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INSUFFICIENT_DATA', 'REPEATED_ARGUMENTS']; eksik araç ['get_macro_context']; temel parametre eksikleri ['get_macro_context: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, doğrulanm(?:ıyor|adı)); must_not —; başarısız durum ['LOAD_MACRO_CONTEXT']

## Gözlemler

_(rapor üretildikten sonra elle yazılır; --rebuild korur)_
