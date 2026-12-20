# -*- coding: utf-8 -*-
"""
Report markdown -> .docx, using python-docx alone (no Word, no pywin32).

Usage (from the skill folder):
    python scripts/make_docx.py <report.md> <output.docx>

This carries the typesetting rules of scripts/70_render_report.py over to
python-docx alone. What Word COM used to do - counting pages, saving a PDF -
is not done here. See "Differences from COM" below.

What it does
  * Lifts ## / ### headings to Word Heading 2 / 3.
  * ![](report/figures/Fn_*.png) line -> the figure (fitted to the body width)
    plus a "Figure N. Title" caption. The title comes from
    inputs/figure_manifest.json; the number follows order of appearance.
  * A **Tn: Title** placeholder line -> the table (read straight from the CSV)
    plus a "Table N. Title" caption. A shorter CSV in tables_display/ is used
    when one exists. The placeholder line itself is not kept in the output.
  * "(key)" in the body -> superscript [n]. This is 70_render_report.py's
    number_citations carried over unchanged, so the numbering follows the
    order of the reference list rather than order of first appearance; the
    reference entries are renumbered as "[n] entry".
  * **bold**, *italic*, `code`, paragraphs and the title block.

Differences from COM (things python-docx cannot do)
  * No page count (ComputeStatistics) and no PDF save. The page count can only
    be known once Word itself opens the document.
  * Table column widths are computed in advance from character counts rather
    than by Word's autofit (the same calculation 70 uses, but Word may shift
    it slightly when it lays the document out again).
  * 70's long caption for T1 alone (_LONG_CAPTION) was specific to that
    project and is not carried over. The caption here is always the
    manifest's title.
"""
import csv
import io
import json
import os
import re
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
INPUTS = os.path.join(SKILL, "inputs")

# The title block. A "# Title" line in the report markdown takes precedence
# over these values.
REPORT_TITLE = ("Shared Neurotoxicity Targets Between Scheduled CNS Depressants "
                "and Household Insecticides: A Multi-Database Analysis of Mixture "
                "Toxicity and Individual Differences")
REPORT_AUTHOR = "Student ID 20251266 | Yebin Choi"

BODY_W = 6.2      # ceiling on a figure's width, in inches
MAX_FIG_H = 2.9   # default ceiling on one figure's height, in inches
TEXT_W = 6.7      # the body width 70 uses: with the 0.9 margins actually set, the body is 6.7 (Letter 8.5 - 1.8)


# ------------------------- manifests and paths -------------------------
def _load(name):
    with io.open(os.path.join(INPUTS, name), encoding="utf-8") as fh:
        return json.load(fh)


def _find_root(md_path):
    """Find the project root where the report/figures/... the report points at
    actually exists. Candidates, in order: two levels above the skill
    (final/), the current folder, and the markdown file's own ancestors."""
    cands = [os.path.dirname(os.path.dirname(SKILL)), os.getcwd()]
    d = os.path.dirname(os.path.abspath(md_path))
    for _ in range(5):
        cands.append(d)
        d = os.path.dirname(d)
    for c in cands:
        if os.path.isdir(os.path.join(c, "report", "figures")):
            return c
    return cands[0]


# ------------- citation numbering (70's number_citations, ported) -------------
def _ref_map(md):
    tail = re.split(r"^#+\s*References\s*$", md, maxsplit=1, flags=re.M | re.I)
    refs = {}
    if len(tail) == 2:
        for m in re.finditer(r"^- \*\*\((.+?)\)\*\*\s+(.+)$", tail[1], re.M):
            refs[m.group(1)] = re.sub(r"\*+", "", m.group(2)).strip()
    return refs


