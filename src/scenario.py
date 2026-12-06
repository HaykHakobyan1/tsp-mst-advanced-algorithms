"""
scenario.py — Two concrete real-life problems solved with the project's algorithms.

A. Courier delivery route (TSP)
   A courier van leaves the depot, must deliver to 9 customers exactly once and
   return to the depot. Find the shortest closed route.
     nodes       depot + 9 delivery points (10 vertices)
     edges       every pair of points (complete graph, 45 edges)
     weights     distance in km (straight-line, as an approximation of road distance)
     constraints visit each customer exactly once; start and end at the depot

B. Fibre-optic network (MST)
   An internet provider must connect 12 buildings of a neighbourhood with fibre.
   Cable can only be laid along streets, so only some building pairs can be linked
   directly (candidate trenches). Find the cheapest set of trenches connecting
   all buildings.
     nodes       12 buildings (12 vertices)
     edges       21 candidate trenches along streets
     weights     trench length in metres
     constraints every building connected; no redundant cable (no cycles);
                 only candidate trenches may be used

The coordinates are an ILLUSTRATIVE case designed for this report (a district
of roughly 6 x 5 km and a neighbourhood of roughly 900 x 600 m); they are not
taken from a real map.
"""
from __future__ import annotations

import math
from typing import Dict, List, Tuple

from graph_utils import distance_matrix

# ---------------------------------------------------------------- A. delivery (km)
DELIVERY_POINTS: List[Tuple[str, float, float]] = [
    ("Depot", 0.6, 0.8),
    ("Pharmacy", 1.9, 3.6),
    ("Bakery", 3.4, 4.6),
    ("Bookshop", 5.2, 4.1),
    ("Hospital", 5.8, 2.4),
    ("School", 4.5, 1.2),
    ("Office park", 2.9, 0.3),
    ("Supermarket", 3.1, 2.3),
    ("Library", 0.9, 2.6),
    ("Café", 4.4, 3.2),
]
VAN_SPEED_KMH = 25          # assumed average urban speed
STOP_MINUTES = 4            # assumed time per delivery stop


def delivery_problem():
    """Return (names, coordinates, distance matrix in km)."""
    names = [p[0] for p in DELIVERY_POINTS]
    coords = [(p[1], p[2]) for p in DELIVERY_POINTS]
    return names, coords, distance_matrix(coords)


def route_minutes(length_km: float, stops: int) -> float:
    return length_km / VAN_SPEED_KMH * 60 + stops * STOP_MINUTES


# ---------------------------------------------------------------- B. fibre (metres)
BUILDINGS: List[Tuple[str, float, float]] = [
    ("B0 Exchange", 60, 300),
    ("B1 School", 230, 520),
    ("B2 Clinic", 250, 140),
    ("B3 Tower A", 420, 380),
    ("B4 Tower B", 470, 560),
    ("B5 Market", 450, 90),
    ("B6 Library", 610, 260),
    ("B7 Gym", 680, 470),
    ("B8 Hotel", 760, 120),
    ("B9 Offices", 860, 330),
    ("B10 Homes N", 900, 560),
    ("B11 Homes S", 940, 60),
]
# candidate trenches (pairs of building indices) — only along streets
TRENCHES: List[Tuple[int, int]] = [
    (0, 1), (0, 2), (0, 3), (1, 3), (1, 4), (2, 3), (2, 5), (3, 4), (3, 6),
    (4, 7), (5, 6), (5, 8), (6, 7), (6, 8), (6, 9), (7, 9), (7, 10), (8, 9),
    (8, 11), (9, 10), (9, 11),
]


def fibre_problem():
    """Return (names, coordinates, edge list [(u, v, metres)])."""
    names = [b[0] for b in BUILDINGS]
    coords = [(b[1], b[2]) for b in BUILDINGS]
    edges = [(u, v, round(math.dist(coords[u], coords[v]))) for u, v in TRENCHES]
    return names, coords, edges


def star_baseline(coords, hub: int = 0) -> float:
    """Naive design for comparison: a direct cable from the exchange to every building."""
    return sum(round(math.dist(coords[hub], c)) for i, c in enumerate(coords) if i != hub)


def run_all():
    """Solve both scenarios with every relevant algorithm. Returns a dict of results."""
    import time

    from mst import kruskal_mst, prim_mst
    from tsp import brute_force_tsp, mst_approx_tsp, nearest_neighbor_tsp, percent_gap, two_opt

    def timed(fn, *a):
        t0 = time.perf_counter()
        r = fn(*a)
        return r, time.perf_counter() - t0

    names, coords, d = delivery_problem()
    bf, t_bf = timed(brute_force_tsp, d)
    nn, t_nn = timed(nearest_neighbor_tsp, d)
    op, t_op = timed(two_opt, d, nn.tour)
    ma, t_ma = timed(mst_approx_tsp, d)
    naive = list(range(len(names)))
    from graph_utils import tour_length
    naive_len = tour_length(naive, d)
    tsp = {
        "names": names, "coords": coords, "matrix": d,
        "rows": [
            ("Brute force (optimal)", bf, t_bf),
            ("Nearest Neighbour", nn, t_nn),
            ("NN + 2-opt", op, t_nn + t_op),
            ("MST 2-approximation", ma, t_ma),
        ],
        "naive_length": naive_len, "optimal": bf.length,
        "gap": {"nn": percent_gap(nn.length, bf.length), "op": percent_gap(op.length, bf.length),
                "ma": percent_gap(ma.length, bf.length), "naive": percent_gap(naive_len, bf.length)},
    }
    bnames, bcoords, edges = fibre_problem()
    k, t_k = timed(kruskal_mst, len(bnames), edges)
    p, t_p = timed(prim_mst, len(bnames), edges)
    star = star_baseline(bcoords)
    mst = {"names": bnames, "coords": bcoords, "edges": edges, "kruskal": (k, t_k),
           "prim": (p, t_p), "star": star, "all_trenches": sum(w for *_, w in edges)}
    return {"tsp": tsp, "mst": mst}
