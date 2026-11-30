# Sunum: hazır soru-cevap örnekleri ve canlı soru (2026-11-30)

Hocanın sunum duyurusuna göre: (1) beş senaryonun önceden çalıştırılmış soru-cevap örnekleri ve
iz kayıtları, (2) sınıfta canlı bir soru, (3) akademik dürüstlük, (4) teslim paketi.

## 1. Hazır soru-cevap örnekleri

- `traces/README.md`: 20 koşunun tablosu (senaryo, dil, tekrar, etiket, delivered_by, süre, araç
  çağrıları), **her senaryo ve dil için soru-cevap örneği** (soru, model ve sürümü, temperature/
  top_k/seed, zaman damgaları, araç çağrıları ve parametreleri, tarih aralıkları, nihai yanıt),
  tekrarlar arası ve koşular arası farklar. Üretim: `python eval/make_traces_readme.py
  eval/results/2026-11-30_rehearsal_ft_h4 --prev eval/results/2026-11-30_rehearsal_ft`.
- `traces/<analysis_id>.json`: tam iz kaydı (bist_trace_v1, docs/trace_schema.md): model adı,
  Ollama digest, GGUF ve LoRA SHA-256, temel model revizyonu; sistem ve kullanıcı istemi; her tur
  ve zaman damgası; her araç çağrısı, parametreleri, tarih aralığı, çalışma zamanı ve tam çıktısı;
  doğrulama, RISK_GATE, nihai yanıt ve kaynağı (`delivered_by`); Ollama seçenekleri (temperature 0,
  seed 42); veri manifestleri. Yirmi kaydın hepsi bu alanların tamamını içerir (şema denetimi).
- Model bist-ft, harness 4142c31, kurulum D; 20/20 yanıt model cevabı.

## 2. Canlı soru (sınıfta, internetsiz)

Hazırlık (sunumdan önce, bir kez):

```powershell
.venv\Scripts\Activate.ps1
ollama list
```

`bist-ft` listede olmalı. Ollama kapalıysa:

```powershell
ollama serve
```

Ekran kartını kontrol etmek için (2026-11-30'da sürücü bir kez düştü; "GPU is lost" görülürse
bilgisayarı yeniden başlat):

```powershell
nvidia-smi
```

Modeli ısıtmak için (ilk yükleme 10–30 sn sürebilir):

```powershell
bist-ask "THYAO'da cuma etkisi var mı?"
```

Canlı soru (soruyu hocanın metniyle değiştir; analiz tarihi farklıysa `--as-of` ver):

```powershell
bist-ask "<hocanın sorusu>"
```

```powershell
bist-ask "<hocanın sorusu>" --as-of 2026-06-30
```

Çıktıda soru türü, durumlar, araç çağrıları, nihai yanıt ve `analysis_id` görünür. Teslim edilen metin
harness şablonuysa başında "[Harness şablonu: model çıktısı değildir]" yazar. İz kaydını göstermek
için (`<analysis_id>` yerine çıktıdaki kimliği yaz):

```powershell
bist-export-trace <analysis_id>
```

İz kaydı `traces/<analysis_id>.json`'a yazılır. Zarfları yeniden üretmek (model çağrılmaz):

```powershell
bist-ask --replay <analysis_id>
```

Süre: provada bir soru 6–55 sn sürdü (`traces/README.md`); Ollama istek zaman aşımı 300 sn, bir
yeniden deneme.

## 3. Akademik dürüstlük

Sabit soru→cevap eşlemesi yok (`tests/test_integrity.py`: kaynakta soru metni/kimliği/altın dosya
yolu yok; çalışma zamanında eval/finetune/tests açılmaz). Harness şablonu model çıktısı gibi
sunulmaz (`delivered_by`, CLI etiketi). Araç çıktısında olmayan sayı içeren yanıt hiçbir kurulumda
teslim edilmez. Ayrıntı: docs/integrity.md.

## 4. Teslim paketi

```powershell
bist-build-submission --model bist-ft --lora C:\models\bist-ft\lora_adapter
```

Çıktı `submission/out/` (docs/submission.md). Duyurunun maddeleriyle eşleme:

| Duyuru maddesi | Paketteki karşılığı |
|---|---|
| Python kaynak kodları (araç tanımları, harness, çalıştırma scriptleri) | `attachments/source_<commit>.zip` (git archive) |
| İnce ayar dosyası (eğitim verisi, yapılandırma, hiperparametreler; JSON/JSONL) | `attachments/fine_tuning_bist-ft.zip` (train/val/test jsonl, manifest, notebook, run_info), `attachments/fine_tuning_config_bist-ft.json` |
| Model ağırlıkları: yalnız LoRA adaptörü (safetensors); temel modelin adı, sürümü, indirme kaynağı; adaptör SHA-256 | `attachments/lora_adapter_bist-ft.zip`; `submission.json` → `model.base_model` (Qwen/Qwen3-4B-Instruct-2507, HF revizyon, kaynak URL) ve `model.lora_adapter.adapter_model_sha256` |
| RAG dosyası: bilgi tabanı belgeleri ve kaynak meta verileri (JSON) | `attachments/knowledge_base.json` (vektör RAG yok: araç tabanlı bilgi tabanı envanteri), `attachments/knowledge_base_documents.zip` |
| İz kayıtları: beş senaryonun tüm soru-cevap kayıtları (JSON) | `attachments/traces/*.json` (20) ve `attachments/traces/README.md` |
| (ek) Final teknik rapor | `attachments/report/final_report.{pdf,html,md}` |
