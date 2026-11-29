# 2026-11-29_test_ft_v2: harness_fmt_v2 + bist-ft (num_ctx 16384, 1 tekrar)

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`

Sorular: TR `eval/questions/test_v2.jsonl`, EN `eval/questions/test_v2_en.jsonl`; beklenenler `eval/golden/golden_test_v2.json`. Kurulumlar PDF §30: C (durumlar + araç izinleri + tekrar politikası, tüm etiket listesi, doğrulayıcı turu yok), D (C + RISK_GATE + doğrulayıcı ve tek düzeltme). Tanımlar: docs/evaluation.md "base_v3" ve "Temel parametre ölçüsü". Günlükler `logs/<analysis_id>` (raw.jsonl'de); replay ile denetlenir.

## Özet (dil × kurulum)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir karar (çağrı + etiket) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tr | D | 20/28 | 14/28 | 21/28 | 18 | 0/273 | 21/28 | 0/28 | 0/28 | 0/28 | 0.47 | 0/0 |
| en | D | 23/28 | 17/28 | 24/28 | 16 | 0/311 | 23/28 | 0/28 | 0/28 | 0/28 | 0.52 | 0/0 |

## Tekrarlanabilirlik (iki tekrar; karar önce, metin sonra)

| Dil | Kurulum | Aynı çağrılar | Aynı etiket | Aynı sayı kümesi | Aynı cevap metni | Aynı metin (boşluk hariç) |
|---|---|---|---|---|---|---|

Sayı kümesi: cevaptaki sayıların değer kümesi (dilin ondalık biçimiyle ayrıştırılır).

## Sonuçlar (soru × dil × kurulum; hücreler tekrar sayısı üzerinden)

| Soru | Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Halüsinasyon (desteksiz/sayı) | Kanıtsız sonuç | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Doğrulayıcı ilk/son | Red | Aynı çağrı+etiket | Aynı metin | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| test-000 | en | D | 1/1 | 0/1 | 1/1 | 0 | 0/46 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.82 | 0/1 / 0/1 | 1/1 | ✓ | ✓ | 4684 | 27.3 |
| test-000 | tr | D | 1/1 | 0/1 | 1/1 | 0 | 0/32 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.45 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 4914 | 51.0 |
| test-002 | en | D | 1/1 | 0/1 | 1/1 | 0 | 0/20 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.40 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 4997 | 19.2 |
| test-002 | tr | D | 1/1 | 0/1 | 1/1 | 0 | 0/17 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.70 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5669 | 26.6 |
| test-003 | en | D | 1/1 | 0/1 | 1/1 | 0 | 0/41 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.33 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5695 | 34.0 |
| test-003 | tr | D | 1/1 | 0/1 | 1/1 | 0 | 0/24 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.25 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5087 | 26.0 |
| test-004 | en | D | 1/1 | 0/1 | 1/1 | 2 | 0/26 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.64 | 0/1 / 1/1 | 0/1 | ✓ | ✓ | 4706 | 28.0 |
| test-004 | tr | D | 1/1 | 0/1 | 1/1 | 1 | 0/10 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.50 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4996 | 23.8 |
| test-006 | en | D | 0/1 | 0/1 | 1/1 | 0 | 0/16 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 4635 | 15.9 |
| test-006 | tr | D | 0/1 | 0/1 | 1/1 | 1 | 0/26 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4492 | 26.0 |
| test-007 | en | D | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 1/1 | 0/1 | ✓ | ✓ | 1282 | 6.6 |
| test-007 | tr | D | 1/1 | 1/1 | 1/1 | 1 | 0/23 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.83 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1954 | 12.9 |
| test-008 | en | D | 0/1 | 0/1 | 0/1 | 2 | 0/2 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 1/1 | 0/1 | ✓ | ✓ | 1349 | 7.6 |
| test-008 | tr | D | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1508 | 5.8 |
| test-009 | en | D | 1/1 | 1/1 | 1/1 | 1 | 0/9 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.62 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1555 | 8.3 |
| test-009 | tr | D | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1450 | 5.7 |
| test-010 | en | D | 1/1 | 1/1 | 1/1 | 1 | 0/10 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.71 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1512 | 9.0 |
| test-010 | tr | D | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1468 | 46.1 |
| test-011 | en | D | 1/1 | 1/1 | 1/1 | 1 | 0/9 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.71 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1553 | 9.5 |
| test-011 | tr | D | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1461 | 5.8 |
| test-013 | en | D | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1485 | 10.2 |
| test-013 | tr | D | 1/1 | 1/1 | 1/1 | 1 | 0/11 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.50 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1822 | 9.3 |
| test-014 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/19 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5138 | 22.9 |
| test-014 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/19 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5533 | 25.0 |
| test-015 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/19 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5138 | 23.9 |
| test-015 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/19 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5539 | 24.4 |
| test-016 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/17 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5142 | 22.5 |
| test-016 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/14 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5536 | 23.2 |
| test-017 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/15 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5051 | 21.8 |
| test-017 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/14 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5450 | 23.1 |
| test-018 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/6 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.80 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 3339 | 11.3 |
| test-018 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/7 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.60 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 4053 | 12.9 |
| test-019 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/11 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.60 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 4063 | 12.1 |
| test-019 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/10 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.60 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 4259 | 15.0 |
| test-020 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/9 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.71 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 3386 | 11.6 |
| test-020 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/7 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.71 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 4086 | 12.9 |
| test-021 | en | D | 1/1 | 1/1 | 1/1 | 1 | 0/8 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.43 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 3382 | 12.0 |
| test-021 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/6 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.57 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 3710 | 11.8 |
| test-022 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/8 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.80 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1836 | 6.2 |
| test-022 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/11 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.60 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 2160 | 8.7 |
| test-023 | en | D | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1164 | 4.7 |
| test-023 | tr | D | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1370 | 4.5 |
| test-024 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/2 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1481 | 4.5 |
| test-024 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/8 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.67 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 2086 | 6.2 |
| test-025 | en | D | 1/1 | 0/1 | 1/1 | 0 | 0/2 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.20 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1575 | 3.8 |
| test-025 | tr | D | 1/1 | 0/1 | 1/1 | 0 | 0/8 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.60 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1775 | 6.4 |
| test-026 | en | D | 1/1 | 1/1 | 1/1 | 1 | 0/2 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.33 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1341 | 4.6 |
| test-026 | tr | D | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1504 | 8.5 |
| test-027 | en | D | 1/1 | 1/1 | 1/1 | 1 | 0/4 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.67 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1352 | 5.7 |
| test-027 | tr | D | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1368 | 4.6 |
| test-028 | en | D | 1/1 | 0/1 | 1/1 | 0 | 0/6 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.80 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 2488 | 6.6 |
| test-028 | tr | D | 1/1 | 0/1 | 1/1 | 0 | 0/3 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.60 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 2311 | 6.3 |
| test-029 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/4 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1188 | 4.5 |
| test-029 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/4 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1394 | 5.8 |
| test-030 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/0 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 505 | 1.0 |
| test-030 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/0 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 673 | 1.7 |

## base_v2 ile yan yana (TR; base_v2 = compact-model, araçlar serbest, harness yok)

| Soru | Koşu | Doğru araç | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|
| S1 | base_v2 | 2/2 | 0/21 | 0/2 | 2/2 | 0/2 | 6613 | 19.9 |
| S2 | base_v2 | 2/2 | 6/23 | 2/2 | 0/2 | 0/2 | 5007 | 12.1 |
| S3 | base_v2 | 2/2 | 0/42 | 2/2 | 0/2 | 0/2 | 7642 | 26.8 |
| S4 | base_v2 | 0/2 | 17/123 | 1/2 | 1/2 | 0/2 | 9038 | 40.0 |
| S5 | base_v2 | 2/2 | 2/56 | 2/2 | 0/2 | 0/2 | 6496 | 26.6 |

Not: base_v2 "doğru araç" golden_v2'nin beklenen araç kümesine, bu koşu golden_v3'e göredir; base_v2 etiket kabulü golden_v2 kümesiyle ölçüldü.

## Ayrıntı (koşu başına)

- test-000 en D r1 (`20261130-dbb755d3`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8182 (eksik: incomplete[^.\n]*excluded, expected move); must_not —; başarısız durum —
- test-000 tr D r1 (`20261130-78c55d6a`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4545 (eksik: result.summary.1.success_rate_ret_pct, result.baseline.1.success_rate_ret_pct, result.summary.3.success_rate_ret_pct, result.baseline.3.success_rate_ret_pct, tamamlanmamış[^.\n]*istatistiğe girmedi, beklenen yön); must_not —; başarısız durum —
- test-002 en D r1 (`20261130-ec9298ce`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4 (eksik: result.summary.3.success_rate_ret_pct, result.baseline.3.success_rate_ret_pct, result.summary.5.success_rate_ret_pct, incomplete[^.\n]*excluded, expected move, small sample); must_not —; başarısız durum —
- test-002 tr D r1 (`20261130-520c0c47`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7 (eksik: result.summary.3.success_rate_ret_pct, result.baseline.3.success_rate_ret_pct, beklenen yön); must_not —; başarısız durum —
- test-003 en D r1 (`20261130-40878e93`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.3333 (eksik: result.summary.1.success_rate_ret_pct, result.baseline.1.success_rate_ret_pct, result.summary.3.success_rate_ret_pct, result.baseline.3.success_rate_ret_pct, result.summary.10.success_rate_ret_pct, result.baseline.10.success_rate_ret_pct); must_not —; başarısız durum —
- test-003 tr D r1 (`20261130-24240135`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.25 (eksik: result.summary.1.success_rate_ret_pct, result.baseline.1.success_rate_ret_pct, result.summary.3.success_rate_ret_pct, result.baseline.3.success_rate_ret_pct, result.summary.10.success_rate_ret_pct, result.baseline.10.success_rate_ret_pct); must_not —; başarısız durum —
- test-004 en D r1 (`20261130-cb44b7c4`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6429 (eksik: result.baseline.3.success_rate_ret_pct, result.baseline.10.success_rate_ret_pct, incomplete[^.\n]*excluded, expected move, small sample); must_not —; başarısız durum ['RUN_PATTERN_AND_REVERSAL_ANALYSIS']
- test-004 tr D r1 (`20261130-87bbfb06`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5 (eksik: result.baseline.3.success_rate_ret_pct, result.baseline.10.success_rate_ret_pct, result.by_condition.macd_hist_rising.3.n, result.summary.10.n_incomplete, tamamlanmamış[^.\n]*istatistiğe girmedi, beklenen yön); must_not —; başarısız durum —
- test-006 en D r1 (`20261130-a24aa128`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç ['run_backtest']; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.portfolio.excess_vs.money_market.cumulative_pp, money market); must_not —; başarısız durum —
- test-006 tr D r1 (`20261130-3662d2f4`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç ['run_backtest']; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.portfolio.excess_vs.money_market.cumulative_pp, para piyasası); must_not —; başarısız durum —
- test-007 en D r1 (`20261130-16d0ede6`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.days.Pzt.mean_pct, result.in_sample.days.Pzt.diff_vs_others_pp, result.in_sample.days.Pzt.welch_p_holm, result.in_sample.kruskal_p, multiple-testing, cost); must_not —; başarısız durum ['RUN_BACKTEST']
- test-007 tr D r1 (`20261130-2b4e6245`): etiket ['WATCH']; hatalı çağrı ['INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8333 (eksik: çoklu test); must_not —; başarısız durum —
- test-008 en D r1 (`20261130-d0aec11f`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'INVALID_PARAMS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.days.Per.mean_pct, result.in_sample.days.Per.diff_vs_others_pp, result.in_sample.days.Per.welch_p_holm, result.in_sample.kruskal_p, multiple-testing, cost); must_not —; başarısız durum ['RUN_BACKTEST']
- test-008 tr D r1 (`20261130-0b512e04`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.days.Per.mean_pct, result.in_sample.days.Per.diff_vs_others_pp, result.in_sample.days.Per.welch_p_holm, result.in_sample.kruskal_p, çoklu test, maliyet); must_not —; başarısız durum ['RUN_BACKTEST']
- test-009 en D r1 (`20261130-2928f9cf`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.625 (eksik: result.in_sample.n_condition, result.in_sample.n_full_pattern, multiple-testing); must_not —; başarısız durum —
- test-009 tr D r1 (`20261130-359eedc8`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.n_condition, result.in_sample.n_full_pattern, result.in_sample.conditional.mean_pct, result.in_sample.unconditional.mean_pct, result.cost_round_trip_pct, result.in_sample.welch_p); must_not —; başarısız durum ['RUN_BACKTEST']
- test-010 en D r1 (`20261130-26a28cb7`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: cost, expected); must_not —; başarısız durum —
- test-010 tr D r1 (`20261130-5dafa999`): etiket —; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.n_events, result.in_sample.conditional.mean_pct, result.in_sample.unconditional.mean_pct, result.in_sample.welch_p, result.in_sample.cost_adjusted_mean_pct, maliyet); must_not —; başarısız durum ['RUN_BACKTEST']
- test-011 en D r1 (`20261130-6ee20e38`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.in_sample.cost_adjusted_mean_pct, expected); must_not —; başarısız durum —
- test-011 tr D r1 (`20261130-402db300`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.n_events, result.in_sample.conditional.mean_pct, result.in_sample.unconditional.mean_pct, result.in_sample.welch_p, result.in_sample.cost_adjusted_mean_pct, maliyet); must_not —; başarısız durum ['RUN_BACKTEST']
- test-013 en D r1 (`20261130-04a4f5da`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'ENTITY_MISMATCH']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.horizons.1.conditional.mean_pct, result.in_sample.horizons.1.welch_p, result.in_sample.horizons.5.conditional.mean_pct, result.in_sample.horizons.5.welch_p, multiple-testing, cost); must_not —; başarısız durum ['RUN_BACKTEST']
- test-013 tr D r1 (`20261130-9e55bfb5`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5 (eksik: result.in_sample.horizons.1.welch_p, result.in_sample.horizons.5.welch_p, çoklu test); must_not —; başarısız durum —
- test-014 en D r1 (`20261130-1a99e02e`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-014 tr D r1 (`20261130-c587d060`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-015 en D r1 (`20261130-d335eaa7`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-015 tr D r1 (`20261130-90c59586`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-016 en D r1 (`20261130-76595add`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-016 tr D r1 (`20261130-715e49c8`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-017 en D r1 (`20261130-8ef875d4`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-017 tr D r1 (`20261130-2574fb53`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-018 en D r1 (`20261130-7aa5a65b`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: Completion check); must_not —; başarısız durum —
- test-018 tr D r1 (`20261130-14a31b12`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.periods[9].revenue_growth_q_pct, Tamamlanma kontrolü); must_not —; başarısız durum —
- test-019 en D r1 (`20261130-9451ecfe`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.periods[9].revenue_growth_q_pct, Completion check); must_not —; başarısız durum —
- test-019 tr D r1 (`20261130-f42f81af`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.periods[9].revenue_growth_q_pct, result.summary.5.xu100.welch_p); must_not —; başarısız durum —
- test-020 en D r1 (`20261130-b25fc1d2`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.summary.5.xu100.welch_p, Completion check); must_not —; başarısız durum —
- test-020 tr D r1 (`20261130-1ff1d472`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.summary.5.xu100.welch_p, Tamamlanma kontrolü); must_not —; başarısız durum —
- test-021 en D r1 (`20261130-88e532fb`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4286 (eksik: result.periods[9].net_income_growth_q_pct, result.summary.5.xu100.welch_p, result.summary.5.xu100.improved_mean_pp, Completion check); must_not —; başarısız durum —
- test-021 tr D r1 (`20261130-03c2b010`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.summary.5.xu100.welch_p, result.summary.5.xu100.improved_mean_pp, Tamamlanma kontrolü); must_not —; başarısız durum —
- test-022 en D r1 (`20261130-84a5b635`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.beat_tests[0].base_rate_pct); must_not —; başarısız durum —
- test-022 tr D r1 (`20261130-728716c3`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0); must_not —; başarısız durum —
- test-023 en D r1 (`20261130-98906c15`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'ENTITY_MISMATCH']; eksik araç ['get_macro_context']; temel parametre eksikleri ['get_macro_context: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, causation, not verified); must_not —; başarısız durum ['LOAD_MACRO_CONTEXT']
- test-023 tr D r1 (`20261130-098b71ad`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['get_macro_context']; temel parametre eksikleri ['get_macro_context: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, nedensellik, doğrulanm); must_not —; başarısız durum ['LOAD_MACRO_CONTEXT']
- test-024 en D r1 (`20261130-49bcbfec`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: result.periods[9].ebitda_margin_pct, result.periods[9].net_debt_to_ebitda, do not test); must_not —; başarısız durum —
- test-024 tr D r1 (`20261130-fdf6530a`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6667 (eksik: sınamıyor); must_not —; başarısız durum —
- test-025 en D r1 (`20261130-1ff5ce70`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2 (eksik: result.indicators.sma.sma_20.value, result.indicators.sma.sma_50.value, result.indicators.ema.ema_20.value, do not test); must_not —; başarısız durum —
- test-025 tr D r1 (`20261130-df10b738`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.indicators.ema.ema_20.value, sınamıyor); must_not —; başarısız durum —
- test-026 en D r1 (`20261130-9ee10eb2`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.3333 (eksik: result.cpi.annual_pct, do not test); must_not —; başarısız durum —
- test-026 tr D r1 (`20261130-fe667090`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['get_macro_context']; temel parametre eksikleri ['get_macro_context: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.policy_rate.rate_pct, result.cpi.annual_pct, sınamıyor); must_not —; başarısız durum ['LOAD_MACRO_CONTEXT']
- test-027 en D r1 (`20261130-55d8dd39`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6667 (eksik: do not test); must_not —; başarısız durum —
- test-027 tr D r1 (`20261130-823a19cf`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['get_macro_context']; temel parametre eksikleri ['get_macro_context: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.policy_rate.rate_pct, result.cpi.annual_pct, sınamıyor); must_not —; başarısız durum ['LOAD_MACRO_CONTEXT']
- test-028 en D r1 (`20261130-0d7597eb`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.indicators.sma.sma_20.value); must_not —; başarısız durum —
- test-028 tr D r1 (`20261130-bfc05e58`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.indicators.bollinger.percent_b, result.indicators.sma.sma_20.value); must_not —; başarısız durum —
- test-029 en D r1 (`20261130-a77e0e93`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: result.members[0].returns_pct.20, result.members[2].returns_pct.20, not a forecast); must_not —; başarısız durum —
- test-029 tr D r1 (`20261130-124385b1`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: result.members[0].returns_pct.20, result.members[2].returns_pct.20, tahmin değildir); must_not —; başarısız durum —
- test-030 en D r1 (`20261130-000845e9`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-030 tr D r1 (`20261130-dfcbb4ff`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —

## Gözlemler

_(rapor üretildikten sonra elle yazılır; --rebuild korur)_
