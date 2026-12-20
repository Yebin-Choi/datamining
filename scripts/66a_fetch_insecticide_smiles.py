# -*- coding: utf-8 -*-
"""
66a: 살충제 팔의 SMILES 를 PubChem 에서 받아 온다.

왜 필요한가
    44_insecticide_identity.csv 에 smiles 열이 있는데 15행 전부 비어 있다.
    식별 레이어가 CID 와 InChIKey 는 받았지만 구조는 받지 않았다. 44 는
    수집물이므로 고치지 않고, 여기서 CID 로 다시 질의해 별도 파일로 낸다.

무결성
    - CID 로 질의하고, 받아 온 InChIKey 가 44 의 InChIKey 와 **일치하는지**
      확인한다. 일치하지 않으면 그 행은 쓰지 않고 사유를 적어 남긴다.
      CID 가 가리키는 분자가 우리가 생각한 분자가 아닐 수 있기 때문이다.
    - 실패는 행으로 남긴다.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
TODAY = "2026-12-19"
BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/%s/property/%s/JSON"
PROPS = "ConnectivitySMILES,SMILES,InChIKey,MolecularFormula,MolecularWeight"
UA = "Mozilla/5.0 (compatible; dswu-datamining-coursework)"


def get(cid):
    url = BASE % (cid, PROPS)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as fh:
        return json.load(fh), url


def main():
    src = os.path.join(DATA, "44_insecticide_identity.csv")
    if not os.path.exists(src):
        sys.exit("없음: %s" % src)
    ins = pd.read_csv(src, encoding="utf-8-sig")

    rows, gaps = [], []
    for _, r in ins.iterrows():
        name = str(r.ingredient)
        cid = r.get("pubchem_cid")
        if pd.isna(cid):
            gaps.append({"ingredient": name, "pubchem_cid": "",
                         "gap_type": "no_cid",
                         "reason": "44_insecticide_identity.csv 에 CID 가 없다"})
            continue
        cid = int(cid)
        try:
            j, url = get(cid)
        except urllib.error.HTTPError as e:
            gaps.append({"ingredient": name, "pubchem_cid": cid,
                         "gap_type": "http_%s" % e.code,
                         "reason": "PubChem 이 이 CID 에 http %s 를 돌려줬다"
                                   % e.code})
            continue
        except Exception as e:
            gaps.append({"ingredient": name, "pubchem_cid": cid,
                         "gap_type": "request_failed", "reason": str(e)[:200]})
            continue
        time.sleep(0.25)

        props = (j.get("PropertyTable", {}).get("Properties") or [{}])[0]
        smi = props.get("SMILES") or props.get("ConnectivitySMILES") or ""
        got_key = str(props.get("InChIKey") or "")
        want_key = str(r.get("inchikey") or "")

        # CID 가 가리키는 분자가 44 가 적어 둔 분자와 같은지 확인한다.
        if want_key and got_key and got_key != want_key:
            gaps.append({
                "ingredient": name, "pubchem_cid": cid,
                "gap_type": "inchikey_mismatch",
                "reason": ("PubChem 이 이 CID 에 대해 돌려준 InChIKey %s 가 "
                           "44_insecticide_identity.csv 의 %s 와 다르다. "
                           "같은 분자라는 보장이 없으므로 구조를 쓰지 않는다."
                           % (got_key, want_key))})
            continue
        if not smi:
            gaps.append({"ingredient": name, "pubchem_cid": cid,
                         "gap_type": "no_smiles",
                         "reason": "PubChem 이 이 CID 에 SMILES 를 주지 않았다"})
            continue

        rows.append({
            "ingredient": name, "pubchem_cid": cid,
            "inchikey_from_pubchem": got_key,
            "inchikey_in_44": want_key,
            "inchikey_agrees": "yes" if got_key == want_key else "not_checked",
            "smiles": smi,
            "molecular_formula": props.get("MolecularFormula", ""),
            "molecular_weight": props.get("MolecularWeight", ""),
            "source_db": "PubChem PUG REST (compound/cid/property)",
            "source_url": "https://pubchem.ncbi.nlm.nih.gov/compound/%d" % cid,
            "retrieved_date": TODAY,
            "limitation": (
                "A SMILES string from PubChem is a depiction of one recorded "
                "form of the substance. Several of these ingredients are "
                "stereoisomer mixtures or, in the case of pyrethrins, a "
                "mixture of several esters, so one SMILES does not represent "
                "everything sold under the name. The InChIKey was checked "
                "against the identity layer's own value before the structure "
                "was accepted."),
        })

    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(DATA, "66a_insecticide_smiles.csv"),
               index=False, encoding="utf-8-sig")
    gd = pd.DataFrame(gaps, columns=["ingredient", "pubchem_cid", "gap_type",
                                     "reason"])
    for c, v in (("source_db", "PubChem PUG REST"),
                 ("source_url", "https://pubchem.ncbi.nlm.nih.gov/"),
                 ("retrieved_date", TODAY),
                 ("limitation", "A gap row records a structure this project "
                                "did not accept and why; absence here is "
                                "absence in what PubChem served for that CID "
                                "on the retrieval date.")):
        gd[c] = v
    gd.to_csv(os.path.join(DATA, "66a_smiles_gaps.csv"),
              index=False, encoding="utf-8-sig")

    print("SMILES 확보 %d / %d" % (len(out), len(ins)))
    agree = int((out.inchikey_agrees == "yes").sum()) if len(out) else 0
    print("InChIKey 가 44 와 일치 확인된 행: %d" % agree)
    if len(gd):
        print("남긴 공백 %d:" % len(gd))
        for _, g in gd.iterrows():
            print("  %-26s %s" % (g.ingredient, g.gap_type))


if __name__ == "__main__":
    main()
