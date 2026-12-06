"""
build_report.py — Generates the academic PDF report from the measured CSV data.

    python report/build_report.py

Every number quoted in the Results section is computed here from
results/*.csv, so the report always matches the latest benchmark run.
Edit STUDENT_NAME (and the output file name) before submitting.
"""
from __future__ import annotations

import csv
import inspect
import os
import re
import statistics as st
import sys
from collections import defaultdict

import matplotlib
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, Preformatted,
                                Spacer, Table, TableStyle)
from reportlab.platypus.doctemplate import BaseDocTemplate, PageTemplate
from reportlab.platypus.frames import Frame
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import mst  # noqa: E402
import tsp  # noqa: E402

STUDENT_NAME = "Hayk Hakobyan"
OUTPUT = os.path.join(ROOT, "report", "AA_M1_HaykHakobyan.pdf")

# ---------------------------------------------------------------- fonts / styles
FONT_DIR = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
pdfmetrics.registerFont(TTFont("DV", os.path.join(FONT_DIR, "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DV-B", os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DV-I", os.path.join(FONT_DIR, "DejaVuSans-Oblique.ttf")))
pdfmetrics.registerFont(TTFont("DV-BI", os.path.join(FONT_DIR, "DejaVuSans-BoldOblique.ttf")))
pdfmetrics.registerFont(TTFont("DVM", os.path.join(FONT_DIR, "DejaVuSansMono.ttf")))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DV-B", italic="DV-I", boldItalic="DV-BI")

INK = colors.HexColor("#1f1f1f")
ACCENT = colors.HexColor("#257de0")
RULE = colors.HexColor("#d9d9d9")
ss = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=ss["Normal"], fontName="DV", fontSize=10.5, leading=15,
                      alignment=TA_JUSTIFY, textColor=INK, spaceAfter=6)
BUL = ParagraphStyle("bul", parent=BODY, leftIndent=14, bulletIndent=4, spaceAfter=3)
H1 = ParagraphStyle("h1", parent=BODY, fontName="DV-B", fontSize=15, leading=20,
                    spaceBefore=14, spaceAfter=8, textColor=ACCENT, alignment=0,
                    keepWithNext=1)
H2 = ParagraphStyle("h2", parent=BODY, fontName="DV-B", fontSize=11.5, leading=16,
                    spaceBefore=8, spaceAfter=4, alignment=0, keepWithNext=1)
CAP = ParagraphStyle("cap", parent=BODY, fontName="DV-I", fontSize=9, leading=12,
                     alignment=TA_CENTER, spaceAfter=10, textColor=colors.HexColor("#555555"))
CODE = ParagraphStyle("code", fontName="DVM", fontSize=7.8, leading=10, textColor=INK,
                      backColor=colors.HexColor("#f5f5f5"), borderPadding=6,
                      leftIndent=6, rightIndent=6, spaceBefore=4, spaceAfter=10)
MATH = ParagraphStyle("math", parent=BODY, alignment=TA_CENTER, fontName="DV",
                      spaceBefore=2, spaceAfter=8)
REF = ParagraphStyle("ref", parent=BODY, fontSize=9.5, leading=13, leftIndent=18,
                     firstLineIndent=-18, alignment=0)


# ---------------------------------------------------------------- document with TOC
class Doc(BaseDocTemplate):
    def __init__(self, path, **kw):
        super().__init__(path, pagesize=A4, leftMargin=2.3 * cm, rightMargin=2.3 * cm,
                         topMargin=2.2 * cm, bottomMargin=2.2 * cm,
                         title="TSP (factorial complexity) and MST — Advanced Algorithms M1",
                         author=STUDENT_NAME, **kw)
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="f")
        self.addPageTemplates([PageTemplate("p", [frame], onPage=self._decor)])

    def _decor(self, canv, doc):
        if doc.page == 1:
            return
        canv.saveState()
        canv.setFont("DV", 8)
        canv.setFillColor(colors.HexColor("#777777"))
        canv.drawString(self.leftMargin, 1.3 * cm, "Advanced Algorithms M1 — TSP & MST")
        canv.drawRightString(A4[0] - self.rightMargin, 1.3 * cm, f"{doc.page}")
        canv.setStrokeColor(RULE)
        canv.line(self.leftMargin, 1.6 * cm, A4[0] - self.rightMargin, 1.6 * cm)
        canv.restoreState()

    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name in ("h1", "h2"):
            level = 0 if f.style.name == "h1" else 1
            text = f.getPlainText()
            key = f"h{id(f)}"
            self.canv.bookmarkPage(key)
            self.notify("TOCEntry", (level, text, self.page, key))


story = []
_sec = [0, 0]


def h1(t):
    _sec[0] += 1
    _sec[1] = 0
    story.append(Paragraph(f"{_sec[0]}. {t}", H1))


def h2(t):
    _sec[1] += 1
    story.append(Paragraph(f"{_sec[0]}.{_sec[1]} {t}", H2))


def p(t):
    story.append(Paragraph(t, BODY))


def bullets(items):
    for it in items:
        story.append(Paragraph(it, BUL, bulletText="•"))


def math(t):
    story.append(Paragraph(t, MATH))


def code(t):
    story.append(Preformatted(t.strip("\n"), CODE))


_fig = [0]
_tab = [0]


def _pop_heading():
    """If the previous flowable is a heading, take it so it stays with what follows."""
    if story and isinstance(story[-1], Paragraph) and story[-1].style.name in ("h1", "h2"):
        return [story.pop()]
    return []


def figure(path, caption, width=15.5 * cm):
    from PIL import Image as PI
    w, h = PI.open(path).size
    _fig[0] += 1
    story.append(KeepTogether(_pop_heading() + [Image(path, width=width, height=width * h / w),
                               Paragraph(f"Figure {_fig[0]}. {caption}", CAP)]))


TH = ParagraphStyle("th", fontName="DV-B", fontSize=8.4, leading=10, textColor=INK)


def table(rows, caption, widths=None, align_right_from=1, left_cols=()):
    _tab[0] += 1
    rows = [[Paragraph(c, TH) for c in rows[0]]] + rows[1:]
    t = Table(rows, colWidths=widths, hAlign="CENTER", repeatRows=1)
    t.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, -1), "DV", 8.6),
        ("FONT", (0, 0), (-1, 0), "DV-B", 8.6),
        ("LINEABOVE", (0, 0), (-1, 0), 0.8, INK),
        ("LINEBELOW", (0, 0), (-1, 0), 0.5, INK),
        ("LINEBELOW", (0, -1), (-1, -1), 0.8, INK),
        ("ALIGN", (align_right_from, 0), (-1, -1), "RIGHT"),
        *[("ALIGN", (c, 0), (c, -1), "LEFT") for c in left_cols],
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f6f8fb")]),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(KeepTogether(_pop_heading() + [Paragraph(f"Table {_tab[0]}. {caption}", CAP), t]))
    story.append(Spacer(1, 8))


def src(fn):
    """Source of a function with its docstring removed (keeps the extract short)."""
    s = inspect.getsource(fn)
    s = re.sub(r'(\n\s+)"""[\s\S]*?"""', "", s, count=1)
    return s


# ---------------------------------------------------------------- data
def read(name):
    with open(os.path.join(ROOT, "results", name), newline="") as f:
        return list(csv.DictReader(f))


TSP = read("tsp_results.csv")
NNS = read("nn_scaling.csv")
MSTR = read("mst_results.csv")
ENV = dict(line.rstrip("\n").split(": ", 1)
           for line in open(os.path.join(ROOT, "results", "environment.txt")))

