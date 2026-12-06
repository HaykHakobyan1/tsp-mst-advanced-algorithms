"""
main.py — Interactive demonstration for the oral defense.

    python main.py            interactive menu
    python main.py --demo     run every option once, deterministically, then exit
    python main.py --no-plot  text output only (no figure windows)

Figures open in a window when a display is available; they are always also
saved to demo_output/ so they can be shown even on a headless machine.
"""
from __future__ import annotations

import argparse
import os
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "src"))

from graph_utils import distance_matrix, generate_cities  # noqa: E402
from mst import DisconnectedGraphError, kruskal_mst, prim_mst  # noqa: E402
from tsp import brute_force_tsp, nearest_neighbor_tsp, percent_gap, two_opt  # noqa: E402
import visualize as viz  # noqa: E402

OUT = os.path.join(ROOT, "demo_output")
SHOW = not viz.HEADLESS
PLOT = True

# Deterministic demo inputs -------------------------------------------------
DEMO_SEED = 5   # chosen so that NN is visibly suboptimal (21.6 % gap)
DEMO_CITIES = 8

# MST demo graph: CLRS Fig. 23.1 (vertices a..i -> 0..8), known MST weight 37,
# with fixed coordinates for drawing.
MST_N = 9
MST_EDGES = [(0, 1, 4), (0, 7, 8), (1, 2, 8), (1, 7, 11), (2, 3, 7), (2, 5, 4), (2, 8, 2),
             (3, 4, 9), (3, 5, 14), (4, 5, 10), (5, 6, 2), (6, 7, 1), (6, 8, 6), (7, 8, 7)]
MST_COORDS = [(0, 1), (1, 2), (2, 2), (3, 2), (4, 1), (3, 0), (2, 0), (1, 0), (1.7, 1)]
MST_NAMES = "abcdefghi"


def timeit(fn, *args):
    t0 = time.perf_counter()
    r = fn(*args)
    return r, time.perf_counter() - t0


def fmt_time(s):
    return f"{s * 1000:.3f} ms" if s >= 1e-3 else f"{s * 1e6:.1f} µs"


def ask_int(prompt, default, lo, hi):
    raw = input(f"{prompt} [{default}]: ").strip()
    if not raw:
        return default
    try:
        v = int(raw)
        if lo <= v <= hi:
            return v
    except ValueError:
        pass
    print(f"  -> invalid, using {default}")
    return default


def tsp_input(interactive):
    if interactive:
        n = ask_int("  number of cities (3-11)", DEMO_CITIES, 3, 11)
        seed = ask_int("  random seed", DEMO_SEED, 0, 10**9)
    else:
        n, seed = DEMO_CITIES, DEMO_SEED
    cities = generate_cities(n, seed=seed)
    print(f"\n  Input: {n} cities (seed {seed})")
    for i, (x, y) in enumerate(cities):
        print(f"    city {i}: ({x:6.2f}, {y:6.2f})")
    return cities, distance_matrix(cities)


def show_tour(label, r, t):
    print(f"  {label:<22} tour {' -> '.join(map(str, r.closed_tour()))}")
    print(f"  {'':<22} length {r.length:.4f}   time {fmt_time(t)}")


# Menu actions ---------------------------------------------------------------
def run_brute(interactive):
    cities, d = tsp_input(interactive)
    r, t = timeit(brute_force_tsp, d)
    print(f"\n  Brute force evaluated {r.tours_evaluated:,} tours = ({len(d)}-1)!")
    show_tour("Brute force (optimal)", r, t)
    if PLOT:
        viz.plot_tsp_routes(cities, [("Brute force (optimal)", r.tour, r.length)],
                            path=os.path.join(OUT, "tsp_brute_force.png"), show=SHOW)


def run_nn(interactive):
    cities, d = tsp_input(interactive)
    r, t = timeit(nearest_neighbor_tsp, d)
    show_tour("Nearest Neighbour", r, t)
    if PLOT:
        viz.plot_tsp_routes(cities, [("Nearest Neighbour", r.tour, r.length)],
                            path=os.path.join(OUT, "tsp_nearest_neighbor.png"), show=SHOW)


