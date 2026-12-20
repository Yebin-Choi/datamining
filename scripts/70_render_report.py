# -*- coding: utf-8 -*-
"""
S11, 보고서 마크다운을 .docx 로 렌더링한다. 가능하면 PDF 도 만든다.

과제 요구: 보고서는 docx 또는 pdf, 20쪽 이내, 영문.

하는 일
  * 제목/절 번호를 Word 의 Heading 1~3 으로 올린다 (목차를 만들 수 있게)
  * 그림을 본문 폭에 맞춰 넣고 캡션을 붙인다
  * T1,T2 는 CSV 에서 직접 읽어 Word 표로 넣는다, 마크다운 표를 거치지 않는다
    (거치면 숫자가 한 번 더 손을 타고, 그게 전사 오류가 들어오는 자리다)
  * 분량을 재서 logs/length_report.csv 에 적는다

PDF 는 Word 가 설치돼 있고 pywin32 가 있을 때만 만든다. 없으면 docx 만 내고
그 사실을 보고한다, 조용히 건너뛰지 않는다.
"""
import csv
from docx.oxml import OxmlElement
import io
import json
import os
import re
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from PIL import Image
from docx.shared import Inches, Pt, RGBColor

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
REPORT = os.path.join(PROJ, "report")
TAB = os.path.join(REPORT, "tables")
# 60_run_solar.py 가 report/report.md 에 쓴다(SKILL.md:105). 전에는
# report_draft.md 였고, 생성기만 고치고 **렌더러를 옛 경로에 두고 왔다.**
SRC = os.path.join(REPORT, "report.md")
# **제출 파일 이름은 과목명 영문 + _report 다.** 과목이 data mining 이므로
# `datamining_report.docx`. 확장자는 Word(.docx) 이고, pdf 는 Word 가 있을 때
# 덤으로 나오는 것이지 제출물이 아니다.
STEM = "datamining_report"
DOCX = os.path.join(REPORT, STEM + ".docx")
OUT = REPORT                 # 워드가 나갈 자리. 기본은 report/ 다.

# **한 회차를 그 회차 폴더에 렌더한다.**
#     python scripts/70_render_report.py --run experiment/report_runs/<이름>
# 소유자는 메모를 워드에 단다. 회차를 비교하려면 회차마다 워드가
# 있어야 하고, 비교하는 동안 report/ 의 최종본은 그대로 있어야 한다.
# 파일 이름은 회차 폴더 안에서도 같다 - 제출물 이름은 하나다(SKILL.md).
if "--run" in sys.argv:
    _i = sys.argv.index("--run")
    if _i + 1 >= len(sys.argv):
        sys.exit("--run 뒤에 회차 폴더 경로를 적어라")
    _d = os.path.abspath(sys.argv[_i + 1])
    SRC = os.path.join(_d, "report.md")
    OUT = _d
    DOCX = os.path.join(OUT, STEM + ".docx")
REPORT_TITLE = ("Shared Neurotoxicity Targets Between Scheduled CNS Depressants "
                "and Household Insecticides: A Multi-Database Analysis of Mixture "
                "Toxicity and Individual Differences")
REPORT_AUTHOR = "Student ID 20251266 | Yebin Choi"
BODY_W = 6.2          # 본문 폭(인치). 4.4 는 너무 좁다고 소유자가 지적했다. 분량을 줄여 쪽수에
                      # 않고 쪽수를 줄이는 유일한 지렉대다. 소유자가 그림을 지키라고 했다.
# 폭만 맞추면 세로로 긴 그림이 한 쪽을 거의 다 먹는다. F10 은 5.9인치,
# F4 는 5.5인치였고 13장이 20쪽 중 6쪽을 차지했다. 높이에 상한을 두고
# 폭을 거기 맞춘다. 가로로 넓고 납작한 그림은 그대로 본문 폭을 쓴다.
MAX_FIG_H = 2.9       # 그림 한 장의 최대 높이(인치)
TEXT_W = 6.7          # 여백을 뻐 본문 폭(인치). 여백 0.5 기준

# 표 캡션은 **표 매니페스트에서 만든다**. 손으로 적은 dict 에 T1·T2 만 있었고,
# 배치 루프와 부록 보강이 둘 다 이 dict 를 돌기 때문에 T3·T4·T5 는 어느 쪽으로도
# 들어가지 못했다 - 초안이 마크다운 표로 적어 두면 아래에서 버려지기까지 했다.
# 매니페스트가 다섯 표의 권위이므로 거기서 읽고, 길게 적어 둔 T1·T2 캡션만 덮어쓴다.
_MANIFEST = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "skill", "neuro-mixture-toxicity-report", "inputs", "table_manifest.json")

