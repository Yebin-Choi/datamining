# -*- coding: utf-8 -*-
"""교수님 수업 자료의 살충제 조합 자료를 정리하고 여러 DB 로 넓힌다.

왜 이 자료인가
  sample/Insecticide_Ingredient_Combinations_Classroom.xlsx 는 실제 제품 배합
  111건이다. 성분 두 개와 **농도**가 같이 적혀 있다. 우리 FAERS 분석에는 없는
  것이 바로 농도다. 그리고 PBO(피페로닐 부톡사이드)는 살충 활성이 없고 CYP 를
  억제해 상대 성분이 분해되지 않게 만드는, 설계된 상승작용제다.

  우리 32개 의약품은 FDA 라벨 문장 165개를 검토했을 때 전부 CYP '기질' 이고
  '억제제' 가 0종이었다. 대사를 통한 상승작용은 억제제와 기질이 만나야 생긴다.
  이 자료가 그 빠진 절반을 들고 있다.

이 스크립트가 하는 일
  1. 성분명을 정리한다. 원본에는 중복과 오기가 있다.
  2. PubChem 으로 CID, CAS, InChIKey 를 맞춘다. 수업 자료가 INCB 표에서 쓴
     방식과 같다.
  3. 넓힌다: ICE(EPA invitroDB) 시험 종점, AOP-Wiki 스트레서, CTD 질환 문헌.
     살충제는 이 세 자료가 겨냥해 만든 대상이므로, 의약품에서 비었던 칸이
     여기서는 찰 것으로 본다. 그 대비 자체가 결과다.

원본의 정리 대상 (관측한 그대로 적는다)
  PBO 가 두 행으로 나뉘어 있고 한쪽 CAS 가 "18693" 인데 이것은 CAS 가 아니라
  PubChem CID 다. Metofluthrin 과 Methofluthrin 이 같은 CAS 240494-70-6 을
  쓴다. Zeta-Cypermethrin 과 Zeta cypermethrin 이 같은 CAS 를 쓴다.
  페퍼민트오일은 한글로 적힌 식물 추출물이라 단일 구조가 없다.

한계
  배합 농도는 제품 라벨의 함량이지 사람이나 동물이 받은 용량이 아니다.
  제품 배합에 같이 들어 있다는 것은 함께 노출된다는 뜻이지 상승작용의 증거가
  아니다. 상승작용 판단은 기전과 실험값으로 따로 해야 한다.
"""
import csv
import gzip
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
# 화학물질 목록은 과제의 핵심 입력인데 정리 전에는 저장소 밖에만 있었다.
# 이제 저장소 안(data/inputs)을 먼저 본다 (#206).
_BOOK_IN = os.path.join(PROJ, "data", "inputs",
                        "Insecticide_Ingredient_Combinations_Classroom.xlsx")
BOOK = _BOOK_IN if os.path.exists(_BOOK_IN) else os.path.join(
    os.path.dirname(PROJ), "sample",
                    "Insecticide_Ingredient_Combinations_Classroom.xlsx")
TODAY = time.strftime("%Y-%m-%d")

PUG = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
ICE = "https://ice.ntp.niehs.nih.gov/api/v1/search"

LIMIT = ("배합 농도는 제품 라벨 함량이지 생체가 받은 용량이 아니다. 같은 제품에 "
         "들어 있다는 것은 함께 노출된다는 뜻이지 상승작용의 증거가 아니다.")

# 원본에서 관측한 중복과 오기. 고친 이유를 행마다 남긴다.
FIX = {
    "pbo": ("Piperonyl butoxide (PBO)",
            "원본에 PBO 행의 CAS 가 18693 으로 적혀 있는데 이것은 CAS 가 아니라 "
            "PubChem CID 다. 정식 CAS 51-03-6 인 행과 합친다."),
    "methofluthrin": ("Metofluthrin",
                      "같은 CAS 240494-70-6 을 쓰는 철자 변형이다."),
    "zeta cypermethrin": ("Zeta-Cypermethrin",
                          "같은 CAS 52315-07-8 을 쓰는 표기 변형이다."),
}
BOTANICAL = {"페퍼민트오일"}

# PubChem 조회에 쓸 이름. 표시 이름에 괄호나 그리스 문자가 있으면 안 맞는다.
QUERY_NAME = {
    "Piperonyl butoxide (PBO)": "piperonyl butoxide",
    "\u03b1-Cypermethrin": "alpha-cypermethrin",
    "Zeta-Cypermethrin": "zeta-cypermethrin",
    "Pyrethrins": "pyrethrins",
}


