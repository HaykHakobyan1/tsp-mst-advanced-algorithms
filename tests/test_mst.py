import networkx as nx
import pytest

from graph_utils import generate_connected_graph, has_cycle, is_connected, total_weight
from mst import DisconnectedGraphError, DisjointSetUnion, kruskal_mst, prim_mst

# CLRS (Cormen et al.) Figure 23.1 graph, vertices a..i -> 0..8, MST weight 37
CLRS = [(0, 1, 4), (0, 7, 8), (1, 2, 8), (1, 7, 11), (2, 3, 7), (2, 5, 4), (2, 8, 2),
        (3, 4, 9), (3, 5, 14), (4, 5, 10), (5, 6, 2), (6, 7, 1), (6, 8, 6), (7, 8, 7)]

ALGOS = [kruskal_mst, prim_mst]


@pytest.mark.parametrize("algo", ALGOS)
def test_clrs_example(algo):
    r = algo(9, CLRS)
    assert r.weight == 37
    assert len(r.edges) == 8


def check_spanning_tree(n, edges, result):
    original = {(min(u, v), max(u, v), w) for u, v, w in edges}
    assert len(result.edges) == n - 1                              # V-1 edges
    assert not has_cycle(n, result.edges)                           # acyclic
    assert is_connected(n, result.edges)                            # spans all vertices
    assert all((min(u, v), max(u, v), w) in original for u, v, w in result.edges)
    assert result.weight == pytest.approx(total_weight(result.edges))


@pytest.mark.parametrize("n,density,seed", [(10, 0.3, 1), (50, 0.1, 2), (100, 1.0, 3),
                                            (250, 0.02, 4), (300, 0.5, 5)])
def test_random_graphs_against_networkx(n, density, seed):
    edges = generate_connected_graph(n, density, seed=seed)
    k, p = kruskal_mst(n, edges), prim_mst(n, edges)
    check_spanning_tree(n, edges, k)
    check_spanning_tree(n, edges, p)
    assert k.weight == pytest.approx(p.weight)
    g = nx.Graph()
    g.add_weighted_edges_from(edges)
    ref = nx.minimum_spanning_tree(g).size(weight="weight")  # trusted reference
    assert k.weight == pytest.approx(ref)


def test_equal_weights_still_valid():
    edges = [(i, j, 1) for i in range(6) for j in range(i + 1, 6)]
    for algo in ALGOS:
        r = algo(6, edges)
        assert r.weight == 5
        assert not has_cycle(6, r.edges)


@pytest.mark.parametrize("algo", ALGOS)
def test_disconnected_graph_raises(algo):
    with pytest.raises(DisconnectedGraphError):
        algo(4, [(0, 1, 1), (2, 3, 1)])


@pytest.mark.parametrize("algo", ALGOS)
def test_invalid_input_raises(algo):
    with pytest.raises(ValueError):
        algo(3, [(0, 5, 1)])
    with pytest.raises(ValueError):
        algo(0, [])


@pytest.mark.parametrize("algo", ALGOS)
def test_single_vertex(algo):
    r = algo(1, [])
    assert r.edges == [] and r.weight == 0


def test_dsu_operations():
    dsu = DisjointSetUnion(5)
    assert dsu.union(0, 1) and dsu.union(1, 2)
    assert not dsu.union(0, 2)       # would create a cycle
    assert dsu.find(0) == dsu.find(2)
    assert dsu.find(3) != dsu.find(0)
    assert dsu.components == 3
