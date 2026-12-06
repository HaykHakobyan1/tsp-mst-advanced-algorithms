import math
from functools import lru_cache

import pytest

from graph_utils import distance_matrix, generate_cities, is_valid_tour, tour_length
from tsp import (best_start_nearest_neighbor, brute_force_tsp, nearest_neighbor_tsp,
                 percent_gap, two_opt, mst_approx_tsp)


def held_karp(d):
    """Independent exact reference (Held–Karp dynamic programming, O(n^2 2^n))."""
    n = len(d)

    @lru_cache(maxsize=None)
    def g(mask, last):
        if mask == (1 << last) | 1:
            return d[0][last]
        prev = mask & ~(1 << last)
        return min(g(prev, k) + d[k][last]
                   for k in range(1, n) if prev & (1 << k) and k != last)

    full = (1 << n) - 1
    return min(g(full, k) + d[k][0] for k in range(1, n))


def test_brute_force_unit_square():
    d = distance_matrix([(0, 0), (0, 1), (1, 1), (1, 0)])
    r = brute_force_tsp(d)
    assert r.length == pytest.approx(4.0)
    assert r.tours_evaluated == math.factorial(3)


def test_brute_force_hand_checked_matrix():
    # Classic 4-city example; optimal tour 0-1-3-2-0 = 10+25+30+15 = 80
    d = [[0, 10, 15, 20], [10, 0, 35, 25], [15, 35, 0, 30], [20, 25, 30, 0]]
    r = brute_force_tsp(d)
    assert r.length == 80
    assert r.tour in ([0, 1, 3, 2], [0, 2, 3, 1])


@pytest.mark.parametrize("n", [4, 5, 6, 7, 8])
def test_brute_force_matches_held_karp(n):
    d = distance_matrix(generate_cities(n, seed=100 + n))
    r = brute_force_tsp(d)
    assert r.length == pytest.approx(held_karp(d))
    assert is_valid_tour(r.tour, n)
    assert r.tour[0] == 0
    assert r.tours_evaluated == math.factorial(n - 1)


@pytest.mark.parametrize("n", [2, 5, 12, 50])
def test_nearest_neighbor_valid_tour(n):
    d = distance_matrix(generate_cities(n, seed=n))
    r = nearest_neighbor_tsp(d)
    assert is_valid_tour(r.tour, n)
    assert r.tour[0] == 0
    assert r.closed_tour()[-1] == 0  # returns to start
    assert r.length == pytest.approx(tour_length(r.tour, d))


@pytest.mark.parametrize("seed", range(10))
def test_heuristics_never_beat_optimum(seed):
    d = distance_matrix(generate_cities(7, seed=seed))
    opt = brute_force_tsp(d).length
    nn = nearest_neighbor_tsp(d)
    assert nn.length >= opt - 1e-9
    assert best_start_nearest_neighbor(d).length <= nn.length + 1e-9
    assert two_opt(d, nn.tour).length <= nn.length + 1e-9


def test_nearest_neighbor_can_be_suboptimal():
    # Points on a line; greedy from the middle zig-zags.
    d = distance_matrix([(0, 0), (1, 0), (-2, 0), (4, 0), (-7, 0)])
    assert nearest_neighbor_tsp(d).length > brute_force_tsp(d).length


def test_trivial_sizes_and_invalid_input():
    assert brute_force_tsp([[0]]).length == 0
    assert brute_force_tsp([[0, 3], [3, 0]]).length == 6
    with pytest.raises(ValueError):
        brute_force_tsp(distance_matrix(generate_cities(13, seed=1)))  # refused, too large
    with pytest.raises(ValueError):
        nearest_neighbor_tsp([[0, 1], [2, 0]])  # asymmetric
    with pytest.raises(ValueError):
        nearest_neighbor_tsp([[0, 1], [1, 0]], start=5)


def test_percent_gap():
    assert percent_gap(110, 100) == pytest.approx(10.0)


@pytest.mark.parametrize("seed", range(10))
def test_mst_approx_within_factor_two(seed):
    d = distance_matrix(generate_cities(8, seed=seed))
    opt = brute_force_tsp(d).length
    r = mst_approx_tsp(d)
    assert is_valid_tour(r.tour, 8)
    assert r.extra["mst_weight"] <= opt + 1e-9      # MST is a lower bound
    assert opt - 1e-9 <= r.length <= 2 * opt + 1e-9  # 2-approximation guarantee
