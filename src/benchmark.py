"""
benchmark.py — Automated, reproducible experiments.

Usage:  python src/benchmark.py            (full run, a few minutes)
        python src/benchmark.py --quick    (smaller run for a smoke test)

Methodology
-----------
* Every input is generated from a fixed seed, so all runs use identical data.
* Each algorithm is timed with time.perf_counter() over R repetitions on the
  same input; the MEDIAN is reported (robust to OS scheduling noise).
  The garbage collector is disabled during each timed call.
* Input generation is NOT timed. For Prim, building the adjacency list
  is part of the algorithm and IS timed; for Kruskal, sorting IS timed.
* Brute force is the exact reference: heuristic gaps are measured against it.
Outputs go to results/*.csv, results/environment.txt and figures/*.png.
"""
from __future__ import annotations

import argparse
import csv
import gc
import os
import platform
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from graph_utils import distance_matrix, generate_cities, generate_connected_graph  # noqa: E402
from mst import kruskal_mst, prim_mst  # noqa: E402
from tsp import brute_force_tsp, mst_approx_tsp, nearest_neighbor_tsp, percent_gap, two_opt  # noqa: E402
import visualize as viz  # noqa: E402

RESULTS = os.path.join(ROOT, "results")
FIGURES = os.path.join(ROOT, "figures")


def timed(fn, *args, reps=5):
    """Run fn(*args) `reps` times; return (last_result, median_seconds, all_times)."""
    times, result = [], None
    for _ in range(reps):
        gc.collect()
        gc.disable()
        t0 = time.perf_counter()
        result = fn(*args)
        t1 = time.perf_counter()
        gc.enable()
        times.append(t1 - t0)
    return result, statistics.median(times), times


