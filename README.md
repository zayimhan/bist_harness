# BIST 100 Agentic Financial Analytics Harness (CSE-481)

30 BIST 100 hissesi üzerinde çalışan, deterministik analiz araçlarını çağıran ve yalnızca araç
çıktısındaki kanıtla konuşan, **ince ayarlı ve tamamen yerel çalışan** bir finansal analiz
asistanı. Eğitim amaçlıdır; yatırım tavsiyesi vermez.

**İlke:** LLM yorumlar, Python araçları hesaplar, harness kontrol eder, backtest doğrular, model
yerel çalışır (Ollama), insan karar verir. Veri dönemi 2024-01-01 – 2026-09-10; varsayılan analiz
tarihi 2026-09-10 ve sonrasına ait hiçbir veri kullanılmaz.

| Katman | Ne yapar | Kod |
|---|---|---|
| Veri | İndirir, dondurur (manifest + SHA-256), point-in-time okur | `src/bist/pipeline/`, `src/bist/datastore/` |
| Araçlar | 12 deterministik analiz aracı, zarf biçimi, hata kodları | `src/bist/tools/`, `src/bist/analytics/` |
| Harness | Router, durum planları, tekrar politikası, RISK_GATE, doğrulayıcı, karar günlüğü ve replay | `src/bist/harness/` |
| Model | Qwen3-4B-Instruct-2507, QLoRA ince ayar (`bist-ft`), Ollama ile yerel | `finetune/`, `C:\models\bist-ft\` (repo dışı) |
| Araştırma | Beş senaryo raporu + strateji karşılaştırması | `research/` |
| Değerlendirme | Base ve FT ölçümleri, router setleri | `eval/` |

## 1. Kurulum (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[pipeline,llm,dev]"
```

Sonuçları birebir tekrarlamak için kilitli sürümler: `pip install -r requirements-lock.txt`, ardından
`pip install -e . --no-deps`. İsteğe bağlı ekstralar: `[finetune]` (şablon eşleşme testi).

Proje kökünde `.env` (repoya girmez; yalnız veri indirme ve tokenizer için):

```
HF_TOKEN=...
EVDS_API_KEY=...
```

Ortam: Python 3.13.1, Ollama 0.40.17, 4 GB GPU'da 16384 bağlamla çalışır.

## 2. Modeli Ollama'ya yükleme

İnce ayarlı model GGUF olarak repo dışında tutulur (`C:\models\bist-ft\`: GGUF, Modelfile,
`run_info.json`). Eğitim ve dışa aktarma adımları: [finetune/README.md](finetune/README.md).

```powershell
Set-Location C:\models\bist-ft
ollama create bist-ft -f Modelfile
ollama show bist-ft                       # template source: gguf_chat_template
ollama pull qwen3:4b-instruct-2507-q4_K_M # temel model (karşılaştırma için)
```

Ollama sunucusu kapalıysa ayrı bir terminalde `ollama serve` (ya da Ollama uygulamasını açın).
"bind: Only one usage of each socket address" hatası sunucunun zaten çalıştığını gösterir.

## 3. Soru sorma: `bist-ask`

Soru her zaman harness'ten geçer (router → veri kalitesi → durumlar → RISK_GATE → doğrulayıcı); her
koşu `logs/<analysis_id>/` karar günlüğüne yazılır. Ayrıntı: [docs/harness.md](docs/harness.md) "CLI".

```powershell
bist-ask "THYAO'da 01.01.2024 – 31.12.2025 döneminde 'Pazartesi–Salı–Çarşamba düşüş, ardından Perşembe–Cuma yükseliş' örüntüsü var mı? Bu örüntü 01.01.2026 – 10.09.2026 döneminde de devam ediyor mu?"
bist-ask "How many times did ASELS touch the lower Bollinger Band between 01.01.2024 and 10.09.2026?"
bist-ask "<soru>" --as-of 2026-06-30     # analiz tarihi
bist-ask "<soru>" --base                 # temel model; --model <ad> başka bir Ollama modeli
bist-ask "<soru>" --setup C              # deney kurulumu (RISK_GATE ve doğrulayıcı turu yok)
bist-ask "<soru>" --verbose              # tam zarflar
bist-ask "<soru>" --model bist-ft2       # harness biçimi modelden (bilinmeyen model: --format)
bist-ask --replay <analysis_id>          # kayıtlı analizi tekrar oynat (model çağrılmaz)
```

Sunum ve canlı soru adımları, hazır soru-cevap örnekleri ve teslim eşlemesi: [docs/live_demo.md](docs/live_demo.md).

`<soru>` ve `<analysis_id>` yer tutucudur; kendi sorunuzla ve çıktıdaki kimlikle değiştirin.
Kurulum gerektirmeyen eşdeğeri: `python -m bist.harness.cli …`.

### Yerel arayüz: `bist-ui`

Aynı harness'in tarayıcı arayüzü (soru, canlı akış, sonuç ve kanıt; zarflar tıklanınca açılır).
Tamamen yereldir: sunucu yalnız `127.0.0.1`'e bağlanır, sayfa dışarıya istek yapmaz (CSP). Derlenmiş
ön yüz repoda (`src/bist/ui/static/`), çalıştırmak için node gerekmez. Ayrıntı:
[docs/ui_design.md](docs/ui_design.md).

```powershell
pip install -e ".[ui]"
bist-ui
```

Tarayıcıda `http://127.0.0.1:8765/` açılır (`bist-ui --port 8800 --no-browser`). Model listesi
Ollama'daki modellerden gelir; harness biçimi `bist.harness.models` eşlemesinden (biçimi tanımlı
olmayan model listede gösterilmez). Ön yüzü değiştirdikten sonra (node 22, bir kez `npm ci`):

