# -*- coding: utf-8 -*-
"""
층4-b, 약물→유전자 노드 통합, 그리고 STRING 네트워크 / KEGG,Reactome 경로.

과제 내용 1번("assay 정보, 유전자, 단백질, pathway")의 나머지 절반이고,
M1(공통 노드 수)과 M5(네트워크 근접성)의 입력이다.

1단계, 노드 통합  ../data/04_drug_gene_nodes.csv
  한 행 = (약물, 유전자, 어느 DB 가 그렇게 말했는가, 근거 유형).
  네 출처를 합치되 **섞지 않는다**. 출처마다 의미가 다르기 때문이다:
    PubChem assay  : 그 assay 에서 Active 로 판정됨. 사람에서의 효과가 아니다.
    ChEMBL target  : 큐레이션된 표적(mechanism) 또는 개별 측정(activity).
    FDA PGx 표     : 규제기관이 인정한 약물-유전자 연관.
    FDA 라벨 본문  : 라벨 문장에서 추출한 CYP 역할(정밀도 우선, 재현율 낮음).
  `evidence_grade` 로 등급을 구분하고, 뒤에서 가중치를 바꿔가며 민감도를 본다.

2단계, 경로와 네트워크
  KEGG     유전자 -> 경로            ../data/04_kegg_pathways.csv
  Reactome 유전자 집합 -> 경로       ../data/04_reactome_pathways.csv
  STRING   유전자 간 간선 + 채널 점수 ../data/04_string_edges.csv

한계 (파일에 같이 적는다)
  * STRING 의 점수는 기능적 연관의 신뢰도이지 물리적 결합이 아니다.
  * 경로 멤버십은 주석이지 그 약물이 그 경로를 실제로 건드린다는 증거가 아니다.
  * 잘 연구된 유전자일수록 간선이 많다(연구 편향). 공통 노드 수를 그대로 비교하면
    이 편향이 그대로 점수가 되므로 M1 은 차수 보정판을 같이 계산한다.
"""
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
CACHE = os.path.join(DATA, "_cache_layer4b.json")
UA = "datamining-coursework/1.0 (python-urllib)"
RETRIEVED = time.strftime("%Y-%m-%d")

cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
NREQ = [0]
gaps = []


def flush():
    json.dump(cache, open(CACHE, "w", encoding="utf-8"))


def fetch(url, key, data=None, ctype=None, tries=3, sleep=0.3):
    """Returns (text, status). Caches on success."""
    if key in cache:
        return cache[key], 200
    for i in range(tries):
        NREQ[0] += 1
        try:
            body = data.encode("utf-8") if isinstance(data, str) else data
            hdr = {"User-Agent": UA}
            if ctype:
                hdr["Content-Type"] = ctype
            req = urllib.request.Request(url, data=body, headers=hdr)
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


# ---------------------------------------------------------------- 1단계
def build_nodes():
    rows = []

    pc = pd.read_csv(os.path.join(DATA, "04_pubchem_assays.csv"), encoding="utf-8-sig")
    act = pc[pc.activity_outcome == "Active"]
    for _, r in act.iterrows():
        rows.append({"drug": str(r.substance).upper(), "gene_id": str(r.target_geneid),
                     "gene_symbol": None,
                     "source_db": "PubChem BioAssay", "evidence_type": "assay_active",
                     "evidence_grade": "C",
                     "source_record_id": "AID:%s" % r.aid,
                     "note": "Active in this assay only; not a human effect"})

    ch = pd.read_csv(os.path.join(DATA, "04_chembl_targets.csv"), encoding="utf-8-sig")
    tg = pd.read_csv(os.path.join(DATA, "04_chembl_target_genes.csv"), encoding="utf-8-sig")
    tg = tg[(tg.organism == "Homo sapiens") & tg.gene_symbol.notna()]
    sym = dict(zip(tg.target_chembl_id, tg.gene_symbol))
    for _, r in ch.iterrows():
        s = sym.get(r.target_chembl_id)
        if not s:
            continue
        rows.append({"drug": str(r.substance).upper(), "gene_id": None, "gene_symbol": s,
                     "source_db": "ChEMBL",
                     "evidence_type": "mechanism" if r.record_type == "mechanism" else "activity",
                     "evidence_grade": "B" if r.record_type == "mechanism" else "C",
                     "source_record_id": str(r.target_chembl_id),
                     "note": ("curated mechanism of action" if r.record_type == "mechanism"
                              else "single reported measurement")})

    pg = pd.read_csv(os.path.join(DATA, "02_fda_pgx_associations.csv"), encoding="utf-8-sig")
    grid = set(pd.read_csv(os.path.join(DATA, "01_incb_targets.csv"), encoding="utf-8-sig")
               .name_inn.str.upper())
    for _, r in pg.iterrows():
        d = str(r.drug).upper()
        if d not in grid:
            continue
        rows.append({"drug": d, "gene_id": None, "gene_symbol": str(r.gene),
                     "source_db": "FDA Table of Pharmacogenetic Associations",
                     "evidence_type": "regulatory_pgx",
                     "evidence_grade": "A",
                     "source_record_id": "section %s" % r.section,
                     "note": "regulator-recognised drug-gene association"})

    p = os.path.join(DATA, "02_label_cyp_summary.csv")
    if os.path.exists(p):
        lb = pd.read_csv(p, encoding="utf-8-sig")
        for _, r in lb.iterrows():
            rows.append({"drug": str(r.drug).upper(), "gene_id": None,
                         "gene_symbol": str(r.isoform),
                         "source_db": "openFDA label free text",
                         "evidence_type": "label_role_%s" % r.role,
                         "evidence_grade": "B",
                         "source_record_id": str(r.rules),
                         "note": "role extracted from label prose (v2 rules)"})
    return pd.DataFrame(rows)


