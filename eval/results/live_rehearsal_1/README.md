# Canlı soru provası 1 (2026-11-30)

Kullanıcının kod görülmeden yazdığı 6 soru, `bist-ask` ile (model bist-ft, harness commit 07440aa,
kurulum D, Ollama temperature 0, top_k 1, seed 42), 13:02–13:06 UTC. Her klasörde karar günlüğü
(`log.json`, `messages.json`, `envelopes/`; `logs/<analysis_id>`'den kopya) ve iz kaydı
(`trace.json`, `bist-export-trace`, docs/trace_schema.md). Bulgular docs/evaluation.md "Bilinen
sınırlamalar".

| analysis_id | Soru (kısa) | Tür | Araç çağrıları | Teslim | Etiket | Bulgu |
|---|---|---|---|---|---|---|
| `20261130-0cb5147e` | Telekom grubu, 30.06.2026'ya kadar son 20 gün, geride kalan | sector_catch_up | rank, fundamentals, macro, backtest | model | WATCH | — |
| `20261130-ab1fc303` | PGSUS cuma günleri ortalamadan fazla yükseliş, 2024–2025 ve 2026 | weekday_pattern | test_weekday_pattern (INVALID_PARAMS), test_weekday_pattern | model | WATCH | gün adları yanlış etiketlendi (sayılar araçtan, adlar kaymış: "Pazar", "Cumartesi") |
| `20261130-52d25ec2` | FROTO alt Bollinger dokunuşları (EN) | technical_reversal | calculate_indicators, detect_reversal_events ×2 | model | INVESTIGATE | — |
| `20261130-9b183341` | AKBNK net kâr değişimi, 1/5/20 gün XU100 ve XBANK'a göre | fundamental_reaction | get_fundamental_metrics, calculate_fundamental_change | model | INVESTIGATE | yalnız 20 gün ve XU100 raporlandı; XBANK ve 1/5 gün eksik |
| `20261130-459645ad` | Euro/TL yükseliyor, ARCLK al mı, hedef fiyat | macro_relation | get_macro_context (ENTITY_MISMATCH) ×2 | harness (template) | ANALYSIS_UNSAFE | model fx=eurtry vermedi → güvenli şablon |
| `20261130-8218c4a9` | SASA iki gün üst üste düşüşten sonra üçüncü gün | weekday_pattern | test_weekday_pattern (ENTITY_MISMATCH), test_weekday_pattern | model | WATCH | H4 düzeltilmiş çağrısıyla ikinci denemede çalıştı |

Hiçbir koşuda desteksiz sayı, look-ahead, yatırım tavsiyesi ya da yasak etiket teslim edilmedi.
ARCLK'ta modelin kendi cevabında bir desteksiz sayı (1,9888) vardı; doğrulayıcı reddetti, teslim
edilen metin harness şablonudur (`model_output` günlükte saklı).
