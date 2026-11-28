"""bist-ask CLI: çıktı bölümleri, replay ve Ollama kapalıyken açıklayıcı hata (Ollama çağrılmaz)."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from bist import config
from bist.harness import cli, teacher
from bist.harness import log as hlog

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from test_harness_format import scenario_by_id  # noqa: E402

NEEDED = [config.MACRO_DIR / "usdtry.parquet", config.PRICE_DIR / "THYAO.parquet"]
needs_data = pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")


class FakeModel:
    """Öğretmen betiği; OllamaModel yerine (model adı günlüğe yazılır)."""

    def __init__(self, scenario: dict, name: str) -> None:
        self.inner = teacher.ScriptedModel(scenario)
        self.model = name

    def act(self, messages, tools, state, ctx):
        return self.inner.act(messages, tools, state, ctx)


@pytest.fixture
def scripted(monkeypatch, tmp_path):
    scenario = scenario_by_id("S2", "tr")
    monkeypatch.setattr(cli, "check_ollama", lambda name: None)
    monkeypatch.setattr(cli, "OllamaModel", lambda name: FakeModel(scenario, name))
    monkeypatch.setattr(hlog, "LOGS", tmp_path)
    return scenario


@needs_data
def test_ask_prints_route_calls_answer_and_analysis_id(scripted, capsys):
    assert cli.main([scripted["question"]]) == cli.EXIT_OK
    out = capsys.readouterr().out
    for part in ("Router", "Tür: weekday_pattern", "Dil: tr", "Hisseler: THYAO",
                 "▸ RUN_BACKTEST", "→ test_weekday_pattern(", "Araç çağrıları",
                 "check_data_quality (harness)", "RISK_GATE:", "Doğrulayıcı 1: geçti",
                 "Cevap", "Etiket:", "Model: bist-ft", "Kurulum: D", "analysis_id:"):  # fmt: skip
        assert part in out, part
    assert '"eid"' not in out  # zarflar yalnız --verbose ile


@needs_data
def test_verbose_and_base_and_replay(scripted, capsys, tmp_path):
    assert cli.main([scripted["question"], "--verbose", "--base", "--setup", "C"]) == 0
    out = capsys.readouterr().out
    assert "Zarflar (tam)" in out and '"tool": "test_weekday_pattern"' in out
    assert f"Model: {cli.BASE_MODEL}" in out and "Kurulum: C" in out
    aid = out.split("analysis_id: ")[1].split()[0]
    assert cli.main(["--replay", aid]) == cli.EXIT_OK
    replay = capsys.readouterr().out
    assert "AYNI (replay_ok)" in replay and scripted["question"] in replay


def test_unknown_replay_id(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(hlog, "LOGS", tmp_path)
    assert cli.main(["--replay", "20990101-deadbeef"]) == cli.EXIT_ENVIRONMENT
    assert "Kayıtlı analiz yok" in capsys.readouterr().out


def test_ollama_down_gives_start_instructions(monkeypatch, capsys):
    import ollama

    class Down:
        def __init__(self, **kwargs):
            pass

        def list(self):
            raise ConnectionError("Failed to connect to Ollama")

    monkeypatch.setattr(ollama, "Client", Down)
    assert cli.main(["THYAO'da cuma etkisi var mı?"]) == cli.EXIT_ENVIRONMENT
    out = capsys.readouterr().out
    assert "Ollama sunucusuna bağlanılamadı" in out and "ollama serve" in out


def test_missing_model_gives_install_instructions(monkeypatch, capsys):
    import ollama

    class Up:
        def __init__(self, **kwargs):
            pass

        def list(self):
            return SimpleNamespace(models=[SimpleNamespace(model="qwen3:4b")])

    monkeypatch.setattr(ollama, "Client", Up)
    assert cli.main(["THYAO'da cuma etkisi var mı?"]) == cli.EXIT_ENVIRONMENT
    assert "ollama create bist-ft -f Modelfile" in capsys.readouterr().out
    assert cli.main(["x", "--base"]) == cli.EXIT_ENVIRONMENT
    assert f"ollama pull {cli.BASE_MODEL}" in capsys.readouterr().out


def test_question_or_replay_required():
    with pytest.raises(SystemExit):
        cli.main([])
