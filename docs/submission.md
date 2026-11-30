# Teslim paketi: `bist-build-submission` (2026-11-30)

```powershell
bist-build-submission --model bist-ft --lora C:\yol\lora_adapter
```

`C:\yol\lora_adapter` yer tutucudur; Drive'dan indirdiğin `export/lora_adapter` klasörünün yoluyla
değiştir. Komut commit'lenmemiş değişiklik varsa durur (`--allow-dirty` yalnız deneme için).
Girdi `submission/spec.json`, kod `src/bist/submission.py`, test `tests/test_submission.py`.
Çıktı `submission/out/` (Git dışı):

| Dosya | İçerik |
|---|---|
| `submission.json` | Şema `bist_submission_v1`: proje, oluşturma zamanı, analiz tarihi, **model seçim kuralı ve sonucu** (`model_selection`: seçilen model bist-ft, kural, sonuç, docs/evaluation.md bağlantıları; paket başka modelden üretilirse `package_model_is_selected: false`), git commit (ve kirli ağaç bayrağı), model, ince ayar, RAG açıklaması, iz kayıtları, **her ekin yolu, rolü, boyutu ve SHA-256'sı** |
| `attachments/source_<commit>.zip` | Kaynak kod: `git archive HEAD` (commit'teki ağaç) |
| `attachments/fine_tuning_<model>.zip` | Eğitim/doğrulama/test jsonl, veri manifesti ve raporu, eğitim notebook'u (Colab + Kaggle), notebook üreticisi, veri üreticisi, paketleyici, FT şablon testi raporu, tasarım belgesi; model klasöründen `run_info.json` (hiperparametreler, sürümler, en iyi checkpoint, GGUF SHA-256), `loss_history.json`, `Modelfile` |
| `attachments/fine_tuning_config_<model>.json` | İnce ayar yapılandırması ayrı JSON olarak: yöntem, temel model (ad, revizyon, kaynak), hiperparametreler, sürümler, en iyi checkpoint, son doğrulama, veri manifesti, LoRA `adapter_config.json`, notebook, dönüşüm zinciri |
| `attachments/lora_adapter_<model>.zip` | PEFT LoRA adaptörü; `submission.json` → `model.lora_adapter.adapter_model_sha256` |
| `attachments/knowledge_base.json` | Bilgi tabanı envanteri (aşağıda) |
| `attachments/knowledge_base_documents.zip` | Bilgi tabanı belgeleri: envanterdeki referans tablolar, sözlükler ve docs (her birinin SHA-256'sı `knowledge_base.json`'da; `documents_archive` bu zip'i gösterir) |
| `attachments/traces/README.md` | İz kayıtlarının özeti (`traces/README.md`: senaryo, etiket, delivered_by, süre, tekrar farkları, koşular arası karşılaştırma); rol `trace_index` |
| `attachments/report/final_report.{pdf,html,md}` | Final teknik rapor (İngilizce; `python docs/report/build_report.py`), rol `report` |
| `attachments/traces/*.json` | `traces/` altındaki iz kayıtları (`bist-export-trace`, docs/trace_schema.md) |

**Model alanı:** ad, harness biçimi, çıkarım (Ollama, **GGUF q4_K_M**), GGUF SHA-256 (köken
tablosu) ve Ollama'dan okunan aynı değer, Ollama digest'i, **dönüşüm zinciri** (notebook bölümü:
Unsloth `save_pretrained_gguf` q4_k_m, GGUF sohbet şablonunun base şablonla değiştirilip
doğrulanması, Modelfile), temel model (ad, HF revizyon hash'i, indirme kaynağı, lisans, revizyon
notu) ve LoRA adaptörü. GGUF dosyası (~2,5 GB) eklenmez; SHA-256'sıyla tanımlanır.

**RAG:** sistem vektör tabanlı RAG kullanmaz (`rag.used: false`). Model bilgiye yalnız
deterministik araçlarla erişir; araçlar dondurulmuş, SHA-256 manifestli yerel veriyi analiz tarihine
göre okur ve her sayı bir araç zarfından gelir. `knowledge_base.json` bu yüzden bir dizin değil,
araçların dayandığı bilginin envanteridir: veri kaynakları (yöntem, URL kalıbı, kaynak adları,
tarih aralığı, indirme zamanı, manifest ve dosya SHA-256'ları), as_of kuralı, evren, sepet
hisseleri, peer grupları ve benchmark'lar, makro seri kodları, referans tablolar
(corporate_actions, policy_rate_decisions, ias29, kap_items, model_provenance) ve sözlükler/belgeler
(SHA-256'larıyla). Bu yorumun ders kapsamında kabulü hocaya teyit ettirilecek.

**Teslim modeli (2026-11-30):** bist-ft (`submission/spec.json` → `model_selection`; `--model`
verilmezse bu). bist-ft2 deneydir, adaptörü pakete girmez (SHA-256 docs/finetune_v2_design.md §9).
