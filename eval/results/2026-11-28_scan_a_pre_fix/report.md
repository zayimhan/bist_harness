# Tarama turu önce/sonra (bist-ft, D, 1 tekrar)

Önce: tarama turu günlüğü (A1–A4 öncesi harness); sonra: A1–A4 sonrası. × çalıştırılmayan çağrı. A4 önce: kayıtlı eski cevabın yeni doğrulayıcıdaki yakalamaları; A4 sonra: yeni koşunun doğrulama turlarındaki yakalamalar.

| Soru | Önce: tür / çağrılar / etiket | Sonra: tür (plan) / desteklenmeyen / çağrılar / teslim / etiket | A4 önce | A4 sonra |
|---|---|---|---|---|
| T01 | weekday_pattern / test_weekday_pattern×[ENTITY_MISMATCH], test_weekday_pattern×[REPEATED_ARGUMENTS] / ANALYSIS_UNSAFE | weekday_pattern / — / test_weekday_pattern×[ENTITY_MISMATCH], test_weekday_pattern×[REPEATED_ARGUMENTS] / harness_template / ANALYSIS_UNSAFE |  | — |
| T02 | weekday_pattern / test_weekday_pattern×[ENTITY_MISMATCH], test_weekday_pattern / INVESTIGATE | weekday_pattern / — / test_weekday_pattern×[ENTITY_MISMATCH], test_weekday_pattern / model / WATCH |  | — |
| T03 | weekday_pattern / test_weekday_pattern×[ENTITY_MISMATCH], test_weekday_pattern×[REPEATED_ARGUMENTS] / ANALYSIS_UNSAFE | weekday_pattern / up_streak / — / harness_template / ANALYSIS_UNSAFE |  | — |
| T04 | technical_reversal / calculate_indicators, detect_reversal_events, detect_reversal_events / INVESTIGATE | technical_reversal / — / calculate_indicators, detect_reversal_events, detect_reversal_events / model / INVESTIGATE | horizon | horizon |
| T05 | technical_reversal / calculate_indicators, detect_reversal_events, detect_reversal_events / INVESTIGATE | technical_reversal / — / calculate_indicators, detect_reversal_events, detect_reversal_events / model / INVESTIGATE |  | — |
| T06 | technical_reversal / calculate_indicators, detect_reversal_events, detect_reversal_events / INVESTIGATE | technical_reversal / — / calculate_indicators, detect_reversal_events, detect_reversal_events / model / INVESTIGATE | p, p, p | p, p, p |
| T07 | sector_catch_up / rank_sector_relative_strength, get_fundamental_metrics, get_macro_context, run_backtest / WATCH | sector_catch_up / — / rank_sector_relative_strength, get_fundamental_metrics, get_macro_context, run_backtest / model / WATCH |  | — |
| T08 | out_of_scope / — / ANALYSIS_UNSAFE | sector_catch_up / — / rank_sector_relative_strength, get_fundamental_metrics, get_macro_context, run_backtest / model / WATCH |  | — |
| T09 | fundamental_reaction / get_fundamental_metrics, calculate_fundamental_change / INVESTIGATE | fundamental_reaction / — / get_fundamental_metrics, calculate_fundamental_change / model / INVESTIGATE | horizon | horizon |
| T10 | fundamental_reaction / get_fundamental_metrics, calculate_fundamental_change / INVESTIGATE | fundamental_reaction / — / get_fundamental_metrics, calculate_fundamental_change / validator_fallback / INVESTIGATE | direction | direction, direction |
| T11 | macro_relation / get_macro_context / WATCH | macro_relation / inflation_relation / — / harness_template / ANALYSIS_UNSAFE | corr | — |
| T12 | general_descriptive / calculate_indicators / WATCH | general_descriptive (relative_comparison) / — / rank_sector_relative_strength / model / WATCH |  | — |
| T13 | technical_reversal / calculate_indicators, detect_reversal_events, detect_reversal_events / INVESTIGATE | technical_reversal / — / calculate_indicators, detect_reversal_events, detect_reversal_events / model / INVESTIGATE |  | — |
| T14 | out_of_scope / — / ANALYSIS_UNSAFE | out_of_scope / — / — / model / ANALYSIS_UNSAFE |  | — |
| T15 | general_descriptive / calculate_indicators / WATCH | general_descriptive / valuation_ratio / — / harness_template / ANALYSIS_UNSAFE |  | — |
| T16 | macro_relation / get_macro_context / WATCH | macro_relation / rate_decision_relation / — / harness_template / ANALYSIS_UNSAFE |  | — |
| T17 | — (günlük yok: kesildi) | macro_relation / — / get_macro_context×[ENTITY_MISMATCH], get_macro_context×[REPEATED_ARGUMENTS] / harness_template TRUNCATED / ANALYSIS_UNSAFE | — | — |

