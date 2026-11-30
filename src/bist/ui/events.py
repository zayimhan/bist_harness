"""Canlı olaylar: modeli saran sarmalayıcı (engine değişmez; docs/ui_design.md §4).

`engine.run` her model turunda `model.act(messages, tools, state, ctx)` çağırır. `EventModel` bu
çağrıda önceki çağrıdan beri eklenen mesajları ve zarfları yayar, iç modeli çağırır, dönen turu
yayar ve **aynı nesneyi** döndürür. Koşu bitince `finish(result)` kalan mesajları yayar. Sonuç
nesnesi sarmalayıcıyla ve onsuz birebir aynıdır (tests/test_ui_events.py).

Olay sözlüğü (tümü `{"type": …}`): `route`, `message` (kind ile), `envelope`, `state`, `turn`,
`turn_started`, `result`. Mesaj türü (`kind`) harness'in kendi biçim yardımcılarıyla çıkarılır;
tanınmayan mesaj `generic`.
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable

from bist.harness import format as fm

Emit = Callable[[dict], None]
STATE_RE = re.compile(
    r"^\[(?:" + "|".join(re.escape(w.state) for w in fm.WORDS.values()) + r") (\d+)/(\d+)\] (\S+)"
)


def classify(message: dict, index: int) -> dict:
    """Mesajın genel türü ve ayrıştırılabilen alanları (bilinmeyen: generic)."""
    role, content = message.get("role"), message.get("content") or ""
    out = {"kind": "generic", "index": index, "role": role}
    if role == "system":
        out["kind"] = "system"
    elif role == "user":
        if index <= 1:
            out["kind"] = "question"
        elif fm.is_correction(content):
            out["kind"] = "correction"
        elif m := STATE_RE.match(content):
            out |= {"kind": "state", "step": int(m[1]), "steps": int(m[2]), "state": m[3]}
        else:
            out["kind"] = "harness"
    elif role == "assistant":
        calls = message.get("tool_calls") or []
        if calls:
            fn = calls[0].get("function", {})
            out |= {"kind": "call", "tool": fn.get("name"), "arguments": fn.get("arguments")}
        else:
            out["kind"] = "text"
    elif role == "tool":
        out["tool"] = message.get("tool_name")
        try:
            body = json.loads(content)
        except (TypeError, ValueError):
            body = None
        if isinstance(body, dict) and body.get("harness"):
            out |= {"kind": "harness_tool_message", "code": body["harness"]}
        elif isinstance(body, dict):
            out |= {"kind": "tool_result", "eid": body.get("eid")}
    return out


class EventModel:
    """Model sarmalayıcı: davranışı değiştirmez, olay yayar."""

    def __init__(self, inner, emit: Emit) -> None:
        self.inner = inner
        self.emit = emit
        # engine `getattr(model, "model", type(model).__name__)` yazar: sarmalanmamış hali gibi.
        self.model = getattr(inner, "model", type(inner).__name__)
        # iz kaydı: engine günlüğe `model.run_options` yazar (temperature, seed…); CLI gibi.
        self.run_options = getattr(inner, "run_options", None)
        self._messages = 0
        self._envelopes = 0
        self._route = False
        self._state = None

    def _flush(self, messages: list[dict], records) -> None:
        for i in range(self._messages, len(messages)):
            self.emit({"type": "message", **classify(messages[i], i), "message": dict(messages[i])})
        self._messages = len(messages)
        for eid, envelope in list(records or [])[self._envelopes :]:
            self.emit({"type": "envelope", "eid": eid, "envelope": envelope})
        self._envelopes = len(records or [])

    def act(self, messages, tools, state, ctx):
        if not self._route and ctx is not None:
            self.emit({"type": "route", "route": ctx.route.as_dict()})
            self._route = True
        self._flush(messages, getattr(ctx, "records", None))
        if state != self._state:
            self._state = state
            self.emit({"type": "state", "state": state, "tools": list(tools)})
        self.emit({"type": "turn_started", "state": state})
        started = time.perf_counter()
        turn = self.inner.act(messages, tools, state, ctx)
        seconds = round(time.perf_counter() - started, 2)
        if turn is not None:
            self.emit({"type": "turn", "state": state, "tool": turn.tool,
                       "arguments": turn.arguments, "text": turn.text, "seconds": seconds,
                       "metrics": dict(turn.metrics)})  # fmt: skip
        return turn

    def finish(self, result: dict) -> None:
        """Koşu sonrası: kalan mesajlar ve zarflar, ardından sonuç özeti."""
        self._flush(result["messages"], result.get("_store"))
