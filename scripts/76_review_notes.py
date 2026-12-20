# -*- coding: utf-8 -*-
r"""소유자가 워드에 단 메모를 읽어 `experiment/review/<파일명>.md` 로 뽑는다.

소유자의 작업 순서는 이렇다(본인 말):

  1. 워드를 검수하고 메모를 단다
  2. **스킬을 먼저 고치지 않는다.** 메모에 답글을 달면서 보고서 내용 자체를
     변경 내용 추적(track)으로 고친다
  3. 소유자가 그 파일을 다시 검수해 최종 양식을 확정한다
  4. 그 양식이 나오도록 스킬을 고친다
  5. 같은 내용이 재현되는지 테스트한다

이 스크립트는 1 에서 2 로 넘어가는 자리다. 메모를 읽기만 한다 - 문서를
고치지 않고, 저장하지도 않는다. 고치는 것은 `77_apply_review.py` 다.

워드가 깔려 있어야 한다(COM). python-docx 로는 메모의 앵커와 답글을 제대로
읽을 수 없어서 COM 을 쓴다.

    ..\.venv\Scripts\python.exe -I scripts\76_review_notes.py <워드파일>
"""
import io
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "experiment", "review")


def anchored(c):
    """메모가 가리키는 본문 글자. 범위가 없으면 빈 문자열."""
    try:
        return (c.Scope.Text or "").strip()
    except Exception:
        return ""


def heading_of(c):
    """메모가 달린 자리의 가장 가까운 윗 제목. 어느 절인지 알아야 한다."""
    try:
        rng = c.Scope
        para = rng.Paragraphs(1).Range
        doc = rng.Document
        start = para.Start
        best = ""
        for p in doc.Paragraphs:
            if p.Range.Start > start:
                break
            name = ""
            try:
                name = p.Style.NameLocal or ""
            except Exception:
                pass
            if name.lower().startswith(("heading", "제목")):
                best = (p.Range.Text or "").strip()
        return best
    except Exception:
        return ""


def main():
    if len(sys.argv) < 2:
        print("쓰는 법: 76_review_notes.py <메모 달린 워드파일>")
        return 2
    path = os.path.abspath(sys.argv[1])
    if not os.path.exists(path):
        print("그런 파일이 없다: %s" % path)
        return 2

    import win32com.client as w32
    app = w32.DispatchEx("Word.Application")
    app.Visible = False
    app.DisplayAlerts = 0
    rows = []
    try:
        d = app.Documents.Open(path, ReadOnly=True)
        try:
            for i in range(1, d.Comments.Count + 1):
                c = d.Comments(i)
                rows.append({
                    "n": i,
                    "who": (getattr(c, "Author", "") or "").strip(),
                    "when": str(getattr(c, "Date", "") or ""),
                    "where": heading_of(c),
                    "on": anchored(c),
                    "said": (c.Range.Text or "").strip(),
                })
            revisions = d.Revisions.Count
            paragraphs = d.Paragraphs.Count
        finally:
            d.Close(SaveChanges=0)
    finally:
        app.Quit()

    os.makedirs(OUT, exist_ok=True)
    stem = os.path.splitext(os.path.basename(path))[0]
    dst = os.path.join(OUT, stem + "_notes.md")

    L = []
    L.append("# 검수 메모 - %s" % os.path.basename(path))
    L.append("")
    L.append("메모 %d개 · 이미 들어 있는 수정 %d개 · 단락 %d개"
             % (len(rows), revisions, paragraphs))
    L.append("")
    L.append("**이 파일은 읽기 전용 산출물이다.** 메모에 답글을 달고 본문을")
    L.append("track 으로 고치는 것은 `77_apply_review.py` 가 한다. 스킬은 소유자가")
    L.append("최종 양식을 확정한 뒤에 고친다 - 그 전에 고치면 확정 대상이 움직인다.")
    L.append("")
    if not rows:
        L.append("메모가 하나도 없다. 소유자가 아직 검수하지 않았거나, 메모 대신")
        L.append("변경 내용 추적으로만 고쳤을 수 있다.")
    for r in rows:
        L.append("---")
        L.append("")
        L.append("## 메모 %d%s" % (r["n"], (" - %s" % r["where"]) if r["where"] else ""))
        L.append("")
        if r["on"]:
            L.append("가리키는 글: %s" % r["on"])
            L.append("")
        L.append("소유자: %s" % r["said"])
        L.append("")
        L.append("답글: ")
        L.append("")
        L.append("고칠 것: ")
        L.append("")
    io.open(dst, "w", encoding="utf-8", newline="").write("\n".join(L) + "\n")
    print("메모 %d개 -> %s" % (len(rows), dst))
    for r in rows:
        print("  %2d  %-28s %s" % (r["n"], (r["where"] or "")[:28],
                                   r["said"][:60]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