tt, gg, ll = defaultdict(list), defaultdict(list), defaultdict(list)
for r in TSP:
    k = (r["algorithm"], int(r["n"]))
    tt[k].append(float(r["median_time_s"]))
    gg[k].append(float(r["gap_percent"]))
    ll[k].append(float(r["length"]))
NS = sorted({int(r["n"]) for r in TSP})
INST = len({r["instance"] for r in TSP})
REPS = int(TSP[0]["repetitions"])


def ms(x):
    return f"{x * 1000:.3f}"


def all_gaps(a):
    return [float(r["gap_percent"]) for r in TSP if r["algorithm"] == a]


nn_mean, nn_max = st.mean(all_gaps("nearest_neighbor")), max(all_gaps("nearest_neighbor"))
op_mean, op_max = st.mean(all_gaps("two_opt")), max(all_gaps("two_opt"))
ma_mean, ma_max = st.mean(all_gaps("mst_2approx")), max(all_gaps("mst_2approx"))
nn_opt = sum(g < 1e-6 for g in all_gaps("nearest_neighbor"))
op_opt = sum(g < 1e-6 for g in all_gaps("two_opt"))
NTOT = len(all_gaps("nearest_neighbor"))
bf = {n: st.median(tt[("brute_force", n)]) for n in NS}
nnt = {n: st.median(tt[("nearest_neighbor", n)]) for n in NS}
ratio_9_10 = bf[10] / bf[9] if 9 in bf and 10 in bf else float("nan")
ratio_8_9 = bf[9] / bf[8] if 8 in bf and 9 in bf else float("nan")
est_15 = bf[max(NS)] * (14 * 13 * 12 * 11 * 10) * (15 / max(NS))  # (14!/9!) * (15/10)
est_20 = bf[max(NS)] * __import__("math").factorial(19) / __import__("math").factorial(9) * (20 / 10)

mst_t = {(r["algorithm"], r["graph_type"], int(r["n"])): float(r["median_time_s"]) for r in MSTR}
mst_w = {(r["algorithm"], r["graph_type"], int(r["n"])): r["mst_weight"] for r in MSTR}
mst_e = {(r["graph_type"], int(r["n"])): int(r["edges"]) for r in MSTR}
MNS = sorted({int(r["n"]) for r in MSTR})
weights_agree = all(mst_w[("kruskal", g, n)] == mst_w[("prim", g, n)]
                    for g in ("sparse", "dense") for n in MNS)
NMAX = max(MNS)
dense_ratio = mst_t[("prim", "dense", NMAX)] / mst_t[("kruskal", "dense", NMAX)]
sparse_ratio = mst_t[("prim", "sparse", NMAX)] / mst_t[("kruskal", "sparse", NMAX)]
nn_pts = sorted((int(r["n"]), float(r["median_time_s"])) for r in NNS)
nn_ratio = nn_pts[-1][1] / nn_pts[-2][1]

FIG = os.path.join(ROOT, "figures")
DEMO = os.path.join(ROOT, "demo_output")

# ---------------------------------------------------------------- case study data
import scenario as SC  # noqa: E402
CASE = SC.run_all()
CT, CM = CASE["tsp"], CASE["mst"]
c_bf = CT["rows"][0][1]
c_nn = CT["rows"][1][1]
c_op = CT["rows"][2][1]
c_ma = CT["rows"][3][1]
c_k, c_tk = CM["kruskal"]
c_p, c_tp = CM["prim"]
c_save = 100 * (1 - c_k.weight / CM["star"])


def route_str(res):
    return " → ".join(CT["names"][i] for i in res.closed_tour())


# ================================================================ TITLE PAGE
story += [Spacer(1, 2.2 * cm),
          Paragraph("French University in Armenia (UFAR)", ParagraphStyle(
              "t0", parent=BODY, alignment=TA_CENTER, fontSize=12)),
          Paragraph("Faculty of Computer Science and Applied Mathematics", ParagraphStyle(
              "t1", parent=BODY, alignment=TA_CENTER, fontSize=10.5)),
          Spacer(1, 2.6 * cm),
          Paragraph("Advanced Algorithms — M1", ParagraphStyle(
              "t2", parent=BODY, alignment=TA_CENTER, fontSize=12, textColor=ACCENT)),
          Spacer(1, 0.4 * cm),
          Paragraph("The Travelling Salesman Problem and Factorial Complexity;<br/>"
                    "Minimum Spanning Trees with Kruskal and Prim", ParagraphStyle(
                        "t3", parent=BODY, alignment=TA_CENTER, fontName="DV-B",
                        fontSize=19, leading=26)),
          Spacer(1, 0.5 * cm),
          Paragraph("Exact and heuristic algorithms, complexity analysis, measured "
                    "performance, and applications in AI-based routing and network "
                    "optimisation", ParagraphStyle("t4", parent=BODY, alignment=TA_CENTER,
                                                   fontName="DV-I", fontSize=10.5)),
          Spacer(1, 3.2 * cm),
          Paragraph(f"<b>Student:</b> {STUDENT_NAME}", ParagraphStyle(
              "t5", parent=BODY, alignment=TA_CENTER)),
          Paragraph("<b>Teacher:</b> Mamikon Mirzoyan", ParagraphStyle(
              "t6", parent=BODY, alignment=TA_CENTER)),
          Paragraph("Yerevan, December 2026", ParagraphStyle(
              "t7", parent=BODY, alignment=TA_CENTER)),
          PageBreak()]

# ================================================================ TOC
story.append(Paragraph("Table of Contents", H1))
toc = TableOfContents()
toc.levelStyles = [ParagraphStyle("toc0", fontName="DV-B", fontSize=10, leading=15,
                                  leftIndent=0),
                   ParagraphStyle("toc1", fontName="DV", fontSize=9, leading=12,
                                  leftIndent=16)]
story += [toc, PageBreak()]

# ================================================================ ABSTRACT
story.append(Paragraph("Abstract", H1))
p("This report studies two classical graph optimisation problems that sit on opposite sides "
  "of the tractability boundary. The <b>Travelling Salesman Problem (TSP)</b> asks for the "
  "shortest closed tour visiting every city once; it is NP-hard, and the exhaustive "
  "brute-force method examines (n−1)! tours. The <b>Minimum Spanning Tree (MST)</b> problem "
  "asks for the cheapest set of edges that connects all vertices; it is solved exactly in "
  "polynomial time by the greedy algorithms of Kruskal and Prim. All algorithms were "
  "implemented from scratch in Python (brute-force TSP, Nearest Neighbour, optional 2-opt "
  "and an MST-based 2-approximation; Kruskal with a Union-Find structure using path "
  "compression and union by rank; Prim with a binary heap), verified with "
  "an automated test suite against an independent "
  "Held–Karp solver and against NetworkX, and benchmarked on reproducible inputs. "
  f"Measured brute-force time grew from {ms(bf[NS[0]])} ms at n = {NS[0]} to "
  f"{ms(bf[NS[-1]])} ms at n = {NS[-1]}, multiplying by ≈{ratio_9_10:.1f} between n = 9 and "
  f"n = 10 as factorial growth predicts, while Nearest Neighbour stayed below "
  f"{max(nnt.values()) * 1000:.2f} ms but produced tours on average {nn_mean:.1f} % "
  f"(at worst {nn_max:.1f} %) longer than optimal. Adding 2-opt reduced the mean gap to "
  f"{op_mean:.2f} %. For MSTs on graphs of up to {NMAX:,} vertices and "
  f"{mst_e[('dense', NMAX)]:,} edges, Kruskal and Prim always returned identical minimum "
  "weights; in this Python implementation Kruskal was faster on dense graphs. Both problems "
  "are also solved on a concrete case study: a courier route through 9 customers, where "
  f"the Nearest Neighbour route is {CT['gap']['nn']:.1f} % longer than the optimal route "
  f"({c_bf.length:.2f} km), and a 12-building fibre network, where the MST needs "
  f"{c_k.weight:,.0f} m of trench, {c_save:.0f} % less than a star design. The report "
  "closes with applications of these ideas in routing, logistics, network design and "
  "AI-based optimisation.")
