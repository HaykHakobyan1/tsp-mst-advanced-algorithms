from graph_utils import has_cycle, is_connected, is_valid_tour
from scenario import delivery_problem, fibre_problem, run_all, star_baseline


def test_delivery_problem_definition():
    names, coords, d = delivery_problem()
    assert len(names) == 10 and names[0] == "Depot"
    assert all(d[i][j] == d[j][i] for i in range(10) for j in range(10))


def test_delivery_solutions_valid_and_ordered():
    t = run_all()["tsp"]
    opt = t["optimal"]
    for label, res, _ in t["rows"]:
        assert is_valid_tour(res.tour, 10) and res.tour[0] == 0
        assert res.length >= opt - 1e-9
    assert t["naive_length"] >= opt


def test_fibre_problem_definition():
    names, coords, edges = fibre_problem()
    assert len(names) == 12 and len(edges) == 21
    assert is_connected(12, edges)


def test_fibre_mst():
    m = run_all()["mst"]
    k, _ = m["kruskal"]
    p, _ = m["prim"]
    assert k.weight == p.weight
    assert len(k.edges) == 11 and not has_cycle(12, k.edges) and is_connected(12, k.edges)
    assert k.weight < m["star"] == star_baseline(m["coords"])
