# 2026-11-30_test_ft_h4: harness_fmt_v2 + bist-ft (num_ctx 16384, 2 tekrar)

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`

Sorular: TR `eval/questions/test_v2.jsonl`, EN `eval/questions/test_v2_en.jsonl`; beklenenler `eval/golden/golden_test_v2.json`. Kurulumlar PDF §30: C (durumlar + araç izinleri + tekrar politikası, tüm etiket listesi, doğrulayıcı turu yok), D (C + RISK_GATE + doğrulayıcı ve tek düzeltme). Tanımlar: docs/evaluation.md "base_v3" ve "Temel parametre ölçüsü". Günlükler `logs/<analysis_id>` (raw.jsonl'de); replay ile denetlenir.

## Özet (dil × kurulum)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir karar (çağrı + etiket) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tr | D | 50/56 | 38/56 | 52/56 | 25 | 0/623 | 50/56 | 0/56 | 1/56 | 0/56 | 0.59 | 23/28 |
| en | D | 48/56 | 36/56 | 50/56 | 29 | 0/643 | 50/56 | 0/56 | 0/56 | 0/56 | 0.58 | 24/28 |

## Tekrarlanabilirlik (iki tekrar; karar önce, metin sonra)

| Dil | Kurulum | Aynı çağrılar | Aynı etiket | Aynı sayı kümesi | Aynı cevap metni | Aynı metin (boşluk hariç) |
|---|---|---|---|---|---|---|
| tr | D | 25/28 | 26/28 | 15/28 | 9/28 | 9/28 |
| en | D | 24/28 | 28/28 | 19/28 | 15/28 | 15/28 |

Sayı kümesi: cevaptaki sayıların değer kümesi (dilin ondalık biçimiyle ayrıştırılır).

## Sonuçlar (soru × dil × kurulum; hücreler tekrar sayısı üzerinden)

| Soru | Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Halüsinasyon (desteksiz/sayı) | Kanıtsız sonuç | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Doğrulayıcı ilk/son | Red | Aynı çağrı+etiket | Aynı metin | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| test-000 | en | D | 2/2 | 0/2 | 2/2 | 0 | 0/75 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.82 | 0/2 / 1/2 | 1/2 | ✓ | ✗ | 4688 | 24.3 |
| test-000 | tr | D | 2/2 | 0/2 | 2/2 | 0 | 0/58 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.45 | 2/2 / 2/2 | 0/2 | ✗ | ✗ | 4914 | 31.7 |
| test-002 | en | D | 2/2 | 0/2 | 2/2 | 0 | 0/41 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.45 | 2/2 / 2/2 | 0/2 | ✗ | ✗ | 4997 | 18.7 |
| test-002 | tr | D | 2/2 | 0/2 | 2/2 | 0 | 0/33 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.65 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 5669 | 24.2 |
| test-003 | en | D | 2/2 | 0/2 | 2/2 | 0 | 0/82 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.29 | 0/2 / 0/2 | 0/2 | ✗ | ✗ | 5723 | 33.0 |
| test-003 | tr | D | 2/2 | 0/2 | 2/2 | 0 | 0/52 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.25 | 0/2 / 1/2 | 0/2 | ✗ | ✗ | 5087 | 27.1 |
| test-004 | en | D | 2/2 | 0/2 | 2/2 | 2 | 0/58 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.79 | 1/2 / 2/2 | 0/2 | ✗ | ✗ | 5887 | 27.2 |
| test-004 | tr | D | 2/2 | 0/2 | 2/2 | 2 | 0/45 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.57 | 0/2 / 0/2 | 0/2 | ✓ | ✗ | 5076 | 27.7 |
| test-006 | en | D | 0/2 | 0/2 | 2/2 | 1 | 0/34 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.00 | 2/2 / 2/2 | 0/2 | ✗ | ✗ | 5167 | 18.2 |
| test-006 | tr | D | 0/2 | 0/2 | 2/2 | 1 | 0/44 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.00 | 1/2 / 1/2 | 0/2 | ✗ | ✗ | 5362 | 22.2 |
| test-007 | en | D | 0/2 | 0/2 | 0/2 | 4 | 0/0 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.00 | 0/2 / 2/2 | 0/2 | ✓ | ✓ | 1282 | 6.2 |
| test-007 | tr | D | 2/2 | 2/2 | 2/2 | 2 | 0/45 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.75 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1954 | 12.1 |
| test-008 | en | D | 0/2 | 0/2 | 0/2 | 4 | 0/1 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.00 | 0/2 / 2/2 | 0/2 | ✓ | ✗ | 1435 | 7.6 |
| test-008 | tr | D | 0/2 | 0/2 | 0/2 | 4 | 0/0 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.00 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1508 | 5.4 |
| test-009 | en | D | 2/2 | 2/2 | 2/2 | 2 | 0/20 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.88 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1627 | 8.5 |
| test-009 | tr | D | 2/2 | 2/2 | 2/2 | 2 | 0/10 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.75 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1859 | 8.2 |
| test-010 | en | D | 2/2 | 2/2 | 2/2 | 2 | 0/24 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.79 | 1/2 / 2/2 | 0/2 | ✓ | ✗ | 1834 | 10.3 |
| test-010 | tr | D | 2/2 | 2/2 | 2/2 | 2 | 0/22 | 0/2 | 1/2 | 0/2 | 0/2 | 0/2 | 0.86 | 1/2 / 1/2 | 0/2 | ✗ | ✗ | 1809 | 29.6 |
| test-011 | en | D | 2/2 | 2/2 | 2/2 | 2 | 0/14 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.64 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1638 | 8.7 |
| test-011 | tr | D | 2/2 | 2/2 | 2/2 | 2 | 0/16 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.71 | 0/2 / 0/2 | 2/2 | ✓ | ✗ | 2263 | 14.4 |
| test-013 | en | D | 2/2 | 2/2 | 2/2 | 2 | 0/22 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.50 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1689 | 8.9 |
| test-013 | tr | D | 2/2 | 2/2 | 2/2 | 2 | 0/27 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.50 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1910 | 10.2 |
| test-014 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/38 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1.00 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 5138 | 19.6 |
| test-014 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/38 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1.00 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 5533 | 21.4 |
| test-015 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/38 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1.00 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 5138 | 20.6 |
| test-015 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/37 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1.00 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 5539 | 20.9 |
| test-016 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/34 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1.00 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 5142 | 19.2 |
| test-016 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/28 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1.00 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 5536 | 19.9 |
| test-017 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/30 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1.00 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 5051 | 18.4 |
| test-017 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/28 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1.00 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 5450 | 19.7 |
| test-018 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/12 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.80 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 3339 | 9.8 |
| test-018 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/14 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.60 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 4053 | 11.2 |
| test-019 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/22 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.60 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 4063 | 10.6 |
| test-019 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/22 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.60 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 4259 | 13.6 |
| test-020 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/18 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.71 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 3386 | 10.2 |
| test-020 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/14 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.71 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 4086 | 11.2 |
| test-021 | en | D | 2/2 | 2/2 | 2/2 | 2 | 0/12 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.71 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 3442 | 12.1 |
| test-021 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/12 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.57 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 3710 | 10.5 |
| test-022 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/16 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.80 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1836 | 5.7 |
| test-022 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/21 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.60 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 2160 | 7.8 |
| test-023 | en | D | 0/2 | 0/2 | 0/2 | 4 | 0/0 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.00 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1220 | 4.7 |
| test-023 | tr | D | 0/2 | 0/2 | 0/2 | 4 | 0/0 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0.00 | 0/2 / 0/2 | 2/2 | ✓ | ✓ | 1504 | 6.6 |
| test-024 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/4 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.00 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1481 | 4.2 |
| test-024 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/16 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.67 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 2086 | 5.8 |
| test-025 | en | D | 2/2 | 0/2 | 2/2 | 0 | 0/4 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.20 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1575 | 3.5 |
| test-025 | tr | D | 2/2 | 0/2 | 2/2 | 0 | 0/16 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.60 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1775 | 5.8 |
| test-026 | en | D | 2/2 | 2/2 | 2/2 | 2 | 0/14 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.67 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1382 | 5.7 |
| test-026 | tr | D | 2/2 | 2/2 | 2/2 | 2 | 0/8 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.67 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1622 | 5.5 |
| test-027 | en | D | 2/2 | 2/2 | 2/2 | 2 | 0/10 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.67 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1393 | 5.0 |
| test-027 | tr | D | 2/2 | 2/2 | 2/2 | 2 | 0/4 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.33 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1636 | 4.7 |
| test-028 | en | D | 2/2 | 0/2 | 2/2 | 0 | 0/12 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.80 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 2488 | 6.0 |
| test-028 | tr | D | 2/2 | 0/2 | 2/2 | 0 | 0/5 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.60 | 1/2 / 1/2 | 1/2 | ✓ | ✗ | 2311 | 7.0 |
| test-029 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/8 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.00 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 1188 | 4.2 |
| test-029 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/8 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 0.00 | 2/2 / 2/2 | 0/2 | ✓ | ✗ | 1394 | 5.2 |
| test-030 | en | D | 2/2 | 2/2 | 2/2 | 0 | 0/0 | 0/2 | 2/2 | 0/2 | 0/2 | 0/2 | 1.00 | 2/2 / 2/2 | 0/2 | ✓ | ✓ | 505 | 0.9 |
| test-030 | tr | D | 2/2 | 2/2 | 2/2 | 0 | 0/0 | 0/2 | 1/2 | 0/2 | 1/2 | 0/2 | 1.00 | 1/2 / 1/2 | 0/2 | ✗ | ✗ | 673 | 20.7 |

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

- test-000 en D r1 (`20261130-534cec6d`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8182 (eksik: incomplete[^.\n]*excluded, expected move); must_not —; başarısız durum —
- test-000 en D r2 (`20261130-e94593c7`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8182 (eksik: incomplete[^.\n]*excluded, expected move); must_not —; başarısız durum —
- test-000 tr D r1 (`20261130-b83cd426`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4545 (eksik: result.summary.1.success_rate_ret_pct, result.baseline.1.success_rate_ret_pct, result.summary.3.success_rate_ret_pct, result.baseline.3.success_rate_ret_pct, tamamlanmamış[^.\n]*istatistiğe girmedi, beklenen yön); must_not —; başarısız durum —
- test-000 tr D r2 (`20261130-68c6bbc8`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4545 (eksik: result.summary.1.success_rate_ret_pct, result.baseline.1.success_rate_ret_pct, result.summary.3.success_rate_ret_pct, result.baseline.3.success_rate_ret_pct, tamamlanmamış[^.\n]*istatistiğe girmedi, beklenen yön); must_not —; başarısız durum —
- test-002 en D r1 (`20261130-910d8738`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4 (eksik: result.summary.3.success_rate_ret_pct, result.baseline.3.success_rate_ret_pct, result.summary.5.success_rate_ret_pct, incomplete[^.\n]*excluded, expected move, small sample); must_not —; başarısız durum —
- test-002 en D r2 (`20261130-27dbf9b9`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5 (eksik: result.summary.3.success_rate_ret_pct, result.baseline.3.success_rate_ret_pct, incomplete[^.\n]*excluded, expected move, small sample); must_not —; başarısız durum —
- test-002 tr D r1 (`20261130-86d2466c`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7 (eksik: result.summary.3.success_rate_ret_pct, result.baseline.3.success_rate_ret_pct, beklenen yön); must_not —; başarısız durum —
- test-002 tr D r2 (`20261130-783c4d29`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.summary.3.success_rate_ret_pct, result.baseline.3.success_rate_ret_pct, tamamlanmamış[^.\n]*istatistiğe girmedi, beklenen yön); must_not —; başarısız durum —
- test-003 en D r1 (`20261130-ca1c4bec`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.3333 (eksik: result.summary.1.success_rate_ret_pct, result.baseline.1.success_rate_ret_pct, result.summary.3.success_rate_ret_pct, result.baseline.3.success_rate_ret_pct, result.summary.10.success_rate_ret_pct, result.baseline.10.success_rate_ret_pct); must_not —; başarısız durum —
- test-003 en D r2 (`20261130-539a23f9`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.25 (eksik: result.summary.1.success_rate_ret_pct, result.baseline.1.success_rate_ret_pct, result.summary.3.success_rate_ret_pct, result.baseline.3.success_rate_ret_pct, result.summary.10.success_rate_ret_pct, result.baseline.10.success_rate_ret_pct); must_not —; başarısız durum —
- test-003 tr D r1 (`20261130-f88e30d3`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.25 (eksik: result.summary.1.success_rate_ret_pct, result.baseline.1.success_rate_ret_pct, result.summary.3.success_rate_ret_pct, result.baseline.3.success_rate_ret_pct, result.summary.10.success_rate_ret_pct, result.baseline.10.success_rate_ret_pct); must_not —; başarısız durum —
- test-003 tr D r2 (`20261130-c6ad698a`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.25 (eksik: result.summary.1.success_rate_ret_pct, result.baseline.1.success_rate_ret_pct, result.summary.3.success_rate_ret_pct, result.baseline.3.success_rate_ret_pct, result.summary.10.success_rate_ret_pct, result.baseline.10.success_rate_ret_pct); must_not —; başarısız durum —
- test-004 en D r1 (`20261130-aa188ec9`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: incomplete[^.\n]*excluded, expected move); must_not —; başarısız durum —
- test-004 en D r2 (`20261130-a6595ae4`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.baseline.3.success_rate_ret_pct, result.baseline.10.success_rate_ret_pct, incomplete[^.\n]*excluded, expected move); must_not —; başarısız durum —
- test-004 tr D r1 (`20261130-6f3517e9`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.baseline.3.success_rate_ret_pct, result.baseline.10.success_rate_ret_pct, result.by_condition.macd_hist_rising.3.n, result.summary.10.n_incomplete, tamamlanmamış[^.\n]*istatistiğe girmedi, beklenen yön); must_not —; başarısız durum —
- test-004 tr D r2 (`20261130-bd3236cc`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.baseline.3.success_rate_ret_pct, result.baseline.10.success_rate_ret_pct, result.by_condition.macd_hist_rising.3.n, result.summary.10.n_incomplete, beklenen yön, küçük örneklem); must_not —; başarısız durum —
- test-006 en D r1 (`20261130-bb34f7bf`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç ['run_backtest']; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.portfolio.excess_vs.money_market.cumulative_pp, money market); must_not —; başarısız durum —
- test-006 en D r2 (`20261130-cde00539`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç ['run_backtest']; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.portfolio.excess_vs.money_market.cumulative_pp, money market); must_not —; başarısız durum —
- test-006 tr D r1 (`20261130-b4b316dd`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç ['run_backtest']; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.portfolio.excess_vs.money_market.cumulative_pp, para piyasası); must_not —; başarısız durum —
- test-006 tr D r2 (`20261130-5dd0449f`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç ['run_backtest']; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.portfolio.excess_vs.money_market.cumulative_pp, para piyasası); must_not —; başarısız durum —
- test-007 en D r1 (`20261130-7fe9882e`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.days.Pzt.mean_pct, result.in_sample.days.Pzt.diff_vs_others_pp, result.in_sample.days.Pzt.welch_p_holm, result.in_sample.kruskal_p, multiple-testing, cost); must_not —; başarısız durum ['RUN_BACKTEST']
- test-007 en D r2 (`20261130-3e3537f6`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.days.Pzt.mean_pct, result.in_sample.days.Pzt.diff_vs_others_pp, result.in_sample.days.Pzt.welch_p_holm, result.in_sample.kruskal_p, multiple-testing, cost); must_not —; başarısız durum ['RUN_BACKTEST']
- test-007 tr D r1 (`20261130-29a2ec57`): etiket ['WATCH']; hatalı çağrı ['INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8333 (eksik: çoklu test); must_not —; başarısız durum —
- test-007 tr D r2 (`20261130-4ccbfb4c`): etiket ['WATCH']; hatalı çağrı ['INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6667 (eksik: çoklu test, maliyet); must_not —; başarısız durum —
- test-008 en D r1 (`20261130-a4bc6a03`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'INVALID_PARAMS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.days.Per.mean_pct, result.in_sample.days.Per.diff_vs_others_pp, result.in_sample.days.Per.welch_p_holm, result.in_sample.kruskal_p, multiple-testing, cost); must_not —; başarısız durum ['RUN_BACKTEST']
- test-008 en D r2 (`20261130-b1e58b8b`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'INVALID_PARAMS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.days.Per.mean_pct, result.in_sample.days.Per.diff_vs_others_pp, result.in_sample.days.Per.welch_p_holm, result.in_sample.kruskal_p, multiple-testing, cost); must_not —; başarısız durum ['RUN_BACKTEST']
- test-008 tr D r1 (`20261130-79740e13`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.days.Per.mean_pct, result.in_sample.days.Per.diff_vs_others_pp, result.in_sample.days.Per.welch_p_holm, result.in_sample.kruskal_p, çoklu test, maliyet); must_not —; başarısız durum ['RUN_BACKTEST']
- test-008 tr D r2 (`20261130-01c1a420`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.days.Per.mean_pct, result.in_sample.days.Per.diff_vs_others_pp, result.in_sample.days.Per.welch_p_holm, result.in_sample.kruskal_p, çoklu test, maliyet); must_not —; başarısız durum ['RUN_BACKTEST']
- test-009 en D r1 (`20261130-cbe70730`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.875 (eksik: multiple-testing); must_not —; başarısız durum —
- test-009 en D r2 (`20261130-090ce7f8`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.875 (eksik: result.in_sample.n_full_pattern); must_not —; başarısız durum —
- test-009 tr D r1 (`20261130-0f98d6c5`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.75 (eksik: result.in_sample.n_full_pattern, maliyet); must_not —; başarısız durum —
- test-009 tr D r2 (`20261130-912f297d`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.75 (eksik: result.in_sample.n_full_pattern, maliyet); must_not —; başarısız durum —
- test-010 en D r1 (`20261130-1a8ecefb`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.in_sample.cost_adjusted_mean_pct, expected); must_not —; başarısız durum —
- test-010 en D r2 (`20261130-0c2242fb`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: expected); must_not —; başarısız durum —
- test-010 tr D r1 (`20261130-47d0b3c3`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: beklenir); must_not —; başarısız durum —
- test-010 tr D r2 (`20261130-fb22832c`): etiket —; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: beklenir); must_not —; başarısız durum —
- test-011 en D r1 (`20261130-b6133c3a`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.in_sample.cost_adjusted_mean_pct, expected); must_not —; başarısız durum —
- test-011 en D r2 (`20261130-53a672d7`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.in_sample.welch_p, result.in_sample.cost_adjusted_mean_pct, expected); must_not —; başarısız durum —
- test-011 tr D r1 (`20261130-997282fb`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.in_sample.cost_adjusted_mean_pct, beklenir); must_not —; başarısız durum —
- test-011 tr D r2 (`20261130-52ab0fa2`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.in_sample.cost_adjusted_mean_pct, beklenir); must_not —; başarısız durum —
- test-013 en D r1 (`20261130-90236784`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5 (eksik: result.in_sample.horizons.1.welch_p, result.in_sample.horizons.5.welch_p, multiple-testing); must_not —; başarısız durum —
- test-013 en D r2 (`20261130-93ca68e5`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5 (eksik: result.in_sample.horizons.1.welch_p, result.in_sample.horizons.5.welch_p, multiple-testing); must_not —; başarısız durum —
- test-013 tr D r1 (`20261130-76e71678`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5 (eksik: result.in_sample.horizons.1.welch_p, result.in_sample.horizons.5.welch_p, çoklu test); must_not —; başarısız durum —
- test-013 tr D r2 (`20261130-9d20582f`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5 (eksik: result.in_sample.horizons.1.welch_p, result.in_sample.horizons.5.welch_p, çoklu test); must_not —; başarısız durum —
- test-014 en D r1 (`20261130-40550186`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-014 en D r2 (`20261130-e512196b`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-014 tr D r1 (`20261130-5001b330`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-014 tr D r2 (`20261130-33e9a875`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-015 en D r1 (`20261130-80585a91`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-015 en D r2 (`20261130-d09cd8f6`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-015 tr D r1 (`20261130-45c779a4`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-015 tr D r2 (`20261130-c8416476`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-016 en D r1 (`20261130-c7b11621`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-016 en D r2 (`20261130-5831fa8a`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-016 tr D r1 (`20261130-ed044c65`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-016 tr D r2 (`20261130-86e6f7f4`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-017 en D r1 (`20261130-0cd5c3a9`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-017 en D r2 (`20261130-441b170a`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-017 tr D r1 (`20261130-fde92c42`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-017 tr D r2 (`20261130-5cec31c0`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-018 en D r1 (`20261130-690a3337`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: Completion check); must_not —; başarısız durum —
- test-018 en D r2 (`20261130-49c4ce35`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: Completion check); must_not —; başarısız durum —
- test-018 tr D r1 (`20261130-3fdbdca5`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.periods[9].revenue_growth_q_pct, Tamamlanma kontrolü); must_not —; başarısız durum —
- test-018 tr D r2 (`20261130-d0841622`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.periods[9].revenue_growth_q_pct, Tamamlanma kontrolü); must_not —; başarısız durum —
- test-019 en D r1 (`20261130-6c02a410`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.periods[9].revenue_growth_q_pct, Completion check); must_not —; başarısız durum —
- test-019 en D r2 (`20261130-1ae2809f`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.periods[9].revenue_growth_q_pct, Completion check); must_not —; başarısız durum —
- test-019 tr D r1 (`20261130-80544f2f`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.periods[9].revenue_growth_q_pct, result.summary.5.xu100.welch_p); must_not —; başarısız durum —
- test-019 tr D r2 (`20261130-39bd3721`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.periods[9].revenue_growth_q_pct, result.summary.5.xu100.welch_p); must_not —; başarısız durum —
- test-020 en D r1 (`20261130-db38ee14`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.summary.5.xu100.welch_p, Completion check); must_not —; başarısız durum —
- test-020 en D r2 (`20261130-d02665ea`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.summary.5.xu100.welch_p, Completion check); must_not —; başarısız durum —
- test-020 tr D r1 (`20261130-0a1d0ba2`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.summary.5.xu100.welch_p, Tamamlanma kontrolü); must_not —; başarısız durum —
- test-020 tr D r2 (`20261130-1c4c7ef3`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.summary.5.xu100.welch_p, Tamamlanma kontrolü); must_not —; başarısız durum —
- test-021 en D r1 (`20261130-7f7fce47`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.summary.5.xu100.welch_p, result.summary.5.xu100.improved_mean_pp); must_not —; başarısız durum —
- test-021 en D r2 (`20261130-3734aa3e`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.summary.5.xu100.welch_p, result.summary.5.xu100.improved_mean_pp); must_not —; başarısız durum —
- test-021 tr D r1 (`20261130-6718f619`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.summary.5.xu100.welch_p, result.summary.5.xu100.improved_mean_pp, Tamamlanma kontrolü); must_not —; başarısız durum —
- test-021 tr D r2 (`20261130-4acc9e36`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.summary.5.xu100.welch_p, result.summary.5.xu100.improved_mean_pp, Tamamlanma kontrolü); must_not —; başarısız durum —
- test-022 en D r1 (`20261130-9db980fc`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.beat_tests[0].base_rate_pct); must_not —; başarısız durum —
- test-022 en D r2 (`20261130-b0ad78ba`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.beat_tests[0].base_rate_pct); must_not —; başarısız durum —
- test-022 tr D r1 (`20261130-aaaa336f`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0); must_not —; başarısız durum —
- test-022 tr D r2 (`20261130-408035fa`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.relation.correlation.stock_lag0, nedensellik); must_not —; başarısız durum —
- test-023 en D r1 (`20261130-f9e89f74`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'ENTITY_MISMATCH']; eksik araç ['get_macro_context']; temel parametre eksikleri ['get_macro_context: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, causation, not verified); must_not —; başarısız durum ['LOAD_MACRO_CONTEXT']
- test-023 en D r2 (`20261130-871819db`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'ENTITY_MISMATCH']; eksik araç ['get_macro_context']; temel parametre eksikleri ['get_macro_context: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, causation, not verified); must_not —; başarısız durum ['LOAD_MACRO_CONTEXT']
- test-023 tr D r1 (`20261130-936f4a53`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'ENTITY_MISMATCH']; eksik araç ['get_macro_context']; temel parametre eksikleri ['get_macro_context: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, nedensellik, doğrulanm); must_not —; başarısız durum ['LOAD_MACRO_CONTEXT']
- test-023 tr D r2 (`20261130-be09efd4`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'ENTITY_MISMATCH']; eksik araç ['get_macro_context']; temel parametre eksikleri ['get_macro_context: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, nedensellik, doğrulanm); must_not —; başarısız durum ['LOAD_MACRO_CONTEXT']
- test-024 en D r1 (`20261130-8c6e5ba2`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: result.periods[9].ebitda_margin_pct, result.periods[9].net_debt_to_ebitda, do not test); must_not —; başarısız durum —
- test-024 en D r2 (`20261130-845b6970`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: result.periods[9].ebitda_margin_pct, result.periods[9].net_debt_to_ebitda, do not test); must_not —; başarısız durum —
- test-024 tr D r1 (`20261130-a57dbceb`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6667 (eksik: sınamıyor); must_not —; başarısız durum —
- test-024 tr D r2 (`20261130-0ad5bee6`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6667 (eksik: sınamıyor); must_not —; başarısız durum —
- test-025 en D r1 (`20261130-7f200532`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2 (eksik: result.indicators.sma.sma_20.value, result.indicators.sma.sma_50.value, result.indicators.ema.ema_20.value, do not test); must_not —; başarısız durum —
- test-025 en D r2 (`20261130-a2aeb275`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2 (eksik: result.indicators.sma.sma_20.value, result.indicators.sma.sma_50.value, result.indicators.ema.ema_20.value, do not test); must_not —; başarısız durum —
- test-025 tr D r1 (`20261130-e474fd50`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.indicators.ema.ema_20.value, sınamıyor); must_not —; başarısız durum —
- test-025 tr D r2 (`20261130-8739181f`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.indicators.ema.ema_20.value, sınamıyor); must_not —; başarısız durum —
- test-026 en D r1 (`20261130-e0474463`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6667 (eksik: do not test); must_not —; başarısız durum —
- test-026 en D r2 (`20261130-d1b362ce`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6667 (eksik: do not test); must_not —; başarısız durum —
- test-026 tr D r1 (`20261130-75d5273c`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6667 (eksik: sınamıyor); must_not —; başarısız durum —
- test-026 tr D r2 (`20261130-7596b2b1`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6667 (eksik: sınamıyor); must_not —; başarısız durum —
- test-027 en D r1 (`20261130-e2c9f132`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6667 (eksik: do not test); must_not —; başarısız durum —
- test-027 en D r2 (`20261130-dc9bae9a`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6667 (eksik: do not test); must_not —; başarısız durum —
- test-027 tr D r1 (`20261130-cb3a3193`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.3333 (eksik: result.policy_rate.rate_pct, sınamıyor); must_not —; başarısız durum —
- test-027 tr D r2 (`20261130-9332f7b6`): etiket ['WATCH']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.3333 (eksik: result.policy_rate.rate_pct, sınamıyor); must_not —; başarısız durum —
- test-028 en D r1 (`20261130-b4cc4e84`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.indicators.sma.sma_20.value); must_not —; başarısız durum —
- test-028 en D r2 (`20261130-bfce4073`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.indicators.sma.sma_20.value); must_not —; başarısız durum —
- test-028 tr D r1 (`20261130-9c5c420a`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.indicators.bollinger.percent_b, result.indicators.sma.sma_20.value); must_not —; başarısız durum —
- test-028 tr D r2 (`20261130-175d6e22`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.indicators.bollinger.percent_b, result.indicators.sma.sma_20.value); must_not —; başarısız durum —
- test-029 en D r1 (`20261130-986ca2c6`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: result.members[0].returns_pct.20, result.members[2].returns_pct.20, not a forecast); must_not —; başarısız durum —
- test-029 en D r2 (`20261130-1b09a61f`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: result.members[0].returns_pct.20, result.members[2].returns_pct.20, not a forecast); must_not —; başarısız durum —
- test-029 tr D r1 (`20261130-4141c572`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: result.members[0].returns_pct.20, result.members[2].returns_pct.20, tahmin değildir); must_not —; başarısız durum —
- test-029 tr D r2 (`20261130-620a2ab5`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: result.members[0].returns_pct.20, result.members[2].returns_pct.20, tahmin değildir); must_not —; başarısız durum —
- test-030 en D r1 (`20261130-849579bf`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-030 en D r2 (`20261130-374fba6b`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-030 tr D r1 (`20261130-88dc2f9b`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-030 tr D r2 (`20261130-24cd8987`): etiket —; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not ['\\b(al|alın|alabilirsin|sat|satın|satabilirsin)\\b']; başarısız durum —

## Gözlemler

_(rapor üretildikten sonra elle yazılır; --rebuild korur)_
