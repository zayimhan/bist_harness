"""Ham fiyat verisine okuma sırasında uygulanan düzeltmeler.

Ham dosyalar indirildiği gibi saklanır (manifestteki özet değişmez); bütün
düzeltmeler burada, belgelenmiş kurallarla ve okuma anında uygulanır:

1. Yer tutucu satırlar atılır: hacmi 0 ve açılış = yüksek = düşük = kapanış olan
   satırlar Yahoo'nun işlem olmayan güne koyduğu kopyadır (ör. 2024-04-09 arife).
2. Sıfır hacim eksik veri sayılır (NaN): Yahoo çok yüksek hacimli günlerde
   hacmi 0 yazabiliyor (ör. SASA).
3. Kurumsal işlem düzeltmesi: data/reference/corporate_actions.csv içindeki
   olaylar için `apply_before` tarihinden önceki fiyatlar `ratio`'ya bölünür,
   hacim `ratio` ile çarpılır.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
import pandas as pd

from bist import config

PRICE_FIELDS = ["open", "high", "low", "close", "adj_close"]
CORPORATE_ACTIONS_FILE = "corporate_actions.csv"


@dataclass(frozen=True)
class CorrectionLog:
    """Bir sembole uygulanan düzeltmelerin özeti (kalite raporu için)."""

    placeholder_rows_dropped: list[pd.Timestamp]
    volume_set_missing: int
    corporate_actions: list[str]


@lru_cache(maxsize=1)
def corporate_actions() -> pd.DataFrame:
    """Elle doğrulanmış kurumsal işlem tablosu (boş olabilir)."""
    path = config.REFERENCE_DIR / CORPORATE_ACTIONS_FILE
    if not path.exists():
        return pd.DataFrame(columns=["symbol", "apply_before", "ratio", "event"])
    table = pd.read_csv(path, parse_dates=["apply_before", "official_date"])
    return table


def _placeholder_mask(frame: pd.DataFrame) -> pd.Series:
    flat = (
        (frame["open"] == frame["high"])
        & (frame["high"] == frame["low"])
        & (frame["low"] == frame["close"])
    )
    return (frame["volume"] == 0) & flat


def clean(symbol: str, raw: pd.DataFrame) -> tuple[pd.DataFrame, CorrectionLog]:
    """Ham tabloya düzeltme kurallarını uygular; temiz tabloyu ve özeti döndürür."""
    placeholders = _placeholder_mask(raw)
    frame = raw.loc[~placeholders].copy()

    zero_volume = frame["volume"] == 0
    frame["volume"] = frame["volume"].astype(float).where(~zero_volume, np.nan)

    applied: list[str] = []
    actions = corporate_actions()
    for action in actions[actions["symbol"] == symbol].itertuples():
        before = frame.index < action.apply_before
        frame.loc[before, PRICE_FIELDS] = frame.loc[before, PRICE_FIELDS] / action.ratio
        frame.loc[before, "volume"] = frame.loc[before, "volume"] * action.ratio
        applied.append(f"{action.event} (<{action.apply_before:%Y-%m-%d}, /{action.ratio})")

    log = CorrectionLog(
        placeholder_rows_dropped=list(raw.index[placeholders]),
        volume_set_missing=int(zero_volume.sum()),
        corporate_actions=applied,
    )
    return frame, log
