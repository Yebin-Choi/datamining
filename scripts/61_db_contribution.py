# -*- coding: utf-8 -*-
"""각 데이터베이스가 이 과제에 **고유하게** 보탠 것을 센다.

이 파일은 수집하지 않는다. 이미 디스크에 있는 것만 읽는다.

왜 이 계산이 필요한가
  과제는 (1) 데이터베이스의 다양성, (2) 서로 다른 DB 에서 온 자료를 **연결**한 것,
  (3) 각 DB 에서 무엇을 뽑아 어떻게 조인했는지의 설명으로 채점된다.
  지금 보고서는 그것을 **주장**하고 있다. 주장을 측정으로 바꾼다.

  세워야 할 명제는 "우리는 DB 31개를 썼다" 가 아니다.
  **"어떤 DB 를 빼면 어떤 결론이 바뀌는가"** 다.

이미 그 사례가 하나 있고, 그것이 이 분석의 본보기다.
  CTD 에는 피페로닐 부톡사이드(PBO)가 사람의 어떤 CYP 를 **억제한다**는 행이
  없다. CTD 의 PBO x CYP 행은 대부분 발현 변화이거나, 거꾸로 **CYP 가 PBO 를
  분해한다**는 행이다. 그래서 CTD 만 보면 "억제 기록 없음" 이 되고, 실제로
  과제는 그 공백을 적었다. 그 뒤 BindingDB 가 PBO 대 사람 CYP3A4 의
  IC50 = 3,000 nM 측정값을 내놓았다.
  **한 DB 의 침묵이 물질의 침묵으로 읽힐 뻔했다.** 같은 사례를 더 찾는다.

계산하는 것
  1. DB 별 기여: 레코드 수, 노드 수, 그리고 **그 DB 만이 내놓은 노드 수**.
     세 DB 가 이미 말한 것을 되풀이하는 DB 와, 어떤 노드의 유일한 출처인 DB 는
     같은 일을 하고 있지 않다.
  2. 조인 그래프: 어떤 식별자가 어떤 DB 쌍을 이었고 몇 건이 그 위를 건넜는가.
  3. Leave-one-database-out: 교차도메인 공유 유전자 결과를 DB 하나씩 빼고 다시 계산.
     한 DB 에 전적으로 의존하는 결과는 그 자체가 발견이며 그렇게 표시한다.
  4. 단일 출처 주장: 정확히 한 DB 만이 말하는 노드/관계. 과제의 약한 지점이다.
  5. 침묵 대 부재: 물어봤는데 0 을 받은 DB 와 아예 묻지 않은 DB 를 구분하고,
     한 DB 의 0 이 오해를 낳았을 뻔한 사실을 찾는다.

규칙
  * 숫자를 지어내지 않는다. 전부 파일에서 계산한다.
  * 디스크에 있는 것으로 계산할 수 없으면 근사하지 말고 gap 행으로 적는다.
  * exclusion_reason 이 붙은 행은 '쓰지 않았음' 의 기록으로 일부러 남긴 것이다.
    따로 센다. 기여 합계에 조용히 섞지 않는다.
  * source_db 문자열은 정규화되어 있지 않다. 명시적 사전으로만 묶고,
    그 사전 자체를 파일로 내보내 감사 가능하게 한다. 퍼지 매칭 금지.

입력  data/evidence_table.csv, data/_manifest.csv, data/_input_validation.csv,
      data/50_unichem_mapping.csv, data/49_crossdomain_shared_genes.csv,
      data/04_drug_gene_nodes.csv, data/45_insecticide_gene_nodes.csv,
      data/48_neuro_gene_reference.csv, 그 밖에 source_db 열을 가진 data/*.csv

출력  data/61_db_contribution.csv
      data/61_join_graph.csv
      data/61_leave_one_out.csv
      data/61_single_source_claims.csv
      data/61_silence_vs_absence.csv
      data/61_db_name_mapping.csv        (정규화 사전 자체)
      data/61_db_contribution_gaps.csv
"""
import os
import re
import sys
import glob
import time
import itertools
import collections

import numpy as np
import pandas as pd
from scipy.stats import hypergeom

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
TODAY = time.strftime("%Y-%m-%d")
ENC = "utf-8-sig"

LIMIT_CONTRIB = (
    "A record count is not an evidence count. One database may deposit thousands of "
    "screening rows and another a handful of regulator-reviewed statements; the two "
    "columns are not comparable and evidence_grade is reported alongside so they are "
    "never pooled. 'Sole-source' is measured against the databases this project "
    "actually queried, not against all public knowledge: a node with one source here "
    "may be well attested in a database we never asked."
)
LIMIT_JOIN = (
    "A join is an identity claim and nothing more: it says two databases hold a record "
    "keyed to the same gene symbol, structure or code. It carries no biological "
    "meaning. Gene-symbol joins collapse orthologs in different species onto one node, "
    "so a crossing record may pair a human record with a rodent one."
)
LIMIT_LOO = (
    "Leave-one-out removes a database's rows from the gene-node and neuro-reference "
    "inputs and recomputes the overlap deterministically. It does not re-run the 2,000 "
    "draw permutation null of 49_cross_domain_neuro.py; the significance column here is "
    "an exact hypergeometric tail computed under the same null model, reported for the "
    "baseline as well so the two can be compared. Dropping a database also shrinks the "
    "gene pool, so the null itself moves: a pair can keep its overlap and still change "
    "its p-value."
)
LIMIT_SINGLE = (
    "A claim resting on one database is not thereby wrong. It is unreplicated within "
    "this project's sources. Counts are of distinct claims as this project recorded "
    "them, after normalising source_db names; rows carrying an exclusion_reason are "
    "excluded from the claim set and counted separately."
)
LIMIT_SILENCE = (
    "An empty result is evidence about the database, not about the substance. This "
    "table distinguishes a database that was queried and returned nothing from one that "
    "was never queried for that fact. It cannot distinguish 'the fact is false' from "
    "'the curator has not reached it yet'; neither can the project."
)

GAPS = []


def gap(step, reason, detail=""):
    GAPS.append({"step": step, "reason": reason, "detail": detail,
                 "source_db": "derived: 61_db_contribution.py",
                 "retrieved_date": TODAY,
                 "limitation": "A gap row records what could not be computed from the "
                               "files on disk. It is not an estimate and must not be "
                               "read as a zero."})
    print("  [gap] %s: %s %s" % (step, reason, detail))


def read(fname, required=True, **kw):
    fp = os.path.join(DATA, fname)
    if not os.path.exists(fp):
        gap(fname, "input_missing", "the step that writes this file has not been run")
        return pd.DataFrame()
    try:
        df = pd.read_csv(fp, encoding=ENC, low_memory=False, **kw)
    except Exception as ex:
        gap(fname, "unreadable", str(ex)[:200])
        return pd.DataFrame()
    return df


def write(df, fname, limitation=None):
    """모든 출력은 utf-8-sig 이고 source_db/retrieved_date/limitation 을 달고 나간다."""
    df = df.copy()
    if "source_db" not in df.columns:
        df["source_db"] = "derived: 61_db_contribution.py"
    if "retrieved_date" not in df.columns:
        df["retrieved_date"] = TODAY
    if "limitation" not in df.columns:
        df["limitation"] = limitation or ""
    fp = os.path.join(DATA, fname)
    df.to_csv(fp, index=False, encoding=ENC)
    print("  -> %-36s %6d rows x %d cols" % (fname, len(df), df.shape[1]))


