# İz kaydı şeması `bist_trace_v1` (2026-11-30)

```powershell
bist-export-trace <analysis_id>                 # traces/<analysis_id>.json
bist-export-trace <analysis_id> --out yol.json
```

`<analysis_id>` yer tutucudur; `bist-ask` çıktısındaki ya da `logs/` altındaki kimlikle değiştir.
Kaynak `logs/<analysis_id>/` (log.json, messages.json, envelopes/); model kökeni
`data/reference/model_provenance.json` ve yerel Ollama. Kod `src/bist/harness/trace.py`
(`SCHEMA`, `validate_trace`); test `tests/test_trace.py` (şema, alanların günlükle tutarlılığı,
eski günlük, Ollama kapalı).

| Alan | İçerik |
|---|---|
| `schema` | `"bist_trace_v1"` |
| `analysis_id`, `exported_at` | kimlik; dışa aktarma zamanı (UTC) |
| `model.name` | Ollama model adı (`:latest` atılır) |
| `model.harness_format` | harness_fmt_v1/v2/v3 (koşunun biçimi) |
| `model.ollama_digest` | `ollama list` digest'i (dışa aktarma anında) |
| `model.gguf_sha256` | Ollama modelfile'ındaki GGUF blob'unun SHA-256'sı (= GGUF dosyası) |
| `model.gguf_sha256_registry` | köken tablosundaki GGUF SHA-256 (eğitim run_info.json); `gguf_sha256` ile aynı olmalı |
| `model.lora_adapter_sha256` | `adapter_model.safetensors` SHA-256 (köken tablosundan; verilmediyse null) |
| `model.provenance` | köken tablosu kaydı: tür, eğitim belgesi/notebook/veri, GGUF dönüşüm zinciri |
| `model.base_model` | temel model adı, HF revizyon hash'i, indirme kaynağı, lisans, revizyon notu |
| `model.ollama_error` | Ollama okunamadıysa neden (o zaman digest ve gguf_sha256 null) |
| `harness.system_version`, `procedural_version`, `commit`, `setup`, `as_of`, `lang` | harness sürümü (istem sürümü; planlar/politika/doğrulayıcı/biçim/istem dosyalarının SHA-256'sı), koşudaki git commit'i, kurulum (C/D), analiz tarihi, dil |
| `timing.started_at`, `finished_at` | koşunun başlangıç ve bitiş zamanı (UTC, milisaniye; günlükte `timing`, 2026-11-30 öncesi günlükte null) |
| `ollama_options.tool_turns`, `answer_turn`, `source` | temperature, top_k, seed, num_ctx, num_gpu; cevap turunda num_predict. `source`: "günlük" (2026-11-30 sonrası koşular `model_options` kaydeder) ya da varsayılandan (eski günlük) |
| `system_prompt`, `question`, `route` | tam sistem istemi (analiz tarihi yerleşik), kullanıcı sorusu, router sonucu |
| `turns[]` | model turu başına: `n`, `state`, `started_at` (UTC; 2026-11-30 öncesi günlükte null), `context_messages` (modele giden mesajlar = `messages[:context_messages]`), `tools_offered`, `output` (modelin çıktısı: araç çağrısı ya da metin), `metrics` (token sayıları, süreler) |
| `messages[]` | modele giden tam mesaj dizisi (sistem, soru, harness ve araç mesajları, model turları, [DÜZELT]) |
| `tool_calls[]` | `source` (harness / model), `state`, `tool`, `arguments` (çalıştırılan; as_of harness'in), `model_arguments`, `date_range` (start/end/as_of/in_sample/out_of_sample), `eid`, `code` (çalıştırılmadıysa ENTITY_MISMATCH vb.), `harness_normalized`, `started_at`/`finished_at` (aracın çalışma zamanı, UTC; çalıştırılmadıysa null, zamanı modelin turundadır), `envelope` (tam araç çıktısı; çalıştırılmadıysa null) |
| `validations[]`, `corrections[]` | cevap başına doğrulayıcı sonucu (ok, hard, soft, label, info); [DÜZELT] mesajları |
| `risk_gate`, `label` | RISK_GATE kararı (gate, izin verilen/yasak etiketler, gerekçeler, zorunlu uyarılar); birincil etiket |
| `final_answer` | `delivered` (teslim edilen), `delivered_by` (harness / model), `delivered_reason` (template / validator_fallback / cancelled / null), `model_output` (modelin son metni), `harness_notes` |
| `human_review` | PENDING / REQUIRED ya da insan kararı (`log.add_review`) |
| `data_manifests[]`, `data_fingerprint` | zarfların kaynak dosyaları: veri kümesi, anahtar, manifest SHA-256; hepsinin özeti |

Eski günlükler: `delivered_by` harness_template / validator_fallback / cancelled ise
`harness` + neden olarak verilir; `model_output` yoksa `final`.
