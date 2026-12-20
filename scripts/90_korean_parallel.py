# -*- coding: utf-8 -*-
"""
영문 보고서의 한글 대조본(워드). **제출물이 아니다.**

왜 있는가
  보고서는 영문이라 읽으며 어색한 서술을 짚어내기 어렵다. 문단마다 영문과
  한글을 나란히 두어 원문을 보면서 뜻을 확인하고, 워드의 검토 기능으로
  메모를 달 수 있게 한다.

고칠 때
  수정은 **언제나 영문 쪽**, 그것도 보고서 본문이 아니라 스킬과 사실
  생성기에 한다(채점 기준 4: 재현성). 이 파일에 단 메모는 무엇을
  고칠지 정하는 데 쓰고, 고치는 곳은 SKILL.md 와 build_inputs.py 다.

어디에 쓰는가
  _reading/report_parallel.docx  (.gitignore 에 있다)
  report/ 와 skill/ 에는 절대 쓰지 않는다. 거기 있으면 채점자가
  제출물의 일부로 읽는다.

번역 규칙
  숫자,물질명,유전자명,DB 이름,그림/표 번호는 건드리지 않는다. 의역하지
  않는다 - 영문이 어색하면 한글도 어색해야 읽는 사람이 알아챈다.
"""
import json
import os
import re
import sys
import time
import urllib.request

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
SRC = os.path.join(PROJ, "report", "report.md")
CAPFILE = os.path.join(PROJ, "report", "figure_manifest.csv")


def renumber(md):
    """등장 순서로 F# 를 1..N 으로 바꾸고 캡션 표를 함께 돌려준다.

    70_render_report.py 와 같은 규칙이어야 한다. 다르면 대조본과
    제출본의 그림 번호가 어긋나 읽는 사람이 둘을 맞춰 볼 수 없다.
    """
    import csv as _csv
    caps = {}
    if os.path.exists(CAPFILE):
        with open(CAPFILE, encoding="utf-8-sig", newline="") as fh:
            for r in _csv.DictReader(fh):
                caps[os.path.basename(r["file"])] = r["caption"]
    order, seen = [], set()
    for raw in md.split("\n"):
        mm = IMG.search(raw)
        if not mm:
            continue
        mo = re.search(r"F(\d+)", os.path.basename(mm.group(2).strip()))
        if mo and mo.group(1) not in seen:
            seen.add(mo.group(1))
            order.append(mo.group(1))
    renum = {o: str(i + 1) for i, o in enumerate(order)}

    def sub(t):
        return re.sub(r"\b(Figure\s+|F)(\d+)\b",
                      lambda m: m.group(1) + renum.get(m.group(2), m.group(2)), t)

    return sub(md), {k: sub(v) for k, v in caps.items()}, renum

OUTD = os.path.join(PROJ, "refs", "_reading")
URL = "https://api.upstage.ai/v1/chat/completions"
MODEL = "solar-pro-4"
BODY_W, MAX_FIG_H = 4.6, 2.6        # 대조본의 그림은 맥락용이라 작게
IMG = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")


ENV_PATHS = (os.path.join(PROJ, ".env"),
             os.path.join(os.path.dirname(PROJ), "_not_for_upload", ".env"))


def key():
    """키는 final/.env 또는 ../_not_for_upload/.env 에 있다. 읽어서 쓰고 어디에도 적지 않는다."""
    k = os.environ.get("UPSTAGE_API_KEY")
    if k:
        return k.strip()
    for p in ENV_PATHS:
        if not os.path.exists(p):
            continue
        for line in open(p, encoding="utf-8-sig"):
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == "UPSTAGE_API_KEY":
                v = v.strip().strip('"').strip("'")
                if v:
                    return v
    raise SystemExit("UPSTAGE_API_KEY 없음")


SYS = (
    "You translate an academic report from English into Korean for the author's "
    "own reading. Rules, in priority order:\n"
    "1. Do not change any number, unit, substance name, gene symbol, database "
    "name, figure number or table number. Copy them exactly.\n"
    "2. Do not improve the writing. If the English is awkward, unclear or "
    "repetitive, the Korean must be equally so, because the author is reading "
    "this to find exactly those places.\n"
    "3. Translate sentence by sentence. Do not merge, split, reorder or "
    "summarise. One English sentence becomes one Korean sentence.\n"
    "4. Use the Korean term the field uses, with the English in parentheses the "
    "first time it appears in a block.\n"
    "5. Do not use the em dash or the middle dot.\n"
    "6. Return only the Korean translation, with no preamble and no notes."
)


