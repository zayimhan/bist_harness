"""Makro verileri yayın zamanına göre (point-in-time) okur.

Her gözlemin bir `available_from` tarihi vardır: o tarihten önce bu bilgi
piyasada bilinmiyordu. `as_of` verilen sorgular yalnızca o tarihte bilinen
gözlemleri döndürür.

Her serinin yayın kuralı config.MACRO_SERIES içinde tanımlıdır:
    SAME_DAY     gözlem günü ilan edilir (TCMB kuru 15:30, Fed hedef aralığı)
    MONTHLY_CPI  TÜİK her ayın 3'ünde bir önceki ayı açıklar; 3'ü hafta sonuna
                 denk gelirse sonraki pazartesi. Resmî tatil kaymaları
                 modellenmez (bkz. docs/data_dictionary.md).
Politika faizi: data/reference/policy_rate_decisions.csv, tüm PPK kararları (artış, indirim,
sabit). Karar 14:00'te açıklanır, BIST 18:00'de kapanır: karar günü kapanışında bilinir.
Yeni oran ertesi iş günü yürürlüğe girer (effective_date, risksiz getiri için).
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


def cpi_release_date(period: pd.Timestamp) -> pd.Timestamp:
    """Ayın TÜFE verisinin açıklandığı gün (yaklaşık kural)."""
    release = (period + pd.offsets.MonthBegin(1)).replace(day=CPI_RELEASE_DAY)
    while release.weekday() >= 5:  # cumartesi/pazar -> pazartesi
        release += pd.Timedelta(days=1)
    return release


def _available_from(name: str, dates: pd.DatetimeIndex) -> pd.DatetimeIndex:
    publication = config.MACRO_SERIES[name].publication
    if publication is config.Publication.SAME_DAY:
        return dates
    if publication is config.Publication.MONTHLY_CPI:
        return pd.DatetimeIndex([cpi_release_date(d) for d in dates])
    raise ValueError(f"{name}: bilinmeyen yayın kuralı {publication}")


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


def cpi_index(as_of: str | None = None) -> pd.Series:
    """Zincirlenmiş TÜFE endeksi (2003=100 ölçeğinde), ay başı tarihli.

    2026 Ocak'tan itibaren 2025=100 serisi, 2025 Aralık'taki oranla eski ölçeğe
    taşınır; böylece iki tarih arasındaki oran (enflasyon düzeltme katsayısı)
    doğrudan hesaplanabilir. Yalnız `as_of` tarihinde bilinen aylar döner.
    """
    old = load_macro_series("cpi_2003", as_of)["value"]
    new = load_macro_series("cpi_2025", as_of)["value"]
    link = CPI_NEW_BASE_FROM - pd.offsets.MonthBegin(1)
    if new.loc[CPI_NEW_BASE_FROM:].empty:
        return old.rename("cpi")
    scale = old.loc[link] / new.loc[link]
    return pd.concat([old.loc[:link], new.loc[CPI_NEW_BASE_FROM:] * scale]).rename("cpi")


@lru_cache(maxsize=1)
def _policy_decisions() -> pd.DataFrame:
    path = config.REFERENCE_DIR / POLICY_RATE_FILE
    decisions = pd.read_csv(path, parse_dates=["decision_date", "announced_at"])
    # Yeni oran ihalelerde ertesi iş günü uygulanır (TCMB); risksiz getiri bu tarihten.
    decisions["effective_date"] = decisions["decision_date"] + pd.offsets.BDay(1)
    return decisions


def policy_rate_decisions(as_of: str | None = None) -> pd.DataFrame:
    """`as_of` gününe kadar AÇIKLANAN PPK kararları (sabit tutma dahil).

    Karar 14:00'te açıklandığı için karar günü (BIST kapanışı 18:00) bilinir:
    decision_date <= as_of. Kolonlar: decision_date, announced_at, rate, change_bp,
    source_url, effective_date (ertesi iş günü).
    """
    as_of_ts = check_as_of(as_of or config.ANALYSIS_DATE)
    decisions = _policy_decisions()
    return decisions[decisions["decision_date"] <= as_of_ts].reset_index(drop=True)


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