def kegg_symbols(gene_ids):
    """Entrez GeneID -> KEGG symbol. 10개씩 묶어 조회."""
    out = {}
    for grp in chunks(sorted(gene_ids), 10):
        q = "+".join("hsa:%s" % g for g in grp)
        txt, st = fetch("https://rest.kegg.jp/list/%s" % q, "kl:%s" % q)
        if not txt:
            continue
        for line in txt.strip().splitlines():
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            gid = parts[0].split(":")[1]
            # "CYP3A4, CP33, ...; cytochrome P450 ..."  -> 첫 심볼
            out[gid] = parts[1].split(";")[0].split(",")[0].strip()
        flush()
    return out


def kegg_pathways(gene_ids):
    rows = []
    names = {}
    txt, _ = fetch("https://rest.kegg.jp/list/pathway/hsa", "kp:all")
    for line in (txt or "").strip().splitlines():
        a = line.split("\t")
        if len(a) >= 2:
            names[a[0].replace("path:", "")] = a[1]
    for grp in chunks(sorted(gene_ids), 10):
        q = "+".join("hsa:%s" % g for g in grp)
        txt, st = fetch("https://rest.kegg.jp/link/pathway/%s" % q, "kgp:%s" % q)
        if not txt:
            continue
        for line in txt.strip().splitlines():
            a = line.split("\t")
            if len(a) < 2:
                continue
            gid = a[0].split(":")[1]
            pid = a[1].replace("path:", "")
            rows.append({"gene_id": gid, "pathway_id": pid,
                         "pathway_name": names.get(pid, ""),
                         "source_db": "KEGG REST"})
        flush()
    return pd.DataFrame(rows)


def reactome_pathways(symbols):
    """Reactome AnalysisService: 유전자 목록 -> 경로."""
    rows = []
    for grp in chunks(sorted(symbols), 400):
        body = "\n".join(grp)
        txt, st = fetch(
            "https://reactome.org/AnalysisService/identifiers/projection"
            "?pageSize=200&page=1&species=Homo%20sapiens",
            "rx:%d:%s" % (len(grp), grp[0]), data=body, ctype="text/plain")
        if not txt:
            gaps.append({"source": "Reactome", "reason": "HTTP %s" % st})
            continue
        try:
            js = json.loads(txt)
        except Exception:
            gaps.append({"source": "Reactome", "reason": "non-JSON response"})
            continue
        for p in js.get("pathways", []):
            ent = p.get("entities", {})
            rows.append({"pathway_id": p.get("stId"), "pathway_name": p.get("name"),
                         "n_found": ent.get("found"), "n_total": ent.get("total"),
                         "p_value": ent.get("pValue"), "fdr": ent.get("fdr"),
                         "source_db": "Reactome AnalysisService"})
        flush()
    return pd.DataFrame(rows)


def string_edges(symbols):
    rows = []
    syms = sorted(symbols)[:600]          # STRING 상한을 넘지 않게 자른다
    for grp in chunks(syms, 200):
        ids = "%0d".join(grp)
        url = ("https://string-db.org/api/tsv/network?identifiers=%s"
               "&species=9606&required_score=400" % ids)
        txt, st = fetch(url, "sg:%s:%d" % (grp[0], len(grp)), sleep=1.0)
        if not txt:
            gaps.append({"source": "STRING", "reason": "HTTP %s" % st})
            continue
        lines = txt.strip().splitlines()
        if not lines:
            continue
        head = lines[0].split("\t")
        for line in lines[1:]:
            rows.append(dict(zip(head, line.split("\t"))))
        flush()
    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.drop_duplicates(subset=["preferredName_A", "preferredName_B"])
        df["source_db"] = "STRING v12 API"
    return df