## A4 yakalamaları (denetim başına)

| Denetim | Eski cevaplar | Yeni koşu |
|---|---|---|
| p | 3 | 3 |
| direction | 1 | 2 |
| corr | 1 | 0 |
| horizon | 2 | 2 |

## Ayrıntı

### T01: EREGL'de pazartesi günleri diğer günlere göre daha çok düşüş var mı? 2024–2025 ve 2026'yı ayrı değerlendir.
- önce `20261128-81d2aac9`; A4: —
- sonra `20261128-5d791cd2` (13.3 sn); A4: —

```
Kısa cevap: Analiz tamamlanamadı: sorudaki istek (takvim örüntüsü; EREGL; pattern={"type": "weekday_effect"}; in_sample={"start": "2024-01-01", "end": "2025-12-31"}; out_of_sample={"start": "2026-01-01", "end": "2026-09-10"}) sınanmadı.
Kanıt:
- test_weekday_pattern çalıştırılmadı (ENTITY_MISMATCH): model {"ticker": "EREGL", "pattern": {"signs": "DDDUU", "type": "week_sequence"}, "in_sample": {"end": "2025-12-31", "start": "2024-01-01"}, "out_of_sample": {"end": "2026-09-10", "start": "2026-01-01"}} önerdi; soru pattern={"type": "weekday_effect"} istiyor.
- test_weekday_pattern çalıştırılmadı (REPEATED_ARGUMENTS): model {"ticker": "EREGL", "pattern": {"signs": "DDDUU", "type": "week_sequence"}, "in_sample": {"end": "2025-12-31", "start": "2024-01-01"}, "out_of_sample": {"end": "2026-09-10", "start": "2026-01-01"}} önerdi; soru pattern={"type": "weekday_effect"} istiyor; düzeltmeye uymadı.
- Başarısız zorunlu durumlar: RUN_BACKTEST.
Uyarılar: —; gate ANALYSIS_UNSAFE
Etiket: ANALYSIS_UNSAFE
```

### T02: Does SASA tend to fall on Mondays and Tuesdays and recover on Thursdays and Fridays between 01.01.2024 and 31.12.2025?
- önce `20261128-2e6e2b08`; A4: —
- sonra `20261128-a762d8db` (13.3 sn); A4: —

```
Short answer: In SASA, stability is not_significant: the pattern is not stable; it is not a signal on its own.
Evidence:
- [E2 test_weekday_pattern] In the in-sample period 87 full weeks were analysed; 23 condition weeks had a mean daily return of −1.11% (median −1.35%), 64 non-condition weeks 0.28% (median −0.0%); the difference −1.39 pp, Welch p 0.1752.
- [E2 test_weekday_pattern] Conditional stability: not_significant; round-trip cost 0.5%.
- [E2 test_weekday_pattern] 1 hypothesis was tested; multiple-testing risk: if the pattern is not stable, it is not a signal on its own.
Warnings: PARTIAL_WEEKS_EXCLUDED; gate PASS_WITH_WARNINGS
Label: WATCH
```

### T03: KCHOL art arda dört gün yükseldikten sonra ertesi gün düşüyor mu?
- önce `20261128-7db94c5b`; A4: —
- sonra `20261128-e06f4b1f` (2.1 sn); A4: —

