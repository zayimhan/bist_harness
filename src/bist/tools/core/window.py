"""Araçların ortak pencere parametreleri, sembol kontrolü ve doğrudan çağrı doğrulaması."""

from __future__ import annotations

from datetime import date

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from bist import config
from bist.datastore import check_as_of
from bist.tools.core.envelope import (
    INVALID_PARAMS,
    INVALID_RANGE,
    UNKNOWN_SYMBOL,
    WRONG_SYMBOL_TYPE,
    ToolError,
    iso,
    warning,
)


class WindowParams(BaseModel):
    """start / end / as_of içeren araç parametrelerinin tabanı."""

    model_config = ConfigDict(extra="forbid")

    start: date = Field(description="Pencere başlangıcı (YYYY-MM-DD), dahil.")
    end: date | None = Field(
        default=None, description="Pencere sonu (YYYY-MM-DD), dahil. Verilmezse as_of."
    )
    as_of: date | None = Field(
        default=None,
        description=f"Analiz tarihi; verilmezse {config.ANALYSIS_DATE}. Sonrası kullanılamaz.",
    )


def normalize_symbol(value: str) -> str:
    return value.strip().upper().removesuffix(".IS")


def check_symbol(symbol: str, kind: str) -> list[dict]:
    """Sembol türünü doğrular. kind: "stock" (UNIVERSE ∪ PEER_ONLY) veya "index".

    Raises:
        ToolError: UNKNOWN_SYMBOL veya WRONG_SYMBOL_TYPE.
    """
    stocks, indices = config.all_stocks(), list(config.INDICES)
    if kind == "stock":
        if symbol in indices:
            raise ToolError(
                WRONG_SYMBOL_TYPE, f"{symbol} bir endeks; get_index_history kullanılmalı."
            )
        if symbol not in stocks:
            raise ToolError(
                UNKNOWN_SYMBOL,
                f"{symbol} evrende yok. Geçerli hisseler: " + ", ".join(config.UNIVERSE),
                f"{symbol} is not in the universe. Valid stocks: " + ", ".join(config.UNIVERSE),
            )
        if symbol in config.PEER_ONLY:
            return [
                warning(
                    "PEER_ONLY_STOCK",
                    f"{symbol} sepet hissesidir, analiz evreni "
                    "dışındadır; yalnız sektör karşılaştırması için kullanılır.",
                )
            ]
        return []
    if symbol in stocks:
        raise ToolError(WRONG_SYMBOL_TYPE, f"{symbol} bir hisse; get_stock_history kullanılmalı.")
    if symbol not in indices:
        raise ToolError(
            UNKNOWN_SYMBOL,
            f"{symbol} bilinmiyor. Geçerli endeksler: " + ", ".join(indices),
            f"{symbol} is unknown. Valid indices: " + ", ".join(indices),
        )
    return []


def resolve_window(
    params: WindowParams,
) -> tuple[pd.Timestamp, pd.Timestamp, pd.Timestamp, list[dict]]:
    """(start, end, as_of, uyarılar). end > as_of ise kırpılır (END_CLIPPED).

    Raises:
        LookAheadError: as_of analiz tarihinden sonraysa.
        ToolError: INVALID_RANGE (start > end).
    """
    as_of = check_as_of(params.as_of or config.ANALYSIS_DATE)
    start = pd.Timestamp(params.start)
    end = pd.Timestamp(params.end) if params.end else as_of
    warnings = []
    if end > as_of:
        warnings.append(
            warning(
                "END_CLIPPED",
                f"Analiz tarihinden (as_of) sonrası kullanılamaz; pencere {iso(as_of)} "
                "tarihinde kesildi.",
            )
        )
        end = as_of
    if start > end:
        raise ToolError(INVALID_RANGE, f"Başlangıç ({iso(start)}) bitişten ({iso(end)}) sonra.")
    return start, end, as_of, warnings


def validated(model: type[BaseModel], **kwargs) -> BaseModel:
    """Doğrudan Python çağrısı için parametre doğrulaması (hata -> ToolError)."""
    try:
        return model(**kwargs)
    except ValidationError as error:
        raise ToolError(INVALID_PARAMS, f"Geçersiz parametre: {error.errors()}") from error
