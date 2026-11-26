# Faz 5 — ince ayar (QLoRA, Colab) ve Ollama'ya yükleme

Tasarım: `docs/finetune_design.md`. Bu klasör: veri üretimi, bölümler, şablon testi, Colab notebook.

| Dosya | Görev |
|---|---|
| `splits.py` | Bölümler (eğitim/doğrulama/test) ve sızıntı denetimi |
| `build_data.py` | Deterministik veri üretimi (seed 42) → `data/*.jsonl`, `data/manifest.json` |
| `report_data.py` | Veri raporu → `data/report.md` |
| `pack_colab.py` | Colab paketi → `dist/bist_ft_bundle.zip` (repo özel; Drive'dan okunur) |
| `colab_train.ipynb` | Eğitim, doğrulama kaybı, checkpoint, GGUF q4_K_M, Modelfile |
| `check_template.py` | Şablon eşleşme testi (base veya `--model` ile FT) |
| `templates/` | Base GGUF Jinja şablonu ve Modelfile Go şablonu (değiştirilmez) |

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

## Notlar

- Ollama 0.40 çalışma anında GGUF'a gömülü Jinja şablonunu kullanır (Modelfile `TEMPLATE` verilse
  bile `ollama show` "template source: gguf_chat_template" der; 2026-11-25'te yerelde denendi). Bu
  yüzden notebook dışa aktarmadan önce GGUF şablonunu base GGUF Jinja şablonuyla değiştirir ve GGUF
  içinden okuyup bayt bayt doğrular; Modelfile ayrıca base'in Go şablonunu açıkça verir.
- Eğitim HF sohbet şablonuyla yapılır (base GGUF şablonu hedef turdan önce `<think>` ekler);
  notebook şablon özetini (`HF_TEMPLATE_SHA256`) denetler.
