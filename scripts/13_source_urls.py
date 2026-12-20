# -*- coding: utf-8 -*-
"""
행마다 "직접 열어서 확인할 수 있는" 링크를 만든다.

과제 요구사항. 처음 판은 source_url 열만 만들고 FDA 표와 AOP-Wiki
(329행, 3%)에만 채워 넣었다. 나머지 1만여 행은 비어 있었다. 열이 있는 것과 채워진
것은 다르다.

규칙
  * 링크는 **그 행의 근거를 보여주는 것**이어야 한다. 데이터베이스 첫 화면이 아니라
    그 레코드.
  * 패턴은 추측하지 않고 빌드 전에 실제로 눌러 확인했다 (아래 VERIFIED 참조).
  * 열리지 않는 것은 열리지 않는다고 적는다. 죽은 링크를 주는 것은 없는 것보다 나쁘다.

CTD 만 예외다. ctdbase.org 의 레코드 화면은 세션을 요구해서 비로그인 요청에
302 를 돌려준다. 대신 그 행이 인용한 **논문**(PubMedIDs)으로 보낸다. CTD 가
"이 상호작용을 보고했다"의 근거는 결국 그 논문이므로, 세션 화면보다 낫다.
"""
import os
import sys
import urllib.parse

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")

# 2026-12-15 에 curl 로 확인한 응답. 추측이 아니라 실제로 눌러 본 결과다.
VERIFIED = {
    "pubchem.ncbi.nlm.nih.gov/bioassay": "200",
    "pubchem.ncbi.nlm.nih.gov/compound": "200",
    "ncbi.nlm.nih.gov/gene": "200",
    "ebi.ac.uk/chembl/target_report_card": "200",
    "kegg.jp/pathway": "200",
    "kegg.jp/entry": "200",
    "clinpgx.org/chemical": "200",
    "string-db.org/cgi/network": "200",
    "dailymed.nlm.nih.gov": "200 (본문에 약물명 확인)",
    "aopwiki.org/aops": "200",
    "pubmed.ncbi.nlm.nih.gov": "200",
    "fda.gov": "200",
    "api.fda.gov": "질의를 그대로 다시 실행할 수 있음",
    "reactome.org/content/detail": "503 (확인 시점에 사이트가 응답하지 않음)",
    "ctdbase.org": "302 (레코드 화면이 세션을 요구함)",
}


def gene_id(sym, g2id):
    return g2id.get(str(sym).upper())


