"""
mst.py — Minimum Spanning Tree algorithms (implemented manually).

* DisjointSetUnion  Union-Find with path compression + union by rank.
* kruskal_mst       sort edges, add each edge that joins two components.
* prim_mst          grow one tree from a start vertex using a binary heap (heapq).

Both return an MSTResult: list of tree edges (u, v, w) and total weight.
Both raise DisconnectedGraphError if the graph is not connected
(a spanning tree does not exist; a minimum spanning *forest* would).
"""
from __future__ import annotations

import heapq
from dataclasses import dataclass
from typing import List, Sequence

from graph_utils import Edge, adjacency_list, validate_graph


class DisconnectedGraphError(ValueError):
    """Raised when no spanning tree exists because the graph is disconnected."""


@dataclass
class MSTResult:
    edges: List[Edge]
    weight: float
    algorithm: str = ""


# --------------------------------------------------------------------------
# Disjoint Set Union (Union-Find)
# --------------------------------------------------------------------------
class DisjointSetUnion:
    """Union-Find over elements 0..n-1.

    find(x)    returns the representative (root) of x's set, compressing the
               path so that every visited node points directly to the root.
    union(a,b) merges the two sets; the root of smaller rank is attached
               under the root of larger rank, keeping trees shallow.
    With both optimisations a sequence of m operations costs
    O(m * alpha(n)), where alpha is the inverse Ackermann function
    (alpha(n) <= 4 for any practical n).
    """

    def __init__(self, n: int):
        self.parent = list(range(n))
        self.rank = [0] * n
        self.components = n

    def find(self, x: int) -> int:
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != root:  # path compression (iterative)
            self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a: int, b: int) -> bool:
        """Merge the sets of a and b. Return False if already in the same set."""
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:  # union by rank
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        self.components -= 1
        return True


# --------------------------------------------------------------------------
# Kruskal
# --------------------------------------------------------------------------
def kruskal_mst(n: int, edges: Sequence[Edge]) -> MSTResult:
    """Kruskal's algorithm.

    1. Sort all edges by ascending weight            O(E log E)
    2. For each edge (u, v, w) in that order:
         if find(u) != find(v): take the edge, union(u, v)   (no cycle)
         else: skip it (u and v already connected -> would close a cycle)
    3. Stop as soon as V-1 edges are selected.
    Total: O(E log E) = O(E log V), dominated by the sort.
    """
    validate_graph(n, edges)
    dsu = DisjointSetUnion(n)
    tree: List[Edge] = []
    weight = 0.0
    for u, v, w in sorted(edges, key=lambda e: e[2]):
        if dsu.union(u, v):
            tree.append((u, v, w))
            weight += w
            if len(tree) == n - 1:
                break
    if len(tree) != n - 1:
        raise DisconnectedGraphError(
            f"graph is disconnected ({dsu.components} components); no spanning tree")
    return MSTResult(tree, weight, "kruskal")


# --------------------------------------------------------------------------
# Prim
# --------------------------------------------------------------------------
def prim_mst(n: int, edges: Sequence[Edge], start: int = 0) -> MSTResult:
    """Prim's algorithm with a binary heap ("lazy" version).

    1. Mark `start` as in the tree; push all its incident edges on a min-heap.
    2. Pop the cheapest edge (w, u, v). If v is already in the tree, discard
       it (stale entry). Otherwise add v and the edge to the tree and push
       every edge from v to a vertex not yet in the tree.
    3. Repeat until all V vertices are in the tree.
    Each edge is pushed at most twice -> O(E) heap operations of O(log E)
    = O(log V) each -> O(E log V) for a connected graph.
    """
    validate_graph(n, edges)
    if not 0 <= start < n:
        raise ValueError("start vertex out of range")
    adj = adjacency_list(n, edges)
    in_tree = [False] * n
    in_tree[start] = True
    heap = [(w, start, v) for v, w in adj[start]]
    heapq.heapify(heap)
    tree: List[Edge] = []
    weight = 0.0
    while heap and len(tree) < n - 1:
        w, u, v = heapq.heappop(heap)
        if in_tree[v]:
            continue  # stale: v was reached earlier by a cheaper edge
        in_tree[v] = True
        tree.append((u, v, w))
        weight += w
        for x, wx in adj[v]:
            if not in_tree[x]:
                heapq.heappush(heap, (wx, v, x))
    if len(tree) != n - 1:
        raise DisconnectedGraphError(
            f"graph is disconnected (reached {len(tree)+1} of {n} vertices); no spanning tree")
    return MSTResult(tree, weight, "prim")
