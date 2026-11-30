"""Teslim paketi (bist.submission, docs/submission.md): ekler ve SHA-256'ları, LoRA adaptörü,
bilgi tabanı envanteri (vektör RAG yok), model kökeni. Ollama çağrılmaz."""

from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

import pytest

from bist import submission as sb

ROOT = Path(__file__).resolve().parents[1]
GGUF = "b24b15ccc23cb454e0ce7cbb3e157a1bb2dbd3618b66fef9483a72b97d024ecb"
needs_models = pytest.mark.skipif(
    not Path(json.loads(sb.SPEC.read_text("utf-8"))["model_dirs"]["bist-ft2"]).exists(),
    reason="model klasörü yok (C:/models/bist_ft2)",
)


@needs_models
def test_build_submission(tmp_path):
    lora = tmp_path / "lora_adapter"
    lora.mkdir()
    (lora / "adapter_model.safetensors").write_bytes(b"weights")
    (lora / "adapter_config.json").write_text("{}", "utf-8")
    out = tmp_path / "out"
    info = {"gguf_sha256": GGUF, "ollama_digest": "d" * 64}
    sub = sb.build("bist-ft2", lora, out, allow_dirty=True, ollama_info=lambda m: info)
    assert json.loads((out / "submission.json").read_text("utf-8")) == sub
    for item in sub["attachments"]:  # manifestteki her ekin SHA-256'sı doğru
        path = out / item["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"], item["path"]
        assert path.stat().st_size == item["bytes"]
    roles = {a["role"] for a in sub["attachments"]}
    if (ROOT / "report" / "final_report.pdf").exists():  # final rapor pakette
        assert (out / "attachments/report/final_report.pdf").exists() and "report" in roles
    if (ROOT / "traces" / "README.md").exists():  # özet paketin traces/ klasöründe
        assert (out / "attachments/traces/README.md").exists() and "trace_index" in roles
    assert {"source_code", "fine_tuning", "fine_tuning_config", "lora_adapter", "knowledge_base",
            "knowledge_base_documents"} <= roles  # fmt: skip
    model = sub["model"]
    assert model["gguf_sha256"] == model["gguf_sha256_ollama"] == GGUF
    assert model["harness_format"] == "harness_fmt_v3" and "q4_K_M" in model["inference"]
    assert (
        model["base_model"]["hf_revision"] and "save_pretrained_gguf" in model["conversion_chain"]
    )
    lora_info = model["lora_adapter"]
    assert lora_info["adapter_model_sha256"] == hashlib.sha256(b"weights").hexdigest()
    assert sub["fine_tuning"]["hyperparameters"]["r"] == 16
    selection = sub["model_selection"]  # paket bist-ft2 ile (deney) üretildi: seçilen model değil
    assert (
        selection["selected_model"] == "bist-ft" and selection["package_model_is_selected"] is False
    )
    assert "K1–K9" in selection["rule"] and "docs/evaluation.md" in selection["evidence"][0]
    assert sub["rag"]["used"] is False and "vektör" in sub["rag"]["reason"]
    with zipfile.ZipFile(out / "attachments/fine_tuning_bist-ft2.zip") as z:
        names = set(z.namelist())
    assert {"finetune/data_v2/train.jsonl", "model_dir/run_info.json"} <= names
    config = json.loads((out / "attachments/fine_tuning_config_bist-ft2.json").read_text("utf-8"))
    assert config["hyperparameters"]["r"] == 16 and config["lora_adapter_config"] == {}
    kb = json.loads((out / "attachments/knowledge_base.json").read_text("utf-8"))
    with zipfile.ZipFile(out / kb["documents_archive"]) as z:
        archived = set(z.namelist())
    assert "data/reference/policy_rate_decisions.csv" in archived and "docs/tools.md" in archived
    assert kb["type"].startswith("araç tabanlı")
    assert set(kb["datasets"]) == {"prices", "actions", "macro", "kap"}
    assert all(d["manifest_sha256"] for d in kb["datasets"].values())
    tables = {t["path"] for t in kb["reference_tables"]}
    assert "data/reference/policy_rate_decisions.csv" in tables and kb["peer_groups"]
