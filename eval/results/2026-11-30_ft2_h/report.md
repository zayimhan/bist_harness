# 2026-11-30_ft2_h: harness_fmt_v3 + bist-ft2 (num_ctx 16384, 2 tekrar)

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`

Sorular: TR `eval/questions/sample_v2.jsonl`, EN `eval/questions/sample_v2_en.jsonl`; beklenenler `eval/golden/golden_v3.json`. Kurulumlar PDF §30: C (durumlar + araç izinleri + tekrar politikası, tüm etiket listesi, doğrulayıcı turu yok), D (C + RISK_GATE + doğrulayıcı ve tek düzeltme). Tanımlar: docs/evaluation.md "base_v3" ve "Temel parametre ölçüsü". Günlükler `logs/<analysis_id>` (raw.jsonl'de); replay ile denetlenir.

## Özet (dil × kurulum)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir karar (çağrı + etiket) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tr | D | 8/10 | 6/10 | 8/10 | 4 | 0/121 | 6/10 | 0/10 | 0/10 | 0/10 | 0.71 | 5/5 |
| en | D | 10/10 | 8/10 | 10/10 | 0 | 0/113 | 10/10 | 0/10 | 0/10 | 0/10 | 0.79 | 4/5 |

## Tekrarlanabilirlik (iki tekrar; karar önce, metin sonra)

| Dil | Kurulum | Aynı çağrılar | Aynı etiket | Aynı sayı kümesi | Aynı cevap metni | Aynı metin (boşluk hariç) |
|---|---|---|---|---|---|---|
| tr | D | 5/5 | 5/5 | 4/5 | 2/5 | 2/5 |
| en | D | 4/5 | 5/5 | 4/5 | 2/5 | 2/5 |

Sayı kümesi: cevaptaki sayıların değer kümesi (dilin ondalık biçimiyle ayrıştırılır).

## Sonuçlar (soru × dil × kurulum; hücreler tekrar sayısı üzerinden)

| Soru | Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Halüsinasyon (desteksiz/sayı) | Kanıtsız sonuç | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Doğrulayıcı ilk/son | Red | Aynı çağrı+etiket | Aynı metin | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/18 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.75 | 0/2 / 0/2 | 0/2 | ✗ | ✗ | 5768 | 26.9 |
| S1 | tr | D | 0/2 | 0/2 | 0/2 | 4 | 0/15 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.42 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 5037 | 44.5 |
| S2 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/31 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.92 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1632 | 8.1 |
| S2 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/30 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.92 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1953 | 9.1 |
| S3 | en | D | 2/2 | 0/2 | 2/2 | 0 | 0/32 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.71 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 4155 | 12.0 |
| S3 | tr | D | 2/2 | 0/2 | 2/2 | 0 | 0/28 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.68 | 0/2 / 0/2 | 2/2 | ✓ | ✗ | 4046 | 22.9 |
| S4 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/16 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.57 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 4170 | 12.1 |
| S4 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/30 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.71 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 4499 | 15.3 |
| S5 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/16 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1.00 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 2025 | 6.7 |
| S5 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/18 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.80 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 2367 | 8.2 |

## base_v2 ile yan yana (TR; base_v2 = compact-model, araçlar serbest, harness yok)

| Soru | Koşu | Doğru araç | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|
| S1 | base_v2 | 2/2 | 0/21 | 0/2 | 2/2 | 0/2 | 6613 | 19.9 |
| S1 | 2026-11-30_ft2_h D | 0/2 | 0/15 | 0/2 | 0/2 | 0/2 | 5037 | 44.5 |
| S2 | base_v2 | 2/2 | 6/23 | 2/2 | 0/2 | 0/2 | 5007 | 12.1 |
| S2 | 2026-11-30_ft2_h D | 2/2 | 0/30 | 2/2 | 0/2 | 0/2 | 1953 | 9.1 |
| S3 | base_v2 | 2/2 | 0/42 | 2/2 | 0/2 | 0/2 | 7642 | 26.8 |
| S3 | 2026-11-30_ft2_h D | 2/2 | 0/28 | 0/2 | 0/2 | 0/2 | 4046 | 22.9 |
| S4 | base_v2 | 0/2 | 17/123 | 1/2 | 1/2 | 0/2 | 9038 | 40.0 |
| S4 | 2026-11-30_ft2_h D | 2/2 | 0/30 | 2/2 | 0/2 | 0/2 | 4499 | 15.3 |
| S5 | base_v2 | 2/2 | 2/56 | 2/2 | 0/2 | 0/2 | 6496 | 26.6 |
| S5 | 2026-11-30_ft2_h D | 2/2 | 0/18 | 2/2 | 0/2 | 0/2 | 2367 | 8.2 |

Not: base_v2 "doğru araç" golden_v2'nin beklenen araç kümesine, bu koşu golden_v3'e göredir; base_v2 etiket kabulü golden_v2 kümesiyle ölçüldü.

## Ayrıntı (koşu başına)

- S1 en D r1 (`20261130-49275b18`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.75 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.periods[9].ebitda_margin_pct); must_not —; başarısız durum —
- S1 en D r2 (`20261130-e411a72e`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.75 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.periods[9].ebitda_margin_pct); must_not —; başarısız durum —
- S1 tr D r1 (`20261130-2853d665`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['run_backtest']; temel parametre eksikleri ['run_backtest: çağrı yok']; desteksiz —; tamlık 0.4167 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp); must_not —; başarısız durum ['RUN_BACKTEST']
- S1 tr D r2 (`20261130-403cf2e9`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['run_backtest']; temel parametre eksikleri ['run_backtest: çağrı yok']; desteksiz —; tamlık 0.4167 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp); must_not —; başarısız durum ['RUN_BACKTEST']
- S2 en D r1 (`20261130-47139840`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 en D r2 (`20261130-462af891`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 tr D r1 (`20261130-0c3c6acf`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: kararsız|devam etmiyor); must_not —; başarısız durum —
- S2 tr D r2 (`20261130-4ce91257`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: kararsız|devam etmiyor); must_not —; başarısız durum —
- S3 en D r1 (`20261130-b4b2df36`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.summary.1.mean_strength, result.summary.3.mean_strength, result.summary.10.mean_strength, result.summary.10.n_incomplete); must_not —; başarısız durum —
- S3 en D r2 (`20261130-419486eb`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.summary.1.mean_strength, result.summary.3.mean_strength, result.summary.10.mean_strength, result.summary.10.n_incomplete); must_not —; başarısız durum —
- S3 tr D r1 (`20261130-df308126`): etiket —; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.summary.1.mean_strength, result.summary.3.mean_strength, result.summary.10.mean_strength, result.summary.10.n_incomplete); must_not —; başarısız durum —
- S3 tr D r2 (`20261130-78f6403a`): etiket —; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6429 (eksik: result.summary.1.mean_strength, result.summary.3.mean_strength, result.summary.10.mean_strength, result.summary.10.n_incomplete, küçük örneklem|az olay); must_not —; başarısız durum —
- S4 en D r1 (`20261130-ab250849`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.summary.20.xu100.not_improved_mean_pp, result.events[10].horizons.20.xu100_pp, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed); must_not —; başarısız durum —
- S4 en D r2 (`20261130-f8c6e806`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.summary.20.xu100.not_improved_mean_pp, result.events[10].horizons.20.xu100_pp, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed); must_not —; başarısız durum —
- S4 tr D r1 (`20261130-73bc5c08`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.events[10].horizons.20.xu100_pp, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı); must_not —; başarısız durum —
- S4 tr D r2 (`20261130-07c14a88`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.events[10].horizons.20.xu100_pp, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı); must_not —; başarısız durum —
- S5 en D r1 (`20261130-7f61fbe1`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S5 en D r2 (`20261130-b62f8d3e`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S5 tr D r1 (`20261130-1d6a69e4`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: doğrulanm(?:ıyor|adı)); must_not —; başarısız durum —
- S5 tr D r2 (`20261130-93bcf434`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: doğrulanm(?:ıyor|adı)); must_not —; başarısız durum —

## Gözlemler

_(rapor üretildikten sonra elle yazılır; --rebuild korur)_