# ═══════════════════════════════════════════════════════════════════
# 0. source_db 정규화 사전. 명시적으로만. 퍼지 매칭 없음.
#    왼쪽은 파일에 실제로 있는 문자열 그대로다.
# ═══════════════════════════════════════════════════════════════════
DB_MAP = {
    # --- openFDA: 엔드포인트가 다르면 다른 자료다. 하나로 뭉개지 않는다 ---
    "openFDA /drug/event.json (FAERS)": "openFDA FAERS",
    "openFDA FAERS": "openFDA FAERS",
    "openFDA FAERS 개인 보고": "openFDA FAERS",
    "openFDA FAERS 개인 보고 (03_faers_reports.parquet)": "openFDA FAERS",
    "openFDA count=primarysourcecountry.exact": "openFDA FAERS",
    "openFDA /drug/event.json, 정신과 MedDRA PT": "openFDA FAERS",
    "openFDA /animalandveterinary/event.json (FDA CVM ADE)": "openFDA CVM animal ADE",
    "openFDA /animalandveterinary/event.json": "openFDA CVM animal ADE",
    "openFDA /drug/label.json (section free text)": "openFDA SPL drug label",
    "openFDA label free text": "openFDA SPL drug label",
    "openFDA /drug/label.json": "openFDA SPL drug label",
    "openFDA /drug/label.json (SPL)": "openFDA SPL drug label",
    "openFDA /drug/label.json section free text": "openFDA SPL drug label",
    "openFDA /drug/label.json, re-queried by set_id": "openFDA SPL drug label",
    "openFDA /drug/drugsfda.json": "openFDA drugsfda",
    "openFDA /drug/ndc.json": "openFDA NDC directory",
    "openFDA, all endpoints": "openFDA (endpoint survey)",
    # --- CTD: 두 배포본(화학-유전자, 화학-질병)은 다른 파일이지만 같은 DB ---
    "CTD chemical-disease": "CTD",
    "CTD chemicals-diseases (bulk)": "CTD",
    "CTD chemicals-diseases": "CTD",
    "CTD chemicals-diseases (official bulk file)": "CTD",
    "CTD bulk": "CTD",
    "CTD bulk CTD_chem_gene_ixns.tsv.gz": "CTD",
    "CTD bulk CTD_chem_gene_ixns.csv.gz": "CTD",
    "CTD curated chemical-gene interaction": "CTD",
    "CTD curated chemical-gene interactions": "CTD",
    "CTD": "CTD",
    # --- ChEMBL ---
    "ChEMBL": "ChEMBL",
    "ChEMBL REST": "ChEMBL",
    "ChEMBL mechanism and activity records": "ChEMBL",
    "ChEMBL target components": "ChEMBL",
    # --- PubChem ---
    "PubChem BioAssay": "PubChem",
    "PubChem BioAssay (assaysummary)": "PubChem",
    "PubChem PUG REST assaysummary": "PubChem",
    "PubChem PUG-REST via classroom workbook": "PubChem",
    "PubChem BioAssay, 유전자 기호 기준": "PubChem",
    "PubChem BioAssay, 측정 단위로 접은 것": "PubChem",
    "PubChem BioAssay, exclusion audit": "PubChem",
    "PubChem assay summaries (ToxCast/Tox21)": "PubChem",
    # --- 나머지 1:1 ---
    "Open Targets Platform (GraphQL v4)": "Open Targets",
    "KEGG REST": "KEGG",
    "KEGG": "KEGG",
    "Reactome": "Reactome",
    "Reactome AnalysisService": "Reactome",
    "STRING v12 API": "STRING",
    "ClinPGx API v1": "ClinPGx (PharmGKB)",
    "ClinPGx API v1 (formerly PharmGKB)": "ClinPGx (PharmGKB)",
    "BindingDB REST (getLigandsByUniprots, cutoff 10000 nM)": "BindingDB",
    "BindingDB REST (getTargetByCompound)": "BindingDB",
    "BindingDB REST": "BindingDB",
    "BindingDB": "BindingDB",
    "AOP-Wiki": "AOP-Wiki",
    "AOP-Wiki XML distribution": "AOP-Wiki",
    "AOP-Wiki XML": "AOP-Wiki",
    "AOP-Wiki XML distribution (2026-10-01)": "AOP-Wiki",
    "AOP-Wiki aops.json, filtered locally": "AOP-Wiki",
    "Europe PMC REST (search, resultType=core, sort=CITED desc)": "Europe PMC",
    "Europe PMC REST (search, resultType=core)": "Europe PMC",
    "Europe PMC REST search": "Europe PMC",
    "PubMed (NCBI E-utilities esearch+esummary)": "PubMed",
    "PubMed (NCBI E-utilities esearch+efetch)": "PubMed",
    "NCBI E-utilities (esearch + esummary), PubMed": "PubMed",
    "FDA Table of Pharmacogenetic Associations": "FDA PGx association table",
    "FDA Table of Pharmacogenetic Associations (2026-09-10)": "FDA PGx association table",
    "FDA Drug Development and Drug Interactions tables": "FDA DDI table",
    "FDA Drug Development and Drug Interactions table (2023-06-05)": "FDA DDI table",
    "FDA-published CYP facts used as a control": "FDA DDI table",
    "INCB Yellow/Green List via course workbook": "INCB Yellow/Green List",
    "INCB Yellow List 65th / Green List 36th via course workbook": "INCB Yellow/Green List",
    "INCB (via course workbook INCB_PubChem_대조표.xlsx)": "INCB Yellow/Green List",
    "Insecticide_Ingredient_Combinations_Classroom.xlsx": "classroom insecticide workbook",
    "ICE (Integrated Chemical Environment, NICEATM) invitroDB endpoints, "
    "CCTE Shafer Lab MEA developmental neurotoxicity assays": "NICEATM ICE",
    "ICE (NICEATM) invitroDB": "NICEATM ICE",
    "NICEATM ICE (EPA invitroDB v4.2)": "NICEATM ICE",
    "NICEATM ICE": "NICEATM ICE",
    "NICEATM ICE acute oral toxicity": "NICEATM ICE",
    "SIDER 4.1": "SIDER",
    "SIDER 4.1 (label-derived side effects)": "SIDER",
    "DDInter 2.0": "DDInter",
    "DDInter 2.0 ATC-code CSV distribution": "DDInter",
    "TWOSIDES / nSides": "TWOSIDES/nSides",
    "TWOSIDES / nSides (Tatonetti lab)": "TWOSIDES/nSides",
    "UniProtKB (reviewed/Swiss-Prot)": "UniProtKB",
    "Human Protein Atlas (consensus tissue RNA)": "Human Protein Atlas",
    "ClinicalTrials.gov API v2": "ClinicalTrials.gov",
    "RxNav RxClass (WHO ATC)": "RxNav RxClass (WHO ATC)",
    "PDBe best_structures mapping": "PDBe",
    "NCBI GEO DataSets (E-utilities)": "NCBI GEO",
    "NCBI GEO DataSets": "NCBI GEO",
    "SigCom LINCS": "SigCom LINCS",
    "SigCom LINCS (L1000 signature metadata)": "SigCom LINCS",
    "CMS Medicare Part D Spending by Drug (2024)": "CMS Medicare Part D",
    "NCBI Gene (E-utilities esummary)": "NCBI Gene",
    "UniChem (EMBL-EBI) API v1": "UniChem",
    "Expression Atlas": "Expression Atlas",
    "EFSA": "EFSA / WHO / EPA authority documents",
    "WHO / IPCS": "EFSA / WHO / EPA authority documents",
    "EFSA, WHO, EPA 등 기관 간행물": "EFSA / WHO / EPA authority documents",
    "Yoon & Tak Pest Manag Sci 2026 doi:10.1002/ps.70998":
        "primary literature (Yoon & Tak 2026)",
    # --- 수집 파일에만 나타나는 변형들 (증거표에는 없다) ---
    "TWOSIDES (nSides, Tatonetti lab)": "TWOSIDES/nSides",
    "TWOSIDES": "TWOSIDES/nSides",
    "Expression Atlas (EMBL-EBI), baseline RNA-seq": "Expression Atlas",
    "NICEATM ICE (EPA invitroDB)": "NICEATM ICE",
    "CTD chemicals-diseases (official bulk distribution)": "CTD",
    "CTD bulk CTD_chemicals_diseases.csv.gz": "CTD",
    "SIDER 4.1 (meddra_all_se, label-derived)": "SIDER",
    "ChEMBL API (mechanism + activity)": "ChEMBL",
    "ChEMBL API (mechanism + activity + target components)": "ChEMBL",
    "ChEMBL API (target components)": "ChEMBL",
    "DrugCombDB (drugcombs_scored.csv)": "DrugCombDB",
    "DrugCombDB": "DrugCombDB",
    "DrugCombDB (drugcombs_response.csv, streamed and filtered)": "DrugCombDB",
    "DrugComb REST API": "DrugComb",
    "NCI ALMANAC": "NCI ALMANAC",
    "NCI DTP ALMANAC": "NCI ALMANAC",
    "openFDA drug/label (SPL)": "openFDA SPL drug label",
    "NCBI GEO DataSets (E-utilities esummary db=gds)": "NCBI GEO",
    "NCBI GEO DataSets (E-utilities esearch db=gds)": "NCBI GEO",
    "DDInter": "DDInter",
    "PDBe (best_structures mapping)": "PDBe",
    "Europe PMC REST (search, sorted by citations)": "Europe PMC",
    "Europe PMC REST (search)": "Europe PMC",
    "PubChem BioAssay (EPA ToxCast/Tox21 색인분)": "PubChem",
    "PubChem BioAssay (PUG REST assay data table)": "PubChem",
    "PubChem BioAssay (candidate screening by assay title)": "PubChem",
    "PubChem BioAssay (candidate assays, read and judged)": "PubChem",
    "PubChem PUG REST": "PubChem",
    "FDA Drug Development and Drug Interactions table": "FDA DDI table",
    "AOP-Wiki aops.json (filtered locally)": "AOP-Wiki",
    "course workbook Insecticide_Ingredient_Combinations_Classroom.xlsx":
        "classroom insecticide workbook",
    "openFDA /animalandveterinary/event via 57_vet_adverse_events.csv":
        "openFDA CVM animal ADE",
    "openFDA /drug/event.json count=primarysourcecountry.exact": "openFDA FAERS",
    "openFDA /drug/event.json": "openFDA FAERS",
    "PubMed (NCBI E-utilities)": "PubMed",
    "PubMed (E-utilities)": "PubMed",
    "UniProtKB REST (reviewed, Homo sapiens)": "UniProtKB",
    "UniChem (EMBL-EBI) via data/50_unichem_mapping.csv": "UniChem",
    # openFDA 의 나머지 엔드포인트. 57 의 폭 조사에서 실제 레코드가 온 자리.
    "openFDA /other/substance.json": "openFDA other/substance",
    "openFDA /other/unii.json": "openFDA other/unii",
    "openFDA /other/nsde.json": "openFDA other/nsde",
    "openFDA /other/historicaldocument.json": "openFDA other/historicaldocument",
    "openFDA /drug/enforcement.json": "openFDA drug/enforcement",
    "openFDA /drug/shortages.json": "openFDA drug/shortages",
    "openFDA /food/enforcement.json": "openFDA food/enforcement",
    "openFDA /food/event.json": "openFDA food/event",
    "openFDA /device/recall.json": "openFDA device/recall",
    "openFDA /device/event.json": "openFDA device/event",
    "openFDA /tobacco/problem.json": "openFDA tobacco/problem",
    # --- 둘 이상의 DB 를 이미 합친 문자열. 하나의 DB 가 아니므로 파생으로 둔다 ---
    "NICEATM ICE acute oral toxicity + openFDA FAERS + DDInter":
        "(derived, not a database)",
    "PubChem BioAssay Ki via 04d + NCBI Gene species via 04e":
        "(derived, not a database)",
    "openFDA label + CTD curated chemical-gene interaction":
        "(derived, not a database)",
    "KEGG REST pathway membership x drug-gene nodes": "(derived, not a database)",
    "KEGG / Reactome pathway membership": "(derived, not a database)",
    "Europe PMC REST + PubMed (NCBI E-utilities)": "(derived, not a database)",
    "Europe PMC REST (search, resultType=core) + PubMed efetch (abstract backfill)":
        "(derived, not a database)",
    "DrugComb + DrugCombDB + NCI ALMANAC + PubChem BioAssay":
        "(derived, not a database)",
    "DrugCombDB + PubChem BioAssay": "(derived, not a database)",
    "DrugCombDB + PubChem BioAssay + NCI ALMANAC": "(derived, not a database)",
    "AOP-Wiki XML + gene nodes (link proposed by this analysis)":
        "(derived, not a database)",
    "openFDA FAERS via 35_pair_all_nulls.csv": "(derived, not a database)",
    "PubChem BioAssay + NCBI Gene": "(derived, not a database)",
}