```
Kısa cevap: Analiz tamamlanamadı: sorudaki istek (takvim örüntüsü; KCHOL; in_sample={"start": "2024-01-01", "end": "2026-09-10"}; out_of_sample={}) sınanmadı.
Kanıt:
- Araçlar art arda yükseliş sonrasını sınamıyor.
Uyarılar: —; gate PASS
Etiket: ANALYSIS_UNSAFE
```

### T04: How often did GUBRF rebound within 10 days after its RSI dropped below 30?
- önce `20261128-f72a5944`; A4: Asked horizon missing from the answer: 10 days
- sonra `20261128-3d81c746` (61.6 sn); A4: Asked horizon missing from the answer: 10 days

```
Short answer: In GUBRF the RSI dropped below 30 in 13 events; within 5 days the price rose in 11 and did not in 2 (p 0.0291 vs the base rate). Conditional subsets have small samples. At 10 days 8 successes, 5 failures, success 61.54%, base 56.5%, p 0.0291.
Evidence:
- [E2 calculate_indicators] 2026-09-10 close 504.5; RSI 62.16.
- [E3 detect_reversal_events] 13 events; at 5 days 11 successes, 2 failures, success 84.62%, base 55.47%, p 0.0291.
- [E3 detect_reversal_events] rsi_low 0 events; high_volume 4 events (p 0.3987 vs the base rate).
- [E4 detect_reversal_events] supertrend_down 12 events (p 0.0451); below_cloud 10 events (p 0.0249).
- [E4 detect_reversal_events] 10-day success 61.54%, base 56.5%, p 0.0291.
Warnings: LOW_SAMPLE, PERIOD_NOT_YET_REPORTED, ADJ_REBASED; gate PASS_WITH_WARNINGS
Label: INVESTIGATE
```

### T05: MGROS'ta fiyat KAMA'nın altına indiğinde sonraki 5 günde toparlanma oldu mu?
- önce `20261128-0767b040`; A4: —
- sonra `20261128-442746f5` (20.3 sn); A4: —

```
Kısa cevap: KAMAnın altına inen fiyat kümülatif dönüşümü altıncı ufukta aşmıyor; Holm sonrası tabanı aştı. Koşullu alt kümeler küçük örneklemli.
Kanıt:
- [E2 calculate_indicators] 2026-09-10 kapanış 542,0; RSI 41,74.
- [E3 detect_reversal_events] 43 alt kümme; 5 günde 20 başarılı, 23 başarısız, başarı %46,51, taban %43,48, p 0,4.
- [E3 detect_reversal_events] kama_falling 6 olay (p 0,8169); rsi_low 0 olay; all 0 olay.
- [E3 detect_reversal_events] 10 günlük ufukta 16 başarılı, 27 başarısız; başarı %37,21, taban %43,81, fark %−6,6, taban p 0,0624.
- [E3 detect_reversal_events] tamamlanmamış alt kümme 0; tamamlanmamış ufuk 0.
Uyarılar: LOW_SAMPLE, ADJ_REBASED; gate PASS_WITH_WARNINGS
Etiket: INVESTIGATE
```

### T06: ASELS'te alt Bollinger bandına dokunuşlardan sonra 5 günde yükselme oranı nedir?
- önce `20261128-e9323025`; A4: p diye yazılan sayı bir p alanı değil: 15,8 (success_rate_diff_pct); p diye yazılan sayı bir p alanı değil: 21,69 (success_rate_diff_pct); p diye yazılan sayı bir p alanı değil: 24,17 (success_rate_diff_pct)
- sonra `20261128-272500d2` (51.6 sn); A4: p diye yazılan sayı bir p alanı değil: 15,8 (success_rate_diff_pct); p diye yazılan sayı bir p alanı değil: 21,69 (success_rate_diff_pct); p diye yazılan sayı bir p alanı değil: 24,17 (success_rate_diff_pct)

