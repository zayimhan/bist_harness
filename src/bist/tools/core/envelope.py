"""Araçların ortak çıktı zarfı, yuvarlama politikası ve deterministik JSON.

Her araç aynı biçimde bir sözlük döndürür (docs/tools.md):

    tool, version, as_of, params, data_window{start, end}, result{...},
    n_observations, incomplete{count, reason}, warnings[{code, message_tr, message_en}],
    gate, sources[{dataset, key, manifest_sha256}]

Yuvarlama tek yerdedir: yüzde 2, fiyat 2, oran 4, milyar TL 2 ondalık; NaN -> null;
tarihler ISO (YYYY-MM-DD). Alan adları birimi taşır (_pct, _ann_pct ...).
"""

from __future__ import annotations

import json
import math
from datetime import date, datetime
from typing import Any

import numpy as np
import pandas as pd

from bist import config
from bist.tools.core.messages import english

PCT_DECIMALS = 2
PRICE_DECIMALS = 2
RATIO_DECIMALS = 4
AMOUNT_DECIMALS = 2  # milyar TL (_bn_try)
CURRENCY = "TRY"

# Hata kodları (ToolError.code)
INVALID_PARAMS = "INVALID_PARAMS"
UNKNOWN_TOOL = "UNKNOWN_TOOL"
UNKNOWN_SYMBOL = "UNKNOWN_SYMBOL"
WRONG_SYMBOL_TYPE = "WRONG_SYMBOL_TYPE"
INVALID_RANGE = "INVALID_RANGE"
INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
LOOK_AHEAD = "LOOK_AHEAD"


class ToolError(Exception):
    """Aracın isteği karşılayamadığı durum; zarfa gate=ANALYSIS_UNSAFE ile çevrilir.

    message_en verilmezse kodun genel İngilizce metni kullanılır (core.messages).
    """

    def __init__(self, code: str, message_tr: str, message_en: str | None = None) -> None:
        super().__init__(f"{code}: {message_tr}")
        self.code = code
        self.message_tr = message_tr
        self.message_en = english(code, message_en)


class ParamError(ValueError):
    """Parametre doğrulayıcısının iki dilli hatası (pydantic `ctx.error` olarak taşır)."""

    def __init__(self, message_tr: str, message_en: str) -> None:
        super().__init__(message_tr)
        self.message_en = message_en


def _finite(value: Any) -> float | None:
    if value is None:
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def pct(fraction: Any) -> float | None:
    """Oranı yüzdeye çevirip yuvarlar: 0.123456 -> 12.35."""
    number = _finite(fraction)
    return None if number is None else round(number * 100, PCT_DECIMALS)


def price(value: Any) -> float | None:
    number = _finite(value)
    return None if number is None else round(number, PRICE_DECIMALS)


def ratio(value: Any) -> float | None:
    number = _finite(value)
    return None if number is None else round(number, RATIO_DECIMALS)


def bn_try(value: Any) -> float | None:
    """TL tutarı milyar TL'ye çevirip 2 ondalık yuvarlar: 830_356_100_000 -> 830.36."""
    number = _finite(value)
    return None if number is None else round(number / 1e9, AMOUNT_DECIMALS)


def points(value: Any) -> float | None:
    """0-100 ölçekli göstergeler (ör. RSI): yüzde gibi 2 ondalık, 100 ile çarpılmaz."""
    number = _finite(value)
    return None if number is None else round(number, PCT_DECIMALS)


def integer(value: Any) -> int | None:
    number = _finite(value)
    return None if number is None else int(round(number))


def iso(value: Any) -> str | None:
    """Tarihi YYYY-MM-DD olarak; saat bilgisi varsa ve gece yarısı değilse ISO saat ile."""
    if value is None or (isinstance(value, float) and math.isnan(value)) or value is pd.NaT:
        return None
    stamp = pd.Timestamp(value)
    if stamp == stamp.normalize():
        return stamp.strftime("%Y-%m-%d")
    return stamp.isoformat()


def warning(code: str, message_tr: str, message_en: str | None = None) -> dict[str, str]:
    """Uyarı: iki dil (message_en verilmezse kodun genel İngilizce metni)."""
    return {"code": code, "message_tr": message_tr, "message_en": english(code, message_en)}


def to_jsonable(value: Any) -> Any:
    """Zarfı JSON'a çevrilebilir saf Python yapısına dönüştürür (NaN -> None)."""
    if isinstance(value, dict):
        return {str(k): to_jsonable(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [to_jsonable(v) for v in value]
    if isinstance(value, pd.Timestamp | datetime | date | np.datetime64):
        return iso(value)
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, float | np.floating):
        return _finite(value)
    return value


def to_json(envelope: dict) -> str:
    """Deterministik JSON metni: anahtarlar sıralı, sabit ayırıcılar, Türkçe karakter korunur."""
    return json.dumps(
        to_jsonable(envelope), sort_keys=True, ensure_ascii=False, separators=(",", ":")
    )


def make_envelope(
    *,
    tool: str,
    version: str,
    as_of: Any,
    params: dict,
    window: tuple[Any, Any] | None,
    result: dict | None,
    n_observations: int,
    incomplete: tuple[int, str | None] = (0, None),
    warnings: list[dict] | None = None,
    gate: config.Gate,
    sources: list[dict] | None = None,
) -> dict:
    """Ortak zarfı kurar ve JSON'a çevrilebilir hale getirir."""
    start, end = window if window else (None, None)
    return to_jsonable(
        {
            "tool": tool,
            "version": version,
            "as_of": as_of,
            "params": params,
            "data_window": {"start": start, "end": end},
            "result": result,
            "n_observations": n_observations,
            "incomplete": {"count": incomplete[0], "reason": incomplete[1]},
            "warnings": warnings or [],
            "gate": str(gate),
            "sources": sources or [],
        }
    )


def error_envelope(
    tool: str,
    version: str,
    params: dict,
    code: str,
    message_tr: str,
    gate: config.Gate,
    message_en: str | None = None,
) -> dict:
    """Hata zarfı: result boş, hata `warnings` içinde ve gate verilen durum."""
    return make_envelope(
        tool=tool,
        version=version,
        as_of=params.get("as_of"),
        params=params,
        window=None,
        result=None,
        n_observations=0,
        warnings=[warning(code, message_tr, message_en)],
        gate=gate,
    )
