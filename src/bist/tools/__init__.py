"""Deterministik analiz araçları (MCP araçlarının Python karşılıkları). Faz 2.

Kural: veriye yalnızca bist.datastore ile erişilir; bist.pipeline ve ağ
kütüphaneleri import edilemez. Her araç ortak zarfı döndürür (docs/tools.md).
Araç modülleri burada import edilerek kayıt defterine eklenir.
"""

from bist.tools import (
    backtest,
    data_quality,
    fundamentals,
    indicators,
    levels,
    macro_context,
    market,
    patterns,
    relative,
    reversal,
)
from bist.tools.backtest import run_backtest
from bist.tools.core import call_tool, list_tools, to_json, to_mcp_tools, to_ollama_tools
from bist.tools.data_quality import check_data_quality
from bist.tools.fundamentals import calculate_fundamental_change, get_fundamental_metrics
from bist.tools.indicators import calculate_indicators
from bist.tools.levels import find_support_resistance
from bist.tools.macro_context import get_macro_context
from bist.tools.market import get_index_history, get_stock_history
from bist.tools.patterns import test_weekday_pattern
from bist.tools.relative import rank_sector_relative_strength
from bist.tools.reversal import detect_reversal_events

__all__ = [
    "backtest",
    "calculate_fundamental_change",
    "calculate_indicators",
    "check_data_quality",
    "call_tool",
    "data_quality",
    "detect_reversal_events",
    "find_support_resistance",
    "fundamentals",
    "get_fundamental_metrics",
    "get_index_history",
    "get_macro_context",
    "get_stock_history",
    "indicators",
    "levels",
    "list_tools",
    "macro_context",
    "market",
    "patterns",
    "rank_sector_relative_strength",
    "relative",
    "reversal",
    "run_backtest",
    "test_weekday_pattern",
    "to_json",
    "to_mcp_tools",
    "to_ollama_tools",
]
