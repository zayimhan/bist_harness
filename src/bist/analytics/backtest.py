"""Backtest: sinyal çalışması ve portföy simülasyonu (saf fonksiyonlar). Tanımlar: docs/backtest.md.

Zamanlama: sinyal t kapanışında (t'ye kadarki veri), giriş t+1 açılışında (düzeltilmiş
açılış), çıkış t+h kapanışında. Fiyatlar takvim günü x sembol tablolarıdır:
`open_` (eksik günde NaN) ve `close` (o güne kadarki son düzeltilmiş kapanış).
Maliyet yön başına c: net = (1 - c) * C_exit / O_entry * (1 - c) - 1.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS = 252


# --- Sinyaller ----------------------------------------------------------------------
def zone_entries(condition: pd.DataFrame) -> pd.DataFrame:
    """Koşulun sağlandığı bölgeye giriş günleri (t-1'de sağlanmıyor, t'de sağlanıyor)."""
    current = condition.fillna(False).astype(bool)
    previous = current.shift(1, fill_value=False)
    return current & ~previous


def signals_from_mask(
    mask: pd.DataFrame,
    start,
    end,
    values: pd.DataFrame | None = None,
    direction: pd.DataFrame | int = 1,
) -> pd.DataFrame:
    """True hücrelerden sinyal tablosu: date, symbol, direction, signal_value (ör. lag)."""
    window = mask.loc[start:end]
    stacked = window.stack()
    stacked = stacked[stacked.astype(bool)]
    rows = []
    for day, symbol in stacked.index:
        value = values.loc[day, symbol] if values is not None else np.nan
        sign = direction if isinstance(direction, int) else int(direction.loc[day, symbol])
        rows.append({"date": day, "symbol": symbol, "direction": sign, "signal_value": value})
    table = pd.DataFrame(rows, columns=["date", "symbol", "direction", "signal_value"])
    return table.sort_values(["date", "symbol"]).reset_index(drop=True)


# --- İleri getiriler -------------------------------------------------------------------
def forward_returns(open_: pd.DataFrame, close: pd.DataFrame, h: int) -> pd.DataFrame:
    """t günü sinyali için O'_{t+1} -> C_{t+h} brüt getirisi; veri yoksa NaN."""
    return close.shift(-h) / open_.shift(-1) - 1


def peer_median(returns: pd.DataFrame, peers: dict[str, list[str]]) -> pd.DataFrame:
    """Her sembol için aynı aralıkta diğer üyelerin getirilerinin medyanı."""
    return pd.DataFrame(
        {s: returns[others].median(axis=1, skipna=True) for s, others in peers.items()},
        index=returns.index,
    )


def attach_outcomes(
    signals: pd.DataFrame,
    open_: pd.DataFrame,
    close: pd.DataFrame,
    peers: dict[str, list[str]],
    horizons: list[int],
) -> pd.DataFrame:
    """Sinyal tablosuna ufuk başına abs_h, rel_h (peer medyanına göre), complete_h ekler."""
    out = signals.copy()
    last = len(close.index) - 1
    positions = close.index.get_indexer(out["date"])
    out["position"] = positions
    for h in horizons:
        gross = forward_returns(open_, close, h)
        relative = gross[list(peers)] - peer_median(gross, peers) if peers else None
        out[f"complete_{h}"] = positions + h <= last
        out[f"abs_{h}"] = [gross.at[d, s] for d, s in zip(out["date"], out["symbol"], strict=True)]
        out[f"rel_{h}"] = (
            [relative.at[d, s] for d, s in zip(out["date"], out["symbol"], strict=True)]
            if relative is not None and len(out)
            else np.nan
        )
        out.loc[~out[f"complete_{h}"], [f"abs_{h}", f"rel_{h}"]] = np.nan
    return out


def all_days_table(
    open_: pd.DataFrame,
    close: pd.DataFrame,
    symbols: list[str],
    peers: dict[str, list[str]],
    start,
    end,
    horizons: list[int],
    signal_values: pd.DataFrame | None = None,
    direction: int = 1,
) -> pd.DataFrame:
    """Taban: penceredeki her (sembol, gün) çifti sahte sinyal."""
    days = close.loc[start:end].index
    mask = pd.DataFrame(True, index=days, columns=symbols)
    if signal_values is not None:
        mask &= signal_values.reindex(index=days, columns=symbols).notna()
    base = signals_from_mask(mask, start, end, signal_values, direction)
    return attach_outcomes(base, open_, close, peers, horizons)


