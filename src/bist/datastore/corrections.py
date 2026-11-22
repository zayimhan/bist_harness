"""Ham fiyat verisine okuma sırasında uygulanan düzeltmeler.

Ham dosyalar indirildiği gibi saklanır (manifestteki özet değişmez); bütün
düzeltmeler burada, belgelenmiş kurallarla ve okuma anında uygulanır:

1. Yer tutucu satırlar atılır: hacmi 0 ve açılış = yüksek = düşük = kapanış olan
   satırlar Yahoo'nun işlem olmayan güne koyduğu kopyadır (ör. 2024-04-09 arife).
2. Sıfır hacim eksik veri sayılır (NaN): Yahoo çok yüksek hacimli günlerde
   hacmi 0 yazabiliyor (ör. SASA).
3. Elle doğrulanmış kurumsal işlemler: data/reference/corporate_actions.csv
   içindeki olaylar için `apply_before` tarihinden önceki fiyatlar `ratio`'ya
   bölünür, hacim `ratio` ile çarpılır.
4. Analiz tarihinden sonraki bölünmeler geri alınır: Yahoo bu bölünmeleri tüm
   geçmişe uygular; fiyatlar bölünme oranlarının çarpımı ile çarpılır.
5. adj_close yeniden bazlanır: analiz tarihinde adj_close = close olacak şekilde
   ölçeklenir. Böylece analiz tarihinden sonraki temettülerin geçmişe yansıyan
   etkisi kalkar. Getiriler değişmez, yalnızca fiyat seviyesi düzelir.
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
    post_analysis_split_factor: float
    adj_rebase_factor: float
    actions_available: bool


@lru_cache(maxsize=1)
def corporate_actions() -> pd.DataFrame:
    """Elle doğrulanmış kurumsal işlem tablosu (boş olabilir)."""
    path = config.REFERENCE_DIR / CORPORATE_ACTIONS_FILE
    if not path.exists():
        return pd.DataFrame(columns=["symbol", "apply_before", "ratio", "event"])
    return pd.read_csv(path, parse_dates=["apply_before", "official_date"])


def _placeholder_mask(frame: pd.DataFrame) -> pd.Series:
    flat = (
        (frame["open"] == frame["high"])
        & (frame["high"] == frame["low"])
        & (frame["low"] == frame["close"])
    )
    return (frame["volume"] == 0) & flat


def _post_analysis_split_factor(actions: pd.DataFrame | None) -> float:
    if actions is None or actions.empty:
        return 1.0
    after = actions.loc[actions.index > pd.Timestamp(config.ANALYSIS_DATE), "split"]
    return float(after[after > 0].prod())


def clean(
    symbol: str, raw: pd.DataFrame, actions: pd.DataFrame | None = None
) -> tuple[pd.DataFrame, CorrectionLog]:
    """Ham tabloya düzeltme kurallarını uygular; temiz tabloyu ve özeti döndürür.

    Args:
        symbol: Sembol kısa adı.
        raw: Analiz tarihinde kesilmiş ham OHLCV tablosu.
        actions: Yahoo temettü/bölünme listesi (analiz sonrasını da içerir);
            yoksa 4. kural uygulanamaz ve özet bunu bildirir.
    """
    # 1-2
    placeholders = _placeholder_mask(raw)
    frame = raw.loc[~placeholders].copy()
    zero_volume = frame["volume"] == 0
    frame["volume"] = frame["volume"].astype(float).where(~zero_volume, np.nan)

    # 3
    applied: list[str] = []
    table = corporate_actions()
    for action in table[table["symbol"] == symbol].itertuples():
        before = frame.index < action.apply_before
        frame.loc[before, PRICE_FIELDS] = frame.loc[before, PRICE_FIELDS] / action.ratio
        frame.loc[before, "volume"] = frame.loc[before, "volume"] * action.ratio
        applied.append(f"{action.event} (<{action.apply_before:%Y-%m-%d}, /{action.ratio})")

    # 4
    split_factor = _post_analysis_split_factor(actions)
    if split_factor != 1.0:
        frame[PRICE_FIELDS] = frame[PRICE_FIELDS] * split_factor
        frame["volume"] = frame["volume"] / split_factor

    # 5
    last = frame.iloc[-1]
    rebase = float(last["close"] / last["adj_close"])
    frame["adj_close"] = frame["adj_close"] * rebase

    log = CorrectionLog(
        placeholder_rows_dropped=list(raw.index[placeholders]),
        volume_set_missing=int(zero_volume.sum()),
        corporate_actions=applied,
        post_analysis_split_factor=split_factor,
        adj_rebase_factor=rebase,
        actions_available=actions is not None,
    )
    return frame, log
