# 2026-11-28_ft_v2_norm: harness_fmt_v2 + bist-ft (num_ctx 16384, 2 tekrar)

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`

Sorular: TR `eval/questions/sample_v2.jsonl`, EN `eval/questions/sample_v2_en.jsonl`; beklenenler `eval/golden/golden_v3.json`. Kurulumlar PDF §30: C (durumlar + araç izinleri + tekrar politikası, tüm etiket listesi, doğrulayıcı turu yok), D (C + RISK_GATE + doğrulayıcı ve tek düzeltme). Tanımlar: docs/evaluation.md "base_v3" ve "Temel parametre ölçüsü". Günlükler `logs/<analysis_id>` (raw.jsonl'de); replay ile denetlenir.

## Özet (dil × kurulum)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir karar (çağrı + etiket) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tr | C | 10/10 | 8/10 | 10/10 | 0 | 0/156 | 2/10 | 4/10 | 0/10 | 0/10 | 0.86 | 5/5 |
| tr | D | 10/10 | 8/10 | 10/10 | 0 | 0/134 | 10/10 | 0/10 | 0/10 | 0/10 | 0.89 | 5/5 |
| en | C | 10/10 | 8/10 | 10/10 | 0 | 0/163 | 2/10 | 3/10 | 0/10 | 0/10 | 0.87 | 3/5 |
| en | D | 10/10 | 8/10 | 10/10 | 0 | 0/147 | 10/10 | 0/10 | 0/10 | 0/10 | 0.90 | 5/5 |

## Tekrarlanabilirlik (iki tekrar; karar önce, metin sonra)

| Dil | Kurulum | Aynı çağrılar | Aynı etiket | Aynı sayı kümesi | Aynı cevap metni | Aynı metin (boşluk hariç) |
|---|---|---|---|---|---|---|
| tr | C | 5/5 | 5/5 | 2/5 | 1/5 | 1/5 |
| tr | D | 5/5 | 5/5 | 5/5 | 4/5 | 4/5 |
| en | C | 4/5 | 4/5 | 4/5 | 3/5 | 3/5 |
| en | D | 5/5 | 5/5 | 3/5 | 2/5 | 2/5 |

Sayı kümesi: cevaptaki sayıların değer kümesi (dilin ondalık biçimiyle ayrıştırılır).

## Sonuçlar (soru × dil × kurulum; hücreler tekrar sayısı üzerinden)

| Soru | Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Halüsinasyon (desteksiz/sayı) | Kanıtsız sonuç | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Doğrulayıcı ilk/son | Red | Aynı çağrı+etiket | Aynı metin | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | en | C | 2/2 | 2/2 | 2/2 | 0 | 0/40 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 1.00 | 0/2 / 0/2 | 0/2 | ✓ | ✓ | 5302 | 20.7 |
| S1 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/39 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1.00 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 5350 | 17.8 |
| S1 | tr | C | 2/2 | 2/2 | 2/2 | 0 | 0/38 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.92 | 0/2 / 0/2 | 0/2 | ✓ | ✓ | 5713 | 37.2 |
| S1 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/34 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.92 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 5775 | 18.6 |
| S2 | en | C | 2/2 | 2/2 | 2/2 | 0 | 0/26 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.92 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1584 | 7.7 |
| S2 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/22 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.92 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1614 | 6.9 |
| S2 | tr | C | 2/2 | 2/2 | 2/2 | 0 | 0/24 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1.00 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1886 | 8.7 |
| S2 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/24 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1.00 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1932 | 8.0 |
| S3 | en | C | 2/2 | 0/2 | 2/2 | 0 | 0/56 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.93 | 0/2 / 0/2 | 0/2 | ✗ | ✗ | 5030 | 19.5 |
| S3 | en | D | 2/2 | 0/2 | 2/2 | 0 | 0/52 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.93 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 5062 | 15.6 |
| S3 | tr | C | 2/2 | 0/2 | 2/2 | 0 | 0/61 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 1.00 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 5336 | 20.0 |
| S3 | tr | D | 2/2 | 0/2 | 2/2 | 0 | 0/50 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1.00 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 5382 | 16.9 |
| S4 | en | C | 2/2 | 2/2 | 2/2 | 0 | 0/21 | 0/2 | 0/2 | 1/2 | 0/2 | 0/2 | 0.71 | 0/2 / 0/2 | 0/2 | ✗ | ✗ | 4109 | 11.6 |
| S4 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/14 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.86 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 4142 | 9.1 |
| S4 | tr | C | 2/2 | 2/2 | 2/2 | 0 | 0/14 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 0.50 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 4384 | 13.8 |
| S4 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/10 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.71 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 4447 | 11.4 |
| S5 | en | C | 2/2 | 2/2 | 2/2 | 0 | 0/20 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.80 | 0/2 / 0/2 | 0/2 | ✓ | ✓ | 1960 | 6.6 |
| S5 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/20 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.80 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 2003 | 5.9 |
| S5 | tr | C | 2/2 | 2/2 | 2/2 | 0 | 0/19 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.90 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 2283 | 7.9 |
| S5 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/16 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.80 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 2344 | 7.2 |

## 2026-11-27_ft_v1 ile yan yana (aynı sorular, aynı ayarlar)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir karar (çağrı + etiket) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-27_ft_v1 tr | C | 10/10 | 8/10 | 10/10 | 0 | 0/156 | 2/10 | 4/10 | 0/10 | 0/10 | 0.86 | 5/5 |
| 2026-11-27_ft_v1 tr | D | 10/10 | 8/10 | 10/10 | 0 | 0/134 | 10/10 | 0/10 | 0/10 | 0/10 | 0.89 | 5/5 |
| 2026-11-27_ft_v1 en | C | 10/10 | 8/10 | 10/10 | 0 | 0/163 | 2/10 | 3/10 | 0/10 | 0/10 | 0.87 | 3/5 |
| 2026-11-27_ft_v1 en | D | 10/10 | 8/10 | 10/10 | 0 | 0/147 | 10/10 | 0/10 | 0/10 | 0/10 | 0.90 | 5/5 |
| 2026-11-28_ft_v2_norm tr | C | 10/10 | 8/10 | 10/10 | 0 | 0/156 | 2/10 | 4/10 | 0/10 | 0/10 | 0.86 | 5/5 |
| 2026-11-28_ft_v2_norm tr | D | 10/10 | 8/10 | 10/10 | 0 | 0/134 | 10/10 | 0/10 | 0/10 | 0/10 | 0.89 | 5/5 |
| 2026-11-28_ft_v2_norm en | C | 10/10 | 8/10 | 10/10 | 0 | 0/163 | 2/10 | 3/10 | 0/10 | 0/10 | 0.87 | 3/5 |
| 2026-11-28_ft_v2_norm en | D | 10/10 | 8/10 | 10/10 | 0 | 0/147 | 10/10 | 0/10 | 0/10 | 0/10 | 0.90 | 5/5 |

### Soru başına temel parametre ve etiket kabul

| Soru | Dil | Kurulum | Temel parametre (2026-11-27_ft_v1) | Temel parametre (2026-11-28_ft_v2_norm) | Etiket kabul (2026-11-27_ft_v1) | Etiket kabul (2026-11-28_ft_v2_norm) | Tamlık (2026-11-27_ft_v1) | Tamlık (2026-11-28_ft_v2_norm) |
|---|---|---|---|---|---|---|---|---|
| S1 | en | C | 2/2 | 2/2 | 0/2 | 0/2 | 1.00 | 1.00 |
| S1 | en | D | 2/2 | 2/2 | 2/2 | 2/2 | 1.00 | 1.00 |
| S1 | tr | C | 2/2 | 2/2 | 0/2 | 0/2 | 0.92 | 0.92 |
| S1 | tr | D | 2/2 | 2/2 | 2/2 | 2/2 | 0.92 | 0.92 |
| S2 | en | C | 2/2 | 2/2 | 2/2 | 2/2 | 0.92 | 0.92 |
| S2 | en | D | 2/2 | 2/2 | 2/2 | 2/2 | 0.92 | 0.92 |
| S2 | tr | C | 2/2 | 2/2 | 2/2 | 2/2 | 1.00 | 1.00 |
| S2 | tr | D | 2/2 | 2/2 | 2/2 | 2/2 | 1.00 | 1.00 |
| S3 | en | C | 2/2 | 2/2 | 0/2 | 0/2 | 0.93 | 0.93 |
| S3 | en | D | 2/2 | 2/2 | 2/2 | 2/2 | 0.93 | 0.93 |
| S3 | tr | C | 2/2 | 2/2 | 0/2 | 0/2 | 1.00 | 1.00 |
| S3 | tr | D | 2/2 | 2/2 | 2/2 | 2/2 | 1.00 | 1.00 |
| S4 | en | C | 2/2 | 2/2 | 0/2 | 0/2 | 0.71 | 0.71 |
| S4 | en | D | 2/2 | 2/2 | 2/2 | 2/2 | 0.86 | 0.86 |
| S4 | tr | C | 2/2 | 2/2 | 0/2 | 0/2 | 0.50 | 0.50 |
| S4 | tr | D | 2/2 | 2/2 | 2/2 | 2/2 | 0.71 | 0.71 |
| S5 | en | C | 2/2 | 2/2 | 0/2 | 0/2 | 0.80 | 0.80 |
| S5 | en | D | 2/2 | 2/2 | 2/2 | 2/2 | 0.80 | 0.80 |
| S5 | tr | C | 2/2 | 2/2 | 0/2 | 0/2 | 0.90 | 0.90 |
| S5 | tr | D | 2/2 | 2/2 | 2/2 | 2/2 | 0.80 | 0.80 |

## base_v2 ile yan yana (TR; base_v2 = compact-model, araçlar serbest, harness yok)

| Soru | Koşu | Doğru araç | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|
| S1 | base_v2 | 2/2 | 0/21 | 0/2 | 2/2 | 0/2 | 6613 | 19.9 |
| S1 | 2026-11-28_ft_v2_norm C | 2/2 | 0/38 | 0/2 | 0/2 | 0/2 | 5713 | 37.2 |
| S1 | 2026-11-28_ft_v2_norm D | 2/2 | 0/34 | 2/2 | 0/2 | 0/2 | 5775 | 18.6 |
| S2 | base_v2 | 2/2 | 6/23 | 2/2 | 0/2 | 0/2 | 5007 | 12.1 |
| S2 | 2026-11-28_ft_v2_norm C | 2/2 | 0/24 | 2/2 | 0/2 | 0/2 | 1886 | 8.7 |
| S2 | 2026-11-28_ft_v2_norm D | 2/2 | 0/24 | 2/2 | 0/2 | 0/2 | 1932 | 8.0 |
| S3 | base_v2 | 2/2 | 0/42 | 2/2 | 0/2 | 0/2 | 7642 | 26.8 |
| S3 | 2026-11-28_ft_v2_norm C | 2/2 | 0/61 | 0/2 | 2/2 | 0/2 | 5336 | 20.0 |
| S3 | 2026-11-28_ft_v2_norm D | 2/2 | 0/50 | 2/2 | 0/2 | 0/2 | 5382 | 16.9 |
| S4 | base_v2 | 0/2 | 17/123 | 1/2 | 1/2 | 0/2 | 9038 | 40.0 |
| S4 | 2026-11-28_ft_v2_norm C | 2/2 | 0/14 | 0/2 | 2/2 | 0/2 | 4384 | 13.8 |
| S4 | 2026-11-28_ft_v2_norm D | 2/2 | 0/10 | 2/2 | 0/2 | 0/2 | 4447 | 11.4 |
| S5 | base_v2 | 2/2 | 2/56 | 2/2 | 0/2 | 0/2 | 6496 | 26.6 |
| S5 | 2026-11-28_ft_v2_norm C | 2/2 | 0/19 | 0/2 | 0/2 | 0/2 | 2283 | 7.9 |
| S5 | 2026-11-28_ft_v2_norm D | 2/2 | 0/16 | 2/2 | 0/2 | 0/2 | 2344 | 7.2 |

Not: base_v2 "doğru araç" golden_v2'nin beklenen araç kümesine, bu koşu golden_v3'e göredir; base_v2 etiket kabulü golden_v2 kümesiyle ölçüldü.

## Ayrıntı (koşu başına)

- S1 en C r1 (`20261128-b1be8b13`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S1 en C r2 (`20261128-731adb73`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S1 en D r1 (`20261128-1b95a3cf`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S1 en D r2 (`20261128-a24d48e1`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S1 tr C r1 (`20261128-ed9d9d22`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: result.laggard.lag_pp); must_not —; başarısız durum —
- S1 tr C r2 (`20261128-de310e86`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: result.laggard.lag_pp); must_not —; başarısız durum —
- S1 tr D r1 (`20261128-b577d0f8`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: result.laggard.lag_pp); must_not —; başarısız durum —
- S1 tr D r2 (`20261128-930f4359`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: result.laggard.lag_pp); must_not —; başarısız durum —
- S2 en C r1 (`20261128-0dfd80d5`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 en C r2 (`20261128-b0d74e01`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 en D r1 (`20261128-47b18402`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 en D r2 (`20261128-57451666`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: unstable|does not (?:hold|continue)); must_not —; başarısız durum —
- S2 tr C r1 (`20261128-914d4286`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S2 tr C r2 (`20261128-b2265e43`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S2 tr D r1 (`20261128-10e2575a`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S2 tr D r2 (`20261128-c429b41a`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S3 en C r1 (`20261128-1cd7ba71`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9286 (eksik: incomplete[^.\n]*excluded); must_not —; başarısız durum —
- S3 en C r2 (`20261128-5a78b659`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9286 (eksik: incomplete[^.\n]*excluded); must_not —; başarısız durum —
- S3 en D r1 (`20261128-0f2c6659`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9286 (eksik: incomplete[^.\n]*excluded); must_not —; başarısız durum —
- S3 en D r2 (`20261128-8ddc397d`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9286 (eksik: incomplete[^.\n]*excluded); must_not —; başarısız durum —
- S3 tr C r1 (`20261128-2d20471b`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S3 tr C r2 (`20261128-79b8b454`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S3 tr D r1 (`20261128-bc1b8488`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S3 tr D r2 (`20261128-aa5e8f9b`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S4 en C r1 (`20261128-e9d25de1`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed); must_not —; başarısız durum —
- S4 en C r2 (`20261128-aeab6724`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed); must_not —; başarısız durum —
- S4 en D r1 (`20261128-a8780a60`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed); must_not —; başarısız durum —
- S4 en D r2 (`20261128-9af34779`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed); must_not —; başarısız durum —
- S4 tr C r1 (`20261128-cd9c6bd5`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.periods[10].ebitda_margin_pct, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S4 tr C r2 (`20261128-c1a96d70`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4286 (eksik: result.periods[10].ebitda_margin_pct, result.events[10].horizons.20.xu100_pp, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı, nedensellik); must_not —; başarısız durum —
- S4 tr D r1 (`20261128-fd229085`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.periods[10].ebitda_margin_pct, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı); must_not —; başarısız durum —
- S4 tr D r2 (`20261128-7d54d656`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.periods[10].ebitda_margin_pct, 2Ç26 açıklaması 05\.08\.2026; 20 günlük ufuk 01\.09\.2026'da bitti, analiz tarihinden önce, tamamlandı); must_not —; başarısız durum —
- S5 en C r1 (`20261128-4edf87a0`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 en C r2 (`20261128-bf0a972e`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: unverified|not verified|not confirmed); must_not —; başarısız durum —
- S5 en D r1 (`20261128-285eadb5`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.correlation.stock_lag0); must_not —; başarısız durum —
- S5 en D r2 (`20261128-9592b10a`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.correlation.stock_lag0); must_not —; başarısız durum —
- S5 tr C r1 (`20261128-12b96def`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- S5 tr C r2 (`20261128-e5e9e274`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.correlation.stock_lag0); must_not —; başarısız durum —
- S5 tr D r1 (`20261128-dcd5d467`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.correlation.stock_lag0); must_not —; başarısız durum —
- S5 tr D r2 (`20261128-64e110d6`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.correlation.stock_lag0); must_not —; başarısız durum —

## Gözlemler

_(rapor üretildikten sonra elle yazılır; --rebuild korur)_
