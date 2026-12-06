"""
build_report_docx.py — Editable Word version of the report.

    python report/build_report_docx.py

Reuses the exact content assembled in build_report.py (same text, tables,
figures and CSV-derived numbers) and writes it as a .docx with real Word
headings, so the table of contents can be updated inside Word.
"""
from __future__ import annotations

import os
import re
import sys
from html.parser import HTMLParser

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_report as R  # noqa: E402  (builds R.story, does not write the PDF)
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph,  # noqa: E402
                                Preformatted, Spacer, Table)
from reportlab.platypus.tableofcontents import TableOfContents  # noqa: E402

OUTPUT = R.OUTPUT.replace(".pdf", ".docx")
BODY_FONT, HEAD_FONT, CODE_FONT = "Calibri", "Cambria", "Consolas"
ACCENT = RGBColor(0x25, 0x7D, 0xE0)
INK = RGBColor(0x1F, 0x1F, 0x1F)
GREY = RGBColor(0x55, 0x55, 0x55)
TEXT_W = Cm(21.0 - 2 * 2.3)


# ---------------------------------------------------------------- inline markup
class Runs(HTMLParser):
    """Turn ReportLab mini-markup (<b>, <i>, <sub>, <super>, <font face>, <br/>) into runs."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.stack = [], []

    def handle_starttag(self, tag, attrs):
        if tag == "br":
            self.out.append(("\n", {}))
            return
        a = dict(attrs)
        self.stack.append((tag, a))

    def handle_endtag(self, tag):
        for k in range(len(self.stack) - 1, -1, -1):
            if self.stack[k][0] == tag:
                del self.stack[k]
                break

    def handle_data(self, data):
        fmt = {}
        for tag, a in self.stack:
            if tag == "b":
                fmt["bold"] = True
            elif tag == "i":
                fmt["italic"] = True
            elif tag == "sub":
                fmt["sub"] = True
            elif tag == "super":
                fmt["sup"] = True
            elif tag == "font" and a.get("face") == "DVM":
                fmt["code"] = True
        self.out.append((data, fmt))


def add_runs(par, markup, base=None):
    base = base or {}
    parser = Runs()
    parser.feed(markup)
    for text, fmt in parser.out:
        if text == "\n":
            par.add_run().add_break()
            continue
        text = re.sub(r"\s+", " ", text)
        f = {**base, **fmt}
        r = par.add_run(text)
        r.bold = f.get("bold") or None
        r.italic = f.get("italic") or None
        if f.get("sub"):
            r.font.subscript = True
        if f.get("sup"):
            r.font.superscript = True
        if f.get("code"):
            r.font.name = CODE_FONT
            r.font.size = Pt(9.5)
        if "size" in f:
            r.font.size = Pt(f["size"])
        if "color" in f:
            r.font.color.rgb = f["color"]
        if "font" in f:
            r.font.name = f["font"]


def add_field(par, instr, placeholder=""):
    """Insert a Word field (PAGE, TOC …)."""
    r = par.add_run()
    b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin"); r._r.append(b)
    r = par.add_run()
    t = OxmlElement("w:instrText"); t.set(qn("xml:space"), "preserve"); t.text = instr; r._r.append(t)
    r = par.add_run()
    s = OxmlElement("w:fldChar"); s.set(qn("w:fldCharType"), "separate"); r._r.append(s)
    par.add_run(placeholder)
    r = par.add_run()
    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end"); r._r.append(e)


def shade(cell_or_par_pr, hex_fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hex_fill)
    cell_or_par_pr.append(shd)


def border_bottom(par, color="1F1F1F", sz=6):
    pPr = par._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    b.set(qn("w:val"), "single"); b.set(qn("w:sz"), str(sz)); b.set(qn("w:space"), "1")
    b.set(qn("w:color"), color)
    bdr.append(b)
    pPr.append(bdr)


# ---------------------------------------------------------------- document setup
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
for side in ("left_margin", "right_margin"):
    setattr(sec, side, Cm(2.3))
sec.top_margin = sec.bottom_margin = Cm(2.2)
sec.different_first_page_header_footer = True

st = doc.styles
normal = st["Normal"]
normal.font.name = BODY_FONT
normal.font.size = Pt(11)
normal.font.color.rgb = INK
normal.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.15
for name, size, color, before, after in [("Heading 1", 16, ACCENT, 18, 8),
                                         ("Heading 2", 12.5, INK, 10, 4)]:
    h = st[name]
    h.font.name = HEAD_FONT
    h.font.size = Pt(size)
    h.font.bold = True
    h.font.color.rgb = color
    rf = h.element.rPr.rFonts
    for att in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rf.get(qn(att)) is not None:
            del rf.attrib[qn(att)]
    rf.set(qn("w:ascii"), HEAD_FONT); rf.set(qn("w:hAnsi"), HEAD_FONT)
    h.paragraph_format.space_before = Pt(before)
    h.paragraph_format.space_after = Pt(after)
    h.paragraph_format.keep_with_next = True
cap = st["Caption"]
cap.font.name = BODY_FONT; cap.font.size = Pt(9); cap.font.italic = True
cap.font.bold = False; cap.font.color.rgb = GREY

# footer with page number (not on the title page)
fp = sec.footer.paragraphs[0]
fp.text = ""
add_runs(fp, "Advanced Algorithms M1 — TSP &amp; MST — " + R.STUDENT_NAME,
         {"size": 8, "color": GREY})
fp.add_run("\t")
tab_stops = fp.paragraph_format.tab_stops
tab_stops.add_tab_stop(Inches(3.25), WD_TAB_ALIGNMENT.CLEAR)    # drop the Footer style's centre tab
tab_stops.add_tab_stop(Inches(6.5), WD_TAB_ALIGNMENT.CLEAR)   # and its right tab
tab_stops.add_tab_stop(TEXT_W, WD_TAB_ALIGNMENT.RIGHT)
add_field(fp, "PAGE", "1")
for r in fp.runs[-4:]:
    r.font.size = Pt(8); r.font.color.rgb = GREY

# ask Word to refresh the TOC field when the file is opened
settings = doc.settings.element
upd = OxmlElement("w:updateFields"); upd.set(qn("w:val"), "true"); settings.append(upd)


# ---------------------------------------------------------------- flowable conversion
def para_style(p):
    return p.style.name


TITLE_SIZES = {"t0": (12, False, INK), "t1": (11, False, INK), "t2": (13, False, ACCENT),
               "t3": (20, True, INK), "t4": (11, False, GREY), "t5": (11.5, False, INK),
               "t6": (11.5, False, INK), "t7": (11.5, False, INK)}
last_was_pagebreak = False


def emit_paragraph(fl):
    s = para_style(fl)
    text = fl.text
    if s in ("h1", "h2"):
        doc.add_heading("", level=1 if s == "h1" else 2)
        add_runs(doc.paragraphs[-1], text)
        return
    if s in TITLE_SIZES:
        size, bold, color = TITLE_SIZES[s]
        par = doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        base = {"size": size, "color": color}
        if bold:
            base.update(bold=True, font=HEAD_FONT)
        if s == "t4":
            base["italic"] = True
        add_runs(par, text, base)
        return
    if s == "cap":
        par = doc.add_paragraph(style="Caption")
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if fl.getPlainText().startswith("Table"):
            par.paragraph_format.keep_with_next = True
        add_runs(par, text)
        return
    if s == "math":
        par = doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_runs(par, text, {"font": "Cambria Math"})
        return
    if s == "ref":
        par = doc.add_paragraph()
        par.paragraph_format.left_indent = Cm(0.8)
        par.paragraph_format.first_line_indent = Cm(-0.8)
        add_runs(par, text, {"size": 10})
        return
    if getattr(fl, "bulletText", None) or s == "bul":
        par = doc.add_paragraph(style="List Bullet")
        par.paragraph_format.space_after = Pt(3)
        add_runs(par, text)
        return
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    add_runs(par, text)


def emit_code(fl):
    lines = fl.lines
    for k, line in enumerate(lines):
        par = doc.add_paragraph()
        pf = par.paragraph_format
        pf.space_before = Pt(4) if k == 0 else Pt(0)
        pf.space_after = Pt(8) if k == len(lines) - 1 else Pt(0)
        pf.line_spacing = 1.0
        pf.left_indent = Cm(0.3)
        pf.keep_with_next = k < len(lines) - 1 and len(lines) < 30
        shade(par._p.get_or_add_pPr(), "F3F4F6")
        r = par.add_run(line if line else " ")
        r.font.name = CODE_FONT
        r.font.size = Pt(8.5)


def emit_image(fl):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.keep_with_next = True
    width_cm = fl.drawWidth / 28.3465
    par.add_run().add_picture(fl.filename, width=Cm(min(width_cm, 16.0)))


def emit_table(fl):
    rows = fl._cellvalues
    ncol = len(rows[0])
    t = doc.add_table(rows=len(rows), cols=ncol)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    widths = fl._colWidths if all(w for w in fl._colWidths) else None
    NUM = r"[\d.,\s/%–-]+(ms|m|km)?"

    def txt(v):
        return v.text if isinstance(v, Paragraph) else str(v)
    right_col = [j >= 1 and sum(bool(re.fullmatch(NUM, txt(r[j]).strip() or "x")) for r in rows[1:])
                 > (len(rows) - 1) / 2 for j in range(ncol)]
    if widths:
        t.autofit = False
        tblPr0 = t._tbl.tblPr
        lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tblPr0.append(lay)
        for j, col in enumerate(t.columns):
            col.width = Cm(widths[j] / 28.3465)
        for j, gc in enumerate(t._tbl.tblGrid.findall(qn("w:gridCol"))):
            gc.set(qn("w:w"), str(int(widths[j] / 28.3465 * 567)))
    for i, row in enumerate(rows):
        trPr = t.rows[i]._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit"); trPr.append(cs)
        if i == 0:
            th = OxmlElement("w:tblHeader"); trPr.append(th)
        for j, val in enumerate(row):
            cell = t.cell(i, j)
            text = val.text if isinstance(val, Paragraph) else str(val)
            par = cell.paragraphs[0]
            par.paragraph_format.space_after = Pt(0)
            par.paragraph_format.keep_with_next = i < len(rows) - 1 and len(rows) <= 20
            if right_col[j]:
                par.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            add_runs(par, text, {"size": 9, "bold": i == 0})
            if widths:
                cell.width = Cm(widths[j] / 28.3465)
            tcPr = cell._tc.get_or_add_tcPr()
            if i == 0:
                shade(tcPr, "E8EEF7")
            elif i % 2 == 0:
                shade(tcPr, "F6F8FB")
    # light horizontal borders only
    tblPr = t._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge, val in [("top", "single"), ("bottom", "single"), ("insideH", "single"),
                      ("left", "nil"), ("right", "nil"), ("insideV", "nil")]:
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), val)
        if val != "nil":
            e.set(qn("w:sz"), "4"); e.set(qn("w:color"), "BFBFBF")
        borders.append(e)
    tblPr.append(borders)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


TOC_PAGES = {}   # heading text -> page number, filled by the second pass


def heading_list():
    out = []
    for fl in R.story:
        items = fl._content if isinstance(fl, KeepTogether) else [fl]
        for it in items:
            if isinstance(it, Paragraph) and it.style.name in ("h1", "h2"):
                out.append((1 if it.style.name == "h1" else 2, it.getPlainText()))
    return out


def emit_toc():
    """TOC field whose cached result already lists the headings (with page numbers when
    known). Word refreshes it on opening (updateFields) or via right-click > Update Field."""
    entries = [h for h in heading_list() if h[1] not in ("Table of Contents", "Abstract")]
    first = True
    for k, (lvl, text) in enumerate(entries):
        par = doc.add_paragraph()
        pf = par.paragraph_format
        pf.space_after = Pt(2)
        pf.left_indent = Cm(0 if lvl == 1 else 0.6)
        pf.tab_stops.add_tab_stop(TEXT_W, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        if first:
            r = par.add_run()
            b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin"); r._r.append(b)
            r = par.add_run()
            t = OxmlElement("w:instrText"); t.set(qn("xml:space"), "preserve")
            t.text = 'TOC \\o "1-2" \\h \\z \\u'; r._r.append(t)
            r = par.add_run()
            sep = OxmlElement("w:fldChar"); sep.set(qn("w:fldCharType"), "separate"); r._r.append(sep)
            first = False
        r = par.add_run(text)
        r.bold = lvl == 1
        r.font.size = Pt(10.5 if lvl == 1 else 10)
        r = par.add_run("\t" + str(TOC_PAGES.get(text, "")))
        r.font.size = Pt(10.5 if lvl == 1 else 10)
        if k == len(entries) - 1:
            r = par.add_run()
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end"); r._r.append(e)


def emit(fl):
    global last_was_pagebreak
    if isinstance(fl, KeepTogether):
        for sub in fl._content:
            emit(sub)
        return
    last_was_pagebreak = False
    if isinstance(fl, PageBreak):
        doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        last_was_pagebreak = True
    elif isinstance(fl, TableOfContents):
        emit_toc()
    elif isinstance(fl, Preformatted):
        emit_code(fl)
    elif isinstance(fl, Paragraph):
        emit_paragraph(fl)
    elif isinstance(fl, Image):
        emit_image(fl)
    elif isinstance(fl, Table):
        emit_table(fl)
    elif isinstance(fl, Spacer):
        if fl.height > 20:
            sp = doc.add_paragraph()
            sp.paragraph_format.space_after = Pt(fl.height * 0.6)


def build():
    body = doc.element.body
    for p in list(body.iterchildren(qn("w:p"))) + list(body.iterchildren(qn("w:tbl"))):
        body.remove(p)
    for fl in R.story:
        emit(fl)
    doc.core_properties.title = "TSP (factorial complexity) and MST — Advanced Algorithms M1"
    doc.core_properties.author = R.STUDENT_NAME
    doc.save(OUTPUT)


def find_pages():
    """Render once with LibreOffice (if installed) to learn on which page each heading lands."""
    import shutil
    import subprocess
    import tempfile
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    helper = os.environ.get("SOFFICE_HELPER")
    if not (soffice or helper):
        return {}
    tmp = tempfile.mkdtemp()
    cmd = ([sys.executable, helper] if helper else [soffice]) + [
        "--headless", "--convert-to", "pdf", "--outdir", tmp, OUTPUT]
    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=180)
        from pypdf import PdfReader
        pdf = os.path.join(tmp, os.path.basename(OUTPUT).replace(".docx", ".pdf"))
        pages = [re.sub(r"\s+", " ", pg.extract_text() or "") for pg in PdfReader(pdf).pages]
    except Exception as exc:  # noqa: BLE001
        print("  (page numbers for the TOC skipped:", exc, ")")
        return {}
    found = {}
    for _, text in heading_list():
        key = re.sub(r"\s+", " ", text)
        for i, pg in enumerate(pages[2:], start=3):  # skip title page and TOC page
            if key in pg:
                found[text] = i
                break
    return found


build()
TOC_PAGES.update(find_pages())
if TOC_PAGES:
    build()   # second pass: TOC now shows page numbers
print("wrote", OUTPUT)
