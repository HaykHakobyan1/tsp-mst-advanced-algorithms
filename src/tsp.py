"""
tsp.py — Travelling Salesman Problem algorithms (implemented manually).

* brute_force_tsp      exact; enumerates all (n-1)! tours with a fixed start.
* nearest_neighbor_tsp greedy constructive heuristic, O(n^2).
* two_opt              optional local-search improvement of any tour.

All functions take a symmetric distance matrix `d` (see graph_utils) and
return a TSPResult: the tour (list of city indices, starting city first,
the return to the start is implicit) and its closed length.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from typing import List, Optional

from graph_utils import Matrix, complete_graph_from_matrix, tour_length, validate_matrix

BRUTE_FORCE_LIMIT = 12  # 11! = 39,916,800 tours; beyond this is impractical in Python


@dataclass
class TSPResult:
    tour: List[int]
    length: float
    tours_evaluated: int = 0
    algorithm: str = ""
    extra: dict = field(default_factory=dict)

    def closed_tour(self) -> List[int]:
        """Tour with the start city repeated at the end (for display/plotting)."""
        return self.tour + self.tour[:1] if self.tour else []


# --------------------------------------------------------------------------
# Exact: brute force
# --------------------------------------------------------------------------
def brute_force_tsp(d: Matrix, start: int = 0, limit: int = BRUTE_FORCE_LIMIT) -> TSPResult:
    """Exact TSP by exhaustive search.

    1. Fix the starting city (removes n equivalent rotations of each cycle).
    2. Generate every permutation of the remaining n-1 cities: (n-1)! tours.
    3. For each permutation build the closed tour start -> ... -> start.
    4. Compute its length and keep the shortest seen so far.

    Time  : Theta((n-1)! * n)  — (n-1)! tours, O(n) to sum each one.
            Conventionally written O(n!).
    Memory: O(n) — permutations are generated lazily by itertools.
    """
    validate_matrix(d)
    n = len(d)
    if not 0 <= start < n:
        raise ValueError("start city out of range")
    if n > limit:
        raise ValueError(f"brute force refused for n={n} (> {limit}): "
                         f"{n-1}! tours would take too long")
    if n == 1:
        return TSPResult([start], 0.0, 1, "brute_force")

    others = [c for c in range(n) if c != start]
    best_tour: Optional[List[int]] = None
    best_len = float("inf")
    count = 0
    for perm in itertools.permutations(others):
        # length of start -> perm[0] -> ... -> perm[-1] -> start
        length = d[start][perm[0]]
        for k in range(len(perm) - 1):
            length += d[perm[k]][perm[k + 1]]
        length += d[perm[-1]][start]
        count += 1
        if length < best_len:
            best_len = length
            best_tour = [start, *perm]
    return TSPResult(best_tour, best_len, count, "brute_force")


# --------------------------------------------------------------------------
# Heuristic: nearest neighbour
# --------------------------------------------------------------------------
def nearest_neighbor_tsp(d: Matrix, start: int = 0) -> TSPResult:
    """Greedy Nearest Neighbour heuristic.

    From the current city always move to the closest unvisited city;
    after all cities are visited, return to the start.

    Time: n-1 steps, each scanning up to n candidates -> O(n^2).
    No optimality guarantee: an early greedy choice can force long
    edges later (in particular the final return edge).
    """
    validate_matrix(d)
    n = len(d)
    if not 0 <= start < n:
        raise ValueError("start city out of range")
    visited = [False] * n
    visited[start] = True
    tour = [start]
    current = start
    for _ in range(n - 1):
        best_city, best_dist = -1, float("inf")
        for city in range(n):
            if not visited[city] and d[current][city] < best_dist:
                best_city, best_dist = city, d[current][city]
        visited[best_city] = True
        tour.append(best_city)
        current = best_city
    return TSPResult(tour, tour_length(tour, d), 1, "nearest_neighbor")


def best_start_nearest_neighbor(d: Matrix) -> TSPResult:
    """Run Nearest Neighbour from every start city and keep the best: O(n^3)."""
    best = None
    for s in range(len(d)):
        r = nearest_neighbor_tsp(d, s)
        if best is None or r.length < best.length - 1e-12:
            best = r
    # rotate so the tour starts at 0 for easy comparison
    i = best.tour.index(0)
    best.tour = best.tour[i:] + best.tour[:i]
    best.algorithm = "nn_best_start"
    best.tours_evaluated = len(d)
    return best


# --------------------------------------------------------------------------
# Optional local search: 2-opt
# --------------------------------------------------------------------------
def two_opt(d: Matrix, tour: List[int]) -> TSPResult:
    """2-opt local search: repeatedly reverse a segment tour[i..j] whenever
    replacing edges (a,b),(c,e) by (a,c),(b,e) shortens the tour.
    Stops at a 2-opt local optimum (no improving move). Each pass is O(n^2).
    """
    validate_matrix(d)
    t = list(tour)
    n = len(t)
    improved, passes = True, 0
    while improved and n >= 4:
        improved = False
        passes += 1
        for i in range(1, n - 1):
            for j in range(i + 1, n):
                a, b = t[i - 1], t[i]
                c, e = t[j], t[(j + 1) % n]
                delta = d[a][c] + d[b][e] - d[a][b] - d[c][e]
                if delta < -1e-12:
                    t[i:j + 1] = reversed(t[i:j + 1])
                    improved = True
    return TSPResult(t, tour_length(t, d), passes, "two_opt", {"passes": passes})


# --------------------------------------------------------------------------
# Link between MST and TSP: the MST "double-tree" 2-approximation
# --------------------------------------------------------------------------
def mst_approx_tsp(d: Matrix, start: int = 0) -> TSPResult:
    """MST-based 2-approximation for METRIC TSP (CLRS, APPROX-TSP-TOUR).

    1. Build an MST of the complete graph (our own Prim).
    2. Visit vertices in depth-first pre-order of the tree; skipping
       already-visited vertices is a "shortcut".
    Why it works: deleting one edge of the optimal tour leaves a spanning
    tree, so w(MST) <= OPT. A full walk of the tree costs 2*w(MST), and by the
    triangle inequality shortcuts never increase length -> tour <= 2*OPT.
    Time: O(n^2 log n) with the heap-based Prim on the complete graph.
    """
    from mst import prim_mst  # local import avoids a circular dependency
    validate_matrix(d)
    n = len(d)
    if n == 1:
        return TSPResult([start], 0.0, 1, "mst_2approx")
    tree = prim_mst(n, complete_graph_from_matrix(d), start=start)
    children = {v: [] for v in range(n)}
    for u, v, _ in tree.edges:  # Prim stores edges as (tree vertex, new vertex)
        children[u].append(v)
    order, stack = [], [start]
    while stack:  # iterative DFS pre-order
        u = stack.pop()
        order.append(u)
        stack.extend(sorted(children[u], key=lambda c: -d[u][c]))  # nearest child first
    return TSPResult(order, tour_length(order, d), 1, "mst_2approx",
                     {"mst_weight": tree.weight})


def percent_gap(heuristic_length: float, optimal_length: float) -> float:
    """Relative excess over the optimum, in percent."""
    if optimal_length == 0:
        return 0.0
    return 100.0 * (heuristic_length - optimal_length) / optimal_length
