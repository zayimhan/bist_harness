"""Bir sembolün bir penceredeki veri kalitesini araç uyarılarına çevirir.

Kaynak: datastore düzeltme günlüğü (correction_log), kurumsal işlem tablosu ve
işlem takvimi. Kurallar docs/tools.md'de; kalite raporundaki (pipeline.quality)
eşiklerle aynı sabitler config'ten okunur.
"""

from __future__ import annotations

import pandas as pd

from bist import config
from bist.datastore import correction_log, trading_calendar
from bist.datastore.corrections import corporate_actions
from bist.tools.core.envelope import iso, warning

MISSING_SHARE_INVESTIGATE = 0.10  # Pencerede eksik gün oranı bunu aşarsa INVESTIGATE.
MAX_LISTED_DATES = 5


def _dates(days: pd.DatetimeIndex) -> str:
    shown = ", ".join(iso(d) for d in days[:MAX_LISTED_DATES])
    return shown + (" ..." if len(days) > MAX_LISTED_DATES else "")


def missing_days(frame: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp) -> pd.DatetimeIndex:
    """İşlem takviminde olup seride olmayan günler (pencere içinde)."""
    calendar = trading_calendar()
    expected = calendar[(calendar >= start) & (calendar <= end)]
    return expected.difference(frame.index)


def window_warnings(
    symbol: str, frame: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp
) -> tuple[list[dict], pd.DatetimeIndex]:
    """(uyarılar, eksik günler). Yalnız pencereyi etkileyen düzeltmeler raporlanır."""
    warnings: list[dict] = []
    fixes = correction_log(symbol)
    missing = missing_days(frame, start, end)
    if len(missing):
        warnings.append(
            warning(
                "MISSING_DAYS",
                f"{symbol} serisinde işlem takvimindeki {len(missing)} gün yok: {_dates(missing)}.",
            )
        )

    window_missing_volume = int(frame["volume"].isna().sum())
    if fixes.volume_set_missing > config.VOLUME_UNRELIABLE_DAYS:
        warnings.append(
            warning(
                "VOLUME_UNRELIABLE",
                f"{symbol} hacim verisi güvenilmez: tüm seride {fixes.volume_set_missing} gün, "
                f"bu pencerede {window_missing_volume} gün hacim eksik. "
                "Hacim istatistikleri yorumlanmamalı.",
            )
        )
    elif window_missing_volume:
        warnings.append(
            warning(
                "VOLUME_MISSING_DAYS",
                f"{symbol} için pencerede {window_missing_volume} gün hacim eksik; "
                "hacim ortalamaları eksik günler hariç hesaplandı.",
            )
        )

    actions = corporate_actions()
    for event in actions[actions["symbol"] == symbol].itertuples():
        if pd.Timestamp(event.apply_before) > start:
            warnings.append(
                warning(
                    "CORPORATE_ACTION_ADJUSTED",
                    f"{symbol}: {iso(event.apply_before)} öncesi fiyatlar {event.event} için "
                    f"{event.ratio:g}'e bölünerek düzeltildi.",
                )
            )

    dropped = pd.DatetimeIndex(fixes.placeholder_rows_dropped)
    dropped = dropped[(dropped >= start) & (dropped <= end)]
    if len(dropped):
        warnings.append(
            warning(
                "PLACEHOLDER_ROWS_DROPPED",
                f"{symbol}: işlem verisi olmayan yer tutucu satırlar atıldı: {_dates(dropped)}.",
            )
        )
    if fixes.post_analysis_split_factor != 1.0:
        warnings.append(
            warning(
                "POST_ANALYSIS_SPLIT_REVERSED",
                f"{symbol}: analiz tarihinden sonraki bölünmenin geçmişe etkisi geri alındı "
                f"(x{fixes.post_analysis_split_factor:g}).",
            )
        )
    if abs(fixes.adj_rebase_factor - 1) > 1e-6:
        warnings.append(
            warning(
                "ADJ_REBASED",
                f"{symbol}: adj_close seviyesi analiz tarihinden sonraki temettü etkisi "
                f"kaldırılarak yeniden bazlandı (x{fixes.adj_rebase_factor:.4f}); "
                "getiriler değişmez.",
            )
        )
    return warnings, missing


def decide_gate(warnings: list[dict], missing: int, expected: int) -> config.Gate:
    """Uyarı yoksa PASS, varsa PASS_WITH_WARNINGS; eksik gün payı yüksekse INVESTIGATE."""
    if expected and missing / expected > MISSING_SHARE_INVESTIGATE:
        return config.Gate.INVESTIGATE
    return config.Gate.PASS_WITH_WARNINGS if warnings else config.Gate.PASS