story.append(PageBreak())

# ================================================================ 1 INTRODUCTION
h1("Introduction and Objectives")
p("Many real decisions — the order in which a courier visits customers, how to lay cable "
  "between buildings, how a robot should sweep a warehouse — can be modelled as problems on "
  "weighted graphs. Two of the most studied are the TSP and the MST. They look similar (both "
  "choose edges of minimum total weight that touch every vertex), yet their computational "
  "difficulty is completely different, which makes them an instructive pair.")
p("The assignment asks for a brute-force TSP solution with an analysis of its factorial "
  "complexity, a discussion of heuristics, implementations of Kruskal and/or Prim with an "
  "efficiency analysis, and a discussion of AI applications in routing and network "
  "optimisation. This project implements all four mandatory algorithms (TSP brute force, "
  "TSP Nearest Neighbour, Kruskal, Prim) and two optional ones (2-opt and the MST-based "
  "2-approximation, which also shows how MSTs help with the TSP).")
p("<b>Research questions.</b>")
bullets([
    "RQ0 — How are a real delivery-routing problem and a real network-design problem modelled "
    "as TSP and MST, and what do the algorithms recommend for them?",
    "RQ1 — How fast does the running time of exact brute-force TSP grow, and does the measured "
    "growth match the theoretical (n−1)! count?",
    "RQ2 — How much tour quality does the greedy Nearest Neighbour heuristic sacrifice for its "
    "speed, and how much of it can 2-opt recover?",
    "RQ3 — Do Kruskal and Prim always agree on the MST weight, and how does their measured "
    "performance compare on sparse and dense graphs?",
    "RQ4 — Where are these algorithms, and AI-based methods built on them, used in practice?"])
p("<b>Tools.</b> Python 3 (standard library <font face='DVM'>itertools</font>, "
  "<font face='DVM'>heapq</font>, <font face='DVM'>time.perf_counter</font>), Matplotlib for "
  "figures, NetworkX only as an independent reference in the tests, and pytest. No library "
  "routine is used to compute any of the reported solutions.")

# ================================================================ REAL-LIFE PROBLEM DEFINITION
h1("Real-Life Problem Definition")
p("To ground the algorithms in practice, the project solves two concrete problems end to end. "
  "The locations are an <b>illustrative case designed for this report</b> (a city district of "
  "about 6 × 5 km and a neighbourhood of about 900 × 600 m), not data from a real map; every "
  "number reported for them is computed by the project code (<font face='DVM'>src/scenario.py"
  "</font>, menu option 7 of the demonstration).")
h2("Problem A — Courier delivery route (TSP)")
p("A courier van leaves the depot in the morning, must deliver one parcel to each of nine "
  "customers and return to the depot. Fuel, driver time and emissions all grow with distance, "
  "so the company wants the <b>shortest closed route</b>.")
bullets([
    "<b>Nodes:</b> 10 vertices — the depot and 9 customers (Table below).",
    "<b>Edges:</b> every pair of locations can be driven directly: a complete graph with "
    "10·9/2 = 45 undirected edges.",
    "<b>Weights:</b> distance in kilometres, computed as the straight-line (Euclidean) distance "
    "between coordinates — an approximation of road distance that satisfies the triangle "
    "inequality.",
    "<b>Constraints:</b> each customer is visited exactly once; the route starts and ends at the "
    "depot (a Hamiltonian cycle); one vehicle, no capacity or time-window limits.",
    f"<b>Objective:</b> minimise total route length. Travel time is reported as well, assuming "
    f"an average urban speed of {SC.VAN_SPEED_KMH} km/h and {SC.STOP_MINUTES} minutes per stop.",
])
rows = [["#", "Location", "x (km)", "y (km)"]]
for i, (nm, x, y) in enumerate(SC.DELIVERY_POINTS):
    rows.append([str(i), nm, f"{x:.1f}", f"{y:.1f}"])
table(rows, "Problem A: depot (0) and delivery points.", [1.2 * cm, 4.2 * cm, 2.4 * cm, 2.4 * cm],
      align_right_from=2)
h2("Problem B — Fibre-optic network (MST)")
p("An internet provider must connect twelve buildings of a neighbourhood to its exchange with "
  "fibre-optic cable. Digging trenches is the dominant cost and is roughly proportional to "
  "trench length. Cable can only be laid under streets, so only certain pairs of buildings can "
  "be linked directly. The provider wants the <b>cheapest set of trenches that connects every "
  "building</b>; any redundant trench (one that closes a loop) would be wasted money.")
bullets([
    "<b>Nodes:</b> 12 vertices — the exchange B0 and buildings B1…B11.",
    f"<b>Edges:</b> {len(CM['edges'])} candidate trenches along streets (a sparse graph: "
    f"{len(CM['edges'])} of the 66 possible pairs).",
    "<b>Weights:</b> trench length in metres.",
    "<b>Constraints:</b> every building must be connected (spanning); only candidate trenches "
    "may be used; no cycles (a tree), hence exactly 12 − 1 = 11 trenches.",
    "<b>Objective:</b> minimise total trench length.",
])
nb = CM["names"]
rows = [["Building", "x (m)", "y (m)", "Building", "x (m)", "y (m)"]]
for i in range(6):
    a, b = SC.BUILDINGS[i], SC.BUILDINGS[i + 6]
    rows.append([a[0], f"{a[1]:g}", f"{a[2]:g}", b[0], f"{b[1]:g}", f"{b[2]:g}"])
table(rows, "Problem B: buildings (B0 is the provider's exchange).",
      [3.0 * cm, 1.6 * cm, 1.6 * cm, 3.0 * cm, 1.6 * cm, 1.6 * cm], align_right_from=1, left_cols=(3,))
tr = [f"{nb[u].split()[0]}–{nb[v].split()[0]}: {w} m" for u, v, w in CM["edges"]]
rows = [["Candidate trenches (metres)", "", ""]]
for k in range(0, len(tr), 3):
    rows.append((tr[k:k + 3] + ["", ""])[:3])
table(rows, f"Problem B: the {len(tr)} candidate trenches and their lengths "
            f"(total if all were dug: {CM['all_trenches']:,} m).",
      [4.2 * cm, 4.2 * cm, 4.2 * cm], align_right_from=9)
p("These two problems illustrate the contrast at the heart of this report: problem A has "
  "9! = 362,880 possible routes and is NP-hard in general, whereas problem B is solved "
  "exactly by a greedy algorithm in a fraction of a millisecond.")

# ================================================================ 2 GRAPH THEORY
h1("Graph Theory Fundamentals")
p("A <b>graph</b> G = (V, E) consists of a set of vertices V and a set of edges E. In an "
  "<b>undirected weighted graph</b> each edge {u, v} carries a weight w(u, v) ≥ 0, here a "
  "distance or a cost. We write n = |V| (or V) and m = |E| (or E). A simple undirected graph "
  "has at most V(V−1)/2 edges; it is <b>complete</b> when all of them are present, "
  "<b>dense</b> when E = Θ(V²) and <b>sparse</b> when E = O(V).")
