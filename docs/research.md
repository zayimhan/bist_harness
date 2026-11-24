# Araştırma raporları (PDF §36)

`research/` altında, tek komutla üretilir:

```powershell
python research/build_reports.py
```

Çıktı `research/reports/2026-09-10/`: `00_index.md`, rapor başına `0N_*.md`, `envelopes/`
(her araç zarfı, deterministik JSON) ve `manifest.json`. Git'e yalnız analiz tarihindeki çıktı
girer (`.gitignore`).

| Dosya | PDF §36 | Vaka | Evren tablosu |
|---|---|---|---|
| `01_reversal.md` | Technical reversal-event report | ASELS (Soru 3) | 30 hisse, bb_lower_touch h=5 |
| `02_sector.md` | Sector laggard/catch-up research report | PERAKENDE (Soru 1) | 10 grup sector_catch_up h=10 (aile birimi grup: sinyaller grup içinde birleşir) + 30 hisse güncel lag_20 (testsiz; grubu olmayan 8 hisse işaretli) |
| `03_weekday.md` | Weekday and multi-day pattern research report | THYAO DDDUU (Soru 2; içi 2024–2025, dışı 2026) | 30 hisse: weekday_effect Kruskal (içi) ve DDDUU Welch (içi), ikisi ayrı hisseler ailesi |
| `04_fundamentals.md` | Quarterly fundamentals and post-disclosure price-reaction report | TUPRS (Soru 4) | 30 hisse: iyileşen/iyileşmeyen çeyrek h=20 XU100'e göre anormal getiri Welch p; ölçü şablona göre (banka/sigorta `net_income_growth`, diğerleri `ebitda_margin`; şablon `get_fundamental_metrics`'ten), ölçü ayrı sütunda |
| `05_macro.md` | Macro and contextual evidence integration report | EREGL (Soru 5; tavsiye istendi → REJECT_SIGNAL) | 30 hisse: kur > %0,5 haftalarında XU100'ü yenme (lag 0) binom p, korelasyon, beta; ayrıca 30 hisse `check_data_quality` |
| `06_strategies.md` | Backtesting results and benchmark comparisons | Varyantlar A–D (`compare_strategies`; kayıt defterinde değil, `Run.record` ile zarf olarak saklanır) | Test dönemi dört varyant (Holm ailesi) + referanslar; geliştirme dönemi betimsel |

## Kurallar

- **Başlık:** as_of, commit (`git rev-parse HEAD`), çalışma ağacı kirliyse işaret, veri parmak
  izi (kullanılan kaynak manifestlerinin SHA-256 listesinin SHA-256'sı), strateji kuralları
  (`strategies_v1`), araç sürümleri, üretim komutu. Üretim saati yazılmaz.
- **Kirli ağaç:** `research/reports/` dışında commit'lenmemiş değişiklik varsa komut durur;
  `--allow-dirty` ile üretilirse başlıkta işaretlenir.
- **Sayılar yalnız zarflardan:** rapor kodu yeni istatistik hesaplamaz. Zarf dışı değerler
  (hisseler arası Holm, anlamlı hisse sayısı, hisse sayısı) `research.derived` zarfına yazılır ve
  `envelopes/` içinde saklanır.
- **Kanıt denetimi:** gövde `build_evidence_bundle` ile denetlenir; desteksiz tek sayı varsa
  üretim başarısız olur. Sabit metindeki sayılar (ufuk, eşik, tarih; `Doc.text` ve tablo
  başlıkları) izinlidir; veri sayıları `Doc.data` ve tablo hücreleridir. Başlık bloğu (commit,
  SHA-256) meta veridir, denetim dışıdır. Sınırlama: eşleşme yuvarlama toleransıyla herhangi bir
  zarf alanına yapılır (eval sadakat kuralıyla aynı); bir sayının yanlış alandan eşleşmesi
  yakalanmaz.
- **Hisseler arası Holm:** evren tablolarında her p sütunu hisseler ailesinde Holm ile düzeltilir
  (`tools.core.multiple`, docs/labels.md). Ham p ve Holm p yan yana; "Anlamlı" Holm'a göre.
- **Etiket:** vaka etiketi `tools.core.labels` kuralından gelir (docs/labels.md).
- **Determinizm:** aynı commit ve veriyle çıktı bayt bayt aynıdır (`tests/test_research.py`).
- **Bağımlılık:** `research/` yalnız `bist.tools` import eder (`tests/test_architecture.py`).
- Grafik yok (Faz 8).
