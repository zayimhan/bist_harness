"""FRED (St. Louis Fed) serilerini CSV olarak indirir. Anahtar gerektirmez."""

from __future__ import annotations

import io

import pandas as pd
import requests

CSV_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"
TIMEOUT_SECONDS = 30


def parse_csv(text: str, code: str) -> pd.Series:
    """FRED CSV'sini tarih indeksli seriye çevirir; '.' ile gösterilen boşları atar."""
    frame = pd.read_csv(io.StringIO(text), na_values=["."])
    frame = frame.rename(columns={frame.columns[0]: "date"})
    series = frame.set_index(pd.to_datetime(frame["date"]))[code].dropna().astype(float)
    series.index.name = "date"
    return series.rename(code)


def fetch_series(code: str, start: str, end: str) -> pd.Series:
    params = {"id": code, "cosd": start, "coed": end}
    response = requests.get(CSV_URL, params=params, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    return parse_csv(response.text, code)
