# -*- coding: utf-8 -*-
"""
층4-a, PubChem assay summary + ChEMBL mechanism/activity.

과제 내용 1번("각 데이터베이스에서 연관 정보 수집: assay 정보, 유전자, 단백질, pathway")에
직접 대응한다. 그리고 실무적으로는 M1(공통 노드 수)을 살리는 작업이다:
구조화된 FDA 표만으로는 격자 27종 중 유전자가 붙는 약물이 3종뿐이라
오피오이드x벤조 180쌍 중 공유 유전자 노드를 가진 쌍이 0개였다.

레코드 단위
  04_pubchem_assays.csv   한 행 = (물질, assay AID, 표적 유전자, 활성 판정)
                          "Active"는 그 assay 의 판정이지 사람에서의 효과가 아니다.
  04_chembl_targets.csv   한 행 = (물질, ChEMBL 표적, 작용 유형)
                          mechanism 은 ChEMBL 큐레이터가 기록한 '알려진 작용기전'이고,
                          activity 는 개별 실험값이다. 둘을 섞지 않는다.

재개 가능: 응답을 ../data/_cache_layer4a.json 에 캐시한다.
"""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
CACHE = os.path.join(DATA, "_cache_layer4a.json")
UA = "datamining-coursework/1.0 (python-urllib)"
RETRIEVED = time.strftime("%Y-%m-%d")

PUBCHEM = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
CHEMBL = "https://www.ebi.ac.uk/chembl/api/data"

cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
NREQ = [0]


def get(url, key, sleep=0.25, tries=3):
    """JSON GET with cache. Returns (obj_or_None, status)."""
    if key in cache:
        return cache[key], 200
    for i in range(tries):
        NREQ[0] += 1
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                js = json.loads(r.read().decode("utf-8", "replace"))
            cache[key] = js
            time.sleep(sleep)
            return js, 200
        except urllib.error.HTTPError as e:
            if e.code == 404:
                cache[key] = None
                time.sleep(sleep)
                return None, 404
            if e.code in (429, 500, 502, 503) and i < tries - 1:
                time.sleep(4 * (i + 1))
                continue
            return None, e.code
        except Exception:
            if i == tries - 1:
                return None, -1
            time.sleep(3 * (i + 1))
    return None, -1


def flush():
    json.dump(cache, open(CACHE, "w", encoding="utf-8"))


def pubchem_assays(name, cid):
    """CID -> assay summary rows. Target GeneID is what makes a usable node."""
    url = "%s/compound/cid/%s/assaysummary/JSON" % (PUBCHEM, cid)
    js, st = get(url, "pc:%s" % cid)
    if js is None:
        return [], st
    tbl = (js or {}).get("Table", {})
    cols = tbl.get("Columns", {}).get("Column", [])
    rows = []
    for r in tbl.get("Row", []):
        cell = r.get("Cell", [])
        d = dict(zip(cols, cell))
        gene = str(d.get("Target GeneID", "")).strip()
        if not gene or gene in ("", "NULL", "None"):
            continue          # 유전자 표적이 없는 assay 는 노드가 되지 않는다
        rows.append({
            "substance": name,
            "pubchem_cid": cid,
            "aid": d.get("AID"),
            "target_geneid": gene,
            "target_accession": d.get("Target Accession"),
            "activity_outcome": d.get("Activity Outcome"),
            "activity_name": d.get("Activity Name"),
            "activity_value": d.get("Activity Value [uM]"),
            "assay_name": (d.get("Assay Name") or "")[:200],
        })
    return rows, st


def chembl_for(name):
    """name -> molecule_chembl_id -> mechanisms + a bounded slice of activities."""
    q = urllib.parse.quote(name)
    js, st = get("%s/molecule/search?q=%s&format=json&limit=3" % (CHEMBL, q),
                 "cs:%s" % name)
    mols = (js or {}).get("molecules", []) if js else []
    if not mols:
        return [], [], "no ChEMBL molecule matched this name"
    mid = mols[0].get("molecule_chembl_id")
    pref = mols[0].get("pref_name")

    mech_rows = []
    js, _ = get("%s/mechanism?molecule_chembl_id=%s&format=json&limit=50"
                % (CHEMBL, mid), "cm:%s" % mid)
    for m in (js or {}).get("mechanisms", []):
        mech_rows.append({
            "substance": name, "chembl_id": mid, "chembl_pref_name": pref,
            "record_type": "mechanism",
            "target_chembl_id": m.get("target_chembl_id"),
            "action_type": m.get("action_type"),
            "mechanism_of_action": m.get("mechanism_of_action"),
            "max_phase": m.get("max_phase"),
            "standard_type": None, "standard_value": None, "standard_units": None,
            "assay_chembl_id": None,
        })

    act_rows = []
    js, _ = get("%s/activity?molecule_chembl_id=%s&format=json&limit=200"
                % (CHEMBL, mid), "ca:%s" % mid)
    for a in (js or {}).get("activities", []):
        if not a.get("target_chembl_id"):
            continue
        act_rows.append({
            "substance": name, "chembl_id": mid, "chembl_pref_name": pref,
            "record_type": "activity",
            "target_chembl_id": a.get("target_chembl_id"),
            "action_type": None, "mechanism_of_action": None, "max_phase": None,
            "standard_type": a.get("standard_type"),
            "standard_value": a.get("standard_value"),
            "standard_units": a.get("standard_units"),
            "assay_chembl_id": a.get("assay_chembl_id"),
        })
    return mech_rows, act_rows, ""


