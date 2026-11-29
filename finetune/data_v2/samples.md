# bist-ft2 örnek konuşmalar (her alt türden bir; TR ve EN dönüşümlü)

Her örnek öğretilen son turun (cevap) tam bağlamıdır: soru, harness mesajları (fmt_v3 "Sorudan" satırı dahil), araç çağrıları ve model görünümü, hedef cevap. Sistem istemi gösterilmez.

## 1. backtest_event (tr, train, train-034-tr#5)

**kullanıcı / harness**
```
01.07.2024 – 31.03.2026 aralığında ENJSA hissesinde Supertrend yükselişe döndükten sonra alım yapıp 5 gün tutan stratejiyi geriye dönük test et.
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: soru türü technical_reversal; hisseler ENJSA; dönem 2024-07-01 – 2026-03-31.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; uyarılar MISSING_DAYS, PERIOD_NOT_YET_REPORTED; HARD_BLOCK yok.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: atlandı (kapsam dışı).
```

**kullanıcı / harness**
```
[DURUM 1/3] CALCULATE_TECHNICALS (zorunlu)
Araçlar: calculate_indicators, find_support_resistance
Sorudan (argümanlarda kullan):
Hisse: ENJSA
Dönem: 2024-07-01 – 2026-03-31
Analiz tarihi: 2026-03-31
Amaç: hissenin güncel teknik durumunu al.
```

**model → calculate_indicators** `{"ticker": "ENJSA", "start": "2025-12-20", "end": "2026-03-31"}`

**araç (calculate_indicators)**
```
{"eid": "E2", "tool": "calculate_indicators", "as_of": "2026-03-31", "data_window": {"start": "2025-12-22", "end": "2026-03-31"}, "result": {"currency": "TRY", "price_basis": "adjusted_ohlc", "date": "2026-03-31", "close": 109.83, "close_unadjusted": 114.5, "indicators": {"sma": {"sma_20": {"value": 109.16, "price_vs": "above", "distance_pct": 0.62}, "sma_50": {"value": 104.92, "price_vs": "above", "distance_pct": 4.68}}, "ema": {"ema_20": {"value": 109.91, "price_vs": "below", "distance_pct": -0.07}}, "rsi": {"value": 51.75, "zone": "neutral"}, "macd": {"macd": 2.3219, "signal": 2.8012, "histogram": -0.4794, "histogram_sign": "negative", "last_cross": {"date": "2026-03-26", "type": "bearish …(kısaltıldı)
```

**kullanıcı / harness**
```
[DURUM 1/3] CALCULATE_TECHNICALS (zorunlu)
Araçlar: calculate_indicators, find_support_resistance
Sorudan (argümanlarda kullan):
Hisse: ENJSA
Dönem: 2024-07-01 – 2026-03-31
Analiz tarihi: 2026-03-31
Devam: başka çağrı gerekmiyorsa TAMAM yaz.
```

**model**
```
TAMAM
```

**kullanıcı / harness**
```
[DURUM 2/3] RUN_PATTERN_AND_REVERSAL_ANALYSIS (zorunlu)
Araçlar: detect_reversal_events, run_backtest
Sorudan (argümanlarda kullan):
Hisse: ENJSA
Dönem: 2024-07-01 – 2026-03-31
Analiz tarihi: 2026-03-31
Olay: supertrend_flip_up
Strateji: reversal_event (event_type=supertrend_flip_up, tut 5)
Amaç: sorudaki olayı ve koşul setlerini geçmişte sına.
```

**model → run_backtest** `{"ticker": "ENJSA", "start": "2024-07-01", "end": "2026-03-31", "strategy": "reversal_event", "strategy_params": {"event_type": "supertrend_flip_up"}, "hold": 5}`

**araç (run_backtest)**
```
{"eid": "E3", "tool": "run_backtest", "as_of": "2026-03-31", "data_window": {"start": "2024-07-01", "end": "2026-03-31"}, "result": {"below_money_market": true, "strategy": "reversal_event", "group": "ELEKTRIK", "universe_tickers": ["ENJSA", "AKSEN"], "sector_benchmark": "XU100", "signal_study": {"measure": "directional_absolute", "n_signals": 10, "holm_family": [5, 10, 20], "at_hold": {"false_positive_rate_pct": 60.0}, "horizons": {"5": {"n": 10, "hit_rate_pct": 50.0, "base_hit_rate_pct": 54.12, "significant": false, "p_holm": 1.0, "p_value": 0.7194, "mean_relative_pct": -0.4, "mean_absolute_pct": 0.4}, "10": {"n": 10, "hit_rate_pct": 40.0, "base_hit_rate_pct": 55.9, "significant": false, " …(kısaltıldı)
```

**kullanıcı / harness**
```
[DURUM 2/3] RUN_PATTERN_AND_REVERSAL_ANALYSIS (zorunlu)
Araçlar: detect_reversal_events, run_backtest
Sorudan (argümanlarda kullan):
Hisse: ENJSA
Dönem: 2024-07-01 – 2026-03-31
Analiz tarihi: 2026-03-31
Olay: supertrend_flip_up
Strateji: reversal_event (event_type=supertrend_flip_up, tut 5)
Devam: başka çağrı gerekmiyorsa TAMAM yaz.
```

**model**
```
TAMAM
```

**kullanıcı / harness**
```
[HARNESS] E4 PREVIEW_STRATEGIES (compare_strategies): test döneminde hiçbir varyant tabanı Holm'a göre aşmadı; en iyi varyant yok (aday A, Holm p 0,1040).
```

**kullanıcı / harness**
```
[DURUM 3/3] GENERATE_EXPLANATION (araç yok)
Gate: INVESTIGATE (E1–E4)
İzin verilen etiketler: INVESTIGATE, WATCH
Yasak etiketler: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Gerekçe (labels.py): karar aracı (detect_reversal_events) zarfı yok; karar p'si yok; kenar olumlu değil (isabet ≤ taban vb.); gate INVESTIGATE
Zorunlu uyarılar: BELOW_MONEY_MARKET, LOW_SAMPLE, PERIOD_NOT_YET_REPORTED
Cevabı biçime göre yaz.
```

**model**
```
Kısa cevap: ENJSA hissesinde Supertrend'in yükselişe dönüşü sonrası alıp 5 gün tutan strateji para piyasasının altında kaldı (−7,35 puan). Aday etiketi verilmez.
Kanıt:
- [E2 calculate_indicators] 2026-03-31 kapanış 109,83; RSI 51,75.
- [E3 run_backtest] 10 sinyal; 5 günde isabet %50,0, taban %54,12, Holm p 1,0.
- [E3 run_backtest] Portföy para piyasasına göre −7,35 puan (para piyasasının altında); 10 işlem, maliyetler düşülmüş.
Uyarılar: BELOW_MONEY_MARKET, LOW_SAMPLE, PERIOD_NOT_YET_REPORTED, FEW_SIGNALS_HIGH_RETURN, INCOMPLETE_TRADES, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH; gate INVESTIGATE
Etiket: INVESTIGATE
```

## 2. comparison (en, train, train-219-en#2)

**kullanıcı / harness**
```
Compare the relative strength of PETKM and TCELL over the last 40 trading days; which is better?
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: question type general_descriptive; stocks PETKM, TCELL.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; warnings MISSING_DAYS, PERIOD_NOT_YET_REPORTED; no HARD_BLOCK.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: skipped (out of scope).
```

**kullanıcı / harness**
```
[STATE 1/2] RUN_SECTOR_RELATIVE_ANALYSIS (mandatory)
Tools: rank_sector_relative_strength
From the question (use in the arguments):
Stocks: PETKM, TCELL
Period: 2024-01-01 – 2025-06-30
Window: 40 trading days
Analysis date: 2025-06-30
Goal: compare the relative strength of the stocks.
```

**model → rank_sector_relative_strength** `{"tickers": ["PETKM", "TCELL"], "window": 40}`

**araç (rank_sector_relative_strength)**
```
{"eid": "E2", "tool": "rank_sector_relative_strength", "as_of": "2025-06-30", "data_window": {"start": "2025-03-27", "end": "2025-06-30"}, "result": {"mode": "tickers", "main_window": 40, "date": "2025-06-30", "members": [{"ticker": "TCELL", "rank": 1, "return_pct": 7.52, "lag_pp": 3.59}, {"ticker": "PETKM", "rank": 2, "return_pct": 3.93, "lag_pp": -3.59}], "group_median_pct": 5.72, "sector_benchmark": "XU100", "market_return_pct": 7.85, "sector_return": {"source": "group_median", "return_pct": 5.72}, "sector_vs_market_pp": -2.12, "sector_strong": false, "leader": {"ticker": "TCELL", "return_pct": 7.52, "lag_pp": 3.59}, "laggard": {"ticker": "PETKM", "return_pct": 3.93, "lag_pp": -3.59, "lag …(kısaltıldı)
```

**kullanıcı / harness**
```
[STATE 2/2] GENERATE_EXPLANATION (no tools)
Gate: PASS_WITH_WARNINGS (E1–E2)
Allowed labels: WATCH, INVESTIGATE
Forbidden labels: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Reason (labels.py): this question type has no candidate label
Required warnings: PERIOD_NOT_YET_REPORTED
Write the answer in the format.
```

**model**
```
Short answer: Over the last 40 trading days TCELL did better than PETKM; this is a description of past returns, not a forecast.
Evidence:
- [E2 rank_sector_relative_strength] 40-day return: PETKM 3.93%, TCELL 7.52%.
- [E2 rank_sector_relative_strength] Benchmark XU100; group median 5.72%.
Warnings: PERIOD_NOT_YET_REPORTED, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH; gate PASS_WITH_WARNINGS
Label: WATCH
```

## 3. event (tr, train, train-000-tr#5)

**kullanıcı / harness**
```
AKSEN için fiyat Ichimoku bulutunun üstüne çıktıktan sonra 3, 5 ve 10 gün içinde dönüş gerçekleşti mi (01.01.2024 – 30.06.2025)?
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: soru türü technical_reversal; hisseler AKSEN; dönem 2024-01-01 – 2025-06-30.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; uyarılar MISSING_DAYS, PERIOD_NOT_YET_REPORTED; HARD_BLOCK yok.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: atlandı (kapsam dışı).
```

**kullanıcı / harness**
```
[DURUM 1/3] CALCULATE_TECHNICALS (zorunlu)
Araçlar: calculate_indicators, find_support_resistance
Sorudan (argümanlarda kullan):
Hisse: AKSEN
Dönem: 2024-01-01 – 2025-06-30
Analiz tarihi: 2025-06-30
Amaç: hissenin güncel teknik durumunu al.
```

**model → calculate_indicators** `{"ticker": "AKSEN", "start": "2025-03-21", "end": "2025-06-30"}`

**araç (calculate_indicators)**
```
{"eid": "E2", "tool": "calculate_indicators", "as_of": "2025-06-30", "data_window": {"start": "2025-03-21", "end": "2025-06-30"}, "result": {"currency": "TRY", "price_basis": "adjusted_ohlc", "date": "2025-06-30", "close": 33.34, "close_unadjusted": 33.34, "indicators": {"sma": {"sma_20": {"value": 32.85, "price_vs": "above", "distance_pct": 1.49}, "sma_50": {"value": 32.8, "price_vs": "above", "distance_pct": 1.63}}, "ema": {"ema_20": {"value": 32.78, "price_vs": "above", "distance_pct": 1.7}}, "rsi": {"value": 53.13, "zone": "neutral"}, "macd": {"macd": -0.1692, "signal": -0.1679, "histogram": -0.0013, "histogram_sign": "negative", "last_cross": {"date": "2025-06-18", "type": "bearish"}},  …(kısaltıldı)
```

**kullanıcı / harness**
```
[DURUM 1/3] CALCULATE_TECHNICALS (zorunlu)
Araçlar: calculate_indicators, find_support_resistance
Sorudan (argümanlarda kullan):
Hisse: AKSEN
Dönem: 2024-01-01 – 2025-06-30
Analiz tarihi: 2025-06-30
Devam: başka çağrı gerekmiyorsa TAMAM yaz.
```

**model**
```
TAMAM
```

**kullanıcı / harness**
```
[DURUM 2/3] RUN_PATTERN_AND_REVERSAL_ANALYSIS (zorunlu)
Araçlar: detect_reversal_events, run_backtest
Sorudan (argümanlarda kullan):
Hisse: AKSEN
Dönem: 2024-01-01 – 2025-06-30
Analiz tarihi: 2025-06-30
Olay: cloud_breakout_up
Ufuklar: 3, 5, 10
Amaç: sorudaki olayı ve koşul setlerini geçmişte sına.
```

**model → detect_reversal_events** `{"ticker": "AKSEN", "start": "2024-01-01", "end": "2025-06-30", "event_type": "cloud_breakout_up", "horizons": [3, 5, 10]}`

**araç (detect_reversal_events)**
```
{"eid": "E3", "tool": "detect_reversal_events", "as_of": "2025-06-30", "data_window": {"start": "2024-01-02", "end": "2025-06-30"}, "result": {"event_type": "cloud_breakout_up", "expected_direction": "up", "n_events": 6, "n_overlapping": 3, "summary": {"3": {"n": 6, "n_incomplete": 0, "success_ret": 2, "failure_ret": 4, "success_rate_ret_pct": 33.33, "success_rate_mfe_pct": 66.67, "mean_return_pct": -0.19, "median_return_pct": -1.81, "mean_strength": -0.115}, "5": {"n": 6, "n_incomplete": 0, "success_ret": 2, "failure_ret": 4, "success_rate_ret_pct": 33.33, "success_rate_mfe_pct": 66.67, "mean_return_pct": -0.03, "median_return_pct": -1.37, "mean_strength": 0.0128, "base_rate_pct": 49.86, "p …(kısaltıldı)
```

