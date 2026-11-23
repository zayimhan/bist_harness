"""Araç kayıt defteri: ad, açıklama, parametre şeması ve çağrı.

Her araç `@register` ile pydantic parametre modeli ve açıklamasıyla kaydedilir.
Şemalar tek yerden alınır ve model çerçevelerinin biçimine çevrilir:

    to_ollama_tools()  -> [{"type": "function", "function": {name, description, parameters}}]
    to_mcp_tools()     -> [{"name", "description", "inputSchema"}]

`call_tool(name, arguments)` modelin (ve harness'in) kullandığı yoldur: hiçbir
zaman istisna fırlatmaz, her durumda zarf döndürür. Geçersiz parametre ve araç
hataları gate=ANALYSIS_UNSAFE, analiz tarihi sonrası istekler gate=HARD_BLOCK olur.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from pydantic import BaseModel, ValidationError

from bist import config
from bist.datastore import LookAheadError
from bist.tools.core.envelope import (
    INVALID_PARAMS,
    LOOK_AHEAD,
    UNKNOWN_TOOL,
    ToolError,
    error_envelope,
)


@dataclass(frozen=True)
class ToolSpec:
    """Kayıtlı bir aracın tanımı."""

    name: str
    version: str
    description_tr: str
    params: type[BaseModel]
    run: Callable[[BaseModel], dict]

    def json_schema(self) -> dict:
        return self.params.model_json_schema()


_REGISTRY: dict[str, ToolSpec] = {}


def register(
    name: str, version: str, description_tr: str, params: type[BaseModel]
) -> Callable[[Callable[[BaseModel], dict]], Callable[[BaseModel], dict]]:
    """Aracı kayıt defterine ekleyen dekoratör (aynı ad iki kez kaydedilemez)."""

    def decorator(run: Callable[[BaseModel], dict]) -> Callable[[BaseModel], dict]:
        if name in _REGISTRY:
            raise ValueError(f"{name} zaten kayıtlı")
        _REGISTRY[name] = ToolSpec(name, version, description_tr, params, run)
        return run

    return decorator


def get_tool(name: str) -> ToolSpec:
    return _REGISTRY[name]


def list_tools() -> list[ToolSpec]:
    """Kayıtlı araçlar (ada göre sıralı)."""
    return [_REGISTRY[name] for name in sorted(_REGISTRY)]


def json_schemas() -> dict[str, dict]:
    """Araç adı -> parametre JSON şeması."""
    return {spec.name: spec.json_schema() for spec in list_tools()}


def to_ollama_tools() -> list[dict]:
    """Ollama `tools` biçimi (OpenAI function calling ile aynı)."""
    return [
        {
            "type": "function",
            "function": {
                "name": spec.name,
                "description": spec.description_tr,
                "parameters": spec.json_schema(),
            },
        }
        for spec in list_tools()
    ]


def to_mcp_tools() -> list[dict]:
    """MCP `tools/list` biçimi."""
    return [
        {"name": spec.name, "description": spec.description_tr, "inputSchema": spec.json_schema()}
        for spec in list_tools()
    ]


def _validation_message(error: ValidationError) -> str:
    parts = [f"{'.'.join(str(p) for p in e['loc']) or 'girdi'}: {e['msg']}" for e in error.errors()]
    return "Geçersiz parametre: " + "; ".join(parts)


def call_tool(name: str, arguments: dict) -> dict:
    """Aracı adıyla çağırır; her durumda zarf döndürür."""
    spec = _REGISTRY.get(name)
    if spec is None:
        message = f"Bilinmeyen araç: {name}. Kayıtlı araçlar: {', '.join(sorted(_REGISTRY))}"
        return error_envelope(
            name, "", arguments, UNKNOWN_TOOL, message, config.Gate.ANALYSIS_UNSAFE
        )
    try:
        params = spec.params.model_validate(arguments)
    except ValidationError as error:
        return error_envelope(
            name,
            spec.version,
            arguments,
            INVALID_PARAMS,
            _validation_message(error),
            config.Gate.ANALYSIS_UNSAFE,
        )
    normalized = params.model_dump()
    try:
        return spec.run(params)
    except LookAheadError as error:
        message = f"Analiz tarihinden ({config.ANALYSIS_DATE}) sonrası istenemez: {error}"
        return error_envelope(
            name, spec.version, normalized, LOOK_AHEAD, message, config.Gate.HARD_BLOCK
        )
    except ToolError as error:
        return error_envelope(
            name,
            spec.version,
            normalized,
            error.code,
            error.message_tr,
            config.Gate.ANALYSIS_UNSAFE,
        )
