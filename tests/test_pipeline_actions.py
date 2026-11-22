from __future__ import annotations

import pandas as pd

from bist.pipeline import actions


def test_normalize_keeps_only_event_days_from_data_start():
    index = pd.DatetimeIndex(
        ["2023-06-01", "2024-05-02", "2024-05-03", "2026-10-01"], tz="Europe/Istanbul"
    )
    history = pd.DataFrame(
        {"Close": [1, 2, 3, 4], "Dividends": [1.0, 0.5, 0.0, 0.0], "Stock Splits": [0, 0, 0, 2.0]},
        index=index,
    )
    frame = actions.normalize(history)
    assert list(frame.columns) == ["dividend", "split"]
    assert list(frame.index.strftime("%Y-%m-%d")) == ["2024-05-02", "2026-10-01"]
    assert frame.index.tz is None