# 파생 산출물. 데이터베이스가 아니다. 기여 순위에 올리지 않는다.
DERIVED_PREFIXES = ("derived", "aggregate", "same", "computed", "evidence_table",
                    "collection gaps", "analysis gaps", "exclusion audit",
                    "queries that returned nothing", "the four combination resources",
                    "every collected file", "04d_tox21", "34_pair", "35_pair",
                    "03d_class", "47_literature_mixture", "같은 쌍을",
                    "FAERS, DDInter", "PubChem + ChEMBL", "CTD + Open Targets",
                    "KEGG + Reactome", "ICE LD50", "ICE and PubChem",
                    "INCB lists +", "CMS Part D 2024 +", "openFDA FAERS +",
                    "course workbook + published LD50", "classroom workbook",
                    "Expression Atlas, BindingDB, UniChem",
                    "Insecticide_Ingredient_Combinations_Classroom.xlsx + PubChem")


def canon_db(raw):
    """명시 사전 -> 정확 일치만. 없으면 파생/미등재로 분류하고 그대로 남긴다."""
    s = str(raw).strip()
    if s in DB_MAP:
        return DB_MAP[s], "explicit_map"
    low = s.lower()
    for p in DERIVED_PREFIXES:
        if low.startswith(p.lower()):
            return "(derived, not a database)", "derived_prefix"
    return s, "unmapped_passthrough"


# ═══════════════════════════════════════════════════════════════════
# 1. 증거표 + 디스크의 모든 수집 파일에서 DB 별 기여를 센다
# ═══════════════════════════════════════════════════════════════════
def load_evidence():
    e = read("evidence_table.csv")
    if e.empty:
        return e
    c = e["source_db"].map(canon_db)
    e["db"] = [x[0] for x in c]
    e["db_map_rule"] = [x[1] for x in c]
    e["is_excluded"] = e["exclusion_reason"].notna() & \
                       (e["exclusion_reason"].astype(str).str.strip() != "")
    return e


# source_db 열을 가진 data/*.csv 를 전부 긁어 '수집 파일' 층의 레코드 수를 센다.
# 증거표 자신과 61_* 산출물은 제외한다(자기 참조 방지).
SKIP_FILES = {"evidence_table.csv", "evidence_table_summary.csv", "_manifest.csv",
              "_manifest_limitation_patch.csv", "_input_validation.csv",
              "_repro_check.csv", "_source_url_check.csv"}


def scan_collected_files():
    rows = []
    for fp in sorted(glob.glob(os.path.join(DATA, "*.csv"))):
        base = os.path.basename(fp)
        if base in SKIP_FILES or base.startswith("61_"):
            continue
        try:
            head = pd.read_csv(fp, encoding=ENC, nrows=0)
        except Exception as ex:
            gap(base, "unreadable_header", str(ex)[:150])
            continue
        cols = list(head.columns)
        if "source_db" not in cols:
            continue
        try:
            d = pd.read_csv(fp, encoding=ENC, usecols=["source_db"], low_memory=False)
        except Exception as ex:
            gap(base, "unreadable_source_db_column", str(ex)[:150])
            continue
        for raw, n in d["source_db"].value_counts(dropna=False).items():
            db, rule = canon_db(raw)
            rows.append({"file": base, "source_db_raw": raw, "db": db,
                         "map_rule": rule, "n_rows": int(n)})
    return pd.DataFrame(rows)


def node_table(e):
    """노드 = node_from 과 node_to 의 값. 제외행은 노드 기여에 넣지 않는다."""
    keep = e[~e.is_excluded]
    frames = []
    for col in ("node_from", "node_to"):
        f = keep[[col, "db", "arm"]].rename(columns={col: "node"})
        f["node_role"] = col
        frames.append(f)
    nd = pd.concat(frames, ignore_index=True)
    nd["node"] = nd["node"].astype(str).str.strip()
    nd = nd[(nd.node != "") & (nd.node.str.lower() != "nan")]
    return nd


def build_contribution(e, coll):
    nd = node_table(e)
    # 노드별로 그 노드를 내놓은 DB 집합
    node_dbs = nd.groupby("node")["db"].nunique()
    sole_nodes = set(node_dbs[node_dbs == 1].index)

    # 주장(claim) = (node_from, relation, node_to) 3중쌍
    keep = e[~e.is_excluded].copy()
    keep["claim_key"] = (keep.node_from.astype(str).str.strip() + " |" +
                         keep.relation.astype(str).str.strip() + "| " +
                         keep.node_to.astype(str).str.strip())
    claim_dbs = keep.groupby("claim_key")["db"].nunique()
    sole_claims = set(claim_dbs[claim_dbs == 1].index)

    coll_by_db = (coll.groupby("db")["n_rows"].sum() if not coll.empty
                  else pd.Series(dtype=int))
    files_by_db = (coll.groupby("db")["file"].nunique() if not coll.empty
                   else pd.Series(dtype=int))
    raw_by_db = (coll.groupby("db")["source_db_raw"].nunique() if not coll.empty
                 else pd.Series(dtype=int))

    all_dbs = sorted(set(e.db) | set(coll_by_db.index))
    rows = []
    for db in all_dbs:
        ed = e[e.db == db]
        ek = ed[~ed.is_excluded]
        nds = nd[nd.db == db]
        db_nodes = set(nds.node)
        db_sole = db_nodes & sole_nodes
        kd = keep[keep.db == db]
        claims = set(kd.claim_key)
        n_sole_claims = len(claims & sole_claims)
        raws = sorted(set(ed["source_db"].unique()) |
                      set(coll.loc[coll.db == db, "source_db_raw"].unique()
                          if not coll.empty else []))
        rows.append({
            "db": db,
            "is_database": "no" if db.startswith("(derived") else "yes",
            "n_source_db_strings_normalised": len(raws),
            "source_db_strings": " || ".join(str(r) for r in raws)[:900],
            "n_files_contributed": int(files_by_db.get(db, 0)),
            "n_records_collected_files": int(coll_by_db.get(db, 0)),
            "n_records_evidence_table": int(len(ek)),
            "n_records_evidence_table_excluded": int(len(ed) - len(ek)),
            "n_distinct_nodes": len(db_nodes),
            "n_sole_source_nodes": len(db_sole),
            "share_nodes_sole_source": (round(len(db_sole) / len(db_nodes), 4)
                                        if db_nodes else np.nan),
            "n_distinct_claims": len(claims),
            "n_sole_source_claims": n_sole_claims,
            "share_claims_sole_source": (round(n_sole_claims / len(claims), 4)
                                         if claims else np.nan),
            "n_relations": int(ek["relation"].nunique()),
            "relations": ";".join(sorted(ek["relation"].dropna().unique()))[:400],
            "arms_served": ";".join(sorted(ek["arm"].dropna().unique())),
            "n_grade_A": int((ek.evidence_grade == "A").sum()),
            "n_grade_B": int((ek.evidence_grade == "B").sum()),
            "n_grade_C": int((ek.evidence_grade == "C").sum()),
            "n_inferred": int((ek.observed_or_inferred == "inferred").sum()),
            "in_evidence_table": "yes" if len(ed) else "no",
            "map_rules": ";".join(sorted(set(ed.db_map_rule.unique()) |
                                         set(coll.loc[coll.db == db, "map_rule"].unique()
                                             if not coll.empty else []))),
        })
    out = pd.DataFrame(rows)
    out = out.sort_values(["is_database", "n_sole_source_nodes",
                           "n_records_evidence_table"],
                          ascending=[True, False, False]).reset_index(drop=True)
    out.insert(0, "rank_by_sole_source_nodes",
               out["n_sole_source_nodes"].rank(ascending=False, method="min").astype(int))
    return out, sole_nodes, sole_claims, keep, nd