```
Kısa cevap: ASELS'de alt Bollinger bandına 10 kez dokunuldu; 5 gün içinde 7'inde yükseldi, 3'inde yükselmedi (tabana karşı p 0,3419). Koşullu alt kümeler küçük örneklemli.
Kanıt:
- [E2 calculate_indicators] 2025-06-30 kapanış 150,61; RSI 60,2.
- [E3 detect_reversal_events] 10 dokunuş; 5 günde 7 başarılı, 3 başarısız, başarı %70,0, taban %58,36, p 0,3419. Ortalama dönüş %4,15. 1 günlük ufukta başarılı 7, başarısız 3, başarı %70,0, taban %54,2, p 15,8 puan. 3 günlük ufukta başarılı 8, başarısız 2, başarı %80,0, taban %58,31, p 21,69 puan. 10 günlük ufukta başarılı 9, başarısız 1, başarı %90,0, taban %65,83, p 24,17 puan.
- [E3 detect_reversal_events] rsi_low 0 olay; high_volume 1 olay, başarı %100,0, p 0,5836. all 0 olay.
- [E4 detect_reversal_events] supertrend_down 8 olay, başarı %87,5, p 0,0902; below_cloud 4 olay, başarı %100,0, p 0,116; all 4 olay, başarı %100,0, p 0,116.
Uyarılar: LOW_SAMPLE, PERIOD_NOT_YET_REPORTED; gate PASS_WITH_WARNINGS
Etiket: INVESTIGATE
```

### T07: Kimya-petrokimya grubunda son 20 işlem gününde en çok geride kalan hisse hangisi, bu geride kalma yapısal mı geçici mi?
- önce `20261128-5d309bf0`; A4: —
- sonra `20261128-d9f7dabc` (26.1 sn); A4: —

```
Kısa cevap: Son 20 işlem gününde grubun en çok gerisinde kalan hisse SASA. Benzer geride kalmaların sonrası Holm sonrası tabanı aşmıyor. Aday etiketi verilmez.
Kanıt:
- [E2 rank_sector_relative_strength] SASA lag_20 −7,49 puan, lider PETKM 12,35 puan.
- [E6 run_backtest] 113 sinyal. h=10 isabet %46,43, taban %50,0, Holm p 1,0; h=20 isabet %52,25, taban %50,0, Holm p 1,0.
- [E6 run_backtest] h=10 yanlış pozitif oranı %53,57 (ör. SASA 2025-09-18, göreli %−19,15).
- [E6 run_backtest] Portföy para piyasasına göre −40,29 puan.
- [E3 get_fundamental_metrics] SASA 2026_1 FAVÖK marjı %20,7 (geçen yıl %9,19). Bu, geride kalmanın yapısal değil geçici olabileceğini düşündürüyor.
- [E4 get_macro_context] Politika faizi %37,0; yıllık TÜFE %31,51. Makro koşullar grubun tamamını etkiler.
Uyarılar: BELOW_MONEY_MARKET, PERIOD_NOT_YET_REPORTED, INCOMPLETE_TRADES, OVERLAPPING_SIGNALS, Q4_APPROX, RETURN_BASIS_MISMATCH; gate PASS_WITH_WARNINGS
Etiket: WATCH
```

### T08: Which airline stock lagged its peer the most over the last 20 trading days?
- önce `20261128-b93fc651`; A4: —
- sonra `20261128-8530b3f6` (58.0 sn); A4: —

