# Oral defense: questions and answers guide (7 minutes)

With 7 minutes you will get roughly 4–6 questions, so give the **first one or two sentences** of each answer and stop; use the "if pushed" lines only if asked to go deeper. Every number comes from `results/*.csv` on the benchmark machine (Intel Xeon 2.30 GHz, CPython 3.13).

---

## A. TSP and factorial complexity

**Q1. Why exactly (n − 1)! tours and not n!?**
A tour is a cycle, so rotating it gives the same tour. Fixing the start city removes those n rotations: n!/n = (n − 1)!. *If pushed:* in the symmetric case each tour is also counted in both directions, so only (n − 1)!/2 are distinct. My code does not exploit this, because halving the work does not change the complexity class.

**Q2. Then why do you write O(n!)?**
Each of the (n − 1)! tours costs O(n) to sum, and n · (n − 1)! = n!. So the time is Θ(n!).

**Q3. How fast is factorial growth compared with exponential growth?**
For any fixed c, n! eventually exceeds cⁿ. Stirling's formula gives n! ≈ √(2πn)(n/e)ⁿ, so the base itself grows with n. Each extra city multiplies the work by about n. I measured ×8.0 from 8→9 cities and ×10.0 from 9→10.

**Q4. How long would n = 15 or n = 20 take?**
Extrapolating from my n = 10 measurement: roughly 14 hours for n = 15 and about 3,000 years for n = 20. These are estimates, not measurements. A computer 1000× faster adds only about 3 cities.

**Q5. What does NP-hard mean? Is TSP NP-complete?**
A problem is NP-hard if every problem in NP reduces to it in polynomial time. The *decision* version ("is there a tour of length ≤ K?") is in NP, because a tour can be checked in O(n). It is NP-complete. The *optimisation* version is NP-hard.

**Q6. Prove that TSP is NP-hard.**
Reduce from Hamiltonian Cycle (Karp, 1972). Given a graph G, build a complete graph: weight 1 for edges of G, weight 2 for non-edges. G has a Hamiltonian cycle ⇔ there is a tour of length exactly n. The construction is polynomial.

**Q7. Is there anything better than brute force for an exact solution?**
Held–Karp dynamic programming runs in O(n²·2ⁿ). It is still exponential, but far better than n!. My test suite uses it as an independent check of brute force. Branch-and-cut (the Concorde solver) solves many large instances optimally in practice.

**Q8. Why must every city be visited exactly once, and why return to the start?**
That is the definition of a Hamiltonian cycle: every customer is served once and the vehicle returns to the depot. Under the triangle inequality a repeated visit can always be shortcut, so it would never help anyway.

## B. Exact vs heuristic, greedy

**Q9. Difference between an exact algorithm and a heuristic?**
An exact algorithm guarantees the optimum (brute force). A heuristic gives a feasible, usually good, solution quickly, with no optimality guarantee (Nearest Neighbour). An approximation algorithm is a heuristic *with* a proven bound: my MST double-tree tour is ≤ 2·OPT.

**Q10. Why is Nearest Neighbour O(n²)?**
It makes n − 1 moves. Each move scans up to n cities to find the nearest unvisited one, so n · n = O(n²). My scaling test confirms it: doubling n from 1,000 to 2,000 multiplied the time by 4.3.

**Q11. Why can a faster heuristic give a worse route?**
It commits greedily to the locally best edge and never revisits the decision. Cities skipped early must be reached later with long edges, and the return edge is never considered during the choices. On my 35 instances NN was 8.7 % above optimal on average, 23 % in the worst case, and optimal in 6 cases.

**Q12. Is NN's error bounded?**
Not by a constant. Rosenkrantz, Stearns and Lewis (1977) showed the worst-case ratio grows as Θ(log n) for metric instances.

**Q13. What is 2-opt?**
It removes two edges (a,b) and (c,d), reconnects them as (a,c) and (b,d), and reverses the segment between them, whenever that shortens the tour. It stops at a local optimum with no crossing edges. It reduced my mean gap from 8.7 % to 0.28 %.

**Q14. What is a greedy algorithm, and when is it optimal?**
It builds a solution step by step, taking the locally best choice and never undoing it. It is optimal when the problem has the *greedy-choice property* and *optimal substructure* (for MST: the cut property; formally, a matroid structure). TSP lacks this property, which is why greedy NN can fail.

**Q15. Briefly describe the metaheuristics.**
- Simulated annealing sometimes accepts worse tours, with a probability that falls as the "temperature" drops, so it can escape local optima.
- A genetic algorithm evolves a population of tours with selection, crossover and mutation.
- Ant colony optimisation uses ants that build tours guided by pheromone, which is reinforced on short tours.

None of them gives a guarantee. They are discussed in the report but not implemented.

## C. MST, Union-Find, priority queues