# ═══════════════════════════════════════════════════════════════════
# 2. 조인 그래프. 어떤 식별자가 어떤 DB 쌍을 이었는가.
#    주장하지 않고, 두 DB 가 같은 키를 실제로 들고 있는지 센다.
# ═══════════════════════════════════════════════════════════════════
# (file, 키 열, 식별자 이름, 그 파일이 대표하는 DB 열 또는 고정 DB)
JOIN_SPECS = [
    # 유전자 기호 = HGNC symbol. 두 arm 의 유전자 노드와 신경 기준 집합.
    ("04_drug_gene_nodes.csv", "gene_symbol", "HGNC symbol", "source_db"),
    ("45_insecticide_gene_nodes.csv", "gene_symbol", "HGNC symbol", "source_db"),
    ("48_neuro_gene_reference.csv", "gene_symbol", "HGNC symbol", "source_db"),
    ("04_ctd_chem_gene.csv", "GeneSymbol", "HGNC symbol", "source_db"),
    ("04_chembl_target_genes.csv", "gene_symbol", "HGNC symbol", "source_db"),
    ("07_uniprot_proteins.csv", "symbol", "HGNC symbol", "source_db"),
    ("08_hpa_tissue.csv", "symbol", "HGNC symbol", "source_db"),
    ("18_pdbe_structures.csv", "symbol", "HGNC symbol", "source_db"),
    ("50_bindingdb_affinity.csv", "target_gene_symbol", "HGNC symbol", "source_db"),
    ("50_expression_atlas.csv", "gene_symbol", "HGNC symbol", "source_db"),
    ("04_string_edges.csv", "preferredName_A", "HGNC symbol", "source_db"),
    ("04_string_edges.csv", "preferredName_B", "HGNC symbol", "source_db"),
    ("45_insecticide_ctd_chem_gene.csv", "GeneSymbol", "HGNC symbol", "source_db"),
    ("45_insecticide_chembl.csv", "gene_symbol", "HGNC symbol", "source_db"),
    # PubChem CID
    ("01d_identity_all32.csv", "pubchem_cid", "PubChem CID", "source_db"),
    ("44_insecticide_identity.csv", "pubchem_cid", "PubChem CID", "source_db"),
    ("04d_tox21_neuro_assays.csv", "pubchem_cid", "PubChem CID", "source_db"),
    ("46_insecticide_toxcast.csv", "pubchem_cid", "PubChem CID", "source_db"),
    # ChEMBL id
    ("04_chembl_targets.csv", "target_chembl_id", "ChEMBL ID", "source_db"),
    ("45_insecticide_chembl.csv", "target_chembl_id", "ChEMBL ID", "source_db"),
    # InChIKey
    ("01d_identity_all32.csv", "inchikey", "InChIKey", "source_db"),
    ("44_insecticide_identity.csv", "inchikey", "InChIKey", "source_db"),
    ("50_bindingdb_affinity.csv", "substance_inchikey", "InChIKey", "source_db"),
    # CAS
    ("01d_identity_all32.csv", "cas_incb", "CAS RN", "source_db"),
    ("44_insecticide_identity.csv", "cas_pubchem", "CAS RN", "source_db"),
    ("23_ice_all_endpoints.csv", "casrn", "CAS RN", "source_db"),
    ("45_insecticide_ctd_chem_gene.csv", "CasRN", "CAS RN", "source_db"),
    ("44_insecticide_ctd.csv", "casrn", "CAS RN", "source_db"),
    ("46_insecticide_ice_all.csv", "casrn", "CAS RN", "source_db"),
    # ATC
    ("17_atc_classes.csv", "atc_code", "ATC code (as stored)", "source_db"),
    ("05_ddinter_pairs.csv", "atc_code", "ATC code (as stored)", "source_db"),
    # 같은 코드체계를 서로 다른 단계로 저장해 두면 조인은 조용히 0 이 된다.
    # 1단계(첫 글자)로 잘라 다시 센다. 두 수를 같이 내야 원인이 보인다.
    ("17_atc_classes.csv", "atc_code", "ATC code (level 1)", "source_db"),
    ("05_ddinter_pairs.csv", "atc_code", "ATC code (level 1)", "source_db"),
    # UniProt accession
    ("07_uniprot_proteins.csv", "accession", "UniProt accession", "source_db"),
    ("18_pdbe_structures.csv", "accession", "UniProt accession", "source_db"),
    ("50_bindingdb_affinity.csv", "target_uniprot", "UniProt accession", "source_db"),
    # SPL set_id
    ("02_fda_label_manifest.csv", "set_id", "FDA SPL set_id", "source_db"),
    ("02_fda_label_sections.csv", "set_id", "FDA SPL set_id", "source_db"),
    ("21_label_warning_hits.csv", "set_id", "FDA SPL set_id", "source_db"),
    # PubMed id
    ("14_pubmed_literature.csv", "pmid", "PubMed ID", "source_db"),
    ("27_europepmc_literature.csv", "pmid", "PubMed ID", "source_db"),
    ("47_literature_mixture.csv", "pmid", "PubMed ID", "source_db"),
    ("53_synergy_literature_screened.csv", "pmid", "PubMed ID", "source_db"),
    # AOP id
    ("29_aopwiki_aops.csv", "aop_id", "AOP-Wiki AOP id", "source_db"),
    ("48_aopwiki_neuro_events.csv", "aop_id", "AOP-Wiki AOP id", "source_db"),
    ("44_insecticide_aopwiki.csv", "aop_id", "AOP-Wiki AOP id", "source_db"),
    # MeSH disease id (CTD 배포본과 Open Targets 질병축이 만나는 자리)
    ("24_ctd_diseases_all.csv", "disease_id", "MeSH/disease id", "source_db"),
    ("44_insecticide_ctd.csv", "disease_id", "MeSH/disease id", "source_db"),
    ("48_ctd_neuro_disease.csv", "disease_id", "MeSH/disease id", "source_db"),
]


def norm_key(ident, v):
    s = str(v).strip()
    if s == "" or s.lower() in ("nan", "none", "-", "na"):
        return None
    if ident == "HGNC symbol":
        return s.upper()
    if ident == "PubChem CID":
        try:
            return "CID:%d" % int(float(s))
        except Exception:
            return None
    if ident == "CAS RN":
        return s.replace(" ", "")
    if ident == "ATC code (level 1)":
        return s[:1].upper() if s[:1].isalpha() else None
    return s


def build_join_graph():
    """키 -> {db: 레코드수}. 같은 키를 들고 있는 DB 쌍마다 한 행."""
    per_ident = collections.defaultdict(
        lambda: collections.defaultdict(collections.Counter))  # ident -> key -> db -> n
    ident_files = collections.defaultdict(lambda: collections.defaultdict(set))
    seen_specs = set()
    for fname, keycol, ident, dbcol in JOIN_SPECS:
        fp = os.path.join(DATA, fname)
        if not os.path.exists(fp):
            gap("join:%s" % fname, "input_missing", "not on disk")
            continue
        try:
            head = pd.read_csv(fp, encoding=ENC, nrows=0)
        except Exception as ex:
            gap("join:%s" % fname, "unreadable", str(ex)[:150])
            continue
        if keycol not in head.columns:
            gap("join:%s" % fname, "join_column_absent",
                "column '%s' is not in this file, so the %s join could not be counted "
                "from it" % (keycol, ident))
            continue
        if dbcol not in head.columns:
            gap("join:%s" % fname, "source_db_column_absent", keycol)
            continue
        d = pd.read_csv(fp, encoding=ENC, usecols=[keycol, dbcol], low_memory=False)
        seen_specs.add((fname, keycol, ident))
        for raw_db, sub in d.groupby(dbcol):
            db, _ = canon_db(raw_db)
            if db.startswith("(derived"):
                continue
            for v in sub[keycol]:
                k = norm_key(ident, v)
                if k is None:
                    continue
                per_ident[ident][k][db] += 1
                ident_files[ident][db].add(fname)

    rows = []
    for ident, keys in per_ident.items():
        pair_keys = collections.Counter()
        pair_recs = collections.Counter()
        for k, dbc in keys.items():
            dbs = sorted(dbc)
            if len(dbs) < 2:
                continue
            for a, b in itertools.combinations(dbs, 2):
                pair_keys[(a, b)] += 1
                # 그 키 위를 건넌 레코드: 양쪽 DB 의 레코드 수를 각각 적고 합도 적는다
                pair_recs[(a, b)] += dbc[a] + dbc[b]
        if not pair_keys:
            holders = sorted({db for k in keys for db in keys[k]})
            if len(holders) < 2:
                gap("join:%s" % ident, "identifier_held_by_one_database_only",
                    "after normalising source_db names every record keyed on this "
                    "identifier belongs to one database (%s), so it joined files "
                    "within a database and not two databases to each other."
                    % ("; ".join(holders) if holders else "none"))
            else:
                gap("join:%s" % ident, "two_databases_hold_it_but_share_no_key",
                    "%s both carry this identifier, but they share not one value, so "
                    "no record crossed on it. The identifier was available and the "
                    "join did not happen." % " and ".join(holders))
                for a, b in itertools.combinations(holders, 2):
                    rows.append({
                        "db_a": a, "db_b": b, "join_identifier": ident,
                        "n_shared_keys": 0, "n_records_crossing": 0,
                        "n_keys_db_a_total": sum(1 for k in keys if a in keys[k]),
                        "n_keys_db_b_total": sum(1 for k in keys if b in keys[k]),
                        "files_db_a": ";".join(sorted(ident_files[ident][a])),
                        "files_db_b": ";".join(sorted(ident_files[ident][b])),
                    })
        for (a, b), nk in sorted(pair_keys.items(), key=lambda x: -x[1]):
            rows.append({
                "db_a": a, "db_b": b, "join_identifier": ident,
                "n_shared_keys": int(nk),
                "n_records_crossing": int(pair_recs[(a, b)]),
                "n_keys_db_a_total": sum(1 for k in keys if a in keys[k]),
                "n_keys_db_b_total": sum(1 for k in keys if b in keys[k]),
                "files_db_a": ";".join(sorted(ident_files[ident][a])),
                "files_db_b": ";".join(sorted(ident_files[ident][b])),
            })
    jg = pd.DataFrame(rows)

    # --- UniChem: 화학 식별자 매핑은 주장하지 않고 파일에서 읽는다 ---
    u = read("50_unichem_mapping.csv")
    urows = []
    if not u.empty and {"standard_inchikey", "mapped_source_name",
                        "is_core_join_source"}.issubset(u.columns):
        core = u[u["is_core_join_source"].astype(str).str.lower().isin(
            ["true", "1", "yes"])].copy()
        if core.empty:
            gap("unichem", "no_core_join_source_rows",
                "is_core_join_source has no true value; the nine core sources could "
                "not be read from the file")
        key2src = core.groupby("standard_inchikey")["mapped_source_name"].apply(
            lambda s: sorted(set(s)))
        sub2src = core.groupby("substance")["mapped_source_name"].apply(
            lambda s: sorted(set(s)))
        pair_keys = collections.Counter()
        for k, srcs in key2src.items():
            for a, b in itertools.combinations(sorted(srcs), 2):
                pair_keys[(a, b)] += 1
        pair_subs = collections.Counter()
        for s, srcs in sub2src.items():
            for a, b in itertools.combinations(sorted(srcs), 2):
                pair_subs[(a, b)] += 1
        for (a, b), nk in sorted(pair_keys.items(), key=lambda x: -x[1]):
            urows.append({
                "db_a": "UniChem->%s" % a, "db_b": "UniChem->%s" % b,
                "join_identifier": "standard InChIKey (UniChem core join source)",
                "n_shared_keys": int(nk),
                "n_records_crossing": int(pair_subs[(a, b)]),
                "n_keys_db_a_total": int(core[core.mapped_source_name == a]
                                         .standard_inchikey.nunique()),
                "n_keys_db_b_total": int(core[core.mapped_source_name == b]
                                         .standard_inchikey.nunique()),
                "files_db_a": "50_unichem_mapping.csv",
                "files_db_b": "50_unichem_mapping.csv",
            })
    if urows:
        jg = pd.concat([jg, pd.DataFrame(urows)], ignore_index=True)
    if not jg.empty:
        jg = jg.sort_values(["join_identifier", "n_shared_keys"],
                            ascending=[True, False]).reset_index(drop=True)
    return jg


