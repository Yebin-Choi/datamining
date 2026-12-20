# -*- coding: utf-8 -*-
"""
Layer 1 - identity layer.

Input : ../../sample/INCB_PubChem_대조표.xlsx  (course-provided workbook)
Output: ../data/01_incb_fulllist.csv   all Yellow + Green rows (denominator reporting)
        ../data/01_incb_targets.csv    the opioid x benzodiazepine grid candidates
        ../data/01_incb_missing.csv    requested names NOT found in the workbook

Every identifier is taken from the workbook as-is. Nothing is filled in from memory.
"""
import os
import time
import sys
import unicodedata

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)                 # .../final
ROOT = os.path.dirname(PROJ)                 # .../datamining
# 원본 워크북은 저장소 안(final/sample/)에 둔다. 저장소만 받아도 1층이 돌아야 한다.
_CANDIDATES = [
    os.path.join(PROJ, "data", "inputs",
                 "INCB_PubChem_대조표.xlsx"),              # 저장소 안 (기본)
    os.path.join(ROOT, "sample", "INCB_PubChem_대조표.xlsx"),   # 수업 제공 원위치 (하위 호환)
    os.path.join(PROJ, "sample", "INCB_PubChem_대조표.xlsx"),   # 정리 전 위치 (하위 호환)
]
XLSX = next((c for c in _CANDIDATES if os.path.exists(c)), _CANDIDATES[0])
OUT = os.path.join(PROJ, "data")
os.makedirs(OUT, exist_ok=True)

SHEETS = {
    "Yellow List (마약)": ("yellow", "narcotic"),
    "Green List (향정신)": ("green", "psychotropic"),
}

# Grid candidates. These are *requests*; the workbook decides what exists.
OPIOIDS = [
    "CODEINE", "OXYCODONE", "MORPHINE", "FENTANYL", "METHADONE",
    "HYDROCODONE", "HYDROMORPHONE", "OXYMORPHONE", "BUPRENORPHINE",
    "PETHIDINE", "TRAMADOL", "DIHYDROCODEINE", "TILIDINE",
]
BENZOS = [
    "DIAZEPAM", "ALPRAZOLAM", "LORAZEPAM", "CLONAZEPAM", "MIDAZOLAM",
    "TEMAZEPAM", "NITRAZEPAM", "OXAZEPAM", "TRIAZOLAM", "FLUNITRAZEPAM",
    "CHLORDIAZEPOXIDE", "BROMAZEPAM", "ESTAZOLAM", "CLOBAZAM", "ZOLPIDEM",
]

COLMAP = {
    "IDS 코드": "ids_code",
    "스케줄": "schedule",
    "약물명(일반명/INN)": "name_inn",
    "기타명(다른 일반명)": "name_other",
    "CAS Number (INCB 기재)": "cas_incb",
    "화학명 (INCB 원문)": "chem_name_incb",
    "원본 PDF 페이지": "source_pdf_page",
    "IUPAC명 (PubChem)": "iupac_pubchem",
    "분자식": "molecular_formula",
    "분자량": "molecular_weight",
    "SMILES (Isomeric)": "smiles_isomeric",
    "InChIKey": "inchikey",
    "InChI": "inchi",
    "CID": "pubchem_cid",
    "PubChem 링크": "pubchem_url",
    "조회 방법 (참고 등급)": "lookup_method_grade",
    "조회 키": "lookup_key",
    "검토 사항": "review_note",
}


def norm(s):
    """Uppercase, strip accents/space/hyphen so 'Chlordiazepoxide' == 'CHLORDIAZEPOXIDE'."""
    if not isinstance(s, str):
        return ""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return "".join(c for c in s.upper() if c.isalnum())