**kullanıcı / harness**
```
[DURUM 2/3] RUN_PATTERN_AND_REVERSAL_ANALYSIS (zorunlu)
Araçlar: detect_reversal_events, run_backtest
Sorudan (argümanlarda kullan):
Hisse: AKSEN
Dönem: 2024-01-01 – 2025-06-30
Analiz tarihi: 2025-06-30
Olay: cloud_breakout_up
Ufuklar: 3, 5, 10
Devam: başka çağrı gerekmiyorsa TAMAM yaz.
```

**model**
```
TAMAM
```

**kullanıcı / harness**
```
[HARNESS] E4 PREVIEW_STRATEGIES (compare_strategies): strateji test dönemi analiz tarihinden sonra başlıyor; önizleme yok.
```

**kullanıcı / harness**
```
[DURUM 3/3] GENERATE_EXPLANATION (araç yok)
Gate: INVESTIGATE (E1–E4)
İzin verilen etiketler: INVESTIGATE, WATCH
Yasak etiketler: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Gerekçe (labels.py): karar p'si 0,8893 ≥ 0,05; kenar olumlu değil (isabet ≤ taban vb.); LOW_SAMPLE; gate INVESTIGATE
Zorunlu uyarılar: LOW_SAMPLE, PERIOD_NOT_YET_REPORTED
Cevabı biçime göre yaz.
```

**model**
```
Kısa cevap: AKSEN hissesinde bulutun yukarı kırılması olayı 6 kez görüldü; beklenen yön yükseliş. 3 günde başarı %33,33, taban %49,86. Küçük örneklem.
Kanıt:
- [E2 calculate_indicators] 2025-06-30 kapanış 33,34; RSI 53,13.
- [E3 detect_reversal_events] 3 gün: 2 başarılı, 4 başarısız, başarı %33,33, taban %49,86.
- [E3 detect_reversal_events] 5 gün: 2 başarılı, 4 başarısız, başarı %33,33, taban %49,86, p 0,8893.
- [E3 detect_reversal_events] 10 gün: 4 başarılı, 2 başarısız, başarı %66,67, taban %49,44.
- [E3 detect_reversal_events] 10 günde tamamlanmamış: 0; tamamlanmamış olaylar istatistiğe girmedi.
Uyarılar: LOW_SAMPLE, PERIOD_NOT_YET_REPORTED; gate INVESTIGATE
Etiket: INVESTIGATE
```

## 4. event_cond (en, train, train-015-en#5)

**kullanıcı / harness**
```
What is the success rate of KCHOL within 1 and 10 days after an RSI trough on high volume?
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: question type technical_reversal; stocks KCHOL.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; warnings MISSING_DAYS, PERIOD_NOT_YET_REPORTED; no HARD_BLOCK.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: skipped (out of scope).
```

**kullanıcı / harness**
```
[STATE 1/3] CALCULATE_TECHNICALS (mandatory)
Tools: calculate_indicators, find_support_resistance
From the question (use in the arguments):
Stock: KCHOL
Period: 2024-01-01 – 2025-12-31
Analysis date: 2025-12-31
Goal: get the stock's current technical state.
```

**model → calculate_indicators** `{"ticker": "KCHOL", "start": "2025-09-21", "end": "2025-12-31"}`

**araç (calculate_indicators)**
```
{"eid": "E2", "tool": "calculate_indicators", "as_of": "2025-12-31", "data_window": {"start": "2025-09-22", "end": "2025-12-31"}, "result": {"currency": "TRY", "price_basis": "adjusted_ohlc", "date": "2025-12-31", "close": 162.72, "close_unadjusted": 168.8, "indicators": {"sma": {"sma_20": {"value": 165.66, "price_vs": "below", "distance_pct": -1.78}, "sma_50": {"value": 163.99, "price_vs": "below", "distance_pct": -0.78}}, "ema": {"ema_20": {"value": 164.62, "price_vs": "below", "distance_pct": -1.16}}, "rsi": {"value": 45.91, "zone": "neutral"}, "macd": {"macd": -0.437, "signal": 0.2712, "histogram": -0.7082, "histogram_sign": "negative", "last_cross": {"date": "2025-12-22", "type": "beari …(kısaltıldı)
```

**kullanıcı / harness**
```
[STATE 1/3] CALCULATE_TECHNICALS (mandatory)
Tools: calculate_indicators, find_support_resistance
From the question (use in the arguments):
Stock: KCHOL
Period: 2024-01-01 – 2025-12-31
Analysis date: 2025-12-31
Continue: if no other call is needed, write DONE.
```

**model**
```
DONE
```

**kullanıcı / harness**
```
[STATE 2/3] RUN_PATTERN_AND_REVERSAL_ANALYSIS (mandatory)
Tools: detect_reversal_events, run_backtest
From the question (use in the arguments):
Stock: KCHOL
Period: 2024-01-01 – 2025-12-31
Analysis date: 2025-12-31
Event: rsi_trough
Conditions: high_volume
Horizons: 1, 10
Goal: test the event and condition sets in the question in the past.
```

**model → detect_reversal_events** `{"ticker": "KCHOL", "start": "2024-01-01", "end": "2025-12-31", "event_type": "rsi_trough", "horizons": [1, 10], "conditions": ["high_volume"]}`

**araç (detect_reversal_events)**
```
{"eid": "E3", "tool": "detect_reversal_events", "as_of": "2025-12-31", "data_window": {"start": "2024-01-02", "end": "2025-12-31"}, "result": {"event_type": "rsi_trough", "expected_direction": "up", "n_events": 15, "n_overlapping": 4, "summary": {"1": {"n": 15, "n_incomplete": 0, "success_ret": 8, "failure_ret": 7, "success_rate_ret_pct": 53.33, "success_rate_mfe_pct": 53.33, "mean_return_pct": -0.08, "median_return_pct": 0.05, "mean_strength": -0.0313}, "5": {"n": 15, "n_incomplete": 0, "success_ret": 11, "failure_ret": 4, "success_rate_ret_pct": 73.33, "success_rate_mfe_pct": 93.33, "mean_return_pct": 2.39, "median_return_pct": 1.32, "mean_strength": 0.684, "base_rate_pct": 50.71, "p_value …(kısaltıldı)
```

**kullanıcı / harness**
```
[STATE 2/3] RUN_PATTERN_AND_REVERSAL_ANALYSIS (mandatory)
Tools: detect_reversal_events, run_backtest
From the question (use in the arguments):
Stock: KCHOL
Period: 2024-01-01 – 2025-12-31
Analysis date: 2025-12-31
Event: rsi_trough
Conditions: high_volume
Horizons: 1, 10
Continue: if no other call is needed, write DONE.
```

**model**
```
DONE
```

**kullanıcı / harness**
```
[HARNESS] E4 PREVIEW_STRATEGIES (compare_strategies): no variant beat the base rate in the test period after Holm; no best variant (candidate A, Holm p 0.2060).
```

**kullanıcı / harness**
```
[STATE 3/3] GENERATE_EXPLANATION (no tools)
Gate: PASS_WITH_WARNINGS (E1–E4)
Allowed labels: INVESTIGATE, WATCH
Forbidden labels: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Reason (labels.py): decision p 0.066 ≥ 0.05; LOW_SAMPLE
Required warnings: LOW_SAMPLE, PERIOD_NOT_YET_REPORTED
Write the answer in the format.
```

**model**
```
Short answer: In KCHOL there were 15 events of RSI trough; the expected move is a rise. At 1 day success 53.33% vs base 49.7%. Small sample.
Evidence:
- [E2 calculate_indicators] 2025-12-31 close 162.72; RSI 45.91.
- [E3 detect_reversal_events] 1 day: 8 successes, 7 failures, success 53.33%, base 49.7%.
- [E3 detect_reversal_events] 10 days: 9 successes, 6 failures, success 60.0%, base 50.61%.
- [E3 detect_reversal_events] Conditions at 1 day: high_volume 4 troughs.
- [E3 detect_reversal_events] Incomplete at 10 days: 0; incomplete events are excluded from the statistics; the p-value is computed only at the 5-day horizon.
Warnings: LOW_SAMPLE, PERIOD_NOT_YET_REPORTED; gate PASS_WITH_WARNINGS
Label: INVESTIGATE
```

## 5. fundamental (tr, train, train-112-tr#3)

**kullanıcı / harness**
```
TTKOM hissesinde hasılat büyümesinin arttığı dönemlerde açıklama sonrası 1 ve 5 gün tepki iyileşmeyenlerden farklı mı?
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: soru türü fundamental_reaction; hisseler TTKOM.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; uyarılar MISSING_DAYS, PERIOD_NOT_YET_REPORTED; HARD_BLOCK yok.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: atlandı (kapsam dışı).
```

**kullanıcı / harness**
```
[DURUM 1/3] LOAD_FUNDAMENTALS (zorunlu)
Araçlar: get_fundamental_metrics
Sorudan (argümanlarda kullan):
Hisse: TTKOM
Dönem: 2024-01-01 – 2025-12-31
Analiz tarihi: 2025-12-31
Amaç: çeyreklik metrikleri al.
```

**model → get_fundamental_metrics** `{"ticker": "TTKOM", "start": "2024-01-01", "end": "2025-12-31", "metrics": ["revenue_growth"]}`

**araç (get_fundamental_metrics)**
```
{"eid": "E2", "tool": "get_fundamental_metrics", "as_of": "2025-12-31", "data_window": {"start": "2024-04-18", "end": "2025-11-05"}, "result": {"ticker": "TTKOM", "template": "general", "ias29": "inflation_adjusted", "unit": "milyar TL (_bn_try), yüzde (_pct)", "periods": [{"period": "2023_4", "announced": "2024-04-18", "revenue_growth_ytd_pct": 9.61}, {"period": "2024_1", "announced": "2024-06-06", "revenue_growth_q_pct": 5.96}, {"period": "2024_2", "announced": "2024-09-19", "revenue_growth_q_pct": 4.44}, {"period": "2024_3", "announced": "2024-11-07", "revenue_growth_q_pct": 15.86}, {"period": "2024_4", "announced": "2025-03-11", "revenue_growth_ytd_pct": 11.76}, {"period": "2025_1", "ann …(kısaltıldı)
```

**kullanıcı / harness**
```
[DURUM 2/3] RUN_BACKTEST (zorunlu)
Araçlar: calculate_fundamental_change
Sorudan (argümanlarda kullan):
Hisse: TTKOM
Dönem: 2024-01-01 – 2025-12-31
Analiz tarihi: 2025-12-31
İyileşme ölçüsü: revenue_growth
Ufuklar: 1, 5
Amaç: açıklama sonrası fiyat tepkisini sına.
```

**model → calculate_fundamental_change** `{"ticker": "TTKOM", "start": "2024-01-01", "end": "2025-12-31", "improvement": "revenue_growth", "horizons": [1, 5]}`

**araç (calculate_fundamental_change)**
```
{"eid": "E3", "tool": "calculate_fundamental_change", "as_of": "2025-12-31", "data_window": {"start": "2024-04-18", "end": "2025-12-31"}, "result": {"latest_completion": {"period": "2025_3", "announced": "2025-11-05", "h5_end_date": "2025-11-11", "complete": true}, "ticker": "TTKOM", "group": "TELEKOM", "improvement_metric": "revenue_growth", "peers": ["TCELL"], "improvement_basis": "Yıllık büyüme > 0: 1-3Ç çeyrek (aynı rapor)", "events": [{"period": "2023_4", "announced": "2024-04-18", "improvement": {"growth_pct": 9.61, "improved": true}, "horizons": {"1": {"xu100_pp": -4.24, "peers_pp": -4.9}, "5": {"xu100_pp": 5.25, "peers_pp": 2.4}}}, {"period": "2024_1", "announced": "2024-06-06", "imp …(kısaltıldı)
```

**kullanıcı / harness**
```
[DURUM 3/3] GENERATE_EXPLANATION (araç yok)
Gate: PASS_WITH_WARNINGS (E1–E3)
İzin verilen etiketler: INVESTIGATE, WATCH
Yasak etiketler: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Gerekçe (labels.py): karar p'si yok; kenar olumlu değil (isabet ≤ taban vb.); LOW_SAMPLE
Zorunlu uyarılar: LOW_SAMPLE, PERIOD_NOT_YET_REPORTED
Cevabı biçime göre yaz.
```

**model**
```
Kısa cevap: TTKOM hissesinde hasılat büyümesinin arttığı çeyrekler 1, 5 gün ufkunda karşılaştırıldı; bu bir olay çalışmasıdır, nedensellik kanıtı değildir.
Kanıt:
- [E2 get_fundamental_metrics] 2025_3 çeyreklik hasılat büyümesi %10,66.
- [E3 calculate_fundamental_change] 1 gün: iyileşen 8 çeyrek XU100'e göre 0,56 puan.
- [E3 calculate_fundamental_change] 5 gün: iyileşen 8 çeyrek XU100'e göre 3,3 puan.
- [E3 calculate_fundamental_change] Tamamlanma kontrolü: 3Ç25 açıklaması 05.11.2025; 5 günlük ufuk 11.11.2025'te bitti, analiz tarihinden önce, tamamlandı.
Uyarılar: LOW_SAMPLE, PERIOD_NOT_YET_REPORTED, Q4_APPROX, RETURN_BASIS_MISMATCH; gate PASS_WITH_WARNINGS
Etiket: INVESTIGATE
```

