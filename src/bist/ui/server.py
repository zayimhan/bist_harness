"""FastAPI uygulaması (yalnız 127.0.0.1): API, SSE ve statik arayüz (docs/ui_design.md §4, §8).

    GET  /api/health                       sürüm, Ollama durumu
    GET  /api/models                       Ollama'daki modeller + harness biçimi (harness.models)
    POST /api/runs                         {question, model, setup?, as_of?, format?} -> run_id
    GET  /api/runs/{run_id}/events         SSE: koşu olayları (Last-Event-ID ile devam)
    GET  /api/analyses/{aid}               görünüm modeli (karar günlüğünden)
    GET  /api/analyses/{aid}/envelopes/{eid}  tam zarf
    POST /api/analyses/{aid}/review        {decision?, note?} insan incelemesi (yalnız ekleme)
    GET  /api/analyses?limit=&offset=&q=   karar günlüğü listesi (yeniden eskiye)
    POST /api/analyses/{aid}/replay        harness.log.replay: zarflar ve kararlar yeniden üretilir

Her yanıtta CSP: tarayıcı yalnız bu sunucuya bağlanır (çevrimdışı güvence).
"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from bist import config
from bist.harness import engine
from bist.harness import log as hlog
from bist.harness.llm import DEFAULT_MODEL
from bist.harness.models import UnknownModelError, format_for
from bist.harness.trace import TRACES
from bist.ui import reviews
from bist.ui.runs import ModelFactory, RunManager, ollama_model
from bist.ui.view import analysis_view, replay_rows, summary

STATIC = Path(__file__).resolve().parent / "static"
CSP = ("default-src 'self'; connect-src 'self'; img-src 'self' data:; font-src 'self'; "
       "style-src 'self' 'unsafe-inline'; script-src 'self'; object-src 'none'; "
       "base-uri 'none'; frame-ancestors 'none'")  # fmt: skip


class ReviewRequest(BaseModel):
    decision: str | None = None
    note: str = ""


class RunRequest(BaseModel):
    question: str
    model: str = DEFAULT_MODEL
    setup: str = "D"
    as_of: str | None = None
    format: str | None = None


def installed_models() -> list[str]:
    import ollama  # noqa: PLC0415

    return sorted(m.model for m in ollama.Client(timeout=5).list().models)


def model_rows(names: list[str]) -> list[dict]:
    rows = []
    for name in names:
        try:
            rows.append({"name": name, "format": format_for(name), "error": None})
        except UnknownModelError as error:
            rows.append({"name": name, "format": None, "error": str(error)})
    return rows


def create_app(model_factory: ModelFactory = ollama_model, logs: Path = hlog.LOGS,
               list_models=installed_models, traces: Path = TRACES) -> FastAPI:  # fmt: skip
    app = FastAPI(title="bist-ui", docs_url=None, redoc_url=None, openapi_url=None)
    runs = RunManager(model_factory, logs)

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = CSP
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.get("/api/health")
    def health() -> dict:
        try:
            names, ollama_error = list_models(), None
        except Exception as error:  # noqa: BLE001
            names, ollama_error = [], f"{type(error).__name__}: {error}"
        return {"ok": True, "analysis_date": config.ANALYSIS_DATE, "default_model": DEFAULT_MODEL,
                "setups": list(engine.SETUPS), "ollama_error": ollama_error,
                "review_decisions": list(reviews.DECISIONS),
                "models": model_rows(names)}  # fmt: skip

    @app.get("/api/models")
    def models() -> dict:
        try:
            return {"models": model_rows(list_models()), "default": DEFAULT_MODEL}
        except Exception as error:  # noqa: BLE001
            raise HTTPException(503, f"Ollama erişilemiyor: {error}") from error

    @app.post("/api/runs")
    def start(req: RunRequest) -> dict:
        try:
            run = runs.start(req.question, req.model, req.setup, req.as_of, req.format)
        except (UnknownModelError, ValueError) as error:
            raise HTTPException(400, str(error)) from error
        return {"run_id": run.run_id, "request": run.request}

    @app.get("/api/runs/{run_id}/events")
    def events(run_id: str, request: Request):
        run = runs.runs.get(run_id)
        if run is None:
            raise HTTPException(404, "UNKNOWN_RUN")
        start_at = int(request.headers.get("last-event-id", -1)) + 1

        def stream():
            seen = start_at
            while True:
                batch = run.wait(seen)
                for event in batch:
                    data = json.dumps(event, ensure_ascii=False, default=str)
                    yield f"id: {event['seq']}\nevent: {event['type']}\ndata: {data}\n\n"
                seen += len(batch)
                if run.done and seen >= len(run.events):
                    yield "event: end\ndata: {}\n\n"
                    return
                if not batch:
                    yield ": canlı\n\n"

        return StreamingResponse(stream(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache"})  # fmt: skip

    cache: dict[str, tuple[float, dict]] = {}

    @app.get("/api/analyses")
    def analyses(limit: int = 200, offset: int = 0, q: str = "") -> dict:
        paths = sorted(logs.glob("*/log.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        rows = []
        for path in paths:
            mtime = path.stat().st_mtime
            hit = cache.get(str(path))
            if not hit or hit[0] != mtime:
                try:
                    hit = (mtime, summary(json.loads(path.read_text(encoding="utf-8"))))
                except (OSError, ValueError):
                    continue
                cache[str(path)] = hit
            rows.append({**hit[1], "analysis_id": hit[1]["analysis_id"] or path.parent.name,
                         "written": mtime})  # fmt: skip
        if q:
            rows = [r for r in rows if q.lower() in json.dumps(r, ensure_ascii=False).lower()]
        return {"total": len(rows), "rows": rows[offset : offset + limit]}

    @app.get("/api/prepared")
    def prepared() -> dict:
        """Sunum için hazır soru-cevap örnekleri: traces/index.json (senaryo, dil, tekrar) ve iz
        kayıtlarından özet. Dizin yoksa boş liste."""
        index = traces / "index.json"
        if not index.exists():
            return {"rows": []}
        rows = []
        for row in json.loads(index.read_text(encoding="utf-8")):
            path = traces / f"{row['analysis_id']}.json"
            if not path.exists():
                continue
            t = json.loads(path.read_text(encoding="utf-8"))
            fa, opts = (
                t.get("final_answer") or {},
                (t.get("ollama_options") or {}).get("tool_turns") or {},
            )
            rows.append({**row, "question": t.get("question"), "label": t.get("label"),
                         "delivered_by": fa.get("delivered_by"),
                         "model": (t.get("model") or {}).get("name"),
                         "started_at": (t.get("timing") or {}).get("started_at"),
                         "finished_at": (t.get("timing") or {}).get("finished_at"),
                         "temperature": opts.get("temperature"), "seed": opts.get("seed"),
                         "in_logs": (logs / row["analysis_id"]).exists()})  # fmt: skip
        return {"rows": rows}

    @app.get("/api/traces/{aid}")
    def trace_file(aid: str) -> FileResponse:
        if not aid.replace("-", "").isalnum():
            raise HTTPException(400, "geçersiz analysis_id")
        path = traces / f"{aid}.json"
        if not path.exists():
            raise HTTPException(404, aid)
        return FileResponse(path, media_type="application/json", filename=f"{aid}.json")

    @app.post("/api/analyses/{aid}/replay")
    def replay(aid: str) -> dict:
        log, _, _ = _load(aid)
        out = hlog.replay(aid, logs)
        return {**out, "rows": replay_rows(log, out)}

    def _load(aid: str):
        try:
            return hlog.load(aid, logs)
        except KeyError as error:
            raise HTTPException(404, str(error)) from error

    @app.get("/api/analyses/{aid}")
    def analysis(aid: str) -> dict:
        log, messages, records = _load(aid)
        return analysis_view(log, messages, records, reviews.history(aid, logs))

    @app.post("/api/analyses/{aid}/review")
    def review(aid: str, req: ReviewRequest) -> dict:
        try:
            entry = reviews.add(aid, req.decision, req.note, logs)
        except KeyError as error:
            raise HTTPException(404, str(error)) from error
        except ValueError as error:
            raise HTTPException(400, str(error)) from error
        log, messages, records = _load(aid)
        return {
            "entry": entry,
            "view": analysis_view(log, messages, records, reviews.history(aid, logs)),
        }

    @app.get("/api/analyses/{aid}/envelopes/{eid}")
    def envelope(aid: str, eid: str) -> JSONResponse:
        _, _, records = _load(aid)
        found = dict(records).get(eid)
        if found is None:
            raise HTTPException(404, "UNKNOWN_ENVELOPE")
        return JSONResponse(found)

    if (STATIC / "index.html").exists():
        app.mount("/assets", StaticFiles(directory=STATIC / "assets", check_dir=False), "assets")

        @app.get("/")
        def index() -> FileResponse:
            return FileResponse(STATIC / "index.html")
    else:

        @app.get("/")
        def index_missing() -> HTMLResponse:
            return HTMLResponse("<p>bist-ui ön yüzü derlenmemiş: ui/ içinde npm run build.</p>")

    return app
