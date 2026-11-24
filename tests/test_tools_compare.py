"""tools.compare ve seçim kuralı: sentetik satırlarla Holm, seçim, test dönemi yalıtımı."""

from __future__ import annotations

import pytest

from bist.analytics import strategies as st
from bist.analytics.calendar_patterns import SIGNIFICANCE
from bist.tools import compare


def _row(p, hit=55.0, base=50.0, mean=1.0, below=False):
    return {
        "p_value": p,
        "p_holm": p,
        "hit_rate_pct": hit,
        "base_hit_rate_pct": base,
        "mean_net_return_pct": mean,
        "below_money_market": below,
        "portfolio": {"excess_vs_money_market_pp": -3.0 if below else 2.0},
    }


def test_holm_family_four_variants():
    p = {"variant_a": 0.01, "variant_b": 0.02, "variant_c": 0.03, "variant_d": None}
    out = st.holm_family(p, SIGNIFICANCE)
    # m = 3 (None aileye girmez): 0.03, 0.04, 0.04
    assert out["variant_a"]["p_holm"] == pytest.approx(0.03)
    assert out["variant_b"]["p_holm"] == pytest.approx(0.04)
    assert out["variant_c"]["p_holm"] == pytest.approx(0.04)
    assert out["variant_d"] == {"p_holm": None, "significant": None}
    assert all(out[v]["significant"] for v in ("variant_a", "variant_b", "variant_c"))


def test_select_best_highest_mean_then_simpler():
    rows = {
        "variant_a": _row(0.01, mean=1.5),
        "variant_b": _row(0.01, mean=2.0),
        "variant_c": _row(0.01, mean=2.0),  # eşitlik: daha basit olan B
        "variant_d": _row(0.20, mean=9.0),  # Holm'a göre anlamsız: uygun değil
    }
    out = st.select_best(rows, SIGNIFICANCE)
    assert out["best"] == "variant_b"
    assert out["eligible"] == ["variant_a", "variant_b", "variant_c"]


def test_select_best_requires_hit_above_base():
    rows = {"variant_a": _row(0.001, hit=48.0, base=50.0, mean=3.0), "variant_b": _row(0.3)}
    out = st.select_best(rows, SIGNIFICANCE)
    assert out["best"] is None and out["eligible"] == []
    assert "Holm" in out["reason"]
    assert out["candidate"] == "variant_a"  # en düşük Holm p (yalnız para piyasası raporu için)


def test_select_best_none_candidate_tie_is_simpler():
    rows = {v: _row(0.5) for v in st.VARIANTS}
    out = st.select_best(rows, SIGNIFICANCE)
    assert out["best"] is None and out["candidate"] == "variant_a"


def test_selection_reports_money_market_of_best_or_candidate():
    test = {"variants": {"variant_a": _row(0.01, below=True), "variant_b": _row(0.6)}}
    out = compare.selection(test)
    assert out["best"] == "variant_a"
    assert out["money_market"] == {
        "variant": "variant_a",
        "below_money_market": True,
        "excess_vs_money_market_pp": -3.0,
    }


def test_development_rows_do_not_affect_selection(monkeypatch):
    """Seçim yalnız test bloğundan: geliştirme satırları ne olursa olsun sonuç aynı."""
    test_rows = {"variant_a": _row(0.01, mean=1.0), "variant_b": _row(0.01, mean=2.0)}
    calls = []

    def run(dev_rows):
        def period(ctx, masks, variants, period, cost):
            calls.append(period)
            rows = test_rows if period == st.TEST_PERIOD else dev_rows
            return {"variants": {v: rows[v] for v in variants}, "references": {}}

        monkeypatch.setattr(compare, "_context", lambda as_of: {"universe": []})
        monkeypatch.setattr(compare, "_masks", lambda ctx, variants: {})
        monkeypatch.setattr(compare, "_period", period)
        return compare.compare_strategies(("variant_b", "variant_a"))

    good_dev = {v: _row(0.0001, mean=50.0) for v in ("variant_a", "variant_b")}
    bad_dev = {v: _row(0.9, hit=10.0, mean=-50.0) for v in ("variant_a", "variant_b")}
    first, second = run(good_dev), run(bad_dev)
    assert first["selection"] == second["selection"]
    assert first["selection"]["best"] == "variant_b"
    assert set(calls) == {st.TEST_PERIOD, st.DEV_PERIOD}
    assert first["test"]["variants"].keys() == {"variant_a", "variant_b"}


def test_unknown_variants_rejected():
    with pytest.raises(ValueError):
        compare.compare_strategies(("variant_x",))


def test_low_sample_uses_strategies_v1_threshold():
    assert compare.low_sample(29, []) and not compare.low_sample(30, [])
    assert compare.low_sample(40, ["LOW_SAMPLE"])