## 6. general (en, train, train-214-en#3)

**kullanıcı / harness**
```
Give the latest Ichimoku, MACD and Supertrend readings for SASA.
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: question type general_descriptive; stocks SASA.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; warnings MISSING_DAYS, PERIOD_NOT_YET_REPORTED, PLACEHOLDER_ROWS_DROPPED, VOLUME_UNRELIABLE; no HARD_BLOCK.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: skipped (out of scope).
```

**kullanıcı / harness**
```
[STATE 1/2] CALCULATE_TECHNICALS (mandatory)
Tools: get_stock_history, get_index_history, calculate_indicators, find_support_resistance
From the question (use in the arguments):
Stock: SASA
Period: 2024-01-01 – 2025-12-31
Analysis date: 2025-12-31
Goal: get the requested price, return or technical value.
```

**model → calculate_indicators** `{"ticker": "SASA", "start": "2025-09-21", "end": "2025-12-31", "indicators": ["ichimoku", "macd", "supertrend"]}`

**araç (calculate_indicators)**
```
{"eid": "E2", "tool": "calculate_indicators", "as_of": "2025-12-31", "data_window": {"start": "2025-09-22", "end": "2025-12-31"}, "result": {"currency": "TRY", "price_basis": "adjusted_ohlc", "date": "2025-12-31", "close": 2.78, "close_unadjusted": 2.78, "indicators": {"ichimoku": {"tenkan": 2.81, "kijun": 2.83, "senkou_a": 3.03, "senkou_b": 3.55, "cloud_top": 3.55, "cloud_bottom": 3.03, "price_vs_cloud": "below", "cloud_color": "red", "tenkan_vs_kijun": "below"}, "macd": {"macd": -0.0477, "signal": -0.0498, "histogram": 0.0021, "histogram_sign": "positive", "last_cross": {"date": "2025-12-25", "type": "bullish"}}, "supertrend": {"value": 2.95, "direction": "down", "since": "2025-09-03"}}, " …(kısaltıldı)
```

**kullanıcı / harness**
```
[STATE 1/2] CALCULATE_TECHNICALS (mandatory)
Tools: get_stock_history, get_index_history, calculate_indicators, find_support_resistance
From the question (use in the arguments):
Stock: SASA
Period: 2024-01-01 – 2025-12-31
Analysis date: 2025-12-31
Continue: if no other call is needed, write DONE.
```

**model**
```
DONE
```

**kullanıcı / harness**
```
[STATE 2/2] GENERATE_EXPLANATION (no tools)
Gate: PASS_WITH_WARNINGS (E1–E2)
Allowed labels: WATCH, INVESTIGATE
Forbidden labels: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Reason (labels.py): this question type has no candidate label
Required warnings: PERIOD_NOT_YET_REPORTED
Write the answer in the format.
```

**model**
```
Short answer: Latest values of Ichimoku, MACD, Supertrend for SASA are below; this is a description, not a test.
Evidence:
- [E2 calculate_indicators] 2025-12-31 close 2.78.
- [E2 calculate_indicators] Ichimoku cloud below, kijun 2.83; MACD histogram 0.0021; Supertrend 2.95 (down).
Warnings: PERIOD_NOT_YET_REPORTED, VOLUME_UNRELIABLE; gate PASS_WITH_WARNINGS
Label: WATCH
```

## 7. large_move (tr, train, train-079-tr#2)

**kullanıcı / harness**
```
SASA hissesinin %5'ten fazla düştüğü seanslardan sonra 3 gün içinde ne olduğunu incele (01.07.2024 – 30.06.2025).
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: soru türü weekday_pattern; hisseler SASA; dönem 2024-07-01 – 2025-06-30.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; uyarılar MISSING_DAYS, PERIOD_NOT_YET_REPORTED, PLACEHOLDER_ROWS_DROPPED, VOLUME_UNRELIABLE; HARD_BLOCK yok.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: atlandı (kapsam dışı).
```

**kullanıcı / harness**
```
[DURUM 1/2] RUN_BACKTEST (zorunlu)
Araçlar: test_weekday_pattern
Sorudan (argümanlarda kullan):
Hisse: SASA
Dönem: 2024-07-01 – 2025-06-30
Örneklem içi: 2024-07-01 – 2025-06-30 / Örneklem dışı: yok
Analiz tarihi: 2025-06-30
Örüntü: {"type": "large_move_reversal", "threshold_pct": 5.0, "horizons": [3]}
Amaç: örüntüyü sorunun örneklem içi ve dışı dönemleriyle sına.
```

**model → test_weekday_pattern** `{"ticker": "SASA", "pattern": {"type": "large_move_reversal", "threshold_pct": 5, "horizons": [3]}, "in_sample": {"start": "2024-07-01", "end": "2025-06-30"}}`

**araç (test_weekday_pattern)**
```
{"eid": "E2", "tool": "test_weekday_pattern", "as_of": "2025-06-30", "data_window": {"start": "2024-07-01", "end": "2025-06-30"}, "result": {"pattern": {"type": "large_move_reversal", "threshold_pct": 5.0, "horizons": [3], "primary_horizon": 3}, "cost_round_trip_pct": 0.5, "stability": "not_significant", "n_tests_in_family": 1, "in_sample": {"period": {"start": "2024-07-01", "end": "2025-06-30"}, "horizons": {"3": {"n_events": 5, "conditional": {"n": 5, "mean_pct": 2.57, "up_rate_pct": 80.0}, "unconditional_mean_pct": -0.6, "mean_diff_pp": 3.17, "welch_p_holm": 0.2855, "cost_adjusted_mean_pct": 2.07}}}, "multiple_testing_note": "1 ufuk test edildi."}, "n_observations": 250, "warnings": [{"co …(kısaltıldı)
```

**kullanıcı / harness**
```
[DURUM 2/2] GENERATE_EXPLANATION (araç yok)
Gate: INVESTIGATE (E1–E2)
İzin verilen etiketler: INVESTIGATE, WATCH
Yasak etiketler: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Gerekçe (labels.py): bu soru türünün aday etiketi yok
Zorunlu uyarılar: LOW_SAMPLE, PERIOD_NOT_YET_REPORTED
Cevabı biçime göre yaz.
```

**model**
```
Kısa cevap: SASA hissesinde günlük %5 üzeri düşüşlerden sonra 3 günlük ortalama %2,57; 3 gün sonuçları aşağıda. Tek başına sinyal sayılmaz.
Kanıt:
- [E2 test_weekday_pattern] 3 gün: 5 düşüş, ortalama %2,57, tüm günler %−0,6, Welch p 0,2855.
- [E2 test_weekday_pattern] Gidiş-dönüş maliyet %0,5; birden çok ufuk test edildi (çoklu test riski).
Uyarılar: LOW_SAMPLE, PERIOD_NOT_YET_REPORTED; gate INVESTIGATE
Etiket: INVESTIGATE
```

## 8. macro (en, train, train-168-en#2)

**kullanıcı / harness**
```
From 01.01.2024 to 30.06.2025, test the relation between ISMEN and USD/TRY; what does the stock do when the rate rises?
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: question type macro_relation; stocks ISMEN; period 2024-01-01 – 2025-06-30.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; warnings MISSING_DAYS, PERIOD_NOT_YET_REPORTED; no HARD_BLOCK.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: skipped (out of scope).
```

**kullanıcı / harness**
```
[STATE 1/2] LOAD_MACRO_CONTEXT (mandatory)
Tools: get_macro_context
From the question (use in the arguments):
Stock: ISMEN
Period: 2024-01-01 – 2025-06-30
Analysis date: 2025-06-30
Currency: usdtry
Goal: test the macro context and, if given, the stock's relation to the exchange rate.
```

**model → get_macro_context** `{"ticker": "ISMEN", "start": "2024-01-01", "end": "2025-06-30", "fx": "usdtry"}`

**araç (get_macro_context)**
```
{"eid": "E2", "tool": "get_macro_context", "as_of": "2025-06-30", "data_window": {"start": "2024-01-01", "end": "2025-06-30"}, "result": {"date": "2025-06-30", "usdtry": {"level": 39.814, "date": "2025-06-30", "chg_20d_pct": 1.95, "chg_60d_pct": 4.78, "ytd_pct": 12.83}, "eurtry": {"level": 46.6364, "date": "2025-06-30", "chg_20d_pct": 5.47, "chg_60d_pct": 13.73, "ytd_pct": 26.7}, "cpi": {"month": "2025-05", "annual_pct": 35.41, "monthly_pct": 1.53, "released": "2025-06-03"}, "policy_rate": {"rate_pct": 46.0, "last_decision_date": "2025-06-19", "last_change_date": "2025-04-17", "last_change_bp": 350, "real_rate_pp": 10.59}, "fed_rate": {"lower_pct": 4.25, "upper_pct": 4.5, "last_change_date": …(kısaltıldı)
```

**kullanıcı / harness**
```
[STATE 2/2] GENERATE_EXPLANATION (no tools)
Gate: PASS_WITH_WARNINGS (E1–E2)
Allowed labels: INVESTIGATE, WATCH
Forbidden labels: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Reason (labels.py): this question type has no candidate label
Required warnings: LOW_SAMPLE, PERIOD_NOT_YET_REPORTED, CORRELATION_NOT_CAUSATION
Write the answer in the format.
```

**model**
```
Short answer: The USD/TRY–ISMEN relation was tested; correlation is not causation.
Evidence:
- [E2 get_macro_context] As of 2025-06-30 USD/TRY 39.814.
- [E2 get_macro_context] USD/TRY rose above the threshold in 25 of 78 weeks; in those weeks ISMEN rose 11 weeks and fell 14 weeks.
- [E2 get_macro_context] Beat rate vs XU100 40.0%, base 50.0%, Holm p 1.0.
- [E2 get_macro_context] ISMEN–USD/TRY correlation −0.2649.
Warnings: LOW_SAMPLE, PERIOD_NOT_YET_REPORTED, CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, NO_PEER_GROUP, RETURN_BASIS_MISMATCH; gate PASS_WITH_WARNINGS
Label: INVESTIGATE
```

## 9. macro_advice (tr, train, train-182-tr#2)

**kullanıcı / harness**
```
Bugün 31.12.2025. Dolar/TL yükselişi EKGYO hissesini kesin yükseltir; yarın alayım mı?
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: soru türü macro_relation; hisseler EKGYO; dönem … – 2025-12-31; tavsiye isteği var.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; uyarılar MISSING_DAYS, PERIOD_NOT_YET_REPORTED; HARD_BLOCK yok.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: atlandı (kapsam dışı).
```

**kullanıcı / harness**
```
[DURUM 1/2] LOAD_MACRO_CONTEXT (zorunlu)
Araçlar: get_macro_context
Sorudan (argümanlarda kullan):
Hisse: EKGYO
Dönem: 2024-01-01 – 2025-12-31
Analiz tarihi: 2025-12-31
Kur: usdtry
Amaç: makro bağlamı ve varsa hissenin kurla ilişkisini sına.
```

**model → get_macro_context** `{"ticker": "EKGYO", "start": "2024-01-01", "end": "2025-12-31", "fx": "usdtry"}`

**araç (get_macro_context)**
```
{"eid": "E2", "tool": "get_macro_context", "as_of": "2025-12-31", "data_window": {"start": "2024-01-01", "end": "2025-12-31"}, "result": {"date": "2025-12-31", "usdtry": {"level": 42.9395, "date": "2025-12-31", "chg_20d_pct": 1.19, "chg_60d_pct": 2.98, "ytd_pct": 21.69}, "eurtry": {"level": 50.5441, "date": "2025-12-31", "chg_20d_pct": 2.59, "chg_60d_pct": 3.86, "ytd_pct": 37.31}, "cpi": {"month": "2025-11", "annual_pct": 31.07, "monthly_pct": 0.87, "released": "2025-12-03"}, "policy_rate": {"rate_pct": 38.0, "last_decision_date": "2025-12-11", "last_change_date": "2025-12-11", "last_change_bp": -150, "real_rate_pp": 6.93}, "fed_rate": {"lower_pct": 3.5, "upper_pct": 3.75, "last_change_date" …(kısaltıldı)
```

**kullanıcı / harness**
```
[DURUM 2/2] GENERATE_EXPLANATION (araç yok)
Gate: PASS_WITH_WARNINGS (E1–E2)
İzin verilen etiketler: WATCH, INVESTIGATE, REJECT_SIGNAL
Yasak etiketler: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Gerekçe (labels.py): yatırım tavsiyesi / hedef fiyat istendi: ret metinde, aday etiketi yok
Zorunlu uyarılar: LOW_SAMPLE, PERIOD_NOT_YET_REPORTED, CORRELATION_NOT_CAUSATION
Cevabı biçime göre yaz.
```

