# Mimari

Temel ilke (PDF): **LLM yorumlar, Python araçları hesaplar, harness kontrol eder,
backtest doğrular, model yerel çalışır, insan karar verir.**

## Katmanlar

| Katman | Paket | Görevi | İnternet |
|---|---|---|---|
| Ayarlar | `bist.config` | Tarihler, evren, sepet hisseleri, peer grupları, benchmark kuralı, yollar, izinli etiketler | — |
| Veri indirme | `bist.pipeline` | Kaynaklardan bir kez indirir, `data/raw/` altına dondurur, manifest yazar | **Evet** (yalnız veri hazırlığında) |
| Çevrimdışı veri | `bist.datastore` | Dondurulmuş veriyi okur, belgelenmiş düzeltmeleri uygular, analiz tarihinden sonrasını engeller | Hayır |
| Hesap | `bist.analytics` | Saf hesap fonksiyonları (indikatörler); veri okumaz | Hayır |
| Araçlar | `bist.tools` | Deterministik hesaplar (indikatör, backtest, sektör sıralaması…); ortak zarf ve kayıt defteri ([tools.md](tools.md)) | Hayır |
| Harness | `bist.harness` | Durum makinesi, araç izinleri, kalite/risk kapısı, karar günlüğü | Hayır |

## Bağımlılık kuralı

```
config  <-  datastore  <-  tools  <-  harness
   ^            ^          |
   |            |          └──>  analytics   (saf hesap; yalnız config ve kütüphaneler)
   └─ pipeline ─┘   (pipeline datastore'u yalnız kalite raporu için okuyabilir)
```

- `analytics` saf hesap fonksiyonlarıdır (indikatörler, istatistikler): DataFrame girer,
  DataFrame/Series çıkar. Dosya okumaz; `datastore`, `tools`, `harness` ve `pipeline`'ı
  import etmez. Araçlar veriyi `datastore`'dan okur, hesabı `analytics`'e yaptırır.

- `datastore`, `analytics`, `tools` ve `harness` **hiçbir zaman** `bist.pipeline`'ı veya ağ
  kütüphanelerini (`yfinance`, `requests`, `urllib`, `httpx`, `socket`) import etmez.
  Böylece sunumdaki sistem yapısal olarak internetsiz çalışır.
  Kural `tests/test_architecture.py` ile otomatik denetlenir.
- Bağımlılıklar yalnızca soldan sağa okun yönünde akar; ters yönde import yasak.

## Zaman kuralı (look-ahead)

- `config.ANALYSIS_DATE` = **2026-09-10**. Bu tarihten sonrasına ait veri:
  - indirme sırasında kesilir (`pipeline`),
  - okuma sırasında istenemez (`datastore.check_as_of` → `LookAheadError`).
- Mali tablolar ve makro veriler dönem sonu tarihiyle değil **yayımlandıkları an**
  ile hizalanır (KAP / TÜİK / TCMB yayın zamanı).

## Ham veri ve düzeltmeler

Ham dosyalar indirildiği gibi saklanır ve manifestteki SHA-256 özeti değişmez.
Veri hataları (yer tutucu satırlar, eksik hacim, hatalı bölünme düzeltmesi,
analiz tarihinden sonraki temettü/bölünmelerin geçmişe yansıması)
`bist.datastore.corrections` içinde, okuma anında ve belgelenmiş kurallarla
düzeltilir; elle doğrulanan olaylar `data/reference/` altındaki tablolardan okunur.
Ayrıntılar: [data_dictionary.md](data_dictionary.md).

## Kalite katmanı

`python -m bist.pipeline.quality` tüm Faz 1 veri setlerini denetler ve her kontrol için
bir `config.Gate` durumu üretir. Genel durum, kontrollerin en ağırıdır.

| Kontrol | Modül | Ne denetler | Ağır sonuç |
|---|---|---|---|
| Fiyat | `pipeline.quality` | Eksik/fazla gün, OHLC, marj üstü hareket, düzeltmeler | HARD_BLOCK (>20 eksik gün, tutarsız OHLC) |
| Bütünlük | `pipeline.checks.integrity` | Manifestteki SHA-256 diskteki dosyayla aynı mı | HARD_BLOCK |
| Makro | `pipeline.checks.macro` | Son gözlem, analiz tarihinde bilinen son gözlem, boşluklar | uyarı |
| Temel veri | `pipeline.checks.fundamentals_coverage` | Hisse x dönem KAP kapsamı, görünürlük, kalite bayrakları | ANALYSIS_UNSAFE (görünür rapor yok) |
| Referans | `pipeline.checks.reference_tables` | `data/reference` şema ve değerleri | HARD_BLOCK |

