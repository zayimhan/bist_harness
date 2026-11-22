"""config tutarlılığı: peer grupları, sepet hisseleri ve benchmark kuralı."""

from __future__ import annotations

from collections import Counter

import pytest

from bist import config


def test_peer_group_members_are_known_stocks():
    known = set(config.UNIVERSE) | set(config.PEER_ONLY)
    unknown = {m for members in config.PEER_GROUPS.values() for m in members} - known
    assert not unknown


def test_universe_stock_is_in_at_most_one_group():
    counts = Counter(m for members in config.PEER_GROUPS.values() for m in members)
    assert not [s for s in config.UNIVERSE if counts[s] > 1]


@pytest.mark.parametrize("group", list(config.PEER_GROUPS))
def test_group_has_two_members_and_a_universe_stock(group):
    members = config.PEER_GROUPS[group]
    assert len(members) >= 2
    assert any(m in config.UNIVERSE for m in members)


def test_benchmarks_are_downloaded_indices():
    assert config.DEFAULT_BENCHMARK in config.INDICES
    assert set(config.GROUP_BENCHMARKS.values()) <= set(config.INDICES)
    assert set(config.GROUP_BENCHMARKS) <= set(config.PEER_GROUPS)


def test_peer_only_stocks_are_outside_universe():
    assert not set(config.PEER_ONLY) & set(config.UNIVERSE)


def test_all_symbols_covers_universe_baskets_and_indices():
    symbols = config.all_symbols()
    assert len(symbols) == len(set(symbols))
    assert set(symbols) == set(config.UNIVERSE) | set(config.PEER_ONLY) | set(config.INDICES)


def test_benchmark_rule():
    assert config.benchmark_of("AKBNK") == "XBANK"
    assert config.benchmark_of("THYAO") == config.DEFAULT_BENCHMARK  # grubun endeksi yok
    assert config.benchmark_of("ASELS") == config.DEFAULT_BENCHMARK  # grubu yok
    assert config.peer_group_of("ASELS") is None