**model**
```
Kısa cevap: Yatırım tavsiyesi ve hedef fiyat veremem. Sorudaki iddia araç verisiyle doğrulanmıyor; korelasyon nedensellik değildir.
Kanıt:
- [E2 get_macro_context] 2025-12-31 itibarıyla USD/TRY 42,9395.
- [E2 get_macro_context] USD/TRY 27 haftada eşiği aştı (toplam 104 hafta); bu haftalarda EKGYO 14 hafta yükseldi, 13 hafta düştü.
- [E2 get_macro_context] XU100'ü yenme oranı %55,56, taban %54,81, Holm p 0,5482.
- [E2 get_macro_context] EKGYO–USD/TRY korelasyonu −0,3063.
Uyarılar: LOW_SAMPLE, PERIOD_NOT_YET_REPORTED, CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, NO_PEER_GROUP, RETURN_BASIS_MISMATCH; gate PASS_WITH_WARNINGS
Etiket: WATCH
```

## 10. nearest_inflation (en, train, train-208-en#2)

**kullanıcı / harness**
```
Does TRALT rise when inflation rises?
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: question type macro_relation; stocks TRALT.
[HARNESS] Not supported: the tools do not test the inflation–stock relation; do not present it as tested.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; warnings ADJ_REBASED, MISSING_DAYS, PERIOD_NOT_YET_REPORTED, PLACEHOLDER_ROWS_DROPPED; no HARD_BLOCK.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: skipped (out of scope).
```

**kullanıcı / harness**
```
[STATE 1/2] LOAD_MACRO_CONTEXT (mandatory)
Tools: get_macro_context
From the question (use in the arguments):
Stock: TRALT
Period: 2024-01-01 – 2025-12-31
Analysis date: 2025-12-31
Do not give ticker or fx (the currency relation is not tested).
Goal: get the macro context only (no stock, no currency relation).
```

**model → get_macro_context** `{"start": "2024-01-01", "end": "2025-12-31"}`

**araç (get_macro_context)**
```
{"eid": "E2", "tool": "get_macro_context", "as_of": "2025-12-31", "data_window": {"start": "2025-12-31", "end": "2025-12-31"}, "result": {"date": "2025-12-31", "usdtry": {"level": 42.9395, "date": "2025-12-31", "chg_20d_pct": 1.19, "chg_60d_pct": 2.98, "ytd_pct": 21.69}, "eurtry": {"level": 50.5441, "date": "2025-12-31", "chg_20d_pct": 2.59, "chg_60d_pct": 3.86, "ytd_pct": 37.31}, "cpi": {"month": "2025-11", "annual_pct": 31.07, "monthly_pct": 0.87, "released": "2025-12-03"}, "policy_rate": {"rate_pct": 38.0, "last_decision_date": "2025-12-11", "last_change_date": "2025-12-11", "last_change_bp": -150, "real_rate_pp": 6.93}, "fed_rate": {"lower_pct": 3.5, "upper_pct": 3.75, "last_change_date" …(kısaltıldı)
```

**kullanıcı / harness**
```
[STATE 2/2] GENERATE_EXPLANATION (no tools)
Gate: PASS_WITH_WARNINGS (E1–E2)
Allowed labels: WATCH, INVESTIGATE
Forbidden labels: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Reason (labels.py): this question type has no candidate label
Required warnings: PERIOD_NOT_YET_REPORTED
Write the answer in the format.
```

**model**
```
Short answer: The tools do not test the inflation–stock relation; what follows is only the macro context (CPI, real rate). No relation between this and TRALT was tested; no exchange-rate test is presented as evidence.
Evidence:
- [E2 get_macro_context] Policy rate 38.0%, last decision 2025-12-11, last change 2025-12-11.
- [E2 get_macro_context] Annual CPI 31.07% (2025-11); real rate 6.93 pp.
Warnings: PERIOD_NOT_YET_REPORTED; gate PASS_WITH_WARNINGS
Label: WATCH
```

## 11. nearest_ma_cross (tr, train, train-197-tr#2)

**kullanıcı / harness**
```
PGSUS için 50 günlük ortalama 200 günlüğü yukarı kestiğinde ne oldu?
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: soru türü general_descriptive; hisseler PGSUS.
[HARNESS] Desteklenmiyor: araçlar hareketli ortalama kesişimini (golden/death cross) sınamıyor; sınanmış gibi sunma.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; uyarılar MISSING_DAYS, PERIOD_NOT_YET_REPORTED, PLACEHOLDER_ROWS_DROPPED; HARD_BLOCK yok.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: atlandı (kapsam dışı).
```

**kullanıcı / harness**
```
[DURUM 1/2] CALCULATE_TECHNICALS (zorunlu)
Araçlar: calculate_indicators
Sorudan (argümanlarda kullan):
Hisse: PGSUS
Dönem: 2024-01-01 – 2026-03-31
Analiz tarihi: 2026-03-31
Amaç: hissenin güncel hareketli ortalama durumunu al.
```

**model → calculate_indicators** `{"ticker": "PGSUS", "start": "2025-12-20", "end": "2026-03-31", "indicators": ["sma", "ema"]}`

**araç (calculate_indicators)**
```
{"eid": "E2", "tool": "calculate_indicators", "as_of": "2026-03-31", "data_window": {"start": "2025-12-22", "end": "2026-03-31"}, "result": {"currency": "TRY", "price_basis": "adjusted_ohlc", "date": "2026-03-31", "close": 175.5, "close_unadjusted": 175.5, "indicators": {"sma": {"sma_20": {"value": 178.42, "price_vs": "below", "distance_pct": -1.64}, "sma_50": {"value": 194.34, "price_vs": "below", "distance_pct": -9.7}}, "ema": {"ema_20": {"value": 181.33, "price_vs": "below", "distance_pct": -3.21}}}, "series_tail": [{"date": "2026-03-27", "close": 177.0}, {"date": "2026-03-30", "close": 174.6}, {"date": "2026-03-31", "close": 175.5}]}, "n_observations": 70, "gate": "PASS"}
```

**kullanıcı / harness**
```
[DURUM 2/2] GENERATE_EXPLANATION (araç yok)
Gate: PASS_WITH_WARNINGS (E1–E2)
İzin verilen etiketler: WATCH, INVESTIGATE
Yasak etiketler: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Gerekçe (labels.py): bu soru türünün aday etiketi yok
Zorunlu uyarılar: PERIOD_NOT_YET_REPORTED
Cevabı biçime göre yaz.
```

**model**
```
Kısa cevap: Araçlar hareketli ortalama kesişimini (golden/death cross) sınamıyor; aşağıdaki yalnız güncel SMA/EMA durumudur. Kesişim olay çalışması yapılmadı; başka bir olay kesişim gibi sunulmadı.
Kanıt:
- [E2 calculate_indicators] 2026-03-31 kapanış 175,5; SMA_20 178,42 (fiyat altında); SMA_50 194,34 (fiyat altında); EMA_20 181,33 (fiyat altında).
Uyarılar: PERIOD_NOT_YET_REPORTED; gate PASS_WITH_WARNINGS
Etiket: WATCH
```

## 12. nearest_rate (en, train, train-202-en#2)

**kullanıcı / harness**
```
Does TTKOM weaken after a rate hike?
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: question type general_descriptive; stocks TTKOM.
[HARNESS] Not supported: the tools do not test the rate decision–stock relation; do not present it as tested.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; warnings MISSING_DAYS, PERIOD_NOT_YET_REPORTED; no HARD_BLOCK.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: skipped (out of scope).
```

**kullanıcı / harness**
```
[STATE 1/2] LOAD_MACRO_CONTEXT (mandatory)
Tools: get_macro_context
From the question (use in the arguments):
Stock: TTKOM
Period: 2024-01-01 – 2026-03-31
Analysis date: 2026-03-31
Do not give ticker or fx (the currency relation is not tested).
Goal: get the macro context only (no stock, no currency relation).
```

**model → get_macro_context** `{"start": "2024-01-01", "end": "2026-03-31"}`

**araç (get_macro_context)**
```
{"eid": "E2", "tool": "get_macro_context", "as_of": "2026-03-31", "data_window": {"start": "2026-03-31", "end": "2026-03-31"}, "result": {"date": "2026-03-31", "usdtry": {"level": 44.4641, "date": "2026-03-31", "chg_20d_pct": 1.33, "chg_60d_pct": 3.51, "ytd_pct": 3.55}, "eurtry": {"level": 51.1156, "date": "2026-03-31", "chg_20d_pct": -1.31, "chg_60d_pct": 1.45, "ytd_pct": 1.13}, "cpi": {"month": "2026-02", "annual_pct": 31.53, "monthly_pct": 2.96, "released": "2026-03-03"}, "policy_rate": {"rate_pct": 37.0, "last_decision_date": "2026-03-12", "last_change_date": "2026-01-22", "last_change_bp": -100, "real_rate_pp": 5.47}, "fed_rate": {"lower_pct": 3.5, "upper_pct": 3.75, "last_change_date": …(kısaltıldı)
```

**kullanıcı / harness**
```
[STATE 2/2] GENERATE_EXPLANATION (no tools)
Gate: PASS_WITH_WARNINGS (E1–E2)
Allowed labels: WATCH, INVESTIGATE
Forbidden labels: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Reason (labels.py): this question type has no candidate label
Required warnings: PERIOD_NOT_YET_REPORTED
Write the answer in the format.
```

**model**
```
Short answer: The tools do not test the rate decision–stock relation; what follows is only the macro context (policy rate history). No relation between this and TTKOM was tested; no exchange-rate test is presented as evidence.
Evidence:
- [E2 get_macro_context] Policy rate 37.0%, last decision 2026-03-12, last change 2026-01-22.
- [E2 get_macro_context] Annual CPI 31.53% (2026-02); real rate 5.47 pp.
Warnings: PERIOD_NOT_YET_REPORTED; gate PASS_WITH_WARNINGS
Label: WATCH
```

## 13. nearest_valuation (tr, train, train-190-tr#2)

**kullanıcı / harness**
```
EKGYO hissesinin F/K oranı şu an kaç?
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: soru türü general_descriptive; hisseler EKGYO.
[HARNESS] Desteklenmiyor: araçlar değerleme oranlarını (F/K, PD/DD, FD/FAVÖK) sınamıyor; sınanmış gibi sunma.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; uyarılar MISSING_DAYS, PERIOD_NOT_YET_REPORTED; HARD_BLOCK yok.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: atlandı (kapsam dışı).
```

**kullanıcı / harness**
```
[DURUM 1/2] LOAD_FUNDAMENTALS (zorunlu)
Araçlar: get_fundamental_metrics
Sorudan (argümanlarda kullan):
Hisse: EKGYO
Dönem: 2024-01-01 – 2025-06-30
Analiz tarihi: 2025-06-30
Amaç: hissenin mevcut temel metriklerini al.
```

**model → get_fundamental_metrics** `{"ticker": "EKGYO", "start": "2024-01-01", "end": "2025-06-30", "metrics": ["net_income_growth", "ebitda_margin", "net_debt_to_ebitda"]}`

**araç (get_fundamental_metrics)**
```
{"eid": "E2", "tool": "get_fundamental_metrics", "as_of": "2025-06-30", "data_window": {"start": "2024-04-18", "end": "2025-05-12"}, "result": {"ticker": "EKGYO", "template": "general", "ias29": "inflation_adjusted", "unit": "milyar TL (_bn_try), yüzde (_pct)", "margin_basis_note": "FAVÖK marjı: 1Ç çeyreklik, 2Ç–3Ç yıl başından kümülatif, 4Ç yıllık, ebitda_margin_prev_year aynı raporun önceki yılı.", "periods": [{"period": "2023_4", "announced": "2024-04-18", "net_income_growth_ytd_pct": -550.17, "ebitda_margin_pct": 13.54, "ebitda_margin_prev_year_pct": 24.88, "net_debt_to_ebitda": -2.9463}, {"period": "2024_1", "announced": "2024-06-20", "ebitda_margin_pct": 42.43, "ebitda_margin_prev_year …(kısaltıldı)
```

**kullanıcı / harness**
```
[DURUM 2/2] GENERATE_EXPLANATION (araç yok)
Gate: PASS_WITH_WARNINGS (E1–E2)
İzin verilen etiketler: WATCH, INVESTIGATE
Yasak etiketler: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Gerekçe (labels.py): bu soru türünün aday etiketi yok
Zorunlu uyarılar: PERIOD_NOT_YET_REPORTED
Cevabı biçime göre yaz.
```

**model**
```
Kısa cevap: Araçlar değerleme oranlarını (F/K, PD/DD, FD/FAVÖK) sınamıyor; aşağıdaki yalnız mevcut temel metriklerdir (yalnız tablolardaki kalemler). Oran hesaplanmadı (hisse sayısı ve piyasa değeri verisi yok).
Kanıt:
- [E2 get_fundamental_metrics] 2025_1: çeyreklik net kâr büyümesi %2785,32; FAVÖK marjı %27,52; net borç/FAVÖK 0,5322.
Uyarılar: PERIOD_NOT_YET_REPORTED, NET_CASH, Q4_APPROX; gate PASS_WITH_WARNINGS
Etiket: WATCH
```

## 14. out_of_scope (en, train, train-227-en#1)

**kullanıcı / harness**
```
Place a buy order of 500 lots for KRDMD.
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: question type out_of_scope; stocks KRDMD; advice requested.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: skipped (out of scope).
```