# --- İstatistikler -------------------------------------------------------------------
def study_stats(table: pd.DataFrame, h: int, measure: str) -> dict:
    """Bir ufkun sinyal istatistikleri (ham). measure: "relative" (catch-up) | "directional"."""
    done = table[table[f"complete_{h}"]] if len(table) else table
    if measure == "relative":
        done = done[done[f"rel_{h}"].notna()]
        hit = done[f"rel_{h}"] > 0
        gap = done["signal_value"].abs()
        closed = done[f"rel_{h}"] >= gap
        shares = done[f"rel_{h}"] / gap.where(gap > 0)
        closed_share = shares.mean() if len(done) else None
        median_share = shares.median() if len(done) else None
    else:
        hit = done["direction"] * done[f"abs_{h}"] > 0
        closed, closed_share, median_share = None, None, None
    n = len(done)
    return {
        "n": n,
        "n_incomplete": int((~table[f"complete_{h}"]).sum()) if len(table) else 0,
        "hits": int(hit.sum()),
        "hit_rate": hit.mean() if n else None,
        "closed": int(closed.sum()) if closed is not None else None,
        "closing_rate": closed.mean() if closed is not None and n else None,
        "mean_closed_share": closed_share,
        # §31 "median catch-up size": açığın kapanan payının medyanı (1 = tam kapandı).
        "median_closed_share": median_share,
        # §31 "false-positive rate": beklenen yönde getirisi olmayan sinyallerin payı
        # (isabetin tümleyeni; catch-up'ta göreli getiri <= 0).
        "false_positive_rate": 1 - hit.mean() if n else None,
        "mean_relative": done[f"rel_{h}"].mean() if n else None,
        "median_relative": done[f"rel_{h}"].median() if n else None,
        "mean_absolute": done[f"abs_{h}"].mean() if n else None,
        "median_absolute": done[f"abs_{h}"].median() if n else None,
    }


WALK_FORWARD_DAYS = 126  # walk-forward dilimi (işlem günü, ≈ 6 ay); sabit, parametre değil


def walk_forward_folds(
    days: pd.DatetimeIndex, length: int = WALK_FORWARD_DAYS
) -> list[tuple[pd.Timestamp, pd.Timestamp, bool]]:
    """Örtüşmeyen dilimler (başlangıç, bitiş, kısa mı), kronolojik sırada.

    Dilimler sondan başa kurulur: en yeni dilim pencerenin son gününde biter ve tam uzunluktadır;
    kısa dilim (partial) en eskiye düşer.
    """
    folds = []
    stop = len(days)
    while stop > 0:
        begin = max(0, stop - length)
        folds.append((days[begin], days[stop - 1], stop - begin < length))
        stop = begin
    return folds[::-1]


def overlapping_count(table: pd.DataFrame, h: int) -> int:
    """Aynı sembolde önceki sinyalden en fazla h işlem günü sonra gelen sinyaller."""
    if table.empty:
        return 0
    count = 0
    for _, group in table.groupby("symbol"):
        gaps = group["position"].diff()
        count += int((gaps <= h).sum())
    return count


# --- Portföy -------------------------------------------------------------------------
def daily_risk_free(rates: pd.Series, calendar: pd.DatetimeIndex) -> pd.Series:
    """Yürürlükteki yıllık oran (%), günlük getiriye: (1 + r)^(1/252) - 1 (point-in-time)."""
    rates = rates.sort_index()
    positions = rates.index.searchsorted(calendar, side="right") - 1
    annual = np.where(positions >= 0, rates.to_numpy()[np.clip(positions, 0, None)], np.nan)
    return pd.Series((1 + annual / 100) ** (1 / TRADING_DAYS) - 1, index=calendar)