def _split_keys(inner, refs):
    """A key can itself contain a comma, so split on ';' first and then match
    the longest keys before the shorter ones."""
    out = []
    for piece in inner.split(";"):
        rest = piece.strip()
        while rest:
            hit = next((k for k in sorted(refs, key=len, reverse=True)
                        if rest == k or rest.startswith(k + ",")), None)
            if hit is None:
                return None
            out.append(hit)
            rest = rest[len(hit):].lstrip(", ").strip()
    return out or None


def number_citations(md):
    """Body "(key)" -> the bracket marker, reference line -> "[n] entry". The
    numbering follows the order of the reference list.
    Returns: (the rewritten markdown, how many entries were numbered, the
    parenthesised spans that could not be matched to a key)."""
    refs = _ref_map(md)
    if not refs:
        return md, 0, []
    parts = re.split(r"(^#+\s*References\s*$)", md, maxsplit=1, flags=re.M | re.I)
    if len(parts) != 3:
        return md, 0, []
    head, title, tail = parts
    order = [m.group(1) for m in re.finditer(r"^- \*\*\((.+?)\)\*\*", tail, re.M)]
    num = {k: i + 1 for i, k in enumerate(order)}
    miss = []

    def rep(m):
        keys = _split_keys(m.group(2), refs)
        if not keys:
            if any(k.split(",")[0] in m.group(2) for k in refs):
                miss.append(m.group(0).strip())
            return m.group(0)
        return "\u27e6%s\u27e7" % ",".join(str(n) for n in sorted(num[k] for k in keys))

    head = re.sub(r"( ?)\(([^()]*)\)", rep, head)
    tail = re.sub(r"^- \*\*\((.+?)\)\*\*\s+",
                  lambda m: "[%d] " % num[m.group(1)], tail, flags=re.M)
    return head + title + tail, len(order), miss


# ------------------------- inline formatting -------------------------
INLINE = re.compile(r"(\*\*.+?\*\*|\*[^*]+?\*|`[^`]+?`)")
CITE = re.compile(r"(\u27e6[^\u27e7]*\u27e7)")
IMG = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")


def _emit(p, text, bold=False, italic=False, code=False):
    """Write a citation marker as a superscript [n] at 8pt and everything else
    as ordinary text, so that a citation sitting inside bold text is handled
    too."""
    for seg in CITE.split(text):
        if not seg:
            continue
        if seg.startswith("\u27e6"):
            r = p.add_run("[%s]" % seg[1:-1])
            r.font.superscript = True
            r.font.size = Pt(8)
            continue
        r = p.add_run(seg)
        r.bold = bold or None
        r.italic = italic or None
        if code:
            r.font.name = "Consolas"
            r.font.size = Pt(10)


def add_rich(p, text):
    """Handle **bold**, *italic* and `code`, and nothing else."""
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            _emit(p, part[2:-2], bold=True)
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            _emit(p, part[1:-1], italic=True)
        elif part.startswith("`") and part.endswith("`"):
            _emit(p, part[1:-1], code=True)
        else:
            _emit(p, part)


def add_caption(doc, text, width_in=None):
    """Italic, 9.5pt, grey, left aligned. When the figure is narrower than the
    body, indent both sides so the caption lines up with the figure.
    (70 formats an ordinary paragraph directly rather than using Word's
    'Caption' style, and this does the same, to match it.)"""
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.italic = True
    r.font.size = Pt(9.5)
    r.font.color.rgb = RGBColor(0x44, 0x44, 0x44)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(10)
    if width_in:
        pad = max(0.0, (TEXT_W - width_in) / 2.0)
        p.paragraph_format.left_indent = Inches(pad)
        p.paragraph_format.right_indent = Inches(pad)
    return p


# ------------------------- tables -------------------------
def _shade(cell, hex_):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_)
    tcPr.append(shd)