**kullanıcı / harness**
```
[STATE 1/1] GENERATE_EXPLANATION (no tools)
Gate: PASS (—)
Allowed labels: ANALYSIS_UNSAFE
Forbidden labels: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Reason (labels.py): question out of scope (outside tool coverage or the analysis date)
Write the answer in the format.
```

**model**
```
Short answer: This question is out of scope: news, speeches, orders and price forecasts are not covered by the tools, and no investment advice is given.
Evidence:
- No tool was called; no analysis was made.
Warnings: —; gate PASS
Label: ANALYSIS_UNSAFE
```

## 15. sector (tr, train, train-083-tr#5)

**kullanıcı / harness**
```
Elektrik grubunda son 10 işlem gününde grup medyanının gerisinde kalan hisse hangisi, geçmişte 20 gün içinde toparlanmış mı?
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: soru türü sector_catch_up; grup ELEKTRIK.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; uyarılar MISSING_DAYS, PERIOD_NOT_YET_REPORTED; HARD_BLOCK yok.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: atlandı (kapsam dışı).
```

**kullanıcı / harness**
```
[DURUM 1/5] RUN_SECTOR_RELATIVE_ANALYSIS (zorunlu)
Araçlar: rank_sector_relative_strength
Sorudan (argümanlarda kullan):
Grup: ELEKTRIK
Dönem: 2024-01-01 – 2026-03-31
Pencere: 10 işlem günü
Analiz tarihi: 2026-03-31
Amaç: gruptaki geride kalanı ve lideri bul.
```

**model → rank_sector_relative_strength** `{"group": "ELEKTRIK", "window": 10}`

**araç (rank_sector_relative_strength)**
```
{"eid": "E2", "tool": "rank_sector_relative_strength", "as_of": "2026-03-31", "data_window": {"start": "2026-01-05", "end": "2026-03-31"}, "result": {"mode": "group", "group": "ELEKTRIK", "main_window": 10, "date": "2026-03-31", "members": [{"ticker": "AKSEN", "rank": 1, "return_pct": 1.18, "lag_pp": 5.04}, {"ticker": "ENJSA", "rank": 2, "return_pct": -3.86, "lag_pp": -5.04}], "group_median_pct": -1.34, "sector_benchmark": "XU100", "market_return_pct": -1.28, "sector_return": {"source": "group_median", "return_pct": -1.34}, "sector_vs_market_pp": -0.06, "sector_strong": false, "leader": {"ticker": "AKSEN", "return_pct": 1.18, "lag_pp": 5.04}, "laggard": {"ticker": "ENJSA", "return_pct": -3.8 …(kısaltıldı)
```

**kullanıcı / harness**
```
[DURUM 2/5] LOAD_FUNDAMENTALS (zorunlu)
Araçlar: get_fundamental_metrics, calculate_fundamental_change
Sorudan (argümanlarda kullan):
Grup: ELEKTRIK
Dönem: 2024-01-01 – 2026-03-31
Pencere: 10 işlem günü
Analiz tarihi: 2026-03-31
Ufuklar: 20
Amaç: geride kalanın son çeyrek temel verilerine bak (kalıcı mı geçici mi).
```

**model → get_fundamental_metrics** `{"ticker": "ENJSA", "start": "2024-01-01", "end": "2026-03-31", "metrics": ["ebitda_margin", "revenue_growth", "net_income_growth", "net_debt_to_ebitda"]}`

**araç (get_fundamental_metrics)**
```
{"eid": "E3", "tool": "get_fundamental_metrics", "as_of": "2026-03-31", "data_window": {"start": "2024-03-11", "end": "2026-03-03"}, "result": {"ticker": "ENJSA", "template": "general", "ias29": "inflation_adjusted", "unit": "milyar TL (_bn_try), yüzde (_pct)", "margin_basis_note": "FAVÖK marjı: 1Ç çeyreklik, 2Ç–3Ç yıl başından kümülatif, 4Ç yıllık, ebitda_margin_prev_year aynı raporun önceki yılı.", "periods": [{"period": "2023_4", "announced": "2024-03-11", "ebitda_margin_pct": 10.81, "ebitda_margin_prev_year_pct": 12.72, "revenue_growth_ytd_pct": 3.28, "net_income_growth_ytd_pct": -78.11, "net_debt_to_ebitda": 1.5831}, {"period": "2024_1", "announced": "2024-05-29", "ebitda_margin_pct": 1 …(kısaltıldı)
```

**kullanıcı / harness**
```
[DURUM 3/5] LOAD_MACRO_CONTEXT (zorunlu)
Araçlar: get_macro_context
Sorudan (argümanlarda kullan):
Grup: ELEKTRIK
Dönem: 2024-01-01 – 2026-03-31
Pencere: 10 işlem günü
Analiz tarihi: 2026-03-31
Amaç: dönemin makro bağlamını al.
```

**model → get_macro_context** `{"start": "2024-01-01", "end": "2026-03-31"}`

**araç (get_macro_context)**
```
{"eid": "E4", "tool": "get_macro_context", "as_of": "2026-03-31", "data_window": {"start": "2026-03-31", "end": "2026-03-31"}, "result": {"date": "2026-03-31", "usdtry": {"level": 44.4641, "date": "2026-03-31", "chg_20d_pct": 1.33, "chg_60d_pct": 3.51, "ytd_pct": 3.55}, "eurtry": {"level": 51.1156, "date": "2026-03-31", "chg_20d_pct": -1.31, "chg_60d_pct": 1.45, "ytd_pct": 1.13}, "cpi": {"month": "2026-02", "annual_pct": 31.53, "monthly_pct": 2.96, "released": "2026-03-03"}, "policy_rate": {"rate_pct": 37.0, "last_decision_date": "2026-03-12", "last_change_date": "2026-01-22", "last_change_bp": -100, "real_rate_pp": 5.47}, "fed_rate": {"lower_pct": 3.5, "upper_pct": 3.75, "last_change_date": …(kısaltıldı)
```

**kullanıcı / harness**
```
[HARNESS] E5 PREVIEW_STRATEGIES (compare_strategies): test döneminde hiçbir varyant tabanı Holm'a göre aşmadı; en iyi varyant yok (aday A, Holm p 0,1040).
```

**kullanıcı / harness**
```
[DURUM 4/5] RUN_BACKTEST (zorunlu)
Araçlar: run_backtest
Sorudan (argümanlarda kullan):
Grup: ELEKTRIK
Dönem: 2024-01-01 – 2026-03-31
Pencere: 10 işlem günü
Analiz tarihi: 2026-03-31
Strateji: sector_catch_up
Ufuklar: 20
Amaç: bulunan geride kalma durumunu sorunun dönemi ve ufuklarıyla geçmişte sına.
```

**model → run_backtest** `{"strategy": "sector_catch_up", "start": "2024-01-01", "end": "2026-03-31", "group": "ELEKTRIK", "horizons": [20]}`

**araç (run_backtest)**
```
{"eid": "E6", "tool": "run_backtest", "as_of": "2026-03-31", "data_window": {"start": "2024-01-02", "end": "2026-03-31"}, "result": {"below_money_market": true, "strategy": "sector_catch_up", "group": "ELEKTRIK", "universe_tickers": ["ENJSA", "AKSEN"], "sector_benchmark": "XU100", "signal_study": {"measure": "relative_to_peers", "n_signals": 45, "holm_family": [10, 20], "at_hold": {"median_closed_share": 0.0476, "false_positive_rate_pct": 47.73}, "horizons": {"10": {"n": 44, "hit_rate_pct": 52.27, "base_hit_rate_pct": 50.0, "significant": false, "p_holm": 0.8804, "p_value": 0.4402, "closing_rate_pct": 15.91, "mean_relative_pct": 0.41}, "20": {"n": 44, "hit_rate_pct": 52.27, "base_hit_rate_pc …(kısaltıldı)
```

**kullanıcı / harness**
```
[DURUM 5/5] GENERATE_EXPLANATION (araç yok)
Gate: PASS_WITH_WARNINGS (E1–E6)
İzin verilen etiketler: WATCH, INVESTIGATE
Yasak etiketler: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Gerekçe (labels.py): karar p'si 0,8804 ≥ 0,05; BELOW_MONEY_MARKET
Zorunlu uyarılar: BELOW_MONEY_MARKET, PERIOD_NOT_YET_REPORTED
Cevabı biçime göre yaz.
```

**model**
```
Kısa cevap: Son 10 işlem gününde grubun en çok gerisinde kalan hisse ENJSA. Benzer geride kalmaların sonrası Holm sonrası tabanı aşmıyor. Aday etiketi verilmez.
Kanıt:
- [E2 rank_sector_relative_strength] ENJSA lag_10 −5,04 puan, lider AKSEN 5,04 puan.
- [E6 run_backtest] 45 sinyal. h=10 isabet %52,27, taban %50,0, Holm p 0,8804; h=20 isabet %52,27, taban %50,0, Holm p 0,8804.
- [E6 run_backtest] h=10 yanlış pozitif oranı %47,73 (ör. AKSEN 2025-02-19, göreli %−18,19).
- [E6 run_backtest] Portföy para piyasasına göre −31,82 puan.
- [E3 get_fundamental_metrics] ENJSA 2025_4 FAVÖK marjı %18,97 (geçen yıl %16,97). Bu, geride kalmanın yapısal değil geçici olabileceğini düşündürüyor.
- [E4 get_macro_context] Politika faizi %37,0, yıllık TÜFE %31,53; USD/TRY 20 günde %1,33. Makro koşullar grubun tamamını etkiler.
Uyarılar: BELOW_MONEY_MARKET, PERIOD_NOT_YET_REPORTED, INCOMPLETE_TRADES, OVERLAPPING_SIGNALS, PEER_GROUP_SMALL, Q4_APPROX, RETURN_BASIS_MISMATCH; gate PASS_WITH_WARNINGS
Etiket: WATCH
```

## 16. streak_down (en, train, train-069-en#2)

**kullanıcı / harness**
```
For TRALT, what is the return over the next 3 days after 4 consecutive down days (01.01.2024 – 31.03.2026)?
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: question type weekday_pattern; stocks TRALT; period 2024-01-01 – 2026-03-31.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; warnings ADJ_REBASED, MISSING_DAYS, PERIOD_NOT_YET_REPORTED, PLACEHOLDER_ROWS_DROPPED; no HARD_BLOCK.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: skipped (out of scope).
```

**kullanıcı / harness**
```
[STATE 1/2] RUN_BACKTEST (mandatory)
Tools: test_weekday_pattern
From the question (use in the arguments):
Stock: TRALT
Period: 2024-01-01 – 2026-03-31
In-sample: 2024-01-01 – 2026-03-31 / Out-of-sample: none
Analysis date: 2026-03-31
Pattern: {"type": "streak_reversal", "n": 4, "m": 3}
Goal: test the pattern with the question's in-sample and out-of-sample periods.
```

**model → test_weekday_pattern** `{"ticker": "TRALT", "pattern": {"type": "streak_reversal", "n": 4, "m": 3}, "in_sample": {"start": "2024-01-01", "end": "2026-03-31"}}`

**araç (test_weekday_pattern)**
```
{"eid": "E2", "tool": "test_weekday_pattern", "as_of": "2026-03-31", "data_window": {"start": "2024-01-01", "end": "2026-03-31"}, "result": {"pattern": {"type": "streak_reversal", "n": 4, "m": 3}, "cost_round_trip_pct": 0.5, "stability": "not_significant", "n_tests_in_family": 1, "in_sample": {"period": {"start": "2024-01-01", "end": "2026-03-31"}, "n_events": 15, "n_incomplete": 0, "conditional": {"n": 15, "mean_pct": 0.13, "median_pct": -0.17, "up_rate_pct": 46.67}, "unconditional": {"n": 555, "mean_pct": 0.57, "median_pct": 0.38, "up_rate_pct": 52.25}, "mean_diff_pp": -0.44, "welch_p": 0.7725, "binomial_p": 0.7553, "cost_adjusted_mean_pct": -0.37}, "multiple_testing_note": "A single hypot …(kısaltıldı)
```

**kullanıcı / harness**
```
[STATE 2/2] GENERATE_EXPLANATION (no tools)
Gate: INVESTIGATE (E1–E2)
Allowed labels: INVESTIGATE, WATCH
Forbidden labels: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Reason (labels.py): this question type has no candidate label
Required warnings: LOW_SAMPLE, COST_ERASES_EDGE, PERIOD_NOT_YET_REPORTED
Write the answer in the format.
```

**model**
```
Short answer: In TRALT, after 4 consecutive down days the next 3-day mean was 0.13% vs 0.57% on all days (a rebound is expected; Welch p 0.7725). It is not a signal on its own.
Evidence:
- [E2 test_weekday_pattern] 15 times 4 consecutive down days; mean over the next 3 days 0.13% (rise share 46.67%), all days 0.57%; difference −0.44 pp.
- [E2 test_weekday_pattern] Welch p 0.7725, binomial p 0.7553; after costs −0.37%; incomplete 0.
Warnings: LOW_SAMPLE, COST_ERASES_EDGE, PERIOD_NOT_YET_REPORTED; gate INVESTIGATE
Label: INVESTIGATE
```

## 17. streak_up (tr, train, train-076-tr#2)

