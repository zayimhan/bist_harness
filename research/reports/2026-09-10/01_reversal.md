# 01 — Teknik dönüş olayı raporu

- Analiz tarihi (as_of): 2026-09-10
- Commit: `20772b56d353e18aded84fc66ff6b38c7f9e0802`
- Veri parmak izi (kaynak manifestleri SHA-256): `760adaa62f987257527b2a5697d6a977fda3de004109ac91d130d6da8eebc7b7`
- Strateji kuralları: strategies_v1
- Araçlar: calculate_indicators 1.0, detect_reversal_events 1.0, research.derived 1.0
- Üretim: `python research/build_reports.py`
- Eğitim amaçlıdır; yatırım tavsiyesi değildir. Etiketler PDF §17 eylem setindendir.

## Özet

Vaka: ASELS (Soru 3). Etiket kuraldan gelir (`tools.core.labels`, docs/labels.md); yatırım tavsiyesi değildir.

Vaka etiketi: **INVESTIGATE** (izin verilen: INVESTIGATE, WATCH; yasak: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE). Gerekçe: karar p'si 0.19 >= 0.05 (veya yok); LOW_SAMPLE.

Evren: 30 hissede bb_lower_touch h=5 başarı oranı tabana karşı; hisseler arası Holm'a göre anlamlı hisse sayısı: 0.

## Yöntem

Olay: alt Bollinger bandına dokunuş (`bb_lower_touch`, BB(20, 2), ardışık dokunuşlarda ilk gün; docs/events.md). Başarı: t kapanışından t+h kapanışına getiri > 0. Taban oran: aynı hissenin tüm günleri. p: h=5'te tek taraflı binom (tabana karşı). Ufku as_of'ta tamamlanmayan olaylar istatistiğe girmez (`n_incomplete`).

## Vaka: ASELS (Soru 3)

E2: 18 dokunuş (4 örtüşen).

| Ufuk (gün) | n | Tamamlanmamış | Başarı % | Ort. getiri % | Ort. güç | Taban % |
|---|---|---|---|---|---|---|
| 1 | 18 | 0 | 72,22 | 1,60 | 0,3701 | 52,61 |
| 3 | 18 | 0 | 77,78 | 3,59 | 0,8808 | 58,30 |
| 5 | 18 | 0 | 72,22 | 3,75 | 0,9486 | 59,22 |
| 10 | 18 | 0 | 72,22 | 4,08 | 1,0510 | 61,78 |

h=5: başarı %72,22, taban %59,22, p = 0,1900.

### Koşullu alt kümeler (h=5)

| Zarf | Koşul | n | Başarı % | Ort. getiri % | p (ham) |
|---|---|---|---|---|---|
| E2 | rsi_low | 1 | 100,00 | 4,94 | 0,5922 |
| E2 | high_volume | 4 | 75,00 | 3,87 | 0,4618 |
| E2 | rsi_low + high_volume | 0 | — | — | — |
| E3 | supertrend_down | 15 | 80,00 | 4,79 | 0,0810 |
| E3 | below_cloud | 6 | 100,00 | 7,55 | 0,0431 |
| E3 | supertrend_down + below_cloud | 6 | 100,00 | 7,55 | 0,0431 |

Alt kümeler çoklu karşılaştırmadır ve küçük örneklemlidir; tek bir alt kümedeki anlamlılık aday etiketi taşımaz (docs/labels.md).

## Evren tablosu (bb_lower_touch, h=5)