_LONG_CAPTION = {
    "T1_data_sources.csv":
        "Table 1. The 20 external sources that carry evidence, by data type, with the "
        "number of "
        "access routes and the question each answered. Per-file provenance is in "
        "data/_manifest.csv.",
    "T2_verification.csv":
        "Table 2. Verification checks and their verdicts. The validation gate "
        "excluded one corrupted file from the evidence table.",
}


def _table_captions():
    out = {}
    with io.open(_MANIFEST, encoding="utf-8") as fh:
        man = json.load(fh)
    for t in man["tables"]:
        name = os.path.basename(t["file"])
        num = t["number"][1:]
        out[name] = _LONG_CAPTION.get(
            name, "Table %s. %s." % (num, t["title"].rstrip(".")))
    return out


TABLE_CAPTION = _table_captions()

_FIG_MANIFEST = os.path.join(os.path.dirname(_MANIFEST), "figure_manifest.json")
with io.open(_FIG_MANIFEST, encoding="utf-8") as _fh:
    FIG_N = len(json.load(_fh)["figures"])


def add_caption(doc, text, width_in=None):
    """width_in 을 주면 캡션을 그 폭에 맞춰 가운데에 앉힌다.

    그림에 높이 상한이 생기면서 폭이 좁아진 그림이 생겼다. 그림은 가운데
    정렬인데 캡션만 본문 전폭을 쓰면 둘이 어긋나 보인다. 캡션은 150~300자
    짜리 2~4줄이라 가운데정렬하면 줄끝이 들쭉날쭉해지므로, 폭을 그림에
    맞추고 글은 왼쪽으로 흘린다. 논문에서 쓰는 방식이다.
    """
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


# 보고서에 실을 때만 좁히는 표가 있다. CSV 는 전체 열을 그대로 두고
# - 등록부의 교차 검사가 그 열들을 읽는다 - 여기서만 골라 실는다.
# T1 은 여덟 열일 때 한 쪽을 넘겨슴고, 그 중 네 열은 F2 와 F4 가 이미
# 그림으로 보여준다. 그림이 못 보여주는 것은 어느 데이터베이스가 어떤
# 질문에 답했는가 이고, 보고서에는 그것만 싣는다.
SHOW_COLUMNS = {
    # 소유자: "데이터 파트에서는 꼭 데이터 수집한 출처, 방법과 규모를 적어야 함
    #  그렇다고 막 나열하지말고 웬만하면 table로 해결하기". 출처=database,
    # 방법=access routes + 물어본 질문, 규모=records + 실제 쓴 행수.
    # 이 다섯 열이 그 세 가지를 본문 한 줄 안 늘리고 표에서 끝낸다.
    "T1_data_sources.csv": ["database", "access routes",
                            "question it answered"],
}


