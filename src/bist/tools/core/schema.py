"""Sıkıştırılmış parametre şeması (modele verilen araç listesi için; docs/tools.md).

Tam şema (pydantic) doğrulama ve MCP için olduğu gibi kalır. Sıkıştırılmış şemada:
    - $ref'ler içe gömülür; title, default, sayısal sınırlar ve additionalProperties atılır;
    - `X | None` yalnız X olur; nesne birleşimleri (strateji/örüntü türleri) tek nesnede
      birleştirilir, ayırt edici alan (type) enum olur;
    - açıklamalar ilk cümleye indirilir;
    - seçim parametreleri (enum) kalır; ToolSpec.advanced ile verilen sayısal ince ayar
      parametreleri çıkarılır (sunucu yine kabul eder).
"""

from __future__ import annotations

import copy
from typing import Any

from bist.tools.core.view import first_sentence

DROP = {
    "title",
    "default",
    "additionalProperties",
    "discriminator",
    "minimum",
    "maximum",
    "exclusiveMinimum",
    "exclusiveMaximum",
    "minItems",
    "maxItems",
    "minLength",
    "maxLength",
    "pattern",
}


def _resolve(node: Any, defs: dict) -> Any:
    if isinstance(node, dict):
        if "$ref" in node:
            target = defs[node["$ref"].split("/")[-1]]
            merged = _resolve(copy.deepcopy(target), defs)
            extra = {k: v for k, v in node.items() if k != "$ref"}
            return merged | _resolve(extra, defs)
        return {k: _resolve(v, defs) for k, v in node.items() if k != "$defs"}
    if isinstance(node, list):
        return [_resolve(v, defs) for v in node]
    return node


def _merge_objects(variants: list[dict]) -> dict:
    """Nesne birleşimini tek nesneye çevirir; sabit (const/tek enum) alanlar enum'da birleşir."""
    properties: dict[str, dict] = {}
    for variant in variants:
        for name, prop in variant.get("properties", {}).items():
            values = prop.get("enum") or ([prop["const"]] if "const" in prop else None)
            if name in properties and values is not None:
                existing = properties[name].setdefault("enum", [])
                properties[name]["enum"] = existing + [v for v in values if v not in existing]
                properties[name].pop("const", None)
            elif name not in properties:
                properties[name] = dict(prop)
                if "const" in prop:
                    properties[name]["enum"] = [properties[name].pop("const")]
    required = set.intersection(*(set(v.get("required", [])) for v in variants))
    merged = {"type": "object", "properties": properties}
    if required:
        merged["required"] = sorted(required)
    return merged


def _simplify(node: Any) -> Any:
    if isinstance(node, list):
        return [_simplify(v) for v in node]
    if not isinstance(node, dict):
        return node
    properties = node.get("properties")
    node = {k: _simplify(v) for k, v in node.items() if k not in DROP and k != "properties"}
    if isinstance(properties, dict):  # alan adları anahtar sözcük değildir (ör. "pattern")
        node["properties"] = {name: _simplify(prop) for name, prop in properties.items()}
    for key in ("anyOf", "oneOf"):
        if key in node:
            options = [o for o in node.pop(key) if o.get("type") != "null"]
            if len(options) == 1:
                node = options[0] | node
            elif all(o.get("type") == "object" for o in options):
                node = _merge_objects(options) | node
            else:
                node[key] = options
    if "description" in node and isinstance(node["description"], str):
        node["description"] = first_sentence(node["description"])
    return node


def _drop_path(schema: dict, path: str) -> None:
    parts = path.split(".")
    node = schema
    for part in parts[:-1]:
        node = node.get("properties", {}).get(part)
        if node is None:
            return
    node.get("properties", {}).pop(parts[-1], None)
    if "required" in node:
        node["required"] = [r for r in node["required"] if r != parts[-1]]
        if not node["required"]:
            node.pop("required")


# Ollama (0.40) araç şemasını kendi yapısına çevirip yeniden yazar: özellik anahtarları type,
# items, description, enum, properties sırasına girer, kalanlar (format …) sonra gelir.
# Sıkıştırılmış şema aynı sırada üretilir; böylece ince ayarda (HF şablonu) ve çıkarımda
# (Ollama) render edilen metin aynıdır (finetune/check_template.py, harness_design.md §10.3).
PROPERTY_ORDER = ("type", "items", "description", "enum", "properties")


def ollama_order(node: dict) -> dict:
    """Parametre şemasını Ollama'nın yazdığı anahtar sırasına getirir (içerik değişmez)."""
    out = {"type": node.get("type", "object")}
    if "required" in node:
        out["required"] = node["required"]
    out["properties"] = {k: _ordered_property(v) for k, v in node.get("properties", {}).items()}
    out.update({k: v for k, v in node.items() if k not in out})
    return out


def _ordered_property(prop: dict) -> dict:
    out = {k: prop[k] for k in PROPERTY_ORDER if k in prop}
    if "properties" in out:
        out["properties"] = {k: _ordered_property(v) for k, v in out["properties"].items()}
    out.update({k: v for k, v in prop.items() if k not in out})
    return out


def compact_schema(schema: dict, advanced: tuple[str, ...] = ()) -> dict:
    """Pydantic şemasının sıkıştırılmış hali (advanced: noktalı alan yolları çıkarılır)."""
    resolved = _resolve(copy.deepcopy(schema), schema.get("$defs", {}))
    simple = _simplify(resolved)
    for path in advanced:
        _drop_path(simple, path)
    return ollama_order(simple)
