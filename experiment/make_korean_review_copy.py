"""Korean review copy: a report_ko.md (markdown subset) -> docx. Usage: 72_make_korean_docx.py <run dir>"""
import re, sys, os
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image

FONT = "Malgun Gothic"
run_dir = sys.argv[1]
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lines = open(os.path.join(run_dir, "report_ko.md"), encoding="utf-8").read().split("\n")

doc = Document()
st = doc.styles["Normal"]; st.font.name = FONT; st.font.size = Pt(10.5)
st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
st.paragraph_format.space_after = Pt(6); st.paragraph_format.line_spacing = 1.15
for s in doc.sections:
    s.left_margin = s.right_margin = Inches(0.9); s.top_margin = s.bottom_margin = Inches(0.8)

def runs(p, text, size=None, color=None, sup=True):
    pat = r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|\[\d+(?:,\d+)*\])" if sup else r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)"
    for part in re.split(pat, text):
        if not part: continue
        b = i = False
        if sup and re.fullmatch(r"\[\d+(?:,\d+)*\]", part):   # citation number: small superscript
            r = p.add_run(part); r.font.superscript = True
            r.font.name = FONT; r._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
            if size: r.font.size = Pt(size)
            if color: r.font.color.rgb = color
            continue
        if part.startswith("**"): part, b = part[2:-2], True
        elif part.startswith("*") and len(part) > 2: part, i = part[1:-1], True
        elif part.startswith("`"): part = part[1:-1]
        r = p.add_run(part); r.bold = b; r.italic = i
        r.font.name = FONT; r._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        if size: r.font.size = Pt(size)
        if color: r.font.color.rgb = color

def shade(cell, hexcol):
    tcPr = cell._tc.get_or_add_tcPr(); sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"); sh.set(qn("w:fill"), hexcol); tcPr.append(sh)

def para(text, **kw):
    p = doc.add_paragraph(); runs(p, text, **kw); return p

p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
runs(p, "**서로 다른 두 물질군의 신경독성 공유 표적: 규제 대상 중추신경억제제와 가정용 살충제의 다중 데이터베이스 분석, 혼합독성과 개인차**", size=16, color=RGBColor(0x1F,0x4E,0x79))
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
runs(p, "학번 20251266 | Yebin Choi", size=11)

def table(rows):
    t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Table Grid"
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            c = t.cell(ri, ci); c.text = ""
            pp = c.paragraphs[0]; pp.paragraph_format.space_after = Pt(2)
            if ri == 0:
                runs(pp, "**"+val+"**", size=9.5, color=RGBColor(255,255,255)); shade(c, "1F4E79")
            else:
                runs(pp, val, size=9)
                if ri % 2 == 0: shade(c, "F2F5F9")
                if ci == 0 and val in ("찬성", "반대"):
                    shade(c, "D5ECD9" if val == "찬성" else "F6D5D5")
        rp = t.rows[ri]._tr.get_or_add_trPr(); cs = OxmlElement("w:cantSplit"); rp.append(cs)
    if True:
        th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); t.rows[0]._tr.get_or_add_trPr().append(th)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

i, in_ref = 0, False
while i < len(lines):
    ln = lines[i]
    if ln.startswith("|"):
        rows = []
        while i < len(lines) and lines[i].startswith("|"):
            cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            if not all(re.fullmatch(r"-+", c) for c in cells): rows.append(cells)
            i += 1
        table(rows); continue
    m = re.match(r"!\[(.*?)\]\((.*?)\)", ln)
    if m:
        path = os.path.join(root, m.group(2))
        w, h = Image.open(path).size
        cap = 5.6 if ("F13" in path or "F2_" in path) else 4.4 if "F5_" in path else 2.9
        wi = min(6.2, cap / (h / w)); doc.add_picture(path, width=Inches(wi))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        doc.paragraphs[-1].paragraph_format.keep_with_next = True
        cp = doc.add_paragraph(); cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        runs(cp, "*" + m.group(1) + "*", size=9, color=RGBColor(0x55,0x55,0x55)); i += 1; continue
    if ln.startswith("### ") or ln.startswith("## "):
        txt = ln.lstrip("#").strip()
        if txt == "참고문헌": in_ref = True
        p = doc.add_paragraph(); p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_before = Pt(8)
        runs(p, "**"+txt+"**", size=12.5 if ln.startswith("###") else 11.5, color=RGBColor(0x1F,0x4E,0x79))
    elif ln.strip():
        if in_ref and re.match(r"\[\d+\] ", ln): para(ln, size=8.5, sup=False)
        else:
            p = para(ln)
            if ln.startswith("**표"): p.paragraph_format.keep_with_next = True
    i += 1
out = os.path.join(run_dir, "datamining_report_ko.docx"); doc.save(out); print("saved", out)
