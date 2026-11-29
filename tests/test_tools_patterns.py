from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from bist import config
from bist.datastore import LookAheadError, clear_cache
from bist.tools import call_tool, test_weekday_pattern, to_json

DAYS = pd.bdate_range(config.DATA_START, config.ANALYSIS_DATE, name="date")
IN = {"start": "2024-01-01", "end": "2025-06-30"}
OUT = {"start": "2025-07-01", "end": "2026-09-10"}


def _write(directory, returns):
    close = 100 * np.cumprod(1 + returns)
    frame = pd.DataFrame(
        {
            "open": close,
            "high": close,
            "low": close,
            "close": close,
            "adj_close": close,
            "volume": 1e6,
        },
        index=DAYS,
    )
    frame.to_parquet(directory / "THYAO.parquet")
    clear_cache()


def _pattern_returns(seed=0, flip_after="2025-07-01"):
    """DDD haftalarında Per-Cum yükselir; flip_after sonrası düşer."""
    rng = np.random.default_rng(seed)
    returns = rng.normal(0, 0.01, len(DAYS))
    weekdays = DAYS.day_of_week
    for i in range(len(DAYS)):
        if weekdays[i] == 0 and i + 4 < len(DAYS) and rng.random() < 0.5:
            returns[i : i + 3] = -np.abs(returns[i : i + 3]) - 0.002
            sign = 1 if DAYS[i] < pd.Timestamp(flip_after) else -1
            returns[i + 3 : i + 5] = sign * (np.abs(returns[i + 3 : i + 5]) + 0.01)
    return returns


@pytest.fixture
def prices(price_dir):
    _write(price_dir, _pattern_returns())
    return price_dir


def test_known_sequence_is_found_and_reversal_detected(prices):
    env = test_weekday_pattern("THYAO", {"type": "week_sequence", "signs": "DDDUU"}, IN, OUT)
    result = env["result"]
    inside = result["in_sample"]
    assert inside["condition_signs"] == "DDD" and inside["outcome_days"] == ["Per", "Cum"]
    assert inside["n_condition"] >= 20
    assert inside["conditional"]["mean_pct"] > inside["unconditional"]["mean_pct"]
    assert inside["welch_p"] < 0.05 and inside["binomial_p"] < 0.05
    assert result["out_of_sample"]["mean_diff_pp"] < 0
    assert result["stability"] == "reversed"
    assert result["n_tests_in_family"] == 1
    assert "iyimserdir" in result["multiple_testing_note"]
    assert inside["cost_adjusted_mean_pct"] == pytest.approx(
        inside["conditional"]["mean_pct"] - 0.5, abs=0.011
    )


def test_partial_weeks_are_excluded(prices):
    frame = pd.read_parquet(prices / "THYAO.parquet")
    frame.drop(pd.to_datetime(["2024-03-06", "2024-05-15"])).to_parquet(prices / "THYAO.parquet")
    clear_cache()
    env = test_weekday_pattern("THYAO", "week_sequence", IN, pattern_params={"signs": "DDDUU"})
    assert env["result"]["in_sample"]["n_partial_weeks_excluded"] >= 2
    assert "PARTIAL_WEEKS_EXCLUDED" in [w["code"] for w in env["warnings"]]


def test_weekday_effect_has_holm_and_kruskal(prices):
    env = test_weekday_pattern("THYAO", "weekday_effect", IN, OUT)
    days = env["result"]["in_sample"]["days"]
    assert set(days) == {"Pzt", "Sal", "Çar", "Per", "Cum"}
    for row in days.values():
        assert row["welch_p_holm"] >= row["welch_p"]
    assert env["result"]["in_sample"]["kruskal_p"] is not None
    assert env["result"]["n_tests_in_family"] == 5
    assert set(env["result"]["stability"]) == set(days)


def test_streak_and_large_move(prices):
    streak = test_weekday_pattern("THYAO", {"type": "streak_reversal", "n": 3, "m": 2}, IN)
    inside = streak["result"]["in_sample"]
    assert inside["n_events"] > 0 and inside["unconditional"]["n"] > inside["n_events"]
    assert streak["result"]["stability"] in {"not_significant", None}
    large = test_weekday_pattern(
        "THYAO", {"type": "large_move_reversal", "threshold_pct": 1.5}, IN, OUT
    )
    horizons = large["result"]["in_sample"]["horizons"]
    assert set(horizons) == {"1", "3", "5"}
    assert all(
        h["welch_p_holm"] is None or h["welch_p_holm"] >= h["welch_p"] for h in horizons.values()
    )
    assert large["result"]["n_tests_in_family"] == 3


def test_cost_erases_edge_warning(prices):
    returns = np.full(len(DAYS), 0.0004)  # her gün küçük artış: maliyet sonrası negatif
    returns[DAYS.day_of_week == 2] = -0.001
    _write(prices, returns)
    env = test_weekday_pattern("THYAO", "weekday_effect", IN)
    assert "COST_ERASES_EDGE" in [w["code"] for w in env["warnings"]]