def add_table(doc, csv_path, caption, max_rows=60, max_chars=150):
    # Use the shortened report table in tables_display/ when one exists.
    disp = os.path.join(os.path.dirname(os.path.dirname(csv_path)),
                        "tables_display", os.path.basename(csv_path))
    shown = os.path.exists(disp)
    with open(disp if shown else csv_path, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.reader(fh))
    if not rows:
        return 0
    head, body = rows[0], rows[1:max_rows + 1]
    t = doc.add_table(rows=1, cols=len(head))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER

    fs = 10 if shown else 9
    for i, h in enumerate(head):
        c = t.rows[0].cells[i]
        c.text = h.replace("_", " ")
        _shade(c, "1F4E79")
        for p in c.paragraphs:
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            for r in p.runs:
                r.bold = True
                r.font.size = Pt(fs)
                r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for n_, row in enumerate(body):
        cells = t.add_row().cells
        for i, v in enumerate(row[:len(head)]):
            v = str(v)
            cells[i].text = (v[:max_chars] + "...") if len(v) > max_chars else v
            fa = v in ("For", "Against") and i == 0      # the for/against column is shaded differently
            if fa:
                _shade(cells[i], "D5ECD9" if v == "For" else "F6D5D5")
            elif n_ % 2 == 1:
                _shade(cells[i], "F2F5F9")
            for p in cells[i].paragraphs:
                p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.space_before = Pt(2)
                for r in p.runs:
                    r.font.size = Pt(fs - 0.5)
                    if fa:
                        r.bold = True

    # Column widths: a short column gets only as much as its longest
    # unbreakable token needs, and the width left over is shared out among the
    # long columns.
    CH, PAD = 0.075, 0.14

    def _token(text):
        parts = [w for w in re.split(r"[\s/]+", str(text)) if w]
        return max([len(w) for w in parts] or [1])

    hard, want = [], []
    for i in range(len(head)):
        cs = [str(head[i])] + [str(r[i]) for r in body if i < len(r)]
        hard.append(min(max(_token(c) for c in cs) * CH + PAD, 1.5))
        want.append(max(len(c) for c in cs) * CH + PAD)
    span = TEXT_W - 0.06 * len(head)
    widths = list(hard)
    slack = span - sum(widths)
    if slack > 0:
        extra = [max(0.0, want[i] - hard[i]) for i in range(len(head))]
        tot = sum(extra)
        if tot > 0:
            widths = [hard[i] + slack * extra[i] / tot for i in range(len(head))]
    else:
        sc = span / float(sum(widths))
        widths = [max(0.3, w * sc) for w in widths]

    # Repeat the header row and keep a row from splitting across a page break.
    # Only a small table, eight rows or fewer, is held together on one page.
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    th.set(qn("w:val"), "true")
    trPr.append(th)
    for ri, row_ in enumerate(t.rows):
        cs_ = OxmlElement("w:cantSplit")
        cs_.set(qn("w:val"), "true")
        row_._tr.get_or_add_trPr().append(cs_)
        if len(t.rows) <= 8 and ri < len(t.rows) - 1:
            for c_ in row_.cells:
                for p_ in c_.paragraphs:
                    p_.paragraph_format.keep_with_next = True
    t.autofit = False
    for i, w in enumerate(widths):
        for row_ in t.rows:
            row_.cells[i].width = Inches(w)
    cap = caption + ("  (%d of %d rows shown)" % (len(body), len(rows) - 1)
                     if len(rows) - 1 > len(body) else "")
    add_caption(doc, cap)
    return len(body)


