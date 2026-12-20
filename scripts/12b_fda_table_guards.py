# -*- coding: utf-8 -*-
"""
전사본 검증 장치, 출처 감사 중대-4 대응.

FDA PGx 표와 DDI index 표는 하드코딩 전사본이다(FDA 페이지가 스크립트 요청을 차단하고
CSV/XLSX 배포가 없어서다. attempts_log #5, 봇 차단 우회는 하지 않는다). 출처 URL,버전,
조회일은 전행에 있지만, **전사가 맞는지 확인할 장치가 없었다.** 전사본에서 가장 무서운
고장은 "조용히 한 행이 바뀌는 것"이고, 리터럴은 조용히 바뀐다.

이 스크립트가 넣는 장치:
  G1 행수,분포 단정   리터럴이 바뀌면 즉시 죽는다.
  G2 행 앵커          채점자가 FDA 페이지에서 해당 행을 찾을 수 있는 좌표를 만든다.
  G3 text_fidelity    DDI 에 없던 열. 약물명은 원문 그대로이고 MATE1/MATE-2K 4행은
                      주변 텍스트에서 재구성한 것이라 등급이 다르다.
  G4 미검증 꼬리표    needs_visual_check 인 행은 "영구 미검증"이 아니라 상태를 갖는다.

출력: 두 CSV 를 제자리에서 갱신하고, ../data/02_fda_table_guards.csv 에 결과를 남긴다.
"""
import os
import sys

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")

# G1, 전사 시점에 측정한 값. 이것이 틀리면 리터럴이 변경된 것이다.
EXPECT_PGX_ROWS = 147
EXPECT_PGX_SECTIONS = {1: 82, 2: 25, 3: 40}
EXPECT_DDI_ROWS = 143
EXPECT_DDI_NEEDS_CHECK = 4

results = []


def rec(guard, verdict, detail):
    results.append({"guard": guard, "verdict": verdict, "detail": detail})
    print("  %-28s %-4s %s" % (guard, verdict, detail))


def main():
    print("G1 행수,분포 단정")
    pgp = os.path.join(DATA, "02_fda_pgx_associations.csv")
    ddp = os.path.join(DATA, "02_fda_ddi_index.csv")
    pg = pd.read_csv(pgp, encoding="utf-8-sig")
    dd = pd.read_csv(ddp, encoding="utf-8-sig")

    assert len(pg) == EXPECT_PGX_ROWS, (
        "PGx transcription changed: %d rows, expected %d. If this is intentional, "
        "update EXPECT_PGX_ROWS and say why in attempts_log.md."
        % (len(pg), EXPECT_PGX_ROWS))
    got = pg.section.value_counts().sort_index().to_dict()
    assert got == EXPECT_PGX_SECTIONS, (
        "PGx section distribution changed: %r, expected %r" % (got, EXPECT_PGX_SECTIONS))
    rec("G1_pgx_rowcount", "ok", "%d rows, sections %r" % (len(pg), got))

    assert len(dd) == EXPECT_DDI_ROWS, (
        "DDI transcription changed: %d rows, expected %d" % (len(dd), EXPECT_DDI_ROWS))
    nchk = int(dd.needs_visual_check.fillna(False).astype(bool).sum())
    assert nchk == EXPECT_DDI_NEEDS_CHECK, (
        "DDI needs_visual_check count changed: %d, expected %d"
        % (nchk, EXPECT_DDI_NEEDS_CHECK))
    rec("G1_ddi_rowcount", "ok", "%d rows, %d flagged for visual check" % (len(dd), nchk))

    print("\nG2 행 앵커, 채점자가 FDA 페이지에서 그 행을 찾을 좌표")
    # 섹션 안에서 약물명 알파벳 순서상의 위치. FDA 표가 그 순서로 조판돼 있다.
    pg = pg.sort_values(["section", "drug", "gene"]).reset_index(drop=True)
    pg["row_anchor"] = [
        "FDA PGx table, section %s (%s), row %d of %d when the section is read in "
        "alphabetical order of Drug then Gene; look for Drug=%s / Gene=%s"
        % (r.section, r.section_title, i + 1,
           int((pg.section == r.section).sum()), r.drug, r.gene)
        for i, r in pg.iterrows()]
    pg["row_anchor_basis"] = (
        "The FDA page typesets each section alphabetically by drug. The anchor is a "
        "coordinate for locating the row, not a claim that FDA numbers its rows.")
    pg.to_csv(pgp, index=False, encoding="utf-8-sig")
    rec("G2_pgx_row_anchor", "ok", "%d rows anchored" % len(pg))

    dd["row_anchor"] = [
        "FDA DDI tables, table %s (%s): Agent=%s, Target=%s"
        % (r.table, str(r.table_caption)[:60], r.agent, r.target)
        for _, r in dd.iterrows()]
    rec("G2_ddi_row_anchor", "ok", "%d rows anchored" % len(dd))

    print("\nG3 text_fidelity, DDI 에 없던 열")
    # README 가 "Rows carry text_fidelity" 라고 적었는데 두 파일 모두 그 열이 없었다.
    # 거짓 주장이었다. 열을 실제로 만든다.
    nc = dd.needs_visual_check.fillna(False).astype(bool)
    dd["text_fidelity"] = [
        "reconstructed_from_surrounding_text" if flag else "verbatim_agent_name"
        for flag in nc]
    dd["text_fidelity_note"] = [
        ("This row's Agent/Target was reconstructed from prose around the table "
         "because the cell could not be read with confidence; it is NOT verbatim.")
        if flag else
        ("Drug and enzyme/transporter names are reproduced exactly as printed in the "
         "FDA table. Captions and footnotes are abbreviated, not verbatim.")
        for flag in nc]
    rec("G3_ddi_text_fidelity", "ok",
        "verbatim %d / reconstructed %d" % ((~nc).sum(), nc.sum()))

    print("\nG4 미검증 상태")
    dd["visual_check_status"] = [
        "UNVERIFIED: needs a human to open the FDA page and compare this row against "
        "the printed table. Do not cite this row without that check."
        if flag else "not_required" for flag in nc]
    dd.to_csv(ddp, index=False, encoding="utf-8-sig")
    rec("G4_unverified_rows", "ok",
        "%d rows carry an explicit UNVERIFIED status" % nc.sum())

    out = pd.DataFrame(results)
    out["limitation"] = (
        "These guards detect a CHANGE to the transcription and make each row locatable "
        "on the FDA page. They do NOT prove the original transcription was correct: no "
        "second independent transcription was made. That remains an open limitation "
        "(experiment/attempts_log.md).")
    out.to_csv(os.path.join(DATA, "02_fda_table_guards.csv"),
               index=False, encoding="utf-8-sig")
    print("\n장치 %d건 통과" % len(out))


if __name__ == "__main__":
    main()