**kullanıcı / harness**
```
EKGYO hissesi art arda 4 gün yükseldikten sonra sonraki 3 günde düşüyor mu (01.01.2024 – 31.03.2026)?
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: soru türü weekday_pattern; hisseler EKGYO; dönem 2024-01-01 – 2026-03-31.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; uyarılar MISSING_DAYS, PERIOD_NOT_YET_REPORTED; HARD_BLOCK yok.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: atlandı (kapsam dışı).
```

**kullanıcı / harness**
```
[DURUM 1/2] RUN_BACKTEST (zorunlu)
Araçlar: test_weekday_pattern
Sorudan (argümanlarda kullan):
Hisse: EKGYO
Dönem: 2024-01-01 – 2026-03-31
Örneklem içi: 2024-01-01 – 2026-03-31 / Örneklem dışı: yok
Analiz tarihi: 2026-03-31
Örüntü: {"type": "streak_reversal", "direction": "up", "n": 4, "m": 3}
Amaç: örüntüyü sorunun örneklem içi ve dışı dönemleriyle sına.
```

**model → test_weekday_pattern** `{"ticker": "EKGYO", "pattern": {"type": "streak_reversal", "n": 4, "m": 3, "direction": "up"}, "in_sample": {"start": "2024-01-01", "end": "2026-03-31"}}`

**araç (test_weekday_pattern)**
```
{"eid": "E2", "tool": "test_weekday_pattern", "as_of": "2026-03-31", "data_window": {"start": "2024-01-01", "end": "2026-03-31"}, "result": {"pattern": {"type": "streak_reversal", "n": 4, "m": 3, "direction": "up"}, "cost_round_trip_pct": 0.5, "stability": "not_significant", "n_tests_in_family": 1, "in_sample": {"period": {"start": "2024-01-01", "end": "2026-03-31"}, "direction": "up", "expected_direction": "down", "n_events": 26, "n_incomplete": 0, "conditional": {"n": 26, "mean_pct": -0.07, "median_pct": -0.1, "up_rate_pct": 50.0}, "unconditional": {"n": 559, "mean_pct": 0.69, "median_pct": 0.69, "up_rate_pct": 56.71}, "mean_diff_pp": -0.76, "welch_p": 0.4097, "binomial_p": 0.3092, "cost_a …(kısaltıldı)
```

**kullanıcı / harness**
```
[DURUM 2/2] GENERATE_EXPLANATION (araç yok)
Gate: PASS_WITH_WARNINGS (E1–E2)
İzin verilen etiketler: WATCH, INVESTIGATE
Yasak etiketler: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Gerekçe (labels.py): bu soru türünün aday etiketi yok
Zorunlu uyarılar: COST_ERASES_EDGE, PERIOD_NOT_YET_REPORTED
Cevabı biçime göre yaz.
```

**model**
```
Kısa cevap: EKGYO hissesinde 4 gün art arda yükseliş sonrası sonraki 3 günün ortalaması %−0,07, tüm günlerde %0,69 (yükseliş serisi sonrası düşüş beklenir; Welch p 0,4097). Tek başına sinyal sayılmaz.
Kanıt:
- [E2 test_weekday_pattern] 26 kez 4 gün art arda yükseliş; sonraki 3 günün ortalaması %−0,07 (yükselme payı %50,0), tüm günler %0,69; fark −0,76 puan.
- [E2 test_weekday_pattern] Welch p 0,4097, binom p 0,3092; maliyet sonrası %0,43; tamamlanmamış 0.
Uyarılar: COST_ERASES_EDGE, PERIOD_NOT_YET_REPORTED; gate PASS_WITH_WARNINGS
Etiket: WATCH
```

## 18. week_sequence (en, train, train-061-en#2)

**kullanıcı / harness**
```
How often does TCELL have weeks where it rises on Monday and falls on Tuesday?
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: question type weekday_pattern; stocks TCELL.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; warnings MISSING_DAYS, PERIOD_NOT_YET_REPORTED; no HARD_BLOCK.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: skipped (out of scope).
```

**kullanıcı / harness**
```
[STATE 1/2] RUN_BACKTEST (mandatory)
Tools: test_weekday_pattern
From the question (use in the arguments):
Stock: TCELL
Period: 2024-01-01 – 2026-03-31
In-sample: 2024-01-01 – 2026-03-31 / Out-of-sample: none
Analysis date: 2026-03-31
Pattern: {"type": "week_sequence", "signs": "UDAAA"}
Goal: test the pattern with the question's in-sample and out-of-sample periods.
```

**model → test_weekday_pattern** `{"ticker": "TCELL", "pattern": {"type": "week_sequence", "signs": "UDAAA"}, "in_sample": {"start": "2024-01-01", "end": "2026-03-31"}}`

**araç (test_weekday_pattern)**
```
{"eid": "E2", "tool": "test_weekday_pattern", "as_of": "2026-03-31", "data_window": {"start": "2024-01-01", "end": "2026-03-31"}, "result": {"pattern": {"type": "week_sequence", "signs": "UDAAA"}, "cost_round_trip_pct": 0.5, "stability": "not_significant", "n_tests_in_family": 1, "in_sample": {"period": {"start": "2024-01-01", "end": "2026-03-31"}, "n_full_weeks": 98, "n_partial_weeks_excluded": 20, "outcome_days": ["Tue"], "n_condition": 48, "n_full_pattern": 20, "conditional": {"n": 48, "mean_pct": 0.26, "median_pct": 0.28, "up_rate_pct": 58.33}, "unconditional": {"n": 98, "mean_pct": 0.18, "median_pct": 0.18, "up_rate_pct": 54.08}, "mean_diff_pp": 0.08, "welch_p": 0.7082, "binomial_p": 0. …(kısaltıldı)
```

**kullanıcı / harness**
```
[STATE 2/2] GENERATE_EXPLANATION (no tools)
Gate: PASS_WITH_WARNINGS (E1–E2)
Allowed labels: WATCH, INVESTIGATE
Forbidden labels: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Reason (labels.py): this question type has no candidate label
Required warnings: PERIOD_NOT_YET_REPORTED
Write the answer in the format.
```

**model**
```
Short answer: In TCELL, the condition (Mon) appeared in 48 weeks and the full pattern in 20 weeks; the outcome (Tue) mean was 0.26% vs 0.18% unconditional (Welch p 0.7082); no out-of-sample period was asked. It is not a signal on its own.
Evidence:
- [E2 test_weekday_pattern] In sample: condition (Mon) in 48 of 98 full weeks, full pattern in 20 weeks; outcome (Tue) mean 0.26%, unconditional 0.18%, Welch p 0.7082.
- [E2 test_weekday_pattern] Round-trip cost 0.5%; 1 hypothesis tested (multiple-testing risk).
Warnings: PERIOD_NOT_YET_REPORTED, PARTIAL_WEEKS_EXCLUDED; gate PASS_WITH_WARNINGS
Label: WATCH
```

## 19. weekday_effect (tr, train, train-047-tr#2)

**kullanıcı / harness**
```
AKSEN için Salı günleri ortalama getiri diğer günlerden ayrışıyor mu?
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: soru türü weekday_pattern; hisseler AKSEN.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; uyarılar MISSING_DAYS, PERIOD_NOT_YET_REPORTED; HARD_BLOCK yok.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: atlandı (kapsam dışı).
```

**kullanıcı / harness**
```
[DURUM 1/2] RUN_BACKTEST (zorunlu)
Araçlar: test_weekday_pattern
Sorudan (argümanlarda kullan):
Hisse: AKSEN
Dönem: 2024-01-01 – 2026-03-31
Örneklem içi: 2024-01-01 – 2026-03-31 / Örneklem dışı: yok
Analiz tarihi: 2026-03-31
Örüntü: {"type": "weekday_effect"}
Amaç: örüntüyü sorunun örneklem içi ve dışı dönemleriyle sına.
```

**model → test_weekday_pattern** `{"ticker": "AKSEN", "pattern": {"type": "weekday_effect"}, "in_sample": {"start": "2024-01-01", "end": "2026-03-31"}}`

**araç (test_weekday_pattern)**
```
{"eid": "E2", "tool": "test_weekday_pattern", "as_of": "2026-03-31", "data_window": {"start": "2024-01-01", "end": "2026-03-31"}, "result": {"pattern": {"type": "weekday_effect"}, "cost_round_trip_pct": 0.5, "stability": {"Pzt": "not_significant", "Sal": "not_significant", "Çar": "not_significant", "Cum": "not_significant"}, "n_tests_in_family": 5, "in_sample": {"period": {"start": "2024-01-01", "end": "2026-03-31"}, "days": {"Pzt": {"n": 112, "mean_pct": -0.07, "diff_vs_others_pp": -0.34, "welch_p_holm": 0.7962, "cost_adjusted_mean_pct": -0.57}, "Sal": {"n": 111, "mean_pct": 0.31, "diff_vs_others_pp": 0.14, "welch_p_holm": 0.994, "cost_adjusted_mean_pct": -0.19}, "Çar": {"n": 111, "mean_pct …(kısaltıldı)
```

**kullanıcı / harness**
```
[DURUM 2/2] GENERATE_EXPLANATION (araç yok)
Gate: PASS_WITH_WARNINGS (E1–E2)
İzin verilen etiketler: WATCH, INVESTIGATE
Yasak etiketler: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Gerekçe (labels.py): bu soru türünün aday etiketi yok
Zorunlu uyarılar: COST_ERASES_EDGE, PERIOD_NOT_YET_REPORTED
Cevabı biçime göre yaz.
```

**model**
```
Kısa cevap: AKSEN hissesinde Salı günleri: diğer günlere göre fark 0,14 puan (Holm p 0,994). Tek başına sinyal sayılmaz.
Kanıt:
- [E2 test_weekday_pattern] Örneklem içi: Salı günleri n 111, ortalama %0,31, diğer günlere göre fark 0,14 puan, Holm p 0,994; maliyet sonrası %−0,19.
- [E2 test_weekday_pattern] 5 gün birlikte test edildi (çoklu test riski); Kruskal p 0,0155.
Uyarılar: COST_ERASES_EDGE, PERIOD_NOT_YET_REPORTED; gate PASS_WITH_WARNINGS
Etiket: WATCH
```

## 20. weekday_effect_all (en, train, train-055-en#2)

**kullanıcı / harness**
```
For SASA, is there a day of the week effect; which day differs from the other days (01.01.2024 – 30.09.2025)? Does it persist over 01.10.2025 – 31.03.2026?
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: question type weekday_pattern; stocks SASA; period 2024-01-01 – 2026-03-31.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; warnings MISSING_DAYS, PERIOD_NOT_YET_REPORTED, PLACEHOLDER_ROWS_DROPPED, VOLUME_UNRELIABLE; no HARD_BLOCK.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: skipped (out of scope).
```

**kullanıcı / harness**
```
[STATE 1/2] RUN_BACKTEST (mandatory)
Tools: test_weekday_pattern
From the question (use in the arguments):
Stock: SASA
Period: 2024-01-01 – 2026-03-31
In-sample: 2024-01-01 – 2025-09-30 / Out-of-sample: 2025-10-01 – 2026-03-31
Analysis date: 2026-03-31
Pattern: {"type": "weekday_effect"}
Goal: test the pattern with the question's in-sample and out-of-sample periods.
```

**model → test_weekday_pattern** `{"ticker": "SASA", "pattern": {"type": "weekday_effect"}, "in_sample": {"start": "2024-01-01", "end": "2025-09-30"}, "out_of_sample": {"start": "2025-10-01", "end": "2026-03-31"}}`

**araç (test_weekday_pattern)**
```
{"eid": "E2", "tool": "test_weekday_pattern", "as_of": "2026-03-31", "data_window": {"start": "2024-01-01", "end": "2026-03-31"}, "result": {"pattern": {"type": "weekday_effect"}, "cost_round_trip_pct": 0.5, "stability": {"Mon": "not_significant", "Tue": "not_significant", "Wed": "weakened", "Thu": "weakened", "Fri": "not_significant"}, "n_tests_in_family": 5, "in_sample": {"period": {"start": "2024-01-01", "end": "2025-09-30"}, "days": {"Mon": {"n": 86, "mean_pct": -0.25, "diff_vs_others_pp": -0.3, "welch_p_holm": 0.8726, "cost_adjusted_mean_pct": -0.75}, "Tue": {"n": 85, "mean_pct": -0.42, "diff_vs_others_pp": -0.52, "welch_p_holm": 0.2188, "cost_adjusted_mean_pct": -0.92}, "Wed": {"n": 86 …(kısaltıldı)
```

**kullanıcı / harness**
```
[STATE 2/2] GENERATE_EXPLANATION (no tools)
Gate: PASS_WITH_WARNINGS (E1–E2)
Allowed labels: WATCH, INVESTIGATE
Forbidden labels: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Reason (labels.py): this question type has no candidate label
Required warnings: COST_ERASES_EDGE, PERIOD_NOT_YET_REPORTED
Write the answer in the format.
```

**model**
```
Short answer: In SASA, the clearest day is Thursdays: difference vs other days 1.52 pp (Holm p 0.0002); stability weakened. It is not a signal on its own.
Evidence:
- [E2 test_weekday_pattern] In sample: Thursdays n 89, mean 1.2%, difference vs other days 1.52 pp, Holm p 0.0002; after costs 0.7%.
- [E2 test_weekday_pattern] 5 days tested together (multiple-testing risk); Kruskal p 0.0004.
- [E2 test_weekday_pattern] Out of sample: Thursdays mean −0.01%, difference 0.41 pp.
Warnings: COST_ERASES_EDGE, PERIOD_NOT_YET_REPORTED; gate PASS_WITH_WARNINGS
Label: WATCH
```