def chembl_target_genes(target_ids):
    """ChEMBL target -> HGNC gene symbols (a target can have several components)."""
    out = []
    for t in sorted({t for t in target_ids if t}):
        js, _ = get("%s/target/%s?format=json" % (CHEMBL, t), "ct:%s" % t)
        if not js:
            continue
        for comp in js.get("target_components", []):
            sym = None
            for syn in comp.get("target_component_synonyms", []):
                if syn.get("syn_type") == "GENE_SYMBOL":
                    sym = syn.get("component_synonym")
                    break
            out.append({
                "target_chembl_id": t,
                "target_type": js.get("target_type"),
                "target_pref_name": js.get("pref_name"),
                "organism": js.get("organism"),
                "accession": comp.get("accession"),
                "gene_symbol": sym,
            })
    return out


def main():
    tg = pd.read_csv(os.path.join(DATA, "01_incb_targets.csv"),
                     encoding="utf-8-sig").drop_duplicates("name_inn")
    tg["cid"] = pd.to_numeric(tg.pubchem_cid, errors="coerce").astype("Int64")
    print("격자 물질 %d종 | CID 있는 것 %d종" % (len(tg), int(tg.cid.notna().sum())))

    pc_rows, pc_gaps = [], []
    for _, r in tg.iterrows():
        name = str(r.name_inn).lower()
        if pd.isna(r.cid):
            pc_gaps.append({"substance": name, "source": "PubChem",
                            "reason": "no PubChem CID in the identity table"})
            continue
        rows, st = pubchem_assays(name, int(r.cid))
        pc_rows.extend(rows)
        if st != 200:
            pc_gaps.append({"substance": name, "source": "PubChem",
                            "reason": "HTTP %s" % st})
        elif not rows:
            pc_gaps.append({"substance": name, "source": "PubChem",
                            "reason": "assay records exist but none names a target gene"})
        print("  PubChem %-18s %4d rows (HTTP %s)" % (name, len(rows), st))
        if NREQ[0] % 10 == 0:
            flush()
    flush()

    ch_rows, ch_gaps = [], []
    for _, r in tg.iterrows():
        name = str(r.name_inn).lower()
        mech, act, why = chembl_for(name)
        ch_rows.extend(mech)
        ch_rows.extend(act)
        if why:
            ch_gaps.append({"substance": name, "source": "ChEMBL", "reason": why})
        elif not mech and not act:
            ch_gaps.append({"substance": name, "source": "ChEMBL",
                            "reason": "molecule found but no mechanism or activity record"})
        print("  ChEMBL  %-18s mech %2d  act %3d" % (name, len(mech), len(act)))
        if NREQ[0] % 10 == 0:
            flush()
    flush()

    ch = pd.DataFrame(ch_rows)
    tgt = pd.DataFrame(chembl_target_genes(ch.target_chembl_id.tolist()
                                           if not ch.empty else []))
    flush()

    # --- write ----------------------------------------------------------
    pc = pd.DataFrame(pc_rows)
    for df, extra in ((pc, "PubChem PUG REST assaysummary"),
                      (ch, "ChEMBL API (mechanism + activity)"),
                      (tgt, "ChEMBL API (target components)")):
        if not df.empty:
            df["source_db"] = extra
            df["retrieved_date"] = RETRIEVED

    if not pc.empty:
        pc["record_unit"] = "one compound x assay x target gene"
        pc["key_limitation"] = ("Activity Outcome is that assay's call under its own "
                                "protocol; it is not a human effect and assays are not "
                                "comparable to each other.")
    if not ch.empty:
        ch["key_limitation"] = ("record_type separates curated mechanism from individual "
                                "activity measurements; do not rank different targets' "
                                "values against each other.")

    pc.to_csv(os.path.join(DATA, "04_pubchem_assays.csv"), index=False, encoding="utf-8-sig")
    ch.to_csv(os.path.join(DATA, "04_chembl_targets.csv"), index=False, encoding="utf-8-sig")
    tgt.to_csv(os.path.join(DATA, "04_chembl_target_genes.csv"), index=False, encoding="utf-8-sig")
    gaps = pd.DataFrame(pc_gaps + ch_gaps)
    if not gaps.empty:
        gaps["retrieved_date"] = RETRIEVED
    gaps.to_csv(os.path.join(DATA, "04_layer4a_gaps.csv"), index=False, encoding="utf-8-sig")

    # --- 보고 -----------------------------------------------------------
    print("\n요청 %d회" % NREQ[0])
    print("04_pubchem_assays.csv      %6d rows | 물질 %d종 | 유전자 %d개"
          % (len(pc), pc.substance.nunique() if not pc.empty else 0,
             pc.target_geneid.nunique() if not pc.empty else 0))
    print("04_chembl_targets.csv      %6d rows | 물질 %d종"
          % (len(ch), ch.substance.nunique() if not ch.empty else 0))
    print("04_chembl_target_genes.csv %6d rows | 유전자 심볼 %d개"
          % (len(tgt), tgt.gene_symbol.nunique() if not tgt.empty else 0))
    print("04_layer4a_gaps.csv        %6d rows" % len(gaps))

    if not pc.empty:
        n = pc.groupby("substance").target_geneid.nunique().sort_values(ascending=False)
        print("\n유전자 표적이 가장 많은 물질:")
        print(n.head(10).to_string())


if __name__ == "__main__":
    main()
