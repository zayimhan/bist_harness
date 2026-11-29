"""bist-ui sözleşme testi (docs/ui_design.md §5, §9): bist-ft'nin gerçek günlükleri (fmt_v2, eski
alanı eksik günlük ve fmt_v1 dahil) ve bist-ft2'nin biçimindeki öğretmen konuşmaları (fmt_v3,
generator_v2) arayüzün veri katmanından hatasız ve veri düşürmeden geçer; görünüm şeması iki
biçimde aynı; bilinmeyen alan/mesaj/olay genel görünüme düşer. Ön yüz veri katmanı (TS) node ile.
Fixture'lar: tests/fixtures/ui/make_fixtures.py."""

from __future__ import annotations

import copy
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from bist.harness import format as fm
from bist.harness import log as hlog
from bist.ui import reviews
from bist.ui.view import CONTRACT, analysis_view

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "ui"
V2 = sorted(p.name for p in (FIXTURES / "logs_fmt_v2").iterdir() if p.is_dir())
V3 = sorted(p.name for p in (FIXTURES / "logs_fmt_v3").iterdir() if p.is_dir())


def view_of(folder: str, aid: str) -> tuple[dict, dict, list, list]:
    root = FIXTURES / folder
    log, messages, records = hlog.load(aid, root)
    view = analysis_view(log, messages, records, reviews.history(aid, root))
    json.dumps(view, ensure_ascii=False)  # JSON'a dökülebilir
    return view, log, messages, records


def _no_data_dropped(view, log, messages, records):
    assert [t["content"] for t in view["timeline"]] == [m.get("content") or "" for m in messages]
    assert [t["index"] for t in view["timeline"]] == list(range(len(messages)))
    assert view["calls"] == log.get("calls", [])
    assert [e["eid"] for e in view["envelopes"]] == [eid for eid, _ in records]
    assert view["answer"]["raw"] == (log.get("delivered") or log.get("final") or "")
    assert view["validations"] == log.get("validations", [])
    assert set(view["extra"]) == set(log) - CONTRACT
    assert view["header"]["model"]


@pytest.mark.parametrize("aid", V2)
def test_fmt_v2_logs_pass_data_layer(aid):
    view, log, messages, records = view_of("logs_fmt_v2", aid)
    _no_data_dropped(view, log, messages, records)


@pytest.mark.parametrize("aid", V3)
def test_fmt_v3_teacher_conversations_pass_data_layer(aid):
    view, log, messages, records = view_of("logs_fmt_v3", aid)
    _no_data_dropped(view, log, messages, records)
    assert view["header"]["format"] == fm.FORMAT_V3 and view["header"]["model"] == "bist-ft2"
    assert view["answer"]["parsed"]


def test_view_schema_is_the_same_for_both_formats():
    shapes = {}
    for folder, aids in (("logs_fmt_v2", V2), ("logs_fmt_v3", V3)):
        for aid in aids:
            view = view_of(folder, aid)[0]
            shapes.setdefault(folder, set()).add(
                (tuple(view), tuple(view["header"]), tuple(view["answer"]), tuple(view["review"]))
            )
    assert len(shapes["logs_fmt_v2"] | shapes["logs_fmt_v3"]) == 1


def test_fixtures_cover_the_behaviours():
    kinds, codes, delivered, formats = set(), set(), set(), set()
    for folder, aids in (("logs_fmt_v2", V2), ("logs_fmt_v3", V3)):
        for aid in aids:
            view = view_of(folder, aid)[0]
            kinds |= {t["kind"] for t in view["timeline"]}
            codes |= {t.get("code") for t in view["timeline"] if t.get("code")}
            delivered.add(view["delivered_by"])
            formats.add(view["header"]["format"])
    assert {"correction", "harness_tool_message", "state", "call", "tool_result"} <= kinds
    assert {"ENTITY_MISMATCH", "REPEATED_ARGUMENTS"} <= codes
    assert {"model", "harness_template", "validator_fallback"} <= delivered
    assert {fm.FORMAT_V1, fm.FORMAT_V2, fm.FORMAT_V3} <= formats


def test_unknown_fields_messages_and_envelopes_fall_back_to_generic(tmp_path):
    aid = V3[0]
    shutil.copytree(FIXTURES / "logs_fmt_v3" / aid, tmp_path / aid)
    log_path = tmp_path / aid / "log.json"
    log = json.loads(log_path.read_text("utf-8"))
    log |= {"brand_new_field": {"x": 1}, "gate": {**(log.get("gate") or {}), "new_gate": "Z"}}
    log["delivered_by"] = "some_future_mode"
    log_path.write_text(json.dumps(log, ensure_ascii=False), "utf-8")
    msg_path = tmp_path / aid / "messages.json"
    messages = json.loads(msg_path.read_text("utf-8"))
    messages += [{"role": "observer", "content": "?"}, {"role": "tool", "content": "not json"}]
    msg_path.write_text(json.dumps(messages, ensure_ascii=False), "utf-8")
    loaded, msgs, records = hlog.load(aid, tmp_path)
    records = copy.deepcopy(records)
    records[0][1]["unexpected"] = [1, 2]
    view = analysis_view(loaded, msgs, records)
    assert view["extra"]["brand_new_field"] == {"x": 1}
    assert view["delivered_by"] == "some_future_mode"
    assert [t["kind"] for t in view["timeline"][-2:]] == ["generic", "generic"]


def test_frontend_data_layer_accepts_all_fixture_views(tmp_path):
    """Ön yüz veri katmanı (ui/src/data/live.ts) tüm görünümleri hatasız işler (node gerekir)."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("node yok")
    expected = {}
    for folder, aids in (("logs_fmt_v2", V2), ("logs_fmt_v3", V3)):
        for aid in aids:
            view, log, _, _ = view_of(folder, aid)
            name = f"{folder}__{aid}.json"
            (tmp_path / name).write_text(json.dumps(view, ensure_ascii=False), "utf-8")
            expected[name] = view
    out = subprocess.run(
        [node, "--experimental-strip-types", "--no-warnings", str(ROOT / "ui/scripts/contract.mjs"),
         str(tmp_path)],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )  # fmt: skip
    assert out.returncode == 0, out.stderr[-2000:]
    got = json.loads(out.stdout)
    assert set(got) == set(expected)
    for name, view in expected.items():
        calls = [t for t in view["timeline"] if t["kind"] == "call"]
        assert got[name]["calls"] == len(calls), name
        assert got[name]["has_result"] and got[name]["other"] == 0
        assert got[name]["states"] == list(dict.fromkeys(
            t["state"] for t in view["timeline"] if t["kind"] == "state"))  # fmt: skip