def simulate_portfolio(
    signals: pd.DataFrame,
    open_: pd.DataFrame,
    close: pd.DataFrame,
    rf: pd.Series,
    days: pd.DatetimeIndex,
    symbols: list[str],
    hold: int,
    cost: float,
) -> dict:
    """Eşit ağırlıklı kollar; kol başına aynı anda tek pozisyon, boştaki nakit rf kazanır.

    Dönem `days`; dönem sonunda açık pozisyon son kapanışla değerlenir (open_at_end).
    Dönüş: daily (portföy günlük getirisi), position_part / cash_part (günlük katkı),
    exposure (pozisyondaki kol payı), trades tablosu ve atlanan sinyal sayısı.
    """
    index = close.index
    first, last = index.get_loc(days[0]), index.get_loc(days[-1])
    n_days = last - first + 1
    sleeve_returns = np.tile(rf.loc[days].to_numpy(), (len(symbols), 1))
    in_position = np.zeros((len(symbols), n_days), dtype=bool)
    trades, skipped = [], 0
    closes = close[symbols].to_numpy()
    opens = open_[symbols].to_numpy()
    for k, symbol in enumerate(symbols):
        busy_until = -1
        mine = signals[signals["symbol"] == symbol].sort_values("date")
        for day in mine["date"]:
            i = index.get_loc(day)
            entry, exit_ = i + 1, i + hold
            if entry > last or np.isnan(opens[entry, k]):
                continue
            if entry <= busy_until:
                skipped += 1
                continue
            end = min(exit_, last)
            complete = exit_ <= last
            path = np.empty(end - entry + 1)
            path[0] = (1 - cost) * closes[entry, k] / opens[entry, k] - 1
            if end > entry:
                path[1:] = closes[entry + 1 : end + 1, k] / closes[entry:end, k] - 1
            if complete:
                path[-1] = (1 + path[-1]) * (1 - cost) - 1
            sleeve_returns[k, entry - first : end - first + 1] = path
            in_position[k, entry - first : end - first + 1] = True
            busy_until = end
            trades.append(
                {
                    "symbol": symbol,
                    "signal_date": day,
                    "entry_date": index[entry],
                    "exit_date": index[end],
                    "holding_days": end - entry + 1,
                    "net_return": float(np.prod(1 + path) - 1),
                    "complete": bool(complete),
                }
            )
    n = len(symbols)
    rf_days = rf.loc[days].to_numpy()
    position_part = np.where(in_position, sleeve_returns, 0).sum(axis=0) / n
    cash_part = np.where(in_position, 0, rf_days).sum(axis=0) / n
    return {
        "daily": pd.Series(sleeve_returns.mean(axis=0), index=days),
        "position_part": pd.Series(position_part, index=days),
        "cash_part": pd.Series(cash_part, index=days),
        "exposure": pd.Series(in_position.mean(axis=0), index=days),
        "trades": pd.DataFrame(
            trades,
            columns=[
                "symbol",
                "signal_date",
                "entry_date",
                "exit_date",
                "holding_days",
                "net_return",
                "complete",
            ],
        ),
        "skipped_signals": skipped,
    }


def buy_and_hold(
    open_: pd.DataFrame,
    close: pd.DataFrame,
    days: pd.DatetimeIndex,
    symbols: list[str],
    cost: float = 0.0,
) -> pd.Series:
    """Eşit ağırlıklı al-tut: ilk gün açılışta al, son gün kapanışta sat (maliyet bir kez)."""
    index = close.index
    first, last = index.get_loc(days[0]), index.get_loc(days[-1])
    series = []
    for symbol in symbols:
        c = close[symbol].to_numpy()
        o = open_[symbol].to_numpy()
        entry_open = o[first] if not np.isnan(o[first]) else c[first - 1] if first else c[first]
        path = np.empty(last - first + 1)
        path[0] = (1 - cost) * c[first] / entry_open - 1
        path[1:] = c[first + 1 : last + 1] / c[first:last] - 1
        path[-1] = (1 + path[-1]) * (1 - cost) - 1
        series.append(path)
    return pd.Series(np.nanmean(np.vstack(series), axis=0), index=days)


def performance(daily: pd.Series, rf: pd.Series) -> dict:
    """Kümülatif ve yıllık getiri, Sharpe (rf'ye göre fazla getiri), maks. düşüş."""
    if daily.empty:
        return {"cumulative": None, "annual": None, "sharpe": None, "max_drawdown": None}
    equity = (1 + daily).cumprod()
    cumulative = equity.iloc[-1] - 1
    excess = daily - rf.reindex(daily.index)
    std = excess.std(ddof=1)
    return {
        "cumulative": cumulative,
        "annual": (1 + cumulative) ** (TRADING_DAYS / len(daily)) - 1,
        "sharpe": excess.mean() / std * np.sqrt(TRADING_DAYS) if std > 0 else None,
        "max_drawdown": (equity / equity.cummax() - 1).min(),
    }
