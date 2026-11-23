"""Deterministik analiz araçları (MCP araçlarının Python karşılıkları). Faz 2.

Kural: veriye yalnızca bist.datastore ile erişilir; bist.pipeline ve ağ
kütüphaneleri import edilemez. Her araç ortak zarfı döndürür (docs/tools.md).
Araç modülleri burada import edilerek kayıt defterine eklenir.
"""

from bist.tools import indicators, market
from bist.tools.core import call_tool, list_tools, to_json, to_mcp_tools, to_ollama_tools
from bist.tools.indicators import calculate_indicators
from bist.tools.market import get_index_history, get_stock_history

__all__ = [
    "calculate_indicators",
    "call_tool",
    "get_index_history",
    "get_stock_history",
    "indicators",
    "list_tools",
    "market",
    "to_json",
    "to_mcp_tools",
    "to_ollama_tools",
]
