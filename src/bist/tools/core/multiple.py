"""Hisseler arası çoklu test düzeltmesi (saf yardımcı; modele açılmaz).

Evren tablolarında aynı test 30 hissede tekrarlanır: her p sütunu hisseler ailesinde Holm ile
düzeltilir. Girdi araç zarflarındaki p değerleridir (`ratio` ile 4 basamağa yuvarlanmış); yeni
istatistik hesaplanmaz, yalnız düzeltme yapılır. Rapor kodu ve Faz 4 doğrulayıcısı bu modülü
çağırır (docs/labels.md).
"""

from __future__ import annotations

from bist.analytics.calendar_patterns import SIGNIFICANCE, holm
from bist.tools.core.envelope import ratio


def holm_across(rows: list[dict], p_key: str, alpha: float = SIGNIFICANCE) -> list[dict]:
    """Her satıra `{p_key}_holm` ve `{p_key}_significant` ekler (aile = p'si olan satırlar).

    p'si olmayan (None) satır aileye girmez; düzeltilmiş p ve anlamlılık None kalır.
    Girdi değiştirilmez, yeni satır listesi döner.
    """
    adjusted = holm([row.get(p_key) for row in rows])
    out = []
    for row, value in zip(rows, adjusted, strict=True):
        out.append(
            {
                **row,
                f"{p_key}_holm": ratio(value),
                f"{p_key}_significant": None if value is None else bool(value < alpha),
            }
        )
    return out


def family_size(rows: list[dict], p_key: str) -> int:
    """Ailedeki test sayısı (p'si olan satırlar)."""
    return sum(row.get(p_key) is not None for row in rows)
