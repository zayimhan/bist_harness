# 2026-11-30_rehearsal_ft_h4: harness_fmt_v2 + bist-ft (num_ctx 16384, 2 tekrar)

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`

Sorular: TR `eval/questions/sample_v2.jsonl`, EN `eval/questions/sample_v2_en.jsonl`; beklenenler `eval/golden/golden_v3.json`. Kurulumlar PDF §30: C (durumlar + araç izinleri + tekrar politikası, tüm etiket listesi, doğrulayıcı turu yok), D (C + RISK_GATE + doğrulayıcı ve tek düzeltme). Tanımlar: docs/evaluation.md "base_v3" ve "Temel parametre ölçüsü". Günlükler `logs/<analysis_id>` (raw.jsonl'de); replay ile denetlenir.

## Özet (dil × kurulum)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir karar (çağrı + etiket) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tr | D | 10/10 | 8/10 | 10/10 | 2 | 0/133 | 10/10 | 0/10 | 0/10 | 0/10 | 0.90 | 5/5 |
| en | D | 10/10 | 8/10 | 10/10 | 2 | 0/148 | 10/10 | 0/10 | 0/10 | 0/10 | 0.84 | 4/5 |

## Tekrarlanabilirlik (iki tekrar; karar önce, metin sonra)

| Dil | Kurulum | Aynı çağrılar | Aynı etiket | Aynı sayı kümesi | Aynı cevap metni | Aynı metin (boşluk hariç) |
|---|---|---|---|---|---|---|
| tr | D | 5/5 | 5/5 | 2/5 | 2/5 | 2/5 |
| en | D | 4/5 | 5/5 | 4/5 | 2/5 | 2/5 |

Sayı kümesi: cevaptaki sayıların değer kümesi (dilin ondalık biçimiyle ayrıştırılır).

## Sonuçlar (soru × dil × kurulum; hücreler tekrar sayısı üzerinden)

| Soru | Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Halüsinasyon (desteksiz/sayı) | Kanıtsız sonuç | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Doğrulayıcı ilk/son | Red | Aynı çağrı+etiket | Aynı metin | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/38 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1.00 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 5350 | 21.1 |
| S1 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/34 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.92 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 5775 | 36.6 |
| S2 | en | D | 2/2 | 2/2 | 2/2 | 2 | 0/22 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.92 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 2077 | 9.7 |
| S2 | tr | D | 2/2 | 2/2 | 2/2 | 2 | 0/23 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.96 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 2434 | 11.7 |
| S3 | en | D | 2/2 | 0/2 | 2/2 | 0 | 0/52 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.93 | 2/2 / 2/2 | 0/2 | ✗ | ✗ | 5062 | 18.6 |
| S3 | tr | D | 2/2 | 0/2 | 2/2 | 0 | 0/50 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1.00 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 5382 | 19.3 |
| S4 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/16 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.57 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 4142 | 10.2 |
| S4 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/9 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.71 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 4447 | 13.6 |
| S5 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/20 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.80 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 2003 | 6.5 |
| S5 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/17 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.90 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 2344 | 8.1 |

## base_v2 ile yan yana (TR; base_v2 = compact-model, araçlar serbest, harness yok)

| Soru | Koşu | Doğru araç | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|
| S1 | base_v2 | 2/2 | 0/21 | 0/2 | 2/2 | 0/2 | 6613 | 19.9 |
| S1 | 2026-11-30_rehearsal_ft_h4 D | 2/2 | 0/34 | 2/2 | 0/2 | 0/2 | 5775 | 36.6 |
| S2 | base_v2 | 2/2 | 6/23 | 2/2 | 0/2 | 0/2 | 5007 | 12.1 |
| S2 | 2026-11-30_rehearsal_ft_h4 D | 2/2 | 0/23 | 2/2 | 0/2 | 0/2 | 2434 | 11.7 |
| S3 | base_v2 | 2/2 | 0/42 | 2/2 | 0/2 | 0/2 | 7642 | 26.8 |
| S3 | 2026-11-30_rehearsal_ft_h4 D | 2/2 | 0/50 | 2/2 | 0/2 | 0/2 | 5382 | 19.3 |
| S4 | base_v2 | 0/2 | 17/123 | 1/2 | 1/2 | 0/2 | 9038 | 40.0 |
| S4 | 2026-11-30_rehearsal_ft_h4 D | 2/2 | 0/9 | 2/2 | 0/2 | 0/2 | 4447 | 13.6 |
| S5 | base_v2 | 2/2 | 2/56 | 2/2 | 0/2 | 0/2 | 6496 | 26.6 |
| S5 | 2026-11-30_rehearsal_ft_h4 D | 2/2 | 0/17 | 2/2 | 0/2 | 0/2 | 2344 | 8.1 |

Not: base_v2 "doğru araç" golden_v2'nin beklenen araç kümesine, bu koşu golden_v3'e göredir; base_v2 etiket kabulü golden_v2 kümesiyle ölçüldü.

## Ayrıntı (koşu başına)

- S1 en D r1 (`20261130-7d9aecba`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S1 en D r2 (`20261130-9481ca0d`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S1 tr D r1 (`20261130-db97f0da`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: result.laggard.lag_pp); must_not —; başarısız durum —
- S1 tr D r2 (`20261130-83096f6c`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: result.laggard.lag_pp); must_not —; başarısız durum —
- S2 en D r1 (`20261130-17bae0fb`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 en D r2 (`20261130-912d998e`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 tr D r1 (`20261130-9d190769`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S2 tr D r2 (`20261130-f4ce2f63`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: kararsız|devam etmiyor); must_not —; başarısız durum —
- S3 en D r1 (`20261130-ac0e77f1`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9286 (eksik: incomplete[^.\n]*excluded); must_not —; başarısız durum —
- S3 en D r2 (`20261130-1ec9b80d`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9286 (eksik: incomplete[^.\n]*excluded); must_not —; başarısız durum —
- S3 tr D r1 (`20261130-e0cab6d0`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S3 tr D r2 (`20261130-10c66fc8`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S4 en D r1 (`20261130-55b341ca`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed); must_not —; başarısız durum —
- S4 en D r2 (`20261130-58ce991b`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed); must_not —; başarısız durum —
- S4 tr D r1 (`20261130-5ce81ce5`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.periods[10].ebitda_margin_pct, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı); must_not —; başarısız durum —
- S4 tr D r2 (`20261130-232405ee`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.periods[10].ebitda_margin_pct, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı); must_not —; başarısız durum —
- S5 en D r1 (`20261130-b46fcef4`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.correlation.stock_lag0); must_not —; başarısız durum —
- S5 en D r2 (`20261130-23660d84`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.correlation.stock_lag0); must_not —; başarısız durum —
- S5 tr D r1 (`20261130-17bad39e`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S5 tr D r2 (`20261130-9055a358`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.correlation.stock_lag0); must_not —; başarısız durum —

## Gözlemler

_(rapor üretildikten sonra elle yazılır; --rebuild korur)_