def ask(text, tries=3):
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "system", "content": SYS},
                     {"role": "user", "content": text}],
        "temperature": 0.1, "max_tokens": 8000}).encode("utf-8")
    for a in range(tries):
        try:
            req = urllib.request.Request(URL, data=body, headers={
                "Authorization": "Bearer %s" % key(),
                "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=180) as r:
                j = json.loads(r.read().decode("utf-8"))
            c = (j["choices"][0]["message"].get("content") or "").strip()
            if c:
                return c
        except Exception as e:
            if a == tries - 1:
                return "[번역 실패: %s]" % e
            time.sleep(3 * (a + 1))
    return "[번역이 비어 돌아왔다]"


def en_para(doc, text, style=None):
    p = doc.add_paragraph(style=style)
    r = p.add_run(text)
    r.font.size = Pt(10)
    p.paragraph_format.space_after = Pt(2)
    return p


def ko_para(doc, text):
    """한글은 들여쓰고 회색으로 둔다. 원문과 번역을 눈으로 구분하기 위해서다."""
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.size = Pt(9.5)
    r.font.name = "맑은 고딕"
    r.font.color.rgb = RGBColor(0x33, 0x55, 0x77)
    p.paragraph_format.left_indent = Inches(0.28)
    p.paragraph_format.space_after = Pt(12)
    return p


def main():
    if not os.path.exists(SRC):
        raise SystemExit("보고서가 없다: %s" % SRC)
    md = open(SRC, encoding="utf-8").read()
    md, CAPS, renum = renumber(md)
    # 번호만 바꾸면 본문에 "F8" 같은 내부 식별자가 그대로 남는다.
    # 70_render_report.py 와 같이 "Figure 8" 로 바꾼다. 이미지 경로는
    # 건드리지 않는다. 초안이 "Figure F13" 이라 쓰기도 해서 순서가 중요하다.
    md = re.sub(r"\b(Figure\s+)F(\d+)\b", r"\1\2", md)
    md = re.sub(r"(?<![/\w])F(\d+)\b(?!\w)", lambda m: "Figure " + m.group(1), md)
    if renum:
        print("   그림 번호 재배열: %s"
              % ", ".join("F%s->%s" % (k, v) for k, v in renum.items() if k != v))
    blocks = [b.strip() for b in re.split(r"\n\s*\n", md) if b.strip()]
    todo = [b for b in blocks
            if not b.startswith("#") and not b.startswith("![")
            and not b.startswith("|")
            and not re.match(r"^\*\*\s*(Figure|Table|T\d|F\d)", b, re.I)]
    print("문단 %d개, 번역 대상 %d개" % (len(blocks), len(todo)))

    doc = docx.Document()
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(10)
    for s in doc.sections:
        s.left_margin = s.right_margin = Inches(0.9)
        s.top_margin = s.bottom_margin = Inches(0.8)

    h = doc.add_heading("보고서 영문 / 한글 대조본", level=0)
    for note in [
        "이 파일은 제출물이 아니다. 읽고 메모를 달기 위한 것이다.",
        "고칠 곳을 찾으면 이 파일이 아니라 skill/neuro-mixture-toxicity-report/SKILL.md 또는 "
        "skill/neuro-mixture-toxicity-report/scripts/build_inputs.py 를 고치고 보고서를 다시 "
        "생성해야 한다 (채점 기준 4: 재현성). 보고서 본문을 손으로 고치면 안 된다.",
        "메모는 워드의 [검토] - [새 메모]로 달면 된다.",
    ]:
        p = doc.add_paragraph()
        r = p.add_run(note)
        r.font.size = Pt(9)
        r.italic = True
        r.font.color.rgb = RGBColor(0x88, 0x44, 0x44)
    doc.add_paragraph()

    done = 0
    for b in blocks:
        m = IMG.search(b)
        if m:                                   # 그림은 맥락용으로 작게
            rel = m.group(2).strip()
            path = rel if os.path.isabs(rel) else os.path.join(PROJ, rel)
            if not os.path.exists(path):
                n = re.match(r"F(\d+)", os.path.basename(rel))
                cand = n and [f for f in os.listdir(os.path.join(PROJ, "report", "figures"))
                              if re.match(r"F%s[_.]" % n.group(1), f)]
                if cand:
                    path = os.path.join(PROJ, "report", "figures", cand[0])
            if os.path.exists(path):
                from PIL import Image
                with Image.open(path) as im:
                    w, hgt = im.size
                ratio = hgt / w
                doc.add_picture(path, width=Inches(
                    min(BODY_W, MAX_FIG_H / ratio) if ratio else BODY_W))
                doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                base = os.path.basename(path)
                cap = CAPS.get(base, "")
                fn = re.match(r"F(\d+)", base)
                if cap and fn:
                    txt = "Figure %s. %s" % (renum.get(fn.group(1), fn.group(1)), cap)
                    cp = doc.add_paragraph()
                    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    r = cp.add_run(txt)
                    r.font.size = Pt(8.5)
                    r.italic = True
                    ko = doc.add_paragraph()
                    ko.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    rk = ko.add_run(ask(cap))
                    rk.font.size = Pt(8.5)
                    rk.font.name = "Malgun Gothic"
                    rk.font.color.rgb = RGBColor(0x33, 0x55, 0x77)
            continue
        if b.startswith("#"):
            lvl = min(4, len(b) - len(b.lstrip("#")))
            doc.add_heading(b.lstrip("# ").strip(), level=lvl)
            continue
        if b.startswith("|") or re.match(r"^\*\*\s*(Figure|Table|T\d|F\d)", b, re.I):
            en_para(doc, b)
            continue
        en_para(doc, b)
        done += 1
        print("  %d/%d" % (done, len(todo)), flush=True)
        ko_para(doc, ask(b))
        time.sleep(0.4)

    os.makedirs(OUTD, exist_ok=True)
    out = os.path.join(OUTD, "report_parallel.docx")
    doc.save(out)
    print("\n%s" % out)


if __name__ == "__main__":
    main()