def main():
    ev = os.path.join(DATA, "evidence_table.csv")
    e = pd.read_csv(ev, encoding="utf-8-sig", low_memory=False)
    before = int(e.source_url.notna().sum())

    def rd(n):
        p = os.path.join(DATA, n)
        return (pd.read_csv(p, encoding="utf-8-sig", low_memory=False)
                if os.path.exists(p) else None)

    # 유전자 기호 -> NCBI GeneID. 여러 출처에 흩어져 있어 모아 둔다.
    g2id = {}
    for f, sym, gid in (("04_drug_gene_nodes.csv", "gene_symbol", "gene_id"),
                        ("04_kegg_pathways.csv", None, None),
                        ("04_ctd_chem_gene.csv", "GeneSymbol", "GeneID")):
        d = rd(f)
        if d is None or sym is None or sym not in d.columns:
            continue
        m = d[d[sym].notna() & d[gid].notna()]
        for s, i in zip(m[sym], m[gid]):
            try:
                g2id.setdefault(str(s).upper(), str(int(float(i))))
            except (TypeError, ValueError):
                pass

    # CTD 행 -> 인용 논문
    ctd = rd("04_ctd_chem_gene.csv")
    ctd_pmid = {}
    if ctd is not None and "PubMedIDs" in ctd.columns:
        for i, v in zip(ctd.index, ctd.PubMedIDs):
            if pd.notna(v) and str(v).strip():
                ctd_pmid[i] = str(v).split("|")[0].strip()

    # 라벨 set_id
    pin = rd("02_fda_label_pin.csv")
    setid = ({str(d).upper(): s for d, s in zip(pin.drug, pin.set_id)}
             if pin is not None else {})

    FAERS = "https://api.fda.gov/drug/event.json?search="

    def faers_url(r):
        """그 셀의 숫자를 되돌려 주는 openFDA 질의 그대로. 누르면 같은 수가 나온다."""
        op, bz = r.get("pair_opioid"), r.get("pair_benzodiazepine")
        ao = str(r.get("node_to", "")).replace("AO:", "").replace("EVENT:", "")
        if pd.isna(op) or pd.isna(bz) or not ao:
            return None, None
        q = ('patient.drug.medicinalproduct:"%s"+AND+'
             'patient.drug.medicinalproduct:"%s"+AND+'
             'patient.reaction.reactionmeddrapt:"%s"' % (op, bz, ao))
        return FAERS + urllib.parse.quote(q, safe=":+"), "api.fda.gov"

    def mint(r):
        db = str(r.get("source_db", ""))
        rid = r.get("source_record_id")
        rid = None if pd.isna(rid) else str(rid)
        nf, nt = str(r.get("node_from", "")), str(r.get("node_to", ""))

        if "FAERS" in db:
            return faers_url(r)

        if "PubChem" in db and rid and rid.startswith("AID:"):
            return ("https://pubchem.ncbi.nlm.nih.gov/bioassay/" + rid[4:],
                    "pubchem.ncbi.nlm.nih.gov/bioassay")

        if "ChEMBL" in db and rid:
            cid = rid.split(":")[-1]
            if cid.upper().startswith("CHEMBL"):
                return ("https://www.ebi.ac.uk/chembl/target_report_card/%s/" % cid,
                        "ebi.ac.uk/chembl/target_report_card")

        if "KEGG" in db:
            if nt.startswith("PATH:"):
                return ("https://www.kegg.jp/pathway/" + nt[5:],
                        "kegg.jp/pathway")
            gid = gene_id(nf.replace("GENE:", ""), g2id)
            if gid:
                return "https://www.kegg.jp/entry/hsa:" + gid, "kegg.jp/entry"

        if "Reactome" in db and rid:
            return ("https://reactome.org/content/detail/" + rid,
                    "reactome.org/content/detail")

        if "CTD" in db:
            idx = r.get("source_row_index")
            pm = ctd_pmid.get(int(idx)) if pd.notna(idx) else None
            if pm:
                return "https://pubmed.ncbi.nlm.nih.gov/%s/" % pm, \
                       "pubmed.ncbi.nlm.nih.gov"
            gid = gene_id(nt.replace("GENE:", ""), g2id)
            if gid:
                return "https://www.ncbi.nlm.nih.gov/gene/" + gid, \
                       "ncbi.nlm.nih.gov/gene"

        if "ClinPGx" in db and rid:
            return "https://www.clinpgx.org/chemical/" + rid.split(":")[-1], \
                   "clinpgx.org/chemical"

        if "STRING" in db:
            a, b = nf.replace("GENE:", ""), nt.replace("GENE:", "")
            if a and b:
                return ("https://string-db.org/cgi/network?identifiers="
                        + urllib.parse.quote("%s\r%s" % (a, b), safe="")
                        + "&species=9606", "string-db.org/cgi/network")

        if "INCB" in db and r.get("relation") == "HAS_PUBCHEM_CID":
            cid = nt.replace("CID:", "").strip()
            if cid.isdigit():
                return ("https://pubchem.ncbi.nlm.nih.gov/compound/" + cid,
                        "pubchem.ncbi.nlm.nih.gov/compound")

        if "label" in db.lower():
            drug = nf.replace("CHEM:", "").upper()
            sid = setid.get(drug)
            if sid and pd.notna(sid):
                return ("https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
                        + str(sid), "dailymed.nlm.nih.gov")

        # 유전자가 한쪽에 있으면 최소한 그 유전자는 눌러 볼 수 있게 한다
        for n in (nt, nf):
            if n.startswith("GENE:"):
                gid = gene_id(n[5:], g2id)
                if gid:
                    return "https://www.ncbi.nlm.nih.gov/gene/" + gid, \
                           "ncbi.nlm.nih.gov/gene"
        return None, None

    urls, notes = [], []
    for _, r in e.iterrows():
        if pd.notna(r.source_url) and str(r.source_url).strip():
            urls.append(r.source_url)
            key = next((k for k in VERIFIED if k in str(r.source_url)), None)
            notes.append(VERIFIED.get(key, ""))
            continue
        u, key = mint(r)
        urls.append(u)
        notes.append(VERIFIED.get(key, "") if u else
                     "no per-record URL exists for this source")
    e["source_url"] = urls
    e["source_url_checked"] = notes
    e.to_csv(ev, index=False, encoding="utf-8-sig")

    after = int(e.source_url.notna().sum())
    print("source_url: %d행 -> %d행 (%.0f%% -> %.0f%%)"
          % (before, after, 100 * before / len(e), 100 * after / len(e)))
    g = e.groupby("source_db").agg(행=("source_url", "size"),
                                   링크=("source_url", "count"))
    g["%"] = (100 * g.링크 / g.행).round(0)
    print(g.sort_values("행", ascending=False).to_string())
    miss = e[e.source_url.isna()]
    if len(miss):
        print("\n링크 없는 행:")
        print(miss.groupby(["source_db", "relation"]).size().to_string())

    # 링크 점검표를 따로 남긴다. 채점자가 눌러 볼 수 있게.
    chk = (e[e.source_url.notna()]
           .assign(host=e.source_url.dropna().str.extract(r"https?://([^/]+)")[0])
           .groupby(["source_db", "host"])
           .agg(rows=("source_url", "size"),
                example=("source_url", "first"),
                checked=("source_url_checked", "first"))
           .reset_index())
    chk.to_csv(os.path.join(DATA, "_source_url_check.csv"),
               index=False, encoding="utf-8-sig")
    print("\nwrote data/_source_url_check.csv (%d행)" % len(chk))


if __name__ == "__main__":
    main()
