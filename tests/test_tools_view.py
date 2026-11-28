"""Model görünümü ve sıkıştırılmış şema: ortak kurallar ve token bütçeleri (docs/tools.md)."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from bist import config
from bist.datastore import clear_cache
from bist.tools import call_tool, to_ollama_tools
from bist.tools.core.registry import to_model_view
from bist.tools.core.view import MODEL_VIEW_BUDGET, estimate_tokens, model_view, prune, short

# Tüm araçların sıkıştırılmış şeması için ara tavan (eval şu an tüm araçları verir).
# Faz 4 router hedefi istek başına alt küme <= 2.500 token; testi Faz 4'te (docs/tools.md).
SCHEMA_BUDGET = 4000
DAYS = pd.bdate_range(config.DATA_START, config.ANALYSIS_DATE, name="date")
ALL_HORIZONS = [1, 3, 5, 10, 20]


def _calls(stock: str, group: str, index: str) -> dict[str, dict]:
    """Araç başına en büyük görünümü üreten temsilî çağrılar."""
    periods = {
        "in_sample": {"start": "2024-01-01", "end": "2025-12-31"},
        "out_of_sample": {"start": "2026-01-01", "end": "2026-09-10"},
    }
    return {
        "get_stock_history": ("get_stock_history", {"ticker": stock, "start": "2026-01-01"}),
        "get_index_history": ("get_index_history", {"index": index, "start": "2026-01-01"}),
        "calculate_indicators": (
            "calculate_indicators",
            {"ticker": stock, "start": "2026-06-01", "tail_days": 20},
        ),
        "detect_reversal_events": (
            "detect_reversal_events",
            {
                "ticker": stock,
                "start": "2024-01-01",
                "horizons": [1, 2, 3, 5, 10, 20],
                "conditions": ["rsi_low", "high_volume", "supertrend_down", "below_cloud"],
            },
        ),
        "detect_reversal_events#1_3_5_10": (
            "detect_reversal_events",
            {
                "ticker": stock,
                "start": "2024-01-01",
                "horizons": [1, 3, 5, 10],
                "conditions": ["rsi_low", "high_volume", "supertrend_down", "below_cloud"],
            },
        ),
        "rank_sector_relative_strength": ("rank_sector_relative_strength", {"group": group}),
        "run_backtest": (
            "run_backtest",
            {
                "strategy": "sector_catch_up",
                "start": "2024-01-01",
                "group": group,
                "horizons": ALL_HORIZONS,
                "split_date": "2025-06-01",
            },
        ),
        "test_weekday_pattern#weekday": (
            "test_weekday_pattern",
            {"ticker": stock, "pattern": "weekday_effect", **periods},
        ),
        "test_weekday_pattern#large_move": (
            "test_weekday_pattern",
            {
                "ticker": stock,
                "pattern": {
                    "type": "large_move_reversal",
                    "threshold_pct": 1.5,
                    "horizons": [1, 2, 3, 5, 10],
                },
                **periods,
            },
        ),
    }


def _over_budget(calls: dict) -> dict[str, int]:
    sizes = {
        key: estimate_tokens(call_tool(name, args, view="model"))
        for key, (name, args) in calls.items()
    }
    for key, (name, args) in calls.items():
        assert call_tool(name, args)["result"] is not None, key  # görünüm boş hata zarfı olmasın
    return {key: size for key, size in sizes.items() if size > MODEL_VIEW_BUDGET}


@pytest.fixture
def synthetic(price_dir, monkeypatch):
    monkeypatch.setattr(config, "UNIVERSE", {s: "" for s in ["AAA", "BBB", "CCC"]})
    monkeypatch.setattr(config, "PEER_ONLY", {})
    monkeypatch.setattr(config, "INDICES", {"XU100": "XU100.IS"})
    monkeypatch.setattr(config, "PEER_GROUPS", {"G3": ["AAA", "BBB", "CCC"]})
    monkeypatch.setattr(config, "GROUP_BENCHMARKS", {})
    for i, symbol in enumerate(["AAA", "BBB", "CCC", "XU100"]):
        rng = np.random.default_rng(i)
        close = 100 * np.exp(np.cumsum(rng.normal(0.0005, 0.02, len(DAYS))))
        pd.DataFrame(
            {
                "open": close * (1 + rng.normal(0, 0.005, len(DAYS))),
                "high": close * 1.02,
                "low": close * 0.98,
                "close": close,
                "adj_close": close,
                "volume": rng.uniform(5e5, 2e6, len(DAYS)),
            },
            index=DAYS,
        ).to_parquet(price_dir / f"{symbol}.parquet")
    (config.REFERENCE_DIR / "policy_rate_decisions.csv").write_text(
        "decision_date,announced_at,rate,change_bp,source_url\n"
        "2023-12-21,2023-12-21 14:00,40,0,test\n",
        encoding="utf-8",
    )
    clear_cache()


def test_model_view_budget_synthetic(synthetic):
    over = _over_budget(_calls("AAA", "G3", "XU100"))
    assert not over, f"model görünümü bütçeyi ({MODEL_VIEW_BUDGET} token) aşan araçlar: {over}"


REAL = [config.PRICE_DIR / f"{s}.parquet" for s in ["ASELS", "BIMAS", "MGROS", "MAVI", "XU100"]]


@pytest.mark.skipif(not all(p.exists() for p in REAL), reason="gerçek fiyat verisi yok")
def test_model_view_budget_real_data():
    over = _over_budget(_calls("ASELS", "PERAKENDE", "XU100"))
    assert not over, f"model görünümü bütçeyi ({MODEL_VIEW_BUDGET} token) aşan araçlar: {over}"


def test_common_rules():
    envelope = {
        "tool": "t",
        "version": "1.0",
        "as_of": "2026-09-10",
        "params": {"a": 1},
        "sources": [{"dataset": "prices"}],
        "data_window": {"start": "2026-01-01", "end": None},
        "result": {"x": 1, "empty": [], "none": None, "nested": {"y": None}},
        "n_observations": 5,
        "incomplete": {"count": 0, "reason": None},
        "warnings": [{"code": "W", "message_tr": "Birinci cümle. İkinci cümle uzun açıklama."}],
        "gate": "PASS",
    }
    view = model_view(envelope)
    assert view == {
        "tool": "t",
        "as_of": "2026-09-10",
        "data_window": {"start": "2026-01-01"},
        "result": {"x": 1},
        "n_observations": 5,
        "warnings": [{"code": "W", "message_tr": "Birinci cümle."}],
        "gate": "PASS",
    }
    assert short("x" * 300).endswith("…") and len(short("x" * 300)) == 160
    assert prune({"a": [None, {}, 1]}) == {"a": [1]}
    assert (
        short("4. çeyrek yaklaşık. Ek açıklama.") == "4. çeyrek yaklaşık."
    )  # sayıdan sonra bölmez
    assert short("Hisse, ör. THYAO. Ek.") == "Hisse, ör. THYAO."


def test_error_envelope_keeps_full_message():
    env = call_tool(
        "detect_reversal_events",
        {"ticker": "ASELS", "start": "2024-01-01", "conditions": ["rsi_trough"]},
        view="model",
    )
    assert env["result"] is None and env["gate"] == "ANALYSIS_UNSAFE"
    assert "rsi_low" in env["warnings"][0]["message_tr"]  # geçerli değer listesi kırpılmaz
    assert "params" not in env and "sources" not in env


def test_model_view_matches_full_envelope(synthetic):
    args = {"ticker": "AAA", "start": "2026-06-01"}
    full = call_tool("get_stock_history", args)
    assert call_tool("get_stock_history", args, view="model") == to_model_view(
        "get_stock_history", full
    )


def _walk(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk(value)


def test_compact_schema_budget_and_content():
    compact = to_ollama_tools(compact=True)
    full = {t["function"]["name"]: t["function"] for t in to_ollama_tools()}
    assert estimate_tokens(compact) <= SCHEMA_BUDGET, estimate_tokens(compact)
    assert not any("title" in node or "$ref" in node for node in _walk(compact))
    tools = {t["function"]["name"]: t["function"] for t in compact}
    reversal = tools["detect_reversal_events"]["parameters"]["properties"]
    assert "bb_lower_touch" in reversal["event_type"]["enum"]
    assert "rsi_low" in reversal["conditions"]["items"]["enum"]
    backtest = tools["run_backtest"]["parameters"]["properties"]
    assert backtest["strategy"]["enum"] == [
        "sector_catch_up",
        "reversal_event",
        "variant_a",
        "variant_b",
        "variant_c",
        "variant_d",
    ]
    assert "technical_confirm" in backtest["strategy_params"]["properties"]
    assert "window" not in backtest["strategy_params"]["properties"]  # gelişmiş eşik
    assert "hold" in backtest  # B1 (2026-11-29): sorudaki tutma süresi ("5 gün tut") görünür
    pattern = tools["test_weekday_pattern"]["parameters"]["properties"]["pattern"]
    assert set(pattern["properties"]["type"]["enum"]) == {
        "weekday_effect",
        "week_sequence",
        "streak_reversal",
        "large_move_reversal",
    }
    # B1 (2026-11-29): sorunun belirlediği örüntü alanları görünür; yalnız primary_horizon gizli.
    assert {"condition_days", "n", "m", "threshold_pct", "horizons"} <= set(pattern["properties"])
    assert "primary_horizon" not in pattern["properties"]
    assert "params" not in tools["calculate_indicators"]["parameters"]["properties"]
    assert "params" in json.dumps(full["calculate_indicators"]["parameters"])  # tam şemada var
    for name in ("run_backtest", "rank_sector_relative_strength"):
        assert "yalnız biri" in tools[name]["description"]
    assert "Gelişmiş eşikler" in tools["run_backtest"]["description"]


def test_compact_schema_has_no_concrete_examples():
    """Şemada somut hisse veya grup örneği yok (base_v2 S4'te TUPRS için PERAKENDE izi).

    Endeks listesi (XU100, XBANK, XUSIN) örnek değil, geçerli değer kümesidir.
    """
    import re

    names = set(config.UNIVERSE) | set(config.PEER_ONLY) | set(config.PEER_GROUPS)
    pattern = re.compile(r"\b(" + "|".join(sorted(names, key=len, reverse=True)) + r")\b")
    found = [
        (tool["function"]["name"], m.group(0))
        for tool in to_ollama_tools(compact=True)
        for m in pattern.finditer(json.dumps(tool, ensure_ascii=False))
    ]
    assert found == []


def test_compact_schema_has_no_parameter_value_examples():
    """Şemada "ör./e.g." ile somut parametre değeri yok (bist-ft2 (a), 2026-11-29): "ör. DDDUU" ve
    "ör. rsi_low, high_volume" modelleri o değere sabitliyordu (docs/finetune_v2_design.md §3)."""
    import re

    example = re.compile(r"\b(?:ör|örn|e\.g|eg)\.|\bfor example\b|\börneğin\b", re.IGNORECASE)
    text = {t["function"]["name"]: json.dumps(t, ensure_ascii=False)
            for t in to_ollama_tools(compact=True)}  # fmt: skip
    assert {name for name, s in text.items() if example.search(s)} == set()
    assert "DDDUU" not in text["test_weekday_pattern"]
    for field in ("condition_days", "threshold_pct"):  # B1: sorudaki örüntü alanları görünür
        assert field in text["test_weekday_pattern"]


def test_descriptions_carry_usage_rules():
    tools = {t["function"]["name"]: t["function"] for t in to_ollama_tools(compact=True)}
    assert tools["get_macro_context"]["description"].startswith(
        "Bir hissenin kurla ilişkisi ve 'kur yükselince hisse yükselir'"
    )
    assert tools["get_fundamental_metrics"]["description"].startswith("En fazla 6 metrikle")
    assert "ayrı sektör sıralaması gerekmez" in tools["calculate_fundamental_change"]["description"]


def test_compact_schema_uses_ollama_key_order():
    """Ollama şemayı type, items, description, enum sırasıyla yazar; biz de öyle üretiriz."""
    from bist.tools.core.schema import PROPERTY_ORDER

    for tool in to_ollama_tools(compact=True):
        params = tool["function"]["parameters"]
        assert list(params)[0] == "type"
        for prop in params["properties"].values():
            keys = [k for k in prop if k in PROPERTY_ORDER]
            assert keys == [k for k in PROPERTY_ORDER if k in prop]
            extras = [i for i, k in enumerate(prop) if k not in PROPERTY_ORDER]
            assert all(i >= len(keys) for i in extras)  # format vb. en sonda
