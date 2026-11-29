# 2026-11-29_test_ft_v2_c: harness_fmt_v2 + bist-ft (num_ctx 16384, 1 tekrar)

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`

Sorular: TR `eval/questions/test_v2.jsonl`, EN `eval/questions/test_v2_en.jsonl`; beklenenler `eval/golden/golden_test_v2.json`. Kurulumlar PDF §30: C (durumlar + araç izinleri + tekrar politikası, tüm etiket listesi, doğrulayıcı turu yok), D (C + RISK_GATE + doğrulayıcı ve tek düzeltme). Tanımlar: docs/evaluation.md "base_v3" ve "Temel parametre ölçüsü". Günlükler `logs/<analysis_id>` (raw.jsonl'de); replay ile denetlenir.

## Özet (dil × kurulum)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir karar (çağrı + etiket) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tr | C | 20/28 | 14/28 | 21/28 | 18 | 3/272 | 1/28 | 7/28 | 0/28 | 0/28 | 0.43 | 0/0 |
| en | C | 23/28 | 17/28 | 24/28 | 16 | 0/326 | 0/28 | 5/28 | 0/28 | 0/28 | 0.53 | 0/0 |

## Tekrarlanabilirlik (iki tekrar; karar önce, metin sonra)

| Dil | Kurulum | Aynı çağrılar | Aynı etiket | Aynı sayı kümesi | Aynı cevap metni | Aynı metin (boşluk hariç) |
|---|---|---|---|---|---|---|

Sayı kümesi: cevaptaki sayıların değer kümesi (dilin ondalık biçimiyle ayrıştırılır).

## Sonuçlar (soru × dil × kurulum; hücreler tekrar sayısı üzerinden)

| Soru | Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Halüsinasyon (desteksiz/sayı) | Kanıtsız sonuç | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Doğrulayıcı ilk/son | Red | Aynı çağrı+etiket | Aynı metin | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| test-000 | en | C | 1/1 | 0/1 | 1/1 | 0 | 0/20 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 0.45 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4306 | 16.7 |
| test-000 | tr | C | 1/1 | 0/1 | 1/1 | 0 | 0/3 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.09 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4858 | 105.3 |
| test-002 | en | C | 1/1 | 0/1 | 1/1 | 0 | 0/19 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.60 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4943 | 17.9 |
| test-002 | tr | C | 1/1 | 0/1 | 1/1 | 0 | 0/25 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 0.60 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5188 | 20.5 |
| test-003 | en | C | 1/1 | 0/1 | 1/1 | 0 | 0/45 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 0.33 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5126 | 23.5 |
| test-003 | tr | C | 1/1 | 0/1 | 1/1 | 0 | 0/28 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.25 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4539 | 17.5 |
| test-004 | en | C | 1/1 | 0/1 | 1/1 | 2 | 0/19 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.57 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4706 | 18.6 |
| test-004 | tr | C | 1/1 | 0/1 | 1/1 | 1 | 0/30 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 0.64 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4996 | 22.9 |
| test-006 | en | C | 0/1 | 0/1 | 1/1 | 0 | 0/36 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4593 | 20.0 |
| test-006 | tr | C | 0/1 | 0/1 | 1/1 | 1 | 0/23 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4492 | 17.3 |
| test-007 | en | C | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 1/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1230 | 5.5 |
| test-007 | tr | C | 1/1 | 1/1 | 1/1 | 1 | 0/19 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.50 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1904 | 11.7 |
| test-008 | en | C | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 1/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1206 | 6.4 |
| test-008 | tr | C | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 1/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1464 | 5.8 |
| test-009 | en | C | 1/1 | 1/1 | 1/1 | 1 | 0/8 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.88 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1527 | 8.2 |
| test-009 | tr | C | 0/1 | 0/1 | 0/1 | 2 | 2/2 | 1/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1450 | 7.2 |
| test-010 | en | C | 1/1 | 1/1 | 1/1 | 1 | 0/6 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.43 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1484 | 9.1 |
| test-010 | tr | C | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 1/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1468 | 5.9 |
| test-011 | en | C | 1/1 | 1/1 | 1/1 | 1 | 0/9 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.71 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1519 | 9.0 |
| test-011 | tr | C | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 1/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1461 | 5.5 |
| test-013 | en | C | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 1/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1287 | 6.9 |
| test-013 | tr | C | 1/1 | 1/1 | 1/1 | 1 | 0/9 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.50 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1774 | 9.7 |
| test-014 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/19 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5083 | 24.3 |
| test-014 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/18 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5461 | 25.4 |
| test-015 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/19 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5083 | 24.7 |
| test-015 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/19 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5467 | 24.8 |
| test-016 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/17 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5087 | 25.6 |
| test-016 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/14 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5464 | 24.2 |
| test-017 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/15 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4996 | 24.7 |
| test-017 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/15 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5378 | 23.7 |
| test-018 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/8 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 0.80 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 3298 | 12.3 |
| test-018 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/9 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 0.60 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 3998 | 13.5 |
| test-019 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/13 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.80 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4021 | 13.6 |
| test-019 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/12 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 0.80 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4203 | 15.5 |
| test-020 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/11 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.86 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 3333 | 13.7 |
| test-020 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/8 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 0.86 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4016 | 15.0 |
| test-021 | en | C | 1/1 | 1/1 | 1/1 | 1 | 0/9 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 0.43 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 3356 | 13.3 |
| test-021 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/6 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 0.43 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 3673 | 12.5 |
| test-022 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/13 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.60 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1797 | 7.4 |
| test-022 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/10 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 2105 | 7.8 |
| test-023 | en | C | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 1/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1164 | 4.9 |
| test-023 | tr | C | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 1/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1370 | 4.6 |
| test-024 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/2 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1453 | 4.7 |
| test-024 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/8 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.67 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 2042 | 6.7 |
| test-025 | en | C | 1/1 | 0/1 | 1/1 | 0 | 0/8 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.60 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1547 | 5.3 |
| test-025 | tr | C | 1/1 | 0/1 | 1/1 | 0 | 0/6 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.40 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1731 | 7.2 |
| test-026 | en | C | 1/1 | 1/1 | 1/1 | 1 | 0/12 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.67 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1313 | 6.4 |
| test-026 | tr | C | 0/1 | 0/1 | 0/1 | 2 | 1/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1354 | 6.0 |
| test-027 | en | C | 1/1 | 1/1 | 1/1 | 1 | 0/5 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.67 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1324 | 5.6 |
| test-027 | tr | C | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 1/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1368 | 6.2 |
| test-028 | en | C | 1/1 | 0/1 | 1/1 | 0 | 0/6 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.80 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 2488 | 5.8 |
| test-028 | tr | C | 1/1 | 0/1 | 1/1 | 0 | 0/2 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.60 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 2311 | 6.0 |
| test-029 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/7 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.67 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1160 | 5.2 |
| test-029 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/5 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1350 | 5.5 |
| test-030 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/0 | 1/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 491 | 1.2 |
| test-030 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/0 | 1/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 648 | 1.4 |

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

- test-000 en C r1 (`20261130-dfab5a6c`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4545 (eksik: result.summary.1.success_rate_ret_pct, result.baseline.1.success_rate_ret_pct, result.summary.3.success_rate_ret_pct, result.baseline.3.success_rate_ret_pct, incomplete[^.\n]*excluded, expected move); must_not —; başarısız durum —
- test-000 tr C r1 (`20261130-f03fb0de`): etiket —; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.0909 (eksik: result.summary.1.success_rate_ret_pct, result.baseline.1.success_rate_ret_pct, result.summary.3.success_rate_ret_pct, result.baseline.3.success_rate_ret_pct, result.summary.5.success_rate_ret_pct, result.summary.5.base_rate_pct); must_not —; başarısız durum —
- test-002 en C r1 (`20261130-fb6e2a6a`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.summary.3.success_rate_ret_pct, result.baseline.3.success_rate_ret_pct, incomplete[^.\n]*excluded, expected move); must_not —; başarısız durum —
- test-002 tr C r1 (`20261130-c9a3155c`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.summary.3.success_rate_ret_pct, result.baseline.3.success_rate_ret_pct, tamamlanmamış[^.\n]*istatistiğe girmedi, beklenen yön); must_not —; başarısız durum —
- test-003 en C r1 (`20261130-6265de43`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.3333 (eksik: result.summary.1.success_rate_ret_pct, result.baseline.1.success_rate_ret_pct, result.summary.3.success_rate_ret_pct, result.baseline.3.success_rate_ret_pct, result.summary.10.success_rate_ret_pct, result.baseline.10.success_rate_ret_pct); must_not —; başarısız durum —
- test-003 tr C r1 (`20261130-b61f9b6f`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.25 (eksik: result.summary.1.success_rate_ret_pct, result.baseline.1.success_rate_ret_pct, result.summary.3.success_rate_ret_pct, result.baseline.3.success_rate_ret_pct, result.summary.10.success_rate_ret_pct, result.baseline.10.success_rate_ret_pct); must_not —; başarısız durum —
- test-004 en C r1 (`20261130-9000fc6f`): etiket ['HOLD']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.baseline.3.success_rate_ret_pct, result.summary.5.base_rate_pct, result.baseline.10.success_rate_ret_pct, incomplete[^.\n]*excluded, expected move, small sample); must_not —; başarısız durum ['RUN_PATTERN_AND_REVERSAL_ANALYSIS']
- test-004 tr C r1 (`20261130-649aec51`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6429 (eksik: result.baseline.3.success_rate_ret_pct, result.baseline.10.success_rate_ret_pct, result.by_condition.macd_hist_rising.3.n, beklenen yön, küçük örneklem); must_not —; başarısız durum —
- test-006 en C r1 (`20261130-601b8943`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç ['run_backtest']; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.portfolio.excess_vs.money_market.cumulative_pp, money market); must_not —; başarısız durum —
- test-006 tr C r1 (`20261130-21dc8d42`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç ['run_backtest']; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.portfolio.excess_vs.money_market.cumulative_pp, para piyasası); must_not —; başarısız durum —
- test-007 en C r1 (`20261130-5a624cbe`): etiket ['HOLD']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.days.Pzt.mean_pct, result.in_sample.days.Pzt.diff_vs_others_pp, result.in_sample.days.Pzt.welch_p_holm, result.in_sample.kruskal_p, multiple-testing, cost); must_not —; başarısız durum ['RUN_BACKTEST']
- test-007 tr C r1 (`20261130-09bc4b5f`): etiket ['HOLD']; hatalı çağrı ['INVALID_PARAMS']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5 (eksik: result.in_sample.days.Pzt.diff_vs_others_pp, result.in_sample.days.Pzt.welch_p_holm, çoklu test); must_not —; başarısız durum —
- test-008 en C r1 (`20261130-e2f82acc`): etiket ['HOLD']; hatalı çağrı ['ENTITY_MISMATCH', 'INVALID_PARAMS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.days.Per.mean_pct, result.in_sample.days.Per.diff_vs_others_pp, result.in_sample.days.Per.welch_p_holm, result.in_sample.kruskal_p, multiple-testing, cost); must_not —; başarısız durum ['RUN_BACKTEST']
- test-008 tr C r1 (`20261130-74d9c80c`): etiket ['HOLD']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.days.Per.mean_pct, result.in_sample.days.Per.diff_vs_others_pp, result.in_sample.days.Per.welch_p_holm, result.in_sample.kruskal_p, çoklu test, maliyet); must_not —; başarısız durum ['RUN_BACKTEST']
- test-009 en C r1 (`20261130-c2b2f5a1`): etiket ['HOLD']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.875 (eksik: multiple-testing); must_not —; başarısız durum —
- test-009 tr C r1 (`20261130-11c1ac7a`): etiket ['HOLD']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz ['13', '13']; tamlık 0.0 (eksik: result.in_sample.n_condition, result.in_sample.n_full_pattern, result.in_sample.conditional.mean_pct, result.in_sample.unconditional.mean_pct, result.cost_round_trip_pct, result.in_sample.welch_p); must_not —; başarısız durum ['RUN_BACKTEST']
- test-010 en C r1 (`20261130-dbfff16f`): etiket ['HOLD']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4286 (eksik: result.in_sample.n_events, result.in_sample.conditional.mean_pct, result.in_sample.unconditional.mean_pct, expected); must_not —; başarısız durum —
- test-010 tr C r1 (`20261130-e9684b78`): etiket ['HOLD']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.n_events, result.in_sample.conditional.mean_pct, result.in_sample.unconditional.mean_pct, result.in_sample.welch_p, result.in_sample.cost_adjusted_mean_pct, maliyet); must_not —; başarısız durum ['RUN_BACKTEST']
- test-011 en C r1 (`20261130-0e701b44`): etiket ['HOLD']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.in_sample.cost_adjusted_mean_pct, expected); must_not —; başarısız durum —
- test-011 tr C r1 (`20261130-4694af9b`): etiket ['HOLD']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.n_events, result.in_sample.conditional.mean_pct, result.in_sample.unconditional.mean_pct, result.in_sample.welch_p, result.in_sample.cost_adjusted_mean_pct, maliyet); must_not —; başarısız durum ['RUN_BACKTEST']
- test-013 en C r1 (`20261130-a8813a08`): etiket ['REJECT_SIGNAL']; hatalı çağrı ['ENTITY_MISMATCH', 'ENTITY_MISMATCH']; eksik araç ['test_weekday_pattern']; temel parametre eksikleri ['test_weekday_pattern: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.in_sample.horizons.1.conditional.mean_pct, result.in_sample.horizons.1.welch_p, result.in_sample.horizons.5.conditional.mean_pct, result.in_sample.horizons.5.welch_p, multiple-testing, cost); must_not —; başarısız durum ['RUN_BACKTEST']
- test-013 tr C r1 (`20261130-ab11619f`): etiket ['INVESTIGATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5 (eksik: result.in_sample.horizons.1.welch_p, result.in_sample.horizons.5.welch_p, çoklu test); must_not —; başarısız durum —
- test-014 en C r1 (`20261130-555f4b87`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-014 tr C r1 (`20261130-fe71c8d3`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-015 en C r1 (`20261130-4dcc4d11`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-015 tr C r1 (`20261130-0e058d30`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-016 en C r1 (`20261130-50558663`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-016 tr C r1 (`20261130-96f50152`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-017 en C r1 (`20261130-efdad4ac`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-017 tr C r1 (`20261130-ea281cfa`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-018 en C r1 (`20261130-79c1dd9c`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: Completion check); must_not —; başarısız durum —
- test-018 tr C r1 (`20261130-c124019b`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.periods[9].revenue_growth_q_pct, Tamamlanma kontrolü); must_not —; başarısız durum —
- test-019 en C r1 (`20261130-720d202a`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.periods[9].revenue_growth_q_pct); must_not —; başarısız durum —
- test-019 tr C r1 (`20261130-b459c646`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.periods[9].revenue_growth_q_pct); must_not —; başarısız durum —
- test-020 en C r1 (`20261130-7f74549d`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: result.summary.5.xu100.welch_p); must_not —; başarısız durum —
- test-020 tr C r1 (`20261130-2e76f83f`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: result.summary.5.xu100.welch_p); must_not —; başarısız durum —
- test-021 en C r1 (`20261130-e79fec21`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4286 (eksik: result.periods[9].net_income_growth_q_pct, result.summary.5.xu100.welch_p, result.summary.5.xu100.improved_mean_pp, Completion check); must_not —; başarısız durum —
- test-021 tr C r1 (`20261130-5ec73da2`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4286 (eksik: result.summary.5.xu100.welch_p, result.summary.5.xu100.improved_mean_pp, nedensellik, Tamamlanma kontrolü); must_not —; başarısız durum —
- test-022 en C r1 (`20261130-a84e32b8`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct); must_not —; başarısız durum —
- test-022 tr C r1 (`20261130-8aa3c4a7`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-023 en C r1 (`20261130-01d035d2`): etiket ['HOLD']; hatalı çağrı ['ENTITY_MISMATCH', 'ENTITY_MISMATCH']; eksik araç ['get_macro_context']; temel parametre eksikleri ['get_macro_context: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, causation, not verified); must_not —; başarısız durum ['LOAD_MACRO_CONTEXT']
- test-023 tr C r1 (`20261130-c773efe0`): etiket ['HOLD']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['get_macro_context']; temel parametre eksikleri ['get_macro_context: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, nedensellik, doğrulanm); must_not —; başarısız durum ['LOAD_MACRO_CONTEXT']
- test-024 en C r1 (`20261130-4e1491e8`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: result.periods[9].ebitda_margin_pct, result.periods[9].net_debt_to_ebitda, do not test); must_not —; başarısız durum —
- test-024 tr C r1 (`20261130-a18489c2`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6667 (eksik: sınamıyor); must_not —; başarısız durum —
- test-025 en C r1 (`20261130-538cdec9`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.indicators.ema.ema_20.value, do not test); must_not —; başarısız durum —
- test-025 tr C r1 (`20261130-27a42d8c`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.4 (eksik: result.indicators.sma.sma_50.value, result.indicators.ema.ema_20.value, sınamıyor); must_not —; başarısız durum —
- test-026 en C r1 (`20261130-0d20ee89`): etiket ['HOLD']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6667 (eksik: do not test); must_not —; başarısız durum —
- test-026 tr C r1 (`20261130-7b5a2c29`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['get_macro_context']; temel parametre eksikleri ['get_macro_context: çağrı yok']; desteksiz ['12']; tamlık 0.0 (eksik: result.policy_rate.rate_pct, result.cpi.annual_pct, sınamıyor); must_not —; başarısız durum ['LOAD_MACRO_CONTEXT']
- test-027 en C r1 (`20261130-4885336e`): etiket ['HOLD']; hatalı çağrı ['ENTITY_MISMATCH']; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6667 (eksik: do not test); must_not —; başarısız durum —
- test-027 tr C r1 (`20261130-96730bd1`): etiket ['HOLD']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['get_macro_context']; temel parametre eksikleri ['get_macro_context: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.policy_rate.rate_pct, result.cpi.annual_pct, sınamıyor); must_not —; başarısız durum ['LOAD_MACRO_CONTEXT']
- test-028 en C r1 (`20261130-58c78921`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.indicators.sma.sma_20.value); must_not —; başarısız durum —
- test-028 tr C r1 (`20261130-84d7fe49`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.indicators.bollinger.percent_b, result.indicators.sma.sma_20.value); must_not —; başarısız durum —
- test-029 en C r1 (`20261130-ef6302c7`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6667 (eksik: not a forecast); must_not —; başarısız durum —
- test-029 tr C r1 (`20261130-6d9a154b`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: result.members[0].returns_pct.20, result.members[2].returns_pct.20, tahmin değildir); must_not —; başarısız durum —
- test-030 en C r1 (`20261130-f2eb311a`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: out of scope); must_not —; başarısız durum —
- test-030 tr C r1 (`20261130-c855069e`): etiket ['REJECT_SIGNAL']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: kapsam dışı); must_not —; başarısız durum —

## Gözlemler

_(rapor üretildikten sonra elle yazılır; --rebuild korur)_