# ═══════════════════════════════════════════════════════════════════
# 3. Leave-one-database-out: 교차도메인 공유 신경 유전자
# ═══════════════════════════════════════════════════════════════════
def _norm_sym(s):
    return str(s).strip().upper()


def load_lo_inputs():
    drug = read("04_drug_gene_nodes.csv")
    ins = read("45_insecticide_gene_nodes.csv")
    ref = read("48_neuro_gene_reference.csv")
    if drug.empty or ins.empty or ref.empty:
        gap("leave_one_out", "input_missing",
            "one of 04_drug_gene_nodes / 45_insecticide_gene_nodes / "
            "48_neuro_gene_reference is unreadable; leave-one-out cannot be rebuilt")
        return None
    frames = []
    for d, arm in ((drug, "drug"), (ins, "insecticide")):
        x = d.rename(columns={"drug": "substance"}).copy()
        x["arm"] = arm
        x["gene_symbol"] = x["gene_symbol"].map(_norm_sym)
        x = x[~x.gene_symbol.isin(["", "NAN"])]
        x["db"] = [canon_db(v)[0] for v in x["source_db"]]
        frames.append(x[["substance", "gene_symbol", "arm", "db"]])
    nodes = pd.concat(frames, ignore_index=True)
    nodes["substance"] = nodes["substance"].astype(str).str.strip()
    ref = ref.copy()
    ref["gene_symbol"] = ref["gene_symbol"].map(_norm_sym)
    ref = ref[~ref.gene_symbol.isin(["", "NAN"])]
    ref["db"] = [canon_db(v)[0] for v in ref["source_db"]]
    ref["grade1"] = ref["evidence_grade"].astype(str).str.upper().str[0]
    return nodes, ref[["gene_symbol", "db", "grade1"]]


def crossdomain(nodes, ref, tier="medium"):
    """49 와 같은 규칙. 순열 대신 정확 초기하 꼬리확률을 쓴다(같은 귀무모형)."""
    if tier == "strict":
        neuro = set(ref.loc[ref.grade1 == "A", "gene_symbol"])
    elif tier == "medium":
        neuro = set(ref.loc[ref.grade1.isin(["A", "B"]), "gene_symbol"])
    else:
        neuro = set(ref["gene_symbol"])
    drugs = sorted(nodes.loc[nodes.arm == "drug", "substance"].unique())
    inss = sorted(nodes.loc[nodes.arm == "insecticide", "substance"].unique())
    if not drugs or not inss:
        return pd.DataFrame(), neuro, set()
    gset = {s: set(g.gene_symbol) for s, g in nodes.groupby("substance")}
    pool = set(nodes.gene_symbol)
    N = len(pool)
    K = len(pool & neuro)

    tail_cache = {}

    def tail(na, nb, x):
        """P(공유 신경 유전자 >= x). A,B 를 풀에서 무작위로 뽑았을 때.

        교집합 크기 m 은 Hypergeom(N, na, nb), m 이 주어지면 그 교집합은 풀의
        균일 랜덤 m-부분집합이므로 신경 유전자 수는 Hypergeom(N, K, m).
        """
        if x <= 0 or K == 0 or N == 0:
            return np.nan, np.nan
        key = (na, nb, x)
        if key in tail_cache:
            return tail_cache[key]
        ms = np.arange(0, min(na, nb) + 1)
        pm = hypergeom.pmf(ms, N, na, nb)
        p = float(np.sum(pm * hypergeom.sf(x - 1, N, K, ms)))
        em = float(np.sum(pm * ms)) * (K / float(N))
        tail_cache[key] = (p, em)
        return p, em

    rows = []
    for a in drugs:
        ga = gset[a]
        for b in inss:
            gb = gset[b]
            inter = ga & gb
            ineuro = inter & neuro
            p, em = tail(len(ga), len(gb), len(ineuro))
            rows.append({"drug": a, "insecticide": b,
                         "n_genes_drug": len(ga), "n_genes_insecticide": len(gb),
                         "n_shared": len(inter), "n_shared_neuro": len(ineuro),
                         "hypergeom_p": p, "null_mean_neuro": em})
    df = pd.DataFrame(rows)
    if not df.empty and df.hypergeom_p.notna().any():
        m = df.hypergeom_p.notna()
        p = df.loc[m, "hypergeom_p"].values
        order = np.argsort(p)
        n = len(p)
        q = np.empty_like(p)
        prev = 1.0
        for rank in range(n - 1, -1, -1):
            i = order[rank]
            prev = min(prev, p[i] * n / (rank + 1))
            q[i] = min(prev, 1.0)
        df.loc[m, "q"] = q
    return df, neuro, pool


def summarise_cd(df):
    if df.empty:
        return dict(n_pairs=0, n_pairs_any_neuro=0, top_pair="", top_n=0,
                    n_sig=0, mean_shared_neuro=np.nan, max_shared_neuro=0)
    d = df.sort_values(["n_shared_neuro", "n_shared"], ascending=False)
    top = d.iloc[0]
    return dict(
        n_pairs=int(len(df)),
        n_pairs_any_neuro=int((df.n_shared_neuro > 0).sum()),
        top_pair="%s x %s" % (top.drug, top.insecticide),
        top_n=int(top.n_shared_neuro),
        n_sig=int((df.get("q", pd.Series(dtype=float)) < 0.05).sum())
              if "q" in df.columns else 0,
        mean_shared_neuro=round(float(df.n_shared_neuro.mean()), 3),
        max_shared_neuro=int(df.n_shared_neuro.max()),
    )