def main():
    if not os.path.exists(XLSX):
        sys.exit("workbook not found: %s" % XLSX)

    frames = []
    for sheet, (listcol, cls) in SHEETS.items():
        df = pd.read_excel(XLSX, sheet_name=sheet)
        missing_cols = [c for c in COLMAP if c not in df.columns]
        if missing_cols:
            sys.exit("sheet %r missing expected columns: %s" % (sheet, missing_cols))
        df = df[list(COLMAP)].rename(columns=COLMAP)
        df.insert(0, "incb_list", listcol)
        df.insert(1, "substance_class", cls)
        df.insert(2, "source_sheet", sheet)
        frames.append(df)

    full = pd.concat(frames, ignore_index=True)
    full["source_db"] = "INCB (via course workbook INCB_PubChem_대조표.xlsx)"
    full["source_version"] = "Yellow List 65th (2026-07) / Green List 36th; workbook dated 2026-10-31"
    # 다른 수집 스크립트와 달리 이 파일에는 수집일 열이 없었다. 그래서 근거표가
    # 자기 실행 날짜를 찍었고, 27행의 출처 날짜가 며칠씩 틀렸다. PubChem 조회가
    # 실제로 일어나는 때가 이 스크립트를 도는 때이므로 여기서 적는다.
    full["retrieved_date"] = time.strftime("%Y-%m-%d")
    # CID arrives as float because of blanks; keep it as a nullable integer string.
    full["pubchem_cid"] = (
        pd.to_numeric(full["pubchem_cid"], errors="coerce").astype("Int64").astype("string")
    )
    full["name_key"] = full["name_inn"].map(norm)
    full["name_other_key"] = full["name_other"].map(norm)

    p_full = os.path.join(OUT, "01_incb_fulllist.csv")
    full.drop(columns=["name_key", "name_other_key"]).to_csv(
        p_full, index=False, encoding="utf-8-sig"
    )

    # --- target grid -------------------------------------------------------
    rows, missing = [], []
    for role, names in (("opioid", OPIOIDS), ("benzodiazepine_or_zdrug", BENZOS)):
        for want in names:
            k = norm(want)
            hit = full[(full["name_key"] == k) | (full["name_other_key"] == k)]
            if hit.empty:
                missing.append(
                    {"requested_name": want, "grid_role": role,
                     "reason": "not listed in INCB Yellow/Green workbook"}
                )
                continue
            for _, r in hit.iterrows():
                rec = r.drop(labels=["name_key", "name_other_key"]).to_dict()
                rec["grid_role"] = role
                rec["requested_name"] = want
                rows.append(rec)

    tgt = pd.DataFrame(rows)
    front = ["requested_name", "grid_role", "incb_list", "substance_class",
             "ids_code", "schedule", "name_inn", "pubchem_cid", "cas_incb", "inchikey"]
    tgt = tgt[front + [c for c in tgt.columns if c not in front]]
    p_tgt = os.path.join(OUT, "01_incb_targets.csv")
    tgt.to_csv(p_tgt, index=False, encoding="utf-8-sig")

    p_mis = os.path.join(OUT, "01_incb_missing.csv")
    pd.DataFrame(missing or [{"requested_name": "", "grid_role": "", "reason": ""}]).to_csv(
        p_mis, index=False, encoding="utf-8-sig"
    )

    # --- report -----------------------------------------------------------
    print("full list rows      : %d (yellow %d / green %d)" % (
        len(full), (full.incb_list == "yellow").sum(), (full.incb_list == "green").sum()))
    print("CID present         : %d / %d" % (full.pubchem_cid.notna().sum(), len(full)))
    print("target rows matched : %d" % len(tgt))
    for role in ("opioid", "benzodiazepine_or_zdrug"):
        got = sorted(tgt.loc[tgt.grid_role == role, "requested_name"].unique())
        print("  %-24s %2d  %s" % (role, len(got), ", ".join(got)))
    print("NOT in workbook     : %d  %s" % (
        len(missing), ", ".join(m["requested_name"] for m in missing)))
    dup = tgt[tgt.duplicated("requested_name", keep=False)]
    if not dup.empty:
        print("multi-row names (check before joining): %s"
              % ", ".join(sorted(dup.requested_name.unique())))
    print("\nwrote:\n  %s\n  %s\n  %s" % (p_full, p_tgt, p_mis))


if __name__ == "__main__":
    main()