def query_name(n):
    if n in QUERY_NAME:
        return QUERY_NAME[n]
    # 끝에 붙은 괄호 약어를 떼어낸다
    return re.sub(r"\s*\([^)]*\)\s*$", "", n).strip()


def get(url, tries=4, raw=False):
    for i in range(tries):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "datamining-coursework/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                b = r.read()
            return b if raw else json.loads(b.decode("utf-8", "replace"))
        except Exception as e:
            if "404" in str(e):
                return None
            if i == tries - 1:
                return None
            time.sleep(1.5 * (i + 1))
    return None


def conc(v):
    """농도 칸을 숫자로 읽는다. 원본에 "0.11~0.125" 같은 범위 표기가 있다.

    범위면 중간값을 쓰고 원문을 따로 남긴다. 임의로 한쪽 끝을 고르면
    농도비가 달라지므로 중간값이 덜 틀린다.
    """
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None, ""
    t = str(v).strip()
    if not t:
        return None, ""
    m = re.split(r"[~\-\u2013\u2014]", t)
    try:
        if len(m) == 2 and m[0].strip() and m[1].strip():
            lo, hi = float(m[0]), float(m[1])
            return (lo + hi) / 2.0, t
        return float(t), ("" if t == str(float(t)) else t)
    except ValueError:
        return None, t


def norm(n):
    s = str(n).strip()
    k = s.lower()
    if k in FIX:
        return FIX[k][0], FIX[k][1]
    return s, ""