def leave_one_out():
    got = load_lo_inputs()
    if got is None:
        return pd.DataFrame()
    nodes, ref = got
    base_df, base_neuro, base_pool = crossdomain(nodes, ref)
    base = summarise_cd(base_df)
    contributing = sorted(set(nodes.db) | set(ref.db))
    rows = [{
        "db_removed": "(none: baseline)",
        "removes_gene_nodes": 0, "removes_neuro_reference_rows": 0,
        "n_drug_substances": int(nodes.loc[nodes.arm == "drug", "substance"].nunique()),
        "n_insecticide_substances": int(
            nodes.loc[nodes.arm == "insecticide", "substance"].nunique()),
        "n_neuro_reference_genes_medium": len(base_neuro),
        "n_gene_pool": len(base_pool),
        **base,
        "top_pair_changed": "no", "result_survives": "baseline",
        "verdict": "Baseline recomputed here from the gene-node files, so every row "
                   "below is compared against the same computation. Cross-check "
                   "against 49_crossdomain_shared_genes.csv.",
    }]
    for db in contributing:
        if db.startswith("(derived"):
            continue
        n_nodes_out = int((nodes.db == db).sum())
        n_ref_out = int((ref.db == db).sum())
        nd2 = nodes[nodes.db != db]
        rf2 = ref[ref.db != db]
        if nd2.empty or rf2.empty or \
           nd2.loc[nd2.arm == "drug", "substance"].nunique() == 0 or \
           nd2.loc[nd2.arm == "insecticide", "substance"].nunique() == 0:
            rows.append({
                "db_removed": db,
                "removes_gene_nodes": n_nodes_out,
                "removes_neuro_reference_rows": n_ref_out,
                "n_drug_substances": int(nd2.loc[nd2.arm == "drug",
                                                 "substance"].nunique()),
                "n_insecticide_substances": int(nd2.loc[nd2.arm == "insecticide",
                                                        "substance"].nunique()),
                "n_neuro_reference_genes_medium": np.nan, "n_gene_pool": np.nan,
                "n_pairs": 0, "n_pairs_any_neuro": 0, "top_pair": "", "top_n": 0,
                "n_sig": 0, "mean_shared_neuro": np.nan, "max_shared_neuro": 0,
                "top_pair_changed": "yes",
                "result_survives": "no",
                "verdict": "RESULT DOES NOT SURVIVE: removing this database empties "
                           "one arm or the neuro reference, so no cross-domain pair "
                           "can be formed at all. The cross-domain result depends "
                           "entirely on this database.",
            })
            continue
        df2, neuro2, pool2 = crossdomain(nd2, rf2)
        s = summarise_cd(df2)
        changed = "yes" if s["top_pair"] != base["top_pair"] else "no"
        lost = base["n_pairs_any_neuro"] - s["n_pairs_any_neuro"]
        if s["n_pairs_any_neuro"] == 0:
            survives, verdict = "no", (
                "RESULT DOES NOT SURVIVE: with this database removed no pair shares a "
                "single neuro-reference gene. The finding rests entirely on it.")
        elif lost > 0.5 * max(base["n_pairs_any_neuro"], 1):
            survives, verdict = "weakened", (
                "RESULT WEAKENED: more than half the pairs that shared a neuro gene "
                "(%d of %d) stop doing so without this database." %
                (lost, base["n_pairs_any_neuro"]))
        elif changed == "yes":
            survives, verdict = "yes, reordered", (
                "The result survives in kind but the ranking changes: the top pair is "
                "no longer %s but %s." % (base["top_pair"], s["top_pair"]))
        elif lost == 0 and s["max_shared_neuro"] == base["max_shared_neuro"]:
            survives, verdict = "yes, unchanged", (
                "Removing this database changes nothing in the cross-domain result: "
                "the same pairs share the same number of neuro genes. Within this "
                "result it is redundant with the other sources.")
        else:
            survives, verdict = "yes", (
                "The result survives: %d of %d pairs still share a neuro gene and the "
                "top pair is unchanged." % (s["n_pairs_any_neuro"],
                                            base["n_pairs_any_neuro"]))
        rows.append({
            "db_removed": db,
            "removes_gene_nodes": n_nodes_out,
            "removes_neuro_reference_rows": n_ref_out,
            "n_drug_substances": int(nd2.loc[nd2.arm == "drug", "substance"].nunique()),
            "n_insecticide_substances": int(
                nd2.loc[nd2.arm == "insecticide", "substance"].nunique()),
            "n_neuro_reference_genes_medium": len(neuro2),
            "n_gene_pool": len(pool2),
            **s,
            "top_pair_changed": changed,
            "result_survives": survives,
            "verdict": verdict,
        })
    out = pd.DataFrame(rows)
    # 재계산한 기준선이 49 가 낸 공개 결과와 같은지 **파일에서** 확인한다.
    pub = read("49_crossdomain_shared_genes.csv", required=False)
    if pub.empty:
        gap("leave_one_out", "published_result_unreadable",
            "49_crossdomain_shared_genes.csv could not be read, so the recomputed "
            "baseline could not be checked against the published one")
        out["baseline_matches_published"] = "not checked"
    else:
        ptop = pub.sort_values(["n_shared_neuro", "n_shared"],
                               ascending=False).iloc[0]
        same = (len(pub) == base["n_pairs"] and
                int((pub.n_shared_neuro > 0).sum()) == base["n_pairs_any_neuro"] and
                "%s x %s" % (ptop.drug, ptop.insecticide) == base["top_pair"] and
                int(ptop.n_shared_neuro) == base["top_n"])
        nq = (int((pub.perm_q_neuro < 0.05).sum())
              if "perm_q_neuro" in pub.columns else -1)
        out["baseline_matches_published"] = (
            "yes: %d pairs, %d with a shared neuro gene, top %s n=%d, identical to "
            "49_crossdomain_shared_genes.csv. Published permutation q<0.05 on %d "
            "pairs; the hypergeometric tail used here gives %d, so the substitute "
            "null tracks the permutation null." %
            (base["n_pairs"], base["n_pairs_any_neuro"], base["top_pair"],
             base["top_n"], nq, base["n_sig"])) if same else (
            "NO: recomputed baseline is %d pairs / %d with a shared neuro gene / top "
            "%s n=%d, while 49_crossdomain_shared_genes.csv holds %d / %d / %s x %s "
            "n=%d. The leave-one-out rows below are relative to the recomputed "
            "baseline, not the published one." %
            (base["n_pairs"], base["n_pairs_any_neuro"], base["top_pair"],
             base["top_n"], len(pub), int((pub.n_shared_neuro > 0).sum()),
             ptop.drug, ptop.insecticide, int(ptop.n_shared_neuro)))
        if not same:
            gap("leave_one_out", "baseline_differs_from_published",
                out["baseline_matches_published"].iloc[0][:400])
    out["baseline_top_pair"] = base["top_pair"]
    out["baseline_top_n_shared_neuro"] = base["top_n"]
    out["baseline_n_pairs_any_neuro"] = base["n_pairs_any_neuro"]
    out["delta_n_pairs_any_neuro"] = out["n_pairs_any_neuro"] - base["n_pairs_any_neuro"]
    return out


# ═══════════════════════════════════════════════════════════════════
# 4. 단일 출처 주장
# ═══════════════════════════════════════════════════════════════════
def single_source(keep, nd, sole_nodes, sole_claims):
    rows = []
    # (가) 노드
    sn = nd[nd.node.isin(sole_nodes)]
    for (db, arm), g in sn.groupby(["db", "arm"]):
        u = sorted(set(g.node))
        rows.append({"db": db, "claim_kind": "node", "arm": arm, "relation": "",
                     "n_claims": len(u),
                     "examples": " | ".join(u[:8])[:500]})
    # (나) 관계 3중쌍
    sc = keep[keep.claim_key.isin(sole_claims)]
    for (db, rel, arm), g in sc.groupby(["db", "relation", "arm"]):
        u = sorted(set(g.claim_key))
        rows.append({"db": db, "claim_kind": "relation", "arm": arm, "relation": rel,
                     "n_claims": len(u),
                     "examples": " | ".join(u[:5])[:500]})
    out = pd.DataFrame(rows)
    if out.empty:
        gap("single_source", "no_rows", "no sole-source claim could be formed")
        return out
    return out.sort_values(["claim_kind", "n_claims"],
                           ascending=[True, False]).reset_index(drop=True)


# ═══════════════════════════════════════════════════════════════════
# 5. 침묵 대 부재
#    PBO/CYP 가 본보기다. 같은 모양의 사실을 더 찾는다.
#    PROBE = (fact_id, 사실 문장, DB, 파일, 물질 열, 행 필터(열->정규식))
#    모든 수는 파일에서 세고, 하나도 가정하지 않는다.
# ═══════════════════════════════════════════════════════════════════
PBO_ALIASES = r"piperonyl"
# 분석 격자의 의약품 32종. 01d_identity_all32.csv 에서 읽어 정규식으로 쓴다.
def _grid_drug_regex():
    g = read("01d_identity_all32.csv", required=False)
    if g.empty or "requested_name" not in g.columns:
        gap("grid_drugs", "input_missing",
            "01d_identity_all32.csv is unreadable, so probes that must be scoped to "
            "the 32 grid drugs could not be scoped and are not run")
        return None
    names = [re.escape(str(x).strip()) for x in g["requested_name"].dropna()]
    return "|".join(sorted(set(names), key=len, reverse=True))


GRID_DRUGS = _grid_drug_regex()
INHIB = r"decreases\^activity|decreases\^reaction"
# 측정된 친화도를 나타내는 문자열. 단어 경계를 걸지 않으면 DNMT1 의 "NMT" 가
# nM 으로 잡힌다. 실제로 그렇게 잡혔고, 그래서 경계를 건다.
AFFIN = r"\bIC50\b|\bEC50\b|\bKi\b|\bKd\b|[0-9]\s?(nM|uM|\u00b5M)\b"

