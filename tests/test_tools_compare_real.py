"""compare_strategies gerçek veriyle: altın dosya (tests/golden/strategies_v1.json).

Sonuçlar docs/strategies.md "Sonuçlar (strategies_v1)" bölümündedir. Veri yoksa atlanır.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bist import config
from bist.tools.compare import compare_strategies

GOLDEN = Path(__file__).parent / "golden" / "strategies_v1.json"
NEEDED = [
    config.MACRO_DIR / "usdtry.parquet",
    *(config.PRICE_DIR / f"{s}.parquet" for s in ["TUPRS", "AKBNK", "XU100"]),
]
pytestmark = pytest.mark.skipif(
    not all(p.exists() for p in NEEDED), reason="gerçek fiyat/makro verisi yok"
)


def test_compare_strategies_matches_golden():
    expected = json.loads(GOLDEN.read_text(encoding="utf-8"))
    actual = json.loads(json.dumps(compare_strategies(), ensure_ascii=False))
    assert actual == expected
    selection = actual["selection"]
    assert selection["best"] is None and selection["eligible"] == []
    assert selection["candidate"] == "variant_a"
    test = actual["test"]
    assert test["holm_family"] == ["variant_a", "variant_b", "variant_c", "variant_d"]
    assert "p_holm" not in test["references"]["sector_catch_up"]
    dev_counts = [
        actual["development_descriptive"]["variants"][v]["n_signals"] for v in test["holm_family"]
    ]
    assert dev_counts == [39, 23, 12, 12]  # fizibilite son turu ile aynı
