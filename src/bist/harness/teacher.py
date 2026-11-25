"""Betikli (öğretmen) koşucu: senaryodaki model turlarıyla `harness_fmt_v1` konuşması üretir.

Model çağrılmaz; model turları senaryodan gelir. Konuşma gerçek koşucuyla aynı motordan
(`engine.run`, D kurulumu) çıkar: araçlar, router, veri kalitesi, strateji önizlemesi, RISK_GATE,
tekrar politikası ve doğrulayıcı aynıdır. Her karar noktası bir ince ayar örneğidir
(`training_examples`; docs/harness_design.md §10). Faz 5 veri üreticisinin çekirdeği.

Senaryo biçimi: {"id", "question", "states": {DURUM: [adım, …]}, "answer" | "answers"}.
Adım: {"tool", "arguments"} veya {"text": "TAMAM"} (en: "DONE"); `"bad": true` bilinçli hata
turudur (bağlamda kalır, öğretilmez). "answers": [{"text", "bad"?}, …] doğrulayıcı ihlali →
[DÜZELT] → düzgün cevap.
"""

from __future__ import annotations

from collections.abc import Callable

from bist.harness import engine
from bist.harness.engine import Turn, training_examples

__all__ = ["ScriptedModel", "run", "training_examples"]


class ScriptedModel:
    """Senaryodaki adımları sırayla döndürür; cevaplar yazılı değilse answer_fn kurar."""

    def __init__(self, scenario: dict, answer_fn: Callable | None = None) -> None:
        self.steps = {name: list(steps) for name, steps in scenario["states"].items()}
        if "answers" in scenario:
            self.answers = list(scenario["answers"])
        elif "answer" in scenario:
            self.answers = [{"text": scenario["answer"]}]
        else:
            self.answers = None
        self.answer_fn = answer_fn

    def act(self, messages, tools, state, ctx) -> Turn | None:
        if state == "GENERATE_EXPLANATION":
            if self.answers is None:
                self.answers = list(self.answer_fn(ctx.records, ctx.gate, ctx.route))
            if not self.answers:
                return None
            item = self.answers.pop(0)
            return Turn(text=item["text"], train=not item.get("bad", False))
        queue = self.steps.get(state, [])
        if not queue:
            return None
        step = queue.pop(0)
        train = not step.get("bad", False)
        if step.get("text") is not None:
            return Turn(text=step["text"], train=train)
        return Turn(tool=step["tool"], arguments=step["arguments"], train=train)


def run(scenario: dict, answer_fn: Callable | None = None, fmt: str | None = None) -> dict:
    """Senaryoyu D kurulumunda koşar (öğretmen verisi her zaman doğrulayıcılıdır).

    fmt: varsayılan güncel biçim (harness_fmt_v2); "harness_fmt_v1" donmuş konuşmaları üretir.
    """
    model = ScriptedModel(scenario, answer_fn)
    kwargs = {"fmt": fmt} if fmt else {}
    if scenario.get("as_of"):  # kullanıcının verdiği analiz tarihi (Faz 5 verisi)
        kwargs["as_of"] = scenario["as_of"]
    out = engine.run(scenario["question"], model, "D", scenario["id"], **kwargs)
    keep = ("format", "system", "id", "route", "messages", "decisions", "envelopes", "gate",
            "failed_states", "invalid_calls", "validations", "_store")  # fmt: skip
    return {k: out[k] for k in keep}