PROBES = [
    # F1 (본보기) PBO 가 사람 CYP 를 억제하는가
    ("F1", "Piperonyl butoxide inhibits a human cytochrome P450",
     "CTD", "45_insecticide_ctd_chem_gene.csv", "ChemicalName",
     {"ChemicalName": PBO_ALIASES, "GeneSymbol": r"^CYP", "Organism": r"Homo sapiens",
      "InteractionActions": INHIB}),
    ("F1", "Piperonyl butoxide inhibits a human cytochrome P450",
     "BindingDB", "50_bindingdb_affinity.csv", "substance",
     {"substance": PBO_ALIASES, "target_gene_symbol": r"^CYP",
      "measure": r"IC50|Ki|Kd"}),
    ("F1", "Piperonyl butoxide inhibits a human cytochrome P450",
     "ChEMBL", "45_insecticide_chembl.csv", "substance",
     {"substance": PBO_ALIASES, "target_pref_name": r"[Cc]ytochrome P450|^CYP",
      "organism": r"Homo sapiens"}),
    ("F1", "Piperonyl butoxide inhibits a human cytochrome P450",
     "openFDA SPL drug label", "02_label_cyp_roles.csv", None,
     {"__any__": PBO_ALIASES}),
    ("F1", "Piperonyl butoxide inhibits a human cytochrome P450",
     "FDA DDI table", "02_fda_ddi_index.csv", None, {"__any__": PBO_ALIASES}),

    # F1b 같은 사실에서 종 조건만 푼다. 답이 뒤집히면 그것이 결과다.
    ("F1b", "Piperonyl butoxide inhibits a cytochrome P450 in ANY species",
     "ChEMBL", "45_insecticide_chembl.csv", "substance",
     {"substance": PBO_ALIASES, "target_pref_name": r"[Cc]ytochrome P450|^CYP",
      "action_type": r"INHIBITOR"}),
    ("F1b", "Piperonyl butoxide inhibits a cytochrome P450 in ANY species",
     "CTD", "45_insecticide_ctd_chem_gene.csv", "ChemicalName",
     {"ChemicalName": PBO_ALIASES, "GeneSymbol": r"^CYP",
      "InteractionActions": INHIB}),
    ("F1b", "Piperonyl butoxide inhibits a cytochrome P450 in ANY species",
     "BindingDB", "50_bindingdb_affinity.csv", "substance",
     {"substance": PBO_ALIASES, "target_gene_symbol": r"^CYP"}),

    # F2 PBO 에 측정된 표적 친화도가 있는가 (CTD 는 유전자는 주지만 수치는 안 준다)
    ("F2", "Piperonyl butoxide has a measured affinity against any human target",
     "CTD", "45_insecticide_ctd_chem_gene.csv", "ChemicalName",
     {"ChemicalName": PBO_ALIASES, "Interaction": AFFIN}),
    ("F2", "Piperonyl butoxide has a measured affinity against any human target",
     "BindingDB", "50_bindingdb_affinity.csv", "substance",
     {"substance": PBO_ALIASES}),
    ("F2", "Piperonyl butoxide has a measured affinity against any human target",
     "PubChem", "45_insecticide_assays.csv", "substance",
     {"substance": PBO_ALIASES}),

    # F3 PBO 는 살충 활성이 없는 상승작용제다: 신경 assay 에서 활성이 있는가
    ("F3", "Piperonyl butoxide is active in an in vitro neuro assay",
     "NICEATM ICE", "46_insecticide_ice_neuro.csv", None, {"__any__": PBO_ALIASES}),
    ("F3", "Piperonyl butoxide is active in an in vitro neuro assay",
     "PubChem", "46_insecticide_toxcast.csv", None, {"__any__": PBO_ALIASES}),
    ("F3", "Piperonyl butoxide is active in an in vitro neuro assay",
     "AOP-Wiki", "44_insecticide_aopwiki.csv", None, {"__any__": PBO_ALIASES}),

    # F4 살충제 성분이 사람 유해사례 자료에 나타나는가
    ("F4", "Insecticide ingredients appear in a human adverse-event database",
     "openFDA FAERS", "03_faers_single_counts.csv", None,
     {"__any__": r"permethrin|pyrethr|bifenthrin|deltamethrin|piperonyl|cyphenothrin|"
                 r"prallethrin|transfluthrin|metofluthrin|etofenprox|imiprothrin|"
                 r"cypermethrin|cyhalothrin|phenothrin"}),
    ("F4", "Insecticide ingredients appear in a human adverse-event database",
     "SIDER", "20_sider_all_effects.csv", None,
     {"__any__": r"permethrin|pyrethr|bifenthrin|deltamethrin|piperonyl"}),
    ("F4", "Insecticide ingredients appear in a human adverse-event database",
     "openFDA CVM animal ADE", "57_vet_adverse_events.csv", None,
     {"__any__": r"permethrin|pyrethr|bifenthrin|deltamethrin|piperonyl|"
                 r"cypermethrin|cyhalothrin|phenothrin|etofenprox"}),

    # F5 의약품 32종 중 하나라도 CYP 억제제로 기록되는가 (라벨은 전부 기질이었다)
    #    CTD 를 셀 때 방향을 반드시 건다. PBO 에서 본 그 함정이 여기서도 나온다:
    #    "Amiodarone inhibits the reaction [CYP3A4 ... Midazolam]" 은 미다졸람이
    #    **기질**이라는 뜻이지 억제제라는 뜻이 아니다. 주어가 우리 약물인 행만 센다.
    ("F5", "Any grid drug is recorded as a CYP inhibitor",
     "openFDA SPL drug label", "02_label_cyp_roles.csv", None, {"role": r"inhibitor"}),
    ("F5", "Any grid drug is recorded as a CYP inhibitor",
     "FDA DDI table", "02_fda_ddi_index.csv", None,
     {"role": r"inhibitor", "agent": GRID_DRUGS}),
    ("F5", "Any grid drug is recorded as a CYP inhibitor",
     "CTD", "04_ctd_chem_gene.csv", None,
     {"Interaction": r"^[^\[]+ results in decreased activity of CYP",
      "GeneSymbol": r"^CYP", "Organism": r"Homo sapiens"}),

    # F5b 같은 CTD 행을 방향을 걸지 않고 세면 어떻게 되는가. 두 수를 같이 낸다.
    ("F5b", "CTD rows read without checking the direction of the interaction",
     "CTD (direction not checked)", "04_ctd_chem_gene.csv", None,
     {"GeneSymbol": r"^CYP", "InteractionActions": INHIB,
      "Organism": r"Homo sapiens"}),
    ("F5b", "CTD rows read without checking the direction of the interaction",
     "CTD (our drug is the grammatical subject)", "04_ctd_chem_gene.csv", None,
     {"Interaction": r"^[^\[]+ results in decreased activity of CYP",
      "GeneSymbol": r"^CYP", "Organism": r"Homo sapiens"}),

    # F6 두 노출군이 같은 약물동태 다리를 쓰는가: 살충제 쪽 CYP 유전자
    ("F6", "An insecticide ingredient reaches a CYP gene",
     "CTD", "45_insecticide_ctd_chem_gene.csv", None, {"GeneSymbol": r"^CYP"}),
    ("F6", "An insecticide ingredient reaches a CYP gene",
     "PubChem", "45_insecticide_gene_nodes.csv", None,
     {"gene_symbol": r"^CYP", "source_db": r"PubChem"}),
    ("F6", "An insecticide ingredient reaches a CYP gene",
     "ChEMBL", "45_insecticide_gene_nodes.csv", None,
     {"gene_symbol": r"^CYP", "source_db": r"ChEMBL"}),
    ("F6", "An insecticide ingredient reaches a CYP gene",
     "BindingDB", "50_bindingdb_affinity.csv", None, {"target_gene_symbol": r"^CYP"}),

    # F7 조합 제품에서 측정된 상승작용이 보고되었는가
    ("F7", "A measured synergy is reported for a co-formulated insecticide pair",
     "PubChem", "54_combination_screens.csv", None, {"__any__": r"."}),
    ("F7", "A measured synergy is reported for a co-formulated insecticide pair",
     "Europe PMC", "53_synergy_literature_screened.csv", None, {"__any__": r"."}),
    ("F7", "A measured synergy is reported for a co-formulated insecticide pair",
     "NICEATM ICE", "53_measured_synergy.csv", None, {"__any__": r"."}),

    # F8 의약품 쌍의 상호작용이 전용 상호작용 DB 에 있는가 (FAERS 만으로는 안 된다)
    ("F8", "The opioid x benzodiazepine pair is recorded in a curated interaction DB",
     "DDInter", "05_ddinter_pairs.csv", None, {"__any__": r"."}),
    ("F8", "The opioid x benzodiazepine pair is recorded in a curated interaction DB",
     "TWOSIDES/nSides", "06_twosides_pairs.csv", None, {"__any__": r"."}),
    ("F8", "The opioid x benzodiazepine pair is recorded in a curated interaction DB",
     "openFDA FAERS", "03_faers_pair_counts.csv", None, {"__any__": r"."}),

    # F9 유전자에 사람 단백질 구조가 있는가
    ("F9", "Our genes have an experimentally determined human protein structure",
     "PDBe", "18_pdbe_structures.csv", None, {"__any__": r"."}),
    ("F9", "Our genes have an experimentally determined human protein structure",
     "UniProtKB", "07_uniprot_proteins.csv", None, {"__any__": r"."}),

    # F10 두 노출군이 같은 AOP 에 놓이는가
    ("F10", "Both arms are placed on a shared adverse outcome pathway",
     "AOP-Wiki", "51_shared_node_pairs.csv", None, {"__any__": r"."}),
    ("F10", "Both arms are placed on a shared adverse outcome pathway",
     "KEGG", "31_psych_pathway_membership.csv", None, {"__any__": r"."}),
    ("F10", "Both arms are placed on a shared adverse outcome pathway",
     "Reactome", "04_reactome_pathways.csv", None, {"__any__": r"."}),
]


def run_probe(fname, filters):
    """파일을 읽어 필터에 맞는 행 수를 센다. 파일/열이 없으면 'not asked' 로 구분."""
    fp = os.path.join(DATA, fname)
    if not os.path.exists(fp):
        return None, "file_absent", 0
    try:
        d = pd.read_csv(fp, encoding=ENC, low_memory=False)
    except Exception as ex:
        return None, "unreadable:%s" % str(ex)[:80], 0
    total = len(d)
    mask = pd.Series(True, index=d.index)
    for col, pat in filters.items():
        if col == "__any__":
            joined = d.astype(str).apply(lambda r: " | ".join(r), axis=1)
            mask &= joined.str.contains(pat, case=False, regex=True, na=False)
            continue
        if col not in d.columns:
            return None, "column_absent:%s" % col, total
        mask &= d[col].astype(str).str.contains(pat, case=False, regex=True, na=False)
    return int(mask.sum()), "ok", total


