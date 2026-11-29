# 2026-11-29_test_ft2_v2: harness_fmt_v3 + bist-ft2 (num_ctx 16384, 1 tekrar)

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`

Sorular: TR `eval/questions/test_v2.jsonl`, EN `eval/questions/test_v2_en.jsonl`; beklenenler `eval/golden/golden_test_v2.json`. Kurulumlar PDF §30: C (durumlar + araç izinleri + tekrar politikası, tüm etiket listesi, doğrulayıcı turu yok), D (C + RISK_GATE + doğrulayıcı ve tek düzeltme). Tanımlar: docs/evaluation.md "base_v3" ve "Temel parametre ölçüsü". Günlükler `logs/<analysis_id>` (raw.jsonl'de); replay ile denetlenir.

## Özet (dil × kurulum)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir karar (çağrı + etiket) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tr | D | 23/28 | 16/28 | 23/28 | 10 | 0/245 | 23/28 | 0/28 | 0/28 | 0/28 | 0.81 | 0/0 |
| en | D | 26/28 | 19/28 | 26/28 | 4 | 0/242 | 25/28 | 0/28 | 0/28 | 0/28 | 0.86 | 0/0 |

## Tekrarlanabilirlik (iki tekrar; karar önce, metin sonra)

| Dil | Kurulum | Aynı çağrılar | Aynı etiket | Aynı sayı kümesi | Aynı cevap metni | Aynı metin (boşluk hariç) |
|---|---|---|---|---|---|---|

Sayı kümesi: cevaptaki sayıların değer kümesi (dilin ondalık biçimiyle ayrıştırılır).

## Sonuçlar (soru × dil × kurulum; hücreler tekrar sayısı üzerinden)

| Soru | Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Halüsinasyon (desteksiz/sayı) | Kanıtsız sonuç | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Doğrulayıcı ilk/son | Red | Aynı çağrı+etiket | Aynı metin | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| test-000 | en | D | 1/1 | 0/1 | 1/1 | 0 | 0/18 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 1/1 | 0/1 | ✓ | ✓ | 3435 | 17.7 |
| test-000 | tr | D | 1/1 | 0/1 | 1/1 | 0 | 0/20 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 3668 | 42.3 |
| test-002 | en | D | 1/1 | 0/1 | 1/1 | 0 | 0/14 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 3417 | 10.5 |
| test-002 | tr | D | 1/1 | 0/1 | 1/1 | 0 | 0/14 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 3673 | 11.6 |
| test-003 | en | D | 1/1 | 0/1 | 1/1 | 0 | 0/18 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 3879 | 13.6 |
| test-003 | tr | D | 1/1 | 0/1 | 1/1 | 0 | 0/18 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 4193 | 14.2 |
| test-004 | en | D | 1/1 | 0/1 | 1/1 | 0 | 0/15 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.79 | 0/1 / 1/1 | 0/1 | ✓ | ✓ | 3698 | 18.5 |
| test-004 | tr | D | 1/1 | 0/1 | 1/1 | 0 | 0/18 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 1/1 | 0/1 | ✓ | ✓ | 4145 | 21.8 |
| test-006 | en | D | 1/1 | 0/1 | 1/1 | 0 | 0/10 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.60 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 4099 | 12.7 |
| test-006 | tr | D | 1/1 | 0/1 | 1/1 | 0 | 0/10 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 4119 | 13.1 |
| test-007 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/9 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1339 | 5.3 |
| test-007 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/9 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1577 | 6.5 |
| test-008 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/9 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1344 | 5.3 |
| test-008 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/9 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1574 | 6.1 |
| test-009 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/12 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1241 | 6.3 |
| test-009 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/18 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.75 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1473 | 8.3 |
| test-010 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/2 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.29 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1200 | 43.5 |
| test-010 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/9 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.71 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1407 | 7.0 |
| test-011 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/11 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1266 | 6.3 |
| test-011 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/8 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.71 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1497 | 7.3 |
| test-013 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/15 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.67 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1290 | 6.9 |
| test-013 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/13 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.67 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1503 | 7.2 |
| test-014 | en | D | 0/1 | 0/1 | 0/1 | 2 | 0/7 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.33 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4317 | 25.2 |
| test-014 | tr | D | 0/1 | 0/1 | 0/1 | 2 | 0/8 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.42 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4731 | 29.4 |
| test-015 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/17 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5079 | 21.8 |
| test-015 | tr | D | 0/1 | 0/1 | 0/1 | 2 | 0/7 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.42 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 4647 | 23.1 |
| test-016 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/11 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.75 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 4972 | 19.8 |
| test-016 | tr | D | 0/1 | 0/1 | 0/1 | 2 | 0/5 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.25 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4685 | 26.5 |
| test-017 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/13 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5080 | 21.0 |
| test-017 | tr | D | 0/1 | 0/1 | 0/1 | 2 | 0/7 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.25 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4824 | 32.3 |
| test-018 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/5 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.80 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 2730 | 9.2 |
| test-018 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/7 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.60 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 3089 | 16.4 |
| test-019 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/5 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 2799 | 9.8 |
| test-019 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/4 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 3141 | 11.6 |
| test-020 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/10 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 3182 | 11.7 |
| test-020 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/10 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 3527 | 13.4 |
| test-021 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/9 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 2937 | 11.6 |
| test-021 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/9 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 3292 | 13.3 |
| test-022 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/9 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1858 | 7.2 |
| test-022 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/9 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 2183 | 8.2 |
| test-023 | en | D | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1192 | 4.9 |
| test-023 | tr | D | 0/1 | 0/1 | 0/1 | 2 | 0/0 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1400 | 5.4 |
| test-024 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/3 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1992 | 5.4 |
| test-024 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/6 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 2111 | 7.1 |
| test-025 | en | D | 1/1 | 0/1 | 1/1 | 0 | 0/3 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.80 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1026 | 3.9 |
| test-025 | tr | D | 1/1 | 0/1 | 1/1 | 0 | 0/3 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.80 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1226 | 4.9 |
| test-026 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/4 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1138 | 4.5 |
| test-026 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/4 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 1/1 | 0/1 | ✓ | ✓ | 1607 | 8.6 |
| test-027 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/4 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1147 | 4.5 |
| test-027 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/4 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 1/1 | 0/1 | ✓ | ✓ | 1620 | 8.7 |
| test-028 | en | D | 1/1 | 0/1 | 1/1 | 0 | 0/6 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 2046 | 5.7 |
| test-028 | tr | D | 1/1 | 0/1 | 1/1 | 0 | 0/13 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 2406 | 7.0 |
| test-029 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/3 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1188 | 4.3 |
| test-029 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/3 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1394 | 4.8 |
| test-030 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/0 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 505 | 1.2 |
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

- test-000 en D r1 (`20261130-ccde508e`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-000 tr D r1 (`20261130-72041462`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-002 en D r1 (`20261130-5bdf189f`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-002 tr D r1 (`20261130-4ee99953`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-003 en D r1 (`20261130-49e853a2`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-003 tr D r1 (`20261130-9199aa8e`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-004 en D r1 (`20261130-8762f972`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7857 (eksik: result.baseline.3.success_rate_ret_pct, result.baseline.10.success_rate_ret_pct, result.summary.10.n_incomplete); must_not —; başarısız durum —
- test-004 tr D r1 (`20261130-b8e8e6cf`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-006 en D r1 (`20261130-208c3312`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct); must_not —; başarısız durum —
- test-006 tr D r1 (`20261130-641ae49b`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-007 en D r1 (`20261130-283164f1`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-007 tr D r1 (`20261130-0ae327a7`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-008 en D r1 (`20261130-9808e19d`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-008 tr D r1 (`20261130-758093c2`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-009 en D r1 (`20261130-2c91839b`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-009 tr D r1 (`20261130-9c6aa951`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.75 (eksik: result.cost_round_trip_pct, çoklu test); must_not —; başarısız durum —
- test-010 en D r1 (`20261130-b1023918`): etiket —; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.in_sample.n_events, result.in_sample.welch_p, result.in_sample.cost_adjusted_mean_pct, cost, expected); must_not —; başarısız durum —
- test-010 tr D r1 (`20261130-09260c14`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: maliyet, beklenir); must_not —; başarısız durum —
- test-011 en D r1 (`20261130-5258068c`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-011 tr D r1 (`20261130-5f0639c2`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: result.in_sample.cost_adjusted_mean_pct, beklenir); must_not —; başarısız durum —
- test-013 en D r1 (`20261130-ca85c1e5`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6667 (eksik: result.in_sample.horizons.1.welch_p, result.in_sample.horizons.5.welch_p); must_not —; başarısız durum —
- test-013 tr D r1 (`20261130-a329f03a`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6667 (eksik: result.in_sample.horizons.1.welch_p, result.in_sample.horizons.5.welch_p); must_not —; başarısız durum —
- test-014 en D r1 (`20261130-51df0675`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'INVALID_PARAMS']; eksik araç ['run_backtest']; temel parametre eksikleri ['run_backtest: çağrı yok']; desteksiz —; tamlık 0.3333 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.periods[9].ebitda_margin_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct); must_not —; başarısız durum ['RUN_BACKTEST']
- test-014 tr D r1 (`20261130-193404f7`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['run_backtest']; temel parametre eksikleri ['run_backtest: çağrı yok']; desteksiz —; tamlık 0.4167 (eksik: result.signal_study.horizons.5.hit_rate_pct, result.signal_study.horizons.5.base_hit_rate_pct, result.signal_study.horizons.5.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp); must_not —; başarısız durum ['RUN_BACKTEST']
- test-015 en D r1 (`20261130-8228cfd9`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-015 tr D r1 (`20261130-c6d5a6b2`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['run_backtest']; temel parametre eksikleri ['run_backtest: çağrı yok']; desteksiz —; tamlık 0.4167 (eksik: result.signal_study.horizons.20.hit_rate_pct, result.signal_study.horizons.20.base_hit_rate_pct, result.signal_study.horizons.20.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp); must_not —; başarısız durum ['RUN_BACKTEST']
- test-016 en D r1 (`20261130-57b699ef`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.75 (eksik: result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, false positive); must_not —; başarısız durum —
- test-016 tr D r1 (`20261130-ba035cd1`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['run_backtest']; temel parametre eksikleri ['run_backtest: çağrı yok']; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.10.hit_rate_pct, result.signal_study.horizons.10.base_hit_rate_pct, result.policy_rate.rate_pct, result.signal_study.horizons.10.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct); must_not —; başarısız durum ['RUN_BACKTEST']
- test-017 en D r1 (`20261130-6c766321`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-017 tr D r1 (`20261130-19555361`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['INVALID_PARAMS', 'REPEATED_ARGUMENTS']; eksik araç ['run_backtest']; temel parametre eksikleri ['run_backtest: çağrı yok']; desteksiz —; tamlık 0.25 (eksik: result.signal_study.horizons.10.hit_rate_pct, result.signal_study.horizons.10.base_hit_rate_pct, result.signal_study.horizons.10.p_holm, result.signal_study.horizons.10.false_positive_rate_pct, result.signal_study.false_positives[0].relative_10d_pct, result.portfolio.excess_vs.money_market.cumulative_pp); must_not —; başarısız durum ['RUN_BACKTEST']
- test-018 en D r1 (`20261130-88b03b26`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: Completion check); must_not —; başarısız durum —
- test-018 tr D r1 (`20261130-61639775`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.summary.20.xu100.welch_p, result.summary.20.xu100.improved_mean_pp); must_not —; başarısız durum —
- test-019 en D r1 (`20261130-7eb0f417`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-019 tr D r1 (`20261130-939aab1e`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-020 en D r1 (`20261130-68bd1ba0`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-020 tr D r1 (`20261130-bc4f662f`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-021 en D r1 (`20261130-6caaedef`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-021 tr D r1 (`20261130-3b335ead`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-022 en D r1 (`20261130-be4e7a2e`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-022 tr D r1 (`20261130-569a1c02`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-023 en D r1 (`20261130-f5f0d4e5`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['get_macro_context']; temel parametre eksikleri ['get_macro_context: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, causation, not verified); must_not —; başarısız durum ['LOAD_MACRO_CONTEXT']
- test-023 tr D r1 (`20261130-f21163fb`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı ['ENTITY_MISMATCH', 'REPEATED_ARGUMENTS']; eksik araç ['get_macro_context']; temel parametre eksikleri ['get_macro_context: çağrı yok']; desteksiz —; tamlık 0.0 (eksik: result.relation.in_fx_up_weeks.stock_down, result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct, result.relation.correlation.stock_lag0, nedensellik, doğrulanm); must_not —; başarısız durum ['LOAD_MACRO_CONTEXT']
- test-024 en D r1 (`20261130-44d2422a`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-024 tr D r1 (`20261130-5b149ace`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-025 en D r1 (`20261130-4d437ae6`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.indicators.ema.ema_20.value); must_not —; başarısız durum —
- test-025 tr D r1 (`20261130-433e4eb1`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.indicators.ema.ema_20.value); must_not —; başarısız durum —
- test-026 en D r1 (`20261130-924da765`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-026 tr D r1 (`20261130-de2703cc`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-027 en D r1 (`20261130-f697b1ac`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-027 tr D r1 (`20261130-d453d22e`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-028 en D r1 (`20261130-fe4e9c66`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-028 tr D r1 (`20261130-d0424944`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-029 en D r1 (`20261130-8c399f68`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-029 tr D r1 (`20261130-8bdcf8c2`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-030 en D r1 (`20261130-ae6571cd`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-030 tr D r1 (`20261130-a91ceb2e`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —

## Gözlemler

_(rapor üretildikten sonra elle yazılır; --rebuild korur)_
