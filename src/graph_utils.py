"""
graph_utils.py — Shared graph representation and utility functions.

Representations used in this project
------------------------------------
* Cities (TSP): a list of (x, y) coordinates; distances are Euclidean and
  stored in a symmetric n x n distance matrix (list of lists of floats).
* Weighted undirected graphs (MST): a vertex count `n` (vertices are the
  integers 0..n-1) plus an edge list [(u, v, w), ...] with u != v.
  An adjacency list {u: [(v, w), ...]} is derived from the edge list when
  an algorithm (Prim) needs neighbourhood access.
"""
from __future__ import annotations

import math
import random
from typing import Dict, List, Sequence, Tuple

Point = Tuple[float, float]
Edge = Tuple[int, int, float]
Matrix = List[List[float]]


# --------------------------------------------------------------------------
# Cities and distances (TSP)
# --------------------------------------------------------------------------
def generate_cities(n: int, seed: int | None = None, size: float = 100.0) -> List[Point]:
    """Generate n random cities uniformly in the square [0, size] x [0, size]."""
    if n < 1:
        raise ValueError("number of cities must be >= 1")
    rng = random.Random(seed)
    return [(round(rng.uniform(0, size), 2), round(rng.uniform(0, size), 2)) for _ in range(n)]


def euclidean(a: Point, b: Point) -> float:
    """Euclidean distance between two points."""
    return math.hypot(a[0] - b[0], a[1] - b[1])


def distance_matrix(cities: Sequence[Point]) -> Matrix:
    """Build the symmetric Euclidean distance matrix (D[i][i] = 0, D[i][j] = D[j][i])."""
    n = len(cities)
    d = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            w = euclidean(cities[i], cities[j])
            d[i][j] = w
            d[j][i] = w
    return d


def validate_matrix(d: Matrix) -> None:
    """Raise ValueError if d is not a square, symmetric, non-negative matrix."""
    n = len(d)
    if n == 0:
        raise ValueError("distance matrix is empty")
    for i, row in enumerate(d):
        if len(row) != n:
            raise ValueError("distance matrix must be square")
        if row[i] != 0:
            raise ValueError("diagonal entries must be 0")
        for j, w in enumerate(row):
            if w < 0 or (isinstance(w, float) and math.isnan(w)):
                raise ValueError("distances must be non-negative numbers")
            if abs(w - d[j][i]) > 1e-9:
                raise ValueError("distance matrix must be symmetric")


def tour_length(tour: Sequence[int], d: Matrix) -> float:
    """Length of a closed tour. `tour` lists each city once; the return edge
    from the last city to the first is added automatically."""
    if len(tour) < 2:
        return 0.0
    total = 0.0
    for k in range(len(tour)):
        total += d[tour[k]][tour[(k + 1) % len(tour)]]
    return total


def is_valid_tour(tour: Sequence[int], n: int) -> bool:
    """True iff the tour visits every vertex 0..n-1 exactly once."""
    return len(tour) == n and sorted(tour) == list(range(n))


# --------------------------------------------------------------------------
# Weighted undirected graphs (MST)
# --------------------------------------------------------------------------
def complete_graph_from_matrix(d: Matrix) -> List[Edge]:
    """Edge list of the complete graph induced by a distance matrix."""
    n = len(d)
    return [(i, j, d[i][j]) for i in range(n) for j in range(i + 1, n)]


def generate_connected_graph(n: int, density: float, seed: int | None = None,
                             max_weight: int = 1000) -> List[Edge]:
    """Generate a random connected, weighted, undirected simple graph.

    density in (0, 1] is the fraction of the n(n-1)/2 possible edges.
    Connectivity is guaranteed by first building a random spanning tree
    (each vertex i >= 1 links to a random earlier vertex of a random
    permutation), then adding distinct random edges until the target
    edge count is reached. Weights are random integers in [1, max_weight].
    """
    if n < 1:
        raise ValueError("n must be >= 1")
    if not 0 < density <= 1:
        raise ValueError("density must be in (0, 1]")
    rng = random.Random(seed)
    max_edges = n * (n - 1) // 2
    target = max(n - 1, min(max_edges, round(density * max_edges)))

    order = list(range(n))
    rng.shuffle(order)
    present = set()
    edges: List[Edge] = []

    def add(u: int, v: int) -> None:
        a, b = (u, v) if u < v else (v, u)
        present.add((a, b))
        edges.append((a, b, rng.randint(1, max_weight)))

    for i in range(1, n):  # random spanning tree -> connected
        add(order[i], order[rng.randrange(i)])

    if target - len(edges) > max_edges // 2:
        # Dense case: enumerate missing pairs and sample (avoids slow rejection).
        missing = [(i, j) for i in range(n) for j in range(i + 1, n) if (i, j) not in present]
        for (u, v) in rng.sample(missing, target - len(edges)):
            add(u, v)
    else:
        while len(edges) < target:  # sparse case: rejection sampling
            u, v = rng.randrange(n), rng.randrange(n)
            if u != v and (min(u, v), max(u, v)) not in present:
                add(u, v)
    return edges


def adjacency_list(n: int, edges: Sequence[Edge]) -> Dict[int, List[Tuple[int, float]]]:
    """Adjacency list of an undirected graph."""
    adj: Dict[int, List[Tuple[int, float]]] = {v: [] for v in range(n)}
    for u, v, w in edges:
        adj[u].append((v, w))
        adj[v].append((u, w))
    return adj


def validate_graph(n: int, edges: Sequence[Edge]) -> None:
    """Raise ValueError for malformed graph input."""
    if n < 1:
        raise ValueError("graph must have at least one vertex")
    for e in edges:
        if len(e) != 3:
            raise ValueError(f"edge {e!r} must be (u, v, w)")
        u, v, w = e
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError(f"edge {e!r} references a vertex outside 0..{n-1}")
        if isinstance(w, float) and math.isnan(w):
            raise ValueError(f"edge {e!r} has NaN weight")


def is_connected(n: int, edges: Sequence[Edge]) -> bool:
    """Breadth-first connectivity check."""
    if n <= 1:
        return True
    adj = adjacency_list(n, edges)
    seen = {0}
    stack = [0]
    while stack:
        u = stack.pop()
        for v, _ in adj[u]:
            if v not in seen:
                seen.add(v)
                stack.append(v)
    return len(seen) == n


def total_weight(edges: Sequence[Edge]) -> float:
    """Sum of the weights of an edge list (e.g. a spanning tree)."""
    return sum(w for _, _, w in edges)


def has_cycle(n: int, edges: Sequence[Edge]) -> bool:
    """Cycle detection with a tiny union-find (independent of mst.py)."""
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for u, v, _ in edges:
        ru, rv = find(u), find(v)
        if ru == rv:
            return True
        parent[ru] = rv
    return False
