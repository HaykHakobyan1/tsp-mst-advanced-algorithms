import math

import pytest

from graph_utils import (distance_matrix, euclidean, generate_cities, generate_connected_graph,
                         has_cycle, is_connected, tour_length, total_weight, validate_matrix)


def test_euclidean_3_4_5():
    assert euclidean((0, 0), (3, 4)) == 5.0


def test_distance_matrix_symmetric_zero_diagonal():
    d = distance_matrix([(0, 0), (3, 4), (6, 0)])
    assert d == [[0, 5, 6], [5, 0, 5], [6, 5, 0]]


def test_tour_length_unit_square():
    d = distance_matrix([(0, 0), (0, 1), (1, 1), (1, 0)])
    assert tour_length([0, 1, 2, 3], d) == pytest.approx(4.0)
    assert tour_length([0, 2, 1, 3], d) == pytest.approx(2 + 2 * math.sqrt(2))


def test_cities_reproducible():
    assert generate_cities(6, seed=1) == generate_cities(6, seed=1)


@pytest.mark.parametrize("n,density", [(10, 0.1), (50, 0.05), (50, 1.0), (200, 0.02), (100, 0.6)])
def test_generated_graph_connected_and_simple(n, density):
    edges = generate_connected_graph(n, density, seed=3)
    assert is_connected(n, edges)
    pairs = {(u, v) for u, v, _ in edges}
    assert len(pairs) == len(edges)          # no duplicate edges
    assert all(u != v for u, v, _ in edges)  # no self-loops
    assert len(edges) >= n - 1


def test_total_weight_and_cycle_helpers():
    tri = [(0, 1, 1), (1, 2, 2), (0, 2, 3)]
    assert total_weight(tri) == 6
    assert has_cycle(3, tri)
    assert not has_cycle(3, tri[:2])


@pytest.mark.parametrize("bad", [[], [[0, 1], [2, 0]], [[0, -1], [-1, 0]], [[0, 1, 2], [1, 0, 3]]])
def test_validate_matrix_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        validate_matrix(bad)