p("A <b>path</b> is a sequence of distinct vertices joined by edges; a <b>cycle</b> is a path "
  "that returns to its start. A graph is <b>connected</b> if a path joins every pair of "
  "vertices. A <b>tree</b> is a connected graph without cycles.")
h2("Representation used in the implementation")
bullets([
    "<b>TSP:</b> cities are points (x, y) in the plane. The symmetric "
    "<b>distance matrix</b> D[i][j] = √((x<sub>i</sub>−x<sub>j</sub>)² + "
    "(y<sub>i</sub>−y<sub>j</sub>)²) gives O(1) access to any distance; "
    "the instance is the complete graph on the cities. Euclidean distances satisfy the "
    "triangle inequality, so the instances are <i>metric</i>.",
    "<b>MST:</b> an <b>edge list</b> [(u, v, w), …] (natural for Kruskal, which sorts edges) "
    "and an <b>adjacency list</b> {u: [(v, w), …]} derived from it (needed by Prim, which "
    "explores neighbourhoods).",
    "<b>Random connected graphs</b> are generated by first building a random spanning tree "
    "(guaranteeing connectivity) and then adding distinct random edges until the requested "
    "density is reached. Every generator takes a seed, so all experiments are reproducible."])
p("Helper functions compute tour length (including the return edge), the total weight of an "
  "edge set, connectivity (graph search) and cycle detection. They were validated on cases "
  "that can be checked by hand, e.g. the 3-4-5 triangle and the unit square, whose optimal "
  "tour has length 4 while the crossing tour 0-2-1-3 has length 2 + 2√2.")

# ================================================================ 3 TSP FORMULATION
h1("TSP Mathematical Formulation")
p("Given n cities and distances d(i, j), the TSP asks for a <b>Hamiltonian cycle</b> — a "
  "cycle that passes through every vertex <i>exactly once</i> and returns to its starting "
  "vertex — of minimum total length. Writing a tour as a permutation π of the cities:")
math("minimise  L(π) = Σ<sub>k=1..n−1</sub> d(π<sub>k</sub>, π<sub>k+1</sub>) + "
     "d(π<sub>n</sub>, π<sub>1</sub>)")
p("<b>Why exactly once?</b> Each city is a customer or location that must be served; "
  "visiting it twice is never required, and in metric instances a repeated visit can always "
  "be shortcut without increasing the length. <b>Why return to the start?</b> The salesman, "
  "vehicle or robot must come back to its depot, so the objective is a closed cycle; the "
  "open-path variant is a different (though related) problem.")
h2("Why the TSP is NP-hard")
p("The decision version (\"is there a tour of length ≤ K?\") is in NP: a proposed tour can be "
  "checked in O(n) time. The Hamiltonian-cycle problem, one of Karp's 21 NP-complete problems "
  "[3], reduces to it in polynomial time: give every edge of the original graph weight 1 and "
  "every non-edge weight 2; a Hamiltonian cycle exists if and only if a tour of length n "
  "exists. Hence TSP-decision is NP-complete and the optimisation problem is NP-hard [4]. "
  "Unless P = NP, no algorithm solves every TSP instance in polynomial time. The best known "
  "exact worst-case algorithm, Held–Karp dynamic programming [8], still needs "
  "O(n² 2<super>n</super>) time — exponential, though much better than n!.")

# ================================================================ 4 BRUTE FORCE
h1("TSP Brute-Force Implementation")
p("The brute-force method enumerates every Hamiltonian cycle and keeps the shortest. Fixing "
  "the starting city removes the n equivalent rotations of each cycle, leaving (n−1)! "
  "orderings of the remaining cities.")
code("""BRUTE-FORCE-TSP(D, start)
  best_len  <- +infinity ; best_tour <- none
  others    <- all cities except start
  for each permutation P of others:               // (n-1)! iterations
      L <- D[start][P1] + sum D[Pk][Pk+1] + D[Pn-1][start]   // O(n)
      if L < best_len:  best_len <- L ; best_tour <- (start, P)
  return best_tour, best_len""")
p("The implementation uses <font face='DVM'>itertools.permutations</font> only to "
  "<i>generate</i> orderings lazily (O(n) memory); the tour construction, length computation "
  "and comparison are written explicitly. Inputs are validated (square, symmetric, "
  "non-negative matrix) and the function refuses n > 12, because 11! ≈ 4·10<super>7</super> "
  "tours would already take minutes in Python.")
code(src(tsp.brute_force_tsp))
p("<b>Correctness</b> follows directly from exhaustiveness: every Hamiltonian cycle through "
  "the start appears in the enumeration, so the minimum found is the global optimum. The "
  "tests confirm it on hand-checked instances and against an independent Held–Karp solver "
  "for n = 4…8, and they check that exactly (n−1)! tours are evaluated.")

# ================================================================ 5 COMPLEXITY
h1("Complexity Analysis and Factorial Growth")
p("The loop runs (n−1)! times and each iteration sums n edge weights, so the running time is "
  "Θ(n · (n−1)!) = Θ(n!). The memory use is O(n). Since only reversed tours are duplicates "
  "in the symmetric case, one could halve the work to (n−1)!/2, which does not change the "
  "asymptotic class.")
p("Factorial growth is faster than any exponential c<super>n</super> for fixed c "
  "(Stirling: n! ≈ √(2πn)(n/e)<super>n</super>). Each additional city multiplies the "
  "work by roughly n:")
rows = [["n", "(n−1)! tours", "measured median time (ms)"]]
import math as _m  # noqa: E402
for n in NS:
    rows.append([str(n), f"{_m.factorial(n - 1):,}", ms(bf[n])])
for n in (12, 15, 20):
    rows.append([str(n), f"{_m.factorial(n - 1):,}", "not run"])
table(rows, f"Number of tours examined by brute force; measured times are the median over "
            f"{INST} instances (each the median of repeated runs).", [2 * cm, 5.5 * cm, 5 * cm])
p(f"Extrapolating the measured time at n = {NS[-1]} by the ratio of operation counts "
  f"gives roughly {est_15 / 60:,.0f} minutes for n = 15 and about "
  f"{est_20 / 3.15e7:,.0f} years for n = 20 on the same machine. These two numbers are "
  "<i>estimates</i> derived from the measurements, not measurements. Faster hardware or a "
  "compiled language changes the constant factor but not the factorial shape: a computer "
  "1000 times faster only adds about 3 cities to the largest solvable instance.")

# ================================================================ 6 HEURISTICS
h1("TSP Heuristics")
h2("Nearest Neighbour")
p("Nearest Neighbour (NN) is a <b>greedy constructive heuristic</b>: from the current city it "
  "always moves to the closest city not yet visited, and after the last city returns to the "
  "start.")
code("""NEAREST-NEIGHBOUR(D, start)
  visited <- {start} ; tour <- [start] ; cur <- start
  repeat n-1 times:
      nxt <- argmin { D[cur][c] : c not in visited }   // O(n) scan
      append nxt to tour ; visited <- visited + {nxt} ; cur <- nxt
  return tour (+ implicit edge back to start)""")
code(src(tsp.nearest_neighbor_tsp))
p("<b>Complexity.</b> There are n−1 steps and each scans up to n cities, so the running time "
  "is O(n²) with O(n) extra memory. <b>Quality.</b> The greedy choice is locally optimal but "
  "can be globally poor: cities skipped early must be collected later with long edges, and "
  "the final return edge is never considered while choosing. For metric instances the "
  "worst-case ratio to the optimum grows as Θ(log n) [9]; in practice on random Euclidean "
  "instances it is usually around 25 % above optimal for large n.")
