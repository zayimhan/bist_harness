"""research/ çerçevesi: sayı biçimi, kanıt denetimi, determinizm (gerçek veri yoksa atlanır)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from bist import config

RESEARCH = Path(__file__).resolve().parents[1] / "research"
sys.path.insert(0, str(RESEARCH))

import build_reports  # noqa: E402
import common  # noqa: E402


def test_turkish_number_format():
    assert common.num(1234.5) == "1.234,50"
    assert common.num(-0.88) == "−0,88"
    assert common.num(6424) == "6.424"
    assert common.num(None) == "—"
    assert common.p(0.0156) == "0,0156"


def test_get_dotted_path():
    node = {"a": {"5": {"p": 0.1}}, "b": [{"c": 2}]}
    assert common.get(node, "a.5.p") == 0.1
    assert common.get(node, "b[0].c") == 2
    assert common.get(node, "a.9.p", "yok") == "yok"


def _run_with(value):
    run = common.Run("t")
    run._add({"tool": "x", "result": {"hit_rate_pct": value}, "warnings": [], "gate": "PASS"})
    return run


def test_evidence_check_rejects_unsupported_numbers():
    doc = common.Doc()
    doc.text("Ufuk 5 gün ve eşik %0,5 sabit metindir.")
    doc.data(f"İsabet %{common.num(71.05)}.")
    common.check_evidence(_run_with(71.05), doc.render(), doc.static)
    doc.data("Uydurulmuş: %63,17.")
    with pytest.raises(common.ReportError, match="63,17"):
        common.check_evidence(_run_with(71.05), doc.render(), doc.static)


def test_derived_envelope_supports_numbers():
    run = _run_with(1.0)
    run.derived("say", {"n_significant": 7}, ["E1"])
    doc = common.Doc()
    doc.data("Anlamlı hisse: 7.")
    common.check_evidence(run, doc.render(), doc.static)
    assert run.calls[-1].eid == "E2" and run.calls[-1].envelope["tool"] == "research.derived"


NEEDED = [config.PRICE_DIR / f"{s}.parquet" for s in ["ASELS", "TUPRS", "XU100"]]


@pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="gerçek fiyat verisi yok")
def test_report_01_is_byte_identical_and_has_header(tmp_path):
    outputs = []
    for name in ("a", "b"):
        out = tmp_path / name
        assert (
            build_reports.main(["--allow-dirty", "--only", "01_reversal", "--out", str(out)]) == 0
        )
        outputs.append(out)
    first, second = (o / "01_reversal.md" for o in outputs)
    assert first.read_bytes() == second.read_bytes()
    text = first.read_text(encoding="utf-8")
    for needle in (
        "Analiz tarihi (as_of): 2026-09-10",
        "Commit: `",
        "Veri parmak izi",
        "strategies_v1",
    ):
        assert needle in text
    files = sorted(p.name for p in (outputs[0] / "envelopes").iterdir())
    assert files == sorted(p.name for p in (outputs[1] / "envelopes").iterdir())
    for name in files:
        a = (outputs[0] / "envelopes" / name).read_bytes()
        assert a == (outputs[1] / "envelopes" / name).read_bytes()
