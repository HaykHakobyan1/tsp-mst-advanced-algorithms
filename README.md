# TSP (Factorial Complexity) and Minimum Spanning Trees

**Advanced Algorithms — M1** · French University in Armenia (UFAR), Faculty of Computer Science and Applied Mathematics  
**Teacher:** Mamikon Mirzoyan · **Student:** Hayk Hakobyan

This project implements and compares exact and heuristic algorithms for the **Travelling Salesman Problem (TSP)** and the **Minimum Spanning Tree (MST)** problem in Python. It also analyses their complexity, measures real performance, and discusses applications in AI-based routing and network optimisation.

Every algorithm is written by hand. Standard-library modules are used only as building blocks (`itertools.permutations` to generate orderings, `heapq` as the priority queue). NetworkX appears **only in the tests**, as an independent reference.

## Real-life case study

| | Problem A — Courier delivery (TSP) | Problem B — Fibre network (MST) |
|---|---|---|
| Nodes | depot + 9 customers | 12 buildings |
| Edges | all 45 pairs (complete graph) | 21 candidate trenches along streets |
| Weights | distance (km) | trench length (m) |
| Constraints | visit each customer once, return to depot | connect every building, no loops, only candidate trenches |
| Result | optimal route **17.64 km** (brute force); Nearest Neighbour +26 %, NN + 2-opt +1.9 % | **2,412 m** (Kruskal = Prim), 62 % less than a star layout |

The locations are an illustrative case designed for this project, not real map data. Run it with `python main.py` → option **7**.

![Courier route: optimal vs heuristics](demo_output/scenario_delivery.png)

<p><img src="demo_output/scenario_fibre.png" width="55%" alt="Fibre network MST"></p>

---

## Algorithms

| Problem | Algorithm | Type | Time complexity | Code |
|---|---|---|---|---|
| TSP | Brute force (fixed start, all (n−1)! tours) | exact | O(n!) | [`src/tsp.py`](src/tsp.py) |
| TSP | Nearest Neighbour | greedy heuristic | O(n²) | [`src/tsp.py`](src/tsp.py) |
| TSP | 2-opt local search *(extra)* | local search | O(n²) per pass | [`src/tsp.py`](src/tsp.py) |
| TSP | MST double-tree *(extra)* | 2-approximation | O(n² log n) | [`src/tsp.py`](src/tsp.py) |
| MST | Kruskal + Union-Find (path compression, union by rank) | exact, greedy | O(E log E) | [`src/mst.py`](src/mst.py) |
| MST | Prim with a binary heap (`heapq`) | exact, greedy | O(E log V) | [`src/mst.py`](src/mst.py) |

**Why the TSP is hard:** a tour must be a single cycle through every city (a Hamiltonian cycle). The Hamiltonian-cycle problem reduces to the TSP, so the TSP is NP-hard, and brute force must examine (n−1)! tours.  
**Why the MST is easy:** the *cut property* (the lightest edge crossing any cut belongs to some MST) makes the greedy choice provably safe. Both Kruskal and Prim are therefore exact and run in polynomial time.

---

## Quick start

Requires **Python 3.9+**.

```bash
git clone https://github.com/<your-username>/<repo-name>.git
cd <repo-name>
pip install -r requirements.txt
```

| Command | What it does |
|---|---|
| `python main.py` | Interactive menu (see below) |
| `python main.py --demo` | Runs every option once with fixed inputs, then exits |
| `python main.py --no-plot` | Text output only, no figure windows |
| `python -m pytest -q` | Runs the 67 unit tests |
| `python src/benchmark.py` | Re-runs all experiments → `results/*.csv` and `figures/*.png` (~1 min) |
| `python src/benchmark.py --charts-only` | Redraws the charts from the existing CSV files |
| `python report/build_report.py` | Rebuilds the PDF report from the CSV files |
| `python report/build_report_docx.py` | Builds the editable Word version of the report |

> On macOS/Linux you may need `python3` instead of `python`; on Windows, `py`.

### Interactive menu

```
1. Run TSP brute force
2. Run TSP Nearest Neighbour
3. Compare TSP algorithms      <- brute force vs NN vs NN+2-opt on the same cities
4. Run Kruskal
5. Run Prim
6. Compare MST algorithms      <- same graph, same weight; also a 500-vertex random graph
7. Real-life case: delivery route + fibre network
8. Exit
```

Each option prints the input, the route or tree, its total length or weight, and the measured execution time, and draws a figure. Figures are also saved in `demo_output/`.

---

## Results

Measured with `time.perf_counter()` as the median of 5 repetitions (3 for brute force at n = 10), on fixed-seed inputs. Machine: Intel Xeon @ 2.30 GHz, CPython 3.13 (full details in [`results/environment.txt`](results/environment.txt)). Absolute times depend on the machine; growth rates and comparisons should reproduce.