def add_table(doc, csv_path, caption, max_rows=60, max_chars=150):
    # 보고서용 짧은 표가 있으면 그걸 쓴다 (report/tables_display/). 전체 표는
    # tables/ 에 그대로 있고 등록부가 읽는다. 소유자: "테이블 가독성 떨어짐".
    _disp = os.path.join(os.path.dirname(os.path.dirname(csv_path)),
                         "tables_display", os.path.basename(csv_path))
    _shown = os.path.exists(_disp)
    with open(_disp if _shown else csv_path, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.reader(fh))
    if not rows:
        return 0
    want = None if _shown else SHOW_COLUMNS.get(os.path.basename(csv_path))
    if want:
        keep = [rows[0].index(c) for c in want if c in rows[0]]
        if len(keep) == len(want):
            rows = [[r[i] for i in keep if i < len(r)] for r in rows]
    head, body = rows[0], rows[1:max_rows + 1]
    t = doc.add_table(rows=1, cols=len(head))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    def _shade(cell, hex_):
        tcPr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), hex_)
        tcPr.append(shd)

    fs = 10 if _shown else 9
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
            if v in ("For", "Against") and i == 0:
                _shade(cells[i], "D5ECD9" if v == "For" else "F6D5D5")
            elif n_ % 2 == 1:
                _shade(cells[i], "F2F5F9")
            for p in cells[i].paragraphs:
                p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.space_before = Pt(2)
                for r in p.runs:
                    r.font.size = Pt(fs - 0.5)
                    if v in ("For", "Against") and i == 0:
                        r.bold = True

    # **열 너비를 내용에 맞춰 나눈다.** 전에는 Word 자동맞춤에
    # 맡겨 두었고, 그러면 8열짜리 T1 에서 긴 문장 열이 좁게 잡혀
    # 한 칸이 여러 줄로 접히고, 표 하나가 한 쪽을 넘어갔다. 길이에
    # 비례해 나누면 접히는 줄이 줄고 표가 낮아진다.
    # **짧은 열은 제 내용만큼만 가지고, 남는 폭은 전부 긴 열에 준다.**
    # 전에는 모든 열에 최소 0.42인치를 깔고 내용 길이에 비례해 나눠 줬다.
    # T5 처럼 13열짜리에서는 roc_auc 같은 빈 열들이 그것만으로 5인치를
    # 먹어버려 정작 473자짜리 verdict 열은 좁은 채로 남고, 표가 세로로
    # 늘어난다. 열 하나가 반드시 차지해야 하는 폭은 줄바꿈이 안 되는
    # 가장 긴 토큰 하나뿐이다. 그만큼만 깔아 주고 나머지는 긴 열끼리 나눈다.
    CH = 0.075                        # 표 글자 한 칸의 폭(인치)
    PAD = 0.14                        # 양쪽 여백

    def _token(text):
        """줄바꿈으로 쪼개지지 않는 가장 긴 덩어리의 글자 수."""
        parts = [w for w in re.split(r"[\s/]+", str(text)) if w]
        return max([len(w) for w in parts] or [1])

    hard, want = [], []
    for i in range(len(head)):
        cells = [str(head[i])] + [str(r[i]) for r in body if i < len(r)]
        hard.append(min(max(_token(c) for c in cells) * CH + PAD, 1.5))
        want.append(max(len(c) for c in cells) * CH + PAD)

    span = TEXT_W - 0.06 * len(head)
    widths = list(hard)
    slack = span - sum(widths)
    if slack > 0:
        # 더 받고 싶은 만큼에 비례해 나눈다. 짧은 열은 want 가 이미
        # hard 에 닿아 있어 한 푸슸도 가져가지 않는다.
        extra = [max(0.0, want[i] - hard[i]) for i in range(len(head))]
        tot = sum(extra)
        if tot > 0:
            widths = [hard[i] + slack * extra[i] / tot for i in range(len(head))]
    else:
        # 반드시 차지해야 하는 폭만으로도 넘친다. 비례로 줄이되
        # 0.3인치 아래로는 내리지 않는다 - 그 아래는 읽힐 수 없다.
        sc = span / float(sum(widths))
        widths = [max(0.3, w * sc) for w in widths]
    # 머리글 반복, 행이 쪽 사이에서 갈라지지 않게, 작은 표는 한 쪽에 통째로
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
    for ri, row_ in enumerate(t.rows):
        cs = OxmlElement("w:cantSplit"); cs.set(qn("w:val"), "true")
        row_._tr.get_or_add_trPr().append(cs)
        # 한 쪽에 통째로 묶는 건 **작은 표만**이다. 2026-12-21 에 21 행까지
        # 묶었더니 T1(20 행)·T6(13 행)이 앞 쪽 아래를 3분의 1씩 비워 놓고
        # 통째로 넘어갔다. 머리글이 반복되고 행도 안 갈라지므로 큰 표는
        # 쪽을 넘어가도 읽힌다. 비는 자리가 더 나쁘다.
        if len(t.rows) <= 8 and ri < len(t.rows) - 1:
            for c_ in row_.cells:
                for p_ in c_.paragraphs:
                    p_.paragraph_format.keep_with_next = True
    t.autofit = False
    try:
        t.allow_autofit = False
    except Exception:
        pass
    for i, w in enumerate(widths):
        for row_ in t.rows:
            row_.cells[i].width = Inches(w)
    add_caption(doc, caption + ("  (%d of %d rows shown)" % (len(body), len(rows) - 1)
                                if len(rows) - 1 > len(body) else ""))
    return len(body)


INLINE = re.compile(r"(\*\*.+?\*\*|\*[^*]+?\*|`[^`]+?`)")


def add_rich(p, text):
    """**굵게** *기울임* `코드` 만 처리한다. 그 이상은 보고서에 필요 없다."""
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            p.add_run(part[2:-2]).bold = True
        elif part.startswith("*") and part.endswith("*"):
            p.add_run(part[1:-1]).italic = True
        elif part.startswith("`") and part.endswith("`"):
            r = p.add_run(part[1:-1])
            r.font.name = "Consolas"
            # 본문 안의 `코드` 스팬도 본문 글자다. 9pt 였는데 소유자의 제약은
            # **본문 10pt 하한**이고 면제되는 것은 캡션·표·그림 이름뿐이다.
            # 보고서가 백틱을 거의 안 쓰더라도 하한은 하한이다.
            r.font.size = Pt(10)
        else:
            # 인용 번호는 ⟦..⟧ 로 싸서 들어온다. 소유자 2026-12-21: "각주 그냥 맨
            # 밑에 달아... 번호만 본문에 [1] 이거만 달아놓으라고 작게."
            for seg in re.split(r"(\u27e6[^\u27e7]*\u27e7)", part):
                if not seg:
                    continue
                if seg.startswith("\u27e6"):
                    r = p.add_run("[%s]" % seg[1:-1])
                    r.font.superscript = True
                    r.font.size = Pt(8)
                else:
                    p.add_run(seg)


