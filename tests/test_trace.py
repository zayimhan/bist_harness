"""İz kaydı dışa aktarma (bist.harness.trace, docs/trace_schema.md): şema, günlükle tutarlılık,
eski günlük ve Ollama kapalı durumu. Ollama çağrılmaz (sahte bilgi işlevi)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from bist import config
from bist.harness import cli, engine, trace
from bist.harness import log as hlog
from bist.harness.engine import Turn

ROOT = Path(__file__).resolve().parents[1]
NEEDED = [config.PRICE_DIR / "THYAO.parquet", config.MACRO_DIR / "usdtry.parquet"]
needs_data = pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")
PERIOD = {"start": "2024-01-01", "end": "2026-09-10"}
GGUF = "b24b15ccc23cb454e0ce7cbb3e157a1bb2dbd3618b66fef9483a72b97d024ecb"


class Model:
    model = "bist-ft2"
    run_options = {"tool_turns": {"temperature": 0, "seed": 42},
                   "answer_turn": {"temperature": 0, "seed": 42, "num_predict": 2048}}  # fmt: skip

    def __init__(self) -> None:
        args = {"ticker": "THYAO", "pattern": {"type": "weekday_effect"}, "in_sample": PERIOD}
        self.turns = iter([
            Turn(tool="test_weekday_pattern", arguments=args,
                 metrics={"started_at": "2026-11-30T10:00:00.000+00:00"}),
            Turn(text="Kısa cevap: x\nKanıt:\n- x\nUyarılar: —\nEtiket: WATCH",
                 metrics={"started_at": "2026-11-30T10:00:05.000+00:00"}),
        ])  # fmt: skip

    def act(self, messages, tools, state, ctx):
        return next(self.turns, None)


def fake_info(name):
    return {"ollama_digest": "d" * 64, "gguf_sha256": GGUF}


@needs_data
def test_trace_has_schema_and_matches_log(tmp_path):
    result = engine.run("THYAO'da salı günleri diğer günlerden farklı mı?", Model(), "D", "t",
                        "2026-09-10", fmt="harness_fmt_v3")  # fmt: skip
    aid = hlog.write(result, {"source": "test", "model": "bist-ft2"}, root=tmp_path)
    t = trace.export_trace(aid, tmp_path, fake_info, now="2026-11-30T10:01:00+00:00")
    assert trace.validate_trace(t) == []
    json.dumps(t, ensure_ascii=False)
    assert t["model"]["gguf_sha256"] == t["model"]["gguf_sha256_registry"] == GGUF
    assert (
        t["model"]["base_model"]["hf_revision"] and t["model"]["harness_format"] == "harness_fmt_v3"
    )
    assert t["ollama_options"]["source"] == "günlük"
    assert t["ollama_options"]["answer_turn"]["num_predict"] == 2048
    assert t["system_prompt"].startswith(result["messages"][0]["content"][:30])
    assert [x["started_at"] for x in t["turns"]] == ["2026-11-30T10:00:00.000+00:00",
                                                     "2026-11-30T10:00:05.000+00:00"]  # fmt: skip
    assert t["turns"][0]["output"]["tool_calls"][0]["function"]["name"] == "test_weekday_pattern"
    sources = [c["source"] for c in t["tool_calls"]]
    assert sources == ["harness", "model"]  # veri kalitesi (harness) + test (model)
    model_call = t["tool_calls"][1]
    assert model_call["envelope"]["tool"] == "test_weekday_pattern"
    timing = t["timing"]  # koşu ve araç çağrısı zamanları (UTC)
    assert timing["started_at"] <= model_call["started_at"] <= model_call["finished_at"]
    assert model_call["finished_at"] <= timing["finished_at"]
    assert all(c["started_at"] for c in t["tool_calls"])
    assert model_call["date_range"]["in_sample"] == PERIOD and model_call["date_range"]["as_of"]
    assert t["final_answer"]["delivered_by"] == result["delivered_by"]
    assert t["final_answer"]["model_output"] == result["model_output"]
    assert t["risk_gate"] == result["gate"] and t["label"] == result["gate"]["labels"]["primary"]
    assert t["data_manifests"] and all(m["manifest_sha256"] for m in t["data_manifests"])


def test_validate_reports_missing_and_wrong_types():
    problems = trace.validate_trace({"schema": 1})
    assert "tip: schema int (beklenen str)" in problems and "eksik: analysis_id" in problems


def test_legacy_log_and_ollama_down(tmp_path):
    """Eski günlük (delivered_by harness_template, model alanı yok) ve Ollama kapalı."""
    aid = "20261128-6d166e03"
    shutil.copytree(ROOT / "tests/fixtures/ui/logs_fmt_v2" / aid, tmp_path / aid)

    def down(name):
        raise ConnectionError("Ollama kapalı")

    t = trace.export_trace(aid, tmp_path, down)
    assert trace.validate_trace(t) == []
    assert t["final_answer"]["delivered_by"] == "harness"
    assert t["final_answer"]["delivered_reason"] == "template"
    assert t["timing"] == {"started_at": None, "finished_at": None}  # eski günlükte yok
    assert t["model"]["ollama_digest"] is None and "Ollama kapalı" in t["model"]["ollama_error"]
    assert t["ollama_options"]["source"].startswith("llm.DEFAULT_OPTIONS")


def test_cli_writes_trace_file(tmp_path, monkeypatch):
    aid = "20261128-6d166e03"
    shutil.copytree(ROOT / "tests/fixtures/ui/logs_fmt_v2" / aid, tmp_path / aid)
    monkeypatch.setattr(hlog, "LOGS", tmp_path)
    real = trace.export_trace
    monkeypatch.setattr(trace, "export_trace", lambda a: real(a, tmp_path, fake_info))
    out = tmp_path / "out.json"
    assert trace.main([aid, "--out", str(out)]) == 0
    assert trace.validate_trace(json.loads(out.read_text("utf-8"))) == []
    assert cli.HARNESS_LABEL  # CLI etiketi tanımlı (1b)
