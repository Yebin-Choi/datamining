# -*- coding: utf-8 -*-
"""
층4.5, 살충제 성분 15종의 유전자/단백질 기전 수집.

왜 이 층이 필요한가
  44_insecticide_collect.py 는 제품 배합(어떤 성분이 같은 제품에 들어 있는가)만
  모았다. 그것만으로는 "같은 통에 들어 있다"는 사실일 뿐 혼합 독성의 근거가 되지 않는다.
  보고서의 축은 '중추신경 억제성 의약품 32종과 살충제 성분이 **같은 유전자/단백질**을
  건드리는가'이므로, 살충제 쪽에도 약물 쪽과 **동일한 출처·동일한 스키마**의
  유전자 노드가 있어야 두 축을 한 표에서 교차시킬 수 있다.
  그래서 04a/04b/04c 가 32종에 쓴 코드 경로를 그대로 15종에 적용한다.

출처별로 '왜 물어봤는가'
  PubChem BioAssay  : Tox21/ToxCast 계열 스크리닝이 PubChem AID 로 들어와 있어서,
                      살충제처럼 임상약이 아닌 물질도 표적 유전자가 붙을 수 있는
                      거의 유일한 대용량 경로다.
  ChEMBL            : 피레스로이드는 의약품이 아니라 mechanism 레코드는 거의 없지만,
                      활성 측정(activity)과 표적 단백질은 남아 있을 수 있다.
                      이름 검색은 농약에서 자주 실패하므로 InChIKey 로 먼저 조회한다.
  CTD               : 큐레이터가 논문에서 뽑은 화학물질-유전자 상호작용. 살충제 쪽에서
                      실제로 가장 많은 노드를 주는 출처이며, 약물 축(04_ctd_chem_gene.csv)과
                      같은 테이블이므로 연결 비용이 0이다.
  KEGG              : PubChem 이 주는 Entrez GeneID 를 심볼로 바꾸는 데만 쓴다.
                      (04b 와 동일한 경로. hsa: 조회이므로 사람 유전자만 남는다.)

레코드 단위와 출력
  data/45_insecticide_assays.csv       한 행 = (성분 x assay AID x 표적 유전자)
  data/45_insecticide_chembl.csv       한 행 = (성분 x ChEMBL 표적 x mechanism|activity)
  data/45_insecticide_ctd_chem_gene.csv 한 행 = CTD 큐레이션 상호작용 1건
  data/45_insecticide_gene_nodes.csv   한 행 = (성분, 유전자, 그렇게 말한 DB)
                                       -> 04_drug_gene_nodes.csv 와 컬럼이 동일하다.
  data/45_insecticide_mech_gaps.csv    한 행 = (성분, 단계, 사유, 상세) 비거나 실패한 것

정직하게 적어두는 한계
  * Pyrethrins(CAS 8003-34-7)는 단일물질이 아니라 pyrethrin I/II, cinerin, jasmolin 의
    천연 혼합물이다. CID 60202781 은 대표 구조일 뿐이므로 여기서 나온 표적은
    혼합물 전체가 아니라 그 대표 구조에 대한 것이다.
  * Piperonyl butoxide 는 살충 활성이 없는 synergist 다. 노드가 적다고 '무해'가 아니라,
    오히려 CYP 억제를 통해 **다른 물질의 대사를 늦추는** 것이 그 물질의 기능이다.
    혼합 독성 가설에서 PBO 는 표적이 아니라 '대사 차단자'로 읽어야 한다.
  * Zeta-Cypermethrin / α-Cypermethrin 은 cypermethrin 의 이성질체 조성물이다.
    CTD/ChEMBL 은 보통 모체 'Cypermethrin' 으로만 큐레이션한다. 이성질체를 모체로
    확장해 조회한 경우 match_type 컬럼에 isomer_parent 로 남긴다(동일 물질 주장 아님).
  * assay 의 Active 판정은 그 프로토콜 안에서의 판정이지 사람에서의 효과가 아니다.

재개 가능: HTTP 응답은 data/_cache_layer45.json 에, CTD 벌크는 data/_parts/ctd/ 에 캐시한다.
"""
import csv
import gzip
import io
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
CACHE = os.path.join(DATA, "_cache_layer45.json")
CTD_DIR = os.path.join(DATA, "_parts", "ctd")
UA = "datamining-coursework/1.0 (python-urllib)"
RETRIEVED = time.strftime("%Y-%m-%d")

