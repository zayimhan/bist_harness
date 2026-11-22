# Mimari

Temel ilke (PDF): **LLM yorumlar, Python araçları hesaplar, harness kontrol eder,
backtest doğrular, model yerel çalışır, insan karar verir.**

## Katmanlar

| Katman | Paket | Görevi | İnternet |
|---|---|---|---|
| Ayarlar | `bist.config` | Tarihler, evren, sepet hisseleri, peer grupları, benchmark kuralı, yollar, izinli etiketler | — |
| Veri indirme | `bist.pipeline` | Kaynaklardan bir kez indirir, `data/raw/` altına dondurur, manifest yazar | **Evet** (yalnız veri hazırlığında) |
| Çevrimdışı veri | `bist.datastore` | Dondurulmuş veriyi okur, belgelenmiş düzeltmeleri uygular, analiz tarihinden sonrasını engeller | Hayır |
| Araçlar | `bist.tools` | Deterministik hesaplar (indikatör, backtest, sektör sıralaması…) | Hayır |
| Harness | `bist.harness` | Durum makinesi, araç izinleri, kalite/risk kapısı, karar günlüğü | Hayır |

## Bağımlılık kuralı

```
config  <-  datastore  <-  tools  <-  harness
   ^            ^
   └─ pipeline ─┘   (pipeline datastore'u yalnız kalite raporu için okuyabilir)
```

- `datastore`, `tools` ve `harness` **hiçbir zaman** `bist.pipeline`'ı veya ağ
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

## Veri klasörleri

| Klasör | İçerik | Git'te |
|---|---|---|
| `data/raw/<kaynak>/` | İndirilen ham dosyalar + `manifest.json` | Yalnız manifest |
| `data/reference/` | Elle hazırlanan veya doğrulanan tablolar (kurumsal işlemler, PPK, KAP kalem eşleme, UMS 29) | Evet |
| `data/processed/` | Kalite raporları, türetilmiş tablolar | Hayır (yeniden üretilebilir) |

## İleride eklenecek klasörler

Faz geldiğinde açılır: `research/` (senaryo notebook'ları, Faz 3),
`finetune/` (eğitim verisi ve Colab, Faz 5–6), `eval/` (değerlendirme, Faz 7),
`logs/` (karar günlükleri, Faz 4).
