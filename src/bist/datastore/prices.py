"""Dondurulmuş günlük fiyat verisini okur (OHLCV).

Okunan veri `corrections.clean` kurallarından geçmiş ve analiz tarihinde
kesilmiş haldedir. Ham hali yalnızca kalite denetimi için `load_raw_prices`
ile alınabilir.
"""

from __future__ import annotations

from functools import lru_cache

import pandas as pd

from bist import config
from bist.datastore.corrections import CorrectionLog, clean, corporate_actions
from bist.datastore.guard import check_as_of

# Takvime girmesi için bir günde işlem görmüş olması gereken hisse oranı.
CALENDAR_MIN_SHARE = 0.5


def _normalize_symbol(symbol: str) -> str:
    symbol = symbol.upper().removesuffix(".IS")
    if symbol not in config.all_symbols():
        raise KeyError(f"{symbol} çalışma evreninde, sepet hisselerinde veya endekslerde değil")
    return symbol


@lru_cache(maxsize=64)
def _read_raw(symbol: str) -> pd.DataFrame:
    path = config.PRICE_DIR / f"{symbol}.parquet"
    if not path.exists():
        raise FileNotFoundError(
            f"{symbol} fiyat verisi yok: {path}. Önce: python -m bist.pipeline.prices"
        )
    frame = pd.read_parquet(path)
    frame.index = pd.to_datetime(frame.index)
    frame.columns.name = None
    return frame.loc[: config.ANALYSIS_DATE]


@lru_cache(maxsize=64)
def _read_actions(symbol: str) -> pd.DataFrame | None:
    """Temettü/bölünme listesi; dosya yoksa None (endeksler için hep None)."""
    path = config.ACTIONS_DIR / f"{symbol}.parquet"
    if not path.exists():
        return None
    actions = pd.read_parquet(path)
    actions.index = pd.to_datetime(actions.index)
    return actions


@lru_cache(maxsize=64)
def _read_clean(symbol: str) -> tuple[pd.DataFrame, CorrectionLog]:
    return clean(symbol, _read_raw(symbol), _read_actions(symbol))


def load_prices(
    symbol: str,
    start: str | None = None,
    end: str | None = None,
    rebase_at: str | None = None,
) -> pd.DataFrame:
    """[start, end] aralığındaki (iki uç dahil) temizlenmiş günlük OHLCV tablosu.

    Args:
        symbol: Hisse, sepet hissesi veya endeks kısa adı (ör. "THYAO", "GARAN", "XU100").
        start: Başlangıç tarihi; verilmezse config.DATA_START.
        end: Bitiş tarihi; verilmezse config.ANALYSIS_DATE.
        rebase_at: Verilirse adj_close bu tarihteki (veya öncesindeki son) gerçek kapanışa
            yeniden bazlanır: adj_close[rebase_at] = close[rebase_at]. Böylece fiyat düzeyleri
            o günün TL'sindedir ve yalnız o güne kadarki temettü/bölünmeleri yansıtır (sonraki
            düzeltmeler tüm geçmişi aynı oranla ölçeklediği için oran sadeleşir). Fiyat
            seviyesi kullanan araçlar (destek/direnç) as_of ile çağırır; getiriler değişmez.

    Raises:
        KeyError: Sembol config.all_symbols() içinde değilse.
        LookAheadError: end veya rebase_at analiz tarihinden sonraysa.
    """
    symbol = _normalize_symbol(symbol)
    start_ts = pd.Timestamp(start or config.DATA_START)
    end_ts = check_as_of(end or config.ANALYSIS_DATE)
    frame, _ = _read_clean(symbol)
    if rebase_at is not None:
        anchor = frame.loc[: check_as_of(rebase_at)].iloc[-1]
        frame = frame.assign(adj_close=frame["adj_close"] * (anchor["close"] / anchor["adj_close"]))
    return frame.loc[start_ts:end_ts].copy()


def load_raw_prices(symbol: str) -> pd.DataFrame:
    """Düzeltme uygulanmamış ham tablo. Yalnızca kalite denetimi içindir."""
    return _read_raw(_normalize_symbol(symbol)).copy()


def correction_log(symbol: str) -> CorrectionLog:
    """Sembole okuma sırasında uygulanan düzeltmelerin özeti."""
    return _read_clean(_normalize_symbol(symbol))[1]


def load_close_panel(
    symbols: list[str],
    start: str | None = None,
    end: str | None = None,
    column: str = "adj_close",
) -> pd.DataFrame:
    """Birden çok sembolün tek bir fiyat kolonunu tarih x sembol tablosu olarak verir."""
    return pd.DataFrame({s: load_prices(s, start, end)[column] for s in symbols})


@lru_cache(maxsize=1)
def trading_calendar() -> pd.DatetimeIndex:
    """İşlem günleri: evrendeki hisselerin en az yarısının işlem gördüğü günler.

    Yalnız UNIVERSE kullanılır; sepet hisseleri (PEER_ONLY) takvimi etkilemez.

    Endeks serisi tek başına kullanılmaz; Yahoo'nun XU100 serisinde bazı işlem
    günleri eksik (ör. 25 Aralık).
    """
    counts = pd.concat([load_prices(s).index.to_series() for s in config.UNIVERSE]).value_counts()
    days = counts[counts >= CALENDAR_MIN_SHARE * len(config.UNIVERSE)].index
    return pd.DatetimeIndex(sorted(days), name="date")


def clear_cache() -> None:
    """Önbellekleri temizler (veri yeniden indirildiğinde veya testlerde)."""
    for cached in (_read_raw, _read_actions, _read_clean, trading_calendar, corporate_actions):
        cached.cache_clear()
