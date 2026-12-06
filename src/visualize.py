"""
visualize.py — Matplotlib plotting of graphs, TSP routes, MSTs and benchmark charts.
"""
from __future__ import annotations

import csv
import os
import sys
from collections import defaultdict
from typing import List, Optional, Sequence

import matplotlib

HEADLESS = (sys.platform.startswith("linux") and not os.environ.get("DISPLAY")
            and not os.environ.get("WAYLAND_DISPLAY"))
if HEADLESS and "MPLBACKEND" not in os.environ:
    matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
GRID, TEXT, MUTED = "#e5e5e5", "#1f1f1f", "#9c9c9c"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": MUTED,
    "axes.labelcolor": TEXT, "xtick.color": TEXT, "ytick.color": TEXT,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "legend.frameon": False, "figure.dpi": 110, "savefig.dpi": 200,
    "savefig.bbox": "tight",
})


def _finish(fig, path: Optional[str], show: bool):
    if path:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        fig.savefig(path)
    if show:
        plt.show()
    plt.close(fig)


# --------------------------------------------------------------------------
# Graph / route drawings
# --------------------------------------------------------------------------
def plot_tsp_routes(cities, routes: Sequence[tuple], title: str = "",
                    path: Optional[str] = None, show: bool = False):
    """routes: list of (label, tour, length). One panel per route, same cities."""
    fig, axes = plt.subplots(1, len(routes), figsize=(5.2 * len(routes), 4.8), squeeze=False)
    colors = [BLUE, ORANGE, AQUA]
    for ax, (label, tour, length), c in zip(axes[0], routes, colors):
        closed = list(tour) + [tour[0]]
        xs = [cities[i][0] for i in closed]
        ys = [cities[i][1] for i in closed]
        ax.plot(xs, ys, "-", color=c, lw=2, zorder=2)
        ax.scatter([p[0] for p in cities], [p[1] for p in cities], s=70, color="white",
                   edgecolor=TEXT, lw=1.2, zorder=3)
        sx, sy = cities[tour[0]]
        ax.scatter([sx], [sy], s=110, color=TEXT, zorder=4, label="start")
        for i, (x, y) in enumerate(cities):
            ax.annotate(str(i), (x, y), xytext=(5, 5), textcoords="offset points",
                        fontsize=8, color=TEXT)
        ax.set_title(f"{label}\nlength = {length:.2f}", fontsize=11)
        ax.set_aspect("equal", adjustable="datalim")
        ax.grid(False)
    if title:
        fig.suptitle(title, fontsize=12, y=1.02)
    _finish(fig, path, show)


def plot_mst(coords, edges_all, tree_edges, title: str = "", path: Optional[str] = None,
             show: bool = False, label_weights: bool = True, labels=None):
    """Draw the input graph (light grey) with the MST edges highlighted."""
    fig, ax = plt.subplots(figsize=(6.2, 5.2))
    in_tree = {(min(u, v), max(u, v)) for u, v, _ in tree_edges}
    for u, v, w in edges_all:
        ax.plot([coords[u][0], coords[v][0]], [coords[u][1], coords[v][1]],
                color="#d0d0d0", lw=0.8, zorder=1)
        if label_weights and (min(u, v), max(u, v)) not in in_tree:
            mx, my = (coords[u][0] + coords[v][0]) / 2, (coords[u][1] + coords[v][1]) / 2
            ax.annotate(f"{w:g}", (mx, my), fontsize=7, color=MUTED, ha="center")
    for u, v, w in tree_edges:
        ax.plot([coords[u][0], coords[v][0]], [coords[u][1], coords[v][1]],
                color=AQUA, lw=2.6, zorder=2)
        if label_weights:
            mx, my = (coords[u][0] + coords[v][0]) / 2, (coords[u][1] + coords[v][1]) / 2
            ax.annotate(f"{w:g}", (mx, my), fontsize=8, color=TEXT, ha="center",
                        bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))
    ax.scatter([c[0] for c in coords], [c[1] for c in coords], s=380 if labels else 90, color="white",
               edgecolor=TEXT, lw=1.2, zorder=3)
    for i, (x, y) in enumerate(coords):
        ax.annotate(labels[i] if labels else str(i), (x, y), ha="center", va="center",
                    fontsize=8, zorder=4)
    ax.set_title(title, fontsize=11)
    ax.set_aspect("equal", adjustable="datalim")
    ax.axis("off")
    _finish(fig, path, show)


