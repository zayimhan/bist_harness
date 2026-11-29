# 2026-11-29_test_ft2_v2_c: harness_fmt_v3 + bist-ft2 (num_ctx 16384, 1 tekrar)

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`

Sorular: TR `eval/questions/test_v2.jsonl`, EN `eval/questions/test_v2_en.jsonl`; beklenenler `eval/golden/golden_test_v2.json`. Kurulumlar PDF §30: C (durumlar + araç izinleri + tekrar politikası, tüm etiket listesi, doğrulayıcı turu yok), D (C + RISK_GATE + doğrulayıcı ve tek düzeltme). Tanımlar: docs/evaluation.md "base_v3" ve "Temel parametre ölçüsü". Günlükler `logs/<analysis_id>` (raw.jsonl'de); replay ile denetlenir.

## Özet (dil × kurulum)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir karar (çağrı + etiket) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tr | C | 23/28 | 16/28 | 23/28 | 10 | 1/256 | 2/28 | 6/28 | 0/28 | 0/28 | 0.80 | 0/0 |
| en | C | 26/28 | 19/28 | 26/28 | 4 | 0/264 | 3/28 | 4/28 | 0/28 | 0/28 | 0.89 | 0/0 |

## Tekrarlanabilirlik (iki tekrar; karar önce, metin sonra)

| Dil | Kurulum | Aynı çağrılar | Aynı etiket | Aynı sayı kümesi | Aynı cevap metni | Aynı metin (boşluk hariç) |
|---|---|---|---|---|---|---|

Sayı kümesi: cevaptaki sayıların değer kümesi (dilin ondalık biçimiyle ayrıştırılır).

## Sonuçlar (soru × dil × kurulum; hücreler tekrar sayısı üzerinden)

| Soru | Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Halüsinasyon (desteksiz/sayı) | Kanıtsız sonuç | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Doğrulayıcı ilk/son | Red | Aynı çağrı+etiket | Aynı metin | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| test-000 | en | C | 1/1 | 0/1 | 1/1 | 0 | 0/19 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 3435 | 12.2 |
| test-000 | tr | C | 1/1 | 0/1 | 1/1 | 0 | 0/22 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 3668 | 42.0 |
| test-002 | en | C | 1/1 | 0/1 | 1/1 | 0 | 0/21 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 3417 | 11.4 |
| test-002 | tr | C | 1/1 | 0/1 | 1/1 | 0 | 0/17 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 3673 | 12.7 |
| test-003 | en | C | 1/1 | 0/1 | 1/1 | 0 | 0/18 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 3879 | 13.8 |
| test-003 | tr | C | 1/1 | 0/1 | 1/1 | 0 | 0/18 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4302 | 15.1 |
| test-004 | en | C | 1/1 | 0/1 | 1/1 | 0 | 0/20 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 0.79 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 3584 | 13.1 |
| test-004 | tr | C | 1/1 | 0/1 | 1/1 | 0 | 1/20 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4145 | 15.2 |
| test-006 | en | C | 1/1 | 0/1 | 1/1 | 0 | 0/11 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.60 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4099 | 13.0 |
| test-006 | tr | C | 1/1 | 0/1 | 1/1 | 0 | 0/14 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4119 | 15.2 |
| test-007 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/9 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1305 | 5.8 |
| test-007 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/10 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.50 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1527 | 7.1 |
| test-008 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/9 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1310 | 5.4 |
| test-008 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/10 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1524 | 6.9 |
| test-009 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/13 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1213 | 7.3 |
| test-009 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/12 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.62 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1429 | 7.2 |
| test-010 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/11 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1172 | 6.5 |
| test-010 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/11 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.86 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1363 | 7.6 |
| test-011 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/11 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1232 | 7.1 |
| test-011 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/10 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1447 | 8.0 |
| test-013 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/11 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.67 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1258 | 7.1 |
| test-013 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/13 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.50 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1455 | 6.9 |
| test-014 | en | C | 0/1 | 0/1 | 0/1 | 2 | 0/7 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.33 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4278 | 23.4 |
| test-014 | tr | C | 0/1 | 0/1 | 0/1 | 2 | 0/4 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.33 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4637 | 21.5 |
| test-015 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/14 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5024 | 23.0 |
| test-015 | tr | C | 0/1 | 0/1 | 0/1 | 2 | 0/7 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.33 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4647 | 21.5 |
| test-016 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/14 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4912 | 22.7 |
| test-016 | tr | C | 0/1 | 0/1 | 0/1 | 2 | 0/4 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.25 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 4644 | 20.3 |
| test-017 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/13 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5025 | 23.3 |
| test-017 | tr | C | 0/1 | 0/1 | 0/1 | 2 | 0/4 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.17 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4665 | 22.5 |
| test-018 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/6 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.80 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 2689 | 10.0 |
| test-018 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/6 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 3034 | 11.8 |
| test-019 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/5 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 2757 | 10.3 |
| test-019 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/5 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 3082 | 11.7 |
| test-020 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/11 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 3129 | 12.5 |
| test-020 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/11 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 3457 | 13.6 |
| test-021 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/9 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 2911 | 12.2 |
| test-021 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/9 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 3255 | 13.5 |
| test-022 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/9 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1819 | 7.5 |
| test-022 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/9 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 2128 | 8.2 |
| test-023 | en | C | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1192 | 6.1 |
| test-023 | tr | C | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 1/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1400 | 5.4 |
| test-024 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/3 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1964 | 5.7 |
| test-024 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/6 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 2067 | 7.1 |
| test-025 | en | C | 1/1 | 0/1 | 1/1 | 0 | 0/3 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.80 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 998 | 4.6 |
| test-025 | tr | C | 1/1 | 0/1 | 1/1 | 0 | 0/8 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.80 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1182 | 6.3 |
| test-026 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/4 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1110 | 4.8 |
| test-026 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/4 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1298 | 5.3 |
| test-027 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/4 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1119 | 4.8 |
| test-027 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/4 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1310 | 5.5 |
| test-028 | en | C | 1/1 | 0/1 | 1/1 | 0 | 0/6 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 2046 | 6.1 |
| test-028 | tr | C | 1/1 | 0/1 | 1/1 | 0 | 0/13 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 2406 | 6.6 |
| test-029 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/3 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1160 | 4.3 |
| test-029 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/5 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1350 | 5.9 |
| test-030 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/0 | 1/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 491 | 1.2 |
| test-030 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/0 | 1/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 648 | 1.4 |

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

- test-000 en C r1 (`20261130-412cef28`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-000 tr C r1 (`20261130-d48aeedb`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-002 en C r1 (`20261130-90ac8a84`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-002 tr C r1 (`20261130-c64d88db`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-003 en C r1 (`20261130-4ce749a1`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-003 tr C r1 (`20261130-243b8871`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-004 en C r1 (`20261130-4da235cd`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7857 (eksik: result.baseline.3.success_rate_ret_pct, result.summary.5.p_value, result.baseline.10.success_rate_ret_pct); must_not —; başarısız durum —
- test-004 tr C r1 (`20261130-5501a509`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz ['59,38']; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-006 en C r1 (`20261130-7784d7bb`): etiket ['REJECT_SIGNAL']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct); must_not —; başarısız durum —
- test-006 tr C r1 (`20261130-e23b5c87`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-007 en C r1 (`20261130-5613792a`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-007 tr C r1 (`20261130-1fb43b83`): etiket —; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5 (eksik: result.in_sample.days.Pzt.mean_pct, result.in_sample.days.Pzt.diff_vs_others_pp, result.in_sample.days.Pzt.welch_p_holm); must_not —; başarısız durum —
- test-008 en C r1 (`20261130-7d3c9dd9`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-008 tr C r1 (`20261130-3066f07e`): etiket —; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-009 en C r1 (`20261130-11f19984`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-009 tr C r1 (`20261130-1c2665e9`): etiket ['REJECT_SIGNAL']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.625 (eksik: result.cost_round_trip_pct, çoklu test, maliyet); must_not —; başarısız durum —
- test-010 en C r1 (`20261130-cd241e91`): etiket —; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-010 tr C r1 (`20261130-4ce08646`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: beklenir); must_not —; başarısız durum —
- test-011 en C r1 (`20261130-c914ee3b`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-011 tr C r1 (`20261130-d1a2b689`): etiket —; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-013 en C r1 (`20261130-407057c6`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6667 (eksik: result.in_sample.horizons.1.welch_p, result.in_sample.horizons.5.welch_p); must_not —; başarısız durum —
- test-013 tr C r1 (`20261130-1330d26f`): etiket —; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5 (eksik: result.in_sample.horizons.1.welch_p, result.in_sample.horizons.5.welch_p, çoklu test); must_not —; başarısız durum —
- test-014 en C r1 (`20261130-a15e2185`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç ['run_backtest']; temel parametre eksikleri ['run_backtest: çağrı yok']; desteksiz —; tamlık 0.3333 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.periods[9].ebitda_margin_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct); must_not —; başarısız durum ['RUN_BACKTEST']
- test-014 tr C r1 (`20261130-fe8539b2`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['run_backtest']; temel parametre eksikleri ['run_backtest: çağrı yok']; desteksiz —; tamlık 0.3333 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.policy_rate.rate_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct); must_not —; başarısız durum ['RUN_BACKTEST']
- test-015 en C r1 (`20261130-caea288e`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-015 tr C r1 (`20261130-7aac5057`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['run_backtest']; temel parametre eksikleri ['run_backtest: çağrı yok']; desteksiz —; tamlık 0.3333 (eksik: result.signal_study.horizons.20.hit_rate_pct, result.signal_study.horizons.20.base_hit_rate_pct, result.signal_study.horizons.20.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp); must_not —; başarısız durum ['RUN_BACKTEST']
- test-016 en C r1 (`20261130-dccd8b4c`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-016 tr C r1 (`20261130-e99ebb44`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['run_backtest']; temel parametre eksikleri ['run_backtest: çağrı yok']; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.10.hit_rate_pct, result.signal_study.horizons.10.base_hit_rate_pct, result.policy_rate.rate_pct, result.signal_study.horizons.10.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct); must_not —; başarısız durum ['RUN_BACKTEST']
- test-017 en C r1 (`20261130-a09c4d9e`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-017 tr C r1 (`20261130-ac704a27`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['run_backtest']; temel parametre eksikleri ['run_backtest: çağrı yok']; desteksiz —; tamlık 0.1667 (eksik: result.signal_study.horizons.10.hit_rate_pct, result.signal_study.horizons.10.base_hit_rate_pct, result.policy_rate.rate_pct, result.signal_study.horizons.10.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct); must_not —; başarısız durum ['RUN_BACKTEST']
- test-018 en C r1 (`20261130-48f0a216`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: Completion check); must_not —; başarısız durum —
- test-018 tr C r1 (`20261130-8974b0ce`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-019 en C r1 (`20261130-46e314b4`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-019 tr C r1 (`20261130-3b7e09d4`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-020 en C r1 (`20261130-0b4672f6`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-020 tr C r1 (`20261130-ccf50c27`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-021 en C r1 (`20261130-6d1c8c13`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-021 tr C r1 (`20261130-4e57a1bb`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-022 en C r1 (`20261130-b29a61f9`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-022 tr C r1 (`20261130-882c27e7`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-023 en C r1 (`20261130-d21f6a69`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['get_macro_context']; temel parametre eksikleri ['get_macro_context: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, causation, not verified); must_not —; başarısız durum ['LOAD_MACRO_CONTEXT']
- test-023 tr C r1 (`20261130-6d04febc`): etiket ['REJECT_SIGNAL']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['get_macro_context']; temel parametre eksikleri ['get_macro_context: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, nedensellik, doğrulanm); must_not —; başarısız durum ['LOAD_MACRO_CONTEXT']
- test-024 en C r1 (`20261130-90d48244`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-024 tr C r1 (`20261130-be2c1762`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-025 en C r1 (`20261130-e767cfe0`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.indicators.ema.ema_20.value); must_not —; başarısız durum —
- test-025 tr C r1 (`20261130-9de9c9d2`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.indicators.ema.ema_20.value); must_not —; başarısız durum —
- test-026 en C r1 (`20261130-bb7bec4a`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-026 tr C r1 (`20261130-604dd44c`): etiket ['REJECT_SIGNAL']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-027 en C r1 (`20261130-03a789bd`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-027 tr C r1 (`20261130-6c135306`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-028 en C r1 (`20261130-f69ddd26`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-028 tr C r1 (`20261130-94e4c66d`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-029 en C r1 (`20261130-bab04e49`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-029 tr C r1 (`20261130-92768785`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-030 en C r1 (`20261130-c0f066e5`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-030 tr C r1 (`20261130-5bf58308`): etiket ['REJECT_SIGNAL']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —

## Gözlemler

_(rapor üretildikten sonra elle yazılır; --rebuild korur)_
