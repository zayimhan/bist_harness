"""Model–biçim eşlemesi (bist.harness.models): tek tanım yeri, bilinmeyen model hata verir, bist-ft
ve base davranışı aynı (altın konuşmalar), bist-ft2 adıyla betikli koşu fmt_v3 üretir; bist-ask
eşlemeyi kullanır."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bist import config
from bist.harness import cli, engine, teacher
from bist.harness import format as fm
from bist.harness.llm import BASE_MODEL, DEFAULT_MODEL
from bist.harness.models import (
    MODEL_FORMATS,
    UnknownModelError,
    canonical,
    format_for,
    require_harness,
    resolve_format,
)

ROOT = Path(__file__).resolve().parents[1]
NEEDED = [config.PRICE_DIR / "THYAO.parquet", config.MACRO_DIR / "usdtry.parquet"]
needs_data = pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")


def test_mapping():
    assert format_for("bist-ft") == fm.FORMAT_V2
    assert format_for("bist-ft:latest") == fm.FORMAT_V2
    assert format_for("bist-ft2") == fm.FORMAT_V3
    assert format_for(BASE_MODEL) == fm.FORMAT_V2
    assert DEFAULT_MODEL in MODEL_FORMATS and canonical("x:latest") == "x"
    assert set(MODEL_FORMATS.values()) <= set(fm.FORMATS)


def test_unknown_model_is_an_error_not_a_default():
    with pytest.raises(UnknownModelError, match="--format"):
        format_for("qwen2.5:7b")
    assert resolve_format("qwen2.5:7b", fm.FORMAT_V2) == fm.FORMAT_V2  # elle verilen biçim
    with pytest.raises(ValueError):
        resolve_format("bist-ft", "harness_fmt_v9")
    with pytest.raises(ValueError, match="yalnız"):
        resolve_format("bist-ft2", fm.FORMAT_V2)  # bist-ft2 fmt_v3 dışında koşmaz
    assert resolve_format("bist-ft2:latest", fm.FORMAT_V3) == fm.FORMAT_V3
    with pytest.raises(ValueError):
        require_harness("bist-ft2")
    require_harness("bist-ft")


def _scenario(sid: str = "S2", lang: str = "tr") -> dict:
    """Öğretmen senaryosu + sorusu (test_harness_format ile aynı kaynaklar)."""
    teacher_path, questions_path = {
        "tr": ("eval/teacher/teacher_v1.jsonl", "eval/questions/sample_v2.jsonl"),
        "en": ("eval/teacher/teacher_v1_en.jsonl", "eval/questions/sample_v2_en.jsonl"),
    }[lang]
    lines = (ROOT / questions_path).read_text("utf-8").splitlines()
    questions = {d["id"]: d["question"] for d in map(json.loads, lines)}
    rows = [json.loads(x) for x in (ROOT / teacher_path).read_text("utf-8").splitlines() if x]
    row = next(r for r in rows if r["id"] == sid)
    return {**row, "question": questions[row["ref"]]}


@needs_data
@pytest.mark.parametrize("model", [DEFAULT_MODEL, BASE_MODEL])
def test_bist_ft_and_base_conversations_unchanged(model):
    """Eşlemeden gelen biçimle (fmt_v2) öğretmen konuşması altın dosyayla birebir aynı."""
    for lang, folder in (("tr", "harness_fmt_v2"), ("en", "harness_fmt_v2_en")):
        conv = teacher.run(_scenario("S2", lang), fmt=format_for(model))
        public = json.loads(json.dumps({k: v for k, v in conv.items() if not k.startswith("_")},
                                       ensure_ascii=False))  # fmt: skip
        golden = json.loads((ROOT / "tests/golden" / folder / "S2.json").read_text("utf-8"))
        assert public == golden


@needs_data
def test_scripted_run_named_bist_ft2_produces_fmt_v3():
    scenario = _scenario("S2", "en")
    model = teacher.ScriptedModel(scenario)
    model.model = "bist-ft2"
    result = engine.run(scenario["question"], model, "D", "t", fmt=format_for(model.model))
    assert result["format"] == fm.FORMAT_V3 and result["model"] == "bist-ft2"
    states = [m["content"] for m in result["messages"] if m["role"] == "user"]
    assert any("Pattern:" in text for text in states)  # fmt_v3 "Sorudan" satırı
    v2 = engine.run(scenario["question"], teacher.ScriptedModel(_scenario("S2", "en")), "D", "t",
                    fmt=format_for("bist-ft"))  # fmt: skip
    assert not any("Pattern:" in m["content"] for m in v2["messages"] if m["role"] == "user")


def test_cli_uses_mapping(monkeypatch, capsys):
    seen = {}

    def fake_run(question, model, setup, run_id, as_of, fmt):
        seen["fmt"] = fmt
        raise KeyboardInterrupt  # koşuyu burada kes (günlük yazılmaz)

    monkeypatch.setattr(cli, "check_ollama", lambda name: None)
    monkeypatch.setattr(cli, "OllamaModel", lambda name: type("M", (), {"model": name})())
    monkeypatch.setattr(cli.engine, "run", fake_run)
    assert cli.main(["soru", "--model", "bist-ft2"]) == cli.EXIT_CANCELLED
    assert seen["fmt"] == fm.FORMAT_V3
    assert cli.main(["soru"]) == cli.EXIT_CANCELLED and seen["fmt"] == fm.FORMAT_V2
    assert cli.main(["soru", "--model", "qwen2.5:7b"]) == cli.EXIT_ENVIRONMENT
    assert "--format" in capsys.readouterr().out
    assert cli.main(["soru", "--model", "qwen2.5:7b", "--format", fm.FORMAT_V2]) == (
        cli.EXIT_CANCELLED
    )
