"""bist-ui model sarmalayıcısı (bist.ui.events): sonuç nesnesi sarmalayıcıyla ve onsuz birebir aynı
(altın S1–S5 TR/EN öğretmen konuşmaları), olaylar mesaj sırasını eksiksiz izler."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bist import config
from bist.harness import engine, teacher
from bist.ui.events import EventModel, classify

ROOT = Path(__file__).resolve().parents[1]
NEEDED = [config.MACRO_DIR / "usdtry.parquet", config.PRICE_DIR / "MAVI.parquet"]
needs_data = pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")
SOURCES = {
    "tr": ("eval/teacher/teacher_v1.jsonl", "eval/questions/sample_v2.jsonl"),
    "en": ("eval/teacher/teacher_v1_en.jsonl", "eval/questions/sample_v2_en.jsonl"),
}
IDS = [json.loads(x)["id"] for x in (ROOT / SOURCES["tr"][0]).read_text("utf-8").splitlines()]


def scenario(sid: str, lang: str) -> dict:
    teacher_path, questions_path = SOURCES[lang]
    lines = (ROOT / questions_path).read_text("utf-8").splitlines()
    questions = {d["id"]: d["question"] for d in map(json.loads, lines)}
    for line in (ROOT / teacher_path).read_text("utf-8").splitlines():
        row = json.loads(line)
        if row["id"] == sid:
            return {**row, "question": questions[row["ref"]]}
    raise KeyError(sid)


def _run(sc: dict, wrap: bool):
    events: list[dict] = []
    model = teacher.ScriptedModel(sc)
    if wrap:
        model = EventModel(model, events.append)
    result = engine.run(sc["question"], model, "D", sc["id"], sc.get("as_of"))
    if wrap:
        model.finish(result)
    return result, events


def _plain(result: dict) -> str:
    """Saat damgaları (`_timing`) dışında sonuç."""
    result = {k: v for k, v in result.items() if k != "_timing"}
    return json.dumps(result, ensure_ascii=False, sort_keys=True, default=str)


@needs_data
@pytest.mark.parametrize("lang", ["tr", "en"])
@pytest.mark.parametrize("sid", IDS)
def test_wrapper_does_not_change_result(sid, lang):
    sc = scenario(sid, lang)
    plain, _ = _run(sc, wrap=False)
    wrapped, events = _run(sc, wrap=True)
    assert _plain(wrapped) == _plain(plain)
    messages = [e for e in events if e["type"] == "message"]
    assert [e["index"] for e in messages] == list(range(len(plain["messages"])))
    assert [e["message"] for e in messages] == plain["messages"]
    envelopes = [e["eid"] for e in events if e["type"] == "envelope"]
    assert envelopes == [eid for eid, _ in plain["_store"]]
    assert events[0]["type"] == "route" and events[0]["route"] == plain["route"]
    kinds = {e["kind"] for e in messages}
    assert {"system", "question", "harness", "state", "call", "tool_result", "text"} <= kinds


def test_classify_unknown_is_generic():
    assert classify({"role": "weird", "content": "x"}, 5)["kind"] == "generic"
    assert classify({"role": "tool", "content": "not json"}, 5)["kind"] == "generic"
    out = classify(
        {"role": "tool", "tool_name": "t", "content": '{"eid": null, "harness": "C"}'}, 4
    )
    assert out["kind"] == "harness_tool_message" and out["code"] == "C"


def test_wrapper_passes_run_options():
    """Arayüzden başlatılan koşunun günlüğünde Ollama seçenekleri (temperature, seed…) olmalı."""

    class Inner:
        model = "m"
        run_options = {"tool_turns": {"temperature": 0, "seed": 42}}

    assert EventModel(Inner(), lambda e: None).run_options == Inner.run_options
    assert EventModel(object(), lambda e: None).run_options is None
