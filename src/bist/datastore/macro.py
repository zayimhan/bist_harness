"""Makro verileri yayın zamanına göre (point-in-time) okur.

Her gözlemin bir `available_from` tarihi vardır: o tarihten önce bu bilgi
piyasada bilinmiyordu. `as_of` verilen sorgular yalnızca o tarihte bilinen
gözlemleri döndürür.

Yayın zamanı kuralları:
    usdtry, eurtry   TCMB gösterge kuru aynı gün 15:30'da ilan edilir -> aynı gün
    fed_upper/lower  FRED hedef aralığı karar sonrası güncellenir       -> aynı gün
    cpi_*            TÜİK her ayın 3'ünde bir önceki ayı açıklar;
                     3'ü hafta sonuna denk gelirse sonraki pazartesi.
                     (Resmî tatil kaymaları modellenmez; bkz. data_dictionary.md)
    politika faizi   data/reference/policy_rate_decisions.csv, yürürlük tarihi
"""

from __future__ import annotations

from functools import lru_cache

import pandas as pd

from bist import config
from bist.datastore.guard import check_as_of

CPI_RELEASE_DAY = 3
# TÜİK 2026 Ocak verisinden itibaren TÜFE'yi 2025=100 bazında yayımlıyor.
CPI_NEW_BASE_FROM = pd.Timestamp("2026-01-01")
POLICY_RATE_FILE = "policy_rate_decisions.csv"
SAME_DAY_SERIES = {"usdtry", "eurtry", "fed_upper", "fed_lower"}
CPI_SERIES = {"cpi_2003", "cpi_2025"}


def cpi_release_date(period: pd.Timestamp) -> pd.Timestamp:
    """Ayın TÜFE verisinin açıklandığı gün (yaklaşık kural)."""
    release = (period + pd.offsets.MonthBegin(1)).replace(day=CPI_RELEASE_DAY)
    while release.weekday() >= 5:  # cumartesi/pazar -> pazartesi
        release += pd.Timedelta(days=1)
    return release


def _available_from(name: str, dates: pd.DatetimeIndex) -> pd.DatetimeIndex:
    if name in SAME_DAY_SERIES:
        return dates
    if name in CPI_SERIES:
        return pd.DatetimeIndex([cpi_release_date(d) for d in dates])
    raise KeyError(f"{name} için yayın kuralı tanımlı değil")


@lru_cache(maxsize=16)
def _read(name: str) -> pd.DataFrame:
    path = config.MACRO_DIR / f"{name}.parquet"
    if not path.exists():
        raise FileNotFoundError(
            f"{name} makro verisi yok: {path}. Önce: python -m bist.pipeline.macro"
        )
    frame = pd.read_parquet(path)
    frame.index = pd.to_datetime(frame.index)
    frame["available_from"] = _available_from(name, frame.index)
    return frame


def load_macro_series(name: str, as_of: str | None = None) -> pd.DataFrame:
    """`as_of` tarihinde bilinen gözlemler: kolonlar `value`, `available_from`."""
    as_of_ts = check_as_of(as_of or config.ANALYSIS_DATE)
    frame = _read(name)
    return frame[frame["available_from"] <= as_of_ts].copy()


def cpi_inflation(as_of: str | None = None) -> pd.DataFrame:
    """Aylık ve yıllık TÜFE değişimi (%), iki baz yılı zincirlenerek.

    2025 Aralık'a kadar 2003=100, 2026 Ocak'tan itibaren 2025=100 serisinin
    aylık değişimi kullanılır. Yıllık enflasyon son 12 aylık değişimin
    bileşiğidir. Kolonlar: monthly_pct, annual_pct, available_from.
    """
    old = load_macro_series("cpi_2003", as_of)
    new = load_macro_series("cpi_2025", as_of)
    monthly = pd.concat(
        [
            old["value"].pct_change().loc[: CPI_NEW_BASE_FROM - pd.Timedelta(days=1)],
            new["value"].pct_change().loc[CPI_NEW_BASE_FROM:],
        ]
    ).dropna()
    annual = (1 + monthly).rolling(12).apply(lambda x: x.prod(), raw=True) - 1
    result = pd.DataFrame({"monthly_pct": monthly * 100, "annual_pct": annual * 100})
    result["available_from"] = _available_from("cpi_2003", result.index)
    return result


@lru_cache(maxsize=1)
def _policy_decisions() -> pd.DataFrame:
    path = config.REFERENCE_DIR / POLICY_RATE_FILE
    return pd.read_csv(path, parse_dates=["effective_date"])


def policy_rate_decisions(as_of: str | None = None) -> pd.DataFrame:
    """`as_of` tarihine kadar yürürlüğe giren TCMB politika faizi kararları."""
    as_of_ts = check_as_of(as_of or config.ANALYSIS_DATE)
    decisions = _policy_decisions()
    return decisions[decisions["effective_date"] <= as_of_ts].reset_index(drop=True)


def fed_target_range(as_of: str | None = None) -> pd.DataFrame:
    """Fed hedef aralığı: kolonlar lower, upper (yüzde)."""
    return pd.DataFrame(
        {
            "lower": load_macro_series("fed_lower", as_of)["value"],
            "upper": load_macro_series("fed_upper", as_of)["value"],
        }
    ).dropna()


def clear_cache() -> None:
    for cached in (_read, _policy_decisions):
        cached.cache_clear()