### TSP

| | Result |
|---|---|
| Brute-force time, n = 10 (9! = 362,880 tours) | **≈ 140 ms** |
| Growth from n = 9 → 10 | **×10.0** (theory: ×10) |
| Nearest Neighbour, mean gap above optimum (35 instances) | **8.72 %** (worst 23.0 %) |
| After 2-opt | **0.28 %** |
| NN speed-up over brute force at n = 10 | **≈ 2,600×** |

<p>
<img src="figures/1_tsp_time.png" width="49%" alt="TSP execution time">
<img src="figures/3_tsp_gap.png" width="49%" alt="Heuristic error">
</p>

### MST

Kruskal and Prim returned **identical MST weights on all 12 test graphs** (V = 10 … 1,000; sparse graphs with E ≈ 2V, and dense complete graphs).

| V = 1,000 | Edges | Kruskal | Prim |
|---|---|---|---|
| sparse | 2,000 | 1.5 ms | 2.0 ms |
| dense (complete) | 499,500 | 243 ms | 772 ms |

Both algorithms are O(E log V), so the constant factors decide which is faster. In CPython, Kruskal's cost is dominated by the built-in `sorted()`, which runs in C, while lazy Prim performs up to 2E heap operations driven by a Python loop. The common advice to prefer Prim on dense graphs applies to the O(V²) array version of Prim, or to compiled implementations.

<p>
<img src="figures/4_mst_time.png" width="60%" alt="MST execution time">
</p>

All raw measurements: [`results/`](results/) · all charts: [`figures/`](figures/)

---

## Testing

`python -m pytest -q` runs **67 tests**. They check:

- **TSP brute force:** returns known optima (unit square = 4; a hand-checked 4-city instance = 80), matches an independent **Held–Karp** dynamic-programming solver for n = 4…8, and evaluates exactly (n−1)! tours.
- **TSP tours:** every tour visits every city once and returns to the start; heuristics never beat the optimum; the MST approximation stays within 2 × the optimum.
- **MSTs:** every result has exactly V − 1 edges, contains no cycle, connects all vertices and uses only edges of the input graph. Kruskal and Prim agree with each other and with **NetworkX**, including the textbook CLRS example (weight 37).
- **Case study:** valid courier routes that never beat the optimum; the fibre MST has 11 edges, no cycle, and Kruskal = Prim.
- **Error handling:** disconnected graphs and invalid inputs raise clear errors.

---

## Project structure

```
├── main.py                 interactive demonstration
├── requirements.txt
├── src/
│   ├── graph_utils.py      cities, distance matrix, random connected graphs, helpers
│   ├── scenario.py         real-life case: courier route (TSP) + fibre network (MST)
│   ├── tsp.py              brute force, nearest neighbour, 2-opt, MST 2-approximation
│   ├── mst.py              Union-Find, Kruskal, Prim
│   ├── benchmark.py        automated, reproducible experiments
│   └── visualize.py        route/tree drawings and benchmark charts
├── tests/                  pytest suite
├── results/                measured CSV data and machine specifications
├── figures/                charts generated from the CSV files
├── demo_output/            figures saved by main.py
├── report/                 PDF report and its generator
├── presentation/           defense slides (PowerPoint)
└── docs/                   speaking script and Q&A guide
```

---

## Applications (summary)

- **TSP-type problems:** delivery and vehicle routing, warehouse robots and drones, circuit-board drilling. At scale these are solved with heuristics and metaheuristics (2-opt, simulated annealing, genetic algorithms, ant colonies), and in research with learned policies (pointer networks, attention models trained with reinforcement learning).
- **MST-type problems:** the cheapest layout for cable, fibre or power grids; single-linkage clustering (remove the k−1 heaviest MST edges to get k clusters); lower bounds and approximations for the TSP.

This project implements the classical algorithms that such systems build on. **It does not train an AI model.**

---

## References

1. Cormen, Leiserson, Rivest, Stein. *Introduction to Algorithms*, 4th ed., MIT Press, 2022.
2. Kruskal, J. B. On the shortest spanning subtree of a graph and the traveling salesman problem. *Proc. AMS*, 1956.
3. Prim, R. C. Shortest connection networks and some generalizations. *Bell System Technical Journal*, 1957.
4. Karp, R. M. Reducibility among combinatorial problems, 1972.
5. Held, M., Karp, R. M. A dynamic programming approach to sequencing problems. *J. SIAM*, 1962.
6. Tarjan, R. E. Efficiency of a good but not linear set union algorithm. *J. ACM*, 1975.

The full reference list is in the PDF report.
