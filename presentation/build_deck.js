// build_deck.js — 6-slide defense deck, numbers read from results/*.csv
// Run from the project root:  node presentation/build_deck.js
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const ROOT = path.resolve(__dirname, "..");
const OUT = path.join(ROOT, "presentation", "AA_M1_TSP_MST_Defense.pptx");
const STUDENT = "Hayk Hakobyan";

// ---------- data ----------
function csv(name) {
  const [h, ...rows] = fs.readFileSync(path.join(ROOT, "results", name), "utf8").trim().split("\n");
  const keys = h.split(",");
  return rows.map(r => Object.fromEntries(r.split(",").map((v, i) => [keys[i], v])));
}
const median = a => { const s = [...a].sort((x, y) => x - y), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
const mean = a => a.reduce((x, y) => x + y, 0) / a.length;
const TSP = csv("tsp_results.csv"), MST = csv("mst_results.csv");
const NS = [...new Set(TSP.map(r => +r.n))].sort((a, b) => a - b);
const tt = (alg, n) => median(TSP.filter(r => r.algorithm === alg && +r.n === n).map(r => +r.median_time_s));
const gaps = alg => TSP.filter(r => r.algorithm === alg).map(r => +r.gap_percent);
const bfMs = NS.map(n => tt("brute_force", n) * 1000);
const nnMs = NS.map(n => tt("nearest_neighbor", n) * 1000);
const nnGap = mean(gaps("nearest_neighbor")), nnMax = Math.max(...gaps("nearest_neighbor"));
const optGap = mean(gaps("two_opt"));
const speedup = bfMs[bfMs.length - 1] / nnMs[nnMs.length - 1];
const MNS = [...new Set(MST.map(r => +r.n))].sort((a, b) => a - b);
const mt = (alg, g, n) => +MST.find(r => r.algorithm === alg && r.graph_type === g && +r.n === n).median_time_s * 1000;
const agree = MNS.every(n => ["sparse", "dense"].every(g =>
  MST.find(r => r.algorithm === "kruskal" && r.graph_type === g && +r.n === n).mst_weight ===
  MST.find(r => r.algorithm === "prim" && r.graph_type === g && +r.n === n).mst_weight));
const NMAX = MNS[MNS.length - 1];
const Edense = +MST.find(r => r.graph_type === "dense" && +r.n === NMAX).edges;
const f1 = x => x.toFixed(1), f2 = x => x.toFixed(2);

// ---------- theme ----------
const THEME = {
  name: "Graph Ink", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "1B2333", lt1: "FFFFFF", dk2: "16213E", lt2: "EEF2F8",
    accent1: "257DE0", accent2: "F47230", accent3: "00B894", accent4: "F2A600",
    accent5: "6A4CE2", accent6: "8A94A6", hlink: "257DE0", folHlink: "6A4CE2" },
};
const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.author = STUDENT;
pres.title = "TSP (factorial complexity) and MST";
const C = pres.SchemeColor;
const MUTED = "8A94A6";

pres.defineSlideMaster({
  title: "DARK", background: { color: THEME.colors.dk2 },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.4, w: 8.8, h: 0.9,
    fontSize: 30, bold: true, color: C.background1, fontFace: THEME.headFontFace, valign: "top", align: "left", margin: 0 }, text: "" } }],
});
pres.defineSlideMaster({
  title: "CONTENT", background: { color: THEME.colors.lt1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9.0, h: 0.7,
      fontSize: 24, bold: true, color: C.text2, fontFace: THEME.headFontFace, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "Advanced Algorithms M1 · TSP & MST", options: { x: 0.5, y: 5.25, w: 5, h: 0.25,
      fontSize: 9, color: C.accent6, margin: 0 } } },
  ],
  slideNumber: { x: 9.1, y: 5.25, w: 0.4, h: 0.25, fontSize: 9, color: MUTED, align: "right" },
});

