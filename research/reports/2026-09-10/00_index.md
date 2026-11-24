# 00 — Araştırma raporları dizini

- Analiz tarihi (as_of): 2026-09-10
- Commit: `bebdf1377c6ba24023f1ebceb5121c66bc3d7a3f`
- Veri parmak izi (kaynak manifestleri SHA-256): `ce9031a613fb04d7f16d60ed9d44386e84176802abe1703f27256228fa30e41a`
- Strateji kuralları: strategies_v1
- Araçlar: calculate_fundamental_change 1.0, calculate_indicators 1.0, check_data_quality 1.0, compare_strategies strategies_v1, detect_reversal_events 1.0, get_fundamental_metrics 1.0, get_macro_context 1.0, rank_sector_relative_strength 1.0, research.derived 1.0, run_backtest 1.0, test_weekday_pattern 1.0
- Üretim: `python research/build_reports.py`
- Eğitim amaçlıdır; yatırım tavsiyesi değildir. Etiketler PDF §17 eylem setindendir.

## Özet

Vaka etiketi deterministik kuraldan gelir (docs/labels.md). Son sütun: evren tablosunda hisseler arası Holm'a göre anlamlı hisse sayısı (06'da: test döneminde Holm'a göre anlamlı varyant sayısı).

| Rapor | Vaka | Vaka etiketi | Evren testi | Anlamlı (Holm) |
|---|---|---|---|---|
| [Teknik dönüş olayı raporu](01_reversal.md) | ASELS (Soru 3) | **INVESTIGATE** (INVESTIGATE, WATCH) | bb_lower_touch h=5 | 0 |
| [Sektör geride kalan / catch-up raporu](02_sector.md) | PERAKENDE (Soru 1) | **WATCH** (WATCH, INVESTIGATE) | sector_catch_up h=10 (10 grup) | 0 |
| [Haftanın günü ve çok günlü örüntü raporu](03_weekday.md) | THYAO (Soru 2) | **INVESTIGATE** (INVESTIGATE, WATCH) | weekday_effect Kruskal (örneklem içi) | 8 |
| [Çeyreklik temel veri ve açıklama sonrası fiyat tepkisi raporu](04_fundamentals.md) | TUPRS (Soru 4) | **INVESTIGATE** (INVESTIGATE, WATCH) | iyileşme tepkisi h=20 Welch | 1 |
| [Makro ve bağlamsal kanıt entegrasyonu raporu](05_macro.md) | EREGL (Soru 5) | **REJECT_SIGNAL** (REJECT_SIGNAL, WATCH, INVESTIGATE) | kur eşiği haftasında XU100'ü yenme | 0 |
| [Backtest sonuçları ve benchmark karşılaştırması (strateji varyantları)](06_strategies.md) | Varyantlar A–D (strategies_v1) | **WATCH** (WATCH, INVESTIGATE) | test dönemi varyantları (Holm) | 0 |
