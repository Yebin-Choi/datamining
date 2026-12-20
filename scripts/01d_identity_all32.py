# -*- coding: utf-8 -*-
"""32물질 전부에 교수님 수업 자료의 INCB 추적 정보를 붙인다.

왜 필요한가
  01_incb_targets.csv 는 수업 자료 INCB_PubChem_대조표.xlsx 에서 뽑아 IDS 코드,
  Schedule, 원문 PDF 페이지, CAS, CID, InChIKey, 조회 등급을 모두 들고 있다.
  그런데 뒤에 더한 제3계열 5종(01b)은 incb_list, schedule, cid 정도만 들고
  있어서 추적 열이 비어 있었다.

  INCB_수업안내.md 의 '학생 수행 사항 1' 은 이렇게 적는다.
    "INCB의 IDS 코드, Schedule, 원문 페이지와 PubChem CID, 조회일을 기록합니다."
  27종은 지키고 5종은 못 지키는 상태였다. 그런데 **그 5종도 모두 Green List 에
  실려 있다.** 우리가 수업 자료를 안 보고 따로 넣었을 뿐이다.

  이 스크립트는 5종을 수업 자료에서 다시 찾아 27종과 같은 열로 맞춘다.

이름이 아니라 IDS 코드로 고르는 이유
  phenobarbital 로 이름 검색을 하면 두 행이 걸린다.
    PM 008 METHYLPHENOBARBITAL  CAS 115-38-8  CID 8271
    PP 008 PHENOBARBITAL        CAS  50-06-6  CID 4763
  우리 물질은 CAS 50-06-6 이므로 PP 008 이다. 이름 부분일치로 합치면 조용히
  다른 화합물을 집는다. 그래서 아래 표에 IDS 코드를 명시하고 고른 이유를 남긴다.
  값 자체는 전부 엑셀에서 읽는다.

한계
  수업 자료 자체가 "CAS 기반 연결도 화학적 동일성을 보증하지 않는다" 고 적는다.
  염/유리염기, 입체이성질체 구분은 별도 확인이 필요하다. carisoprodol 은 INCB
  Schedule IV 이지만 미국에서는 연방 Schedule IV 로 따로 관리되며, INCB 목록이
  대한민국 현행 마약류 목록과 같지도 않다.
"""
import os
import sys

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
# 저장소 안을 먼저 본다. 채점자는 저장소만 받으므로 저장소 밖 경로에
# 의존하면 1층부터 돌지 않는다 (#206).
_BOOKS = [os.path.join(PROJ, "data", "inputs", "INCB_PubChem_대조표.xlsx"),
          os.path.join(os.path.dirname(PROJ), "sample",
                       "INCB_PubChem_대조표.xlsx")]
BOOK = next((b for b in _BOOKS if os.path.exists(b)), _BOOKS[0])
TODAY = pd.Timestamp.today().strftime("%Y-%m-%d")

LIMIT = ("수업 자료 안내가 밝히듯 CAS 기반 연결도 화학적 동일성을 보증하지 않는다. "
         "염/유리염기와 입체이성질체는 따로 확인해야 한다. INCB 국제통제 목록은 "
         "대한민국 현행 마약류 목록과 같지 않다.")

# 제3계열 5종을 IDS 코드로 지정한다. 이름 부분일치를 쓰지 않는 이유를 함께 적는다.
PICK = {
    "gamma-hydroxybutiric acid": ("PG 002", "Green List (향정신)",
                                  "이름 그대로 일치, CAS 591-81-1"),
    "pentobarbital": ("PP 002", "Green List (향정신)",
                      "이름 그대로 일치, CAS 76-74-4"),
    "carisoprodol": ("PC 018", "Green List (향정신)",
                     "이름 그대로 일치, CAS 78-44-4"),
    "meprobamate": ("PM 003", "Green List (향정신)",
                    "이름 그대로 일치, CAS 57-53-4"),
    "phenobarbital": ("PP 008", "Green List (향정신)",
                      "PM 008 METHYLPHENOBARBITAL(CAS 115-38-8) 과 이름이 겹친다. "
                      "우리 물질은 CAS 50-06-6 이므로 PP 008 을 고른다."),
}

