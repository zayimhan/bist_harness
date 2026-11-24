"""Uyarı/hata kodlarının İngilizce metinleri ve dile göre model görünümü (message_tr kararı c)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from bist.tools import call_tool
from bist.tools.core import envelope as en
from bist.tools.core.messages import WARNING_EN, english

SRC = Path(__file__).resolve().parents[1] / "src" / "bist"
CODE = re.compile(r"(?:warning|ToolError|error_envelope)\(\s*\"?([A-Z][A-Z0-9_]{2,})\b")


def _codes_in_source() -> set[str]:
    found = set()
    for path in SRC.rglob("*.py"):
        if "pipeline" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        for name in CODE.findall(text):
            found.add(getattr(en, name, name) if name.isupper() and hasattr(en, name) else name)
    constants = re.findall(r'^([A-Z_]+) = "([A-Z_]+)"$', (SRC / "tools/core/universe.py").read_text(
        encoding="utf-8"), re.MULTILINE)  # fmt: skip
    return {dict(constants).get(c, c) for c in found}


def test_every_code_in_source_has_english_text():
    missing = sorted(c for c in _codes_in_source() if c not in WARNING_EN)
    assert not missing, missing
    with pytest.raises(KeyError):
        english("KOD_YOK")


def test_envelope_carries_both_languages_and_view_shows_one():
    full = call_tool("detect_reversal_events", {"ticker": "ASELS", "event_type": "bb_lower_touch"})
    assert all(w["message_tr"] and w["message_en"] for w in full["warnings"])
    tr = call_tool("detect_reversal_events", {"ticker": "ASELS", "event_type": "bb_lower_touch"},
                   view="model")  # fmt: skip
    eng = call_tool("detect_reversal_events", {"ticker": "ASELS", "event_type": "bb_lower_touch"},
                    view="model", lang="en")  # fmt: skip
    assert all(set(w) == {"code", "message_tr"} for w in tr["warnings"])
    assert all(set(w) == {"code", "message_en"} for w in eng["warnings"])


def test_invalid_params_fix_hint_in_english():
    args = {"group": "PERAKENDE", "tickers": ["BIMAS", "MGROS"], "window": 20}
    view = call_tool("rank_sector_relative_strength", args, view="model", lang="en")
    message = view["warnings"][0]["message_en"]
    assert message.startswith("Invalid parameter:") and "Give only one of" in message
    assert "yalnız" not in message


def test_english_views_have_no_turkish_text():
    """Sabit Türkçe sonuç metinleri İngilizce görünümde çevrilir (eksik çeviri test hatası)."""
    import json
    import sys

    sys.path.insert(0, str(Path(__file__).parent))
    import test_tools_view as tv
    from bist.tools.core.messages import TURKISH

    extra = {
        "fund": ("get_fundamental_metrics", {"ticker": "TUPRS", "start": "2024-01-01",
                 "metrics": ["ebitda_margin", "net_debt_to_ebitda"]}),
        "change": ("calculate_fundamental_change", {"ticker": "KCHOL", "start": "2024-01-01"}),
        "macro": ("get_macro_context", {"ticker": "KCHOL", "start": "2024-01-01"}),
        "week": ("test_weekday_pattern", {"ticker": "THYAO", "pattern": {"type": "week_sequence",
                 "signs": "DDDUU"}, "in_sample": {"start": "2024-01-01", "end": "2025-12-31"}}),
    }  # fmt: skip
    found = []
    for stock, group, index in [("THYAO", "BANKA", "XU100"), ("TUPRS", "PERAKENDE", "XBANK")]:
        for key, (tool, args) in {**tv._calls(stock, group, index), **extra}.items():
            view = call_tool(tool, args, view="model", lang="en")
            text = json.dumps(view, ensure_ascii=False)
            if TURKISH.search(text):
                found.append((key, TURKISH.findall(text)[:3]))
    assert not found, found
