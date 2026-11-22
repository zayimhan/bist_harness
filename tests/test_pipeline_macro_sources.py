from __future__ import annotations

import pandas as pd
import pytest

from bist.pipeline import evds, fred


def test_evds_parses_daily_and_monthly_dates_and_skips_blanks():
    daily = {
        "items": [
            {"Tarih": "02-01-2024", "TP_DK_USD_S_YTL": "29.72"},
            {"Tarih": "03-01-2024", "TP_DK_USD_S_YTL": None},
        ]
    }
    monthly = {"items": [{"Tarih": "2024-1", "TP_FG_J0": "1984.02"}]}

    usd = evds.parse_items(daily, "TP.DK.USD.S.YTL")
    cpi = evds.parse_items(monthly, "TP.FG.J0")

    assert usd.to_dict() == {pd.Timestamp("2024-01-02"): 29.72}
    assert cpi.index[0] == pd.Timestamp("2024-01-01")


class _FakeResponse:
    def __init__(self, status=200, content_type="application/json", payload=None):
        self.status_code = status
        self.headers = {"Content-Type": content_type}
        self.text = "<html>"
        self._payload = payload or {}

    def json(self):
        return self._payload


def test_evds_sends_key_in_header_not_url(monkeypatch):
    seen = {}

    def fake_get(url, headers, timeout):
        seen["url"], seen["headers"] = url, headers
        return _FakeResponse(payload={"items": [{"Tarih": "02-01-2024", "X_Y": "1"}]})

    monkeypatch.setattr(evds, "api_key", lambda: "secret")
    monkeypatch.setattr(evds.requests, "get", fake_get)
    evds.fetch_series("X.Y", "2024-01-01", "2024-01-31")

    assert seen["headers"] == {"key": "secret"}
    assert "secret" not in seen["url"]
    assert seen["url"].startswith(evds.BASE_URL)


def test_evds_rejects_html_answer(monkeypatch):
    monkeypatch.setattr(evds, "api_key", lambda: "secret")
    monkeypatch.setattr(
        evds.requests, "get", lambda *a, **k: _FakeResponse(content_type="text/html")
    )
    with pytest.raises(evds.EvdsError, match="JSON yerine"):
        evds.fetch_series("X.Y", "2024-01-01", "2024-01-31")


def test_fred_csv_drops_missing_markers():
    text = "observation_date,DFEDTARU\n2024-09-17,5.50\n2024-09-18,.\n2024-09-19,5.00\n"
    series = fred.parse_csv(text, "DFEDTARU")
    assert list(series.values) == [5.50, 5.00]
    assert series.index[-1] == pd.Timestamp("2024-09-19")


def test_evds_codes_come_from_config():
    codes = evds.evds_codes()
    assert "TP.DK.USD.S.YTL" in codes
    assert "DFEDTARU" not in codes  # FRED serisi
