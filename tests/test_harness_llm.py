"""harness.llm: istek zaman aşımında tek yeniden deneme, ikincide llm_error (Ollama çağrılmaz)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip("ollama")

from bist.harness.llm import OllamaModel  # noqa: E402


class FlakyClient:
    def __init__(self, failures: int) -> None:
        self.failures = failures
        self.calls = 0

    def chat(self, **kwargs):
        self.calls += 1
        if self.calls <= self.failures:
            raise TimeoutError("read timed out")
        message = SimpleNamespace(content="TAMAM", tool_calls=None)
        return SimpleNamespace(message=message, prompt_eval_count=10, eval_count=2,
                               eval_duration=0, total_duration=0)  # fmt: skip


def model_with(client: FlakyClient) -> OllamaModel:
    model = OllamaModel("bist-ft")
    model.client = client
    return model


def test_timeout_is_retried_once():
    client = FlakyClient(failures=1)
    turn = model_with(client).act([], (), "CALCULATE_TECHNICALS", None)
    assert client.calls == 2 and turn.text == "TAMAM"
    assert turn.metrics["retried"].startswith("TimeoutError")


def test_second_timeout_becomes_llm_error():
    client = FlakyClient(failures=2)
    turn = model_with(client).act([], (), "CALCULATE_TECHNICALS", None)
    assert client.calls == 2 and turn.text == ""
    assert turn.metrics["llm_error"].startswith("TimeoutError")


def test_other_errors_are_not_swallowed():
    class Broken:
        def chat(self, **kwargs):
            raise ValueError("hata")

    model = OllamaModel("bist-ft")
    model.client = Broken()
    with pytest.raises(ValueError):
        model.act([], (), "CALCULATE_TECHNICALS", None)
