# -*- coding: utf-8 -*-
"""스킬의 01_placement.md 를 확정본 실측값에서 다시 만든다.

손으로 적으면 숫자가 어긋난다. 어긋나면 모델은 어느 쪽이 맞는지 모른다.
그래서 분량 규정은 **확정본을 세어서** 만든다.

단어 수만 주면 짧은 절이 계속 넘친다 (1회차 실측: 상한의 1.1~1.6배).
모델은 "180 단어 이하" 보다 "문장 6개" 를 훨씬 잘 지키므로 문장 수를
같이 준다. 문장 수는 깎을 때 무엇을 지울지도 알려 준다 - 문장을 통째로
지우면 되지 단어를 야금야금 줄일 일이 아니다.

    python scripts/74_skill_bounds.py
"""
import io
import json
import math
import os
import re

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FINAL = os.path.join(PROJ, "experiment", "report_runs", "FINAL_20261221", "report.md")
SKILL = os.path.join(PROJ, "skill", "datamining-final-report")


def read(p):
    return io.open(p, encoding="utf-8").read()


def measure():
    """절별 산문 단어 수와 문장 수. 그림 줄, 표 자리표시자, 표 본문은 뺀다."""
    sec, buf, order = None, {}, []
    for ln in read(FINAL).split("\n"):
        m = re.match(r"^(#{2,3})\s+(.*)$", ln)
        if m:
            sec = m.group(2).strip()
            order.append((len(m.group(1)), sec))
            buf[sec] = []
            continue
        if (sec is None or ln.startswith("![") or ln.startswith("|")
                or re.match(r"^\s*\*\*\s*T\d+", ln)):
            continue
        buf[sec].append(ln)
    rows = []
    for lvl, s in order:
        if s.lower().startswith("references"):
            continue
        txt = " ".join(buf[s]).strip()
        if not txt:
            rows.append((lvl, s, None, None, None, None))
            continue
        w = len(txt.split())
        # 다음 문장이 대문자나 숫자, 인용 기호로 시작할 때만 끊는다.
        # 그냥 마침표로 끊으면 CYP3A4. 같은 데서 잘못 센다.
        n = len([x for x in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\u27e6])", txt) if x.strip()])
        rows.append((lvl, s, w, int(math.floor(w * 0.85)), int(math.ceil(w * 1.15)), n))
    return rows


def main():
    rows = measure()
    figs = json.loads(read(os.path.join(SKILL, "inputs", "figure_manifest.json")))["figures"]
    tabs = json.loads(read(os.path.join(SKILL, "inputs", "table_manifest.json")))["tables"]
    fig_at, tab_at = {}, {}
    for f in figs:
        fig_at.setdefault(f["section"], []).append(f)
    for t in tabs:
        tab_at.setdefault(t["section"], []).append(t)

    out = []
    W = out.append
    W("# Placement: the sections, what sits in them, and how long each runs\n")
    W("This file fixes the shape of the report: section order, heading text, which figure and")
    W("table belong to each section, and how long each section runs. Every number below was")
    W("measured on a finished report of exactly this shape. A section outside its bounds is a")
    W("defect, not a matter of taste: below the lower bound it has dropped a required result,")
    W("above the upper bound the document runs past 20 pages.\n")
    W("**Work to the sentence count.** It is the figure to hold in mind while drafting, because")
    W("it is the one you can keep without counting words: a section of six sentences lands near")
    W("its word count on its own, and a section of twelve never does. Where a section must be")
    W("cut, delete whole sentences until the count is right. Trimming words from every sentence")
    W("instead leaves the section saying the same things worse.\n")
    W("## The eight level-two headings\n")
    W("Write them exactly like this, in this order. A missing heading is an immediate failure.\n")
    W("```")
    for lvl, s, w, lo, hi, n in rows:
        if lvl == 2:
            W("## " + s)
    W("## References")
    W("```\n")
    W("## Section by section\n")
    W("Count prose only: figure lines, table placeholders and table rows do not count.\n")
    W("| Section | Sentences | Words | Lower | Upper | Figures | Tables |")
    W("|---|---|---|---|---|---|---|")
    tot = 0
    for lvl, s, w, lo, hi, n in rows:
        num = s.split()[0]
        fs = ", ".join(f["number"] for f in fig_at.get(num, [])) or "-"
        ts = ", ".join(t["number"] for t in tab_at.get(num, [])) or "-"
        if w is None:
            W("| **%s** | heading only | | | | %s | %s |" % (s, fs, ts))
            continue
        tot += w
        W("| %s%s | **%d** | %d | %d | %d | %s | %s |"
          % ("" if lvl == 2 else "- ", s, n, w, lo, hi, fs, ts))
    W("")
    W("**Whole report: %d words of prose, lower bound %d, upper bound %d.**"
      % (tot, int(tot * 0.9), int(tot * 1.1)))
    W("Work to the per-section figures; this total is the check that they add up.\n")
    W("## Where a figure or a table goes\n")
    W("A figure is a markdown image line. The renderer supplies its caption and number:\n")
    W("```")
    W("![](report/figures/F5_cross_grid.png)")
    W("```\n")
    W("A table is a bold placeholder line. The renderer fills the rows from the CSV. Never type a")
    W("table's rows yourself: a row you type is a number you invented.\n")
    W("```")
    W("**T1: Data sources**")
    W("```\n")
    W("Put the figure or table immediately after the paragraph that first uses it, not at the end")
    W("of the section. One sentence introduces it and says what it shows. That sentence does not")
    W("repeat the caption, and it never claims more than the figure draws. A sentence that")
    W("describes the opposite of its own figure is the most damaging defect this report can carry,")
    W("so before you write one, check what the figure actually plots: which subset, which")
    W("direction, which quantity.\n")
    W("## The figures, in document order\n")
    W("| Figure | Section | What it shows | Placement |")
    W("|---|---|---|---|")
    for f in figs:
        W("| %s | %s | %s | %s |" % (f["number"], f["section"], f["title"], f.get("placement", "")))
    W("")
    W("## The tables, in document order\n")
    W("| Table | Section | What it shows | Placement |")
    W("|---|---|---|---|")
    for t in tabs:
        W("| %s | %s | %s | %s |" % (t["number"], t["section"], t["title"], t.get("placement", "")))
    W("")
    W("## Citations\n")
    W("Write a citation in the body as `(key)`, where the key names an entry in the reference")
    W("list. Do not number them yourself: the renderer replaces each `(key)` with a superscript")
    W("number in order of first appearance and renumbers the list to match. Every claim resting on")
    W("a source outside this project's own data carries one. References sit after the body, do not")
    W("count towards the 20 pages, and are graded in their own right.\n")

    dst = os.path.join(SKILL, "reference", "01_placement.md")
    io.open(dst, "w", encoding="utf-8", newline="\n").write("\n".join(out))
    n_sec = len([r for r in rows if r[2]])
    print("절 %d 개, 산문 합계 %d 단어, 문장 합계 %d 개"
          % (n_sec, tot, sum(r[5] for r in rows if r[5])))


if __name__ == "__main__":
    main()