# --------------------------------------------------------------------------
# Benchmark charts (read straight from the CSV files)
# --------------------------------------------------------------------------
def _read(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def _median(xs):
    s = sorted(xs)
    m = len(s) // 2
    return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2


def chart_tsp_time(tsp_csv, out):
    rows = _read(tsp_csv)
    by = defaultdict(lambda: defaultdict(list))
    for r in rows:
        by[r["algorithm"]][int(r["n"])].append(float(r["median_time_s"]))
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for algo, label, c, m in [("brute_force", "Brute force (exact)", BLUE, "o"),
                              ("nearest_neighbor", "Nearest Neighbour", ORANGE, "s")]:
        ns = sorted(by[algo])
        ax.plot(ns, [_median(by[algo][n]) for n in ns], marker=m, ms=7, lw=2, color=c, label=label)
    ax.set_yscale("log")
    ax.set_xlabel("number of cities n")
    ax.set_ylabel("median execution time (s, log scale)")
    ax.set_title("TSP: execution time vs number of cities", loc="left", fontsize=12)
    ax.legend()
    _finish(fig, out, False)


def chart_tsp_distance(tsp_csv, out):
    rows = _read(tsp_csv)
    by = defaultdict(lambda: defaultdict(list))
    for r in rows:
        by[r["algorithm"]][int(r["n"])].append(float(r["length"]))
    ns = sorted(by["brute_force"])
    fig, ax = plt.subplots(figsize=(7, 4.2))
    width = 0.27
    series = [("brute_force", "Brute force (optimal)", BLUE),
              ("nearest_neighbor", "Nearest Neighbour", ORANGE),
              ("two_opt", "NN + 2-opt", AQUA)]
    for k, (algo, label, c) in enumerate(series):
        vals = [sum(by[algo][n]) / len(by[algo][n]) for n in ns]
        ax.bar([n + (k - 1) * width for n in ns], vals, width=width - 0.03, color=c, label=label)
    ax.set_xticks(ns)
    ax.set_ylim(0, ax.get_ylim()[1] * 1.18)
    ax.set_xlabel("number of cities n")
    ax.set_ylabel("mean tour length (5 instances)")
    ax.set_title("TSP: route length, exact vs heuristic", loc="left", fontsize=12)
    ax.legend(ncol=3, loc="upper left")
    _finish(fig, out, False)


def chart_tsp_gap(tsp_csv, out):
    rows = _read(tsp_csv)
    by = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if r["algorithm"] in ("nearest_neighbor", "two_opt", "mst_2approx"):
            by[r["algorithm"]][int(r["n"])].append(float(r["gap_percent"]))
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for algo, label, c, m in [("nearest_neighbor", "Nearest Neighbour", ORANGE, "s"),
                              ("two_opt", "NN + 2-opt", AQUA, "^"),
                              ("mst_2approx", "MST 2-approximation", BLUE, "o")]:
        ns = sorted(by[algo])
        means = [sum(by[algo][n]) / len(by[algo][n]) for n in ns]
        ax.plot(ns, means, marker=m, ms=7, lw=2, color=c, label=f"{label} (mean)")
        for n in ns:  # individual instances as small dots
            ax.scatter([n] * len(by[algo][n]), by[algo][n], s=14, color=c, alpha=0.35, lw=0)
    ax.set_xlabel("number of cities n")
    ax.set_ylabel("gap above optimum (%)")
    ax.set_title("TSP: heuristic error relative to the exact optimum", loc="left", fontsize=12)
    ax.legend()
    _finish(fig, out, False)


def chart_mst_time(mst_csv, out):
    rows = _read(mst_csv)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    for ax, kind in zip(axes, ["sparse", "dense"]):
        for algo, label, c, m in [("kruskal", "Kruskal", BLUE, "o"), ("prim", "Prim", ORANGE, "s")]:
            pts = sorted((int(r["n"]), float(r["median_time_s"])) for r in rows
                         if r["algorithm"] == algo and r["graph_type"] == kind)
            ax.plot([p[0] for p in pts], [p[1] * 1000 for p in pts], marker=m, ms=7, lw=2,
                    color=c, label=label)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(f"{kind} graphs", fontsize=11)
        ax.set_xlabel("number of vertices V (log)")
    axes[0].set_ylabel("median execution time (ms, log)")
    axes[0].legend()
    fig.suptitle("MST: Kruskal vs Prim execution time", x=0.08, ha="left", fontsize=12)
    _finish(fig, out, False)


def chart_sparse_dense(mst_csv, out):
    rows = _read(mst_csv)
    ns = sorted({int(r["n"]) for r in rows})
    fig, ax = plt.subplots(figsize=(8, 4.2))
    groups = [("kruskal", "sparse", "Kruskal, sparse", BLUE, None),
              ("prim", "sparse", "Prim, sparse", ORANGE, None),
              ("kruskal", "dense", "Kruskal, dense", BLUE, "//"),
              ("prim", "dense", "Prim, dense", ORANGE, "//")]
    width = 0.2
    for k, (algo, kind, label, c, hatch) in enumerate(groups):
        vals = []
        for n in ns:
            v = [float(r["median_time_s"]) for r in rows
                 if int(r["n"]) == n and r["algorithm"] == algo and r["graph_type"] == kind]
            vals.append(v[0] * 1000)
        ax.bar([i + (k - 1.5) * width for i in range(len(ns))], vals, width=width - 0.02,
               color=c if hatch is None else "white", edgecolor=c, hatch=hatch, lw=1.5, label=label)
    ax.set_yscale("log")
    ax.set_xticks(range(len(ns)))
    ax.set_xticklabels([str(n) for n in ns])
    ax.set_xlabel("number of vertices V")
    ax.set_ylabel("median time (ms, log)")
    ax.set_title("MST: sparse (E ≈ 2V) vs dense (complete, E = V(V−1)/2) graphs", loc="left",
                 fontsize=12)
    ax.legend(ncol=2, loc="upper left")
    _finish(fig, out, False)


def chart_nn_scaling(nn_csv, out):
    rows = _read(nn_csv)
    pts = sorted((int(r["n"]), float(r["median_time_s"])) for r in rows)
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.plot([p[0] for p in pts], [p[1] * 1000 for p in pts], marker="s", ms=7, lw=2,
            color=ORANGE, label="measured")
    # reference c*n^2 curve fitted to the largest point (shape comparison only)
    n_max, t_max = pts[-1]
    c = t_max / n_max ** 2
    ax.plot([p[0] for p in pts], [c * p[0] ** 2 * 1000 for p in pts], "--", color=MUTED, lw=1.5,
            label="c·n² reference (fitted at largest n)")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("number of cities n (log)")
    ax.set_ylabel("median time (ms, log)")
    ax.set_title("Nearest Neighbour scales quadratically", loc="left", fontsize=12)
    ax.legend()
    _finish(fig, out, False)


def plot_delivery_routes(names, coords, routes, path=None, show=False, unit="km"):
    """Named version of plot_tsp_routes for the courier scenario."""
    fig, axes = plt.subplots(1, len(routes), figsize=(5.4 * len(routes), 5.0), squeeze=False)
    colors = [BLUE, ORANGE, AQUA, "#6a4ce2"]
    for ax, (label, tour, length, extra), c in zip(axes[0], routes, colors):
        closed = list(tour) + [tour[0]]
        ax.plot([coords[i][0] for i in closed], [coords[i][1] for i in closed], "-", color=c, lw=2.2, zorder=2)
        for k in range(len(closed) - 1):   # small direction arrows
            (x1, y1), (x2, y2) = coords[closed[k]], coords[closed[k + 1]]
            ax.annotate("", xy=(x1 + 0.55 * (x2 - x1), y1 + 0.55 * (y2 - y1)),
                        xytext=(x1 + 0.45 * (x2 - x1), y1 + 0.45 * (y2 - y1)),
                        arrowprops=dict(arrowstyle="-|>", color=c, lw=1.5), zorder=3)
        ax.scatter([p[0] for p in coords[1:]], [p[1] for p in coords[1:]], s=60, color="white",
                   edgecolor=TEXT, lw=1.2, zorder=4)
        ax.scatter([coords[0][0]], [coords[0][1]], s=150, marker="s", color=TEXT, zorder=5)
        for i, (x, y) in enumerate(coords):
            ax.annotate(names[i], (x, y), xytext=(6, 5), textcoords="offset points", fontsize=8,
                        color=TEXT, fontweight="bold" if i == 0 else "normal")
        ax.set_title(f"{label}\n{length:.2f} {unit}{extra}", fontsize=11)
        ax.set_aspect("equal", adjustable="datalim")
        ax.set_xlabel(unit)
        ax.margins(0.12)
    _finish(fig, path, show)