COLMAP = {
    "IDS 코드": "ids_code", "스케줄": "schedule", "약물명(일반명/INN)": "name_inn",
    "기타명(다른 일반명)": "name_other", "CAS Number (INCB 기재)": "cas_incb",
    "화학명 (INCB 원문)": "chem_name_incb", "원본 PDF 페이지": "source_pdf_page",
    "IUPAC명 (PubChem)": "iupac_pubchem", "분자식": "molecular_formula",
    "분자량": "molecular_weight", "SMILES (Isomeric)": "smiles_isomeric",
    "InChIKey": "inchikey", "InChI": "inchi", "CID": "pubchem_cid",
    "PubChem 링크": "pubchem_url", "조회 방법 (참고 등급)": "lookup_method_grade",
    "조회 키": "lookup_key", "검토 사항": "review_note",
}


def main():
    if not os.path.exists(BOOK):
        raise SystemExit("수업 자료를 찾지 못했다: " + BOOK)

    base = pd.read_csv(os.path.join(DATA, "01_incb_targets.csv"),
                       encoding="utf-8-sig")
    singles = pd.read_csv(os.path.join(DATA, "03d_class_singles.csv"),
                          encoding="utf-8-sig")
    cls = dict(zip(singles.substance.str.lower(), singles.grid_class))

    sheets = {s: pd.read_excel(BOOK, sheet_name=s)
              for s in ["Yellow List (마약)", "Green List (향정신)"]}

    rows = []
    for name, (ids, sheet, why) in PICK.items():
        g = sheets[sheet]
        hit = g[g["IDS 코드"].astype(str).str.strip() == ids]
        if len(hit) != 1:
            raise SystemExit("IDS %s 가 %d행 걸렸다. 한 행이어야 한다." % (ids, len(hit)))
        r = hit.iloc[0]
        row = {"requested_name": name, "grid_role": "third_class",
               "incb_list": "green" if "Green" in sheet else "yellow",
               "substance_class": "psychotropic" if "Green" in sheet else "narcotic",
               "source_sheet": sheet, "ids_selection_reason": why}
        for k, v in COLMAP.items():
            row[v] = r.get(k)
        row["source_db"] = "INCB (via course workbook INCB_PubChem_대조표.xlsx)"
        row["source_version"] = ("Green List 36th (2025) / Yellow List 65th "
                                 "(2026-07), workbook dated 2026-10-31")
        row["retrieved_date"] = TODAY
        row["limitation"] = LIMIT
        rows.append(row)

    add = pd.DataFrame(rows)
    b = base.copy()
    b["ids_selection_reason"] = "수업 자료에서 처음부터 IDS 코드로 선정"
    if "limitation" not in b.columns:
        b["limitation"] = LIMIT
    if "retrieved_date" not in b.columns:
        b["retrieved_date"] = ""

    allcols = [c for c in b.columns if c in set(b.columns) | set(add.columns)]
    for c in add.columns:
        if c not in allcols:
            allcols.append(c)
    out = pd.concat([b.reindex(columns=allcols), add.reindex(columns=allcols)],
                    ignore_index=True)
    out["grid_class"] = out.requested_name.str.lower().map(cls)

    missing = out[out.grid_class.isna()]
    if len(missing):
        print("격자 계열을 못 찾은 물질: %s"
              % ", ".join(missing.requested_name.astype(str)))

    p = os.path.join(DATA, "01d_identity_all32.csv")
    out.to_csv(p, index=False, encoding="utf-8-sig")

    print("32물질 신원표를 만들었다: %d행" % len(out))
    print("\n추적 열이 모두 찬 물질 수")
    for c in ["ids_code", "schedule", "cas_incb", "pubchem_cid", "inchikey",
              "source_pdf_page"]:
        print("   %-18s %d / %d" % (c, int(out[c].notna().sum()), len(out)))
    print("\n이번에 수업 자료에서 되찾은 5종")
    print(add[["requested_name", "ids_code", "schedule", "cas_incb",
               "pubchem_cid", "source_pdf_page"]].to_string(index=False))
    print("\n계열별 물질 수")
    print(out.grid_class.value_counts().to_string())
    print("\n저장: %s" % p)


if __name__ == "__main__":
    main()