def main():
    nodes = build_nodes()
    print("노드 후보 %d행" % len(nodes))

    # GeneID -> symbol
    gids = {g for g in nodes.gene_id.dropna().unique()}
    print("Entrez GeneID %d개를 KEGG 로 심볼 변환" % len(gids))
    sym = kegg_symbols(gids)
    nodes["gene_symbol"] = nodes.apply(
        lambda r: r.gene_symbol if pd.notna(r.gene_symbol) else sym.get(str(r.gene_id)),
        axis=1)
    nodes = nodes[nodes.gene_symbol.notna() & (nodes.gene_symbol != "")]
    nodes["gene_symbol"] = nodes.gene_symbol.str.upper()
    nodes["retrieved_date"] = RETRIEVED
    nodes["record_unit"] = "one drug x gene claim from one database"
    nodes["key_limitation"] = (
        "Sources are not interchangeable: an assay 'Active' call, a curated mechanism, "
        "a regulator-recognised association and a sentence in a label are different kinds "
        "of claim. evidence_grade keeps them separable; never pool them silently.")
    nodes.to_csv(os.path.join(DATA, "04_drug_gene_nodes.csv"), index=False, encoding="utf-8-sig")

    print("통합 노드 %d행 | 약물 %d종 | 유전자 %d개"
          % (len(nodes), nodes.drug.nunique(), nodes.gene_symbol.nunique()))
    print(nodes.groupby(["source_db", "evidence_grade"]).size().to_string())

    # 공유 노드가 몇 쌍에 생기는가, M1 이 살아나는지
    grid = pd.read_csv(os.path.join(DATA, "01_incb_targets.csv"), encoding="utf-8-sig")
    grid = grid.drop_duplicates("name_inn")
    ops = sorted(grid.loc[grid.grid_role == "opioid", "name_inn"].str.upper())
    bzs = sorted(grid.loc[grid.grid_role == "benzodiazepine_or_zdrug", "name_inn"].str.upper())
    gset = nodes.groupby("drug").gene_symbol.apply(set).to_dict()
    shared = {(o, b): gset.get(o, set()) & gset.get(b, set()) for o in ops for b in bzs}
    n_shared = sum(1 for v in shared.values() if v)
    print("\n공유 유전자 노드를 가진 쌍: %d / %d" % (n_shared, len(shared)))
    top = sorted(shared.items(), key=lambda kv: -len(kv[1]))[:8]
    for (o, b), g in top:
        print("   %-14s x %-16s %3d개  %s"
              % (o, b, len(g), ", ".join(sorted(g)[:6]) + (" ..." if len(g) > 6 else "")))

    # 경로와 네트워크
    symbols = set(nodes.gene_symbol.unique())
    print("\nKEGG 경로 조회 (유전자 %d개)" % len(gids))
    kg = kegg_pathways(gids)
    kg["retrieved_date"] = RETRIEVED
    kg.to_csv(os.path.join(DATA, "04_kegg_pathways.csv"), index=False, encoding="utf-8-sig")
    print("  KEGG %d행 | 경로 %d개" % (len(kg), kg.pathway_id.nunique() if not kg.empty else 0))

    print("Reactome 경로 조회 (심볼 %d개)" % len(symbols))
    rx = reactome_pathways(symbols)
    if not rx.empty:
        rx["retrieved_date"] = RETRIEVED
    rx.to_csv(os.path.join(DATA, "04_reactome_pathways.csv"), index=False, encoding="utf-8-sig")
    print("  Reactome %d행" % len(rx))

    print("STRING 네트워크 조회")
    st = string_edges(symbols)
    if not st.empty:
        st["retrieved_date"] = RETRIEVED
        st["key_limitation"] = ("STRING score is confidence of functional association, "
                                "not physical binding; well-studied genes have more edges.")
    st.to_csv(os.path.join(DATA, "04_string_edges.csv"), index=False, encoding="utf-8-sig")
    print("  STRING %d간선" % len(st))

    g = pd.DataFrame(gaps, columns=['source', 'item', 'reason', 'retrieved_date']) if not gaps else pd.DataFrame(gaps)
    if not g.empty:
        g["retrieved_date"] = RETRIEVED
    g.to_csv(os.path.join(DATA, "04_layer4b_gaps.csv"), index=False, encoding="utf-8-sig")
    flush()
    print("\n요청 %d회 | gap %d건" % (NREQ[0], len(g)))


if __name__ == "__main__":
    main()
