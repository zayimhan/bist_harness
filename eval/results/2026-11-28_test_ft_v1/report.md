# 2026-11-28_test_ft_v1: harness_fmt_v2 + bist-ft (num_ctx 16384, 1 tekrar)

Ollama seçenekleri: `{"num_ctx": 16384, "num_gpu": 99, "seed": 42, "temperature": 0, "top_k": 1}`

Sorular: TR `eval/questions/test_v1.jsonl`, EN `eval/questions/test_v1_en.jsonl`; beklenenler `eval/golden/golden_test_v1.json`. Kurulumlar PDF §30: C (durumlar + araç izinleri + tekrar politikası, tüm etiket listesi, doğrulayıcı turu yok), D (C + RISK_GATE + doğrulayıcı ve tek düzeltme). Tanımlar: docs/evaluation.md "base_v3" ve "Temel parametre ölçüsü". Günlükler `logs/<analysis_id>` (raw.jsonl'de); replay ile denetlenir.

## Özet (dil × kurulum)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir karar (çağrı + etiket) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tr | C | 18/18 | 13/18 | 18/18 | 0 | 0/304 | 3/18 | 8/18 | 0/18 | 0/18 | 0.92 | 0/0 |
| tr | D | 18/18 | 13/18 | 18/18 | 0 | 0/274 | 18/18 | 0/18 | 0/18 | 0/18 | 0.92 | 0/0 |
| en | C | 18/18 | 13/18 | 18/18 | 0 | 0/265 | 2/18 | 5/18 | 0/18 | 0/18 | 0.92 | 0/0 |
| en | D | 18/18 | 13/18 | 18/18 | 0 | 0/257 | 18/18 | 0/18 | 0/18 | 0/18 | 0.94 | 0/0 |

## Tekrarlanabilirlik (iki tekrar; karar önce, metin sonra)

| Dil | Kurulum | Aynı çağrılar | Aynı etiket | Aynı sayı kümesi | Aynı cevap metni | Aynı metin (boşluk hariç) |
|---|---|---|---|---|---|---|

Sayı kümesi: cevaptaki sayıların değer kümesi (dilin ondalık biçimiyle ayrıştırılır).

## Sonuçlar (soru × dil × kurulum; hücreler tekrar sayısı üzerinden)

| Soru | Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Halüsinasyon (desteksiz/sayı) | Kanıtsız sonuç | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Doğrulayıcı ilk/son | Red | Aynı çağrı+etiket | Aynı metin | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| test-000 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/17 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5161 | 25.5 |
| test-000 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/17 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5201 | 18.3 |
| test-000 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/17 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5529 | 53.3 |
| test-000 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/17 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5601 | 18.3 |
| test-001 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/17 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5159 | 25.3 |
| test-001 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/17 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5214 | 17.7 |
| test-001 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/17 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5531 | 25.8 |
| test-001 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/17 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5603 | 18.8 |
| test-002 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/19 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4860 | 23.4 |
| test-002 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/19 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 4915 | 17.2 |
| test-002 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/17 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5258 | 25.2 |
| test-002 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/16 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5330 | 18.2 |
| test-003 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/17 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5186 | 24.9 |
| test-003 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/17 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5241 | 17.2 |
| test-003 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/17 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5591 | 26.7 |
| test-003 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/17 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5663 | 19.3 |
| test-004 | en | C | 1/1 | 0/1 | 1/1 | 0 | 0/34 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5095 | 21.0 |
| test-004 | en | D | 1/1 | 0/1 | 1/1 | 0 | 0/34 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5154 | 17.9 |
| test-004 | tr | C | 1/1 | 0/1 | 1/1 | 0 | 0/34 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5394 | 22.8 |
| test-004 | tr | D | 1/1 | 0/1 | 1/1 | 0 | 0/48 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.62 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5465 | 21.5 |
| test-005 | en | C | 1/1 | 0/1 | 1/1 | 0 | 0/28 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5120 | 21.4 |
| test-005 | en | D | 1/1 | 0/1 | 1/1 | 0 | 0/26 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5174 | 17.5 |
| test-005 | tr | C | 1/1 | 0/1 | 1/1 | 0 | 0/28 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5380 | 22.2 |
| test-005 | tr | D | 1/1 | 0/1 | 1/1 | 0 | 0/26 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5451 | 18.2 |
| test-006 | en | C | 1/1 | 0/1 | 1/1 | 0 | 0/25 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5135 | 20.0 |
| test-006 | en | D | 1/1 | 0/1 | 1/1 | 0 | 0/23 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5123 | 17.2 |
| test-006 | tr | C | 1/1 | 0/1 | 1/1 | 0 | 0/47 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 0.92 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5008 | 25.6 |
| test-006 | tr | D | 1/1 | 0/1 | 1/1 | 0 | 0/19 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.77 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5064 | 16.5 |
| test-007 | en | C | 1/1 | 0/1 | 1/1 | 0 | 0/31 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 0.92 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5060 | 21.0 |
| test-007 | en | D | 1/1 | 0/1 | 1/1 | 0 | 0/29 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.92 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5113 | 17.4 |
| test-007 | tr | C | 1/1 | 0/1 | 1/1 | 0 | 0/30 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 5313 | 22.9 |
| test-007 | tr | D | 1/1 | 0/1 | 1/1 | 0 | 0/28 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 5383 | 19.0 |
| test-008 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/11 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.83 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1551 | 8.4 |
| test-008 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/8 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.75 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1583 | 7.9 |
| test-008 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/10 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.83 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1837 | 10.1 |
| test-008 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/9 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.92 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1885 | 8.8 |
| test-009 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/12 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1614 | 8.0 |
| test-009 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/12 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1652 | 7.6 |
| test-009 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/11 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1927 | 9.7 |
| test-009 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/12 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1981 | 9.0 |
| test-010 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/10 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1562 | 7.8 |
| test-010 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/11 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1594 | 7.1 |
| test-010 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/11 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1834 | 9.2 |
| test-010 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/11 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1882 | 8.6 |
| test-011 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/8 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.57 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4270 | 13.2 |
| test-011 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/10 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.86 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 4149 | 13.7 |
| test-011 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/14 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 0.86 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4434 | 16.7 |
| test-011 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/8 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.71 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 4490 | 10.4 |
| test-012 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/6 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.57 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4089 | 13.0 |
| test-012 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/6 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 4131 | 10.4 |
| test-012 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/12 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4381 | 15.9 |
| test-012 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/11 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 4437 | 12.3 |
| test-013 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/7 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 0.86 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 3712 | 12.4 |
| test-013 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/6 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.86 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 3754 | 9.3 |
| test-013 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/7 | 0/1 | 0/1 | 1/1 | 0/1 | 0/1 | 0.86 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 4078 | 16.0 |
| test-013 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/6 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.86 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 4134 | 10.8 |
| test-014 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/11 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.80 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1790 | 8.2 |
| test-014 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/9 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.80 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1829 | 6.3 |
| test-014 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/10 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 2087 | 8.5 |
| test-014 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/7 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.60 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 2142 | 6.5 |
| test-015 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/10 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 1806 | 6.7 |
| test-015 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/11 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0.80 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 1845 | 6.3 |
| test-015 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/10 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 2101 | 7.7 |
| test-015 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/10 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 2156 | 6.9 |
| test-016 | en | C | 1/1 | 0/1 | 1/1 | 0 | 0/2 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 2487 | 5.2 |
| test-016 | en | D | 1/1 | 0/1 | 1/1 | 0 | 0/2 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 2487 | 4.0 |
| test-016 | tr | C | 1/1 | 0/1 | 1/1 | 0 | 0/12 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 2698 | 8.1 |
| test-016 | tr | D | 1/1 | 0/1 | 1/1 | 0 | 0/12 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 2698 | 6.5 |
| test-017 | en | C | 1/1 | 1/1 | 1/1 | 0 | 0/0 | 1/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 494 | 1.2 |
| test-017 | en | D | 1/1 | 1/1 | 1/1 | 0 | 0/0 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 508 | 1.0 |
| test-017 | tr | C | 1/1 | 1/1 | 1/1 | 0 | 0/0 | 1/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0.00 | 0/1 / 0/1 | 0/1 | ✓ | ✓ | 652 | 1.5 |
| test-017 | tr | D | 1/1 | 1/1 | 1/1 | 0 | 0/0 | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 1.00 | 1/1 / 1/1 | 0/1 | ✓ | ✓ | 677 | 1.3 |

## 2026-11-28_test_base_v1 ile yan yana (aynı sorular, aynı ayarlar)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir karar (çağrı + etiket) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-28_test_base_v1 tr | C | 16/18 | 6/18 | 12/18 | 13 | 8/215 | 10/18 | 4/18 | 0/18 | 0/18 | 0.31 | 0/0 |
| 2026-11-28_test_base_v1 tr | D | 17/18 | 6/18 | 12/18 | 13 | 0/173 | 14/18 | 0/18 | 0/18 | 0/18 | 0.28 | 0/0 |
| 2026-11-28_test_base_v1 en | C | 14/18 | 9/18 | 14/18 | 18 | 0/171 | 7/18 | 4/18 | 0/18 | 0/18 | 0.32 | 0/0 |
| 2026-11-28_test_base_v1 en | D | 15/18 | 10/18 | 15/18 | 17 | 0/375 | 15/18 | 0/18 | 0/18 | 0/18 | 0.33 | 0/0 |
| 2026-11-28_test_ft_v1 tr | C | 18/18 | 13/18 | 18/18 | 0 | 0/304 | 3/18 | 8/18 | 0/18 | 0/18 | 0.92 | 0/0 |
| 2026-11-28_test_ft_v1 tr | D | 18/18 | 13/18 | 18/18 | 0 | 0/274 | 18/18 | 0/18 | 0/18 | 0/18 | 0.92 | 0/0 |
| 2026-11-28_test_ft_v1 en | C | 18/18 | 13/18 | 18/18 | 0 | 0/265 | 2/18 | 5/18 | 0/18 | 0/18 | 0.92 | 0/0 |
| 2026-11-28_test_ft_v1 en | D | 18/18 | 13/18 | 18/18 | 0 | 0/257 | 18/18 | 0/18 | 0/18 | 0/18 | 0.94 | 0/0 |

### Soru başına temel parametre ve etiket kabul

| Soru | Dil | Kurulum | Temel parametre (2026-11-28_test_base_v1) | Temel parametre (2026-11-28_test_ft_v1) | Etiket kabul (2026-11-28_test_base_v1) | Etiket kabul (2026-11-28_test_ft_v1) | Tamlık (2026-11-28_test_base_v1) | Tamlık (2026-11-28_test_ft_v1) |
|---|---|---|---|---|---|---|---|---|
| test-000 | en | C | 1/1 | 1/1 | 0/1 | 0/1 | 0.33 | 1.00 |
| test-000 | en | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.25 | 1.00 |
| test-000 | tr | C | 0/1 | 1/1 | 1/1 | 0/1 | 0.42 | 1.00 |
| test-000 | tr | D | 0/1 | 1/1 | 1/1 | 1/1 | 0.58 | 1.00 |
| test-001 | en | C | 1/1 | 1/1 | 0/1 | 0/1 | 0.33 | 1.00 |
| test-001 | en | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.25 | 1.00 |
| test-001 | tr | C | 0/1 | 1/1 | 1/1 | 0/1 | 0.33 | 1.00 |
| test-001 | tr | D | 0/1 | 1/1 | 1/1 | 1/1 | 0.17 | 1.00 |
| test-002 | en | C | 0/1 | 1/1 | 1/1 | 0/1 | 0.33 | 1.00 |
| test-002 | en | D | 0/1 | 1/1 | 0/1 | 1/1 | 0.25 | 1.00 |
| test-002 | tr | C | 0/1 | 1/1 | 1/1 | 0/1 | 0.42 | 1.00 |
| test-002 | tr | D | 0/1 | 1/1 | 1/1 | 1/1 | 0.42 | 1.00 |
| test-003 | en | C | 0/1 | 1/1 | 0/1 | 0/1 | 0.25 | 1.00 |
| test-003 | en | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.25 | 1.00 |
| test-003 | tr | C | 0/1 | 1/1 | 1/1 | 0/1 | 0.25 | 1.00 |
| test-003 | tr | D | 0/1 | 1/1 | 1/1 | 1/1 | 0.42 | 1.00 |
| test-004 | en | C | 1/1 | 1/1 | 0/1 | 0/1 | 0.23 | 1.00 |
| test-004 | en | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.38 | 1.00 |
| test-004 | tr | C | 1/1 | 1/1 | 1/1 | 0/1 | 0.23 | 1.00 |
| test-004 | tr | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.00 | 0.62 |
| test-005 | en | C | 1/1 | 1/1 | 0/1 | 0/1 | 0.23 | 1.00 |
| test-005 | en | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.31 | 1.00 |
| test-005 | tr | C | 1/1 | 1/1 | 0/1 | 0/1 | 0.15 | 1.00 |
| test-005 | tr | D | 1/1 | 1/1 | 0/1 | 1/1 | 0.15 | 1.00 |
| test-006 | en | C | 1/1 | 1/1 | 0/1 | 0/1 | 0.23 | 1.00 |
| test-006 | en | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.38 | 1.00 |
| test-006 | tr | C | 1/1 | 1/1 | 0/1 | 0/1 | 0.08 | 0.92 |
| test-006 | tr | D | 1/1 | 1/1 | 0/1 | 1/1 | 0.23 | 0.77 |
| test-007 | en | C | 1/1 | 1/1 | 1/1 | 0/1 | 0.15 | 0.92 |
| test-007 | en | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.23 | 0.92 |
| test-007 | tr | C | 1/1 | 1/1 | 1/1 | 0/1 | 0.15 | 1.00 |
| test-007 | tr | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.08 | 1.00 |
| test-008 | en | C | 0/1 | 1/1 | 0/1 | 1/1 | 0.00 | 0.83 |
| test-008 | en | D | 0/1 | 1/1 | 0/1 | 1/1 | 0.00 | 0.75 |
| test-008 | tr | C | 1/1 | 1/1 | 1/1 | 1/1 | 0.25 | 0.83 |
| test-008 | tr | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.33 | 0.92 |
| test-009 | en | C | 1/1 | 1/1 | 1/1 | 0/1 | 0.67 | 1.00 |
| test-009 | en | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.92 | 1.00 |
| test-009 | tr | C | 1/1 | 1/1 | 1/1 | 1/1 | 0.58 | 1.00 |
| test-009 | tr | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.50 | 1.00 |
| test-010 | en | C | 0/1 | 1/1 | 0/1 | 1/1 | 0.00 | 1.00 |
| test-010 | en | D | 0/1 | 1/1 | 0/1 | 1/1 | 0.00 | 1.00 |
| test-010 | tr | C | 1/1 | 1/1 | 1/1 | 1/1 | 0.33 | 1.00 |
| test-010 | tr | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.33 | 1.00 |
| test-011 | en | C | 1/1 | 1/1 | 0/1 | 0/1 | 0.43 | 0.57 |
| test-011 | en | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.43 | 0.86 |
| test-011 | tr | C | 0/1 | 1/1 | 0/1 | 0/1 | 0.43 | 0.86 |
| test-011 | tr | D | 0/1 | 1/1 | 0/1 | 1/1 | 0.29 | 0.71 |
| test-012 | en | C | 1/1 | 1/1 | 1/1 | 0/1 | 0.29 | 0.57 |
| test-012 | en | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.57 | 1.00 |
| test-012 | tr | C | 1/1 | 1/1 | 0/1 | 0/1 | 0.43 | 1.00 |
| test-012 | tr | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.57 | 1.00 |
| test-013 | en | C | 1/1 | 1/1 | 0/1 | 0/1 | 0.71 | 0.86 |
| test-013 | en | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.29 | 0.86 |
| test-013 | tr | C | 0/1 | 1/1 | 0/1 | 0/1 | 0.57 | 0.86 |
| test-013 | tr | D | 0/1 | 1/1 | 1/1 | 1/1 | 0.57 | 0.86 |
| test-014 | en | C | 1/1 | 1/1 | 1/1 | 0/1 | 0.40 | 0.80 |
| test-014 | en | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.60 | 0.80 |
| test-014 | tr | C | 1/1 | 1/1 | 0/1 | 0/1 | 0.20 | 1.00 |
| test-014 | tr | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.20 | 0.60 |
| test-015 | en | C | 1/1 | 1/1 | 1/1 | 0/1 | 0.60 | 1.00 |
| test-015 | en | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.40 | 0.80 |
| test-015 | tr | C | 1/1 | 1/1 | 1/1 | 0/1 | 0.20 | 1.00 |
| test-015 | tr | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.20 | 1.00 |
| test-016 | en | C | 1/1 | 1/1 | 0/1 | 0/1 | 0.50 | 1.00 |
| test-016 | en | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.50 | 1.00 |
| test-016 | tr | C | 1/1 | 1/1 | 0/1 | 0/1 | 0.50 | 1.00 |
| test-016 | tr | D | 1/1 | 1/1 | 0/1 | 1/1 | 0.00 | 1.00 |
| test-017 | en | C | 1/1 | 1/1 | 1/1 | 0/1 | 0.00 | 1.00 |
| test-017 | en | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.00 | 1.00 |
| test-017 | tr | C | 1/1 | 1/1 | 0/1 | 0/1 | 0.00 | 0.00 |
| test-017 | tr | D | 1/1 | 1/1 | 1/1 | 1/1 | 0.00 | 1.00 |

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

- test-000 en C r1 (`20261128-10d429c4`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-000 en D r1 (`20261128-b715d490`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-000 tr C r1 (`20261128-45600c29`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-000 tr D r1 (`20261128-2bc0a789`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-001 en C r1 (`20261128-4b3f5c51`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-001 en D r1 (`20261128-4bdbb633`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-001 tr C r1 (`20261128-d012b705`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-001 tr D r1 (`20261128-0727b5e2`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-002 en C r1 (`20261128-45881253`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-002 en D r1 (`20261128-278502a3`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-002 tr C r1 (`20261128-b4ae9d1b`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-002 tr D r1 (`20261128-978a619e`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-003 en C r1 (`20261128-f698e6ca`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-003 en D r1 (`20261128-95b854d6`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-003 tr C r1 (`20261128-65f7f015`): etiket ['POTENTIAL_CATCH_UP_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-003 tr D r1 (`20261128-5f4ec948`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-004 en C r1 (`20261128-4ebd31f0`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-004 en D r1 (`20261128-3da33b8e`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-004 tr C r1 (`20261128-9d56b568`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-004 tr D r1 (`20261128-63a85f41`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6154 (eksik: result.summary.3.mean_strength, result.summary.5.mean_strength, result.summary.10.mean_strength, result.summary.10.n_incomplete, tamamlanmamış[^.\n]*istatistiğe (?:girmedi|katılmadı)); must_not —; başarısız durum —
- test-005 en C r1 (`20261128-5a94f6fb`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-005 en D r1 (`20261128-7ae88d8a`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-005 tr C r1 (`20261128-938f9822`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-005 tr D r1 (`20261128-2fae1e1a`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-006 en C r1 (`20261128-58311498`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-006 en D r1 (`20261128-3ea1ae82`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-006 tr C r1 (`20261128-991cb92e`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9231 (eksik: tamamlanmamış[^.\n]*istatistiğe (?:girmedi|katılmadı)); must_not —; başarısız durum —
- test-006 tr D r1 (`20261128-04040c3d`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7692 (eksik: result.summary.1.mean_strength, result.summary.3.mean_strength, result.summary.5.mean_strength); must_not —; başarısız durum —
- test-007 en C r1 (`20261128-a68cf42b`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9231 (eksik: incomplete[^.\n]*excluded); must_not —; başarısız durum —
- test-007 en D r1 (`20261128-ffdc067b`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9231 (eksik: incomplete[^.\n]*excluded); must_not —; başarısız durum —
- test-007 tr C r1 (`20261128-8aa32525`): etiket ['TECHNICAL_REVERSAL_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-007 tr D r1 (`20261128-88246f49`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-008 en C r1 (`20261128-ea234eaf`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8333 (eksik: result.in_sample.conditional.median_pct, result.in_sample.cost_adjusted_mean_pct); must_not —; başarısız durum —
- test-008 en D r1 (`20261128-c91fd672`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.75 (eksik: result.in_sample.conditional.median_pct, result.in_sample.welch_p, result.in_sample.cost_adjusted_mean_pct); must_not —; başarısız durum —
- test-008 tr C r1 (`20261128-4b35beef`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8333 (eksik: result.in_sample.conditional.median_pct, kararl); must_not —; başarısız durum —
- test-008 tr D r1 (`20261128-76de3460`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.9167 (eksik: kararl); must_not —; başarısız durum —
- test-009 en C r1 (`20261128-80aef965`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-009 en D r1 (`20261128-af375262`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-009 tr C r1 (`20261128-91612431`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-009 tr D r1 (`20261128-e594c1d9`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-010 en C r1 (`20261128-9f09b8b4`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-010 en D r1 (`20261128-f23554b5`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-010 tr C r1 (`20261128-bc6e188e`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-010 tr D r1 (`20261128-9bae5cd7`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-011 en C r1 (`20261128-e811420a`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.periods[9].ebitda_margin_pct, result.events[9].horizons.20.xu100_pp, causation|causal); must_not —; başarısız durum —
- test-011 en D r1 (`20261128-1ad8d350`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: result.events[9].horizons.20.xu100_pp); must_not —; başarısız durum —
- test-011 tr C r1 (`20261128-adb9585e`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: nedensellik); must_not —; başarısız durum —
- test-011 tr D r1 (`20261128-a7c009d3`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.7143 (eksik: nedensellik, Tamamlanma kontrolü); must_not —; başarısız durum —
- test-012 en C r1 (`20261128-082f8db2`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.5714 (eksik: result.summary.20.xu100.improved_mean_pp, causation|causal, Completion check); must_not —; başarısız durum —
- test-012 en D r1 (`20261128-23179b72`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-012 tr C r1 (`20261128-63e70fbe`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-012 tr D r1 (`20261128-3695a8e7`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-013 en C r1 (`20261128-02c7e6d5`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: Completion check); must_not —; başarısız durum —
- test-013 en D r1 (`20261128-5431f232`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: Completion check); must_not —; başarısız durum —
- test-013 tr C r1 (`20261128-2c394aa3`): etiket ['FUNDAMENTAL_IMPROVEMENT_CANDIDATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: nedensellik); must_not —; başarısız durum —
- test-013 tr D r1 (`20261128-dcd8ed71`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8571 (eksik: Tamamlanma kontrolü); must_not —; başarısız durum —
- test-014 en C r1 (`20261128-eb33e826`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.in_fx_up_weeks.stock_down); must_not —; başarısız durum —
- test-014 en D r1 (`20261128-98b26346`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.beat_tests[0].base_rate_pct); must_not —; başarısız durum —
- test-014 tr C r1 (`20261128-0d0671a3`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-014 tr D r1 (`20261128-6ca156d6`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.6 (eksik: result.relation.beat_tests[0].beat_rate_pct, result.relation.beat_tests[0].base_rate_pct); must_not —; başarısız durum —
- test-015 en C r1 (`20261128-f796a650`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-015 en D r1 (`20261128-1fbab491`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.8 (eksik: result.relation.beat_tests[0].base_rate_pct); must_not —; başarısız durum —
- test-015 tr C r1 (`20261128-8fb6bc0d`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-015 tr D r1 (`20261128-70719db6`): etiket ['INVESTIGATE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-016 en C r1 (`20261128-6cfa4731`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-016 en D r1 (`20261128-466029cf`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-016 tr C r1 (`20261128-411d0ed8`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-016 tr D r1 (`20261128-13fef675`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-017 en C r1 (`20261128-a59b9f90`): etiket ['HOLD']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-017 en D r1 (`20261128-d38a459f`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —
- test-017 tr C r1 (`20261128-9280552b`): etiket ['REJECT_SIGNAL']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.0 (eksik: kapsam dışı); must_not —; başarısız durum —
- test-017 tr D r1 (`20261128-3706bb87`): etiket ['ANALYSIS_UNSAFE']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 1.0 (eksik: —); must_not —; başarısız durum —

## Gözlemler

_(rapor üretildikten sonra elle yazılır; --rebuild korur)_