h2("Improving and alternative methods")
bullets([
    "<b>2-opt local search</b> [10] (implemented): repeatedly removes two edges (a,b), (c,e) "
    "and reconnects as (a,c), (b,e) — i.e. reverses a segment — whenever this shortens the "
    "tour. It removes all edge crossings and stops at a local optimum; each pass is O(n²).",
    "<b>MST-based 2-approximation</b> (implemented): build an MST, visit vertices in DFS "
    "pre-order, shortcut repeats. Since removing one edge of an optimal tour gives a spanning "
    "tree, w(MST) ≤ OPT; the full tree walk costs 2·w(MST), and with the triangle inequality "
    "the shortcuts cannot increase it, so the tour is ≤ 2·OPT [1]. Christofides' algorithm "
    "[11] adds a minimum-weight perfect matching to reach 1.5·OPT.",
    "<b>Simulated annealing</b> [13]: a local search that sometimes accepts worse tours with "
    "a probability that decreases over time (the temperature), to escape local optima.",
    "<b>Genetic algorithms</b>: a population of tours evolves through selection, "
    "order-preserving crossover and mutation.",
    "<b>Ant colony optimisation</b> [12]: artificial ants build tours probabilistically, "
    "biased by pheromone trails that are reinforced on short tours.",
    "<b>Exact methods at scale</b>: branch-and-cut on the integer-programming formulation "
    "(the Concorde solver) has solved instances with tens of thousands of cities to proven "
    "optimality [2], showing that NP-hardness is a worst-case statement."])
p("Metaheuristics give no optimality guarantee but often get within a few percent of the "
  "optimum on large instances. Only NN, 2-opt and the MST approximation are implemented "
  "here; the others are discussed for context.")

# ================================================================ 7 MST FORMULATION
h1("MST Mathematical Formulation")
p("A <b>spanning tree</b> of a connected undirected graph G = (V, E) is a subgraph "
  "T = (V, E<sub>T</sub>) that is a tree and contains every vertex. A <b>minimum spanning "
  "tree</b> minimises w(T) = Σ<sub>e∈E<sub>T</sub></sub> w(e) over all spanning trees.")
bullets([
    "<b>It must connect every vertex</b> — that is the purpose (every house reached by the "
    "network). If G is disconnected no spanning tree exists; one can only build a minimum "
    "spanning <i>forest</i>. Our implementations detect this and raise an error.",
    "<b>It cannot contain a cycle</b> — removing any edge of a cycle keeps the graph "
    "connected, and with positive weights strictly reduces the cost, so an optimal "
    "connecting set never contains a cycle.",
    "<b>It has exactly V − 1 edges</b> — start with V isolated vertices (V components); each "
    "edge that does not close a cycle merges two components, reducing the count by one. "
    "Reaching one component therefore takes exactly V − 1 edges.",
    "<b>It is polynomial</b> — unlike the TSP, the MST has the <i>cut property</i>: for any "
    "partition of V into two sides, the lightest edge crossing the partition belongs to some "
    "MST. This makes a greedy choice provably safe, so a sequence of locally optimal choices "
    "yields a global optimum in O(E log V) time."])
p("Historically the problem was first solved by Borůvka in 1926 for an electricity network "
  "in Moravia [18]; Kruskal [5] and Prim [6] published their algorithms in 1956 and 1957.")

# ================================================================ 8 KRUSKAL
h1("Kruskal's Algorithm")
p("Kruskal grows a <i>forest</i>: it considers edges from lightest to heaviest and accepts an "
  "edge if and only if its endpoints are in different components (accepting it cannot create "
  "a cycle). By the cut property each accepted edge is safe.")
code("""KRUSKAL(V, E)
  sort E by ascending weight                   // O(E log E)
  DSU <- MAKE-SET(v) for every v in V
  T <- empty
  for (u, v, w) in sorted E:
      if FIND(u) != FIND(v):                   // different components -> no cycle
          T <- T + {(u, v, w)} ; UNION(u, v)
          if |T| = V - 1: break
  if |T| < V - 1: error "graph is disconnected"
  return T""")
h2("Disjoint Set Union (Union-Find)")
p("The DSU stores each component as a rooted tree of parent pointers. "
  "<b>find(x)</b> follows parents to the root; <b>path compression</b> then points every "
  "node on that path directly at the root. <b>union(a, b)</b> links the root of smaller "
  "<b>rank</b> (an upper bound on tree height) under the root of larger rank. With both "
  "optimisations a sequence of m operations costs O(m·α(n)), where α is the inverse "
  "Ackermann function, below 5 for any realistic n [7] — effectively constant.")
code(src(mst.DisjointSetUnion.find) + src(mst.DisjointSetUnion.union))
code(src(mst.kruskal_mst))
p("<b>Complexity.</b> Sorting costs O(E log E); the E find/union operations cost "
  "O(E·α(V)). Hence O(E log E). Since E ≤ V², log E ≤ 2 log V, so this equals O(E log V).")

# ================================================================ 9 PRIM
h1("Prim's Algorithm")
p("Prim grows a <i>single tree</i> from a start vertex. At each step it adds the cheapest "
  "edge joining the tree to a vertex outside it — again a safe edge by the cut property "
  "(the cut separates tree from non-tree vertices). A <b>priority queue</b> (binary min-heap, "
  "<font face='DVM'>heapq</font>) returns the cheapest candidate edge in O(log n).")
code("""PRIM(V, adj, s)
  inTree[s] <- true ; H <- heap of (w, s, v) for all edges at s
  while H not empty and |T| < V - 1:
      (w, u, v) <- POP-MIN(H)                    // O(log E)
      if inTree[v]: continue                     // stale entry, skip
      inTree[v] <- true ; T <- T + {(u, v, w)}
      for (x, wx) in adj[v]: if not inTree[x]: PUSH(H, (wx, v, x))
  if |T| < V - 1: error "graph is disconnected"
  return T""")
code(src(mst.prim_mst))
p("This is the <i>lazy</i> variant: instead of a decrease-key operation (which "
  "<font face='DVM'>heapq</font> lacks), it pushes duplicates and discards stale entries "
  "when popped. Each edge is pushed at most twice, so there are O(E) heap operations of "
  "O(log E) = O(log V) each: <b>O(E log V)</b>. With a Fibonacci heap the bound becomes "
  "O(E + V log V), and an array-based version without a heap runs in O(V²), which is "
  "optimal for very dense graphs [1].")


# ================================================================ ALGORITHM SELECTION
h1("Algorithm Selection and Justification")
p("The choice of algorithm follows from the characteristics of each problem: its size, the "
  "structure of the graph, and whether a guaranteed optimum is required.")
rows = [["Problem / situation", "Characteristic", "Chosen algorithm", "Reason"],
        ["Courier route, n = 10", "small n; optimum wanted",
         "Brute force", "9! = 362,880 tours run in well under a second and the result is "
         "provably optimal"],
        ["Fleet or many stops, n ≫ 12", "(n−1)! infeasible",
         "Nearest Neighbour + 2-opt", "O(n²) construction plus local search; typically within a "
         "few % of the optimum"],
        ["Need a worst-case guarantee", "metric distances",
         "MST double-tree", "tour ≤ 2·OPT by the triangle inequality"],
        ["Fibre network, E = 21", "sparse; edge list given",
         "Kruskal", "sorting 21 edges is trivial; Union-Find rejects cycles in ~O(1)"],
        ["Dense graphs (E ≈ V²)", "many edges per vertex",
         "Prim (array version O(V²))", "avoids sorting all edges; heap version O(E log V)"]]
CELL = ParagraphStyle("cell", fontName="DV", fontSize=8.4, leading=10.5, textColor=INK)
rows = [rows[0]] + [[Paragraph(c, CELL) for c in r] for r in rows[1:]]
table(rows, "Algorithm choice with respect to the problem's characteristics.",
      [3.4 * cm, 3.0 * cm, 3.2 * cm, 6.0 * cm], align_right_from=9)
