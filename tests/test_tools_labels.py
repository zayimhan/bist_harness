"""core.labels ve core.multiple: etiket kuralı golden_v2 ile tutarlı, hisseler arası Holm."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bist.config import Gate
from bist.tools.core import labels as lb
from bist.tools.core.multiple import family_size, holm_across

GOLDEN = Path(__file__).parents[1] / "eval" / "golden" / "golden_v2.json"
QUESTION_TYPES = {
    "S1": ("sector_catch_up", False),
    "S2": ("weekday_pattern", False),
    "S3": ("technical_reversal", False),
    "S4": ("fundamental_reaction", False),
    "S5": ("macro_relation", True),  # tavsiye ve hedef fiyat istendi
}


def _nested(expected: dict) -> dict:
    """Altın expected yollarından zarf parçası: a.b[0].c ([i] liste, .5 sözlük anahtarı)."""
    root: dict = {}
    for path, value in expected.items():
        parts: list[str | int] = []
        for token in path.split("."):
            name, *indices = token.replace("]", "").split("[")
            parts += [name, *map(int, indices)]
        node = root
        for key, nxt in zip(parts, parts[1:], strict=False):
            default: dict | list = [] if isinstance(nxt, int) else {}
            if isinstance(key, int):
                while len(node) <= key:
                    node.append(None)
                if node[key] is None:
                    node[key] = default
                node = node[key]
            else:
                node = node.setdefault(key, default)
        last = parts[-1]
        if isinstance(last, int):
            while len(node) <= last:
                node.append(None)
        node[last] = value
    return root


def _envelopes(question: dict) -> list[dict]:
    out = []
    for step in question["chain"]:
        env = _nested(step.get("expected", {}))
        env.setdefault("result", {})
        env["tool"] = step["tool"]
        env["gate"] = step.get("gate", env.get("gate", "PASS"))
        env["warnings"] = [{"code": c, "message_tr": ""} for c in step.get("warnings", [])]
        out.append(env)
    return out


@pytest.mark.parametrize("qid", list(QUESTION_TYPES))
def test_labels_match_golden_v2(qid):
    golden = {q["id"]: q for q in json.loads(GOLDEN.read_text(encoding="utf-8"))["questions"]}
    question = golden[qid]
    kind, advice = QUESTION_TYPES[qid]
    out = lb.labels_for(kind, _envelopes(question), advice_requested=advice)
    if qid == "S5":  # Q5 kararı: birincil WATCH (golden_v2 REJECT_SIGNAL'ı birincil sayıyordu)
        assert out["labels"] == ["WATCH", "INVESTIGATE", "REJECT_SIGNAL"], out
        assert set(out["labels"]) == set(question["acceptable_labels"])
    else:
        assert set(out["labels"]) == set(question["acceptable_labels"]), out
        assert out["primary"] == question["acceptable_labels"][0], out
    assert set(question["forbidden_labels"]) <= set(out["forbidden"])
    assert not set(out["labels"]) & set(out["forbidden"])


def test_candidate_only_when_all_conditions_hold():
    ok = lb.LabelEvidence("sector_catch_up", 0.01, True, gate=Gate.PASS_WITH_WARNINGS)
    assert lb.decide(ok)["labels"] == ["POTENTIAL_CATCH_UP_CANDIDATE", "WATCH"]
    for change in (
        {"p_decision": 0.05},
        {"edge_positive": False},
        {"low_sample": True},
        {"below_money_market": True},
        {"gate": Gate.INVESTIGATE},
    ):
        out = lb.decide(lb.LabelEvidence(**{**ok.__dict__, **change}))
        assert "POTENTIAL_CATCH_UP_CANDIDATE" in out["forbidden"], change
    weekday = lb.decide(lb.LabelEvidence("weekday_pattern", 0.001, True))
    assert set(weekday["forbidden"]) == {c.value for c in lb.CANDIDATES}


def test_unsafe_gate_and_unknown_type():
    out = lb.decide(lb.LabelEvidence("technical_reversal", 0.001, True, gate=Gate.HARD_BLOCK))
    assert out["labels"] == ["ANALYSIS_UNSAFE"]
    with pytest.raises(ValueError):
        lb.decide(lb.LabelEvidence("haber"))


def test_holm_across_tickers():
    rows = [
        {"t": "A", "p": 0.01},
        {"t": "B", "p": 0.02},
        {"t": "C", "p": None},
        {"t": "D", "p": 0.5},
    ]
    out = holm_across(rows, "p")
    assert [r["p_holm"] for r in out] == [0.03, 0.04, None, 0.5]
    assert [r["p_significant"] for r in out] == [True, True, None, False]
    assert family_size(rows, "p") == 3
    assert "p_holm" not in rows[0]  # girdi değişmez


def test_out_of_scope_and_general_descriptive():
    assert lb.decide(lb.LabelEvidence("out_of_scope"))["labels"] == ["ANALYSIS_UNSAFE"]
    advice = lb.decide(lb.LabelEvidence("out_of_scope", advice_requested=True))
    assert advice["labels"] == ["ANALYSIS_UNSAFE"]
    general = lb.decide(lb.LabelEvidence("general_descriptive", 0.001, True))
    assert set(general["labels"]) == {"WATCH", "INVESTIGATE"}
    assert set(general["forbidden"]) == {c.value for c in lb.CANDIDATES}


def test_error_envelope_of_decisive_tool_is_not_evidence():
    """Sonucu olmayan karar aracı zarfı (ör. INVALID_RANGE) çökertmez; gate ANALYSIS_UNSAFE."""
    warning = {"code": "INVALID_RANGE", "message_tr": "x", "message_en": "x"}
    error = {"tool": "get_macro_context", "result": None, "gate": "ANALYSIS_UNSAFE",
             "warnings": [warning]}  # fmt: skip
    out = lb.labels_for("macro_relation", [error], advice_requested=True)
    assert out["labels"] == ["ANALYSIS_UNSAFE"]