**Q16. Why does an MST have exactly V − 1 edges?**
Start with V isolated vertices, that is, V components. Each edge that creates no cycle merges two components into one. Reaching a single component therefore takes exactly V − 1 edges. One more edge would create a cycle; one fewer would leave the graph disconnected.

**Q17. Why can a spanning tree have no cycle?**
Removing any edge of a cycle keeps the graph connected and lowers the cost, so a minimum connecting set never contains a cycle.

**Q18. Why is the greedy approach correct for MST? (cut property)**
For any cut (S, V∖S), the lightest edge crossing it belongs to some MST. *Exchange argument:* if an MST T does not contain that edge e, adding e to T creates a cycle. The cycle crosses the cut through another edge f with w(f) ≥ w(e). T + e − f is a spanning tree no heavier than T. Kruskal and Prim always add such a lightest crossing edge.

**Q19. How does Union-Find work?**
Each set is a tree of parent pointers, with the root as the representative.
- `find(x)` follows parent pointers to the root. Path compression then re-points every visited node directly at the root.
- `union(a, b)` links the root of lower rank under the root of higher rank.

With both optimisations, m operations cost O(m·α(n)), where α is the inverse Ackermann function, which is at most 4 for any practical n (Tarjan, 1975). In Kruskal, `find(u) == find(v)` means u and v are already connected, so adding the edge would create a cycle.

**Q20. Why is Kruskal O(E log E)? Isn't that O(E log V)?**
The sort costs O(E log E), and the E DSU operations cost O(E·α(V)), so the sort dominates. And yes, the two are the same: E ≤ V², so log E ≤ 2 log V.

**Q21. What is a priority queue and how does heapq work?**
A priority queue supports insert and extract-min. `heapq` keeps a binary min-heap in a Python list: push and pop take O(log n), and reading the minimum takes O(1).

**Q22. Why is Prim O(E log V)?**
In my lazy version each edge is pushed at most twice, giving O(E) push/pop operations at O(log E) = O(log V) each. Stale heap entries (vertex already in the tree) are skipped when popped. A Fibonacci heap gives O(E + V log V); an array without a heap gives O(V²), which is best for very dense graphs.

**Q23. Kruskal vs Prim: which is better, and when?**
Asymptotically both are O(E log V). The textbook rule: Kruskal for sparse graphs or when edges are already sorted; Prim (array version) for dense graphs. *In my measurements* Kruskal was 3.2× faster on complete graphs with 1,000 vertices, and on sparse graphs the two were close (Prim/Kruskal time ratio 1.31). Reason: `sorted()` runs in C, while lazy Prim performs up to 2E Python-level heap operations. Constant factors depend on the implementation, so I report the result together with the platform.

