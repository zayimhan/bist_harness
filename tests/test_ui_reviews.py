"""İnsan incelemesi (bist.ui.reviews): reviews.jsonl yalnız ekleme (önceki satırlar bayt bayt aynı),
karar log.json human_review'a yazılır, analizin sonucu ve replay değişmez; API uç noktası."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from bist import config
from bist.harness import engine, teacher
from bist.harness import log as hlog
from bist.ui import reviews

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ui_events import scenario  # noqa: E402

NEEDED = [config.MACRO_DIR / "usdtry.parquet", config.PRICE_DIR / "MAVI.parquet"]
needs_data = pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")


def _logged(tmp_path: Path) -> str:
    sc = scenario("S2", "tr")
    result = engine.run(sc["question"], teacher.ScriptedModel(sc), "D", "t", sc.get("as_of"))
    return hlog.write(result, {"source": "test", "model": "bist-ft"}, root=tmp_path)


def _files(folder: Path) -> dict[str, bytes]:
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*")
            if p.is_file() and p.name not in ("log.json", reviews.HISTORY)}  # fmt: skip


@needs_data
def test_review_appends_only_and_does_not_change_analysis_or_replay(tmp_path):
    aid = _logged(tmp_path)
    folder = tmp_path / aid
    before_log = json.loads((folder / "log.json").read_text("utf-8"))
    before_files = _files(folder)
    before_replay = hlog.replay(aid, tmp_path)
    assert before_log["human_review"] == "PENDING"

    lines = []
    for decision, note in (("ACCEPT", "ilk bakış"), (None, "yalnız not"), ("REJECT", "veri eski")):
        entry = reviews.add(aid, decision, note, tmp_path)
        text = (folder / reviews.HISTORY).read_text("utf-8")
        assert text.startswith("".join(lines))  # önceki satırlar aynen duruyor
        lines = text.splitlines(keepends=True)
        assert entry["decision"] == decision and entry["note"] == note
    history = reviews.history(aid, tmp_path)
    assert [h["decision"] for h in history] == ["ACCEPT", None, "REJECT"]
    assert [h["status"] for h in history] == ["ACCEPT", None, "REJECT"]

    after_log = json.loads((folder / "log.json").read_text("utf-8"))
    assert after_log["human_review"]["status"] == "REJECT"
    assert after_log["human_review"]["reason"] == "veri eski"
    strip = lambda log: {k: v for k, v in log.items() if k != "human_review"}  # noqa: E731
    assert strip(after_log) == strip(before_log)  # cevap, gate, doğrulama, çağrılar aynı
    assert _files(folder) == before_files  # mesajlar ve zarflar bayt bayt aynı
    assert hlog.replay(aid, tmp_path) == before_replay and before_replay["replay_ok"]


def test_review_validation(tmp_path):
    with pytest.raises(KeyError):
        reviews.add("yok", "ACCEPT", "", tmp_path)
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "log.json").write_text('{"human_review": "PENDING"}', "utf-8")
    with pytest.raises(ValueError):
        reviews.add("a", None, "  ", tmp_path)
    with pytest.raises(ValueError):
        reviews.add("a", "APPROVE", "x", tmp_path)
    for decision in reviews.DECISIONS:  # harness.log.add_review hepsini kabul eder
        assert reviews.add("a", decision, "n", tmp_path)["status"] == decision


@needs_data
def test_review_endpoint(tmp_path):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    from bist.ui.server import create_app

    aid = _logged(tmp_path)
    client = TestClient(create_app(logs=tmp_path, list_models=lambda: []))
    assert client.get("/api/health").json()["review_decisions"] == list(reviews.DECISIONS)
    body = client.post(f"/api/analyses/{aid}/review", json={"decision": "ACCEPT", "note": "tamam"})
    view = body.json()["view"]
    assert view["review"]["status"] == "ACCEPT" and len(view["review"]["history"]) == 1
    assert client.post(f"/api/analyses/{aid}/review", json={"note": ""}).status_code == 400
    assert client.post("/api/analyses/yok/review", json={"note": "x"}).status_code == 404
    again = client.get(f"/api/analyses/{aid}").json()
    assert again["review"]["history"] == view["review"]["history"]