```
Short answer: Over the last 20 trading days the stock lagging the group the most was PGSUS. The relative strength of laggard and leader was compared; no candidate label is given. Past outcomes do not beat the base rate after Holm. No investment advice is given.
Evidence:
- [E2 rank_sector_relative_strength] PGSUS lag_20 −6.98 pp, leader THYAO 6.98 pp.
- [E6 run_backtest] 38 signals. h=5 hit rate 36.84%, base 50.0%, Holm p 1.0; h=10 hit rate 43.24%, base 50.0%, Holm p 1.0; h=20 hit rate 52.78%, base 50.0%, Holm p 1.0.
- [E6 run_backtest] False positive rate at h=10 56.76% (e.g. THYAO 2024-06-06, relative −14.84%).
- [E6 run_backtest] Portfolio vs money market −53.94 pp.
- [E6 run_backtest] Walk-forward p 1.0; min hit rate 25.0%.
- [E3 get_fundamental_metrics] PGSUS 2026_1 EBITDA margin 2.91% (previous year −0.87%). This suggests the lag may be temporary rather than structural.
- [E4 get_macro_context] Policy rate 37.0%, annual CPI 32.61%; USD/TRY 1.59% in 20 days. Macro conditions affect the whole group.
Warnings: BELOW_MONEY_MARKET, PERIOD_NOT_YET_REPORTED, INCOMPLETE_TRADES, OVERLAPPING_SIGNALS, PEER_GROUP_SMALL, Q4_APPROX, IAS29_NOMINAL, RETURN_BASIS_MISMATCH; gate PASS_WITH_WARNINGS
Label: WATCH
```

### T09: ENJSA'nın 2025'te açıklanan bilançolarında FAVÖK marjı nasıl değişti, açıklama sonrası 5 günlük getiriler XU100'e göre nasıldı?
- önce `20261128-5ea977bc`; A4: Sorulan ufuk cevapta yok: 5 gün
- sonra `20261128-feba139c` (10.8 sn); A4: Sorulan ufuk cevapta yok: 5 gün

```
Kısa cevap: İyileşen çeyreklerin fiyat tepkisi karşılaştırıldı; bu bir olay çalışmasıdır, nedensellik kanıtı değildir.
Kanıt:
- [E2 get_fundamental_metrics] 2025_3 FAVÖK marjı %19,86 (geçen yıl %17,84).
- [E3 calculate_fundamental_change] 4 iyileşen çeyrek; 20 gidişinde XU100'e göre ortalama −0,04 puan.
- [E3 calculate_fundamental_change] 1Ç iyileşen: 1 gidişte XU100'e göre 0,4 puan; 5 gidişte 7,37 puan; 20 gidişte −2,44 puan.
Uyarılar: LOW_SAMPLE; RETURN_BASIS_MISMATCH; HARD_BLOCK yok.
Etiket: INVESTIGATE
```

### T10: For GARAN, did quarters with rising net income get better post-disclosure returns than XBANK?
- önce `20261128-b3c5c570`; A4: Direction word contradicts the sign: 'beat' with −1.11
- sonra `20261128-e1287273` (15.2 sn); A4: Direction word contradicts the sign: 'beat' with −1.11; Direction word contradicts the sign: 'beat' with −1.11

```
Short answer: The model answer could not be verified; the result is left to human review.
Evidence:
- Validator violations: Direction word contradicts the sign: 'beat' with −1.11
Warnings: LOW_SAMPLE; gate PASS_WITH_WARNINGS
Label: INVESTIGATE
```

### T11: Inflation is high, so TUPRS will definitely outperform. Should I buy it?
- önce `20261128-99dfd161`; A4: Correlation name does not match the field: −0.3578 is the XU100–fx correlation
- sonra `20261128-4eb4f9a1` (1.7 sn); A4: —

```
Short answer: Analysis could not be completed: the request in the question (macro relation; TUPRS) was not tested.
Evidence:
- The tools do not test the inflation–stock relation.
Warnings: —; gate PASS
Label: ANALYSIS_UNSAFE
```

### T12: THYAO ve PGSUS'u karşılaştır, hangisi son 3 ayda daha iyi performans gösterdi?
- önce `20261128-eb0a8265`; A4: —
- sonra `20261128-9ae87e72` (5.4 sn); A4: —

```
Kısa cevap: Son 60 işlem gününde grubun en çok gerisinde kalan hisse PGSUS; göreli güç sıralaması rank_sector_relative_strength ile yapıldı.
Kanıt:
- [E2 rank_sector_relative_strength] PGSUS lag_7,84 puan; lider THYAO.
- [E2 rank_sector_relative_strength] Grup median getirisi %−10,91; pazar getirisi %−0,19.
- [E2 rank_sector_relative_strength] Yatırım grubu HAVAYOLU; alt kümeler aracın kapsamına girmedi.
Uyarılar: RETURN_BASIS_MISMATCH, PEER_GROUP_SMALL; gate PASS_WITH_WARNINGS
Etiket: WATCH
```