**Q24. What happens on a disconnected graph?**
No spanning tree exists. Both of my functions detect this (Kruskal has fewer than V − 1 edges at the end; Prim's heap empties early) and raise `DisconnectedGraphError`. A minimum spanning *forest* would be the alternative output.

**Q25. Can there be several MSTs? Would Kruskal and Prim return different trees?**
Yes, when some weights are equal. The two algorithms may then pick different edges, but the total weight is always the same. That is why my tests compare weights, not edge sets.

## D. TSP vs MST

**Q26. What is the essential difference?**
- MST: any acyclic connecting structure is allowed, the cut property holds, greedy is optimal, and it runs in polynomial time.
- TSP: the structure must be a single cycle, which is a global constraint. No greedy-choice property exists, and the problem is NP-hard.

**Q27. How are they related?**
Removing one edge of the optimal tour gives a spanning tree, so w(MST) ≤ OPT; the MST is a lower bound. Walking the MST twice and shortcutting gives a tour ≤ 2·OPT (my `mst_approx_tsp`). Christofides' algorithm adds a minimum-weight matching to reach 1.5·OPT. Kruskal's 1956 paper title even mentions the TSP.

## E. Benchmark reliability

**Q28. How do you know your timings are reliable?**
- Fixed seeds, so identical inputs for every algorithm.
- `time.perf_counter()`, which is a high-resolution monotonic clock.
- Repeated runs (5, or 3 for brute force at n = 10), reporting the **median**, which is robust to outliers.
- Garbage collector disabled during timing; input generation not timed.
- Machine and versions recorded in `results/environment.txt`.
- One command, `python src/benchmark.py`, regenerates every CSV and figure, and the report numbers are read from the CSV files.

**Q29. What are the limitations of your measurements?**
- One machine, one interpreter.
- Background load is possible.
- For n ≤ 6, fixed overheads such as input validation dominate, so brute force and NN look similar there.
- Only 5 instances per n for quality statistics.

Growth rates and relative comparisons generalise; absolute milliseconds do not.

**Q30. Why the median instead of the mean?**
Timing noise is one-sided: interruptions only make a run slower. The median ignores those outliers, while the mean is pulled up by them.

**Q31. How did you validate correctness?**
67 pytest tests:
- Known optima (unit square = 4, a hand-checked 4-city matrix = 80, the CLRS graph MST = 37).
- Brute force equals an independent Held–Karp solver for n = 4…8.
- Exactly (n − 1)! tours evaluated.
- Tours valid and closed; heuristics never beat the optimum; the MST approximation stays within 2·OPT.
- MSTs have V − 1 edges, no cycle, are connected, use only original edges, and match NetworkX's MST weight.
- Disconnected and invalid inputs raise errors.

## F. AI applications

**Q32. Where is AI used for routing?**
- Vehicle routing (deliveries, field service), drones and warehouse robots.
- Metaheuristics (GA, simulated annealing, ACO) handle large or constrained instances.
- Research models: Pointer Networks (Vinyals et al., 2015) and attention models trained with reinforcement learning (Kool et al., 2019), where the reward is the negative tour length. After training they produce a tour in one forward pass; classical solvers remain the quality benchmark.

**Q33. How would reinforcement learning solve TSP?**
- State: the partial tour.
- Action: the next city.
- Reward: the negative total length at the end.

A policy network is trained (e.g. with REINFORCE) on many random instances, then decodes tours greedily or with sampling, often followed by 2-opt.

**Q34. Did you train an AI model?**
No. The project implements and measures the classical algorithms that AI-based systems build on. The AI section is a literature discussion, and the report says so explicitly.

**Q35. Where is MST used?**
- Network design: cable, fibre, power grids. Borůvka's 1926 work was for the electrification of Moravia.
- Clustering: removing the k − 1 heaviest edges gives single-linkage clusters; HDBSCAN builds on MSTs.
- Lower bounds and approximations for TSP.

## G. The real-life case study

**Q36. What real-life problems did you solve?**
- (A) A courier van must deliver to 9 customers and return to the depot. The graph has 10 nodes and 45 edges, weighted by distance in km. Each customer is visited exactly once and the route ends at the depot. That is a TSP.
- (B) A provider must connect 12 buildings with fibre. The graph has 12 nodes and 21 candidate trenches along streets, weighted in metres. Every building must be connected, with no loops. That is an MST.

**Q37. Are these real locations?**
No. They are an illustrative case I designed, and the report says so. Every result was computed by my code; the method works the same on real coordinates.

**Q38. Why brute force for the courier if it is O(n!)?**
n = 10 gives 9! = 362,880 routes, which takes well under a second, and the result is *guaranteed* optimal. Complexity describes growth, not this instance. At about 12–15 stops it becomes infeasible, and then I would use Nearest Neighbour + 2-opt.

**Q39. What were the results?**
- Courier: the optimal route is 17.64 km, about 78 minutes. Nearest Neighbour gives 22.25 km (+26 %). 2-opt gives 17.97 km (+1.9 %). Visiting customers in list order gives 24.44 km (+39 %).
- Fibre: Kruskal = Prim = 2,412 m in 11 trenches. A star design (a separate cable from the exchange to each building) needs 6,332 m, so the MST saves 62 %.

**Q40. Why Kruskal for the fibre network?**
The trenches come as an edge list, and the graph is sparse (21 of 66 possible pairs). Kruskal's cost is one sort plus near-constant Union-Find checks. Prim gives the same answer and is better for dense graphs.

**Q41. Why straight-line distance and not road distance?**
It's a simplification. With real data you would put road distances (from a map service) in the same matrix, and the algorithms would not change. Straight-line distances also satisfy the triangle inequality, which the 2-approximation needs.

**Q42. What if the courier had time windows or several vans?**
That becomes the Vehicle Routing Problem, which is even harder. In practice it's solved with heuristics, metaheuristics, or AI-based methods built on the same ideas: construction plus local search.

## H. Code questions you may be asked to show

| Question | Where to point |
|---|---|
| Where is (n − 1)! generated? | `src/tsp.py` → `brute_force_tsp`, `itertools.permutations(others)` |
| Where is the cycle check in Kruskal? | `src/mst.py` → `if dsu.union(u, v)` (union returns False when find(u) == find(v)) |
| Path compression? | `DisjointSetUnion.find`, second while loop |
| Union by rank? | `DisjointSetUnion.union`, rank comparison |
| Stale heap entries in Prim? | `prim_mst`: `if in_tree[v]: continue` |
| Where is the real-life case? | `src/scenario.py` (data + `run_all`), menu option 7 in `main.py` |
| How do you guarantee connected random graphs? | `graph_utils.generate_connected_graph`: random spanning tree first |
| Why `itertools` — isn't that a library solution? | It only *generates orderings*; tour building, length evaluation and minimum selection are written by hand. No library computes the answer. |
