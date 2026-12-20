# -*- coding: utf-8 -*-
"""
S4, 근거표. 수집한 모든 파일의 주장을 한 행 = 한 주장으로 모은다.

이 파일이 프로젝트의 허브다. 방법(M1,M3,M4,M5)과 연결 지도(F3)는 원본 CSV 가 아니라
이 표만 읽는다. 그래야 "서로 다른 DB 를 어떻게 연결했는가"(배점 2번)가 코드 한 곳에
드러난다.

설계 원칙
  1. **관측과 추론을 섞지 않는다.** observed_or_inferred 로 분리하고, 그림에서
     실선(관측) / 점선(추론)으로 대응시킨다.
  2. **출처마다 주장의 성격이 다르다.** 규제기관이 인정한 연관(A), 큐레이션된 기전(B),
     개별 측정,스크리닝(C) 을 evidence_grade 로 분리한다. 합치지 않는다.
     (등급을 섞으면 공유 노드 수가 20쌍에서 148쌍으로 7배 뛴다 - attempts_log #12)
  3. **제외한 것도 행으로 남긴다.** exclusion_reason 이 비어 있지 않은 행은
     "왜 쓰지 않았는가"의 기록이다. 조용히 빠진 데이터가 없어야 한다.
  4. **부등호를 잃지 않는다.** relation_op 에 >, <, ~ 를 보존한다.
  5. **분모 없는 비율을 만들지 않는다.** denominator 와 그 정의를 같이 들고 다닌다.

노드 ID 규약
  CHEM:<INN 대문자>  GENE:<HGNC 심볼>  PATH:<KEGG/Reactome id>
  AO:<MedDRA PT>     EVENT:<AOP id>    DIS:<질환명>

출력
  ../data/evidence_table.csv
  ../data/evidence_table_summary.csv   출처 x 관계 x 등급별 행 수
"""
import os
import sys
import time

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
RETRIEVED = time.strftime("%Y-%m-%d")

COLUMNS = [
    # issuing_body 는 source_db 와 다른 것이다. EFSA 가 낸 문서를 Europe PMC
    # 에서 찾았다면 질의한 DB 는 Europe PMC 이고 EFSA 는 발행 기관이다.
    "claim_id", "source_db", "issuing_body", "source_file", "source_row_index",
    "source_record_id",
    "source_url", "retrieved_date", "source_version",
    "node_from", "relation", "node_to", "direction",
    "pair_opioid", "pair_benzodiazepine",
    "pair_drug", "pair_insecticide", "arm",
    "species", "measure", "value", "unit", "relation_op",
    "ci_lo", "ci_hi", "denominator", "denominator_definition",
    "evidence_type", "evidence_grade", "observed_or_inferred",
    "extraction_method", "text_fidelity",
    "cell_status", "zero_cell_corrected",
    "limitation", "exclusion_reason",
]

rows = []
_n = [0]


def add(**kw):
    _n[0] += 1
    r = {c: kw.get(c) for c in COLUMNS}
    r["claim_id"] = "C%06d" % _n[0]
    r["retrieved_date"] = kw.get("retrieved_date") or RETRIEVED
    r["observed_or_inferred"] = kw.get("observed_or_inferred", "observed")
    rows.append(r)


def read(name):
    p = os.path.join(DATA, name)
    if not os.path.exists(p):
        return None
    return pd.read_csv(p, encoding="utf-8-sig", low_memory=False)