# ------------------------- the body -------------------------
def main(argv):
    if len(argv) != 3:
        print("usage: make_docx.py <report.md> <output.docx>")
        return 2
    src, out = os.path.abspath(argv[1]), os.path.abspath(argv[2])
    if not os.path.exists(src):
        print("report.md not found: %s" % src)
        return 1
    root = _find_root(src)
    md = open(src, encoding="utf-8").read()

    fig_man = _load("figure_manifest.json")["figures"]
    tab_man = _load("table_manifest.json")["tables"]
    fig_title = {os.path.basename(f["file"]): f["title"].rstrip(".") for f in fig_man}
    tab_by_num = {t["number"][1:]: t for t in tab_man}       # "1" -> the table's manifest entry

    md, n_cite, cite_miss = number_citations(md)

    # Renumber the tables by order of appearance: the order of the `**T6: ...`
    # placeholders is the order the tables are laid out in.
    t_order = [m.group(1) for m in re.finditer(r"^\*\*\s*T(\d+)\b", md, re.M)]
    t_renum = {o: str(i + 1) for i, o in enumerate(t_order)}
    # Figures are renumbered the same way, by the order of the image lines.
    f_order, seen = [], set()
    in_code = False
    for raw in md.split("\n"):
        if raw.strip().startswith("```"):
            in_code = not in_code
            continue
        mm = None if in_code else IMG.search(raw)
        if mm:
            mo = re.search(r"F(\d+)", os.path.basename(mm.group(2).strip()))
            if mo and mo.group(1) not in seen:
                seen.add(mo.group(1))
                f_order.append(mo.group(1))
    f_renum = {o: str(i + 1) for i, o in enumerate(f_order)}

    def renumber(text):
        # Rewrite "T6"/"Table 6" and "F2"/"Figure 2" in the body to the new
        # numbers. An image path is left alone: the lookbehind refuses a match
        # that follows a slash, so a renumbered path would no longer name a
        # file that exists and the figure would vanish from the document.
        text = re.sub(r"(?<![/\w])(Table\s+|T)(\d+)\b(?!\w)",
                      lambda m: "Table " + t_renum.get(m.group(2), m.group(2)), text)
        text = re.sub(r"(?<![/\w])(Figure\s+F?|F)(\d+)\b(?!\w)",
                      lambda m: "Figure " + f_renum.get(m.group(2), m.group(2)), text)
        return text

    # Placeholder lines and image lines are kept out of renumber, because the
    # table or figure they stand for is found by its original number.
    md = "\n".join(
        ln if (re.match(r"^\*\*\s*T\d", ln) or IMG.search(ln)) else renumber(ln)
        for ln in md.split("\n"))

    doc = Document()
    # Set the heading and caption styles to black - Word's default navy
    # carries no information - and remove the underline.
    for name in ("Heading 1", "Heading 2", "Heading 3", "Heading 4", "Caption",
                 "Title", "Subtitle"):
        try:
            stl = doc.styles[name]
        except KeyError:
            continue
        stl.font.color.rgb = RGBColor(0, 0, 0)
        stl.font.underline = False
        pr = stl.element.get_or_add_pPr()
        for tag in ("w:pBdr", "w:shd"):
            el = pr.find(qn(tag))
            if el is not None:
                pr.remove(el)
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(11)
    st.paragraph_format.space_after = Pt(6)
    st.paragraph_format.line_spacing = 1.12
    for s in doc.sections:
        s.left_margin = s.right_margin = Inches(0.9)
        s.top_margin = s.bottom_margin = Inches(0.8)

    # The title block
    m_t = re.match(r"^#\s+(.+)$", md.lstrip("\ufeff"), re.M)
    title = m_t.group(1).strip() if m_t else REPORT_TITLE
    tp = doc.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.space_after = Pt(4)
    r = tp.add_run(title)
    r.bold = True
    r.font.size = Pt(17)
    r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
    ap = doc.add_paragraph()
    ap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    ap.paragraph_format.space_after = Pt(10)
    r = ap.add_run(REPORT_AUTHOR)
    r.font.size = Pt(11)

    figs_in = tables_in = 0
    skipped = []
    in_code = False
    for raw in md.split("\n"):
        line = raw.rstrip()
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if re.match(r"^#\s+", line) and m_t and line.strip() == "# " + title:
            continue                                   # the title block above already emitted this line

        # Figures
        m = IMG.search(line)
        if m:
            rel = m.group(2).strip()
            path = rel if os.path.isabs(rel) else os.path.join(root, rel)
            base = os.path.basename(path)
            if not os.path.exists(path):
                num = re.match(r"F(\d+)[_.]", base)      # on a wrong file name, recover the figure by its number
                if num:
                    for b in fig_title:
                        if re.match(r"F%s[_.]" % num.group(1), b):
                            path, base = os.path.join(root, "report", "figures", b), b
                            break
            if not os.path.exists(path):
                skipped.append(rel)
                continue
            with Image.open(path) as im:
                w_px, h_px = im.size
            ratio = h_px / float(w_px)
            cap_h = (5.6 if ("F13" in base or "F2_" in base)
                     else 4.4 if "F5_" in base else MAX_FIG_H)
            w_in = min(BODY_W, cap_h / ratio)
            doc.add_picture(path, width=Inches(w_in))
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            doc.paragraphs[-1].paragraph_format.keep_with_next = True
            fn = re.match(r"F(\d+)", base).group(1)
            cap = fig_title.get(base, m.group(1))
            add_caption(doc, "Figure %s. %s" % (f_renum.get(fn, fn), cap), width_in=w_in)
            figs_in += 1
            continue

        # Table placeholder: the line itself is dropped and the table is put
        # in its place. "**T3: ...**" is the proper form, but "**Table 3:
        # ...**" and a single title line with no bold marks are accepted as
        # well. Which table is meant is settled by the number, and losing a
        # whole table over one piece of formatting is much the worse outcome.
        # To avoid mistaking a body sentence for a table, only a title-shaped
        # line is accepted: it carries a colon, and it either closes its bold
        # marks or is short.
        mt = re.match(r"^\*\*\s*T(\d+)\b", line)
        if not mt:
            mt2 = re.match(r"^\s*(?:\*\*)?\s*(?:T|Table)\s*(\d+)\s*[:.]\s*(.+?)\s*$", line)
            if mt2 and (line.rstrip().endswith("**") or len(line.split()) <= 14):
                mt = mt2
        if mt:
            info = tab_by_num.get(mt.group(1))
            csv_path = os.path.join(root, info["file"]) if info else None
            if csv_path and os.path.exists(csv_path):
                new_n = t_renum.get(mt.group(1), mt.group(1))
                add_table(doc, csv_path, "Table %s. %s." % (new_n, info["title"].rstrip(".")))
                tables_in += 1
            else:
                skipped.append("T" + mt.group(1))
            continue
        if line.startswith("|"):
            continue                                   # markdown tables are dropped; a table comes only from a CSV

        if line.startswith("#"):
            lvl = len(line) - len(line.lstrip("#"))
            doc.add_heading(line.lstrip("#").strip(), level=min(lvl, 4))
            continue
        if re.match(r"^\s*[-*]\s+", line):
            p = doc.add_paragraph(style="List Bullet")
            add_rich(p, re.sub(r"^\s*[-*]\s+", "", line))
            continue
        if re.match(r"^\s*\d+\.\s+", line):
            p = doc.add_paragraph(style="List Number")
            add_rich(p, re.sub(r"^\s*\d+\.\s+", "", line))
            continue
        if not line.strip():
            continue
        add_rich(doc.add_paragraph(), line)

    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    doc.save(out)
    print("docx: %s" % out)
    print("figures %d | tables %d | citations %d%s" % (
        figs_in, tables_in, n_cite,
        (" | unmatched: " + "; ".join(cite_miss)) if cite_miss else ""))
    if skipped:
        print("!! not placed: %s" % ", ".join(skipped))
    if figs_in != len(fig_man):
        # A docx short a figure used to print this line and still report success, so a run
        # that lost a figure looked like a run that worked. The file is saved either way,
        # so it can be read, but the run says it failed.
        print("!! manifest has %d figures, placed %d" % (len(fig_man), figs_in))
        print("!! The document is short a figure. Find the section whose row in"
              " reference/01_placement.md names it, put the image line back, and build again.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