def run_tsp_compare(interactive):
    cities, d = tsp_input(interactive)
    bf, t_bf = timeit(brute_force_tsp, d)
    nn, t_nn = timeit(nearest_neighbor_tsp, d)
    op, t_op = timeit(two_opt, d, nn.tour)
    print()
    show_tour("Brute force (optimal)", bf, t_bf)
    show_tour("Nearest Neighbour", nn, t_nn)
    show_tour("NN + 2-opt", op, t_nn + t_op)
    print(f"\n  NN gap above optimum:       {percent_gap(nn.length, bf.length):6.2f} %")
    print(f"  NN+2-opt gap above optimum: {percent_gap(op.length, bf.length):6.2f} %")
    if t_nn > 0:
        print(f"  Brute force / NN time ratio: {t_bf / t_nn:,.0f}x")
    if PLOT:
        viz.plot_tsp_routes(cities, [("Brute force (optimal)", bf.tour, bf.length),
                                     ("Nearest Neighbour", nn.tour, nn.length),
                                     ("NN + 2-opt", op.tour, op.length)],
                            title="Same cities, three algorithms",
                            path=os.path.join(OUT, "tsp_compare.png"), show=SHOW)


def print_mst_input():
    print(f"\n  Input graph: CLRS Fig. 23.1, V = {MST_N}, E = {len(MST_EDGES)}")
    print("   ", ", ".join(f"{MST_NAMES[u]}-{MST_NAMES[v]}:{w}" for u, v, w in MST_EDGES))


def show_mst(label, r, t):
    print(f"  {label}: {len(r.edges)} edges, total weight {r.weight:g}, time {fmt_time(t)}")
    print("    edges in selection order:",
          ", ".join(f"{MST_NAMES[u]}-{MST_NAMES[v]}({w:g})" for u, v, w in r.edges))


def run_mst(algo, label, fname):
    print_mst_input()
    r, t = timeit(algo, MST_N, MST_EDGES)
    show_mst(label, r, t)
    if PLOT:
        viz.plot_mst(MST_COORDS, MST_EDGES, r.edges,
                     title=f"{label}: MST weight {r.weight:g} (green = tree, grey = not in MST)",
                     path=os.path.join(OUT, fname), show=SHOW, labels=MST_NAMES)


def run_mst_compare(interactive):
    print_mst_input()
    k, t_k = timeit(kruskal_mst, MST_N, MST_EDGES)
    p, t_p = timeit(prim_mst, MST_N, MST_EDGES)
    show_mst("Kruskal", k, t_k)
    show_mst("Prim   ", p, t_p)
    print(f"  Equal minimum weight: {k.weight == p.weight}")
    # also a larger random graph, both algorithms on the same input
    from graph_utils import generate_connected_graph
    n = ask_int("\n  larger random graph: vertices", 500, 2, 3000) if interactive else 500
    edges = generate_connected_graph(n, 0.2, seed=DEMO_SEED)
    k2, t_k2 = timeit(kruskal_mst, n, edges)
    p2, t_p2 = timeit(prim_mst, n, edges)
    print(f"  Random graph V={n}, E={len(edges)}:")
    print(f"    Kruskal weight {k2.weight:g}  time {fmt_time(t_k2)}")
    print(f"    Prim    weight {p2.weight:g}  time {fmt_time(t_p2)}")
    print(f"    Equal minimum weight: {k2.weight == p2.weight}")
    # disconnected input is rejected cleanly
    try:
        kruskal_mst(4, [(0, 1, 1), (2, 3, 1)])
    except DisconnectedGraphError as e:
        print(f"  Disconnected input check -> {e}")