def main():
    man = read("_manifest.csv")
    excluded = set()
    if man is not None and "excluded_from_evidence" in man.columns:
        ex = man[man.excluded_from_evidence.fillna(False).astype(bool)]
        for _, r in ex.iterrows():
            excluded.add(r.file)
            add(source_db=r.source, source_file=r.file,
                relation="EXCLUDED_FROM_EVIDENCE",
                node_from="FILE:%s" % r.file,
                node_to="FILE:%s" % (r.superseded_by or ""),
                evidence_type="data_quality", evidence_grade="n/a",
                observed_or_inferred="observed", arm="n/a",
                exclusion_reason=r.exclusion_reason,
                limitation="Kept in the repository for the record; not used downstream.")
    print("근거표 입력에서 제외된 파일: %s" % (", ".join(sorted(excluded)) or "(없음)"))

    grid = read("01_incb_targets.csv").drop_duplicates("name_inn")
    opioids = set(grid.loc[grid.grid_role == "opioid", "name_inn"].str.upper())
    benzos = set(grid.loc[grid.grid_role == "benzodiazepine_or_zdrug",
                          "name_inn"].str.upper())

    # ---------------------------------------------------------- 층1 정체성
    for i, r in grid.iterrows():
        add(source_db="INCB Yellow/Green List via course workbook",
            source_file="01_incb_targets.csv", source_row_index=i,
            source_record_id=str(r.get("ids_code") or ""),
            node_from="CHEM:%s" % str(r.name_inn).upper(),
            relation="HAS_PUBCHEM_CID",
            node_to="CID:%s" % str(r.get("pubchem_cid") or ""),
            evidence_type="identity", evidence_grade="A",
            extraction_method="workbook", text_fidelity="verbatim",
            limitation="INCB international schedules are not identical to Korean law; "
                       "grid membership was chosen by the analyst, it is not an INCB grouping.")

    # ---------------------------------------------------- 층2 FDA PGx (A등급)
    pg = read("02_fda_pgx_associations.csv")
    if pg is not None:
        for i, r in pg.iterrows():
            d = str(r.drug).upper()
            in_grid = d in opioids or d in benzos
            add(source_db="FDA Table of Pharmacogenetic Associations",
                source_file="02_fda_pgx_associations.csv", source_row_index=i,
                source_record_id="section %s" % r.section,
                source_url=r.get("source_url"), source_version=r.get("source_version"),
                node_from="CHEM:%s" % d, relation="PGX_ASSOCIATED_WITH",
                node_to="GENE:%s" % str(r.gene).upper(),
                evidence_type="regulatory_pgx",
                evidence_grade={1: "A", 2: "B", 3: "B"}.get(int(r.section), "B"),
                extraction_method="manual_transcription",
                text_fidelity="paraphrase",
                limitation="description text is a paraphrase, not FDA wording; "
                           "cite the FDA page for exact text.",
                exclusion_reason="" if in_grid else "drug is not in the analysis grid")

    # ------------------------------------------- 층2 FDA DDI index (기질/억제제)
    dd = read("02_fda_ddi_index.csv")
    if dd is not None:
        role_col = next((c for c in ("role", "agent_role", "index_role")
                         if c in dd.columns), None)
        tgt_col = next((c for c in ("target", "enzyme_or_transporter", "enzyme")
                        if c in dd.columns), None)
        ag_col = next((c for c in ("agent", "index_agent", "drug") if c in dd.columns), None)
        for i, r in dd.iterrows():
            agent = str(r.get(ag_col, "")).upper().strip()
            if not agent:
                continue
            in_grid = agent in opioids or agent in benzos
            add(source_db="FDA Drug Development and Drug Interactions tables",
                source_file="02_fda_ddi_index.csv", source_row_index=i,
                source_record_id=str(r.get("table", "")),
                source_url=r.get("source_url"), source_version=r.get("source_version"),
                node_from="CHEM:%s" % agent,
                relation="FDA_INDEX_%s" % str(r.get(role_col, "AGENT")).upper(),
                node_to="GENE:%s" % str(r.get(tgt_col, "")).upper(),
                evidence_type="regulatory_ddi_index", evidence_grade="A",
                extraction_method="manual_transcription", text_fidelity="paraphrase",
                limitation="Index agents only. Absence does NOT mean a drug lacks that "
                           "CYP role; FDA lists probes for study design.",
                exclusion_reason="" if in_grid else "agent is not in the analysis grid")

    # ------------------------------------------------- 층2 라벨 CYP 역할 (B등급)
    lb = read("02_label_cyp_summary.csv")
    if lb is not None:
        for i, r in lb.iterrows():
            add(source_db="openFDA /drug/label.json (section free text)",
                source_file="02_label_cyp_summary.csv", source_row_index=i,
                source_record_id=str(r.get("rules")),
                node_from="CHEM:%s" % str(r.drug).upper(),
                relation="LABEL_%s_OF" % str(r.role).upper(),
                node_to="GENE:%s" % str(r.isoform).upper(),
                measure="n_sentences", value=r.n_sentences, unit="sentences",
                denominator=r.n_sections, denominator_definition="label sections matched",
                evidence_type="label_role", evidence_grade="B",
                extraction_method="regex_subject_anchored_v2", text_fidelity="verbatim",
                limitation="Inferred from label prose, not a structured field. Recall is "
                           "deliberately low: only 1 of 5 known facts was recovered "
                           "(see 02_label_cyp_selfcheck.csv).")

    # ------------------------------------------------------- 층3 FAERS AO 격자
    ao = read("03_faers_ao_grid.csv")
    if ao is not None:
        for i, r in ao.iterrows():
            o, b = str(r.opioid).upper(), str(r.benzodiazepine).upper()
            n = r.n_pair_with_reaction
            small = (pd.isna(n) or n < 3)
            add(source_db="openFDA /drug/event.json (FAERS)",
                source_file="03_faers_ao_grid.csv", source_row_index=i,
                node_from="CHEM:%s+CHEM:%s" % (o, b),
                relation="DISPROPORTIONATE_REPORTING_OF",
                node_to="AO:%s" % r.reaction_pt,
                pair_opioid=o, pair_benzodiazepine=b,
                species="human", measure="ROR", value=r.ror,
                ci_lo=r.ror_lo95, ci_hi=r.ror_hi95, relation_op="~",
                denominator=r.n_pair_reports,
                denominator_definition="reports naming both drugs",
                evidence_type="pharmacovigilance_signal",
                evidence_grade="B" if not small else "C",
                cell_status=("scored" if not small else "below_minimum_count"),
                zero_cell_corrected=r.get("zero_cell_corrected"),
                limitation="Disproportionality in REPORTING only. FAERS has no exposure "
                           "denominator, so this is neither incidence nor risk nor "
                           "causality. Reporter country is a confounder.",
                exclusion_reason="" if not small else
                                 "fewer than 3 reports with this term; the point estimate "
                                 "is dominated by the continuity correction")

    # ------------------------------------------------------- 층4 약물-유전자
    dg = read("04_drug_gene_nodes.csv")
    if dg is not None:
        for i, r in dg.iterrows():
            add(source_db=r.source_db, source_file="04_drug_gene_nodes.csv",
                source_row_index=i, source_record_id=r.get("source_record_id"),
                node_from="CHEM:%s" % str(r.drug).upper(),
                relation="TARGETS_OR_METABOLISED_BY",
                node_to="GENE:%s" % str(r.gene_symbol).upper(),
                evidence_type=r.evidence_type, evidence_grade=r.evidence_grade,
                limitation=r.get("note"))

    # ------------------------------------------------------- 층4 경로 / 네트워크
    kg = read("04_kegg_pathways.csv")
    if kg is not None and not kg.empty:
        # GeneID -> 심볼. 04b 가 KEGG 로 변환한 뒤의 노드표에서 되찾는다.
        # 첫 판은 gene_id 가 대부분 결측인 행까지 그대로 zip 해서 매핑이 비었고,
        # 그 결과 KEGG 경로가 한 행도 들어오지 않았다.
        sym = {}
        if dg is not None and "gene_id" in dg.columns:
            m = dg[dg.gene_id.notna() & dg.gene_symbol.notna()]
            sym = {str(int(float(g))): sy
                   for g, sy in zip(m.gene_id, m.gene_symbol)}
        for i, r in kg.iterrows():
            g = sym.get(str(r.gene_id))
            if not g:
                continue
            add(source_db="KEGG REST", source_file="04_kegg_pathways.csv",
                source_row_index=i, source_record_id=str(r.pathway_id),
                node_from="GENE:%s" % str(g).upper(), relation="MEMBER_OF_PATHWAY",
                node_to="PATH:%s" % r.pathway_id,
                evidence_type="pathway_annotation", evidence_grade="B",
                limitation="Pathway membership is an annotation; it is not evidence that "
                           "a drug perturbs that pathway.")

    st = read("04_string_edges.csv")
    if st is not None and not st.empty:
        for i, r in st.iterrows():
            add(source_db="STRING v12 API", source_file="04_string_edges.csv",
                source_row_index=i,
                node_from="GENE:%s" % str(r.preferredName_A).upper(),
                relation="FUNCTIONALLY_ASSOCIATED_WITH",
                node_to="GENE:%s" % str(r.preferredName_B).upper(),
                direction="undirected", measure="combined_score", value=r.get("score"),
                evidence_type="network_edge", evidence_grade="C",
                limitation="Confidence of functional association, not physical binding; "
                           "well-studied genes carry more edges (study bias).")

    cp = read("04_clinpgx_annotations.csv")
    if cp is not None and not cp.empty:
        for i, r in cp.iterrows():
            if not isinstance(r.gene_symbol, str):
                continue
            add(source_db="ClinPGx API v1", source_file="04_clinpgx_annotations.csv",
                source_row_index=i, source_record_id=str(r.get("annotation_id")),
                node_from="CHEM:%s" % str(r.drug).upper(),
                relation="PGX_ANNOTATED_WITH", node_to="GENE:%s" % r.gene_symbol.upper(),
                evidence_type=str(r.annotation_type), evidence_grade="B",
                limitation="ClinPGx level of evidence grades the literature, not a "
                           "regulatory determination.")

    ct = read("04_ctd_chem_gene.csv")
    if ct is not None and not ct.empty:
        gcol = next((c for c in ("GeneSymbol", "gene_symbol") if c in ct.columns), None)
        ccol = next((c for c in ("ChemicalName", "chemical_name") if c in ct.columns), None)
        if gcol and ccol:
            for i, r in ct.iterrows():
                add(source_db="CTD bulk", source_file="04_ctd_chem_gene.csv",
                    source_row_index=i,
                    node_from="CHEM:%s" % str(r[ccol]).upper(),
                    relation="CTD_INTERACTS_WITH", node_to="GENE:%s" % str(r[gcol]).upper(),
                    evidence_type="curated_interaction", evidence_grade="B",
                    limitation="CTD aggregates curated literature; an interaction is a "
                               "reported observation, not a quantified effect.")

    ap = read("04_aop_candidates.csv")
    if ap is not None and not ap.empty:
        for i, r in ap.iterrows():
            add(source_db="AOP-Wiki", source_file="04_aop_candidates.csv",
                source_row_index=i, source_record_id=str(r.aop_id),
                source_url=r.get("source_url"),
                node_from="EVENT:AOP%s" % r.aop_id,
                relation="KEYWORD_CANDIDATE_FOR", node_to="AO:RESPIRATORY DEPRESSION",
                evidence_type="aop_candidate", evidence_grade="C",
                observed_or_inferred="inferred",
                extraction_method="local keyword filter on aops.json",
                limitation="Keyword match on title only. This is a candidate to read, "
                           "not evidence that the AOP describes this adverse outcome.")

    # =================================================================
    # 층5. 살충제 팔 - 두 번째 노출원
    #
    # 여기부터가 이번 판에서 새로 들어온 쪽이다. 지금까지의 근거표는 약물 한
    # 팔만 담고 있었고, 그 팔에서 나온 CYP 역할은 19건 전부 substrate 였다
    # (02_label_cyp_summary.csv). 억제제가 한 건도 없는 표로는 대사 경쟁을
    # 말할 수 없다. 살충제 팔이 그 빈 칸을 채운다.
    # =================================================================
    ins_id = read("44_insecticide_identity.csv")
    insecticides = set()
    if ins_id is not None and not ins_id.empty:
        for i, r in ins_id.iterrows():
            name = str(r.ingredient).upper()
            insecticides.add(name)
            add(source_db="PubChem PUG-REST via classroom workbook",
                source_file="44_insecticide_identity.csv", source_row_index=i,
                source_url=r.get("source_url"), retrieved_date=r.get("retrieved_date"),
                node_from="CHEM:%s" % name, relation="HAS_PUBCHEM_CID",
                node_to="CID:%s" % str(r.get("pubchem_cid") or ""),
                arm="insecticide",
                evidence_type="identity", evidence_grade="A",
                extraction_method="workbook+pubchem", text_fidelity="verbatim",
                limitation=r.get("limitation"))

    # 제품 안의 동시 배합. 혼합 노출이 가정이 아니라 기록이라는 근거다.
    comb = read("44_insecticide_combinations.csv")
    if comb is not None and not comb.empty:
        for i, r in comb.iterrows():
            a, b = str(r.ingredient_a).upper(), str(r.ingredient_b).upper()
            add(source_db="Insecticide_Ingredient_Combinations_Classroom.xlsx",
                source_file="44_insecticide_combinations.csv", source_row_index=i,
                source_record_id=str(r.get("case_id")),
                retrieved_date=r.get("retrieved_date"),
                node_from="CHEM:%s" % a, relation="CO_FORMULATED_WITH",
                node_to="CHEM:%s" % b, direction="undirected",
                arm="insecticide",
                measure="ratio_a_over_b", value=r.get("ratio_a_over_b"),
                evidence_type="product_formulation", evidence_grade="A",
                limitation="A registered product pairs the two ingredients. It records "
                           "co-exposure within one product, not a dose a person received.")

    ins_g = read("45_insecticide_gene_nodes.csv")
    if ins_g is not None and not ins_g.empty:
        for i, r in ins_g.iterrows():
            add(source_db=r.source_db, source_file="45_insecticide_gene_nodes.csv",
                source_row_index=i, source_record_id=r.get("source_record_id"),
                retrieved_date=r.get("retrieved_date"),
                node_from="CHEM:%s" % str(r.drug).upper(),
                relation="TARGETS_OR_METABOLISED_BY",
                node_to="GENE:%s" % str(r.gene_symbol).upper(),
                arm="insecticide",
                evidence_type=r.evidence_type, evidence_grade=r.evidence_grade,
                limitation=r.get("key_limitation") or r.get("note"))

    ins_ch = read("45_insecticide_chembl.csv")
    if ins_ch is not None and not ins_ch.empty:
        mech = ins_ch[ins_ch.gene_symbol.notna()]
        for i, r in mech.iterrows():
            add(source_db="ChEMBL REST", source_file="45_insecticide_chembl.csv",
                source_row_index=i, source_record_id=str(r.get("chembl_id")),
                source_url=r.get("source_url"), retrieved_date=r.get("retrieved_date"),
                node_from="CHEM:%s" % str(r.substance).upper(),
                relation="CHEMBL_%s" % str(r.get("record_type") or "ACTIVITY").upper(),
                node_to="GENE:%s" % str(r.gene_symbol).upper(),
                species=r.get("organism"),
                measure=r.get("standard_type"), value=r.get("standard_value"),
                unit=r.get("standard_units"),
                evidence_type="mechanism_or_bioactivity",
                evidence_grade="B" if str(r.get("record_type")) == "mechanism" else "C",
                arm="insecticide",
                limitation=r.get("key_limitation"),
                exclusion_reason="" if str(r.get("organism", "")).startswith("Homo sapiens")
                                 else "target organism is not human; kept for the record "
                                      "but not used for the human convergence argument")

    ins_as = read("45_insecticide_assays.csv")
    if ins_as is not None and not ins_as.empty:
        act = ins_as[ins_as.target_geneid.notna()]
        for i, r in act.iterrows():
            outcome = str(r.get("activity_outcome") or "")
            add(source_db="PubChem BioAssay", source_file="45_insecticide_assays.csv",
                source_row_index=i, source_record_id="AID %s" % r.get("aid"),
                source_url=r.get("source_url"), retrieved_date=r.get("retrieved_date"),
                node_from="CHEM:%s" % str(r.substance).upper(),
                relation="BIOASSAY_%s_AGAINST" % (outcome.upper() or "TESTED"),
                node_to="GENEID:%s" % str(r.target_geneid),
                measure=r.get("activity_name"), value=r.get("activity_value"),
                evidence_type="screening_result", evidence_grade="C",
                arm="insecticide",
                limitation=r.get("key_limitation"),
                exclusion_reason="" if outcome.lower() == "active" else
                                 "assay outcome is %s; counted only in the denominator"
                                 % (outcome.lower() or "unstated"))

    # =================================================================
    # 층6. 신경 축 - 어떤 유전자를 "신경"이라 부를지의 정의
    #
    # 이 층이 없으면 교차 수렴은 "유전자를 많이 공유한다"는 말에 그친다.
    # 신경 축을 따로 수집해 두어야 공유가 신경 쪽으로 치우쳤는지(F21)를
    # 검정할 수 있다. 기준집합 자체도 출처가 있는 데이터다.
    # =================================================================
    nref = read("48_neuro_gene_reference.csv")
    if nref is not None and not nref.empty:
        for i, r in nref.iterrows():
            add(source_db=r.source_db, source_file="48_neuro_gene_reference.csv",
                source_row_index=i, source_record_id=str(r.get("source_record_id")),
                source_url=r.get("source_url"), retrieved_date=r.get("retrieved_date"),
                node_from="GENE:%s" % str(r.gene_symbol).upper(),
                relation="ANNOTATED_TO_NEURO_AXIS",
                node_to="AXIS:%s" % str(r.axis),
                evidence_type="reference_set_membership",
                evidence_grade=r.get("evidence_grade"),
                arm="neuro_reference",
                limitation=r.get("limitation"))

    nd = read("48_ctd_neuro_disease.csv")
    if nd is not None and not nd.empty:
        for i, r in nd.iterrows():
            direct = str(r.get("direct_evidence") or "").strip()
            add(source_db="CTD chemical-disease", source_file="48_ctd_neuro_disease.csv",
                source_row_index=i, source_record_id=str(r.get("disease_id")),
                source_url=r.get("source_url"), retrieved_date=r.get("retrieved_date"),
                node_from="CHEM:%s" % str(r.substance).upper(),
                relation="ASSOCIATED_WITH_DISEASE",
                node_to="DIS:%s" % str(r.disease_name),
                species="human" if "Homo sapiens" in str(r.get("organism_terms") or "")
                        else None,
                arm=str(r.get("arm") or ""),
                evidence_type="chemical_disease_association",
                evidence_grade="B" if direct else "C",
                observed_or_inferred="observed" if direct else "inferred",
                denominator=r.get("n_pubmed"),
                denominator_definition="PubMed records CTD cites for this pair",
                limitation=r.get("limitation"),
                exclusion_reason="" if direct else
                                 "CTD inferred association (gene-mediated), not a curated "
                                 "direct chemical-disease marker")

    npw = read("48_neuro_pathways.csv")
    if npw is not None and not npw.empty:
        keep = npw[npw.is_neuro_pathway.fillna(False).astype(bool)
                   | npw.is_drug_metabolism_pathway.fillna(False).astype(bool)]
        for i, r in keep.iterrows():
            add(source_db=r.get("pathway_db") or "pathway",
                source_file="48_neuro_pathways.csv", source_row_index=i,
                source_record_id=str(r.pathway_id), source_url=r.get("source_url"),
                retrieved_date=r.get("retrieved_date"),
                node_from="GENE:%s" % str(r.gene_symbol).upper(),
                relation="MEMBER_OF_PATHWAY", node_to="PATH:%s" % r.pathway_id,
                evidence_type="pathway_annotation", evidence_grade="B",
                arm="neuro_reference",
                limitation=r.get("limitation"))

    nev = read("48_aopwiki_neuro_events.csv")
    if nev is not None and not nev.empty:
        for i, r in nev.iterrows():
            add(source_db="AOP-Wiki", source_file="48_aopwiki_neuro_events.csv",
                source_row_index=i, source_record_id=str(r.key_event_id),
                source_url=r.get("source_url"), retrieved_date=r.get("retrieved_date"),
                node_from="EVENT:KE%s" % r.key_event_id,
                relation="MEMBER_OF_AOP", node_to="EVENT:AOP%s" % r.aop_id,
                evidence_type="aop_key_event", evidence_grade="B",
                arm="neuro_reference",
                limitation=r.get("limitation"),
                exclusion_reason="" if bool(r.get("is_nervous_system"))
                                 else "key event is not annotated to the nervous system")

    # =================================================================
    # 층7. 교차 수렴 - 두 팔이 만나는 자리
    #
    # 여기 행은 전부 inferred 다. 어떤 DB 도 "테마제팜과 퍼메트린이 함께
    # 작용한다"고 적어 두지 않았다. 각 팔의 관측을 붙여 analyst 가 제안한
    # 연결이므로 강의 규칙대로 점선 쪽이다.
    # =================================================================
    cd = read("49_crossdomain_shared_genes.csv")
    if cd is not None and not cd.empty:
        for i, r in cd.iterrows():
            d, s = str(r.drug).upper(), str(r.insecticide).upper()
            q = r.get("perm_q_neuro")
            sig = (pd.notna(q) and float(q) < 0.05)
            add(source_db="derived: 49_cross_domain_neuro.py",
                source_file="49_crossdomain_shared_genes.csv", source_row_index=i,
                retrieved_date=r.get("retrieved_date"),
                node_from="CHEM:%s+CHEM:%s" % (d, s),
                relation="CONVERGES_ON_NEURO_GENES",
                node_to="GENESET:%s" % str(r.get("shared_neuro_symbols") or "")[:120],
                pair_drug=d, pair_insecticide=s, arm="cross",
                measure="n_shared_neuro", value=r.n_shared_neuro,
                relation_op="~",
                denominator=r.n_genes_drug, denominator_definition="genes on the drug side",
                evidence_type="cross_domain_convergence", evidence_grade="C",
                observed_or_inferred="inferred",
                extraction_method="set intersection + %s-draw permutation null, BH FDR"
                                  % "2000",
                ci_lo=r.get("perm_null_mean_neuro"),
                limitation=r.get("limitation"),
                cell_status="fdr_significant" if sig else "not_significant",
                exclusion_reason="" if sig else
                                 "permutation FDR q=%s; the overlap is within what the gene "
                                 "pool alone produces" % (f"{float(q):.3f}" if pd.notna(q)
                                                          else "n/a"))

    cb = read("49_cyp_bridge.csv")
    if cb is not None and not cb.empty:
        for i, r in cb.iterrows():
            d, s = str(r.drug).upper(), str(r.insecticide).upper()
            human = bool(r.get("is_human_record"))
            add(source_db="derived: FDA label role x CTD chemical-gene",
                source_file="49_cyp_bridge.csv", source_row_index=i,
                retrieved_date=r.get("retrieved_date"),
                node_from="CHEM:%s+CHEM:%s" % (d, s),
                relation="METABOLIC_BRIDGE_%s" % str(r.configuration).upper(),
                node_to="GENE:%s" % str(r.insecticide_gene).upper(),
                pair_drug=d, pair_insecticide=s, arm="cross",
                species=r.get("organism"),
                evidence_type="metabolic_interaction_hypothesis", evidence_grade="C",
                observed_or_inferred="inferred",
                extraction_method="join on CYP isoform; drug role from label, insecticide "
                                  "direction from CTD",
                limitation=r.get("limitation"),
                exclusion_reason="" if human else
                                 "CTD record is not a human one; a rodent CYP3A paralogue "
                                 "is not CYP3A4")

    pc = read("49_pathway_convergence.csv")
    if pc is not None and not pc.empty:
        for i, r in pc.iterrows():
            add(source_db="derived: KEGG membership x both arms",
                source_file="49_pathway_convergence.csv", source_row_index=i,
                source_record_id=str(r.pathway_id), retrieved_date=r.get("retrieved_date"),
                node_from="PATH:%s" % r.pathway_id,
                relation="REACHED_BY_BOTH_ARMS", node_to="ARMS:drug+insecticide",
                arm="cross",
                measure="n_genes_both_arms", value=r.n_genes_both_arms,
                denominator=r.n_genes_in_pathway_total,
                denominator_definition="genes KEGG assigns to this pathway",
                evidence_type="pathway_convergence", evidence_grade="C",
                observed_or_inferred="inferred",
                limitation=r.get("limitation"))

    al = read("51_aop_substance_links.csv")
    if al is not None and not al.empty:
        for i, r in al.iterrows():
            obs = str(r.get("link_type")) == "observed"
            add(source_db="AOP-Wiki", source_file="51_aop_substance_links.csv",
                source_row_index=i, source_record_id=str(r.aop_id),
                source_url=r.get("source_url"), retrieved_date=r.get("retrieved_date"),
                node_from="CHEM:%s" % str(r.substance).upper(),
                relation="PLACED_ON_AOP", node_to="EVENT:AOP%s" % r.aop_id,
                arm=str(r.get("arm") or ""),
                evidence_type="aop_substance_placement",
                evidence_grade="B" if obs else "C",
                observed_or_inferred="observed" if obs else "inferred",
                extraction_method=str(r.get("via") or ""),
                limitation=r.get("limitation"),
                # AOP-Wiki 의 stressor 이름이 우리 두 팔 어디에도 없는 경우가 있다
                # (phenobarbital). 바르비투르산계는 CNS 억제제지만 이번 격자에
                # 넣지 않았으므로, 지우지 말고 왜 안 쓰는지만 적어 둔다.
                exclusion_reason="" if str(r.get("arm")) in ("drug", "insecticide")
                                 else "AOP-Wiki stressor is outside both arms of this "
                                      "analysis grid")

    sn = read("51_shared_node_pairs.csv")
    if sn is not None and not sn.empty:
        for i, r in sn.iterrows():
            # 51 이 쓰는 값은 "cross_domain" 이다. "cross" 로 비교하면 교차
            # 76쌍이 전부 "같은 팔"로 제외되는데, 오류는 나지 않는다.
            cross = str(r.get("pair_type")) == "cross_domain"
            add(source_db="derived: 51_aop_network.py",
                source_file="51_shared_node_pairs.csv", source_row_index=i,
                retrieved_date=r.get("retrieved_date"),
                node_from="CHEM:%s+CHEM:%s" % (str(r.substance_a).upper(),
                                               str(r.substance_b).upper()),
                relation="SHARES_AOP_KEY_EVENTS",
                node_to="EVENTSET:%s" % str(r.get("shared_key_event_ids") or "")[:80],
                pair_drug=str(r.substance_a).upper() if str(r.arm_a) == "drug" else
                          (str(r.substance_b).upper() if str(r.arm_b) == "drug" else None),
                pair_insecticide=str(r.substance_a).upper()
                                 if str(r.arm_a) == "insecticide" else
                                 (str(r.substance_b).upper()
                                  if str(r.arm_b) == "insecticide" else None),
                arm="cross" if cross else str(r.arm_a),
                direction="undirected",
                measure="n_shared_key_events", value=r.n_shared_key_events,
                evidence_type="aop_network_adjacency", evidence_grade="C",
                observed_or_inferred="inferred",
                extraction_method="undirected edge between AOPs that share a key event "
                                  "(lecture w14-1 rule)",
                limitation=r.get("limitation"),
                exclusion_reason="" if cross else
                                 "both substances are in the same arm; this pair does not "
                                 "test the cross-domain question")

    # =================================================================
    # 층8. 문헌과 기관 문서
    #
    # 과제 규칙상 출처가 불분명하거나 블로그 성격인 자료는 품질을 떨어뜨린다.
    # 그래서 PMID / DOI 가 붙은 것만 행으로 들어온다. 주제 적합성은 47b 가
    # 따로 매겼고, 벗어난 것은 지우지 않고 exclusion_reason 으로 남긴다.
    # =================================================================
    lit = read("47b_literature_screened.csv")
    if lit is not None and not lit.empty:
        for i, r in lit.iterrows():
            on = bool(r.get("topic_match"))
            pid = str(r.get("pmid") or "").strip()
            add(source_db=r.get("source_db") or "Europe PMC / PubMed",
                source_file="47b_literature_screened.csv", source_row_index=i,
                source_record_id="PMID:%s" % pid if pid and pid != "nan"
                                 else str(r.get("doi") or ""),
                source_url=r.get("source_url"), retrieved_date=r.get("retrieved_date"),
                node_from="AXIS:%s" % str(r.evidence_axis),
                relation="LITERATURE_FOR_AXIS",
                node_to="PAPER:%s" % (pid if pid and pid != "nan"
                                      else str(r.get("doi") or "")),
                arm="literature",
                measure="cited_by_count", value=r.get("cited_by_count"),
                evidence_type="literature_record", evidence_grade="C",
                extraction_method=str(r.get("screen_rule") or ""),
                limitation=r.get("limitation"),
                exclusion_reason="" if on else
                                 "the query matched the search engine but not the topic "
                                 "(see 47b_literature_screened.csv)")

    # =================================================================
    # 층9. 측정된 상호작용, 체외 역가, 수의 결과
    #
    # 여기 들어오는 것들은 앞의 층과 **근거의 종류가 다르다.** 앞은 "어느 DB
    # 가 이 관계를 적어 두었다" 이고, 여기는 "누군가 재서 숫자를 냈다" 이다.
    # 그래서 relation 을 따로 두고, 잰 사람이 우리가 아니라는 사실을
    # limitation 에 반드시 남긴다.
    # =================================================================
    ms = read("53_measured_synergy.csv")
    # 53b 가 방향을 손으로 대조한 결과다. 설계 문장을 결과로 읽은 행이 있어
    # (PMID 2826762 등) 방향 자체를 믿을 수 없다. 감사 판정을 게이트로 쓴다.
    iaud = read("53b_interpretation_audit.csv")
    ia_verdict, ia_reason, ia_sentence = {}, {}, {}
    if iaud is not None and not iaud.empty:
        for _, a in iaud.iterrows():
            k = (str(a.get("pmid")), str(a.get("substance_a")),
                 str(a.get("substance_b")))
            ia_verdict[k] = str(a.get("audit_verdict"))
            ia_reason[k] = str(a.get("audit_reason_ko"))
            ia_sentence[k] = str(a.get("result_sentence_from_abstract"))
    if ms is not None and not ms.empty:
        for i, r in ms.iterrows():
            pid = str(r.get("pmid") or "").strip()
            if pid.endswith(".0"):
                pid = pid[:-2]
            has_val = str(r.get("metric_value") or "").strip() not in ("", "nan")
            four = str(r.get("has_all_four_arms"))
            # 네 팔이 확인되지 않았거나 수치가 없으면 상호작용의 근거로 쓸 수
            # 없다. 지우지 않고 사유를 적어 남긴다.
            why = ""
            # 상대 물질이 없으면 그것은 상호작용의 측정이 아니다. 한 물질에
            # 붙은 상승비는 **그 논문 안의 다른 무언가**와의 비이고, 그 무언가를
            # 우리가 짚지 못했다는 뜻이다.
            sb_raw = str(r.get("substance_b") or "").strip()
            akey = (pid, str(r.get("substance_a")), sb_raw)
            avd = ia_verdict.get(akey, "")
            if avd in ("refuted", "unsupported"):
                why = ("the hand audit in 53b_interpretation_audit.csv found "
                       "this row's recorded direction is not what the source "
                       "says: " + ia_reason.get(akey, "") +
                       " | the source's own result sentence reads: \"" +
                       ia_sentence.get(akey, "") + "\"")
            elif avd == "qualified":
                why = ("usable only with the qualifier the hand audit recorded: "
                       + ia_reason.get(akey, ""))
            elif sb_raw in ("", "nan", "None"):
                why = ("no partner substance was resolved, so this value is not a "
                       "measured interaction between two named substances")
            elif not has_val:
                why = ("no numeric interaction value was extractable from the "
                       "retrieved text; the direction alone is recorded")
            elif four != "True":
                why = ("the four arms (A alone, B alone, A+B, null model) are not "
                       "confirmed in the retrieved text, so the value cannot be "
                       "read as a measured interaction")
            add(source_db=r.get("source_db") or "Europe PMC / PubMed",
                source_file="53_measured_synergy.csv", source_row_index=i,
                source_record_id="PMID:%s" % pid if pid and pid != "nan"
                                 else str(r.get("doi") or ""),
                source_url=r.get("source_url"),
                retrieved_date=r.get("retrieved_date"),
                node_from="SUBSTANCE:%s" % str(r.get("substance_a")),
                relation="MEASURED_INTERACTION_WITH",
                node_to="SUBSTANCE:%s" % str(r.get("substance_b")),
                arm="literature",
                measure=str(r.get("metric_name") or r.get("interaction_model")),
                value=r.get("metric_value"),
                evidence_type="measured_interaction_by_others",
                evidence_grade="B" if four == "True" and has_val else "C",
                extraction_method=str(r.get("value_source") or ""),
                limitation=("MEASURED BY OTHERS, NOT BY THIS PROJECT. " +
                            str(r.get("limitation") or "")),
                exclusion_reason=why)

    # ---- S6. PBO·피레트로이드가 의약품 동태를 바꾼 포유류 측정 (68 + 68b)
    # 인용 가부는 68b 의 손 판정이 정한다. 68 의 정규식 판정은 참고일 뿐이다.
    pk = read("68_pbo_drug_pk_interaction.csv")
    pkaud = read("68b_pk_direction_audit.csv")
    av, areason, ause = {}, {}, {}
    if pkaud is not None and not pkaud.empty:
        for _, a in pkaud.iterrows():
            k = (str(a.get("pmid") or "").strip(),
                 str(a.get("sentence_prefix") or "")[:40])
            av[k] = str(a.get("audit_verdict") or "")
            areason[k] = str(a.get("audit_reason") or "")
            ause[k] = str(a.get("usable_as") or "")
    if pk is not None and not pk.empty:
        for i, r in pk.iterrows():
            pid = str(r.get("pmid") or "").strip()
            if pid.endswith(".0"):
                pid = pid[:-2]
            sent = str(r.get("pk_sentence") or "")
            key = (pid, sent[:40])
            verdict = av.get(key, "NOT_AUDITED")
            why = ""
            if verdict == "NOT_AUDITED":
                why = ("this sentence is not in the hand audit "
                       "68b_pk_direction_audit.csv, so no one has checked "
                       "whether its direction comes from a result sentence; "
                       "it must not be cited until a verdict is recorded")
            elif verdict in ("unsupported", "refuted"):
                why = ("the hand audit in 68b_pk_direction_audit.csv rejected "
                       "this sentence as a source of direction: "
                       + areason.get(key, ""))
            elif verdict == "qualified":
                why = ("the hand audit in 68b_pk_direction_audit.csv allows "
                       "this sentence only as context, not as a measured "
                       "direction: " + areason.get(key, ""))
            grid = str(r.get("is_grid_drug") or "").lower() == "true"
            partner = (str(r.get("partner_in_project_grid") or "") if grid
                       else str(r.get("partner_candidates_in_sentence") or ""))
            add(source_db=r.get("source_db") or "Europe PMC REST",
                source_file="68_pbo_drug_pk_interaction.csv",
                source_row_index=i,
                source_record_id="PMID:%s" % pid if pid and pid != "nan"
                                 else str(r.get("doi") or ""),
                source_url=r.get("source_url"),
                retrieved_date=r.get("retrieved_date"),
                node_from="SUBSTANCE:%s" % str(
                    r.get("perpetrator_searched") or "piperonyl butoxide"),
                relation="ALTERS_PHARMACOKINETICS_OF",
                node_to="SUBSTANCE:%s" % (partner or "unnamed"),
                arm="literature",
                measure="pharmacokinetic parameter named in the sentence",
                value="",
                evidence_type="measured_pharmacokinetic_interaction_by_others",
                # 손 판정이 ok 인 행만 B. 나머지는 C 이고 제외 사유가 붙는다.
                evidence_grade="B" if verdict == "ok" else "C",
                extraction_method="abstract sentence, hand-audited (68b): "
                                  "%s. %s" % (verdict, ause.get(key, "")),
                limitation=("MEASURED BY OTHERS, NOT BY THIS PROJECT. " +
                            str(r.get("limitation") or "")),
                exclusion_reason=why)

    mea = read("58_mea_concentration_addition.csv")
    if mea is not None and not mea.empty:
        for i, r in mea.iterrows():
            add(source_db=r.get("source_db"),
                source_file="58_mea_concentration_addition.csv",
                source_row_index=i,
                source_record_id="%s|%s|%s" % (r.drug, r.insecticide, r.assay),
                source_url=r.get("source_url"),
                retrieved_date=r.get("retrieved_date"),
                node_from="SUBSTANCE:%s" % str(r.drug),
                relation="PREDICTED_ADDITIVE_THRESHOLD_WITH",
                node_to="SUBSTANCE:%s" % str(r.insecticide),
                arm="cross",
                measure="predicted mixture threshold (uM), concentration addition",
                value=r.get("predicted_mixture_threshold_total_uM"),
                evidence_type="prediction_from_two_measurements",
                evidence_grade="C",
                extraction_method="concentration addition over ICE ACC values",
                limitation=("A PREDICTION, NOT A MEASUREMENT: no experiment mixed "
                            "these two substances. " + str(r.get("limitation") or "")),
                exclusion_reason="")

    vt = read("57_vet_adverse_events.csv")
    if vt is not None and not vt.empty:
        vt = vt.drop_duplicates("report_id")
        for i, r in vt.iterrows():
            subs = str(r.get("project_substances") or "")
            add(source_db=r.get("source_db") or "openFDA /animalandveterinary/event",
                source_file="57_vet_adverse_events.csv", source_row_index=i,
                source_record_id=str(r.get("report_id")),
                source_url=r.get("source_url"),
                retrieved_date=r.get("retrieved_date"),
                node_from="SUBSTANCE_SET:%s" % subs,
                relation="VETERINARY_ADVERSE_EVENT",
                node_to="OUTCOME:%s" % str(r.get("outcome_medical_status")),
                arm=("cross" if str(r.get("cross_arm_report")) == "True"
                     else "insecticide"),
                measure="species", value=r.get("species"),
                evidence_type="spontaneous_report", evidence_grade="C",
                extraction_method="element-wise ingredient match in patient.drug",
                limitation=("Spontaneous veterinary report with NO exposure "
                            "denominator; the species is not human. " +
                            str(r.get("limitation") or "")),
                exclusion_reason=(
                    "cross-arm veterinary reports are confounded by indication: "
                    "CNS depressants are the standard treatment for "
                    "pyrethroid-induced seizures"
                    if str(r.get("cross_arm_report")) == "True" else ""))

    bd = read("50_bindingdb_affinity.csv")
    if bd is not None and not bd.empty:
        for i, r in bd.iterrows():
            add(source_db=r.get("source_db"), source_file="50_bindingdb_affinity.csv",
                source_row_index=i,
                source_record_id=str(r.get("assay_or_article_id") or ""),
                source_url=r.get("source_url"),
                retrieved_date=r.get("retrieved_date"),
                node_from="SUBSTANCE:%s" % str(r.get("substance")),
                relation="BINDS_OR_INHIBITS",
                node_to=str(r.get("target_gene_symbol")),
                arm=str(r.get("arm") or "drug"),
                measure=str(r.get("measure")), value=r.get("value"),
                evidence_type="binding_measurement", evidence_grade="B",
                extraction_method=str(r.get("identity_match_level") or ""),
                limitation=r.get("limitation"), exclusion_reason="")

    # 층60. 측정된 사람 CYP 매개 약물동태 상호작용 크기
    #
    # 이 층의 가해 물질은 살충제가 아니라 임상 약물과 식품(리토나비르,
    # 보리코나졸, 자몽주스)이다. 그러니 이 숫자들은 교차 상호작용의 근거가
    # 아니라, **격자 약물 하나하나가 CYP 저해에 얼마나 열려 있는가**의 근거다.
    # 상승작용 주장에 쓰지 않는다.
    #
    # 60 번은 자기 48 개 AUC 행 중 몇 개가 잘못 귀속되었다는 사실을 집계로만
    # 적어 두었고 어느 행인지는 행에 붙이지 않았다. 그래서 60b 에서 한 행씩
    # 검수해 판정을 붙였고, 여기서는 그 판정을 문지기로 쓴다. 틀린 행도 지우지
    # 않고 사유를 적어 남긴다.
    cy = read("60_cyp_interaction_magnitude.csv")
    aud = read("60b_auc_row_audit.csv")
    if cy is not None and not cy.empty:
        verdict_of, reason_of = {}, {}
        if aud is not None and not aud.empty:
            for _, a in aud.iterrows():
                k = (str(a.get("victim_drug")), str(a.get("perpetrator")),
                     str(a.get("value_raw")))
                verdict_of[k] = str(a.get("audit_verdict") or "")
                reason_of[k] = str(a.get("audit_reason") or "")
        for i, r in cy.iterrows():
            # 검수는 AUC 비 행만 덮는다. value_raw 가 같은 청소율 행이 AUC 행의
            # 판정을 물려받지 않도록 endpoint 로 먼저 거른다.
            k = (str(r.get("victim_drug")), str(r.get("perpetrator")),
                 str(r.get("value_raw")))
            vd = verdict_of.get(k, "") if str(r.get("endpoint")) == "AUC" else ""
            why = ""
            if vd == "wrong":
                why = ("the hand audit in 60b_auc_row_audit.csv found this number "
                       "is not this drug's AUC ratio: " + reason_of.get(k, ""))
            elif vd == "qualified":
                why = ("usable only with the qualifier recorded in "
                       "60b_auc_row_audit.csv: " + reason_of.get(k, ""))
            elif str(r.get("perpetrator") or "").strip() == "":
                why = ("no perpetrator was resolved, so this is not a measured "
                       "interaction between two named agents")
            elif vd == "":
                # 60b 의 손 검수는 AUC 비 행만 덮는다. 청소율, 반감기, Cmax 행은
                # 아직 한 행씩 확인하지 않았으므로 확인된 것처럼 두지 않는다.
                why = ("not covered by the hand audit in 60b_auc_row_audit.csv, "
                       "which checked only the AUC-ratio rows; this %s row's "
                       "attribution rests on pattern matching alone"
                       % str(r.get("endpoint")))
            add(source_db=r.get("source_db"),
                source_file="60_cyp_interaction_magnitude.csv",
                source_row_index=i,
                source_record_id=str(r.get("source_id") or ""),
                source_url=r.get("source_url"),
                retrieved_date=r.get("retrieved_date"),
                node_from="SUBSTANCE:%s" % str(r.get("victim_drug")),
                relation="MEASURED_PK_INTERACTION_WITH",
                node_to="SUBSTANCE:%s" % str(r.get("perpetrator")),
                arm="drug",
                measure="%s ratio" % str(r.get("endpoint")),
                value=r.get("ratio"),
                evidence_type="measured_interaction_by_others",
                evidence_grade="B" if vd == "ok" else "C",
                extraction_method=str(r.get("ratio_basis") or ""),
                limitation=("MEASURED BY OTHERS, NOT BY THIS PROJECT, and the "
                            "perpetrator is a clinical drug or food, NOT an "
                            "insecticide. " + str(r.get("limitation") or "")),
                exclusion_reason=why)

    cp = read("60_cyp_inhibitor_potency.csv")
    if cp is not None and not cp.empty:
        for i, r in cp.iterrows():
            # 검열된 값(< 또는 >)은 크기 비교에 쓸 수 없다.
            rel = str(r.get("relation") or "=").strip()
            why = ("the value is censored (%s), so it places a bound and not a "
                   "potency" % rel) if rel in ("<", ">") else ""
            add(source_db=r.get("source_db"),
                source_file="60_cyp_inhibitor_potency.csv", source_row_index=i,
                source_record_id=str(r.get("assay_chembl_id")
                                     or r.get("document_chembl_id") or ""),
                source_url=r.get("source_url"),
                retrieved_date=r.get("retrieved_date"),
                node_from="SUBSTANCE:%s" % str(r.get("inhibitor")),
                relation="INHIBITS_ENZYME_IN_VITRO",
                node_to=str(r.get("cyp")),
                arm=("insecticide"
                     if str(r.get("inhibitor_role")) == "insecticide_product_synergist"
                     else "drug"),
                measure=str(r.get("measure")), value=r.get("value_nM"),
                evidence_type="in_vitro_enzyme_inhibition", evidence_grade="B",
                extraction_method=str(r.get("assay_description") or "")[:200],
                limitation=r.get("limitation"), exclusion_reason=why)

    fb = read("60_fda_inhibitor_classification.csv")
    if fb is not None and not fb.empty:
        for i, r in fb.iterrows():
            add(source_db=str(r.get("source_db") or "FDA"),
                source_file="60_fda_inhibitor_classification.csv",
                source_row_index=i,
                source_record_id="%s|%s" % (r.get("perpetrator"), r.get("cyp")),
                source_url=r.get("source_url"),
                retrieved_date=r.get("retrieved_date"),
                issuing_body="US FDA",
                node_from="SUBSTANCE:%s" % str(r.get("perpetrator")),
                relation="FDA_CYP_PERPETRATOR_BAND",
                node_to=str(r.get("cyp")),
                arm="drug",
                measure=str(r.get("perpetrator_direction")),
                value=str(r.get("fda_band")),
                evidence_type="regulatory_classification", evidence_grade="A",
                extraction_method=str(r.get("retrieval_note") or "")[:200],
                limitation=r.get("limitation"), exclusion_reason="")

    au = read("47_authority_documents.csv")
    if au is not None and not au.empty:
        for i, r in au.iterrows():
            # source_db 에 issuing_body 를 넣고 있었다. 그래서 근거표가 EFSA 와
            # WHO 를 **질의한 데이터베이스**로 적었는데, 우리는 EFSA 에도 WHO 에도
            # 질의한 적이 없다. 이 문서들은 Europe PMC 와 PubMed 에서 찾았고
            # EFSA/WHO 는 **발행 기관**이다. 과제 규칙이 출처 귀속을 품질 문제로
            # 다루는데, 이것은 정확히 그 문제다. 둘을 분리해 적는다.
            add(source_db=str(r.get("source_db") or "Europe PMC / PubMed"),
                source_file="47_authority_documents.csv",
                source_row_index=i,
                source_record_id=str(r.get("pmid") or r.get("doi") or ""),
                source_url=r.get("resolvable_url") or r.get("source_url"),
                retrieved_date=r.get("retrieved_date"),
                node_from="AXIS:%s" % str(r.evidence_axis),
                relation="AUTHORITY_DOCUMENT_FOR_AXIS",
                issuing_body=str(r.get("issuing_body") or ""),
                node_to="DOC:%s" % str(r.document_title)[:120],
                arm="literature",
                evidence_type="authority_publication", evidence_grade="A",
                limitation=r.get("limitation"))

    # ------------------------------------------------------------------ 저장
    df = pd.DataFrame(rows, columns=COLUMNS)
    # 층1~4 는 전부 약물 팔이다. 층별로 arm 을 다시 적는 대신 한 번에 채운다.
    df["arm"] = df["arm"].fillna("drug").replace("", "drug")

    # retrieved_date 를 원본 파일이 적어 둔 값으로 되돌린다.
    # add() 는 호출부가 넘기지 않으면 이 스크립트의 실행 날짜를 찍는데,
    # 그 날짜는 "근거표를 만든 날"이지 "데이터가 openFDA 나 KEGG 에서 온 날"이
    # 아니다. 수집 스크립트는 자기 CSV 에 진짜 수집일을 적어 두었으므로
    # (source_file, source_row_index) 로 그 값을 가져온다. 호출부마다
    # retrieved_date 를 넘기게 고치는 것보다 한 군데서 끝나고, 새 출처가
    # 늘어도 자동으로 따라온다.
    fixed = 0
    for fname in sorted(df.source_file.dropna().unique()):
        fp = os.path.join(DATA, str(fname))
        if not os.path.exists(fp) or not str(fname).endswith(".csv"):
            continue
        try:
            src = pd.read_csv(fp, encoding="utf-8-sig", low_memory=False)
        except Exception:
            continue
        m = df.source_file.eq(fname) & df.source_row_index.notna()
        if "retrieved_date" not in src.columns:
            # 수집 스크립트가 날짜 열을 안 쓴 파일이 있다 (01_incb_targets.csv).
            # 그래도 "근거표를 만든 날"보다는 "그 파일이 디스크에 쓰인 날"이
            # 수집 시각에 가깝다. source_row_index 가 있는 행, 즉 실제로 그
            # 파일에서 온 행에만 적용한다. 근거표가 스스로 만든 이력 행
            # (EXCLUDED_FROM_EVIDENCE) 은 오늘이 맞으므로 건드리지 않는다.
            if m.any():
                mt = time.strftime("%Y-%m-%d",
                                   time.localtime(os.path.getmtime(fp)))
                fixed += int((df.loc[m, "retrieved_date"] != mt).sum())
                df.loc[m, "retrieved_date"] = mt
            continue
        if not m.any():
            continue
        idx = df.loc[m, "source_row_index"].astype(int)
        ok = idx[idx.isin(src.index)]
        if not len(ok):
            continue
        vals = src.loc[ok.values, "retrieved_date"].values
        tgt = df.index[m][idx.isin(src.index).values]
        before = df.loc[tgt, "retrieved_date"].values
        df.loc[tgt, "retrieved_date"] = vals
        fixed += int((before != vals).sum())
    if fixed:
        print("retrieved_date: %s행을 원본 수집일로 되돌렸다" % f"{fixed:,}")

    df.to_csv(os.path.join(DATA, "evidence_table.csv"), index=False, encoding="utf-8-sig")

    summ = (df.groupby(["source_db", "relation", "evidence_grade",
                        "observed_or_inferred"], dropna=False)
            .size().rename("n_claims").reset_index()
            .sort_values("n_claims", ascending=False))
    summ.to_csv(os.path.join(DATA, "evidence_table_summary.csv"),
                index=False, encoding="utf-8-sig")

    used = df[df.exclusion_reason.isna() | (df.exclusion_reason == "")]
    print("\n근거표 %d행 | 쓰는 행 %d | 제외 사유가 적힌 행 %d"
          % (len(df), len(used), len(df) - len(used)))
    print("출처 %d개 | 관계 유형 %d개 | 노드 %d개"
          % (df.source_db.nunique(), df.relation.nunique(),
             len(set(df.node_from.dropna()) | set(df.node_to.dropna()))))
    print("\n팔별:")
    print(df.arm.value_counts(dropna=False).to_string())
    print("\n등급별:")
    print(df.evidence_grade.value_counts(dropna=False).to_string())
    print("\n출처별 상위:")
    print(df.source_db.value_counts().head(12).to_string())
    print("\n관계 유형별:")
    print(df.relation.value_counts().head(12).to_string())


if __name__ == "__main__":
    main()
