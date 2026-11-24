"""Araç kayıt defteri: ad, açıklama, parametre şeması ve çağrı.

Her araç `@register` ile pydantic parametre modeli ve açıklamasıyla kaydedilir.
Şemalar tek yerden alınır ve model çerçevelerinin biçimine çevrilir:

    to_ollama_tools()              -> [{"type": "function", "function": {...}}] (tam şema)
    to_ollama_tools(compact=True)  -> modele verilen sıkıştırılmış şema (core/schema.py)
    to_mcp_tools()                 -> [{"name", "description", "inputSchema"}] (tam şema)

`call_tool(name, arguments, view)` modelin (ve harness'in) kullandığı yoldur: hiçbir
zaman istisna fırlatmaz, her durumda zarf döndürür. Geçersiz parametre ve araç
hataları gate=ANALYSIS_UNSAFE, analiz tarihi sonrası istekler gate=HARD_BLOCK olur.
view="model" ise zarfın model görünümü döner (core/view.py).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal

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
from bist.tools.core.schema import compact_schema
from bist.tools.core.view import model_view

ResultView = Callable[[dict, dict], dict]
ADVANCED_NOTE = " Gelişmiş eşikler var; gerekmedikçe varsayılanları kullan."


@dataclass(frozen=True)
class ToolSpec:
    """Kayıtlı bir aracın tanımı."""

    name: str
    version: str
    description_tr: str
    params: type[BaseModel]
    run: Callable[[BaseModel], dict]
    result_view: ResultView | None = None  # model görünümünde result kısaltması
    short_description: str | None = None  # sıkıştırılmış şemada tek cümle
    advanced: tuple[str, ...] = field(default=())  # sıkıştırılmış şemadan çıkan alanlar

    def json_schema(self) -> dict:
        return self.params.model_json_schema()

    def compact_json_schema(self) -> dict:
        return compact_schema(self.json_schema(), self.advanced)

    def compact_description(self) -> str:
        text = self.short_description or self.description_tr
        return text + (ADVANCED_NOTE if self.advanced else "")


_REGISTRY: dict[str, ToolSpec] = {}


def register(
    name: str,
    version: str,
    description_tr: str,
    params: type[BaseModel],
    *,
    result_view: ResultView | None = None,
    short_description: str | None = None,
    advanced: tuple[str, ...] = (),
) -> Callable[[Callable[[BaseModel], dict]], Callable[[BaseModel], dict]]:
    """Aracı kayıt defterine ekleyen dekoratör (aynı ad iki kez kaydedilemez)."""

    def decorator(run: Callable[[BaseModel], dict]) -> Callable[[BaseModel], dict]:
        if name in _REGISTRY:
            raise ValueError(f"{name} zaten kayıtlı")
        _REGISTRY[name] = ToolSpec(
            name, version, description_tr, params, run, result_view, short_description, advanced
        )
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


def to_ollama_tools(compact: bool = False) -> list[dict]:
    """Ollama `tools` biçimi (OpenAI function calling ile aynı).

    compact=True: sıkıştırılmış şema ve tek cümlelik açıklama (modele verilen liste).
    """
    return [
        {
            "type": "function",
            "function": {
                "name": spec.name,
                "description": spec.compact_description() if compact else spec.description_tr,
                "parameters": spec.compact_json_schema() if compact else spec.json_schema(),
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


def _validation_message(error: ValidationError) -> tuple[str, str]:
    """(tr, en): pydantic'in kendi mesajları İngilizcedir; doğrulayıcılar ParamError ile iki dil."""
    tr, en = [], []
    for e in error.errors():
        loc = ".".join(str(p) for p in e["loc"])
        msg = e["msg"].removeprefix("Value error, ")
        cause = (e.get("ctx") or {}).get("error")
        tr.append(f"{loc or 'girdi'}: {msg}")
        en.append(f"{loc or 'input'}: {getattr(cause, 'message_en', msg)}")
    return "Geçersiz parametre: " + "; ".join(tr), "Invalid parameter: " + "; ".join(en)


def call_tool(
    name: str, arguments: dict, view: Literal["full", "model"] = "full", lang: str = "tr"
) -> dict:
    """Aracı adıyla çağırır; her durumda zarf döndürür (view="model": model görünümü, lang dili)."""
    envelope = _call(name, arguments)
    if view == "model":
        return to_model_view(name, envelope, lang)
    return envelope


def to_model_view(name: str, envelope: dict, lang: str = "tr") -> dict:
    """Tam zarfın model görünümü (karar günlüğünden yeniden üretmek için); uyarılar lang dilinde."""
    spec = _REGISTRY.get(name)
    return model_view(envelope, spec.result_view if spec else None, lang)


def _call(name: str, arguments: dict) -> dict:
    spec = _REGISTRY.get(name)
    if spec is None:
        known = ", ".join(sorted(_REGISTRY))
        message = f"Bilinmeyen araç: {name}. Kayıtlı araçlar: {known}"
        english = f"Unknown tool: {name}. Registered tools: {known}"
        return error_envelope(
            name, "", arguments, UNKNOWN_TOOL, message, config.Gate.ANALYSIS_UNSAFE, english
        )
    try:
        params = spec.params.model_validate(arguments)
    except ValidationError as error:
        tr, en = _validation_message(error)
        return error_envelope(
            name, spec.version, arguments, INVALID_PARAMS, tr, config.Gate.ANALYSIS_UNSAFE, en
        )
    normalized = params.model_dump()
    try:
        return spec.run(params)
    except LookAheadError as error:
        message = f"Analiz tarihinden ({config.ANALYSIS_DATE}) sonrası istenemez: {error}"
        english = f"Data after the analysis date ({config.ANALYSIS_DATE}) cannot be used: {error}"
        return error_envelope(
            name, spec.version, normalized, LOOK_AHEAD, message, config.Gate.HARD_BLOCK, english
        )
    except ToolError as error:
        return error_envelope(
            name,
            spec.version,
            normalized,
            error.code,
            error.message_tr,
            config.Gate.ANALYSIS_UNSAFE,
            error.message_en,
        )
