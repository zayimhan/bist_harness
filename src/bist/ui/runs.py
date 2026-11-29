"""Koşu yöneticisi: soruları sırayla (tek GPU) harness ile koşar, olayları SSE için biriktirir.

Her koşu `engine.run`'dan geçer (doğrudan model çağrısı yok); biçim `harness.models` eşlemesinden;
sonuç `harness.log.write` ile karar günlüğüne yazılır.
"""

from __future__ import annotations

import itertools
import threading
import time
import traceback
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from bist.harness import engine
from bist.harness import log as hlog
from bist.harness.models import canonical, resolve_format
from bist.ui.events import EventModel
from bist.ui.view import analysis_view

ModelFactory = Callable[[str], object]


def ollama_model(name: str):
    from bist.harness.llm import OllamaModel  # noqa: PLC0415  (isteğe bağlı bağımlılık)

    return OllamaModel(name)


@dataclass
class Run:
    run_id: str
    request: dict
    events: list[dict] = field(default_factory=list)
    done: bool = False
    analysis_id: str | None = None
    cond: threading.Condition = field(default_factory=threading.Condition)

    def emit(self, event: dict) -> None:
        with self.cond:
            self.events.append({"seq": len(self.events), "t": round(time.time(), 3), **event})
            self.cond.notify_all()

    def wait(self, after: int, timeout: float = 15.0) -> list[dict]:
        """`after`dan sonraki olaylar; yoksa `timeout` kadar bekler (boş liste: canlılık)."""
        with self.cond:
            if len(self.events) <= after and not self.done:
                self.cond.wait(timeout)
            return self.events[after:]


class RunManager:
    def __init__(self, model_factory: ModelFactory = ollama_model, logs: Path = hlog.LOGS) -> None:
        self.model_factory = model_factory
        self.logs = logs
        self.runs: dict[str, Run] = {}
        self.lock = threading.Lock()  # tek GPU: aynı anda tek koşu
        self.ids = itertools.count(1)

    def start(self, question: str, model: str, setup: str = "D", as_of: str | None = None,
              fmt: str | None = None) -> Run:  # fmt: skip
        model = canonical(model)  # "ad:latest" -> "ad" (bist-ask ile aynı kayıt)
        fmt = resolve_format(model, fmt)  # bilinmeyen model: UnknownModelError (çağıran 400 verir)
        if setup not in engine.SETUPS:
            raise ValueError(f"kurulum {setup}; geçerli: {engine.SETUPS}")
        run = Run(f"r{next(self.ids)}", {"question": question, "model": model, "setup": setup,
                                         "as_of": as_of, "format": fmt})  # fmt: skip
        self.runs[run.run_id] = run
        threading.Thread(target=self._work, args=(run,), daemon=True).start()
        return run

    def _work(self, run: Run) -> None:
        req = run.request
        run.emit({"type": "queued", "request": req})
        with self.lock:
            try:
                wrapper = EventModel(self.model_factory(req["model"]), run.emit)
                run.emit({"type": "started", "request": req})
                result = engine.run(req["question"], wrapper, req["setup"], "bist-ui",
                                    req["as_of"], fmt=req["format"])  # fmt: skip
                wrapper.finish(result)
                aid = hlog.write(result, {"source": "bist-ui", "model": req["model"]},
                                 root=self.logs)  # fmt: skip
                run.analysis_id = aid
                # Görünüm günlükten kurulur: canlı sonuç = sonradan açılan analiz (meta dahil).
                view = analysis_view(*hlog.load(aid, self.logs), [])
                run.emit({"type": "result", "analysis_id": aid, "view": view})
            except Exception as error:  # noqa: BLE001  (arayüze açıklama; koşu durur)
                run.emit({"type": "error", "error": type(error).__name__, "message": str(error),
                          "trace": traceback.format_exc(limit=3)})  # fmt: skip
            finally:
                with run.cond:
                    run.done = True
                    run.cond.notify_all()
