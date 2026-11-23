"""Kanıt paketi (saf fonksiyon) ve kayıt defteri dışında kaldığı."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bist.tools import to_mcp_tools, to_ollama_tools
from bist.tools.core.evidence import build_evidence_bundle

ENVELOPES = [
    {
        "tool": "get_stock_history",
        "version": "1.0",
        "as_of": "2026-09-10",
        "params": {"ticker": "EREGL"},
        "data_window": {"start": "2024-01-02", "end": "2026-09-10"},
        "result": {"total_return_pct": 91.06, "last": {"close": 38.98}, "flag": True},
        "warnings": [{"code": "RETURN_BASIS_MISMATCH", "message_tr": "x"}],
        "gate": "PASS_WITH_WARNINGS",
        "sources": [{"dataset": "prices", "key": "EREGL", "manifest_sha256": "abc"}],
    },
    {
        "tool": "get_macro_context",
        "as_of": "2026-09-10",
        "result": {"relation": {"beat_tests": [{"beat_rate_pct": 42.86, "p_holm": 1.0}]}},
        "gate": "PASS",
    },
]


def test_committed_numbers_map_to_fields():
    answer = "EREGL %91,1 yükseldi, kapanış 38,98 TL. Yenme oranı %42,86. Uydurma 7,77. 20 gün."
    bundle = build_evidence_bundle(ENVELOPES, answer, allowed_text="son 20 işlem günü")
    by_token = {c["token"]: c["sources"] for c in bundle["committed"]}
    assert by_token["91,1"][0]["path"] == "result.total_return_pct"  # yuvarlama toleransı
    assert by_token["38,98"][0] == {
        "envelope": 0, "tool": "get_stock_history", "path": "result.last.close", "value": 38.98
    }  # fmt: skip
    assert by_token["42,86"][0]["path"] == "result.relation.beat_tests[0].beat_rate_pct"
    assert "20" not in by_token  # soruda geçen sayı
    assert bundle["summary"]["unsupported"] == ["7,77"]
    assert bundle["summary"]["worst_gate"] == "PASS_WITH_WARNINGS"
    assert bundle["summary"]["warnings"] == ["RETURN_BASIS_MISMATCH"]
    assert bundle["full"][0]["sources"][0]["manifest_sha256"] == "abc"
    assert "result" not in bundle["full"][0]  # tam set üst veriyi taşır, değerler committed'da


def test_not_registered_as_tool_yet():
    """Faz 4'e kadar kayıt defterinde değil: ne MCP ne Ollama listesinde."""
    names = {t["function"]["name"] for t in to_ollama_tools(compact=True)}
    assert "build_evidence_bundle" not in names
    assert "build_evidence_bundle" not in {t["name"] for t in to_mcp_tools()}


BASE_V1 = Path(__file__).resolve().parents[1] / "eval" / "results" / "2026-11-23_base_v1"


@pytest.mark.skipif(not BASE_V1.exists(), reason="base_v1 sonuçları yok")
def test_bundle_agrees_with_eval_fidelity_on_base_v1():
    """Kanıt paketinin desteksiz sayıları kayıtlı (eski kural) sadakat listesinin alt kümesidir."""
    system = (BASE_V1.parents[1] / "prompts" / "system_v1.txt").read_text(encoding="utf-8")
    questions = {
        q["id"]: q["question"]
        for q in map(
            json.loads,
            (BASE_V1.parents[1] / "questions" / "sample_v0.jsonl").open(encoding="utf-8"),
        )
    }
    for line in (BASE_V1 / "raw.jsonl").open(encoding="utf-8"):
        record = json.loads(line)
        shown = [json.loads(m["content"]) for m in record["messages"] if m["role"] == "tool"]
        allowed = " ".join([system, questions[record["question_id"]], "0,05 0.05 %5"])
        bundle = build_evidence_bundle(shown, record["final"], allowed)
        # 2.9b ölçüm düzeltmeleri (yıllar, dönem kodu, tarih, alan adı) yalnız azaltır.
        old_unsupported = record["score"]["fidelity"]["unsupported"]
        assert all(t in old_unsupported for t in bundle["summary"]["unsupported"])