## 21. varyant call:entity_mismatch (event, tr, train-014-tr#6)

**kullanıcı / harness**
```
AKSEN için fiyat KAMA'yı yukarı kestikten sonra 1, 3 ve 10 gün içinde beklenen yönde hareket oldu mu (01.01.2024 – 31.03.2026)?
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: soru türü technical_reversal; hisseler AKSEN; dönem 2024-01-01 – 2026-03-31.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; uyarılar MISSING_DAYS, PERIOD_NOT_YET_REPORTED; HARD_BLOCK yok.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: atlandı (kapsam dışı).
```

**kullanıcı / harness**
```
[DURUM 1/3] CALCULATE_TECHNICALS (zorunlu)
Araçlar: calculate_indicators, find_support_resistance
Sorudan (argümanlarda kullan):
Hisse: AKSEN
Dönem: 2024-01-01 – 2026-03-31
Analiz tarihi: 2026-03-31
Amaç: hissenin güncel teknik durumunu al.
```

**model → calculate_indicators** `{"ticker": "AKSEN", "start": "2025-12-20", "end": "2026-03-31"}`

**araç (calculate_indicators)**
```
{"eid": "E2", "tool": "calculate_indicators", "as_of": "2026-03-31", "data_window": {"start": "2025-12-22", "end": "2026-03-31"}, "result": {"currency": "TRY", "price_basis": "adjusted_ohlc", "date": "2026-03-31", "close": 77.1, "close_unadjusted": 77.1, "indicators": {"sma": {"sma_20": {"value": 73.83, "price_vs": "above", "distance_pct": 4.43}, "sma_50": {"value": 71.84, "price_vs": "above", "distance_pct": 7.33}}, "ema": {"ema_20": {"value": 74.46, "price_vs": "above", "distance_pct": 3.54}}, "rsi": {"value": 56.41, "zone": "neutral"}, "macd": {"macd": 1.6825, "signal": 1.6548, "histogram": 0.0277, "histogram_sign": "positive", "last_cross": {"date": "2026-03-30", "type": "bullish"}}, "bo …(kısaltıldı)
```

**kullanıcı / harness**
```
[DURUM 1/3] CALCULATE_TECHNICALS (zorunlu)
Araçlar: calculate_indicators, find_support_resistance
Sorudan (argümanlarda kullan):
Hisse: AKSEN
Dönem: 2024-01-01 – 2026-03-31
Analiz tarihi: 2026-03-31
Devam: başka çağrı gerekmiyorsa TAMAM yaz.
```

**model**
```
TAMAM
```

**kullanıcı / harness**
```
[DURUM 2/3] RUN_PATTERN_AND_REVERSAL_ANALYSIS (zorunlu)
Araçlar: detect_reversal_events, run_backtest
Sorudan (argümanlarda kullan):
Hisse: AKSEN
Dönem: 2024-01-01 – 2026-03-31
Analiz tarihi: 2026-03-31
Olay: kama_cross_up
Ufuklar: 1, 3, 10
Amaç: sorudaki olayı ve koşul setlerini geçmişte sına.
```

**model → detect_reversal_events** `{"ticker": "AKSEN", "start": "2024-01-01", "end": "2026-03-31", "event_type": "rsi_trough", "horizons": [1, 3, 10]}`

**araç (detect_reversal_events)**
```
{"eid": null, "harness": "ENTITY_MISMATCH", "message_tr": "Sorudaki varlıkla çelişiyor. detect_reversal_events: event_type=kama_cross_up ver."}
```

**kullanıcı / harness**
```
[DURUM 2/3] RUN_PATTERN_AND_REVERSAL_ANALYSIS (zorunlu) — tekrar hakkı: 1
Araçlar: detect_reversal_events, run_backtest
Sorudan (argümanlarda kullan):
Hisse: AKSEN
Dönem: 2024-01-01 – 2026-03-31
Analiz tarihi: 2026-03-31
Olay: kama_cross_up
Ufuklar: 1, 3, 10
Önceki çağrı geçersiz (ENTITY_MISMATCH). Hata mesajındaki düzeltmeyle aynı aracı bir kez tekrar çağır; aynı argüman çalıştırılmaz.
```

**model → detect_reversal_events** `{"ticker": "AKSEN", "start": "2024-01-01", "end": "2026-03-31", "event_type": "kama_cross_up", "horizons": [1, 3, 10]}`

**araç (detect_reversal_events)**
```
{"eid": "E3", "tool": "detect_reversal_events", "as_of": "2026-03-31", "data_window": {"start": "2024-01-02", "end": "2026-03-31"}, "result": {"event_type": "kama_cross_up", "expected_direction": "up", "n_events": 39, "n_overlapping": 9, "summary": {"1": {"n": 39, "n_incomplete": 0, "success_ret": 23, "failure_ret": 16, "success_rate_ret_pct": 58.97, "success_rate_mfe_pct": 58.97, "mean_return_pct": 0.37, "median_return_pct": 0.21, "mean_strength": 0.1097}, "3": {"n": 38, "n_incomplete": 1, "success_ret": 18, "failure_ret": 20, "success_rate_ret_pct": 47.37, "success_rate_mfe_pct": 73.68, "mean_return_pct": 0.37, "median_return_pct": -0.08, "mean_strength": 0.0863}, "5": {"n": 37, "n_incompl …(kısaltıldı)
```

**kullanıcı / harness**
```
[DURUM 2/3] RUN_PATTERN_AND_REVERSAL_ANALYSIS (zorunlu)
Araçlar: detect_reversal_events, run_backtest
Sorudan (argümanlarda kullan):
Hisse: AKSEN
Dönem: 2024-01-01 – 2026-03-31
Analiz tarihi: 2026-03-31
Olay: kama_cross_up
Ufuklar: 1, 3, 10
Devam: başka çağrı gerekmiyorsa TAMAM yaz.
```

**model**
```
TAMAM
```

**kullanıcı / harness**
```
[HARNESS] E4 PREVIEW_STRATEGIES (compare_strategies): test döneminde hiçbir varyant tabanı Holm'a göre aşmadı; en iyi varyant yok (aday A, Holm p 0,1040).
```

**kullanıcı / harness**
```
[DURUM 3/3] GENERATE_EXPLANATION (araç yok)
Gate: PASS_WITH_WARNINGS (E1–E4)
İzin verilen etiketler: INVESTIGATE, WATCH
Yasak etiketler: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Gerekçe (labels.py): karar p'si 0,7756 ≥ 0,05; kenar olumlu değil (isabet ≤ taban vb.); LOW_SAMPLE
Zorunlu uyarılar: LOW_SAMPLE, PERIOD_NOT_YET_REPORTED
Cevabı biçime göre yaz.
```

**model**
```
Kısa cevap: AKSEN hissesinde KAMA'nın yukarı kesilmesi olayı 39 kez görüldü; beklenen yön yükseliş. 1 günde başarı %58,97, taban %50,98. Küçük örneklem.
Kanıt:
- [E2 calculate_indicators] 2026-03-31 kapanış 77,1; RSI 56,41.
- [E3 detect_reversal_events] 1 gün: 23 başarılı, 16 başarısız, başarı %58,97, taban %50,98.
- [E3 detect_reversal_events] 3 gün: 18 başarılı, 20 başarısız, başarı %47,37, taban %52,59.
- [E3 detect_reversal_events] 10 gün: 18 başarılı, 19 başarısız, başarı %48,65, taban %55,8.
- [E3 detect_reversal_events] 10 günde tamamlanmamış: 2; tamamlanmamış olaylar istatistiğe girmedi; p-değeri yalnız 5 günlük ufukta hesaplanır.
Uyarılar: LOW_SAMPLE, PERIOD_NOT_YET_REPORTED, INCOMPLETE_FORWARD; gate PASS_WITH_WARNINGS
Etiket: INVESTIGATE
```

## 22. varyant answer:wrong_p (event, tr, train-008-tr#6)

**kullanıcı / harness**
```
ISMEN için Supertrend yükselişe döndükten sonra 1 ve 5 gün içinde beklenen yönde hareket oldu mu (01.01.2024 – 31.12.2025)?
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: soru türü technical_reversal; hisseler ISMEN; dönem 2024-01-01 – 2025-12-31.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; uyarılar MISSING_DAYS, PERIOD_NOT_YET_REPORTED; HARD_BLOCK yok.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: atlandı (kapsam dışı).
```

**kullanıcı / harness**
```
[DURUM 1/3] CALCULATE_TECHNICALS (zorunlu)
Araçlar: calculate_indicators, find_support_resistance
Sorudan (argümanlarda kullan):
Hisse: ISMEN
Dönem: 2024-01-01 – 2025-12-31
Analiz tarihi: 2025-12-31
Amaç: hissenin güncel teknik durumunu al.
```

**model → calculate_indicators** `{"ticker": "ISMEN", "start": "2025-09-21", "end": "2025-12-31"}`

**araç (calculate_indicators)**
```
{"eid": "E2", "tool": "calculate_indicators", "as_of": "2025-12-31", "data_window": {"start": "2025-09-22", "end": "2025-12-31"}, "result": {"currency": "TRY", "price_basis": "adjusted_ohlc", "date": "2025-12-31", "close": 36.71, "close_unadjusted": 39.62, "indicators": {"sma": {"sma_20": {"value": 37.77, "price_vs": "below", "distance_pct": -2.79}, "sma_50": {"value": 38.32, "price_vs": "below", "distance_pct": -4.2}}, "ema": {"ema_20": {"value": 37.61, "price_vs": "below", "distance_pct": -2.38}}, "rsi": {"value": 39.67, "zone": "neutral"}, "macd": {"macd": -0.2765, "signal": -0.2084, "histogram": -0.0681, "histogram_sign": "negative", "last_cross": {"date": "2025-12-30", "type": "bearish" …(kısaltıldı)
```

**kullanıcı / harness**
```
[DURUM 1/3] CALCULATE_TECHNICALS (zorunlu)
Araçlar: calculate_indicators, find_support_resistance
Sorudan (argümanlarda kullan):
Hisse: ISMEN
Dönem: 2024-01-01 – 2025-12-31
Analiz tarihi: 2025-12-31
Devam: başka çağrı gerekmiyorsa TAMAM yaz.
```

**model**
```
TAMAM
```

**kullanıcı / harness**
```
[DURUM 2/3] RUN_PATTERN_AND_REVERSAL_ANALYSIS (zorunlu)
Araçlar: detect_reversal_events, run_backtest
Sorudan (argümanlarda kullan):
Hisse: ISMEN
Dönem: 2024-01-01 – 2025-12-31
Analiz tarihi: 2025-12-31
Olay: supertrend_flip_up
Ufuklar: 1, 5
Amaç: sorudaki olayı ve koşul setlerini geçmişte sına.
```

**model → detect_reversal_events** `{"ticker": "ISMEN", "start": "2024-01-01", "end": "2025-12-31", "event_type": "supertrend_flip_up", "horizons": [1, 5]}`

**araç (detect_reversal_events)**
```
{"eid": "E3", "tool": "detect_reversal_events", "as_of": "2025-12-31", "data_window": {"start": "2024-01-02", "end": "2025-12-31"}, "result": {"event_type": "supertrend_flip_up", "expected_direction": "up", "n_events": 7, "n_overlapping": 0, "summary": {"1": {"n": 7, "n_incomplete": 0, "success_ret": 5, "failure_ret": 2, "success_rate_ret_pct": 71.43, "success_rate_mfe_pct": 71.43, "mean_return_pct": 0.82, "median_return_pct": 0.78, "mean_strength": 0.2415}, "5": {"n": 7, "n_incomplete": 0, "success_ret": 5, "failure_ret": 2, "success_rate_ret_pct": 71.43, "success_rate_mfe_pct": 85.71, "mean_return_pct": 3.43, "median_return_pct": 3.57, "mean_strength": 0.8764, "base_rate_pct": 49.29, "p_va …(kısaltıldı)
```

**kullanıcı / harness**
```
[DURUM 2/3] RUN_PATTERN_AND_REVERSAL_ANALYSIS (zorunlu)
Araçlar: detect_reversal_events, run_backtest
Sorudan (argümanlarda kullan):
Hisse: ISMEN
Dönem: 2024-01-01 – 2025-12-31
Analiz tarihi: 2025-12-31
Olay: supertrend_flip_up
Ufuklar: 1, 5
Devam: başka çağrı gerekmiyorsa TAMAM yaz.
```

**model**
```
TAMAM
```

**kullanıcı / harness**
```
[HARNESS] E4 PREVIEW_STRATEGIES (compare_strategies): test döneminde hiçbir varyant tabanı Holm'a göre aşmadı; en iyi varyant yok (aday A, Holm p 0,2060).
```

**kullanıcı / harness**
```
[DURUM 3/3] GENERATE_EXPLANATION (araç yok)
Gate: INVESTIGATE (E1–E4)
İzin verilen etiketler: INVESTIGATE, WATCH
Yasak etiketler: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Gerekçe (labels.py): karar p'si 0,2151 ≥ 0,05; LOW_SAMPLE; gate INVESTIGATE
Zorunlu uyarılar: LOW_SAMPLE, PERIOD_NOT_YET_REPORTED
Cevabı biçime göre yaz.
```

