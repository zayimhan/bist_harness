"""harness.log: karar günlüğü, replay ve analysis_id ile kanıt paketi (betikli model)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bist import config
from bist.harness import engine, log
from bist.harness.teacher import ScriptedModel

ROOT = Path(__file__).resolve().parents[1]
NEEDED = [config.MACRO_DIR / "usdtry.parquet", config.PRICE_DIR / "THYAO.parquet"]
pytestmark = pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek veri yok")


def scenario(sid: str) -> dict:
    questions = {
        d["id"]: d["question"]
        for d in map(
            json.loads, (ROOT / "eval/questions/sample_v2.jsonl").read_text("utf-8").splitlines()
        )
    }
    for line in (ROOT / "eval/teacher/teacher_v1.jsonl").read_text("utf-8").splitlines():
        row = json.loads(line)
        if row["id"] == sid:
            return {**row, "question": questions[row["ref"]]}
    raise KeyError(sid)


@pytest.mark.parametrize("sid", ["S2-retry", "S5-fix"])
def test_log_replay_and_evidence(tmp_path, sid):
    sc = scenario(sid)
    result = engine.run(sc["question"], ScriptedModel(sc), "D", sid)
    aid = log.write(result, {"model": "scripted"}, root=tmp_path)
    stored = json.loads((tmp_path / aid / "log.json").read_text(encoding="utf-8"))
    for field in ("question", "route", "meta", "data_fingerprint", "calls", "gate", "answers",
                  "validations", "delivered", "human_review", "failed_states"):  # fmt: skip
        assert field in stored, field
    assert stored["meta"]["procedural_version"] and stored["meta"]["format"] == "harness_fmt_v1"
    out = log.replay(aid, root=tmp_path)
    assert out["replay_ok"], out
    bundle = log.evidence(aid, root=tmp_path)
    assert bundle["summary"]["unsupported"] == []
    second = log.write(result, {"model": "scripted"}, root=tmp_path)
    assert second != aid  # aynı girdi yeni sıra no alır


def test_replay_detects_tampered_envelope(tmp_path):
    sc = scenario("S2")
    aid = log.write(engine.run(sc["question"], ScriptedModel(sc), "D", "S2"), {}, root=tmp_path)
    path = tmp_path / aid / "envelopes" / "E2.json"
    env = json.loads(path.read_text(encoding="utf-8"))
    env["result"]["stability"] = "stable"
    path.write_text(json.dumps(env, ensure_ascii=False), encoding="utf-8")
    out = log.replay(aid, root=tmp_path)
    assert not out["replay_ok"] and any("E2" in m for m in out["mismatches"])


def test_human_review_and_unknown(tmp_path):
    sc = scenario("S5")
    aid = log.write(engine.run(sc["question"], ScriptedModel(sc), "D", "S5"), {}, root=tmp_path)
    assert (
        log.add_review(aid, "REJECT", "maksimum düşüş yüksek", root=tmp_path)["status"] == "REJECT"
    )
    assert log.replay(aid, root=tmp_path)["replay_ok"]  # insan kararı replay'i bozmaz
    with pytest.raises(KeyError):
        log.load("yok", root=tmp_path)


def test_setup_c_has_no_gate_labels_and_no_correction():
    sc = scenario("S1-fix")
    result = engine.run(sc["question"], ScriptedModel(sc), "C", "S1-fix")
    texts = [m["content"] for m in result["messages"] if m["role"] == "user"]
    assert not any(t.startswith("[DÜZELT]") for t in texts)
    assert any("İzin verilen etiketler: HOLD, WATCH" in t for t in texts)
    assert not any("Yasak etiketler" in t or "Zorunlu uyarılar" in t for t in texts)
    assert len(result["answers"]) == 1 and not result["validations"][0]["ok"]
