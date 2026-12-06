# Three-minute speaking script

About 450 words, roughly 30 seconds per slide. The same text is in each slide's speaker notes in the PowerPoint file. Numbers come from `results/*.csv`.

---

### Slide 1 — Title, objectives, definitions (≈25 s)
Good afternoon. My project compares two graph problems that look alike but behave completely differently, and applies them to two real cases: a courier delivery route and a fibre-optic network. The **Travelling Salesman Problem** asks for the shortest round trip through all cities, visiting each one exactly once. It is NP-hard. The **Minimum Spanning Tree** asks for the cheapest set of edges connecting all vertices, and it is solved exactly in polynomial time. I implemented four algorithms from scratch in Python, tested them and measured them.

### Slide 2 — Brute force and factorial complexity (≈35 s)
Brute force fixes the start city and tries every ordering of the other n − 1 cities. That is **(n − 1)! tours**, and summing each tour costs O(n), so the total is O(n!). The measurements follow this exactly. On the log scale the curve bends upward, and going from nine to ten cities multiplied the time by **10.0**. TSP is NP-hard because the Hamiltonian-cycle problem reduces to it, so no polynomial exact algorithm is known.

### Slide 3 — Heuristic and comparison (≈35 s)
Nearest Neighbour always moves to the closest unvisited city. It is greedy and runs in **O(n²)**. On the same 35 random instances its tours were on average **8.7 % longer** than optimal, and **23 %** longer in the worst case. Here you see why: early choices force long edges at the end. 2-opt removes the crossings and brought the mean gap down to **0.28 %**. At ten cities, Nearest Neighbour is about **2,600 times faster** than brute force.

### Slide 4 — Kruskal and Prim (≈35 s)
For the MST, the greedy approach is safe because of the **cut property**: the lightest edge crossing any cut always belongs to some MST. **Kruskal** sorts the edges and adds an edge only when its endpoints are in different components. It checks this with **Union-Find**, using path compression and union by rank, so each operation takes almost constant time. Total cost: O(E log E). **Prim** grows one tree and takes the cheapest outgoing edge from a binary heap: O(E log V). On the textbook graph, both give weight 37.

### Slide 5 — Results and AI applications (≈30 s)
Both algorithms gave **identical weights on all 12 benchmark graphs**, up to 1,000 vertices and about half a million edges. Both are O(E log V), so the constant factors decide. In Python, Kruskal's sort runs in C, while Prim does many heap operations in a Python loop, so Kruskal was **3.2 times faster** on dense graphs. In practice, TSP heuristics drive delivery and robot routing, and research uses reinforcement learning to build tours. MSTs design cheap networks and produce single-linkage clusters. My project does not train an AI model; it implements the building blocks.

### Slide 6 — Live demo and conclusion (≈20 s + demo)
*(Run `python main.py`, then option 7.)*
Option 7 solves the real case. For the courier, brute force checks all 362,880 routes and finds the optimum: **17.6 km**. Nearest Neighbour drives **26 % further**, and 2-opt brings it within 2 %. For the fibre network, Kruskal and Prim both choose the same 11 trenches, **2,412 m** in total, **62 % less** than a separate cable to each building. To conclude: brute force hits a factorial wall, heuristics give good tours quickly but without guarantees, and the MST stays easy because the greedy method is provably optimal. Thank you.

---

## Demo checklist (do this before the defense)
1. `pip install -r requirements.txt` on the presentation laptop.
2. `python main.py --demo`: confirms everything runs and saves figures to `demo_output/` (a backup if windows fail to open).
3. During the talk: `python main.py`, then **7** (real-life case: two figures open; close each), then **8** to exit. If time allows, or the professor asks, also show **3** (compare TSP; press Enter twice) and **6** (compare MST; press Enter).
4. Backup: `python -m pytest -q` shows that all 67 tests pass in about a second.