def main():
    d = pd.read_excel(BOOK)
    print("원본 배합 %d건" % len(d))

    # ── 1. 성분 정리 ────────────────────────────────────────────────────
    recs = []
    for _, r in d.iterrows():
        for slot, nc, cc, pc in [("active_1", "Ingredient 1", "CAS No. 1",
                                  "Concentration 1 (%)"),
                                 ("active_2", "Ingredient 2", "CAS No. 2",
                                  "Concentration 2 (%)"),
                                 ("surfactant", "Surfactant / Emulsifier",
                                  "CAS No. 3", "Concentration 3 (%)")]:
            if pd.isna(r.get(nc)):
                continue
            name, why = norm(r[nc])
            recs.append({"case_id": r["Case ID"], "slot": slot,
                         "ingredient_raw": str(r[nc]).strip(),
                         "ingredient": name, "cas_raw": r.get(cc),
                         "concentration_pct": conc(r.get(pc))[0],
                         "concentration_raw": conc(r.get(pc))[1],
                         "cleanup_note": why})
    comp = pd.DataFrame(recs)
    comp.to_csv(os.path.join(DATA, "44_insecticide_components.csv"),
                index=False, encoding="utf-8-sig")
    print("성분 행 %d개, 정리 후 서로 다른 이름 %d개"
          % (len(comp), comp.ingredient.nunique()))
    fixed = comp[comp.cleanup_note != ""]
    print("표기를 합친 행 %d개" % len(fixed))

    act = comp[comp.slot.isin(["active_1", "active_2"])]
    names = sorted(set(act.ingredient) - BOTANICAL)
    print("활성성분 %d종 (식물추출물 %d종 제외)"
          % (len(names), len(BOTANICAL & set(act.ingredient))))

    # ── 2. PubChem 신원 ─────────────────────────────────────────────────
    print("\nPubChem 으로 신원을 맞춘다 ...")
    ident, gaps = [], []
    for n in names:
        q = urllib.parse.quote(query_name(n))
        js = get("%s/compound/name/%s/property/"
                 "MolecularFormula,MolecularWeight,CanonicalSMILES,InChIKey,"
                 "IUPACName/JSON" % (PUG, q))
        if not js:
            gaps.append({"ingredient": n, "step": "pubchem_name",
                         "reason": "no_match", "detail": ""})
            continue
        p = js["PropertyTable"]["Properties"][0]
        cid = p.get("CID")
        syn = get("%s/compound/cid/%s/synonyms/JSON" % (PUG, cid))
        cas = ""
        if syn:
            for s in (syn["InformationList"]["Information"][0]
                      .get("Synonym", [])):
                if re.fullmatch(r"\d{2,7}-\d{2}-\d", s):
                    cas = s
                    break
        obs = sorted({str(c).strip() for c in
                      act[act.ingredient == n].cas_raw.dropna()})
        ident.append({
            "ingredient": n, "pubchem_cid": cid, "cas_pubchem": cas,
            "cas_in_workbook": "; ".join(obs),
            "cas_agrees": (cas in obs) if cas else "",
            "inchikey": p.get("InChIKey"), "iupac_name": p.get("IUPACName"),
            "molecular_formula": p.get("MolecularFormula"),
            "molecular_weight": p.get("MolecularWeight"),
            "smiles": p.get("CanonicalSMILES"),
            "n_cases": int((act.ingredient == n).sum()),
            "source_db": "PubChem PUG REST",
            "source_url": "https://pubchem.ncbi.nlm.nih.gov/compound/%s" % cid,
            "retrieved_date": TODAY, "limitation": LIMIT,
        })
        print("   %-28s CID %-9s CAS %-14s 배합 %d건"
              % (n, cid, cas or "없음", int((act.ingredient == n).sum())))
        time.sleep(0.25)

    idf = pd.DataFrame(ident)
    idf.to_csv(os.path.join(DATA, "44_insecticide_identity.csv"),
               index=False, encoding="utf-8-sig")
    bad = idf[idf.cas_agrees == False]  # noqa: E712
    if len(bad):
        print("\n수업 자료 CAS 와 PubChem CAS 가 다른 성분 %d개" % len(bad))
        print(bad[["ingredient", "cas_pubchem", "cas_in_workbook"]]
              .to_string(index=False))

    # ── 3. ICE 신경 종점: 접근 불가로 기록한다 ─────────────────────────
    # 2026-12-19 확인. https://ice.ntp.niehs.nih.gov/api/v1/search 가 단일
    # 질의에 71초 타임아웃으로 응답하지 않는다. 봇 차단 우회는 하지 않는다.
    # 사유를 남기고 건너뛴다. 23_ice_all_endpoints.csv 는 그 전에 받은 것이다.
    print("\nICE 는 건너뛴다. API 가 응답하지 않는다 (타임아웃).")
    for _, r in idf.iterrows():
        gaps.append({"ingredient": r.ingredient, "step": "ice",
                     "reason": "access_blocked_timeout",
                     "detail": "ice.ntp.niehs.nih.gov API 무응답 (2026-12-19 확인). "
                               "우회하지 않음"})
    pd.DataFrame([], columns=["ingredient", "casrn", "assay", "endpoint",
                              "value", "unit", "is_neuro", "source_db",
                              "source_url", "retrieved_date", "limitation"]
                 ).to_csv(os.path.join(DATA,
                                       "44_insecticide_ice_endpoints.csv"),
                          index=False, encoding="utf-8-sig")

    # ── 4. AOP-Wiki 스트레서 ───────────────────────────────────────────
    print("\nAOP-Wiki 스트레서를 CASRN 으로 맞춘다 ...")
    src = os.path.join(DATA, "_parts", "aopwiki", "aop-wiki-xml.gz")
    aop_rows = []
    if os.path.exists(src):
        import xml.etree.ElementTree as ET
        NS = "{http://www.aopkb.org/aop-xml}"
        chem, stress, aops = {}, {}, []
        with gzip.open(src, "rt", encoding="utf-8", errors="replace") as f:
            for ev, el in ET.iterparse(f, events=("end",)):
                if el.tag == NS + "chemical":
                    c = el.find(NS + "casrn")
                    n = el.find(NS + "preferred-name")
                    chem[el.get("id")] = ((c.text or "").strip() if c is not None else "",
                                          (n.text or "").strip() if n is not None else "")
                    el.clear()
                elif el.tag == NS + "stressor":
                    refs = [x.get("chemical-id") for x in el.findall(
                        NS + "chemicals/" + NS + "chemical-initiator")]
                    nm = el.find(NS + "name")
                    stress[el.get("id")] = ([r for r in refs if r],
                                            (nm.text or "").strip() if nm is not None else "")
                    el.clear()
                elif el.tag == NS + "aop":
                    ti = el.find(NS + "title")
                    aops.append((el.get("id"),
                                 (ti.text or "").strip() if ti is not None else "",
                                 [s.get("stressor-id") for s in el.findall(
                                     NS + "aop-stressors/" + NS + "aop-stressor")]))
                    el.clear()
        want = {}
        for _, r in idf.iterrows():
            if r.cas_pubchem:
                want[r.cas_pubchem] = r.ingredient
        cids = {k for k, (c, _) in chem.items() if c in want}
        sids = {k for k, (refs, _) in stress.items() if set(refs) & cids}
        for aid, title, ss in aops:
            hit = set(ss) & sids
            if not hit:
                continue
            ing = sorted({want[chem[c][0]] for s in hit
                          for c in stress[s][0] if chem[c][0] in want})
            aop_rows.append({
                "aop_id": aid, "aop_title": title[:220],
                "our_ingredients": "; ".join(ing), "n_ingredients": len(ing),
                "source_db": "AOP-Wiki XML distribution",
                "source_url": "https://aopwiki.org/aops/" + str(aid),
                "retrieved_date": TODAY, "limitation": LIMIT,
            })
        print("   살충제 성분이 스트레서로 등록된 AOP %d개" % len(aop_rows))
        for r in aop_rows[:12]:
            print("      %-52s %s" % (r["aop_title"][:52], r["our_ingredients"]))
    else:
        gaps.append({"ingredient": "", "step": "aopwiki",
                     "reason": "xml_not_downloaded", "detail": src})
    pd.DataFrame(aop_rows).to_csv(
        os.path.join(DATA, "44_insecticide_aopwiki.csv"),
        index=False, encoding="utf-8-sig")

    # ── 5. CTD 질환 문헌 ───────────────────────────────────────────────
    print("\nCTD 대량 배포본에서 성분을 찾는다 ...")
    ctd = os.path.join(DATA, "_parts", "ctd", "CTD_chemicals_diseases.csv.gz")
    ctd_rows = []
    if os.path.exists(ctd):
        want = {n.lower() for n in names}
        want |= {n.lower().split("(")[0].strip() for n in names}
        with gzip.open(ctd, "rt", encoding="utf-8", errors="replace") as f:
            for line in f:
                if line.startswith("#"):
                    continue
                p = line.rstrip("\n").split(",")
                if len(p) < 10:
                    continue
                if p[0].strip().lower() in want:
                    ctd_rows.append({
                        "chemical_name": p[0], "chemical_id": p[1],
                        "casrn": p[2], "disease_name": p[3],
                        "disease_id": p[4], "direct_evidence": p[5],
                        "inference_gene": p[6], "inference_score": p[7],
                        "evidence_grade": ("direct_" + p[5].replace("/", "_"))
                        if p[5].strip() else "inferred_via_gene",
                        "source_db": "CTD bulk CTD_chemicals_diseases.csv.gz",
                        "source_url": "https://ctdbase.org/",
                        "retrieved_date": TODAY, "limitation": LIMIT,
                    })
        print("   CTD 행 %d개, 성분 %d종"
              % (len(ctd_rows), len({r["chemical_name"] for r in ctd_rows})))
    else:
        gaps.append({"ingredient": "", "step": "ctd",
                     "reason": "bulk_file_missing", "detail": ctd})
    pd.DataFrame(ctd_rows).to_csv(
        os.path.join(DATA, "44_insecticide_ctd.csv"),
        index=False, encoding="utf-8-sig")

    pd.DataFrame(gaps or [], columns=["ingredient", "step", "reason", "detail"]
                 ).to_csv(os.path.join(DATA, "44_insecticide_gaps.csv"),
                          index=False, encoding="utf-8-sig")

    # ── 6. 두 성분 배합: 상승작용을 볼 수 있는 배합 ─────────────────────
    two = d[d["Ingredient 2"].notna()].copy()
    rows = []
    for _, r in two.iterrows():
        a, _ = norm(r["Ingredient 1"])
        b, _ = norm(r["Ingredient 2"])
        ca, ra = conc(r["Concentration 1 (%)"])
        cb, rb = conc(r["Concentration 2 (%)"])
        both = ca is not None and cb is not None
        rows.append({
            "case_id": r["Case ID"], "ingredient_a": a, "ingredient_b": b,
            "conc_a_pct": ca, "conc_b_pct": cb,
            "conc_a_raw": ra, "conc_b_raw": rb,
            "has_both_concentrations": both,
            "ratio_a_over_b": (ca / cb) if (both and cb != 0) else None,
            "involves_pbo": ("piperonyl" in (a + b).lower()
                             or "pbo" in (a + b).lower()),
            "surfactant": r.get("Surfactant / Emulsifier"),
            "source_db": "course workbook "
                         "Insecticide_Ingredient_Combinations_Classroom.xlsx",
            "retrieved_date": TODAY, "limitation": LIMIT,
        })
    cmb = pd.DataFrame(rows)
    cmb.to_csv(os.path.join(DATA, "44_insecticide_combinations.csv"),
               index=False, encoding="utf-8-sig")
    print("\n활성성분 2종 배합 %d건, 두 농도가 다 있는 배합 %d건, PBO 포함 %d건"
          % (len(cmb), int(cmb.has_both_concentrations.sum()),
             int(cmb.involves_pbo.sum())))
    print(cmb[cmb.involves_pbo][["case_id", "ingredient_a", "conc_a_pct",
                                 "ingredient_b", "conc_b_pct",
                                 "ratio_a_over_b"]].to_string(index=False))
    print("\n끝")


if __name__ == "__main__":
    main()