function card(s, x, y, w, h, fill = C.background2) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill }, rectRadius: 0.08 });
}
function dot(s, x, y, label, color) {
  s.addShape(pres.shapes.OVAL, { x, y, w: 0.34, h: 0.34, fill: { color }, line: { color } });
  s.addText(label, { x, y, w: 0.34, h: 0.34, align: "center", valign: "middle", fontSize: 12, bold: true,
    color: C.background1, margin: 0, isTextBox: true });
}
const chartText = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt",
  titleFontFace: "+mn-lt", catAxisLabelColor: "4A5568", valAxisLabelColor: "4A5568", catAxisLabelFontSize: 10,
  valAxisLabelFontSize: 10, legendFontSize: 10, titleFontSize: 12, titleColor: "1B2333",
  valGridLine: { color: "E2E8F0", size: 0.75 }, catGridLine: { style: "none" } };

// ================= Slide 1: title + definitions =================
pres.addSection({ title: "Introduction" });
let s = pres.addSlide({ masterName: "DARK", sectionTitle: "Introduction" });
s.addText("TSP and MST: one problem explodes, the other stays easy", { placeholder: "title" });
s.addText(`${STUDENT}  ·  Advanced Algorithms M1  ·  UFAR  ·  Teacher: Mamikon Mirzoyan`, {
  x: 0.6, y: 1.62, w: 8.8, h: 0.35, fontSize: 13, color: "CADCFC", margin: 0, isTextBox: true });