```powershell
Set-Location ui; npm ci; npm run build; Set-Location ..
```

## 4. Veri hazırlığı (internet gerekir, bir kez)

Ham veri Git'e girmez (yalnız manifestler ve `data/reference/`); bu adımlar `data/raw/` altını üretir.

```powershell
python -m bist.pipeline.prices     # fiyatlar: 30 hisse + 4 sepet hissesi + XU100, XBANK, XUSIN
python -m bist.pipeline.actions    # temettü/bölünme listeleri
python -m bist.pipeline.evds check # EVDS3 seri kodlarını doğrula
python -m bist.pipeline.macro      # kur, TÜFE (EVDS3), Fed (FRED)
python -m bist.pipeline.quality    # kalite raporu -> data/processed
```

Mali tablolar KAP "Finansal Tablolar" sekmesinden **elle** indirilir (evren ve sepet hisseleri;
her dönem bir alt klasör, ör. `FinancialTable\2024_1\`). KAP'a otomatik istek atılmaz.
Ayrıntı: [docs/fundamentals.md](docs/fundamentals.md).

```powershell
python -m bist.pipeline.kap_import C:\Users\<kullanıcı>\Downloads\FinancialTable   # <kullanıcı>'yı değiştir
python -m bist.pipeline.kap_import   # yalnız data/raw/kap'ı yeniden ayrıştır
python -m bist.pipeline.quality      # içe aktarmadan sonra kalite raporunu yenile
```

## 5. Raporları yeniden üretme

```powershell
python research/build_reports.py   # -> research/reports/2026-09-10 (temiz çalışma ağacı ister)
```

Beş senaryo raporu (dönüş, sektör, takvim, temel veri tepkisi, makro) ve strateji karşılaştırması;
sayılar araç zarflarından, bayt bayt deterministik. Ayrıntı: [docs/research.md](docs/research.md).

## 6. İnce ayar verisi ve eğitim

```powershell
python finetune/build_data.py      # deterministik veri (seed 42) -> finetune/data, SHA manifest
python finetune/report_data.py     # veri raporu -> finetune/data/report.md
python finetune/pack_colab.py      # Colab paketi -> finetune/dist/bist_ft_bundle.zip
```

Eğitim Google Colab'de (`finetune/colab_train.ipynb`, QLoRA, T4). Adımlar ve şablon eşleşme testi:
[finetune/README.md](finetune/README.md); tasarım: [docs/finetune_design.md](docs/finetune_design.md).

## 7. Değerlendirme

Çıktılar `eval/results/<tarih>_<ad>/` (raw.jsonl + report.md). Tanımlar ve sonuçlar:
[docs/evaluation.md](docs/evaluation.md).

```powershell
python eval/run_harness_eval.py --out eval/results/<tarih>_ft            # hocanın soruları, bist-ft (C/D, TR/EN, 2 tekrar)
python eval/run_harness_eval.py --out eval/results/<tarih>_base --base   # aynısı temel modelle
python eval/run_harness_eval.py --suite test_v1 --out eval/results/<tarih>_test_ft --repeats 1   # ayrılmış test
python eval/run_step_eval.py --out eval/results/<tarih>_step             # ayrılmış test, adım düzeyi
python eval/run_open_eval.py --set eval/router_set_v3.jsonl --out eval/results/<tarih>_open_ft   # golden'sız uçtan uca
python eval/run_router_eval.py --set eval/router_set_v3.jsonl --out eval/results/<tarih>_router  # router (model yok)
python eval/run_memorization.py --out eval/results/<tarih>_mem --runs <koşu klasörleri>          # ezber ölçüsü
```

`<tarih>` ve `<koşu klasörleri>` yer tutucudur. Uzun koşular yarıda kalırsa `--resume`
(`run_step_eval`, `run_open_eval`); koşmadan rapor yeniden üretimi `--rebuild`.

## 8. Geliştirme

```powershell
ruff format . ; ruff check . ; pytest
```

Kurallar: [docs/conventions.md](docs/conventions.md). Mimari kuralı (çevrimdışı katmanlar ağ kodu
import edemez) `tests/test_architecture.py` ile denetlenir.

## Klasörler

```
src/bist/
  config.py      tarihler, evren, sepet hisseleri, peer grupları, benchmark, etiketler
  pipeline/      internetten indirme ve dondurma, KAP içe aktarma (yalnız veri hazırlığı)
  datastore/     çevrimdışı okuma, düzeltmeler, point-in-time ve analiz tarihi kilidi
  analytics/     saf hesap fonksiyonları
  tools/         deterministik analiz araçları (zarf, görünüm, şema, kanıt paketi)
  harness/       router, planlar, politika, motor, RISK_GATE, doğrulayıcı, günlük, Ollama, CLI
  ui/            bist-ui arka ucu (FastAPI, SSE) ve derlenmiş ön yüz (static/); çekirdek import etmez
ui/              bist-ui ön yüz kaynağı (Vite, React, Tailwind; Beautiful UI bileşenleri, MIT)
research/        senaryo raporları ve üretici
finetune/        FT verisi, bölümler, Colab notebook, şablon testi
eval/            soru setleri, golden, değerlendirme betikleri, sonuçlar
data/            raw/ (dondurulmuş; Git'te yalnız manifest), reference/ (elle), processed/
logs/            karar günlükleri (Git dışı)
docs/            mimari, kurallar, veri sözlüğü, araç ve harness belgeleri
tests/           pytest testleri
```

## Belgeler

- Mimari ve kurallar: [architecture](docs/architecture.md), [conventions](docs/conventions.md)
- Veri: [data_dictionary](docs/data_dictionary.md), [fundamentals](docs/fundamentals.md),
  [macro](docs/macro.md), [data_quality](docs/data_quality.md)
- Araçlar: [tools](docs/tools.md), [indicators](docs/indicators.md), [events](docs/events.md),
  [relative](docs/relative.md), [backtest](docs/backtest.md), [patterns](docs/patterns.md),
  [fundamental_change](docs/fundamental_change.md), [levels](docs/levels.md),
  [evidence](docs/evidence.md), [labels](docs/labels.md), [strategies](docs/strategies.md)
- Harness: [harness_design](docs/harness_design.md), [harness](docs/harness.md)
- Model ve değerlendirme: [finetune_design](docs/finetune_design.md),
  [evaluation](docs/evaluation.md), [research](docs/research.md), [coverage](docs/coverage.md),
  [final_report_outline](docs/final_report_outline.md)
