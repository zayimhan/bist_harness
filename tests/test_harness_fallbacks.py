"""A1 (cevap turu sınırı, iptal) ve A2 (deterministik başarısızlık cevabı); docs/harness.md.

Betikli model ve sahte Ollama istemcisi; Ollama çağrılmaz. Sorular tarama turu cümleleri değildir.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from bist import config
from bist.harness import cli, engine
from bist.harness import log as hlog
from bist.harness import templates as tpl
from bist.harness.engine import Turn
from bist.harness.router import route

NEEDED = [config.PRICE_DIR / "THYAO.parquet", config.MACRO_DIR / "usdtry.parquet"]
needs_data = pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")
QUESTION = "THYAO'da salı günleri diğer günlerden farklı mı?"  # weekday_effect beklenir
PERIOD = {"start": "2024-01-01", "end": "2026-09-10"}
WRONG = {"ticker": "THYAO", "pattern": {"type": "week_sequence", "signs": "DDDUU"},
         "in_sample": PERIOD}  # fmt: skip


class Scripted:
    def __init__(self, turns, name: str = "scripted") -> None:
        self.turns = iter(turns)
        self.model = name

    def act(self, messages, tools, state, ctx):
        item = next(self.turns, None)
        if isinstance(item, BaseException):
            raise item
        return item


def weekday(**arguments) -> Turn:
    return Turn(tool="test_weekday_pattern", arguments={**WRONG, **arguments})


# --- A1: Ollama istemcisi -------------------------------------------------------------------
class Client:
    def __init__(self, done_reason: str = "stop", fail: bool = False) -> None:
        self.done_reason, self.fail, self.calls, self.options = done_reason, fail, 0, None

    def chat(self, **kwargs):
        self.calls += 1
        self.options = kwargs["options"]
        if self.fail:
            raise TimeoutError("read timed out")
        message = SimpleNamespace(content="Kısa cevap: …", tool_calls=None)
        return SimpleNamespace(message=message, prompt_eval_count=1, eval_count=2048,
                               eval_duration=0, total_duration=0,
                               done_reason=self.done_reason)  # fmt: skip


def answer_model(client: Client):
    pytest.importorskip("ollama")
    from bist.harness.llm import ANSWER_NUM_PREDICT, OllamaModel  # noqa: PLC0415

    model = OllamaModel("bist-ft")
    model.answer_client = client
    return model, ANSWER_NUM_PREDICT


def test_answer_turn_has_num_predict_and_flags_length():
    client = Client(done_reason="length")
    model, limit = answer_model(client)
    turn = model.act([], (), "GENERATE_EXPLANATION", None)
    assert client.options["num_predict"] == limit == 2048
    assert turn.metrics["truncated"] is True


def test_answer_timeout_is_not_retried():
    client = Client(fail=True)
    model, _ = answer_model(client)
    turn = model.act([], (), "GENERATE_EXPLANATION", None)
    assert client.calls == 1 and turn.text == "" and turn.metrics["truncated"]


def test_tool_turns_have_no_num_predict():
    pytest.importorskip("ollama")
    from bist.harness.llm import OllamaModel  # noqa: PLC0415

    client = Client()
    model = OllamaModel("bist-ft")
    model.client = client
    model.act([], (), "RUN_BACKTEST", None)
    assert "num_predict" not in client.options


# --- A2: şablon cevap -------------------------------------------------------------------------
@needs_data
def test_failed_state_answer_comes_from_template():
    turns = [weekday(), weekday(), Turn(text="Kısa cevap: model metni çelişiyor.")]
    result = engine.run(QUESTION, Scripted(turns), "D", "t", "2026-09-10")
    assert result["failed_states"] == ["RUN_BACKTEST"]
    assert result["delivered_by"] == "harness" and result["delivered_reason"] == "template"
    assert result["answers"] == ["Kısa cevap: model metni çelişiyor."]  # günlükte kalır
    assert result["model_output"] == "Kısa cevap: model metni çelişiyor."
    text = result["delivered"]
    assert text.startswith(
        "Kısa cevap: Analiz tamamlanamadı: sorudaki istek (takvim örüntüsü; THYAO"
    )
    assert 'pattern={"type": "weekday_effect"}' in text
    assert "test_weekday_pattern çalıştırılmadı (ENTITY_MISMATCH)" in text
    assert "çalıştırılmadı (REPEATED_ARGUMENTS)" in text and "düzeltmeye uymadı" in text
    assert text.splitlines()[-1] == "Etiket: ANALYSIS_UNSAFE"
    assert result["human_review"] == "REQUIRED"
    shown = cli.report(result, "x", 1.0, False)
    assert cli.HARNESS_LABEL in shown  # CLI'da görünür etiket


@needs_data
def test_template_in_english_and_without_calls():
    r = route("Is there a Tuesday effect in THYAO?", "2026-09-10")
    expected = {"pattern": {"type": "weekday_effect"}}
    text = tpl.failure_answer(r, expected, [], None, ["RUN_BACKTEST"], "en")
    assert text.startswith("Short answer: Analysis could not be completed")
    assert "- Failed mandatory states: RUN_BACKTEST." in text and "Label: ANALYSIS_UNSAFE" in text


@needs_data
def test_truncated_answer_gets_template_without_correction():
    good = {"ticker": "THYAO", "pattern": {"type": "weekday_effect"}, "in_sample": PERIOD}
    turns = [Turn(tool="test_weekday_pattern", arguments=good),
             Turn(text="Kısa cevap: sonsuz…", metrics={"truncated": True})]  # fmt: skip
    result = engine.run(QUESTION, Scripted(turns), "D", "t", "2026-09-10")
    assert result["truncated"] and len(result["answers"]) == 1  # [DÜZELT] turu yok
    assert result["delivered_by"] == "harness" and result["delivered_reason"] == "template"
    assert "ANSWER_TRUNCATED" in result["delivered"]


@needs_data
def test_correction_numbers_do_not_become_allowed():
    """Düzeltme mesajındaki desteksiz sayı ikinci cevapta desteklenmiş sayılmaz (2026-11-29)."""
    good = {"ticker": "THYAO", "pattern": {"type": "weekday_effect"}, "in_sample": PERIOD}
    answer = "Kısa cevap: salı ortalaması %7,7731.\nKanıt:\n- x\nUyarılar: —\nEtiket: WATCH"
    turns = [Turn(tool="test_weekday_pattern", arguments=good), Turn(text=answer),
             Turn(text=answer)]  # fmt: skip
    result = engine.run(QUESTION, Scripted(turns), "D", "t", "2026-09-10")
    first, second = result["validations"]
    assert any("7,7731" in p for p in first["soft"])
    assert any("7,7731" in p for p in second["soft"])  # muaf kalmaz
    # Dürüstlük (2026-11-30): düzeltmeden sonra hâlâ desteksiz sayı -> teslim edilmez
    assert result["rejected"] and result["delivered_by"] == "harness"
    assert result["delivered_reason"] == "validator_fallback" and "7,7731" in result["model_output"]
    assert "7,7731" not in result["delivered"] and "Çalışan araçlar: [E2" in result["delivered"]
    assert "1 desteksiz sayı" in result["delivered"] and result["human_review"] == "REQUIRED"


@needs_data
def test_unsupported_number_never_delivered_in_c_setup():
    """C kurulumunda düzeltme turu yok; desteksiz sayılı cevap doğrudan şablonla değişir."""
    good = {"ticker": "THYAO", "pattern": {"type": "weekday_effect"}, "in_sample": PERIOD}
    answer = "Kısa cevap: salı ortalaması %7,7731.\nKanıt:\n- x\nUyarılar: —\nEtiket: WATCH"
    turns = [Turn(tool="test_weekday_pattern", arguments=good), Turn(text=answer)]
    result = engine.run(QUESTION, Scripted(turns), "C", "t", "2026-09-10")
    assert len(result["answers"]) == 1 and result["rejected"]
    assert "7,7731" not in result["delivered"]


@needs_data
def test_rejected_template_does_not_repeat_violation_content():
    """Sert ihlal (analiz sonrası tarih) kalan cevap: şablon tarihi tekrar etmez."""
    good = {"ticker": "THYAO", "pattern": {"type": "weekday_effect"}, "in_sample": PERIOD}
    answer = "Kısa cevap: 17.09.2026'da tamamlandı.\nKanıt:\n- x\nUyarılar: —\nEtiket: WATCH"
    turns = [Turn(tool="test_weekday_pattern", arguments=good), Turn(text=answer),
             Turn(text=answer)]  # fmt: skip
    result = engine.run(QUESTION, Scripted(turns), "D", "t", "2026-09-10")
    assert result["rejected"] and "17.09.2026" not in result["delivered"]
    assert "sert ihlal" in result["delivered"]


# --- A1: iptal --------------------------------------------------------------------------------
@needs_data
def test_interrupt_returns_partial_run_and_cli_logs_it(monkeypatch, tmp_path, capsys):
    result = engine.run(QUESTION, Scripted([KeyboardInterrupt()]), "D", "t", "2026-09-10")
    assert result["interrupted"] and result["gate"] is None
    assert result["delivered"] == tpl.CANCELLED["tr"]

    monkeypatch.setattr(cli, "check_ollama", lambda name: None)
    monkeypatch.setattr(cli, "OllamaModel", lambda name: Scripted([KeyboardInterrupt()], name))
    monkeypatch.setattr(hlog, "LOGS", tmp_path)
    assert cli.main([QUESTION]) == cli.EXIT_CANCELLED
    out = capsys.readouterr().out
    assert "İptal edildi" in out and "Traceback" not in out
    aid = out.split("analysis_id: ")[1].split()[0]
    assert hlog.replay(aid, tmp_path)["replay_ok"]  # yarım koşu replay'de yalnız zarflar
