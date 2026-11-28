# Veri kalitesi aracı (`check_data_quality`)

Araç: `src/bist/tools/data_quality.py`. Kurallar: `bist.datastore.quality` (Faz 1 kalite raporuyla
**aynı fonksiyonlar**; `python -m bist.pipeline.quality` de bunları çağırır). Pencere uyarıları
diğer araçlarla aynı kodlarla `tools/core/quality.window_warnings`'ten gelir. Yeni kural yoktur.

## PDF karşılığı

PDF §22: `check_data_quality` girdisi "analysis bundle", çıktısı "warnings, blocks,
stale/leakage flags". Çıktı alanları bu terimlerle adlandırılır:

| PDF terimi | Alan | İçerik |
|---|---|---|
| warnings | zarfın `warnings` listesi | `MISSING_DAYS`, `VOLUME_UNRELIABLE`, `CORPORATE_ACTION_ADJUSTED`, `PLACEHOLDER_ROWS_DROPPED`, `POST_ANALYSIS_SPLIT_REVERSED`, `ADJ_REBASED`, `IAS29_UNCERTAIN`, `PERIOD_NOT_YET_REPORTED`, `NO_VISIBLE_REPORT`, `MACRO_STALE` |
| blocks | `result.blocks` | Durumu `ANALYSIS_UNSAFE` veya `HARD_BLOCK` olan semboller ve nedenleri |
| stale | `result.stale` | Makro serilerin bilinen son gözlemi ve tazeliği, son PPK kararı, raporu gelmemiş dönemler |
| leakage | `result.leakage` | Look-ahead koruması: kullanılan fiyat, makro ve rapor verisinin `as_of`'ta bilindiği denetlenir (`protected` / `violated`); `as_of` analiz tarihinden sonraysa `LOOK_AHEAD` → `HARD_BLOCK` |

PDF girdisi "analysis bundle"dır. Burada girdi hisse düzeyindedir; Faz 4'te harness
`CHECK_DATA_QUALITY` durumunda oturumdaki hisselerle bu aracı çağırır.

## Parametreler

`group`, `tickers` veya `ticker`'dan yalnız biri ve `as_of`.
- `group` / `tickers`: üyeler, grubun benchmark endeksi ve XU100 birlikte denetlenir.
- `ticker`: **yalnız o hisse** (diğer araçlardan farklı olarak grubu gerekmez; grupsuz hisse de
  olur) ve XU100.

## Kurallar

- **Fiyat durumu** (`assess_prices`, `as_of`'ta kesilmiş seri):
  - `HARD_BLOCK`: 20'den fazla eksik işlem günü veya tutarsız OHLC.
  - `INVESTIGATE`: düzeltme sonrası hâlâ ±%10 marjı aşan hareket.
  - `PASS_WITH_WARNINGS`: diğer sorunlar (eksik gün, eksik hacim, son gün `as_of` değil, kurumsal
    işlem listesi yok).
  - `PASS`: sorun yok.
- **Mali tablo:** `as_of`'ta açıklanmış rapor yoksa `NO_VISIBLE_REPORT` ve `ANALYSIS_UNSAFE`
  (Faz 1 kapsam kuralı). Sepet hisselerinin mali tabloları 2026-11-28'de eklendi ve kalite
  denetimi onları da okur. Kullanıcı kararı: grup sorularında harness'in kalite satırı (gate ve
  uyarı kodları) ve dolayısıyla FT eğitim bağlamı değişmemelidir (FT verisi SHA denetimi);
  değişirse grup denetimi sepet hissesinin temel veri durumunu eskisi gibi `not_collected`
  bildirir. Denetim: FT SHA'ları aynı kaldı, eski yol gerekmedi (docs/fundamentals.md).
- **Makro tazelik** (`macro_freshness`): günlük seride bilinen son gözlem `as_of`'tan 7 günden,
  aylık seride (TÜFE zinciri) 2 aydan eskiyse `stale` ve `MACRO_STALE`.
- **Kapı:** sembol durumlarının en ağırı (`config.Gate.worst`). Uyarı varken kapı `PASS` ise
  `PASS_WITH_WARNINGS` olur. Sızıntı denetimi başarısızsa `HARD_BLOCK`.

## Model görünümü

Hisse başına durum, eksik gün ve hacim, marj aşımı, mali tablo özeti (son dönem, açıklama
günü, UMS 29, bayraklar). `blocks`, tazeliği bozuk makro serilerin adları, son PPK kararı,
raporu gelmemiş dönemler ve sızıntı durumu. Tarih aralıkları, satır sayıları ve düzeltme
metinleri tam zarfta kalır. 8 hisselik en büyük liste 1.152 token.

## Faz 1 raporuyla uyum (gerçek veri)

`tests/test_tools_data_quality.py`, `as_of` = analiz tarihi için `price_quality_report.csv` ile
karşılaştırır: durumlar ve eksik hacim sayıları aynıdır. Örnekler:
- SASA: 135 gün eksik hacim → `VOLUME_UNRELIABLE`.
- CCOLA: %1000 bedelsiz elle düzeltildi → `CORPORATE_ACTION_ADJUSTED`.
- GUBRF: UMS 29 belirsiz; 2026_2 raporu (2026-09-16) henüz açıklanmamış → `stale.reports`.
