"""Getiri esası: hisse adj_close (temettü ve bölünme düzeltmeli), endeks fiyat endeksi.

Endeksler (XU100, XBANK, XUSIN) temettü içermez. Hisse getirisini endeks getirisiyle
karşılaştıran her araç (fark, yenme oranı, düzeltilmiş getiri) bu uyarıyı tek yerden ekler;
fark, endeksin temettü verimi kadar hisse lehine sapabilir (docs/tools.md).
"""

from __future__ import annotations

from collections.abc import Iterable

from bist import config
from bist.tools.core.envelope import warning

RETURN_BASIS_MISMATCH = "RETURN_BASIS_MISMATCH"


def return_basis_warning(symbols: Iterable[str]) -> list[dict]:
    """Karşılaştırmada endeks varsa tek uyarı (yoksa boş liste)."""
    indices = [s for s in dict.fromkeys(symbols) if s in config.INDICES]
    if not indices:
        return []
    return [
        warning(
            RETURN_BASIS_MISMATCH,
            f"Hisse getirisi temettü dahil, {', '.join(indices)} fiyat endeksi (temettü hariç).",
        )
    ]