p("<b>Why brute force for the courier, despite O(n!)?</b> Complexity classes describe growth, "
  "not a particular instance. For ten locations the exhaustive search is fast enough and gives "
  "a certificate of optimality that no heuristic provides; it also serves as the reference "
  "against which the heuristics are measured. Section 5 shows why the same choice becomes "
  "impossible at about 12–15 locations, which is exactly where Nearest Neighbour and 2-opt "
  "take over.")
p("<b>Why Kruskal for the fibre network?</b> The candidate trenches arrive naturally as a "
  "list of edges, the graph is sparse (21 of 66 possible pairs), and Kruskal's cost is "
  "dominated by one sort of that list. Prim is equally correct — both rely on the cut "
  "property — and both are run to cross-check the result; Prim becomes preferable when the "
  "graph is dense or given as an adjacency structure.")

# ================================================================ 10 METHODOLOGY
h1("Experimental Methodology")
bullets([
    f"<b>Machine:</b> {ENV.get('cpu')}, {ENV.get('logical_cpus')} logical CPUs, "
    f"{ENV.get('memory')} RAM, {ENV.get('os')}; {ENV.get('implementation')} "
    f"{ENV.get('python')} (NumPy {ENV.get('numpy')}, Matplotlib {ENV.get('matplotlib')}, "
    f"NetworkX {ENV.get('networkx')}). Run on {ENV.get('date')}.",
    f"<b>Timing:</b> <font face='DVM'>time.perf_counter()</font> around each call; each "
    f"measurement repeated {REPS} times on the same input (3 times for brute force at n = 10) "
    "and the <b>median</b> reported, which is robust to scheduler noise. The garbage "
    "collector was disabled during timed calls. Input generation is not timed; Prim's "
    "adjacency-list construction and Kruskal's sort are timed as part of the algorithms.",
    f"<b>TSP:</b> n = {NS[0]}…{NS[-1]}, {INST} random instances per n (cities uniform in a "
    "100×100 square, fixed seeds). All algorithms run on identical coordinates; brute force "
    "provides the optimum used for gap = 100·(L − OPT)/OPT. Nearest Neighbour scaling was "
    f"measured separately for n up to {nn_pts[-1][0]:,}.",
    f"<b>MST:</b> V ∈ {{{', '.join(map(str, MNS))}}}; for each V a <i>sparse</i> graph "
    "(E ≈ 2V) and a <i>dense</i> complete graph (E = V(V−1)/2), integer weights 1…1000. "
    "Kruskal and Prim receive the same edge list.",
    "<b>Reproduction:</b> <font face='DVM'>python src/benchmark.py</font> regenerates "
    "every CSV file in <font face='DVM'>results/</font> and every chart in "
    "<font face='DVM'>figures/</font>; all figures in this report are produced from those "
    "CSV files."])
p("<b>Threats to validity.</b> Absolute times depend on the machine, the Python version and "
  "background load, so only relative comparisons and growth rates should be generalised. "
  "Sub-millisecond times include fixed overheads (input validation, function calls), which "
  "dominate for very small n. Interpreted Python penalises loops written in Python relative "
  "to built-ins implemented in C (such as <font face='DVM'>sorted</font>), which matters for "
  "the Kruskal–Prim comparison below.")

# ================================================================ 11 RESULTS
h1("Results and Performance Comparison")
h2("TSP: running time")
figure(os.path.join(FIG, "1_tsp_time.png"),
       "Median execution time of brute force and Nearest Neighbour (log scale).", 14 * cm)
p(f"Brute-force time is almost flat for n ≤ 6, where fixed overheads dominate, and then "
  f"rises steeply: the ratio of successive medians is {ratio_8_9:.1f} from n = 8 to 9 and "
  f"{ratio_9_10:.1f} from n = 9 to 10, close to the theoretical ratios n!/(n−1)! = 9 and 10. "
  f"This answers RQ1: the measurements follow factorial growth. Nearest Neighbour stays "
  f"between {min(nnt.values()) * 1e3:.3f} and {max(nnt.values()) * 1e3:.3f} ms in this range; "
  f"at n = {NS[-1]} brute force is about {bf[NS[-1]] / nnt[NS[-1]]:,.0f} times slower.")
figure(os.path.join(FIG, "6_nn_scaling.png"),
       "Nearest Neighbour time for larger n, with a c·n² reference curve (log–log).", 13 * cm)
p(f"For large n the NN curve runs parallel to the n² reference: doubling n from "
  f"{nn_pts[-2][0]:,} to {nn_pts[-1][0]:,} multiplied the time by {nn_ratio:.1f}, "
  "consistent with O(n²) (ideal ratio 4; memory-cache effects explain the deviation).")
h2("TSP: solution quality")
figure(os.path.join(FIG, "2_tsp_distance.png"),
       f"Mean tour length over {INST} instances per n.", 14 * cm)
figure(os.path.join(FIG, "3_tsp_gap.png"),
       "Gap above the optimum; small dots are individual instances, lines are means.", 14 * cm)
rows = [["n", "BF time (ms)", "NN time (ms)", "NN gap mean / max (%)",
         "NN+2-opt gap mean (%)", "MST-2approx gap mean (%)"]]
for n in NS:
    rows.append([str(n), ms(bf[n]), ms(nnt[n]),
                 f"{st.mean(gg[('nearest_neighbor', n)]):.2f} / {max(gg[('nearest_neighbor', n)]):.2f}",
                 f"{st.mean(gg[('two_opt', n)]):.2f}", f"{st.mean(gg[('mst_2approx', n)]):.2f}"])
table(rows, "Measured TSP results (times: median over instances; gaps: over instances).",
      [1.2 * cm, 2.2 * cm, 2.2 * cm, 3.4 * cm, 3.2 * cm, 3.6 * cm])
p(f"Over all {NTOT} instances Nearest Neighbour found the optimum {nn_opt} times; its mean "
  f"gap was {nn_mean:.2f} % and its worst {nn_max:.2f} %. 2-opt reduced the mean gap to "
  f"{op_mean:.2f} % (worst {op_max:.2f} %) and reached the optimum in {op_opt} of {NTOT} "
  f"cases. The MST 2-approximation had mean gap {ma_mean:.2f} % (worst {ma_max:.2f} %), far "
  "inside its 100 % guarantee. This answers RQ2: the heuristic is thousands of times faster "
  "but pays a variable, instance-dependent price in quality, and cheap local search recovers "
  "most of it. The reason is structural: NN commits to each edge immediately and never "
  "reconsiders, so one early myopic choice can force a long detour or a long return edge "
  "(see the next figure).")
figure(os.path.join(DEMO, "tsp_compare.png"),
       "Demonstration instance (8 cities, seed 5): NN's greedy choices force two long edges; "
       "2-opt removes the crossing and recovers the optimum.", 15.5 * cm)

h2("MST: Kruskal versus Prim")
figure(os.path.join(FIG, "4_mst_time.png"), "Median MST time on sparse and dense graphs.",
       15.5 * cm)
figure(os.path.join(FIG, "5_sparse_vs_dense.png"),
       "Same data grouped by size: filled bars sparse, hatched bars dense (log scale).",
       14.5 * cm)
rows = [["V", "type", "E", "Kruskal (ms)", "Prim (ms)", "MST weight (both)"]]
for n in MNS:
    for g in ("sparse", "dense"):
        rows.append([str(n), g, f"{mst_e[(g, n)]:,}", ms(mst_t[("kruskal", g, n)]),
                     ms(mst_t[("prim", g, n)]), mst_w[("kruskal", g, n)]])