IMG = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")


def _ref_map(md):
    """report.md 의 `- **(key)** 전체 참고문헌` 줄에서 키 -> 각주 본문 표를 만든다.
    하드코딩 목록이 아니라 그 회차 폴더의 report.md 에서 읽는다."""
    tail = re.split(r"^#+\s*References\s*$", md, maxsplit=1, flags=re.M | re.I)
    refs = {}
    if len(tail) == 2:
        for m in re.finditer(r"^- \*\*\((.+?)\)\*\*\s+(.+)$", tail[1], re.M):
            txt = re.sub(r"\*+", "", m.group(2)).strip()   # 마크다운 굵게/기울임 제거
            refs[m.group(1)] = txt
    return refs


def _split_keys(inner, refs):
    """괄호 안 문자열을 키 목록으로 쪼갠다. 키 자신이 쉼표를 담을 수 있다
    ("EFSA, PMID 32626259") 이므로 ';' 로 먼저 자르고, 조각마다 가장 긴 키부터
    앞에서 맞춰 나간다. 하나라도 못 맞추면 None (각주로 바꾸지 않는다)."""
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
    """본문의 "(키)" 를 ⟦n⟧ 로, 참고문헌 줄을 "[n] 전체 항목" 으로 바꾼다.

    **쪽마다 달리는 각주가 아니다.** 2026-12-21 에 한 번 Word 각주로 넣었더니
    본문이 17쪽에서 2쪽 더 늘었고, 소유자가 "누가 페이지마다 달으래? 안그래도
    본문 분량 줄여야하는데" 라고 했다. 번호만 본문에 작게 올리고 항목은 끝의
    참고문헌 쪽에만 둔다. 번호는 그 목록의 순서(알파벳)를 그대로 따른다.
    돌려주는 것은 (바뀐 md, 번호가 붙은 항목 수, 못 맞춘 괄호 목록)."""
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
        return "\u27e6%s\u27e7" % ",".join(
            str(n) for n in sorted(num[k] for k in keys))

    head = re.sub(r"( ?)\(([^()]*)\)", rep, head)
    tail = re.sub(r"^- \*\*\((.+?)\)\*\*\s+",
                  lambda m: "[%d] " % num[m.group(1)], tail, flags=re.M)
    return head + title + tail, len(order), miss


def _add_footnotes(d, refs):
    """본문의 "(키)" 를 Word 각주로 바꾼다. 한 괄호에 키가 여럿이면 **각주 하나**에
    항목을 줄마다 하나씩 담는다 (번호가 한 자리에 여러 개 붙는 것보다 읽기 쉽다).
    참고문헌 제목 앞쪽 본문만 보고, 표 안과 그림/표 캡션은 건드리지 않는다.
    반환: (삽입한 각주 수, 못 맞춘 괄호 목록)"""
    if not refs:
        return 0, []
    end = None
    for _p in d.Paragraphs:
        if (_p.Range.Text or "").strip().lower().startswith("references"):
            end = _p.Range.Start
            break
    if end is None:
        return 0, []
    sites, miss = [], []
    for _p in d.Paragraphs:
        r = _p.Range
        if r.Start >= end:
            break
        if r.Information(12):                       # wdWithInTable
            continue
        if str(_p.Style.NameLocal).lower().startswith(("caption", "heading")):
            continue
        t = r.Text or ""
        for m in re.finditer(r"\(([^()]*)\)", t):
            keys = _split_keys(m.group(1), refs)
            if not keys:
                if any(k.split(",")[0] in m.group(1) for k in refs):
                    miss.append(m.group(0))
                continue
            s0, e0 = r.Start + m.start(), r.Start + m.end()
            if s0 > r.Start and t[m.start() - 1] == " ":
                s0 -= 1                              # 각주 번호 앞 공백을 없앤다
            if d.Range(e0 - len(m.group(0)), e0).Text != m.group(0):
                miss.append(m.group(0))              # 오프셋이 어긋남 - 건드리지 않는다
                continue
            sites.append((s0, e0, "\r".join(refs[k] for k in keys)))
    for s0, e0, txt in reversed(sites):             # 뒤에서 앞으로, 앞쪽 오프셋 보존
        rng = d.Range(s0, e0)
        rng.Delete()
        fn = d.Footnotes.Add(d.Range(s0, s0))
        fn.Range.Text = txt          # Text= 인자는 이 환경에서 비어 들어갔다 - 따로 채운다
    return len(sites), miss