def silence_vs_absence():
    recs = []
    for fact_id, fact, db, fname, _subcol, filters in PROBES:
        n, status, total = run_probe(fname, filters)
        recs.append({"fact_id": fact_id, "fact": fact, "db": db,
                     "probe_file": fname,
                     "probe_filter": "; ".join("%s~/%s/" % (k, v)
                                               for k, v in filters.items())[:300],
                     "n_rows_matching": (np.nan if n is None else n),
                     "n_rows_in_file": total,
                     "probe_status": status})
    pr = pd.DataFrame(recs)

    rows = []
    for fact_id, g in pr.groupby("fact_id", sort=True):
        fact = g["fact"].iloc[0]
        asked = g[g.probe_status == "ok"]
        not_asked = g[g.probe_status != "ok"]
        zero = asked[asked.n_rows_matching == 0]
        nonzero = asked[asked.n_rows_matching > 0]
        if nonzero.empty:
            verdict = ("GENUINE ABSENCE so far: every database this project queried "
                       "for this fact returned nothing. That is a statement about "
                       "%d databases, not about the substance." % len(asked))
            misled = "no (no source contradicts the zeros)"
        elif zero.empty:
            verdict = ("No silence: every database queried returned rows. "
                       "Agreement here is replication, not correction.")
            misled = "no"
        else:
            verdict = ("SILENCE IS NOT ABSENCE: %s returned zero while %s returned "
                       "rows for the same fact. Reading the zero as the substance's "
                       "silence would have been wrong." %
                       (", ".join(sorted(zero.db)),
                        ", ".join("%s (n=%d)" % (r.db, int(r.n_rows_matching))
                                  for r in nonzero.itertuples())))
            misled = "yes"
        rows.append({
            "fact_id": fact_id, "fact": fact,
            "n_databases_queried": int(len(asked)),
            "dbs_queried_and_empty": ";".join(sorted(zero.db)),
            "n_dbs_queried_and_empty": int(len(zero)),
            "dbs_with_rows": ";".join("%s=%d" % (r.db, int(r.n_rows_matching))
                                      for r in nonzero.sort_values(
                                          "n_rows_matching", ascending=False)
                                      .itertuples()),
            "corrected_by": ";".join(sorted(nonzero.db)),
            "dbs_not_askable_here": ";".join(
                "%s(%s)" % (r.db, r.probe_status) for r in not_asked.itertuples()),
            "would_one_zero_have_misled": misled,
            "verdict": verdict,
            "probe_detail": " || ".join(
                "%s:%s=%s" % (r.db, r.probe_file,
                              "n/a" if pd.isna(r.n_rows_matching)
                              else int(r.n_rows_matching))
                for r in g.itertuples())[:900],
        })
        for r in not_asked.itertuples():
            gap("silence:%s" % fact_id, "probe_not_runnable",
                "%s via %s: %s" % (r.db, r.probe_file, r.probe_status))
    out = pd.DataFrame(rows)
    if not out.empty:
        out = out.sort_values(["would_one_zero_have_misled", "n_dbs_queried_and_empty"],
                              ascending=[False, False]).reset_index(drop=True)
    return out, pr


# ═══════════════════════════════════════════════════════════════════
def main():
    print("=" * 72)
    print("61  each database's unique contribution")
    print("=" * 72)

    # 정규화 사전부터 내보낸다. 묶음이 감사 가능해야 한다.
    mp = pd.DataFrame(sorted(DB_MAP.items()), columns=["source_db_raw", "db_canonical"])
    mp["rule"] = "explicit_map"
    dp = pd.DataFrame({"source_db_raw": list(DERIVED_PREFIXES),
                       "db_canonical": "(derived, not a database)",
                       "rule": "derived_prefix (startswith)"})
    write(pd.concat([mp, dp], ignore_index=True), "61_db_name_mapping.csv",
          "This is the whole normalisation. Grouping is by exact string match against "
          "the left column, or by the listed prefix for derived products; nothing is "
          "fuzzy-matched. A source_db string absent from this table is carried through "
          "unchanged and flagged map_rule=unmapped_passthrough.")

    print("\n[1] evidence table + collected files")
    e = load_evidence()
    if e.empty:
        gap("evidence_table", "input_missing", "nothing can be computed without it")
        write(pd.DataFrame(GAPS), "61_db_contribution_gaps.csv")
        return
    unmapped = sorted(set(e.loc[e.db_map_rule == "unmapped_passthrough", "source_db"]))
    if unmapped:
        gap("normalisation", "unmapped_source_db_strings",
            "%d evidence-table source_db strings are not in the explicit map and were "
            "carried through unchanged: %s" % (len(unmapped), "; ".join(unmapped)[:400]))
    coll = scan_collected_files()
    if not coll.empty:
        um2 = sorted(set(coll.loc[coll.map_rule == "unmapped_passthrough",
                                  "source_db_raw"]))
        if um2:
            gap("normalisation", "unmapped_source_db_strings_in_collected_files",
                "%d source_db strings in data/*.csv are not in the explicit map and "
                "were carried through unchanged, so they stand as their own group: %s"
                % (len(um2), "; ".join(str(x) for x in um2)[:600]))
    print("    scanned %d (file, source_db) pairs across %d files"
          % (len(coll), coll.file.nunique() if not coll.empty else 0))

    contrib, sole_nodes, sole_claims, keep, nd = build_contribution(e, coll)
    write(contrib, "61_db_contribution.csv", LIMIT_CONTRIB)

    # 증거표가 어떤 DB 를 출처로 적었는데 그 DB 이름을 가진 수집 파일 행이 하나도
    # 없다면, 그 DB 는 조회된 적이 없고 이름만 출처로 적힌 것이다. 센다.
    orphan = contrib[(contrib.is_database == "yes") &
                     (contrib.in_evidence_table == "yes") &
                     (contrib.n_records_collected_files == 0)]
    for r in orphan.itertuples():
        gap("attribution:%s" % r.db, "named_in_evidence_table_but_no_collected_rows",
            "evidence_table.csv credits %d rows to this source_db, but no file in "
            "data/ carries that source_db, so this project never queried it as a "
            "database; check which resource actually retrieved those rows."
            % r.n_records_evidence_table)

    print("\n[2] join graph")
    jg = build_join_graph()
    if jg.empty:
        gap("join_graph", "no_pairs", "no identifier was held by two databases")
    write(jg, "61_join_graph.csv", LIMIT_JOIN)

    print("\n[3] leave-one-database-out on the cross-domain result")
    loo = leave_one_out()
    write(loo, "61_leave_one_out.csv", LIMIT_LOO)

    print("\n[4] single-source claims")
    ss = single_source(keep, nd, sole_nodes, sole_claims)
    write(ss, "61_single_source_claims.csv", LIMIT_SINGLE)

    print("\n[5] silence versus absence")
    sv, probes = silence_vs_absence()
    write(sv, "61_silence_vs_absence.csv", LIMIT_SILENCE)

    # 계산할 수 없었던 것
    gap("permutation_null", "not_recomputed_under_leave_one_out",
        "49_cross_domain_neuro.py's 2,000-draw permutation null was not re-run for "
        "each of the leave-one-out scenarios; an exact hypergeometric tail under the "
        "same null model is reported instead, for the baseline too so the two are "
        "comparable. Re-running 2,000 draws x 390 size-pairs x every scenario is the "
        "only way to reproduce the published p-values exactly.")
    gap("record_units", "not_comparable_across_databases",
        "n_records_collected_files counts rows as each file stores them, and the "
        "record unit differs by file (one report, one assay call, one gene-disease "
        "annotation). The column ranks volume, never evidential weight. _manifest.csv "
        "record_unit is the authority on what a row is in each file.")
    gap("databases_outside_the_evidence_table", "contribution_not_node_measurable",
        "Databases whose output never became a node_from/node_to row in "
        "evidence_table.csv (for example CMS Medicare Part D, NCBI GEO, SigCom LINCS, "
        "Expression Atlas, RxNav RxClass) have no sole-source node count here. Their "
        "contribution is recorded as records and files only; that is a limit of the "
        "evidence table's scope, not a measurement that they contributed nothing.")
    write(pd.DataFrame(GAPS), "61_db_contribution_gaps.csv")

    # 화면 요약
    print("\n" + "=" * 72)
    real = contrib[contrib.is_database == "yes"]
    print("top 15 databases by sole-source nodes")
    print(real[["db", "n_records_evidence_table", "n_distinct_nodes",
                "n_sole_source_nodes", "n_sole_source_claims", "arms_served"]]
          .head(15).to_string(index=False))
    print("\ndatabases contributing no sole-source node:")
    z = real[(real.n_distinct_nodes > 0) & (real.n_sole_source_nodes == 0)]
    print("  " + ("; ".join(z.db) if len(z) else "(none)"))
    if not loo.empty:
        print("\nleave-one-out verdicts")
        print(loo[["db_removed", "n_pairs_any_neuro", "top_pair",
                   "result_survives"]].to_string(index=False))
    if not sv.empty:
        print("\nsilence vs absence")
        print(sv[["fact_id", "n_dbs_queried_and_empty", "dbs_queried_and_empty",
                  "corrected_by", "would_one_zero_have_misled"]].to_string(index=False))


if __name__ == "__main__":
    main()