PUBCHEM = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
CHEMBL = "https://www.ebi.ac.uk/chembl/api/data"
CTD_URL = "https://ctdbase.org/reports/CTD_chem_gene_ixns.csv.gz"
CTD_LOCAL = os.path.join(CTD_DIR, "CTD_chem_gene_ixns.csv.gz")

cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
NREQ = [0]
gaps = []


def gap(ingredient, step, reason, detail=""):
    """빈 결과는 조용히 버리지 않는다. 한 행 = (성분, 단계, 사유, 상세)."""
    gaps.append({"ingredient": ingredient, "step": step,
                 "reason": reason, "detail": str(detail)[:300]})


def flush():
    json.dump(cache, open(CACHE, "w", encoding="utf-8"))


def get(url, key, sleep=0.25, tries=3):
    """JSON GET with cache. Returns (obj_or_None, status). 04a 와 같은 패턴."""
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
            if e.code in (403, 418):
                # 봇 차단으로 보이는 응답은 우회하지 않는다. gap 으로 남기고 넘어간다.
                return None, e.code
            if e.code in (429, 500, 502, 503) and i < tries - 1:
                time.sleep(4 * (i + 1))
                continue
            return None, e.code
        except Exception:
            if i == tries - 1:
                return None, -1
            time.sleep(3 * (i + 1))
    return None, -1


def fetch_text(url, key, tries=3, sleep=0.3):
    """텍스트 GET with cache (KEGG 용). Returns (text, status)."""
    if key in cache:
        return cache[key], 200
    for i in range(tries):
        NREQ[0] += 1
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                txt = r.read().decode("utf-8", "replace")
            cache[key] = txt
            time.sleep(sleep)
            return txt, 200
        except urllib.error.HTTPError as e:
            if e.code == 404:
                cache[key] = ""
                return "", 404
            if e.code in (429, 500, 502, 503) and i < tries - 1:
                time.sleep(4 * (i + 1))
                continue
            return None, e.code
        except Exception:
            if i == tries - 1:
                return None, -1
            time.sleep(3 * (i + 1))
    return None, -1


def chunks(seq, n):
    seq = list(seq)
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


# ------------------------------------------------------------------ 별칭
# CTD/ChEMBL 은 이성질체 조성물을 모체 이름으로만 큐레이션하는 경우가 많다.
# 모체로 확장해 조회한 건은 match_type=isomer_parent 로 표시해 동일 물질 주장과 구분한다.
# 'decamethrin' 은 CTD/MeSH 가 deltamethrin 에 쓰는 우선명이다. 이것을 빼면 CTD 에서
# deltamethrin 행 1만여 건이 통째로 사라진다(확인함) — 동의어이지 다른 물질이 아니다.
ALIASES = {
    "Deltamethrin": [("decamethrin", "synonym_mesh", "52820-00-5")],
    "Zeta-Cypermethrin": [("cypermethrin", "isomer_parent", "52315-07-8")],
    "\u03b1-Cypermethrin": [("cypermethrin", "isomer_parent", "52315-07-8"),
                            ("alpha-cypermethrin", "exact_name", "67375-30-8")],
    "Lambda-cyhalothrin": [("cyhalothrin", "isomer_parent", "68085-85-8"),
                           ("lambda-cyhalothrin", "exact_name", "91465-08-6")],
    "d-Phenothrin": [("phenothrin", "exact_name", "26002-80-2"),
                     ("d-phenothrin", "exact_name", "26046-85-5")],
    "Etofenprox": [("ethofenprox", "synonym_spelling", "80844-07-1")],
    "Prallethrin": [("d,d-t80-prallethrin", "synonym_grade", "23031-36-9")],
    "Piperonyl butoxide (PBO)": [("piperonyl butoxide", "exact_name", "51-03-6")],
    "Pyrethrins": [("pyrethrins", "exact_name", "8003-34-7"),
                   ("pyrethrin i", "mixture_component", "121-21-1"),
                   ("pyrethrin ii", "mixture_component", "121-29-9")],
}