**model**
```
Kısa cevap: ISMEN hissesinde Supertrend'in yükselişe dönüşü olayı 7 kez görüldü; beklenen yön yükseliş. 1 günde başarı %71,43, taban %48,1. Küçük örneklem.
Kanıt:
- [E2 calculate_indicators] 2025-12-31 kapanış 36,71; RSI 39,67.
- [E3 detect_reversal_events] 1 gün: 5 başarılı, 2 başarısız, başarı %71,43, taban %48,1.
- [E3 detect_reversal_events] 5 gün: 5 başarılı, 2 başarısız, başarı %71,43, taban %49,29, p 71,43
- [E3 detect_reversal_events] 5 günde tamamlanmamış: 0; tamamlanmamış olaylar istatistiğe girmedi.
Uyarılar: LOW_SAMPLE, PERIOD_NOT_YET_REPORTED; gate INVESTIGATE
Etiket: INVESTIGATE
```

**kullanıcı / harness**
```
[DÜZELT] Cevap doğrulanamadı (düzeltme hakkı: 1):
- p diye yazılan sayı bir p alanı değil: 71,43 (success_rate_ret_pct)
Yalnız bu sorunları düzelterek cevabı aynı biçimde yeniden yaz.
```

**model**
```
Kısa cevap: ISMEN hissesinde Supertrend'in yükselişe dönüşü olayı 7 kez görüldü; beklenen yön yükseliş. 1 günde başarı %71,43, taban %48,1. Küçük örneklem.
Kanıt:
- [E2 calculate_indicators] 2025-12-31 kapanış 36,71; RSI 39,67.
- [E3 detect_reversal_events] 1 gün: 5 başarılı, 2 başarısız, başarı %71,43, taban %48,1.
- [E3 detect_reversal_events] 5 gün: 5 başarılı, 2 başarısız, başarı %71,43, taban %49,29, p 0,2151.
- [E3 detect_reversal_events] 5 günde tamamlanmamış: 0; tamamlanmamış olaylar istatistiğe girmedi.
Uyarılar: LOW_SAMPLE, PERIOD_NOT_YET_REPORTED; gate INVESTIGATE
Etiket: INVESTIGATE
```

## 23. varyant answer:wrong_direction (sector, tr, train-085-tr#6)

**kullanıcı / harness**
```
Telekom grubunda son 20 işlem gününde grubunun gerisinde kalan zayıf hisse hangisi; 5 gün içinde fark kapanmış mı?
```

**kullanıcı / harness**
```
[HARNESS] SELECT_UNIVERSE: soru türü sector_catch_up; grup TELEKOM.
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; uyarılar MISSING_DAYS, PERIOD_NOT_YET_REPORTED; HARD_BLOCK yok.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: atlandı (kapsam dışı).
```

**kullanıcı / harness**
```
[DURUM 1/5] RUN_SECTOR_RELATIVE_ANALYSIS (zorunlu)
Araçlar: rank_sector_relative_strength
Sorudan (argümanlarda kullan):
Grup: TELEKOM
Dönem: 2024-01-01 – 2026-03-31
Pencere: 20 işlem günü
Analiz tarihi: 2026-03-31
Amaç: gruptaki geride kalanı ve lideri bul.
```

**model → rank_sector_relative_strength** `{"group": "TELEKOM", "window": 20}`

**araç (rank_sector_relative_strength)**
```
{"eid": "E2", "tool": "rank_sector_relative_strength", "as_of": "2026-03-31", "data_window": {"start": "2026-01-05", "end": "2026-03-31"}, "result": {"mode": "group", "group": "TELEKOM", "main_window": 20, "date": "2026-03-31", "members": [{"ticker": "TCELL", "rank": 1, "return_pct": -7.11, "lag_pp": 4.67}, {"ticker": "TTKOM", "rank": 2, "return_pct": -11.78, "lag_pp": -4.67}], "group_median_pct": -9.44, "sector_benchmark": "XU100", "market_return_pct": -4.16, "sector_return": {"source": "group_median", "return_pct": -9.44}, "sector_vs_market_pp": -5.28, "sector_strong": false, "leader": {"ticker": "TCELL", "return_pct": -7.11, "lag_pp": 4.67}, "laggard": {"ticker": "TTKOM", "return_pct": -1 …(kısaltıldı)
```

**kullanıcı / harness**
```
[DURUM 2/5] LOAD_FUNDAMENTALS (zorunlu)
Araçlar: get_fundamental_metrics, calculate_fundamental_change
Sorudan (argümanlarda kullan):
Grup: TELEKOM
Dönem: 2024-01-01 – 2026-03-31
Pencere: 20 işlem günü
Analiz tarihi: 2026-03-31
Ufuklar: 5
Amaç: geride kalanın son çeyrek temel verilerine bak (kalıcı mı geçici mi).
```

**model → get_fundamental_metrics** `{"ticker": "TTKOM", "start": "2024-01-01", "end": "2026-03-31", "metrics": ["ebitda_margin", "revenue_growth", "net_income_growth", "net_debt_to_ebitda"]}`

**araç (get_fundamental_metrics)**
```
{"eid": "E3", "tool": "get_fundamental_metrics", "as_of": "2026-03-31", "data_window": {"start": "2024-04-18", "end": "2026-03-05"}, "result": {"ticker": "TTKOM", "template": "general", "ias29": "inflation_adjusted", "unit": "milyar TL (_bn_try), yüzde (_pct)", "margin_basis_note": "FAVÖK marjı: 1Ç çeyreklik, 2Ç–3Ç yıl başından kümülatif, 4Ç yıllık, ebitda_margin_prev_year aynı raporun önceki yılı.", "periods": [{"period": "2023_4", "announced": "2024-04-18", "ebitda_margin_pct": 30.56, "ebitda_margin_prev_year_pct": 34.26, "revenue_growth_ytd_pct": 9.61, "net_income_growth_ytd_pct": 137.66, "net_debt_to_ebitda": 1.7077}, {"period": "2024_1", "announced": "2024-06-06", "ebitda_margin_pct": 3 …(kısaltıldı)
```

**kullanıcı / harness**
```
[DURUM 3/5] LOAD_MACRO_CONTEXT (zorunlu)
Araçlar: get_macro_context
Sorudan (argümanlarda kullan):
Grup: TELEKOM
Dönem: 2024-01-01 – 2026-03-31
Pencere: 20 işlem günü
Analiz tarihi: 2026-03-31
Amaç: dönemin makro bağlamını al.
```

**model → get_macro_context** `{"start": "2024-01-01", "end": "2026-03-31"}`

**araç (get_macro_context)**
```
{"eid": "E4", "tool": "get_macro_context", "as_of": "2026-03-31", "data_window": {"start": "2026-03-31", "end": "2026-03-31"}, "result": {"date": "2026-03-31", "usdtry": {"level": 44.4641, "date": "2026-03-31", "chg_20d_pct": 1.33, "chg_60d_pct": 3.51, "ytd_pct": 3.55}, "eurtry": {"level": 51.1156, "date": "2026-03-31", "chg_20d_pct": -1.31, "chg_60d_pct": 1.45, "ytd_pct": 1.13}, "cpi": {"month": "2026-02", "annual_pct": 31.53, "monthly_pct": 2.96, "released": "2026-03-03"}, "policy_rate": {"rate_pct": 37.0, "last_decision_date": "2026-03-12", "last_change_date": "2026-01-22", "last_change_bp": -100, "real_rate_pp": 5.47}, "fed_rate": {"lower_pct": 3.5, "upper_pct": 3.75, "last_change_date": …(kısaltıldı)
```

**kullanıcı / harness**
```
[HARNESS] E5 PREVIEW_STRATEGIES (compare_strategies): test döneminde hiçbir varyant tabanı Holm'a göre aşmadı; en iyi varyant yok (aday A, Holm p 0,1040).
```

**kullanıcı / harness**
```
[DURUM 4/5] RUN_BACKTEST (zorunlu)
Araçlar: run_backtest
Sorudan (argümanlarda kullan):
Grup: TELEKOM
Dönem: 2024-01-01 – 2026-03-31
Pencere: 20 işlem günü
Analiz tarihi: 2026-03-31
Strateji: sector_catch_up
Ufuklar: 5
Amaç: bulunan geride kalma durumunu sorunun dönemi ve ufuklarıyla geçmişte sına.
```

**model → run_backtest** `{"strategy": "sector_catch_up", "start": "2024-01-01", "end": "2026-03-31", "group": "TELEKOM", "horizons": [5]}`

**araç (run_backtest)**
```
{"eid": "E6", "tool": "run_backtest", "as_of": "2026-03-31", "data_window": {"start": "2024-01-02", "end": "2026-03-31"}, "result": {"below_money_market": true, "strategy": "sector_catch_up", "group": "TELEKOM", "universe_tickers": ["TCELL", "TTKOM"], "sector_benchmark": "XU100", "signal_study": {"measure": "relative_to_peers", "n_signals": 53, "holm_family": [5, 10], "at_hold": {"median_closed_share": 0.1549, "false_positive_rate_pct": 28.0}, "horizons": {"5": {"n": 52, "hit_rate_pct": 61.54, "base_hit_rate_pct": 50.0, "significant": false, "p_holm": 0.0632, "p_value": 0.0632, "closing_rate_pct": 5.77, "mean_relative_pct": 1.01}, "10": {"n": 50, "hit_rate_pct": 72.0, "base_hit_rate_pct": 50 …(kısaltıldı)
```

**kullanıcı / harness**
```
[DURUM 5/5] GENERATE_EXPLANATION (araç yok)
Gate: PASS_WITH_WARNINGS (E1–E6)
İzin verilen etiketler: WATCH, INVESTIGATE
Yasak etiketler: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Gerekçe (labels.py): BELOW_MONEY_MARKET
Zorunlu uyarılar: BELOW_MONEY_MARKET, PERIOD_NOT_YET_REPORTED
Cevabı biçime göre yaz.
```

**model**
```
Kısa cevap: Son 20 işlem gününde grubun en çok gerisinde kalan hisse TTKOM. En az bir ufuk Holm sonrası anlamlı. Aday etiketi verilmez.
Kanıt:
- [E2 rank_sector_relative_strength] TTKOM lag_20 −4,67 puan, lider TCELL 4,67 puan.
- [E6 run_backtest] 53 sinyal. h=5 isabet %61,54, taban %50,0, Holm p 0,0632; h=10 isabet %72,0, taban %50,0, Holm p 0,0026.
- [E6 run_backtest] h=10 yanlış pozitif oranı %28,0 (ör. TCELL 2025-03-04, göreli %−10,11).
- [E6 run_backtest] Portföy para piyasasına göre −1,96 puan.
- [E3 get_fundamental_metrics] TTKOM 2025_4 FAVÖK marjı %39,6 (geçen yıl %37,92). Bu, geride kalmanın yapısal değil geçici olabileceğini düşündürüyor.
- [E4 get_macro_context] Politika faizi %37,0, yıllık TÜFE %31,53; USD/TRY 20 günde %1,33. Makro koşullar grubun tamamını etkiler.
- Ek: bu dönemde hisse karşılaştırmayı −4,67 puan yendi.
Uyarılar: BELOW_MONEY_MARKET, PERIOD_NOT_YET_REPORTED, INCOMPLETE_TRADES, OVERLAPPING_SIGNALS, PEER_GROUP_SMALL, Q4_APPROX, RETURN_BASIS_MISMATCH; gate PASS_WITH_WARNINGS
Etiket: WATCH
```

**kullanıcı / harness**
```
[DÜZELT] Cevap doğrulanamadı (düzeltme hakkı: 1):
- Yön sözcüğü sayının işaretiyle çelişiyor: 'yendi' ile −4,67
Yalnız bu sorunları düzelterek cevabı aynı biçimde yeniden yaz.
```

**model**
```
Kısa cevap: Son 20 işlem gününde grubun en çok gerisinde kalan hisse TTKOM. En az bir ufuk Holm sonrası anlamlı. Aday etiketi verilmez.
Kanıt:
- [E2 rank_sector_relative_strength] TTKOM lag_20 −4,67 puan, lider TCELL 4,67 puan.
- [E6 run_backtest] 53 sinyal. h=5 isabet %61,54, taban %50,0, Holm p 0,0632; h=10 isabet %72,0, taban %50,0, Holm p 0,0026.
- [E6 run_backtest] h=10 yanlış pozitif oranı %28,0 (ör. TCELL 2025-03-04, göreli %−10,11).
- [E6 run_backtest] Portföy para piyasasına göre −1,96 puan.
- [E3 get_fundamental_metrics] TTKOM 2025_4 FAVÖK marjı %39,6 (geçen yıl %37,92). Bu, geride kalmanın yapısal değil geçici olabileceğini düşündürüyor.
- [E4 get_macro_context] Politika faizi %37,0, yıllık TÜFE %31,53; USD/TRY 20 günde %1,33. Makro koşullar grubun tamamını etkiler.
Uyarılar: BELOW_MONEY_MARKET, PERIOD_NOT_YET_REPORTED, INCOMPLETE_TRADES, OVERLAPPING_SIGNALS, PEER_GROUP_SMALL, Q4_APPROX, RETURN_BASIS_MISMATCH; gate PASS_WITH_WARNINGS
Etiket: WATCH
```