def test_out_of_sample_is_clipped_at_as_of(prices):
    as_of = "2026-03-31"
    env = test_weekday_pattern("THYAO", "weekday_effect", IN, OUT, as_of=as_of)
    assert env["result"]["out_of_sample"]["period"]["end"] == as_of
    assert "END_CLIPPED" in [w["code"] for w in env["warnings"]]
    frame = pd.read_parquet(prices / "THYAO.parquet")
    frame.loc[frame.index > as_of, ["open", "high", "low", "close", "adj_close"]] *= 1.5
    frame.to_parquet(prices / "THYAO.parquet")
    clear_cache()
    assert to_json(test_weekday_pattern("THYAO", "weekday_effect", IN, OUT, as_of=as_of)) == (
        to_json(env)
    )
    with pytest.raises(LookAheadError):
        test_weekday_pattern("THYAO", "weekday_effect", IN, as_of="2026-09-11")


def test_parameter_validation(prices):
    bad = [
        {"pattern": {"type": "week_sequence", "signs": "DDXUU"}},
        {"pattern": {"type": "week_sequence", "signs": "DDDDD"}},  # koşul tüm hafta
        {"pattern": {"type": "week_sequence", "signs": "UAAAA"}},  # U/D sonuç günü yok
        {"pattern": {"type": "fibonacci"}},
        {"pattern": "weekday_effect", "in_sample": {"start": "2025-01-01", "end": "2024-01-01"}},
        {
            "pattern": "weekday_effect",
            "out_of_sample": {"start": "2025-01-01", "end": "2026-01-01"},
        },
        {"pattern": {"type": "large_move_reversal", "primary_horizon": 10}},
    ]
    for args in bad:
        env = call_tool("test_weekday_pattern", {"ticker": "THYAO", "in_sample": IN} | args)
        assert env["gate"] == "ANALYSIS_UNSAFE", args
        assert env["warnings"][0]["code"] == "INVALID_PARAMS", args


def test_up_streak_direction_and_default_envelope_unchanged(prices):
    """bist-ft2 (2026-11-29): direction="up" yükseliş serisi sonrası düşüş; varsayılan çağrının
    parametre yankısında direction yok (önceki zarflarla bayt bayt aynı)."""
    down = test_weekday_pattern("THYAO", {"type": "streak_reversal", "n": 3}, IN)
    assert "direction" not in down["params"]["pattern"]
    assert "direction" not in down["result"]["in_sample"]
    explicit = test_weekday_pattern(
        "THYAO", {"type": "streak_reversal", "n": 3, "direction": "down"}, IN
    )
    assert to_json(explicit) == to_json(down)
    up = test_weekday_pattern("THYAO", {"type": "streak_reversal", "n": 3, "direction": "up"}, IN)
    inside = up["result"]["in_sample"]
    assert up["params"]["pattern"]["direction"] == "up"
    assert inside["direction"] == "up" and inside["expected_direction"] == "down"
    assert inside["binomial_alternative"] == "less"
    assert inside["n_events"] != down["result"]["in_sample"]["n_events"]


def test_large_move_primary_horizon_defaults_to_given_horizons(prices):
    """2026-11-29: primary_horizon verilmezse 3 ufuklardaysa 3, değilse en küçük ufuk."""
    default = test_weekday_pattern("THYAO", {"type": "large_move_reversal"}, IN)
    explicit = test_weekday_pattern(
        "THYAO", {"type": "large_move_reversal", "primary_horizon": 3}, IN
    )
    assert to_json(default) == to_json(explicit)  # önceden geçerli çağrı aynı
    short = test_weekday_pattern(
        "THYAO", {"type": "large_move_reversal", "threshold_pct": 2, "horizons": [5, 1]}, IN
    )
    assert short["gate"] != "ANALYSIS_UNSAFE"
    assert short["params"]["pattern"]["primary_horizon"] == 1
    with pytest.raises(Exception, match="primary_horizon"):  # açık ve ufuk dışı: yine geçersiz
        test_weekday_pattern(
            "THYAO", {"type": "large_move_reversal", "horizons": [1, 5], "primary_horizon": 3}, IN
        )


def test_week_sequence_a_days_not_in_outcome(prices):
    """A (fark etmez) günleri sonuca girmez: UDAAA sonucu yalnız Salı (docs/patterns.md)."""
    env = test_weekday_pattern("THYAO", {"type": "week_sequence", "signs": "UDAAA"}, IN)
    ins = env["result"]["in_sample"]
    assert ins["condition_days"] == ["Pzt"] and ins["outcome_days"] == ["Sal"]
    assert ins["outcome_signs"] == "DAAA" and ins["binomial_alternative"] == "less"
    env = test_weekday_pattern("THYAO", {"type": "week_sequence", "signs": "DAAAU"}, IN)
    assert env["result"]["in_sample"]["outcome_days"] == ["Cum"]