def main():
    os.makedirs(OUT, exist_ok=True)
    if not os.path.exists(SRC):
        print("report/report.md 가 없다. 60_run_solar.py 가 통과한 뒤에 돌려라.")
        return 1
    md = open(SRC, encoding="utf-8").read()
    md, n_cite, cite_miss = number_citations(md)
    if n_cite:
        print("   인용 번호 %d개 | 본문은 윗첨자 [n], 항목은 끝 목록에만%s"
              % (n_cite, (" | 못 맞춘 괄호: " + "; ".join(cite_miss))
                 if cite_miss else ""))

    doc = Document()

    # Word 기본 제목 스타일은 남색이다 (Heading 1 = 365F91, Heading 2/3 = 4F81BD).
    # 논문 본문에서 제목만 파란 것은 읽는 사람에게 아무 정보도 주지 않는다.
    # 전부 검정으로 내리고, 일부 템플릿이 제목에 붙이는 아래쪽 줄도 지운다.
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
        # 소유자가 2026-12-20 에 레이아웃 지렛대를 승인했다. 본문 10pt 하한은
        # 그대로다 - 여백과 문단 간격은 내용을 한 글자도 안 버리고 쪽수를 줄인다.
        s.left_margin = s.right_margin = Inches(0.9)
        s.top_margin = s.bottom_margin = Inches(0.8)

    # 제목·학번·이름 (소유자 2026-12-21). 본문 앞에 한 번만 박는다.
    _tp = doc.add_paragraph()
    _tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _tp.paragraph_format.space_after = Pt(4)
    _r = _tp.add_run(REPORT_TITLE)
    _r.bold = True
    _r.font.size = Pt(17)
    _r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
    _ap = doc.add_paragraph()
    _ap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _ap.paragraph_format.space_after = Pt(10)
    _r = _ap.add_run(REPORT_AUTHOR)
    _r.font.size = Pt(11)

    figs_in, tables_in, skipped = 0, 0, []
    fixed_names = []
    placed = set()
    captions = {}
    # **이 조회는 늘 비어 있었다.** `report/figure_manifest.csv` 는 어느
    # 스크립트도 쓰지 않는다 - 은퇴한 8장짜리 세대만 썼고 71_report_figures.py
    # 는 안 쓴다. 그래서 캡션이 전부 마크다운 alt 텍스트로 떨어지고 거기에
    # "Figure N." 이 또 붙어 **"Figure 5. Figure 5: ..."** 로 렌더됐다.
    # 실재하는 `inputs/figure_manifest.json` 에서 읽는다 - 제목의 출처는
    # 거기 하나이고, 스킬도 같은 파일을 보고 쓴다.
    with io.open(_FIG_MANIFEST, encoding="utf-8") as _fh:
        for _f in json.load(_fh)["figures"]:
            captions[os.path.basename(_f["file"])] = _f["title"].rstrip(".")
    fm = os.path.join(REPORT, "figure_manifest.csv")
    if os.path.exists(fm):
        with open(fm, encoding="utf-8-sig", newline="") as fh:
            for r in csv.DictReader(fh):
                captions[os.path.basename(r["file"])] = r["caption"]

    # ── 1차 통과: 등장 순서로 번호를 다시 매긴다 ──────────────────────
    # **표도 등장 순서로 번호를 다시 매긴다.** 소유자 2026-12-21: "표 번호 정렬
    # 이상함". 2.1 이 T1 다음에 T6 을 부르기 때문에 표 1 바로 뒤에 표 6 이
    # 나왔다. 그림은 이미 순서대로 다시 매기고 있었는데 표만 파일 이름의
    # 번호를 그대로 쓰고 있었다. 자리표시자 줄(`**T6: ...`)의 순서가 곧
    # 배치 순서다. 자리표시자는 원래 번호로 남겨 둔다 - 표를 그 자리에
    # 꽂는 짝짓기가 파일 이름의 번호로 돌아가기 때문이다. 바꾸는 것은
    # 캡션과 본문의 언급뿐이다.
    t_order = [m.group(1) for m in re.finditer(r"^\*\*\s*T(\d+)\b", md, re.M)]
    t_renum = {o: str(i + 1) for i, o in enumerate(t_order)}
    if any(k != v for k, v in t_renum.items()):
        def _tsub(text):
            return re.sub(r"\b(Table\s+|T)(\d+)\b",
                          lambda m: m.group(1) + t_renum.get(m.group(2),
                                                             m.group(2)), text)
        md = "\n".join(ln if re.match(r"^\*\*\s*T\d", ln) else _tsub(ln)
                       for ln in md.split("\n"))
        for _k in list(TABLE_CAPTION):
            TABLE_CAPTION[_k] = _tsub(TABLE_CAPTION[_k])
        print("   표 번호를 등장 순서로 다시 매겼다: %s"
              % ", ".join("T%s->%s" % (k, v)
                          for k, v in t_renum.items() if k != v))

    order, seen_fig = [], set()
    _code = False
    for raw in md.split("\n"):
        if raw.strip().startswith("```"):
            _code = not _code
            continue
        if _code:
            continue
        mm = IMG.search(raw)
        if not mm:
            continue
        mo = re.search(r"F(\d+)", os.path.basename(mm.group(2).strip()))
        if mo and mo.group(1) not in seen_fig:
            seen_fig.add(mo.group(1))
            order.append(mo.group(1))
    renum = {old_n: str(i + 1) for i, old_n in enumerate(order)}
    if renum and any(k != v for k, v in renum.items()):
        # 긴 번호부터 바꿔야 F1 이 F13 의 앞부분을 먹지 않는다
        def _sub(text):
            def rep(m):
                pre, n = m.group(1), m.group(2)
                return pre + renum.get(n, n)
            return re.sub(r"\b(Figure\s+|F)(\d+)\b", rep, text)
        md = _sub(md)
        captions = {k: _sub(v) for k, v in captions.items()}
        print("   그림 번호를 등장 순서로 다시 매겼다: %s"
              % ", ".join("F%s->%s" % (k, v) for k, v in renum.items() if k != v))

    # 본문이 "F1 shows..." 라고 쓴다. 논문의 관례는 "Figure 1" 이고,
    # FN 은 파일 이름에서 온 내부 식별자다. 이미지 경로는 건드리지 않는다.
    # 초안이 "Figure F13" 이라고 쓰기도 한다. 그대로 치환하면
    # "Figure Figure 13" 이 된다. 이미 Figure 가 앞에 있으면 F 만 뗀다.
    md = re.sub(r"\b(Figure\s+)F(\d+)\b", r"\1\2", md)
    md = re.sub(r"(?<![/\w])F(\d+)\b(?!\w)",
                lambda m: "Figure " + m.group(1), md)

    in_code = False
    for raw in md.split("\n"):
        line = raw.rstrip()
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue

        m = IMG.search(line)
        if m:
            rel = m.group(2).strip()
            path = rel if os.path.isabs(rel) else os.path.join(PROJ, rel)
            # 초안이 파일명을 지어내는 일이 있다 (F10_coverage_matrix.png 를
            # F10_substance_by_database_matrix.png 로 썼다). 그림 넷이 통째로
            # 빠졌는데 검사는 조용했다. 번호가 맞으면 매니페스트의 실제
            # 파일로 바로잡는다 - 번호가 그림의 정체이고 이름은 설명이다.
            if not os.path.exists(path):
                num = re.match(r"F(\d+)", os.path.basename(rel))
                if num:
                    for base in captions:
                        if re.match(r"F%s[_.]" % num.group(1), base):
                            path = os.path.join(PROJ, "report", "figures", base)
                            fixed_names.append("%s -> %s"
                                               % (os.path.basename(rel), base))
                            break
            if os.path.exists(path):
                with Image.open(path) as _im:
                    _w, _h = _im.size
                ratio = _h / _w
                w_in = min(BODY_W, (5.6 if ('F13' in os.path.basename(path) or 'F2_' in os.path.basename(path)) else 4.4 if 'F5_' in os.path.basename(path) else MAX_FIG_H) / ratio) if ratio > 0 else BODY_W
                doc.add_picture(path, width=Inches(w_in))
                doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                base = os.path.basename(path)
                cap = captions.get(base, m.group(1))
                _fn = base.split("_")[0].replace("F", "")
                add_caption(doc, "Figure %s. %s" % (renum.get(_fn, _fn), cap),
                            width_in=w_in)
                figs_in += 1
            else:
                skipped.append(rel)
            continue

        # T1 / T2 자리표시자를 만나면 CSV 에서 직접 표를 만든다
        # 초안은 "**Table 1: ...**" 로 쓰고, 나는 "T1" 만 찾고 있었다. 그래서 두 표가
        # 본문이 아니라 부록으로 밀렸다, 과제 요건은 표를 본문 제자리에 두길 원한다.
        # 표를 소개하는 문장과 자리표시자 줄이 둘 다 "Table 1" 을 담으므로,
        # 이름만 보고 꽂으면 같은 표가 두 번 들어간다 (실제로 표가 4개가 됐다).
        # 표마다 한 번만 넣는다. 자리는 **굵은 자리표시자 줄**을 우선한다.
        hit = None
        for name in TABLE_CAPTION:
            if name in placed:
                continue
            n = name.split("_")[0][1:]          # "T1" -> "1"
            if re.search(r"\b(T%s|Table\s+%s)\b" % (n, n), line, re.I):
                # 소개 문장이면 본문으로만 쓰고, 표는 자리표시자에서 꽂는다.
                bold_ph = line.strip().startswith("**") and ":" in line
                if not bold_ph and re.search(
                        r"^\s*\*\*\s*(T%s|Table\s+%s)\b" % (n, n),
                        md, re.I | re.M):
                    continue
                hit = name
                break
        if hit and os.path.exists(os.path.join(TAB, hit)):
            # **자리표시자 줄은 찍지 않는다.** `**T6: 제목**` 은 표를 어디에
            # 꽂을지 적어 둔 표시일 뿐인데 그대로 본문에 찍히는 바람에,
            # 파일 이름의 번호(T6)가 등장 순서 번호(표 2)를 단 캡션 바로
            # 위에 나란히 보였다. 소유자 2026-12-21: "표 번호 정렬 이상함".
            # 제목은 캡션이 들고 있으므로 이 줄은 버린다.
            if (not line.startswith("|")
                    and not re.match(r"^\s*\*\*\s*(T\d+|Table\s+\d+)\b", line)):
                p = doc.add_paragraph()
                add_rich(p, IMG.sub("", line))
            add_table(doc, os.path.join(TAB, hit), TABLE_CAPTION[hit])
            placed.add(hit)
            tables_in += 1
            continue
        if line.startswith("|"):
            continue   # 다른 마크다운 표는 버린다 (표는 CSV 에서만 온다)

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

    # 표가 본문에 안 들어갔으면 부록으로 붙인다, 빠뜨리지 않는다
    for name, cap in TABLE_CAPTION.items():
        p = os.path.join(TAB, name)
        if tables_in < len(TABLE_CAPTION) and os.path.exists(p):
            if not any(name.split("_")[0] in par.text for par in doc.paragraphs):
                doc.add_heading("Appendix: %s" % name.split("_")[0], level=2)
                add_table(doc, p, cap)
                tables_in += 1

    doc.save(DOCX)
    words = len(md.split())
    # 500단어/쪽, 그림 0.45쪽은 실측과 3쪽 어긋났다(추정 17, 실제 20).
    # 실제 렌더에서 역산한 값으로 바꾼다. 그림은 높이 상한이 생겨 줄었다.
    # 추정 19 / 실제 17 이었다. 그림에 높이 상한이 생겨 쪽당 비용이 줄었다.
    pages_est = max(1, round(words / 470 + figs_in * 0.40))
    print("docx: %s" % DOCX)

    # **렌더링이 끝난 뒤 워드 안을 열어 그림 수를 센다.**
    # 지금까지 아무것도 이걸 확인하지 않았다 - 본문에 그림 이름이
    # 다 있어도 이미지가 안 박힐 수 있고, 그런 워드는 그대로 제출된다.
    try:
        import zipfile
        with zipfile.ZipFile(DOCX) as _z:
            _media = [n for n in _z.namelist()
                      if n.startswith("word/media/")
                      and n.lower().endswith((".png", ".jpg", ".jpeg", ".emf"))]
            _tiny = [n for n in _media if _z.getinfo(n).file_size < 5000]
        if len(_media) != FIG_N:
            print("   ⚠ 그림 %d 장을 실었어야 하는데 워드 안 이미지는 %d 장이다"
                  % (FIG_N, len(_media)))
        if _tiny:
            print("   ⚠ 비어 있거나 자리표시로 보이는 이미지 %d 장" % len(_tiny))
    except Exception as _e:
        print("   그림 수를 못 셌다: %s" % _e)
    if skipped:
        print("   !! 찾지 못한 그림: %s" % ", ".join(skipped))
    if fixed_names:
        print("   초안이 지어낸 파일명을 번호로 바로잡았다: %s"
              % ", ".join(fixed_names))

    # **쪽수는 세는 것이지 계산하는 것이 아니었다.** SKILL.md 와 06 F7a 는
    # 둘 다 "쪽수는 렌더된 파일에서 읽는다" 고 적는데, 이 스크립트는
    # `words/470 + figures*0.40` 을 찍고 저장한 문서를 한 번도 열지 않았다.
    # 20쪽 검사는 치명인데 산술이 답하고 있었다. Word 는 자기가 조판한
    # 문서의 쪽수를 알고 있다 - `ComputeStatistics(2)` 가 wdStatisticPages 다.
    # Word 가 없으면 만들어진 PDF 의 `/Type /Page` 를 센다. 둘 다 안 되면
    # 추정값을 **추정값이라고 이름을 붙여서** 내놓는다.
    pdf_ok, pdf_note = False, ""
    pages_true = None
    body_pages = None
    pdf_path = os.path.join(OUT, STEM + ".pdf")
    try:
        import win32com.client
        # **Dispatch 는 사용자가 쓰고 있던 Word 에 붙는다.** 2026-12-21 에
        # 그래서 사고가 났다: 소유자가 워드에서 메모를 달고 있는 동안 이
        # 코드가 그 인스턴스를 집어 Visible=False 로 숨기고, 끝나면서
        # w.Quit() 으로 통째로 닫아 저장 안 된 메모를 날렸다.
        # DispatchEx 는 **새 인스턴스**를 띄운다. 우리가 띄운 것만 우리가 닫는다.
        w = win32com.client.DispatchEx("Word.Application")
        w.Visible = False
        w.DisplayAlerts = False
        d = w.Documents.Open(DOCX, ReadOnly=False, AddToRecentFiles=False)
        # 각주(`_add_footnotes`)는 여기서 더 쓰지 않는다. 쪽마다 출처를 깔면
        # 본문이 2쪽 늘고, 소유자는 본문을 줄이라고 했다. 번호는 python-docx
        # 단계에서 `number_citations` 가 본문에 올리고 항목은 끝 목록에 둔다.
        # 함수는 남겨 둔다 - 다시 각주로 돌아갈 일이 생길 수 있다.
        d.Repaginate()
        pages_true = int(d.ComputeStatistics(2))      # wdStatisticPages
        # **참고문헌은 20쪽 밖이다** - 소유자가 그렇게 정했다. 그런데
        # 지금까지 제한에 대보는 수는 참고문헌까지 포함한 전체 쪽수였다.
        # References 제목이 시작하는 쪽을 집어 그 앞까지를 본문으로 센다.
        try:
            for _p in d.Paragraphs:
                _t = (_p.Range.Text or "").strip()
                if _t.lower().startswith("references"):
                    # wdActiveEndPageNumber = 3
                    _pg = int(_p.Range.Information(3))
                    body_pages = max(1, _pg - 1)
                    break
        except Exception:
            body_pages = None
        d.SaveAs(pdf_path, FileFormat=17)
        d.Close(0)          # wdDoNotSaveChanges
        w.Quit()
        pdf_ok = True
        print("pdf: %s" % pdf_path)
    except Exception as ex:
        pdf_note = repr(ex)[:160]
        print("   각주는 건너뛰었다 (Word 를 못 썼다).")
        print("pdf 생성 안 함 (%s). 과제는 docx 도 허용하므로 docx 를 제출물로 쓴다."
              % ("pywin32 없음" if "win32com" in pdf_note else "Word 자동화 실패"))
    if pages_true is None and os.path.exists(pdf_path):
        try:
            blob = io.open(pdf_path, "rb").read()
            n = blob.count(b"/Type /Page") - blob.count(b"/Type /Pages")
            if n > 0:
                pages_true = n
        except Exception:
            pass

    pages_for_limit = body_pages if body_pages else (pages_true if pages_true else pages_est)
    print("   본문 %d단어 | 그림 %d개 | 표 %d개 | %s %d쪽"
          % (words, figs_in, tables_in,
             "실측" if pages_true else "추정(실측 실패)", pages_for_limit))
    if body_pages and pages_true:
        print("   전체 %d쪽 중 본문 %d쪽 (참고문헌 %d쪽은 제한 밖)"
              % (pages_true, body_pages, pages_true - body_pages))
    if pages_for_limit > 20:
        print("   !! 20쪽 제한 초과 %d쪽. 보고서를 손으로 고치지 말고 스킬에서 "
              "덜어낼 것을 정하십시오." % (pages_for_limit - 20))

    with open(os.path.join(PROJ, "experiment", "logs", "length_report.csv"), "w",
              encoding="utf-8-sig", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["metric", "value", "limit", "within_limit"])
        # 한도는 **실측**에서 온다. 2026-12-20 에 사실과 가드만 실은 초안을 렌더해
        # 본문 25쪽, 참고문헌까지 33쪽을 PDF 에서 직접 셌다 - 본문 한 쪽 약 470단어,
        # 그림 한 장 약 0.40쪽, 참고문헌 약 8쪽. 그림 8·표 2 는 지난 세대의 수이고
        # 지금은 그림 15·표 5 가 요건이므로, 맞게 실린 보고서를 한도 초과로 적던
        # 줄을 **채워야 할 수**와의 대조로 바꾼다.
        wr.writerow(["words", words, "~2800 for 20 pages incl. references",
                     words <= 2800])
        wr.writerow(["figures", figs_in, FIG_N, figs_in == FIG_N])
        wr.writerow(["tables", tables_in, len(TABLE_CAPTION),
                     tables_in == len(TABLE_CAPTION)])
        # 실측 쪽수가 제출을 판정한다. 추정값은 참고로만 남긴다.
        wr.writerow(["pages", pages_for_limit, 20, pages_for_limit <= 20])
        wr.writerow(["pages_source", "measured" if pages_true else "estimated",
                     "measured", bool(pages_true)])
        wr.writerow(["estimated_pages", pages_est, "reference only", True])
        wr.writerow(["pdf_generated", pdf_ok, "optional", True])
        wr.writerow(["pdf_note", pdf_note, "", ""])
    print("length_report.csv 기록")
    return 0


if __name__ == "__main__":
    sys.exit(main())