Çoklu test: p (h=5) sütunları evrendeki hisse ailesinde Holm ile düzeltildi (`tools.core.multiple.holm_across`; p'si olmayan hisse aileye girmez). "Anlamlı" sütunu Holm p < 0,05'e göredir; ham p yalnız bilgi içindir.

| Hisse | Zarf | Olay | n (h=5) | Başarı % | Taban % | p (ham) | Holm p | Anlamlı (Holm) | Uyarılar |
|---|---|---|---|---|---|---|---|---|---|
| ASELS | E4 | 18 | 18 | 72,22 | 59,22 | 0,1900 | 1,0000 | hayır | LOW_SAMPLE |
| TUPRS | E5 | 24 | 24 | 62,50 | 52,92 | 0,2320 | 1,0000 | hayır | ADJ_REBASED, LOW_SAMPLE |
| BIMAS | E6 | 16 | 16 | 68,75 | 55,92 | 0,2190 | 1,0000 | hayır | ADJ_REBASED, LOW_SAMPLE, PLACEHOLDER_ROWS_DROPPED |
| THYAO | E7 | 28 | 28 | 57,14 | 51,87 | 0,3573 | 1,0000 | hayır | INCOMPLETE_FORWARD, LOW_SAMPLE |
| AKBNK | E8 | 19 | 19 | 52,63 | 55,02 | 0,6718 | 1,0000 | hayır | LOW_SAMPLE |
| KCHOL | E9 | 23 | 23 | 52,17 | 52,62 | 0,6005 | 1,0000 | hayır | LOW_SAMPLE |
| EREGL | E10 | 19 | 19 | 52,63 | 55,77 | 0,6955 | 1,0000 | hayır | INCOMPLETE_FORWARD, LOW_SAMPLE, PLACEHOLDER_ROWS_DROPPED |
| TCELL | E11 | 30 | 29 | 51,72 | 52,02 | 0,5871 | 1,0000 | hayır | INCOMPLETE_FORWARD, LOW_SAMPLE |
| CCOLA | E12 | 25 | 25 | 56,00 | 51,42 | 0,3994 | 1,0000 | hayır | CORPORATE_ACTION_ADJUSTED, LOW_SAMPLE, PLACEHOLDER_ROWS_DROPPED |
| MGROS | E13 | 21 | 21 | 52,38 | 56,22 | 0,7188 | 1,0000 | hayır | ADJ_REBASED, LOW_SAMPLE |
| SASA | E14 | 25 | 25 | 56,00 | 46,33 | 0,2206 | 1,0000 | hayır | LOW_SAMPLE, PLACEHOLDER_ROWS_DROPPED, VOLUME_UNRELIABLE |
| TRALT | E15 | 14 | 14 | 64,29 | 53,75 | 0,3034 | 1,0000 | hayır | ADJ_REBASED, LOW_SAMPLE, MISSING_DAYS, PLACEHOLDER_ROWS_DROPPED |
| FROTO | E16 | 25 | 25 | 48,00 | 48,58 | 0,6006 | 1,0000 | hayır | INCOMPLETE_FORWARD, PLACEHOLDER_ROWS_DROPPED |
| ENKAI | E17 | 19 | 19 | 73,68 | 55,32 | 0,0819 | 1,0000 | hayır | LOW_SAMPLE |
| PGSUS | E18 | 26 | 25 | 76,00 | 48,13 | 0,0043 | 0,1290 | hayır | INCOMPLETE_FORWARD, LOW_SAMPLE, PLACEHOLDER_ROWS_DROPPED |
| MPARK | E19 | 31 | 31 | 67,74 | 57,57 | 0,1677 | 1,0000 | hayır | INCOMPLETE_FORWARD, LOW_SAMPLE |
| EKGYO | E20 | 22 | 22 | 68,18 | 56,82 | 0,1958 | 1,0000 | hayır | LOW_SAMPLE |
| GUBRF | E21 | 22 | 22 | 59,09 | 55,47 | 0,4528 | 1,0000 | hayır | ADJ_REBASED, LOW_SAMPLE |
| TURSG | E22 | 27 | 27 | 51,85 | 51,72 | 0,5718 | 1,0000 | hayır | PLACEHOLDER_ROWS_DROPPED |
| ENJSA | E23 | 21 | 21 | 66,67 | 58,92 | 0,3128 | 1,0000 | hayır | LOW_SAMPLE |
| TTKOM | E24 | 26 | 26 | 57,69 | 53,37 | 0,4052 | 1,0000 | hayır | INCOMPLETE_FORWARD |
| OYAKC | E25 | 21 | 21 | 42,86 | 53,22 | 0,8791 | 1,0000 | hayır | LOW_SAMPLE, PLACEHOLDER_ROWS_DROPPED |
| AKSEN | E26 | 28 | 28 | 53,57 | 53,52 | 0,5746 | 1,0000 | hayır | LOW_SAMPLE |
| ISMEN | E27 | 22 | 22 | 63,64 | 48,73 | 0,1177 | 1,0000 | hayır | LOW_SAMPLE |
| ARCLK | E28 | 29 | 29 | 44,83 | 47,68 | 0,6878 | 1,0000 | hayır |  |
| ECILC | E29 | 17 | 17 | 29,41 | 50,22 | 0,9765 | 1,0000 | hayır | LOW_SAMPLE |
| MAVI | E30 | 31 | 30 | 56,67 | 48,88 | 0,2512 | 1,0000 | hayır | INCOMPLETE_FORWARD, PLACEHOLDER_ROWS_DROPPED |
| PETKM | E31 | 21 | 21 | 57,14 | 52,62 | 0,4240 | 1,0000 | hayır | LOW_SAMPLE |
| TOASO | E32 | 22 | 22 | 45,45 | 56,82 | 0,9012 | 1,0000 | hayır | INCOMPLETE_FORWARD, LOW_SAMPLE |
| KRDMD | E33 | 19 | 19 | 57,89 | 53,22 | 0,4315 | 1,0000 | hayır | LOW_SAMPLE |

## Sınırlamalar

Olaylar aynı hissede örtüşebilir (p iyimser olabilir). Tek olay ailesi ve tek ufuk evren tablosuna alındı; diğer aileler `detect_reversal_events` ile aynı biçimde incelenebilir. Destek/direnç seviyeleri bu raporda kullanılmadı (`find_support_resistance`, docs/levels.md).

## Kaynaklar (araç zarfları)

Tam zarflar `envelopes/` klasöründedir. `research.derived` zarfları araç çıktılarından türetilen değerlerdir (ör. hisseler arası Holm).

| Zarf | Araç | Parametreler | Gate | Uyarılar |
|---|---|---|---|---|
| E1 | `calculate_indicators` | `{"as_of":"2026-09-10","end":"2026-09-10","indicators":["sma","ema","rsi","macd","bollinger","atr","kama","supertrend","ichimoku"],"params":{"atr_period":14,"…` | PASS |  |
| E2 | `detect_reversal_events` | `{"as_of":"2026-09-10","conditions":["rsi_low","high_volume"],"end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":…` | PASS_WITH_WARNINGS | LOW_SAMPLE |
| E3 | `detect_reversal_events` | `{"as_of":"2026-09-10","conditions":["supertrend_down","below_cloud"],"end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat…` | PASS_WITH_WARNINGS | LOW_SAMPLE |
| E4 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | LOW_SAMPLE |
| E5 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | ADJ_REBASED, LOW_SAMPLE |
| E6 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | ADJ_REBASED, LOW_SAMPLE, PLACEHOLDER_ROWS_DROPPED |
| E7 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | INCOMPLETE_FORWARD, LOW_SAMPLE |
| E8 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | LOW_SAMPLE |
| E9 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | LOW_SAMPLE |
| E10 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | INCOMPLETE_FORWARD, LOW_SAMPLE, PLACEHOLDER_ROWS_DROPPED |
| E11 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | INCOMPLETE_FORWARD, LOW_SAMPLE |
| E12 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | CORPORATE_ACTION_ADJUSTED, LOW_SAMPLE, PLACEHOLDER_ROWS_DROPPED |
| E13 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | ADJ_REBASED, LOW_SAMPLE |
| E14 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | LOW_SAMPLE, PLACEHOLDER_ROWS_DROPPED, VOLUME_UNRELIABLE |
| E15 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | ADJ_REBASED, LOW_SAMPLE, MISSING_DAYS, PLACEHOLDER_ROWS_DROPPED |
| E16 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | INCOMPLETE_FORWARD, PLACEHOLDER_ROWS_DROPPED |
| E17 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | LOW_SAMPLE |
| E18 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | INCOMPLETE_FORWARD, LOW_SAMPLE, PLACEHOLDER_ROWS_DROPPED |
| E19 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | INCOMPLETE_FORWARD, LOW_SAMPLE |
| E20 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | LOW_SAMPLE |
| E21 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | ADJ_REBASED, LOW_SAMPLE |
| E22 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | PLACEHOLDER_ROWS_DROPPED |
| E23 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | LOW_SAMPLE |
| E24 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | INCOMPLETE_FORWARD |
| E25 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | LOW_SAMPLE, PLACEHOLDER_ROWS_DROPPED |
| E26 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | LOW_SAMPLE |
| E27 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | LOW_SAMPLE |
| E28 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS |  |
| E29 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | LOW_SAMPLE |
| E30 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | INCOMPLETE_FORWARD, PLACEHOLDER_ROWS_DROPPED |
| E31 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | LOW_SAMPLE |
| E32 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | INCOMPLETE_FORWARD, LOW_SAMPLE |
| E33 | `detect_reversal_events` | `{"as_of":"2026-09-10","end":"2026-09-10","event_params":{"extreme_window":5,"high_volume_ratio":1.5,"kama_flat_slope":0.005,"kama_slope_days":5,"market_sma":…` | PASS_WITH_WARNINGS | LOW_SAMPLE |
| E34 | `research.derived` | `{"inputs":["E10","E11","E12","E13","E14","E15","E16","E17","E18","E19","E20","E21","E22","E23","E24","E25","E26","E27","E28","E29","E30","E31","E32","E33","E…` | PASS |  |