def search_names(ingredient):
    """(검색어, match_type, cas) 목록. 기본은 성분명 자체(exact_name)."""
    base = ingredient.split("(")[0].strip().lower()
    out = [(base, "exact_name", "")]
    out.extend(ALIASES.get(ingredient, []))
    seen, uniq = set(), []
    for n, t, c in out:
        if n not in seen:
            seen.add(n)
            uniq.append((n, t, c))
    return uniq


# -------------------------------------------------------------- PubChem
def pubchem_assays(ingredient, cid):
    """CID -> assaysummary. 표적 GeneID 가 있는 행만 노드가 된다 (04a 와 동일)."""
    url = "%s/compound/cid/%s/assaysummary/JSON" % (PUBCHEM, cid)
    js, st = get(url, "pc45:%s" % cid)
    if js is None:
        return [], st
    tbl = (js or {}).get("Table", {})
    cols = tbl.get("Columns", {}).get("Column", [])
    rows = []
    for r in tbl.get("Row", []):
        d = dict(zip(cols, r.get("Cell", [])))
        gene = str(d.get("Target GeneID", "")).strip()
        if not gene or gene in ("", "NULL", "None"):
            continue
        rows.append({
            "substance": ingredient,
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


# --------------------------------------------------------------- ChEMBL
def chembl_molecule(ingredient, inchikey, names):
    """InChIKey -> 실패 시 이름 검색. (chembl_id, pref_name, 조회방법) 반환."""
    if isinstance(inchikey, str) and len(inchikey) > 10:
        js, st = get("%s/molecule?molecule_structures__standard_inchi_key=%s&format=json"
                     % (CHEMBL, urllib.parse.quote(inchikey)), "cmol45:%s" % inchikey)
        mols = (js or {}).get("molecules", []) if js else []
        if mols:
            return mols[0].get("molecule_chembl_id"), mols[0].get("pref_name"), "inchikey"
    for nm, mt, _cas in names:
        js, st = get("%s/molecule/search?q=%s&format=json&limit=3"
                     % (CHEMBL, urllib.parse.quote(nm)), "cs45:%s" % nm)
        mols = (js or {}).get("molecules", []) if js else []
        if mols:
            return (mols[0].get("molecule_chembl_id"), mols[0].get("pref_name"),
                    "name_search:%s" % mt)
    return None, None, ""


def chembl_for(ingredient, inchikey, names):
    """mechanism(큐레이션된 작용기전) + activity(개별 측정값). 섞지 않는다."""
    mid, pref, route = chembl_molecule(ingredient, inchikey, names)
    if not mid:
        return [], [], "no ChEMBL molecule matched this InChIKey or name"

    mech_rows = []
    js, _ = get("%s/mechanism?molecule_chembl_id=%s&format=json&limit=50"
                % (CHEMBL, mid), "cm45:%s" % mid)
    for m in (js or {}).get("mechanisms", []):
        mech_rows.append({
            "substance": ingredient, "chembl_id": mid, "chembl_pref_name": pref,
            "record_type": "mechanism",
            "target_chembl_id": m.get("target_chembl_id"),
            "action_type": m.get("action_type"),
            "mechanism_of_action": m.get("mechanism_of_action"),
            "max_phase": m.get("max_phase"),
            "standard_type": None, "standard_value": None, "standard_units": None,
            "assay_chembl_id": None, "lookup_route": route,
        })

    act_rows = []
    js, _ = get("%s/activity?molecule_chembl_id=%s&format=json&limit=200"
                % (CHEMBL, mid), "ca45:%s" % mid)
    for a in (js or {}).get("activities", []):
        if not a.get("target_chembl_id"):
            continue
        act_rows.append({
            "substance": ingredient, "chembl_id": mid, "chembl_pref_name": pref,
            "record_type": "activity",
            "target_chembl_id": a.get("target_chembl_id"),
            "action_type": None, "mechanism_of_action": None, "max_phase": None,
            "standard_type": a.get("standard_type"),
            "standard_value": a.get("standard_value"),
            "standard_units": a.get("standard_units"),
            "assay_chembl_id": a.get("assay_chembl_id"), "lookup_route": route,
        })
    return mech_rows, act_rows, ""


def chembl_target_genes(target_ids):
    """ChEMBL 표적 -> HGNC 심볼. 한 표적에 구성단백질이 여러 개일 수 있다 (04a 와 동일)."""
    out = {}
    for t in sorted({t for t in target_ids if t}):
        js, _ = get("%s/target/%s?format=json" % (CHEMBL, t), "ct45:%s" % t)
        if not js:
            continue
        comps = []
        for comp in js.get("target_components", []):
            sym = None
            for syn in comp.get("target_component_synonyms", []):
                if syn.get("syn_type") == "GENE_SYMBOL":
                    sym = syn.get("component_synonym")
                    break
            comps.append({"accession": comp.get("accession"), "gene_symbol": sym})
        out[t] = {"target_type": js.get("target_type"),
                  "target_pref_name": js.get("pref_name"),
                  "organism": js.get("organism"),
                  "components": comps}
    return out


# ------------------------------------------------------------------ CTD
def ctd_download():
    """벌크 파일을 data/_parts/ctd/ 에 받아둔다. 이미 있으면 재사용한다."""
    if os.path.exists(CTD_LOCAL) and os.path.getsize(CTD_LOCAL) > 1_000_000:
        print("  CTD 벌크 캐시 재사용 (%.0f MB)" % (os.path.getsize(CTD_LOCAL) / 1e6))
        return True
    os.makedirs(CTD_DIR, exist_ok=True)
    try:
        req = urllib.request.Request(CTD_URL, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=900) as r, \
                open(CTD_LOCAL + ".part", "wb") as f:
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                f.write(b)
        os.replace(CTD_LOCAL + ".part", CTD_LOCAL)
        print("  CTD 벌크 내려받음 (%.0f MB)" % (os.path.getsize(CTD_LOCAL) / 1e6))
        return True
    except urllib.error.HTTPError as e:
        gap("(all)", "CTD", "access_blocked" if e.code in (403, 429) else "HTTP %s" % e.code,
            CTD_URL)
        return False
    except Exception as ex:
        gap("(all)", "CTD", "download failed", repr(ex))
        return False


def ctd_stream(wanted_names, wanted_cas):
    """gzip 스트리밍으로 읽으면서 15종에 해당하는 행만 고른다. 통째로 적재하지 않는다."""
    rows, header = [], None
    n_seen = 0
    try:
        with gzip.open(CTD_LOCAL, "rt", encoding="utf-8", errors="replace") as gz:
            rdr = csv.reader(gz)
            for a in rdr:
                if not a:
                    continue
                if a[0].startswith("#"):
                    if "ChemicalName" in a[0] or (len(a) > 1 and "ChemicalID" in a[1]):
                        header = [c.lstrip("# ").strip() for c in a]
                    continue
                n_seen += 1
                nm = a[0].strip().lower()
                cas = a[2].strip() if len(a) > 2 else ""
                if nm in wanted_names or (cas and cas in wanted_cas):
                    rows.append(a)
    except Exception as ex:
        gap("(all)", "CTD", "stream failed after %d data rows" % n_seen, repr(ex))
    if header is None:
        header = ["ChemicalName", "ChemicalID", "CasRN", "GeneSymbol", "GeneID",
                  "GeneForms", "Organism", "OrganismID", "Interaction",
                  "InteractionActions", "PubMedIDs"]
    print("  CTD 전체 %d행 훑고 %d행 추출" % (n_seen, len(rows)))
    if not rows:
        return pd.DataFrame(columns=header)
    width = len(header)
    rows = [(a + [""] * width)[:width] for a in rows]
    return pd.DataFrame(rows, columns=header)


# ------------------------------------------------------------------ KEGG
def kegg_symbols(gene_ids):
    """Entrez GeneID -> KEGG 심볼. hsa: 조회이므로 사람 유전자만 남는다 (04b 와 동일)."""
    out = {}
    for grp in chunks(sorted(gene_ids), 10):
        q = "+".join("hsa:%s" % g for g in grp)
        txt, _ = fetch_text("https://rest.kegg.jp/list/%s" % q, "kl45:%s" % q)
        if not txt:
            continue
        for line in txt.strip().splitlines():
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            gid = parts[0].split(":")[1]
            out[gid] = parts[1].split(";")[0].split(",")[0].strip()
        flush()
    return out


# ----------------------------------------------------------------- main
NODE_COLS = ["drug", "gene_id", "gene_symbol", "source_db", "evidence_type",
             "evidence_grade", "source_record_id", "note", "retrieved_date",
             "record_unit", "key_limitation"]

NODE_LIMIT = ("Sources are not interchangeable: an assay 'Active' call, a curated "
              "mechanism and a literature-curated CTD interaction are different kinds of "
              "claim. evidence_grade keeps them separable; never pool them silently. "
              "Rows here are insecticide ingredients, not approved drugs, so no "
              "regulatory (grade A) source exists for them.")


def main():
    ident = pd.read_csv(os.path.join(DATA, "44_insecticide_identity.csv"),
                        encoding="utf-8-sig").drop_duplicates("ingredient")
    ident["cid"] = pd.to_numeric(ident.pubchem_cid, errors="coerce").astype("Int64")
    print("살충제 성분 %d종 | CID 있는 것 %d종"
          % (len(ident), int(ident.cid.notna().sum())))

    # ---------------------------------------------------------- PubChem
    print("\n[1/5] PubChem BioAssay")
    pc_rows = []
    for _, r in ident.iterrows():
        name = r.ingredient
        if pd.isna(r.cid):
            gap(name, "PubChem", "no PubChem CID in 44_insecticide_identity.csv")
            continue
        rows, st = pubchem_assays(name, int(r.cid))
        pc_rows.extend(rows)
        if st != 200:
            gap(name, "PubChem",
                "access_blocked" if st in (403, 429) else "HTTP %s" % st,
                "CID %s" % int(r.cid))
        elif not rows:
            gap(name, "PubChem",
                "assay records exist but none names a target gene", "CID %s" % int(r.cid))
        print("  %-26s %5d rows (HTTP %s)" % (name, len(rows), st))
        flush()
    flush()
    pc = pd.DataFrame(pc_rows)

    # ----------------------------------------------------------- ChEMBL
    print("\n[2/5] ChEMBL")
    ch_rows = []
    for _, r in ident.iterrows():
        name = r.ingredient
        mech, act, why = chembl_for(name, r.get("inchikey"), search_names(name))
        ch_rows.extend(mech)
        ch_rows.extend(act)
        if why:
            gap(name, "ChEMBL", why)
        elif not mech and not act:
            gap(name, "ChEMBL", "molecule found but no mechanism or activity record")
        print("  %-26s mech %2d  act %3d" % (name, len(mech), len(act)))
        flush()
    flush()
    ch = pd.DataFrame(ch_rows)

    tinfo = chembl_target_genes(ch.target_chembl_id.tolist() if not ch.empty else [])
    flush()
    if not ch.empty:
        # 표적 정보(종/심볼/accession)를 같은 파일에 붙인다. 한 표적에 구성단백질이
        # 여러 개면 행이 늘어나지만, 그래야 유전자 단위로 노드를 만들 수 있다.
        exp = []
        for rec in ch.to_dict("records"):
            ti = tinfo.get(rec["target_chembl_id"], {})
            comps = ti.get("components") or [{"accession": None, "gene_symbol": None}]
            for c in comps:
                d = dict(rec)
                d["target_type"] = ti.get("target_type")
                d["target_pref_name"] = ti.get("target_pref_name")
                d["organism"] = ti.get("organism")
                d["accession"] = c.get("accession")
                d["gene_symbol"] = c.get("gene_symbol")
                exp.append(d)
        ch = pd.DataFrame(exp)

    # -------------------------------------------------------------- CTD
    print("\n[3/5] CTD chemical-gene interactions")
    # 한 별칭이 여러 성분의 것일 수 있다(cypermethrin -> Zeta- 와 α- 둘 다).
    # dict 에 하나만 담으면 나중 성분이 앞 성분을 덮어써서 한쪽이 통째로 0이 된다.
    # 그래서 이름/CAS -> [(성분, match_type), ...] 로 두고 행을 성분별로 복제한다.
    wanted_names, wanted_cas = {}, {}
    for _, r in ident.iterrows():
        for nm, mt, cas in search_names(r.ingredient):
            wanted_names.setdefault(nm, []).append((r.ingredient, mt))
            if cas:
                wanted_cas.setdefault(cas, []).append((r.ingredient, mt))
        c = str(r.get("cas_pubchem") or "").strip()
        if c:
            wanted_cas.setdefault(c, []).append((r.ingredient, "exact_cas"))
    ct = pd.DataFrame()
    if ctd_download():
        ct = ctd_stream(set(wanted_names), set(wanted_cas))
    if not ct.empty:
        def _owners(row):
            nm = str(row["ChemicalName"]).strip().lower()
            cas = str(row["CasRN"]).strip()
            out = list(wanted_names.get(nm, []))
            seen = {o[0] for o in out}
            for ing, mt in wanted_cas.get(cas, []):
                if ing not in seen:
                    out.append((ing, mt))
                    seen.add(ing)
            return out or [("(unmapped)", "unknown")]
        exp = []
        for rec in ct.to_dict("records"):
            for ing, mt in _owners(rec):
                d = dict(rec)
                d["ingredient"] = ing
                d["match_type"] = mt
                exp.append(d)
        ct = pd.DataFrame(exp)
    for _, r in ident.iterrows():
        if ct.empty or (ct.ingredient == r.ingredient).sum() == 0:
            gap(r.ingredient, "CTD", "no curated chemical-gene interaction under this "
                                     "name or CAS in the bulk file")

    # ------------------------------------------------- 유전자 심볼 변환
    print("\n[4/5] KEGG GeneID -> symbol")
    gids = set()
    if not pc.empty:
        gids |= {str(g) for g in pc.target_geneid.dropna().unique()}
    print("  Entrez GeneID %d개" % len(gids))
    sym = kegg_symbols(gids)
    flush()
    print("  사람 유전자로 확인된 것 %d개 (나머지는 비인간 상동유전자라 버린다)" % len(sym))

    # --------------------------------------------------------- 노드 통합
    print("\n[5/5] 노드 통합")
    nodes = []

    # (a) PubChem: 그 assay 에서 Active 로 판정된 것만. grade C.
    if not pc.empty:
        act = pc[pc.activity_outcome == "Active"]
        for _, r in act.iterrows():
            s = sym.get(str(r.target_geneid))
            if not s:
                continue
            nodes.append({
                "drug": r.substance, "gene_id": str(r.target_geneid), "gene_symbol": s,
                "source_db": "PubChem BioAssay", "evidence_type": "assay_active",
                "evidence_grade": "C", "source_record_id": "AID:%s" % r.aid,
                "note": "Active in this assay only; not a human effect "
                        "(https://pubchem.ncbi.nlm.nih.gov/bioassay/%s)" % r.aid})

    # (b) ChEMBL: 사람 표적이면서 심볼이 붙은 것만. mechanism=B, activity=C.
    if not ch.empty:
        hm = ch[(ch.organism == "Homo sapiens") & ch.gene_symbol.notna()]
        for _, r in hm.iterrows():
            nodes.append({
                "drug": r.substance, "gene_id": None, "gene_symbol": r.gene_symbol,
                "source_db": "ChEMBL",
                "evidence_type": "mechanism" if r.record_type == "mechanism" else "activity",
                "evidence_grade": "B" if r.record_type == "mechanism" else "C",
                "source_record_id": str(r.target_chembl_id),
                "note": ("curated mechanism of action" if r.record_type == "mechanism"
                         else "single reported measurement")
                        + " (https://www.ebi.ac.uk/chembl/target_report_card/%s/)"
                        % r.target_chembl_id})

    # (c) CTD: 사람 유전자로 큐레이션된 상호작용. 논문 근거가 있으므로 B.
    if not ct.empty:
        hc = ct[(ct.Organism == "Homo sapiens") & (ct.ingredient != "(unmapped)")]
        for _, r in hc.iterrows():
            if not str(r.GeneSymbol).strip():
                continue
            nodes.append({
                "drug": r.ingredient, "gene_id": str(r.GeneID),
                "gene_symbol": str(r.GeneSymbol),
                "source_db": "CTD curated chemical-gene interaction",
                "evidence_type": "ctd_%s" % str(r.InteractionActions).split("|")[0]
                                 .replace("^", "_"),
                "evidence_grade": "B",
                "source_record_id": "CTD:%s|PMID:%s" % (r.ChemicalID, r.PubMedIDs),
                "note": "literature-curated interaction, match=%s "
                        "(https://ctdbase.org/detail.go?type=chem&acc=%s)"
                        % (r.match_type, r.ChemicalID)})

    nd = pd.DataFrame(nodes)
    if not nd.empty:
        nd["gene_symbol"] = nd.gene_symbol.astype(str).str.upper()
        nd = nd[nd.gene_symbol.notna() & (nd.gene_symbol != "") & (nd.gene_symbol != "NAN")]
        nd = nd.drop_duplicates(subset=["drug", "gene_symbol", "source_db",
                                        "evidence_type", "source_record_id"])
        nd["retrieved_date"] = RETRIEVED
        nd["record_unit"] = "one ingredient x gene claim from one database"
        nd["key_limitation"] = NODE_LIMIT
        nd = nd[NODE_COLS]
    else:
        nd = pd.DataFrame(columns=NODE_COLS)

    # ------------------------------------------------------------- 저장
    if not pc.empty:
        pc["source_db"] = "PubChem PUG REST assaysummary"
        pc["source_url"] = ("https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/"
                            + pc.pubchem_cid.astype(str) + "/assaysummary/JSON")
        pc["retrieved_date"] = RETRIEVED
        pc["record_unit"] = "one compound x assay x target gene"
        pc["key_limitation"] = ("Activity Outcome is that assay's call under its own "
                                "protocol; it is not a human effect and assays are not "
                                "comparable to each other.")
    pc.to_csv(os.path.join(DATA, "45_insecticide_assays.csv"),
              index=False, encoding="utf-8-sig")

    if not ch.empty:
        ch["source_db"] = "ChEMBL API (mechanism + activity + target components)"
        ch["source_url"] = "https://www.ebi.ac.uk/chembl/api/data"
        ch["retrieved_date"] = RETRIEVED
        ch["key_limitation"] = ("record_type separates curated mechanism from individual "
                                "activity measurements; do not rank different targets' "
                                "values against each other. lookup_route records whether "
                                "the molecule was matched by InChIKey or by name.")
    ch.to_csv(os.path.join(DATA, "45_insecticide_chembl.csv"),
              index=False, encoding="utf-8-sig")

    if not ct.empty:
        ct["source_db"] = "CTD bulk CTD_chem_gene_ixns.csv.gz"
        ct["source_url"] = CTD_URL
        ct["retrieved_date"] = RETRIEVED
        ct["limitation"] = ("CTD interactions are curated from single publications; "
                            "'increases expression' is that paper's finding in that model, "
                            "not a dose the human nervous system receives. match_type "
                            "isomer_parent means the row was curated for the parent "
                            "compound, not for this specific isomer mixture.")
    ct.to_csv(os.path.join(DATA, "45_insecticide_ctd_chem_gene.csv"),
              index=False, encoding="utf-8-sig")

    nd.to_csv(os.path.join(DATA, "45_insecticide_gene_nodes.csv"),
              index=False, encoding="utf-8-sig")

    g = pd.DataFrame(gaps, columns=["ingredient", "step", "reason", "detail"])
    if not g.empty:
        g["retrieved_date"] = RETRIEVED
        g["limitation"] = ("A gap row means this source returned nothing for this "
                           "ingredient; it is not evidence that no interaction exists.")
    g.to_csv(os.path.join(DATA, "45_insecticide_mech_gaps.csv"),
             index=False, encoding="utf-8-sig")
    flush()

    # ------------------------------------------------------------- 보고
    print("\n=== 결과 ===")
    print("45_insecticide_assays.csv        %6d rows | 성분 %d종 | GeneID %d개"
          % (len(pc), pc.substance.nunique() if not pc.empty else 0,
             pc.target_geneid.nunique() if not pc.empty else 0))
    print("45_insecticide_chembl.csv        %6d rows | 성분 %d종 | 심볼 %d개"
          % (len(ch), ch.substance.nunique() if not ch.empty else 0,
             ch.gene_symbol.nunique() if not ch.empty else 0))
    print("45_insecticide_ctd_chem_gene.csv %6d rows | 성분 %d종"
          % (len(ct), ct.ingredient.nunique() if not ct.empty else 0))
    print("45_insecticide_gene_nodes.csv    %6d rows | 성분 %d종 | 유전자 %d개"
          % (len(nd), nd.drug.nunique() if not nd.empty else 0,
             nd.gene_symbol.nunique() if not nd.empty else 0))
    print("45_insecticide_mech_gaps.csv     %6d rows" % len(g))

    if not nd.empty:
        print("\n성분별 서로 다른 유전자 수:")
        per = nd.groupby("drug").gene_symbol.nunique().sort_values(ascending=False)
        for k in ident.ingredient:
            print("   %-26s %4d" % (k, int(per.get(k, 0))))
        print("\n출처 x 등급:")
        print(nd.groupby(["source_db", "evidence_grade"]).size().to_string())

        # 약물 축과의 교차 — 이 층을 만든 이유 그 자체
        dg = pd.read_csv(os.path.join(DATA, "04_drug_gene_nodes.csv"),
                         encoding="utf-8-sig")
        drug_genes = set(dg.gene_symbol.dropna().astype(str).str.upper())
        ins_genes = set(nd.gene_symbol.unique())
        shared = drug_genes & ins_genes
        print("\n약물 축 유전자 %d개 x 살충제 축 유전자 %d개 -> 공유 %d개"
              % (len(drug_genes), len(ins_genes), len(shared)))
        print("  예: %s" % ", ".join(sorted(shared)[:25]))

    print("\n요청 %d회 | gap %d건" % (NREQ[0], len(g)))


if __name__ == "__main__":
    main()