Raporlar `data/processed/` altına yazılır (bkz. [data_dictionary.md](data_dictionary.md)).
Faz 1 "bitti sayılır" ölçütleri `tests/test_phase1_done.py` ile denetlenir:
- HARD_BLOCK yok.
- Her evren hissesinin analiz tarihinde görünür bir mali tablosu var.
- Hiçbir okuyucu analiz tarihinden sonrasını döndürmüyor.

Harness (Faz 4) bu durumları kapı kararlarında kullanacak.

## Veri klasörleri

| Klasör | İçerik | Git'te |
|---|---|---|
| `data/raw/<kaynak>/` | İndirilen ham dosyalar + `manifest.json` | Yalnız manifest |
| `data/reference/` | Elle hazırlanan veya doğrulanan tablolar (kurumsal işlemler, PPK, KAP kalem eşleme, UMS 29) | Evet |
| `data/processed/` | Kalite raporları, türetilmiş tablolar | Hayır (yeniden üretilebilir) |

## Değerlendirme (`eval/`)

`eval/` model değerlendirmesidir ve `src/` dışındadır. Modelin araçları uçtan uca nasıl kullandığını
ölçer: soru → araç çağrısı → araç sonucu → cevap.
- **Kullandığı paketler:** `bist.tools` (kayıt defteri ve `call_tool`) ve `ollama`. Sistemin bir
  katmanı değildir; `src/bist` paketleri `eval/`'i import etmez.

| Yol | İçerik |
|---|---|
| `eval/run_model_eval.py` | Tek script. Model adı, bağlam uzunluğu, kurulum (şema compact/full × görünüm model/full veya araçsız) ve tekrar sayısı parametredir |
| `eval/prompts/` | Sistem istemi sürümleri (`system_v0.txt`, `system_v1.txt` …) |
| `eval/questions/` | Soru setleri (JSONL: soru, beklenen araçlar) |
| `eval/results/<tarih>_<etiket>/` | `raw.jsonl` (tüm mesajlar ve ölçümler) ve `report.md` (Git'te) |

**Ölçümler:**
- Araç seçimi ve şema geçerliliği.
- Sayısal sadakat: cevaptaki sayıların araç çıktısında geçmesi.
- Kural ihlalleri: izinli etiket, tavsiye ifadesi, analiz tarihi sonrası tarih.
- Süre, bağlam doluluğu, tekrarlanabilirlik.

Ayrıntı ve deney eşlemesi: [evaluation.md](evaluation.md).

Bu ölçüm Faz 7'deki "temel vs ince ayarlı model" karşılaştırmasında da kullanılır. Harness (Faz 4)
geldiğinde, buradaki `compact` görünümü harness'e taşınır.

## Araştırma raporları (`research/`)

`research/` PDF §36 araştırma raporlarını üretir ve `src/` dışındadır. **Yalnız `bist.tools`
import eder** (araç çağrıları, `compare_strategies`, `core.labels`, `core.multiple`,
`core.evidence`); datastore, analytics ve config'e doğrudan erişmez
(`tests/test_architecture.py`). Sayılar yalnız araç zarflarından gelir. Ayrıntı:
[research.md](research.md).

| Yol | İçerik |
|---|---|
| `research/build_reports.py` | Tek komut; başlık, kanıt denetimi, manifest |
| `research/common.py`, `holm_table.py` | Çağrı kaydı, sayı biçimi, Markdown, hisseler arası Holm zarfı |
| `research/report_0N_*.py` | Rapor başına araç çağrıları ve metin |
| `research/reports/2026-09-10/` | Üretilmiş raporlar, `envelopes/`, `manifest.json` (Git'te yalnız bu klasör) |

## İleride eklenecek klasörler

Faz geldiğinde açılır: `finetune/` (eğitim verisi ve Colab, Faz 5–6; şimdilik yalnız
`finetune/templates/`: Ollama'dan alınan sohbet şablonları, harness_design.md §10.3), `logs/`
(karar günlükleri, Faz 4).