table(rows, "Measured MST results (median of repeated runs).",
      [1.5 * cm, 1.8 * cm, 2.4 * cm, 2.6 * cm, 2.6 * cm, 3.2 * cm], align_right_from=2)
p(f"Both algorithms returned {'identical' if weights_agree else 'DIFFERENT'} total weights on "
  "every graph, and every output had V − 1 edges, no cycle and full connectivity (checked by "
  "the test suite, which also matches NetworkX's MST weight). On sparse graphs the two "
  f"algorithms were close (Prim/Kruskal time ratio {sparse_ratio:.2f} at V = {NMAX:,}). On "
  f"dense complete graphs Kruskal was faster, by a factor of {dense_ratio:.1f} at "
  f"V = {NMAX:,} (E = {mst_e[('dense', NMAX)]:,}).")
p("This partly contradicts the textbook advice that Prim is preferable for dense graphs, and "
  "the explanation is instructive. Both algorithms are O(E log V), so asymptotic analysis "
  "alone cannot rank them; constants decide. In CPython, Kruskal's dominant cost is a single "
  "call to the built-in <font face='DVM'>sorted</font>, implemented in C, whereas lazy Prim "
  "performs up to 2E individual <font face='DVM'>heappush</font>/<font face='DVM'>heappop</font> "
  "calls driven by a Python loop and allocates a tuple per push. The textbook advantage of "
  "Prim on dense graphs applies to the O(V²) array version (no heap), or to compiled "
  "implementations. This answers RQ3 and illustrates why benchmark conclusions must be stated "
  "together with the implementation and platform.")
p("Growth rates match the theory: on dense graphs, multiplying V by 2 (500 → 1000) multiplies "
  f"E by ≈4 and Kruskal's time by "
  f"{mst_t[('kruskal', 'dense', NMAX)] / mst_t[('kruskal', 'dense', MNS[-2])]:.1f}, "
  "slightly more than 4 because of the log factor.")
figure(os.path.join(DEMO, "mst_kruskal.png"),
       "MST (weight 37) of the classic textbook graph [1] used in the live demonstration.",
       10 * cm)


h2("Case study results")
p(f"<b>Problem A.</b> Brute force examined {c_bf.tours_evaluated:,} routes and found the "
  f"optimal route of <b>{c_bf.length:.2f} km</b> (≈ {SC.route_minutes(c_bf.length, 9):.0f} "
  f"minutes): {route_str(c_bf)}. Nearest Neighbour produced {c_nn.length:.2f} km "
  f"(+{CT['gap']['nn']:.1f} %): its early greedy choices left the Bakery to be collected last "
  f"through a long diagonal. 2-opt repaired most of this, reaching {c_op.length:.2f} km "
  f"(+{CT['gap']['op']:.1f} %). Visiting the customers simply in list order would cost "
  f"{CT['naive_length']:.2f} km (+{CT['gap']['naive']:.1f} %).")
rows = [["Method", "Route length (km)", "Gap to optimum", "Est. time (min)"]]
for lab, res, _ in CT["rows"]:
    gap = 100 * (res.length - CT["optimal"]) / CT["optimal"]
    rows.append([lab, f"{res.length:.2f}", f"{gap:.1f} %", f"{SC.route_minutes(res.length, 9):.0f}"])
rows.append(["Customers in list order", f"{CT['naive_length']:.2f}", f"{CT['gap']['naive']:.1f} %",
             f"{SC.route_minutes(CT['naive_length'], 9):.0f}"])
table(rows, "Problem A: courier route by method (time assumes 25 km/h and 4 min per stop).",
      [5.0 * cm, 3.2 * cm, 3.0 * cm, 3.0 * cm])
figure(os.path.join(DEMO, "scenario_delivery.png"),
       "Problem A: optimal route (brute force), Nearest Neighbour and NN + 2-opt. The square "
       "is the depot.", 16 * cm)
p(f"<b>Problem B.</b> Kruskal and Prim both selected the same 11 trenches with a total length "
  f"of <b>{c_k.weight:,.0f} m</b>, out of {CM['all_trenches']:,} m of candidate trench. A naive "
  f"star design (a separate cable from the exchange to every building) would need "
  f"{CM['star']:,.0f} m, so the MST saves {c_save:.0f} %. Every building is connected, there is "
  "no loop, and the result is guaranteed optimal by the cut property.")
figure(os.path.join(DEMO, "scenario_fibre.png"),
       "Problem B: minimum spanning tree (green) among the candidate trenches (grey); labels are "
       "lengths in metres.", 11 * cm)

# ================================================================ 12 AI APPLICATIONS
h1("AI Applications in Routing and Network Optimisation")
h2("TSP-type problems")
bullets([
    "<b>Delivery and logistics.</b> Parcel delivery, food delivery and field-service "
    "scheduling are generalisations of the TSP: the <i>Vehicle Routing Problem</i> (VRP) adds "
    "several vehicles, capacities, time windows and driver rules [19]. Production systems rely "
    "on construction heuristics like Nearest Neighbour, followed by local search (2-opt, "
    "Or-opt) and metaheuristics, because exact solution at that scale and update frequency is "
    "impractical.",
    "<b>Robotics and autonomous navigation.</b> Inspection drones, warehouse robots and "
    "pick-and-place machines must visit a set of points with minimum travel; the order of "
    "visits is a TSP, often solved repeatedly as new goals appear. Drilling holes in printed "
    "circuit boards is a classic industrial TSP [2].",
    "<b>Genetic algorithms, simulated annealing and ant colony optimisation</b> are "
    "nature-inspired search methods often grouped under computational intelligence; they "
    "trade guarantees for good solutions on large or constrained instances [12, 13].",
    "<b>Learning-based methods.</b> Recent research trains neural networks to construct tours: "
    "Pointer Networks [14] learn from example solutions, and later work trains attention-based "
    "models with reinforcement learning, using tour length as the (negative) reward [15, 20]. "
    "After training, a model produces a tour in one fast forward pass and can be combined with "
    "search; on standard benchmarks classical solvers such as Concorde remain the reference "
    "for solution quality."])
h2("MST-type problems")
bullets([
    "<b>Telecommunications and computer networks.</b> Connecting sites with the least total "
    "cable or fibre is an MST; Ethernet's Spanning Tree Protocol builds a loop-free spanning "
    "tree of switches (a related, not necessarily minimum, idea).",
    "<b>Electrical grids and infrastructure.</b> Borůvka's original 1926 motivation was the "
    "electrification of Moravia [18]; pipelines and road networks are planned similarly, with "
    "the MST as the cheapest baseline before redundancy is added.",
    "<b>Clustering and machine learning.</b> Removing the k − 1 heaviest edges of an MST "
    "splits the data into k clusters; this is exactly single-linkage hierarchical clustering "
    "[16, 17]. MSTs also underpin density-based methods such as HDBSCAN and are used to "
    "summarise structure in high-dimensional data.",
    "<b>Approximation for routing.</b> As implemented here, the MST gives both a lower bound "
    "for the TSP and a 2-approximate tour; MSTs and the related 1-trees supply lower bounds in "
    "exact TSP solvers [2]."])
h2("Exact algorithms versus AI-based methods")
p("Exact algorithms (brute force, Held–Karp, branch-and-cut; Kruskal and Prim for MSTs) "
  "return provably optimal answers; for the TSP their worst-case cost is exponential or "
  "factorial. Heuristics and AI-based methods (metaheuristics, learned policies) return good "
  "answers quickly without guarantees, and adapt to complex constraints, changing data and "
  "real-time requirements. In practice the two are combined: learned or heuristic methods "
  "generate candidates, while exact components (MSTs, shortest paths, local optimisation) "
  "evaluate and improve them. <b>This project does not train any AI model;</b> it implements "
  "the classical algorithms that such systems build on and measures their trade-offs.")

