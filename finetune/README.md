# Faz 5 — ince ayar (QLoRA, Colab) ve Ollama'ya yükleme

Tasarım: `docs/finetune_design.md`. Bu klasör: veri üretimi, bölümler, şablon testi, Colab notebook.

| Dosya | Görev |
|---|---|
| `splits.py` | Bölümler (eğitim/doğrulama/test) ve sızıntı denetimi |
| `build_data.py` | Deterministik veri üretimi (seed 42) → `data/*.jsonl`, `data/manifest.json` |
| `report_data.py` | Veri raporu → `data/report.md` |
| `pack_colab.py` | Colab paketi → `dist/bist_ft_bundle.zip`; `--v2` → `dist/bist_ft2_bundle.zip` (repo özel; Drive/Kaggle'dan okunur) |
| `colab_train.ipynb` | bist-ft: eğitim, doğrulama kaybı, checkpoint, GGUF q4_K_M, Modelfile (değiştirilmez) |
| `build_data_v2.py`, `report_data_v2.py` | bist-ft2 verisi → `data_v2/` (fmt_v3), `data_v2/report.md`, `data_v2/samples.md` |
| `notebooks_v2.py` | bist-ft2 notebook'larını üretir: `colab_train_v2.ipynb` (asıl), `kaggle_train_v2.ipynb` (yedek) |
| `check_template.py` | Şablon eşleşme testi (base veya `--model` ile FT; `--rows` ile eğitim verisi satırları) |
| `templates/` | Base GGUF Jinja şablonu ve Modelfile Go şablonu (değiştirilmez) |

# bist-ft (ilk model)

## 1. Veri (bilgisayarda)

```powershell
.venv\Scripts\Activate.ps1
python finetune/build_data.py
python finetune/report_data.py
python finetune/pack_colab.py
```

`data/report.md` bölüm/tür/dil/hata dağılımını, token uzunluklarını ve elenenleri verir.

## 2. Colab'da eğitim

1. Google Drive'da `MyDrive/bist_ft/` klasörünü aç, `finetune/dist/bist_ft_bundle.zip`'i yükle.
2. `finetune/colab_train.ipynb`'yi Colab'da aç (Dosya → Not defteri yükle).
3. Sol menü → 🔑 Secrets → `HF_TOKEN` ekle ve not defterine erişim ver. Token başka hiçbir yere
   yazılmaz (repo, `.env` kopyası, hücre çıktısı yok).
4. Çalışma zamanı türü: **T4 GPU**.
5. Hücreleri 1'den 12'ye sırayla çalıştır. Oturum koparsa 1–5'i yeniden çalıştır; 7. hücre son
   checkpoint'ten (Drive) devam eder.

Çıktılar `MyDrive/bist_ft/export/` altında: `bist-ft-qwen3-4b-q4_k_m.gguf` (~2,5 GB), `Modelfile`,
`run_info.json`, `loss_history.json`, `lora_adapter/`.

## 3. Bilgisayara indirme ve Ollama'ya yükleme

1. Drive'dan `export/` içindeki `bist-ft-qwen3-4b-q4_k_m.gguf` ve `Modelfile`'ı aynı klasöre indir
   (ör. `C:\models\bist-ft\`; bu klasör repo dışında olmalı, GGUF repoya girmez).
2. SHA-256'yı `run_info.json` ile karşılaştır:

```powershell
Get-FileHash C:\models\bist-ft\bist-ft-qwen3-4b-q4_k_m.gguf -Algorithm SHA256
```

3. Modeli oluştur (Modelfile `FROM ./…gguf` göreli yol kullanır; komutu o klasörde çalıştır):

```powershell
Set-Location C:\models\bist-ft
ollama create bist-ft -f Modelfile
```

4. Şablon ve ayarları denetle: `template source` base ile aynı olmalı (`gguf_chat_template`),
   parametreler temperature 0, top_k 1, seed 42, num_ctx 16384.

```powershell
ollama show bist-ft
ollama show bist-ft --parameters
```

## 4. Faz 7 öncesi şablon testi (FT modeliyle)

Eğitim öneki (HF render) = FT çıkarım öneki (Ollama render): render metni ve token sayısı
(`prompt_eval_count`) her karar noktasında birebir aynı olmalı. Repo klasöründe:

```powershell
python finetune/check_template.py --tokenizer Qwen/Qwen3-4B-Instruct-2507 --model bist-ft --out finetune/template_check_ft
```

Rapor `finetune/template_check_ft/report.json`; `"ok": true` değilse Faz 7'ye geçilmez.

# bist-ft2

Tasarım `docs/finetune_v2_design.md`. Eğitim ayarları bist-ft ile aynı (r 16, alpha 32, lr 2e-4,
2 epoch, etkin batch 16, cosine, ısınma %5, seed 42, max_seq_length 8192; en uzun örnek veri
raporunda). Tek fark kayıt sıklığı: doğrulama ve checkpoint her **20** adımda (bist-ft 25).
Kütüphane sürümleri bist-ft eğitimindekilere sabitlenir (`notebooks_v2.PINS`).

**Önemli:** eğitim T4'te tahmini **3,5–4 saat**. Ücretsiz Colab oturumu bu süre dolmadan
kapanabilir (boşta kalma, GPU kotası). Checkpoint'ler Drive'a yazıldığı için en çok ~20 adım
kaybolur; aşağıdaki "Kaldığı yerden devam" adımlarıyla sürer.

## 1. Paket (bilgisayarda)

```powershell
.venv\Scripts\Activate.ps1
python finetune/build_data_v2.py
python finetune/report_data_v2.py
python finetune/pack_colab.py --v2
```

Çıktı `finetune/dist/bist_ft2_bundle.zip` (+ `.sha256`). Veri zaten üretildiyse yalnız son komut.

## 2. Colab'da eğitim

1. Google Drive'da `MyDrive/bist_ft2/` klasörünü aç, `bist_ft2_bundle.zip`'i yükle.
2. `finetune/colab_train_v2.ipynb`'yi Colab'da aç (Dosya → Not defteri yükle).
3. 🔑 Secrets → `HF_TOKEN` (bist-ft'de eklediysen yalnız bu not defterine erişim ver).
4. Çalışma zamanı türü: **T4 GPU**.
5. Hücreleri 1. bölümden 13. bölüme sırayla çalıştır. 4. bölümde "bist-ft sürümlerinden farklı:
   yok" ve 5. bölümde tüm dosyalar `ok` görünmeli.

**Kaldığı yerden devam (oturum koparsa):** Çalışma zamanı → Yeniden bağlan → 1–7. bölümleri
sırayla çalıştır (7. bölüm kayıtlı checkpoint'leri, tamamlanan ve kalan adımı yazar) → 8. bölüm
son tam checkpoint'ten devam eder. Yarım yazılmış checkpoint `checkpoints/_incomplete/` altına
alınır, kullanılmaz. GPU kotası dolduysa birkaç saat sonra aynı adımlar ya da Kaggle (3).

Çıktılar `MyDrive/bist_ft2/export/`: `bist-ft2-qwen3-4b-q4_k_m.gguf` (~2,5 GB), `Modelfile`,
`run_info.json`, `loss_history.json`, `lora_adapter/`.

## 3. Yedek: Kaggle

1. Kaggle → Datasets → New Dataset (**Private**) → `bist_ft2_bundle.zip`'i yükle.
2. Kaggle → Code → New Notebook → File → Import Notebook → `finetune/kaggle_train_v2.ipynb`.
3. Add Input → yüklediğin dataset. Add-ons → Secrets → `HF_TOKEN` (bu notebook'a bağla).
4. Settings → Accelerator **GPU T4 x2**, Internet **on** (telefon doğrulaması gerekir).
5. **Save Version → Save & Run All (Commit)**: tarayıcı açık kalmadan en çok 12 saat çalışır.
   Bitince Output sekmesinden `bist_ft2/export/` dosyalarını indir.

Devam: yarıda kalan sürümün çıktısını (ya da Colab'daki Drive `checkpoints/` klasörünü yeni bir
dataset olarak) Add Input ile ekle; 3. bölüm checkpoint'leri kopyalar, 8. bölüm devam eder.

## 4. Bilgisayara indirme ve Ollama'ya yükleme

1. `export/` içindeki `bist-ft2-qwen3-4b-q4_k_m.gguf`, `Modelfile` ve `run_info.json`'ı
   `C:\models\bist-ft2\` klasörüne indir (repo dışında; GGUF repoya girmez). `loss_history.json`
   da aynı klasöre.
2. SHA-256'yı `run_info.json` → `files` ile karşılaştır:

```powershell
Get-FileHash C:\models\bist-ft2\bist-ft2-qwen3-4b-q4_k_m.gguf -Algorithm SHA256
```

3. Modelfile'ı kontrol et: `FROM ./bist-ft2-qwen3-4b-q4_k_m.gguf`, base'in Go şablonu `TEMPLATE`
   ve base ayarları (temperature 0, top_k 1, seed 42, num_ctx 16384, repeat_penalty 1, stop
   `<|im_start|>` / `<|im_end|>`). bist-ft Modelfile'ıyla yalnız `FROM` satırı farklı olmalı:

```powershell
Compare-Object (Get-Content C:\models\bist-ft\Modelfile) (Get-Content C:\models\bist-ft2\Modelfile)
```

4. Modeli oluştur (göreli `FROM` yolu için komut o klasörde çalışır):

```powershell
Set-Location C:\models\bist-ft2
ollama create bist-ft2 -f Modelfile
```

5. Şablon ve ayarları denetle (`template source` = `gguf_chat_template`, parametreler yukarıdaki):

```powershell
ollama show bist-ft2
ollama show bist-ft2 --parameters
```

## 5. Şablon testi (Faz 7 öncesi, bist-ft2)

Altın S1 konuşmaları (TR ve EN) ve bist-ft2 test bölümünden her alt tür × karar durumu × dil için
bir satır (fmt_v3); her karar noktasında HF render = Jinja render, Ollama token sayısı = HF = veri
`prompt_tokens`, eğitim öneki = çıkarım öneki. Repo klasöründe (Ollama açık olmalı):

```powershell
python finetune/check_template.py --tokenizer Qwen/Qwen3-4B-Instruct-2507 --model bist-ft2 --rows finetune/data_v2/test.jsonl --per-subtype 1 --out finetune/template_check_ft2
```

Rapor `finetune/template_check_ft2/report.json`; `"ok": true` değilse Faz 7 ölçümüne geçilmez.

## Notlar

- Ollama 0.40 çalışma anında GGUF'a gömülü Jinja şablonunu kullanır (Modelfile `TEMPLATE` verilse
  bile `ollama show` "template source: gguf_chat_template" der; 2026-11-25'te yerelde denendi). Bu
  yüzden notebook dışa aktarmadan önce GGUF şablonunu base GGUF Jinja şablonuyla değiştirir ve GGUF
  içinden okuyup bayt bayt doğrular; Modelfile ayrıca base'in Go şablonunu açıkça verir.
- Eğitim HF sohbet şablonuyla yapılır (base GGUF şablonu hedef turdan önce `<think>` ekler);
  notebook şablon özetini (`HF_TEMPLATE_SHA256`) denetler.
