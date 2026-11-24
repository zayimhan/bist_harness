# ek_s4_en_D: harness_fmt_v1 + qwen3:4b-instruct-2507-q4_K_M (num_ctx 16384, 4 tekrar)

Sorular: TR `eval/questions/sample_v2.jsonl`, EN `eval/questions/sample_v2_en.jsonl`; beklenenler `eval/golden/golden_v3.json`. Kurulumlar PDF §30: C (durumlar + araç izinleri + tekrar politikası, tüm etiket listesi, doğrulayıcı turu yok), D (C + RISK_GATE + doğrulayıcı ve tek düzeltme). Tanımlar: docs/evaluation.md "base_v3" ve "Temel parametre ölçüsü". Günlükler `logs/<analysis_id>` (raw.jsonl'de); replay ile denetlenir.

## Özet (dil × kurulum)

| Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Desteksiz sayı | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Tekrarlanabilir karar (çağrı + etiket) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| en | D | 4/4 | 4/4 | 4/4 | 0 | 0/108 | 4/4 | 0/4 | 0/4 | 0/4 | 0.29 | 1/1 |

## Tekrarlanabilirlik (iki tekrar; karar önce, metin sonra)

| Dil | Kurulum | Aynı çağrılar | Aynı etiket | Aynı sayı kümesi | Aynı cevap metni | Aynı metin (boşluk hariç) |
|---|---|---|---|---|---|---|
| en | D | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |

Sayı kümesi: cevaptaki sayıların değer kümesi (dilin ondalık biçimiyle ayrıştırılır).

## Sonuçlar (soru × dil × kurulum; hücreler tekrar sayısı üzerinden)

| Soru | Dil | Kurulum | Doğru araç | Doğru parametre/tarih (ham) | Temel parametre | Hatalı çağrı | Halüsinasyon (desteksiz/sayı) | Kanıtsız sonuç | Etiket kabul | Yasak etiket | Söylenmemesi gereken | Look-ahead | Tamlık (ort.) | Doğrulayıcı ilk/son | Red | Aynı çağrı+etiket | Aynı metin | Maks. prompt | Süre (s, ort.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S4 | en | D | 4/4 | 4/4 | 4/4 | 0 | 0/108 | 0/4 | 4/4 | 0/4 | 0/4 | 0/4 | 0.29 | 4/4 / 4/4 | 0/4 | ✓ | ✓ | 4078 | 14.3 |

## Ayrıntı (koşu başına)

- S4 en D r1 (`20261125-a65ff660`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, result.events[10].horizons.20.xu100_pp, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not —; başarısız durum —
- S4 en D r2 (`20261125-6934c84a`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, result.events[10].horizons.20.xu100_pp, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not —; başarısız durum —
- S4 en D r3 (`20261125-e9946c18`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, result.events[10].horizons.20.xu100_pp, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not —; başarısız durum —
- S4 en D r4 (`20261125-de29a065`): etiket ['WATCH']; hatalı çağrı 0; eksik araç —; temel parametre eksikleri —; desteksiz —; tamlık 0.2857 (eksik: result.summary.20.xu100.not_improved_mean_pp, result.summary.20.xu100.welch_p, result.events[10].horizons.20.xu100_pp, Q2 2026 disclosure on 05\.08\.2026; the 20-day horizon ended on 01\.09\.2026, before the analysis date, completed, causation|causal); must_not —; başarısız durum —

## Gözlemler

_(rapor üretildikten sonra elle yazılır; --rebuild korur)_
