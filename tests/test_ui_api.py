"""bist-ui arka ucu (FastAPI): modeller ve biçim eşlemesi, koşu + SSE olayları (betikli model),
karar günlüğü görünümü, zarf, CSP, hata durumları. `[ui]` ekstrası yoksa atlanır."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
sys.path.insert(0, str(Path(__file__).resolve().parent))  # test_ui_events.scenario

from fastapi.testclient import TestClient  # noqa: E402

from bist import config  # noqa: E402
from bist.harness import teacher  # noqa: E402
from bist.ui.server import create_app  # noqa: E402
from test_ui_events import scenario  # noqa: E402

NEEDED = [config.MACRO_DIR / "usdtry.parquet", config.PRICE_DIR / "MAVI.parquet"]
needs_data = pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")
MODELS = ["bist-ft:latest", "qwen3:4b-instruct-2507-q4_K_M", "qwen2.5:7b"]


def _client(tmp_path, sc=None):
    def factory(name):
        model = teacher.ScriptedModel(sc)
        model.model = name
        return model

    return TestClient(create_app(factory, tmp_path, lambda: MODELS))


def _events(text: str) -> list[dict]:
    out = []
    for block in text.split("\n\n"):
        data = [ln[6:] for ln in block.splitlines() if ln.startswith("data: ")]
        kind = [ln[7:] for ln in block.splitlines() if ln.startswith("event: ")]
        if data and kind and kind[0] != "end":
            out.append(json.loads(data[0]))
    return out


def test_models_come_from_ollama_with_harness_format(tmp_path):
    body = _client(tmp_path).get("/api/models").json()
    rows = {m["name"]: m for m in body["models"]}
    assert rows["bist-ft:latest"]["format"] == "harness_fmt_v2"
    assert rows["qwen3:4b-instruct-2507-q4_K_M"]["format"] == "harness_fmt_v2"
    assert rows["qwen2.5:7b"]["format"] is None and "--format" in rows["qwen2.5:7b"]["error"]


def test_csp_and_unknown_model(tmp_path):
    client = _client(tmp_path)
    response = client.get("/api/health")
    assert "default-src 'self'" in response.headers["content-security-policy"]
    assert (
        client.post("/api/runs", json={"question": "x", "model": "qwen2.5:7b"}).status_code == 400
    )
    assert client.get("/api/analyses/yok").status_code == 404
    assert client.get("/api/runs/yok/events").status_code == 404


@needs_data
@pytest.mark.parametrize("lang", ["tr", "en"])
def test_run_streams_events_and_writes_log(tmp_path, lang):
    sc = scenario("S2", lang)
    client = _client(tmp_path, sc)
    run = client.post("/api/runs", json={"question": sc["question"], "model": "bist-ft"}).json()
    assert run["request"]["format"] == "harness_fmt_v2"
    with client.stream("GET", f"/api/runs/{run['run_id']}/events") as response:
        events = _events(response.read().decode("utf-8"))
    types = [e["type"] for e in events]
    assert types[0] == "queued" and types[-1] == "result", types[-3:]
    assert "route" in types and "envelope" in types and "turn" in types
    result = events[-1]
    aid = result["analysis_id"]
    assert (tmp_path / aid / "log.json").exists()
    view = client.get(f"/api/analyses/{aid}").json()
    assert view == json.loads(json.dumps(result["view"]))  # canlı sonuç = günlükten okunan
    assert view["header"]["model"] == "bist-ft" and view["answer"]["parsed"]
    eid = view["envelopes"][0]["eid"]
    env = client.get(f"/api/analyses/{aid}/envelopes/{eid}").json()
    assert env["tool"] == view["envelopes"][0]["tool"]
    messages = [e for e in events if e["type"] == "message"]
    log_messages = json.loads((tmp_path / aid / "messages.json").read_text("utf-8"))
    assert [e["message"] for e in messages] == log_messages


@needs_data
def test_history_list_and_replay(tmp_path):
    from bist.harness import engine
    from bist.harness import log as hlog

    sc = scenario("S2", "en")
    result = engine.run(sc["question"], teacher.ScriptedModel(sc), "D", "t", sc.get("as_of"))
    aid = hlog.write(result, {"source": "test", "model": "bist-ft"}, root=tmp_path)
    (tmp_path / "bozuk").mkdir()
    (tmp_path / "bozuk" / "log.json").write_text("{", "utf-8")  # okunamayan günlük atlanır
    client = TestClient(create_app(logs=tmp_path, list_models=lambda: []))
    listing = client.get("/api/analyses").json()
    assert listing["total"] == 1 and listing["rows"][0]["analysis_id"] == aid
    row = listing["rows"][0]
    assert row["model"] == result["model"] and row["review"] == "PENDING" and row["question"]
    assert client.get("/api/analyses", params={"q": "yok-böyle-bir-şey"}).json()["total"] == 0
    replay = client.post(f"/api/analyses/{aid}/replay").json()
    assert replay["replay_ok"] and replay["mismatches"] == []
    executed = [c["eid"] for c in [*result["harness_calls"], *result["calls"]] if c.get("eid")]
    assert [r["key"] for r in replay["rows"]] == executed and all(r["ok"] for r in replay["rows"])


def test_prepared_examples_and_trace_download(tmp_path):
    """Hazır örnekler: traces/index.json + iz kaydı özetleri; iz kaydı indirme ve hatalı kimlik."""
    traces = tmp_path / "traces"
    traces.mkdir()
    aid = "20261130-abcdef12"
    trace = {"question": "q", "label": "WATCH", "model": {"name": "m"},
             "final_answer": {"delivered_by": "model"},
             "timing": {"started_at": "2026-11-30T10:00:00+00:00",
                        "finished_at": "2026-11-30T10:00:09+00:00"},
             "ollama_options": {"tool_turns": {"temperature": 0, "seed": 42}}}  # fmt: skip
    (traces / f"{aid}.json").write_text(json.dumps(trace), encoding="utf-8")
    index = [{"analysis_id": aid, "scenario": "S1", "lang": "tr", "repeat": 1},
             {"analysis_id": "20261130-missing0", "scenario": "S1", "lang": "en",
              "repeat": 1}]  # fmt: skip
    (traces / "index.json").write_text(json.dumps(index), encoding="utf-8")
    client = TestClient(create_app(logs=tmp_path / "logs", list_models=lambda: [], traces=traces))
    rows = client.get("/api/prepared").json()["rows"]
    assert len(rows) == 1 and rows[0]["scenario"] == "S1" and rows[0]["temperature"] == 0
    assert rows[0]["seed"] == 42 and rows[0]["label"] == "WATCH" and rows[0]["in_logs"] is False
    assert client.get(f"/api/traces/{aid}").json()["label"] == "WATCH"
    assert client.get("/api/traces/..%2Fsecret").status_code in (400, 404)
    assert client.get("/api/traces/20261130-nothere0").status_code == 404
    empty = TestClient(create_app(logs=tmp_path, list_models=lambda: [], traces=tmp_path / "none"))
    assert empty.get("/api/prepared").json() == {"rows": []}