def run_scenario(interactive):
    """Real-life case study: courier route (TSP) and fibre network (MST)."""
    from scenario import STOP_MINUTES, VAN_SPEED_KMH, route_minutes, run_all
    r = run_all()
    t, m = r["tsp"], r["mst"]
    names = t["names"]
    print("\n  A. COURIER DELIVERY (TSP): depot + 9 customers, distances in km")
    print(f"     constraints: visit every customer exactly once, return to the depot")
    for label, res, sec in t["rows"]:
        route = " -> ".join(names[i] for i in res.closed_tour())
        print(f"  {label:<22} {res.length:6.2f} km  ({route_minutes(res.length, 9):5.1f} min)  "
              f"time {fmt_time(sec)}")
        print(f"  {'':<22} {route}")
    print(f"  Visiting customers in list order would take {t['naive_length']:.2f} km "
          f"(+{t['gap']['naive']:.1f} %).")
    print(f"  (route minutes assume {VAN_SPEED_KMH} km/h and {STOP_MINUTES} min per stop)")
    k, tk = m["kruskal"]
    p, tp = m["prim"]
    bn = m["names"]
    print(f"\n  B. FIBRE NETWORK (MST): {len(bn)} buildings, {len(m['edges'])} candidate trenches (metres)")
    print(f"  Kruskal: {k.weight:g} m in {len(k.edges)} trenches, time {fmt_time(tk)}")
    print(f"  Prim:    {p.weight:g} m in {len(p.edges)} trenches, time {fmt_time(tp)}")
    print("  Trenches to dig:", ", ".join(f"{bn[u].split()[0]}-{bn[v].split()[0]}({w:g} m)"
                                          for u, v, w in k.edges))
    print(f"  A direct cable from the exchange to every building would need {m['star']:g} m "
          f"-> MST saves {100 * (1 - k.weight / m['star']):.0f} %.")
    if PLOT:
        viz.plot_delivery_routes(names, t["coords"], [
            (lab, res.tour, res.length, f" · {route_minutes(res.length, 9):.0f} min")
            for lab, res, _ in t["rows"][:3]],
            path=os.path.join(OUT, "scenario_delivery.png"), show=SHOW)
        viz.plot_mst(m["coords"], m["edges"], k.edges, labels=[b.split()[0] for b in bn],
                     title=f"Fibre network: MST = {k.weight:g} m of trench (green); grey = unused candidate",
                     path=os.path.join(OUT, "scenario_fibre.png"), show=SHOW)


MENU = [
    ("Run TSP brute force", run_brute),
    ("Run TSP Nearest Neighbour", run_nn),
    ("Compare TSP algorithms", run_tsp_compare),
    ("Run Kruskal", lambda i: run_mst(kruskal_mst, "Kruskal", "mst_kruskal.png")),
    ("Run Prim", lambda i: run_mst(prim_mst, "Prim", "mst_prim.png")),
    ("Compare MST algorithms", run_mst_compare),
    ("Real-life case: delivery route + fibre network", run_scenario),
]


def main():
    global PLOT
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--demo", action="store_true", help="run all options once and exit")
    ap.add_argument("--no-plot", action="store_true", help="disable figures")
    args = ap.parse_args()
    PLOT = not args.no_plot
    os.makedirs(OUT, exist_ok=True)

    if args.demo:
        for k, (label, fn) in enumerate(MENU, 1):
            print(f"\n=== {k}. {label} ===")
            fn(False)
        print(f"\nDemo finished. Figures saved in {OUT}")
        return

    while True:
        print("\n" + "=" * 52)
        print("  Advanced Algorithms M1 — TSP & MST demonstration")
        print("=" * 52)
        for k, (label, _) in enumerate(MENU, 1):
            print(f"  {k}. {label}")
        print("  8. Exit")
        choice = input("Choose an option: ").strip()
        if choice == "8":
            print("Goodbye.")
            break
        if choice.isdigit() and 1 <= int(choice) <= len(MENU):
            MENU[int(choice) - 1][1](True)
        else:
            print("  Please enter a number from 1 to 8.")


if __name__ == "__main__":
    main()