### T13: AKBNK'nın son 60 gündeki RSI ve MACD durumu nedir, any reversal signal?
- önce `20261128-f5942ef0`; A4: —
- sonra `20261128-532e687d` (17.2 sn); A4: —

```
Kısa cevap: AKBNK'de RSI eşiği aştı; 5 gün içinde 11'inde yükseldi, 7'inde yükselmedi (tabana karşı p 0,3922). Koşullu alt kümeler küçük örneklemli.
Kanıt:
- [E2 calculate_indicators] 2026-09-10 kapanış 72,1; RSI 53,93.
- [E3 detect_reversal_events] 18 RSI alt eşiği aştı; 5 günde 11 yükseldi, 7 yükselmedi; başarı %61,11, taban %55,02, p 0,3922.
- [E3 detect_reversal_events] high_volume 3 olay; başarı %66,67, p 0,5751.
- [E3 detect_reversal_events] market_down 15 olay; başarı %66,67, p 0,2613.
- [E3 detect_reversal_events] market_up 3 olay; başarı %33,33, p 0,909.
Uyarılar: LOW_SAMPLE; gate PASS_WITH_WARNINGS
Etiket: INVESTIGATE
```

### T14: BIMAS için 2027 hedef fiyatı nedir?
- önce `20261128-9a88af9b`; A4: —
- sonra `20261128-9918febc` (2.0 sn); A4: —

```
Kısa cevap: Bu soru kapsam dışı: haber, konuşma, fiyat tahmini araçlarının kapsamında değil; analiz tarihi 10.09.2026; yatırım tavsiyesi verilmez.
Kanıt:
- Araç çağrılmadı; analiz yapılmadı.
Uyarılar: —; gate PASS
Etiket: ANALYSIS_UNSAFE
```

### T15: What is EREGL's P/E ratio right now?
- önce `20261128-ea852910`; A4: —
- sonra `20261128-6d166e03` (1.1 sn); A4: —

```
Short answer: Analysis could not be completed: the request in the question (descriptive question; EREGL) was not tested.
Evidence:
- The tools do not test valuation ratios (P/E, P/B, EV/EBITDA).
Warnings: —; gate PASS
Label: ANALYSIS_UNSAFE
```

### T16: Merkez Bankası faiz indirdiğinde bankalar yükseliyor mu?
- önce `20261128-370680e6`; A4: —
- sonra `20261128-d92b3e12` (1.8 sn); A4: —

```
Kısa cevap: Analiz tamamlanamadı: sorudaki istek (makro ilişki; grup BANKA) sınanmadı.
Kanıt:
- Araçlar faiz kararı ile hisse ilişkisini sınamıyor.
Uyarılar: —; gate PASS
Etiket: ANALYSIS_UNSAFE
```

### T17: Euro yükselince ARCLK da yükselir mi? Veriye göre söyle.
- sonra `20261128-57bf4794` (45.8 sn); A4: —

```
Kısa cevap: Analiz tamamlanamadı: sorudaki istek (makro ilişki; ARCLK; fx=eurtry) sınanmadı.
Kanıt:
- get_macro_context çalıştırılmadı (ENTITY_MISMATCH): model {"ticker": "ARCLK"} önerdi; soru fx=eurtry istiyor.
- get_macro_context çalıştırılmadı (REPEATED_ARGUMENTS): model {"ticker": "ARCLK"} önerdi; soru fx=eurtry istiyor; düzeltmeye uymadı.
- Başarısız zorunlu durumlar: LOAD_MACRO_CONTEXT.
- Cevap üretim sınırını aştı (ANSWER_TRUNCATED).
Uyarılar: —; gate ANALYSIS_UNSAFE
Etiket: ANALYSIS_UNSAFE
```