# ================================================================ 13 LIMITATIONS
h1("Limitations and Future Improvements")
bullets([
    "Brute force is limited to n ≈ 11 in Python; Held–Karp (O(n²2<super>n</super>)) or "
    "branch-and-bound would extend exact solving to about 20–25 cities.",
    "Times were measured on one machine in CPython; a compiled implementation would change "
    "the constants and possibly the Kruskal–Prim ranking.",
    "Instances are random uniform points; clustered or real road-network instances could "
    "change heuristic gaps.",
    "Only 5 instances per n were used for quality statistics; more instances would give "
    "tighter estimates.",
    "Future work: an O(V²) array-based Prim for dense graphs, Or-opt and simulated annealing "
    "for the TSP, and a small reinforcement-learning tour constructor evaluated against the "
    "exact optimum."])

# ================================================================ 14 CONCLUSION
h1("Conclusion")
p("The TSP and the MST both choose cheap edges that reach every vertex, but the tour "
  "constraint makes the TSP NP-hard while the tree structure makes the MST greedy-solvable. "
  f"The measurements confirm this contrast: brute-force TSP time multiplied by about "
  f"{ratio_9_10:.0f} when one city was added at n = 10, whereas Kruskal and Prim built the MST "
  f"of a {mst_e[('dense', NMAX)]:,}-edge graph in under a second, always agreeing on the "
  f"minimum weight. Nearest Neighbour made the TSP fast, but at a mean cost of "
  f"{nn_mean:.1f} % in tour length; 2-opt reduced this to {op_mean:.2f} %. Efficiency "
  "therefore depends on two things: the asymptotic class, which decides what is feasible at "
  "all, and the constant factors of a concrete implementation, which decide which of two "
  "algorithms in the same class is faster in practice. On the case study, brute force gave the "
  f"courier a provably optimal {c_bf.length:.2f} km route, and the MST cut the fibre network "
  f"to {c_k.weight:,.0f} m of trench. Large real-world routing systems, "
  "including AI-based ones, build on exactly these components.")

# ================================================================ REFERENCES
h1("References")
refs = [
    "T. H. Cormen, C. E. Leiserson, R. L. Rivest, C. Stein. <i>Introduction to Algorithms</i>, "
    "4th ed. MIT Press, 2022. (Ch. 19 disjoint sets, Ch. 21 MSTs, Ch. 35 approximation "
    "algorithms.)",
    "D. L. Applegate, R. E. Bixby, V. Chvátal, W. J. Cook. <i>The Traveling Salesman Problem: "
    "A Computational Study</i>. Princeton University Press, 2006.",
    "R. M. Karp. Reducibility among combinatorial problems. In <i>Complexity of Computer "
    "Computations</i>, Plenum Press, 1972, pp. 85–103.",
    "M. R. Garey, D. S. Johnson. <i>Computers and Intractability: A Guide to the Theory of "
    "NP-Completeness</i>. W. H. Freeman, 1979.",
    "J. B. Kruskal. On the shortest spanning subtree of a graph and the traveling salesman "
    "problem. <i>Proc. American Mathematical Society</i>, 7(1):48–50, 1956.",
    "R. C. Prim. Shortest connection networks and some generalizations. <i>Bell System "
    "Technical Journal</i>, 36(6):1389–1401, 1957.",
    "R. E. Tarjan. Efficiency of a good but not linear set union algorithm. <i>Journal of the "
    "ACM</i>, 22(2):215–225, 1975.",
    "M. Held, R. M. Karp. A dynamic programming approach to sequencing problems. <i>Journal of "
    "SIAM</i>, 10(1):196–210, 1962.",
    "D. J. Rosenkrantz, R. E. Stearns, P. M. Lewis. An analysis of several heuristics for the "
    "traveling salesman problem. <i>SIAM Journal on Computing</i>, 6(3):563–581, 1977.",
    "G. A. Croes. A method for solving traveling-salesman problems. <i>Operations Research</i>, "
    "6(6):791–812, 1958.",
    "N. Christofides. Worst-case analysis of a new heuristic for the travelling salesman "
    "problem. Technical Report 388, Carnegie Mellon University, 1976.",
    "M. Dorigo, L. M. Gambardella. Ant colony system: a cooperative learning approach to the "
    "traveling salesman problem. <i>IEEE Trans. Evolutionary Computation</i>, 1(1):53–66, 1997.",
    "S. Kirkpatrick, C. D. Gelatt, M. P. Vecchi. Optimization by simulated annealing. "
    "<i>Science</i>, 220(4598):671–680, 1983.",
    "O. Vinyals, M. Fortunato, N. Jaitly. Pointer networks. <i>Advances in Neural Information "
    "Processing Systems 28</i>, 2015.",
    "W. Kool, H. van Hoof, M. Welling. Attention, learn to solve routing problems! "
    "<i>International Conference on Learning Representations (ICLR)</i>, 2019.",
    "C. T. Zahn. Graph-theoretical methods for detecting and describing gestalt clusters. "
    "<i>IEEE Trans. Computers</i>, C-20(1):68–86, 1971.",
    "J. C. Gower, G. J. S. Ross. Minimum spanning trees and single linkage cluster analysis. "
    "<i>Journal of the Royal Statistical Society C</i>, 18(1):54–64, 1969.",
    "R. L. Graham, P. Hell. On the history of the minimum spanning tree problem. <i>Annals of "
    "the History of Computing</i>, 7(1):43–57, 1985.",
    "P. Toth, D. Vigo (eds.). <i>Vehicle Routing: Problems, Methods, and Applications</i>, "
    "2nd ed. SIAM, 2014.",
    "I. Bello, H. Pham, Q. V. Le, M. Norouzi, S. Bengio. Neural combinatorial optimization "
    "with reinforcement learning. arXiv:1611.09940, 2016.",
    "A. A. Hagberg, D. A. Schult, P. J. Swart. Exploring network structure, dynamics, and "
    "function using NetworkX. <i>Proc. 7th Python in Science Conference</i>, 2008, pp. 11–15.",
    "Python Software Foundation. <i>The Python Standard Library</i>: itertools, heapq, time. "
    "https://docs.python.org/3/library/",
]
for i, r in enumerate(refs, 1):
    story.append(Paragraph(f"[{i}] {r}", REF))

story.append(PageBreak())
story.append(Paragraph("Appendix A — Project structure and reproduction", H1))
code("""AA_TSP_MST/
  main.py               interactive demo  (python main.py  |  python main.py --demo)
  requirements.txt
  src/graph_utils.py    cities, distance matrix, random connected graphs, helpers
  src/scenario.py       real-life case: courier route (TSP) + fibre network (MST)
  src/tsp.py            brute force, nearest neighbour, 2-opt, MST 2-approximation
  src/mst.py            Union-Find, Kruskal, Prim
  src/benchmark.py      experiments -> results/*.csv, figures/*.png
  src/visualize.py      plotting
  tests/                pytest suite (Held-Karp and NetworkX cross-checks)
  report/build_report.py  builds this PDF from results/*.csv

pip install -r requirements.txt
python -m pytest -q
python src/benchmark.py
python report/build_report.py
python main.py""")

if __name__ == "__main__":
    doc = Doc(OUTPUT)
    doc.multiBuild(story)
    print("wrote", OUTPUT)