const defs = [
  ["TSP", C.accent2, "Shortest closed tour visiting every city exactly once (a Hamiltonian cycle). NP-hard."],
  ["MST", C.accent3, "Cheapest set of V−1 edges connecting all vertices with no cycle. Polynomial."],
  ["Real cases", C.accent1, "Courier van: depot + 9 customers (TSP). Fibre for 12 buildings, 21 street trenches (MST)."],
];
defs.forEach(([t, col, d], i) => {
  const x = 0.6 + i * 3.0;
  card(s, x, 2.35, 2.75, 2.2, "22305A");
  dot(s, x + 0.25, 2.6, String(i + 1), col);
  s.addText(t, { x: x + 0.7, y: 2.57, w: 1.9, h: 0.4, fontSize: 18, bold: true, color: C.background1,
    fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
  s.addText(d, { x: x + 0.25, y: 3.15, w: 2.3, h: 1.3, fontSize: 14, color: "E5ECF7", margin: 0,
    valign: "top", isTextBox: true });
});
s.addNotes(
  "Good afternoon. My project compares two graph problems that look alike but behave completely differently, and applies them to two real cases: a courier route and a fibre network. " +
  "The Travelling Salesman Problem asks for the shortest round trip through all cities, visiting each exactly once. " +
  "It is NP-hard. The Minimum Spanning Tree asks for the cheapest set of edges connecting all vertices, and it is solved " +
  "exactly in polynomial time. I implemented four algorithms from scratch in Python, tested them, and measured them.");

// ================= Slide 2: brute force =================
pres.addSection({ title: "TSP" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "TSP" });
s.addText("Brute force is exact, but its cost grows factorially", { placeholder: "title" });
card(s, 0.5, 1.2, 3.6, 3.85);
s.addText([
  { text: "Fix the start city", options: { bullet: { type: "number" }, breakLine: true } },
  { text: "Try every order of the other n−1", options: { bullet: { type: "number" }, breakLine: true } },
  { text: "Sum each closed tour, keep the shortest", options: { bullet: { type: "number" } } },
], { x: 0.7, y: 1.35, w: 3.25, h: 1.25, fontSize: 14, color: C.text1, paraSpaceAfter: 4, margin: 0, isTextBox: true });
s.addText("(n−1)! tours", { x: 0.7, y: 2.7, w: 3.25, h: 0.6, fontSize: 30, bold: true, color: C.accent1,
  fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
s.addText("O(n · (n−1)!) = O(n!) time, O(n) memory. 9! = 362,880 tours at n = 10; 19! ≈ 1.2·10¹⁷ at n = 20.",
  { x: 0.7, y: 3.35, w: 3.25, h: 0.9, fontSize: 13, color: C.text1, margin: 0, valign: "top", isTextBox: true });
s.addText("NP-hard: Hamiltonian cycle reduces to TSP, so no polynomial algorithm is known.",
  { x: 0.7, y: 4.25, w: 3.25, h: 0.7, fontSize: 12, italic: true, color: "4A5568", margin: 0, valign: "top", isTextBox: true });
s.addChart(pres.charts.LINE, [
  { name: "Brute force", labels: NS.map(String), values: bfMs },
  { name: "Nearest Neighbour", labels: NS.map(String), values: nnMs },
], { x: 4.3, y: 1.15, w: 5.3, h: 3.95, ...chartText, chartColors: ["257DE0", "F47230"], lineSize: 2,
  lineDataSymbol: "circle", lineDataSymbolSize: 7, valAxisLogScaleBase: 10, valAxisTitle: "median time (ms, log)",
  showValAxisTitle: true, valAxisTitleFontSize: 10, valAxisTitleColor: "4A5568", valAxisTitleFontFace: "+mn-lt",
  catAxisTitle: "number of cities n", showCatAxisTitle: true, catAxisTitleFontSize: 10, catAxisTitleColor: "4A5568",
  catAxisTitleFontFace: "+mn-lt", showLegend: true, legendPos: "t", showTitle: true,
  title: `Measured: ×${f1(bfMs[bfMs.length - 1] / bfMs[bfMs.length - 2])} from n = 9 to 10` });
s.addNotes(
  "Brute force fixes the start city and tries every ordering of the remaining n minus one cities, so it checks n minus one factorial tours, " +
  "each costing O(n) to sum: O(n factorial). The measurements follow this exactly: on the log scale the curve bends upward, and going from " +
  `nine to ten cities multiplied the time by about ${f1(bfMs[bfMs.length - 1] / bfMs[bfMs.length - 2])}. ` +
  "TSP is NP-hard because Hamiltonian cycle reduces to it, so no polynomial exact algorithm is known.");

// ================= Slide 3: heuristic =================
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "TSP" });
s.addText("Nearest Neighbour trades optimality for speed", { placeholder: "title" });
s.addImage({ path: path.join(ROOT, "demo_output", "tsp_compare.png"), x: 0.5, y: 1.1, w: 6.0, h: 2.47,
  altText: "Same 8 cities solved by brute force, Nearest Neighbour and NN plus 2-opt" });
s.addText("Greedy: always go to the closest unvisited city, then return. n−1 steps × n scans = O(n²). " +
  "Early choices are never revised, so long edges appear at the end.", {
  x: 0.5, y: 3.75, w: 6.0, h: 0.75, fontSize: 13, color: C.text1, margin: 0, valign: "top", isTextBox: true });
s.addText("Other heuristics: 2-opt (implemented), MST 2-approximation (implemented), simulated annealing, genetic algorithms, ant colonies.", {
  x: 0.5, y: 4.5, w: 6.0, h: 0.6, fontSize: 12, italic: true, color: "4A5568", margin: 0, valign: "top", isTextBox: true });
const stats = [
  [`${f1(nnGap)} %`, `mean NN gap above optimum (worst ${f1(nnMax)} %)`, C.accent2],
  [`${f2(optGap)} %`, "mean gap after 2-opt", C.accent3],
  [`${Math.round(speedup).toLocaleString("en-US")}×`, `faster than brute force at n = ${NS[NS.length - 1]}`, C.accent1],
];
stats.forEach(([v, l, col], i) => {
  const y = 1.1 + i * 1.33;
  card(s, 6.8, y, 2.7, 1.18);
  s.addText(v, { x: 6.95, y: y + 0.08, w: 2.45, h: 0.6, fontSize: 30, bold: true, color: col,
    fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
  s.addText(l, { x: 6.95, y: y + 0.68, w: 2.45, h: 0.45, fontSize: 11, color: C.text1, margin: 0,
    valign: "top", isTextBox: true });
});
s.addNotes(
  "Nearest Neighbour always moves to the closest unvisited city. It is greedy and runs in O(n squared). " +
  `On the same ${TSP.filter(r => r.algorithm === "nearest_neighbor").length} random instances it was on average ${f1(nnGap)} percent longer than the optimum, ` +
  `in the worst case ${f1(nnMax)} percent. Here you see why: its early choices force two long edges back. ` +
  `2-opt removes crossings and brought the mean gap down to ${f2(optGap)} percent, while still being thousands of times faster than brute force.`);

// ================= Slide 4: Kruskal and Prim =================
pres.addSection({ title: "MST" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "MST" });
s.addText("Kruskal and Prim: two greedy routes to one tree", { placeholder: "title" });
const algos = [
  ["Kruskal", C.accent1, ["Sort edges by weight", "Take an edge if find(u) ≠ find(v)", "Union-Find: path compression + union by rank", "Stop at V−1 edges"], "O(E log E)"],
  ["Prim", C.accent2, ["Start from one vertex", "Min-heap (heapq) of edges leaving the tree", "Pop cheapest edge to a new vertex", "Repeat until all V are in"], "O(E log V)"],
];
algos.forEach(([name, col, steps, cx], i) => {
  const x = 0.5 + i * 3.05;
  card(s, x, 1.15, 2.85, 3.9);
  s.addText(name, { x: x + 0.2, y: 1.28, w: 2.45, h: 0.45, fontSize: 20, bold: true, color: col,
    fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
  s.addText(steps.map((t, k) => ({ text: t, options: { bullet: true, breakLine: k < steps.length - 1 } })), {
    x: x + 0.2, y: 1.8, w: 2.5, h: 2.3, fontSize: 13, color: C.text1, paraSpaceAfter: 5, margin: 0,
    valign: "top", isTextBox: true });
  s.addText(cx, { x: x + 0.2, y: 4.25, w: 2.45, h: 0.6, fontSize: 24, bold: true, color: C.text2,
    fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
});
s.addImage({ path: path.join(ROOT, "demo_output", "mst_kruskal.png"), x: 6.75, y: 1.3, w: 2.85, h: 2.39,
  altText: "MST of weight 37 on the textbook graph" });
s.addText("Cut property: the lightest edge across any cut is safe, so greedy is optimal. Both give weight 37 here.", {
  x: 6.75, y: 3.85, w: 2.85, h: 1.1, fontSize: 12, color: C.text1, margin: 0, valign: "top", isTextBox: true });
s.addNotes(
  "For the MST, greedy works because of the cut property: the lightest edge crossing any cut is always safe. " +
  "Kruskal sorts the edges and adds one only if its endpoints are in different components, checked with Union-Find using path compression " +
  "and union by rank, so each operation is almost constant. Cost: O(E log E) for the sort. Prim grows one tree from a start vertex, " +
  "taking the cheapest edge out of the tree from a binary heap: O(E log V). On the textbook graph both return weight 37.");

// ================= Slide 5: results + AI =================
pres.addSection({ title: "Results" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Same weights every time; constants decide the speed", { placeholder: "title" });
s.addChart(pres.charts.BAR, [
  { name: "Kruskal", labels: MNS.map(String), values: MNS.map(n => mt("kruskal", "dense", n)) },
  { name: "Prim", labels: MNS.map(String), values: MNS.map(n => mt("prim", "dense", n)) },
], { x: 0.4, y: 1.1, w: 5.2, h: 3.4, barDir: "col", barGapWidthPct: 60, ...chartText,
  chartColors: ["257DE0", "F47230"], valAxisLogScaleBase: 10, showLegend: true, legendPos: "t",
  showTitle: true, title: "Dense (complete) graphs: median time, ms (log)",
  catAxisTitle: "vertices V", showCatAxisTitle: true, catAxisTitleFontSize: 10, catAxisTitleColor: "4A5568",
  catAxisTitleFontFace: "+mn-lt" });
s.addText(`${agree ? "Identical" : "Different"} MST weights on all ${MNS.length * 2} graphs. At V = ${NMAX.toLocaleString("en-US")} ` +
  `(E = ${Edense.toLocaleString("en-US")}) Kruskal was ${f1(mt("prim", "dense", NMAX) / mt("kruskal", "dense", NMAX))}× faster: ` +
  "Python's C-coded sort beats many heap operations in a Python loop.", {
  x: 0.5, y: 4.5, w: 5.1, h: 0.7, fontSize: 12, color: C.text1, margin: 0, valign: "top", isTextBox: true });
s.addText("AI and real-world uses", { x: 5.95, y: 1.15, w: 3.6, h: 0.4, fontSize: 18, bold: true, color: C.text2,
  fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
const apps = [
  ["Routing", "delivery, VRP and robot paths use NN, 2-opt, metaheuristics", C.accent2],
  ["Learning", "pointer networks and RL policies learn to build tours", C.accent5],
  ["Networks", "MST = cheapest cable, fibre or grid layout", C.accent3],
  ["Clustering", "cut the heaviest MST edges = single-linkage clusters", C.accent1],
];
apps.forEach(([t, d, col], i) => {
  const y = 1.7 + i * 0.85;
  dot(s, 5.95, y + 0.03, String(i + 1), col);
  s.addText([{ text: t + ": ", options: { bold: true } }, { text: d }], { x: 6.45, y, w: 3.1, h: 0.75,
    fontSize: 13, color: C.text1, margin: 0, valign: "top", isTextBox: true });
});
s.addNotes(
  `Both algorithms produced identical MST weights on all ${MNS.length * 2} benchmark graphs, up to ${NMAX} vertices and about half a million edges. ` +
  "Both are O(E log V), so the constants decide: in Python, Kruskal's sort runs in C while lazy Prim does many heap operations in a Python loop, " +
  "so Kruskal was faster on dense graphs. In practice, TSP heuristics drive delivery and robot routing, and research uses reinforcement learning " +
  "to build tours. MSTs design cheap networks and give single-linkage clustering. My project does not train an AI model; it implements the building blocks.");

// ================= Slide 6: demo + conclusion =================
pres.addSection({ title: "Conclusion" });
s = pres.addSlide({ masterName: "DARK", sectionTitle: "Conclusion" });
s.addText("Live demonstration and conclusion", { placeholder: "title" });
card(s, 0.6, 1.5, 4.2, 3.4, "0F172A");
s.addText([
  { text: "python main.py", options: { breakLine: true } },
  { text: "  3  compare TSP (8 cities)", options: { breakLine: true } },
  { text: "  6  compare MST", options: { breakLine: true } },
  { text: "  7  delivery + fibre case", options: { breakLine: true } },
  { text: "python -m pytest -q", options: { breakLine: true } },
  { text: "  67 tests pass" },
], { x: 0.85, y: 1.7, w: 3.8, h: 2.0, fontFace: "Courier New", fontSize: 14, color: "E5ECF7", margin: 0,
  valign: "top", isTextBox: true });
s.addText("Exact optimum checked against Held–Karp; MST weights checked against NetworkX.", {
  x: 0.85, y: 3.85, w: 3.8, h: 0.8, fontSize: 12, italic: true, color: "CADCFC", margin: 0, valign: "top", isTextBox: true });
const take = [
  ["Factorial wall", "brute force is exact but stops being practical around 11–12 cities", C.accent2],
  ["Heuristics pay off", `NN is O(n²) and ~${f1(nnGap)} % off; 2-opt reduces that to ${f2(optGap)} %`, C.accent3],
  ["MST is easy", "greedy is optimal: fibre layout 2,412 m, 62 % less than a star design", C.accent1],
];
take.forEach(([t, d, col], i) => {
  const y = 1.5 + i * 1.15;
  dot(s, 5.15, y + 0.03, String(i + 1), col);
  s.addText(t, { x: 5.65, y, w: 3.8, h: 0.38, fontSize: 16, bold: true, color: C.background1, margin: 0, isTextBox: true });
  s.addText(d, { x: 5.65, y: y + 0.4, w: 3.8, h: 0.6, fontSize: 13, color: "E5ECF7", margin: 0, valign: "top", isTextBox: true });
});
s.addNotes(
  "Let me show it running. Option seven solves the real case: the optimal courier route is 17.6 kilometres, while Nearest Neighbour drives 26 percent further; " +
  "and Kruskal and Prim both lay 2,412 metres of fibre, 62 percent less than a star design. To conclude: brute force hits a factorial wall, " +
  "heuristics give good tours quickly without guarantees, and the MST stays easy because greedy is provably optimal. Thank you, I am happy to take questions.");

pres.writeFile({ fileName: OUT }).then(async () => {
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
});