def write_csv(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def environment_info():
    cpu = platform.processor() or "unknown"
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if line.startswith("model name"):
                    cpu = line.split(":", 1)[1].strip()
                    break
    except OSError:
        pass
    mem = ""
    try:
        with open("/proc/meminfo") as f:
            kb = int(f.readline().split()[1])
            mem = f"{kb / 1024 / 1024:.1f} GiB"
    except OSError:
        pass
    import matplotlib, networkx, numpy  # noqa: E401
    return {
        "date": time.strftime("%Y-%m-%d %H:%M:%S"),
        "python": sys.version.split()[0],
        "implementation": platform.python_implementation(),
        "os": f"{platform.system()} {platform.release()}",
        "cpu": cpu,
        "logical_cpus": os.cpu_count(),
        "memory": mem,
        "numpy": numpy.__version__, "matplotlib": matplotlib.__version__,
        "networkx": networkx.__version__,
    }


# --------------------------------------------------------------------------
def bench_tsp(sizes, instances, reps):
    rows = []
    for n in sizes:
        for inst in range(instances):
            seed = 1000 * n + inst
            d = distance_matrix(generate_cities(n, seed=seed))
            # fewer reps for the slowest brute-force size to keep runtime sane
            r_bf = reps if n < 10 else max(3, reps // 2)
            bf, t_bf, _ = timed(brute_force_tsp, d, reps=r_bf)
            nn, t_nn, _ = timed(nearest_neighbor_tsp, d, reps=reps)
            op, t_op, _ = timed(two_opt, d, nn.tour, reps=reps)
            ma, t_ma, _ = timed(mst_approx_tsp, d, reps=reps)
            for algo, res, t, r in [("brute_force", bf, t_bf, r_bf),
                                    ("nearest_neighbor", nn, t_nn, reps),
                                    ("two_opt", op, t_op + t_nn, reps),
                                    ("mst_2approx", ma, t_ma, reps)]:
                rows.append({
                    "n": n, "instance": inst, "seed": seed, "algorithm": algo,
                    "repetitions": r, "median_time_s": f"{t:.9f}",
                    "length": f"{res.length:.4f}",
                    "optimal_length": f"{bf.length:.4f}",
                    "gap_percent": f"{percent_gap(res.length, bf.length):.4f}",
                    "tours_evaluated": res.tours_evaluated,
                    "tour": "-".join(map(str, res.tour)),
                })
            print(f"  TSP n={n:2d} inst={inst}  BF {t_bf*1000:10.3f} ms  "
                  f"NN {t_nn*1e6:8.1f} us  gap NN {percent_gap(nn.length, bf.length):6.2f}%")
    return rows


def bench_nn_scaling(sizes, reps):
    rows = []
    for n in sizes:
        d = distance_matrix(generate_cities(n, seed=7 + n))
        res, t, _ = timed(nearest_neighbor_tsp, d, reps=reps)
        rows.append({"n": n, "repetitions": reps, "median_time_s": f"{t:.9f}",
                     "length": f"{res.length:.4f}"})
        print(f"  NN scaling n={n:5d}  {t*1000:9.3f} ms")
    return rows


def bench_mst(sizes, reps, sparse_avg_degree=4.0):
    rows = []
    for n in sizes:
        max_e = n * (n - 1) // 2
        for kind, density in [("sparse", min(1.0, sparse_avg_degree * n / 2 / max_e)),
                              ("dense", 1.0)]:
            edges = generate_connected_graph(n, density, seed=n * 10 + (kind == "dense"))
            k, t_k, _ = timed(kruskal_mst, n, edges, reps=reps)
            p, t_p, _ = timed(prim_mst, n, edges, reps=reps)
            assert abs(k.weight - p.weight) < 1e-9, "Kruskal and Prim disagree!"
            for algo, res, t in [("kruskal", k, t_k), ("prim", p, t_p)]:
                rows.append({
                    "n": n, "graph_type": kind, "edges": len(edges),
                    "density": f"{len(edges) / max_e:.4f}", "algorithm": algo,
                    "repetitions": reps, "median_time_s": f"{t:.9f}",
                    "mst_weight": f"{res.weight:.0f}", "mst_edges": len(res.edges),
                })
            print(f"  MST n={n:5d} {kind:6s} E={len(edges):7d}  Kruskal {t_k*1000:9.3f} ms  "
                  f"Prim {t_p*1000:9.3f} ms  weight {k.weight:.0f}")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--charts-only", action="store_true",
                    help="redraw figures from existing CSV files without re-measuring")
    args = ap.parse_args()
    if args.charts_only:
        draw_charts()
        return

    if args.quick:
        tsp_sizes, inst, reps = [4, 5, 6, 7, 8], 2, 3
        nn_sizes, mst_sizes = [10, 50, 100, 200], [10, 50, 100]
    else:
        tsp_sizes, inst, reps = [4, 5, 6, 7, 8, 9, 10], 5, 5
        nn_sizes = [10, 25, 50, 100, 250, 500, 1000, 2000]
        mst_sizes = [10, 50, 100, 250, 500, 1000]

    env = environment_info()
    os.makedirs(RESULTS, exist_ok=True)
    with open(os.path.join(RESULTS, "environment.txt"), "w") as f:
        for k, v in env.items():
            f.write(f"{k}: {v}\n")
    print("Environment:", env)

    print("\n[1/3] TSP brute force vs Nearest Neighbour vs 2-opt")
    tsp_rows = bench_tsp(tsp_sizes, inst, reps)
    write_csv(os.path.join(RESULTS, "tsp_results.csv"), tsp_rows)

    print("\n[2/3] Nearest Neighbour scaling")
    nn_rows = bench_nn_scaling(nn_sizes, reps)
    write_csv(os.path.join(RESULTS, "nn_scaling.csv"), nn_rows)

    print("\n[3/3] MST Kruskal vs Prim")
    mst_rows = bench_mst(mst_sizes, reps)
    write_csv(os.path.join(RESULTS, "mst_results.csv"), mst_rows)

    draw_charts()


def draw_charts():
    print("\nDrawing charts from the CSV files ...")
    viz.chart_tsp_time(os.path.join(RESULTS, "tsp_results.csv"), os.path.join(FIGURES, "1_tsp_time.png"))
    viz.chart_tsp_distance(os.path.join(RESULTS, "tsp_results.csv"), os.path.join(FIGURES, "2_tsp_distance.png"))
    viz.chart_tsp_gap(os.path.join(RESULTS, "tsp_results.csv"), os.path.join(FIGURES, "3_tsp_gap.png"))
    viz.chart_mst_time(os.path.join(RESULTS, "mst_results.csv"), os.path.join(FIGURES, "4_mst_time.png"))
    viz.chart_sparse_dense(os.path.join(RESULTS, "mst_results.csv"), os.path.join(FIGURES, "5_sparse_vs_dense.png"))
    viz.chart_nn_scaling(os.path.join(RESULTS, "nn_scaling.csv"), os.path.join(FIGURES, "6_nn_scaling.png"))
    print("Done. CSV -> results/, charts -> figures/")


if __name__ == "__main__":
    main()
