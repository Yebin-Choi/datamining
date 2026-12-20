# -*- coding: utf-8 -*-
"""
Writes ../data/_manifest.csv: one row per collected data file.

Columns are the provenance facts a grader needs to re-run the collection:
layer, file, rows, columns, size, the script that produced it, the source database,
the record unit, and the single most important limitation of that file.

Run this after any collection script. It reads the files on disk, so the row counts
are measured, never asserted.
"""
import glob
import os
import time

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")

# file -> (layer, producing script, source, record unit, key limitation)
SPEC = {
    "01_incb_fulllist.csv": (
        1, "01_build_identity.py", "INCB Yellow List 65th / Green List 36th via course workbook",
        "one scheduled substance entry in an INCB list",
        "INCB international schedules are not identical to current Korean law."),
    "01_incb_targets.csv": (
        1, "01_build_identity.py", "same workbook, filtered to the analysis grid",
        "one substance (27 unique INN; no substance holds two grid roles)",
        "Grid membership was chosen by the analyst; it is not an INCB grouping."),
    "01_incb_missing.csv": (
        1, "01_build_identity.py", "same workbook",
        "one requested name with no workbook entry",
        "Absence means absence from the INCB lists, not absence of the drug."),
    "02_fda_pgx_associations.csv": (
        2, "02a_fda_pgx_table.py", "FDA Table of Pharmacogenetic Associations (2026-09-10)",
        "one drug x gene x affected-subgroup association",
        "description_paraphrase is a PARAPHRASE, not FDA verbatim text."),
    "02_fda_ddi_index.csv": (
        2, "02b_fda_ddi_index.py",
        "FDA Drug Development and Drug Interactions table (2023-06-05)",
        "one table x enzyme/transporter x role x index agent",
        "Index agents only; absence does not mean a drug lacks that CYP role."),
    "02_fda_label_sections.csv": (
        2, "02c_openfda_labels.py", "openFDA /drug/label.json",
        "one SPL section of one SPL document",
        "One labeler's label, chosen as the most recent; wording differs between labelers."),
    "02_fda_label_tables.csv": (
        2, "02c_openfda_labels.py", "openFDA /drug/label.json",
        "one structured *_table section of one SPL document",
        "Raw SPL table markup; cells are not parsed into columns yet."),
    "02_fda_label_manifest.csv": (
        2, "02c_openfda_labels.py", "openFDA /drug/label.json",
        "one grid substance x label query",
        "spl_record_count counts documents, not products or manufacturers."),
    "03_faers_global.csv": (
        3, "03a_faers_counts.py", "openFDA /drug/event.json (FAERS)",
        "the whole database, one row",
        "No exposure denominator exists in FAERS."),
    "03_faers_single_counts.csv": (
        3, "03a_faers_counts.py", "openFDA /drug/event.json (FAERS)",
        "one substance, counted over reports",
        "Reports, not patients and not cases of harm."),
    "03_faers_pair_counts.csv": (
        3, "03a_faers_counts.py", "openFDA /drug/event.json (FAERS)",
        "one opioid x benzodiazepine cell",
        "ROR is disproportionality in reporting; it is not risk and not incidence."),
    "03_faers_ao_global.csv": (
        3, "03a2_faers_reactions.py", "openFDA /drug/event.json (FAERS)",
        "one MedDRA PT, counted over the whole database",
        "This is the exact ROR denominator margin; it is a report count, not a patient count."),
    "03_faers_ao_grid.csv": (
        3, "03a3_faers_ao_grid.py", "openFDA /drug/event.json (FAERS)",
        "one opioid x benzodiazepine x MedDRA PT",
        "Contrast terms (COMA/DEATH/SEIZURE/COMPLETED SUICIDE) must be read alongside the "
        "respiratory cluster; a cell high on every term is co-reporting, not this AO."),
    "03_faers_ao_grid_coverage.csv": (
        3, "03a3_faers_ao_grid.py", "openFDA /drug/event.json (FAERS)",
        "one grid cell x collection status",
        "complete=False means the cell's terms were not all fetched, not that counts are zero."),
    "03_faers_reports.parquet": (
        3, "03b_faers_reports.py", "openFDA /drug/event.json (FAERS)",
        "one individual adverse-event report",
        "Census by receivedate-year partition (each year under the skip=25000 cap); "
        "patientweight is missing in ~66% of reports, so allometry only justifies "
        "stratification, it cannot be fitted."),
    "03_faers_reports_meta.csv": (
        3, "03b_faers_reports.py", "openFDA /drug/event.json (FAERS)",
        "one collection run",
        "Records the run's truncation and missingness; read it before using the parquet."),
    "02_label_cyp_roles.csv": (
        2, "12_extract_label_cyp.py", "openFDA /drug/label.json section free text",
        "one candidate CYP role sentence, accepted or rejected",
        "Subject-anchored regex v2. Precision was chosen over recall: only 1 of 5 "
        "FDA-published facts is recovered (02_label_cyp_selfcheck.csv). Zero inhibitor "
        "rows were found, so M3's inhibitor side must come from the FDA DDI tables."),
    "02_label_cyp_summary.csv": (
        2, "12_extract_label_cyp.py", "same, aggregated",
        "one drug x CYP isoform x role",
        "Derived from label prose, not a structured field. Absence is not evidence of "
        "absence."),
    "02_label_cyp_review.csv": (
        2, "12_extract_label_cyp.py", "same, rejected and held sentences",
        "one rejected or held candidate sentence with the reason",
        "Kept so the rejections are auditable; v1 of this extractor inverted "
        "substrate and inhibitor (attempts_log #10)."),
    "02_label_cyp_selfcheck.csv": (
        2, "12_extract_label_cyp.py", "FDA-published CYP facts used as a control",
        "one known drug x isoform fact and whether the extractor recovered it",
        "This is a NEGATIVE CONTROL that reports its own failure: recall is 1/5."),
    "02_fda_label_pin.csv": (
        2, "12c_label_pin_combination.py", "openFDA /drug/label.json, re-queried by set_id",
        "one pinned SPL set_id for one grid substance",
        "Committing the set_id is what makes label selection reproducible: 02c as "
        "written selects sort=effective_time:desc&limit=1, so a newer label changes "
        "the result. 4 of 23 pinned labels are fixed-dose combination products."),
    "02_fda_table_guards.csv": (
        2, "12b_fda_table_guards.py", "computed over the two transcribed FDA tables",
        "one verification guard and its verdict",
        "These guards detect a CHANGE to a transcription and make each row locatable "
        "on the FDA page. They do NOT prove the original transcription was correct: "
        "no second independent transcription was made."),
    "14_pubmed_literature.csv": (
        4, "14_pubmed_literature.py", "NCBI E-utilities (esearch + esummary), PubMed",
        "one indexed article answering one stated question",
        "Bibliographic metadata only: the abstract and full text were not retrieved, "
        "so a row says the article exists and how PubMed indexes it, not what it "
        "concluded. The five per question are PubMed's relevance ranking, which is "
        "not an appraisal of quality, and the count of all matching records travels "
        "with each row so the selection is visible."),
    "14_pubmed_gaps.csv": (
        4, "14_pubmed_literature.py", "queries that returned nothing or failed",
        "one query that produced no usable row, with the reason",
        "An empty file means every query returned records. It is kept so a later "
        "run that fails leaves a trace rather than a silent gap."),
    "evidence_table.csv": (
        5, "10_build_evidence_table.py", "every collected file, joined",
        "one claim from one source file",
        "observed_or_inferred separates database-recorded relations from analyst "
        "inference; evidence_grade separates regulatory (A), curated (B) and "
        "single-measurement (C) claims. Rows with a non-empty exclusion_reason are "
        "kept as a record of what was NOT used and why."),
    # ── 층 6~9. 46/50/54/57/58/59 ────────────────────────────────────────
    "46_insecticide_ice_all.csv": (
        6, "46_insecticide_invitro.py", "ICE (NICEATM) invitroDB",
        "one substance x assay x endpoint field",
        "The endpoint column is ICE's field name, not a value name: each assay "
        "contributes Call, ACC, AC50, Direction and Cytotoxicity rows. Activity "
        "must be read against the cytotoxicity fields that travel with it."),
    "46_insecticide_ice_neuro.csv": (
        6, "46_insecticide_invitro.py", "ICE (NICEATM) invitroDB",
        "one substance x neuro-classified assay x endpoint field",
        "Headers are byte-identical to 23_ice_neuro_endpoints.csv so the two arms "
        "concatenate. Three ingredients have endpoints but no neuro-classified "
        "ones because invitroDB never ran them on the neuro panels, which is "
        "absence of testing, not a negative result."),
    "46_insecticide_ice_excluded.csv": (
        6, "46_insecticide_invitro.py", "ICE (NICEATM) invitroDB",
        "one excluded assay row with its reason",
        "Kept so that exclusions are auditable rather than silent."),
    "46_insecticide_toxcast.csv": (
        6, "46_insecticide_invitro.py", "PubChem assay summaries (ToxCast/Tox21)",
        "one substance x assay",
        "A second source used only where ICE was thin. Must NOT be pooled with "
        "ICE rows: different normalisation and different assay provenance."),
    "46_invitro_gaps.csv": (
        6, "46_insecticide_invitro.py", "ICE and PubChem",
        "one substance x stage that returned nothing",
        "Absence recorded as rows so a zero is distinguishable from a failure."),
    "50_expression_atlas.csv": (
        6, "50_lecture_db_layer.py", "EBI Expression Atlas baseline RNA-seq",
        "one gene x tissue x experiment accession",
        "The three experiment accessions must never be pooled with each other or "
        "with 08_hpa_tissue.csv: different experiments, different normalisation. "
        "is_nervous_tissue uses a documented keyword rule with an exclusion list."),
    "50_bindingdb_affinity.csv": (
        6, "50_lecture_db_layer.py", "BindingDB REST",
        "one substance x target x measured affinity",
        "Affinities are in vitro binding or inhibition constants, not human "
        "exposures. identity_match_level separates exact InChIKey matches from "
        "skeleton-only ones, so salt and stereo differences stay visible."),
    "50_unichem_mapping.csv": (
        6, "50_lecture_db_layer.py", "UniChem",
        "one substance x external database identifier",
        "Large counts are patents and trial registrations; is_core_join_source "
        "marks the nine chemistry databases this project actually joins on."),
    "50_lecture_db_gaps.csv": (
        6, "50_lecture_db_layer.py", "Expression Atlas, BindingDB, UniChem",
        "one lookup that returned nothing",
        "A cached empty response re-records its gap, so a rerun reproduces the "
        "same gaps file."),
    "54_combination_screens.csv": (
        8, "54_combination_screens.py", "DrugCombDB, PubChem BioAssay, NCI ALMANAC",
        "one retrieved combination measurement",
        "Every row pairs one study substance with an OUTSIDE compound; no row "
        "pairs two study substances, and none uses a nervous-system endpoint. "
        "DrugCombDB blocks are 1x1, where ZIP equals Bliss and Loewe equals HSA "
        "because the design cannot identify the models it reports."),
    "54_combination_coverage.csv": (
        8, "54_combination_screens.py", "the four combination resources",
        "one resource x substance lookup, zeros included",
        "DrugComb refused all connections and is recorded as unknown, NOT as "
        "zero. A four-resource zero may not be stated without retrying it."),
    "54_combination_gaps.csv": (
        8, "54_combination_screens.py", "the four combination resources",
        "one resource x substance that returned nothing",
        "Records which absences are structural and which are access failures."),
    "57_openfda_endpoint_survey.csv": (
        8, "57_openfda_breadth.py", "openFDA, all endpoints",
        "one endpoint x substance lookup",
        "openFDA returns HTTP 404 identically for a missing field and for zero "
        "hits, so field existence is decided structurally by walking a sample "
        "record, not from the status code."),
    "57_vet_adverse_events.csv": (
        8, "57_openfda_breadth.py", "openFDA /animalandveterinary/event.json",
        "one report x project substance named in it",
        "Spontaneous veterinary reports with NO exposure denominator: a share "
        "here is a share of reports, never an incidence or a risk. Species is not "
        "human. Substances are matched element-wise within patient.drug."),
    "57_vet_mixture_reports.csv": (
        8, "57_openfda_breadth.py", "openFDA /animalandveterinary/event.json",
        "one report naming two or more project substances",
        "co_formulated_same_product and co_administered_different_products are "
        "different exposures and must not be merged. Cross-arm rows are confounded "
        "by indication: CNS depressants are the standard treatment for "
        "pyrethroid-induced seizures."),
    "57_openfda_other.csv": (
        8, "57_openfda_breadth.py", "openFDA, remaining endpoints",
        "one record from enforcement, shortages, GSRS, UNII or FAERS subset",
        "The FAERS mixture subset carries drugcharacterization read from the "
        "drug's OWN array element. openFDA's search does not bind sub-fields to "
        "the same element, so a role taken from a search string would be wrong."),
    "57_openfda_gaps.csv": (
        8, "57_openfda_breadth.py", "openFDA, all endpoints",
        "one endpoint or substance that yielded nothing",
        "Dead ends are recorded with the reason rather than padded or omitted."),
    "58_mea_arm_potency.csv": (
        7, "58_mea_concentration_addition.py", "derived from 23 and 46 (ICE)",
        "one substance x assay with its threshold and guard verdict",
        "usable=no rows are excluded for a stated reason: cytotoxicity preceding "
        "activity, ICE's own QC-Omit flag, or no cytotoxicity assessment. Reading "
        "ACC without the cytotoxicity fields would report cell death as neuro "
        "activity."),
    "58_mea_concentration_addition.csv": (
        7, "58_mea_concentration_addition.py", "derived from 58_mea_arm_potency.csv",
        "one drug x insecticide x endpoint prediction",
        "A PREDICTION, not a measurement: no experiment mixed these substances. "
        "Concentration addition is the NULL model, so these rows are not evidence "
        "of synergy. Only one of the 32 drugs has a usable threshold, and the "
        "prediction holds at the activity threshold only."),
    "58_mea_gaps.csv": (
        7, "58_mea_concentration_addition.py", "derived from ICE",
        "one excluded substance x assay with its reason",
        "More rows are excluded than kept; the exclusions are the record that the "
        "guards were applied."),
    "59_vet_severity_by_count.csv": (
        8, "59_vet_mixture_severity.py", "derived from 57_vet_adverse_events.csv",
        "one species x ingredient-count contrast",
        "The two groups are DIFFERENT COMMERCIAL PRODUCTS, not one product with "
        "and without an extra ingredient, so ingredient count is confounded with "
        "formulation, concentration and route. 59_vet_pbo_controlled.csv directly "
        "contradicts the gradient shown here."),
    "59_vet_pbo_controlled.csv": (
        8, "59_vet_mixture_severity.py", "derived from 57_vet_adverse_events.csv",
        "one base active x species contrast on PBO presence",
        "The controlled comparison. The direction reverses between base actives, "
        "and the one all-species significant result vanishes when species is "
        "fixed, so the severity gradient is not supported."),
    "59_vet_severity_gaps.csv": (
        8, "59_vet_mixture_severity.py", "derived from 57_vet_adverse_events.csv",
        "one contrast not made, with its reason",
        "Comparisons below the minimum report count are recorded rather than "
        "quietly dropped."),
    "53_measured_synergy.csv": (
        8, "53_measured_synergy.py", "Europe PMC + PubMed E-utilities",
        "one reported interaction value or direction from one paper",
        "MEASURED BY OTHERS, NOT BY THIS PROJECT. Which value belongs to which "
        "pair is decided by proximity in the text, and proximity is not truth: "
        "read metric_value_context before citing any number. Only 29 of 140 rows "
        "have all four arms confirmed from retrieved text, and 90 carry no "
        "extractable number at all."),
    "53b_interpretation_audit.csv": (
        8, "53b_audit_interpretation.py", "Europe PMC EXT_ID 로 초록 재취득 "
        "+ 손 대조",
        "one audited direction verdict for one row of 53_measured_synergy.csv",
        "GATE FILE, NOT A COLLECTION. 53 의 방향이 논문의 **결과 문장**에서 "
        "왔는지 손으로 확인한 결과다. 10 행 중 3 행이 refuted, 1 행이 "
        "unsupported 로, 그중 PMID 2826762 은 보고서의 농도가산 논증을 "
        "떠받치던 행이었다. 방향이 적힌 109 행 중 10 행만 감사했고 나머지 "
        "99 행은 확인되지 않았다 - 53b_audit_scope.csv 에 범위를 적는다."),
    "68_pbo_drug_pk_interaction.csv": (
        8, "68_pbo_drug_pk_interaction.py", "Europe PMC REST (search, core)",
        "one abstract sentence carrying a pharmacokinetic parameter and a word "
        "of change, for one paper",
        "MEASURED BY OTHERS, NOT BY THIS PROJECT. 53 의 질의가 전부 상호작용 "
        "지표 용어나 CYP isoform 이름을 요구해 **설계상** 놓치던 축이다 - "
        "약물동태 논문은 AUC·반감기를 평범한 산문으로 적는다. 두 가지를 "
        "반드시 구별해 읽어야 한다. (1) 인용 허가는 68b 의 `audit_verdict` 에 "
        "있다. 68 의 `regex_role_is_result` 는 정규식 판정일 뿐이고, 그것이 "
        "False 라도 손 판정이 ok 면 인용할 수 있다. False 가 뜻하는 것은 "
        "그 문장은 결과가 아니라 설계·배경이다(#197 의 교훈을 설계에 넣은 "
        "것이다). (2) `is_grid_drug` 가 False 면 상대가 이 프로젝트의 32 종 "
        "격자 약물이 **아니므로** 교차 도메인 공백을 메우지 못한다 - "
        "기전이 포유류에서 작동한다는 것까지만 말한다."),
    "68_pk_literature_screened.csv": (
        8, "68_pbo_drug_pk_interaction.py", "Europe PMC REST",
        "one retrieved paper that produced no usable sentence, with the reason",
        "버린 것을 남기는 파일이다. 초록이 없거나, 약동학 파라미터와 변화 "
        "단어를 같이 가진 문장이 없어 떨어진 논문이 들어간다."),
    "68_pk_query_coverage.csv": (
        8, "68_pbo_drug_pk_interaction.py", "Europe PMC REST",
        "one query, its hit count and how many records were retrieved",
        "질의 자체를 기록한다. 어떤 어휘로 물었는지가 이 레이어의 요점이므로 "
        "질의문을 그대로 남긴다. hit_count 는 Europe PMC 가 보고한 전체 "
        "건수이고 retrieved 는 실제로 받아 읽은 수다 - 둘을 혼동하면 안 된다."),
    "68_pk_gaps.csv": (
        8, "68_pbo_drug_pk_interaction.py", "68_pbo_drug_pk_interaction.py 자신",
        "one gap or blocked access encountered during collection",
        "결과가 없던 질의와 차단된 접근을 적는다. 차단은 우회하지 않고 "
        "access_blocked 로 기록한다."),
    "68b_pk_direction_audit.csv": (
        7, "68b_audit_pk_direction.py", "68 의 결과를 사람이 읽고 판정",
        "one pharmacokinetic sentence from layer 68 with a hand verdict",
        "**이 파일이 68 의 인용 가부를 정한다.** 68 의 `sentence_role` 은 "
        "정규식 판정이라 참고일 뿐이다. 7 행 전부를 감사했다(53b 는 109 행 중 "
        "10 행이었다). `audit_verdict` 가 ok 인 행만 방향의 근거로 쓰고, "
        "`usable_as` 에 그 행을 무엇으로 인용할 수 있는지 적었다. "
        "NOT_AUDITED 가 보이면 68 이 새 문장을 가져온 것이므로 판정을 "
        "추가하기 전에는 인용하면 안 된다"),
    "68c_pk_citation_metadata.csv": (
        9, "no script: retrieved with the PubMed E-utilities esummary "
        "endpoint on 2026-12-19 while assembling refs/bibliography.md; the "
        "request URL is in the source_url column of each row, so a re-run "
        "reproduces it",
        "손 감사를 통과한 문헌의 서지 정보",
        "one audited PMID with its first author, year, title, journal and DOI",
        "**서지 정보만 담는다. 어떤 결과도 바꾸지 않고 어떤 방향도 정하지 "
        "않는다.** 각 기록이 무엇을 보였는지는 여전히 53b 와 68b 의 "
        " 가 정한다. 이 파일이 있는 이유는 선별 파일들이 PMID 를 "
        "제목 없이 저장해 둔 탓에 참고문헌이 출처를 귀속하지 못했기 "
        "때문이다 - 과제 규칙상 귀속 없는 출처는 자료 품질 저하다. "
        "PMID 24251546 과 26566193 이 그렇게 제목 없이 올라가 있었다"),
    "68b_audit_unmatched.csv": (
        1, "68b_audit_pk_direction.py", "68b_audit_pk_direction.py 자신",
        "one hand verdict that no longer matches any row in layer 68",
        "판정은 적혀 있는데 68 결과에 그 문장이 없는 경우를 잡는다. 질의나 "
        "필터를 바꾸면 행이 조용히 사라지는데, 그것을 모르고 지나치지 "
        "않으려고 둔다"),
    "53b_audit_scope.csv": (
        8, "53b_audit_interpretation.py", "53b_audit_interpretation.py 자신",
        "one row stating how much of 53 the hand audit covered",
        "감사 범위를 숨기지 않기 위한 파일이다. 감사하지 않은 99 행을 "
        "감사한 것처럼 인용하면 안 된다."),
    "53_synergy_literature_screened.csv": (
        8, "53_measured_synergy.py", "Europe PMC + PubMed E-utilities",
        "one retrieved record with a keep/drop decision",
        "Dropped records are kept with their reason so the screen is auditable; a "
        "drop means the record carried no measured interaction, not that the "
        "paper is irrelevant."),
    "53_synergy_pair_rejected.csv": (
        8, "53_measured_synergy.py", "Europe PMC + PubMed E-utilities",
        "one candidate row whose substance pair failed validation",
        "Co-mention in one abstract is not a tested combination. PMID 2993847 "
        "sits here: its 10-fold synergism is PBO potentiating a "
        "bicycloorthocarboxylate convulsant, not phenobarbital."),
    "53_synergy_coverage.csv": (
        8, "53_measured_synergy.py", "Europe PMC + PubMed E-utilities",
        "one query x database with hits and conversion",
        "Shows which axes returned literature but no extractable values; the "
        "absences in this layer are absences of values, not of papers."),
    "53_measured_synergy_gaps.csv": (
        8, "53_measured_synergy.py", "Europe PMC + PubMed E-utilities",
        "one axis, query or row that yielded no usable value",
        "Includes the explicit record that no human benzodiazepine+opioid "
        "respiratory interaction value was found, and that the project's own "
        "seed paper's synergy ratios are NOT in this dataset."),
    "66a_insecticide_smiles.csv": (
        9, "66a_fetch_insecticide_smiles.py", "PubChem PUG REST",
        "one insecticide ingredient with the structure PubChem serves for its CID",
        "Exists because 44_insecticide_identity.csv has a smiles column that is "
        "empty in all 15 rows: the identity layer took CIDs and InChIKeys but "
        "not structures. 44 is collected data and was not edited. Every "
        "structure here was accepted only after the InChIKey PubChem returned "
        "matched the one 44 already held (15/15). Several ingredients are "
        "stereoisomer mixtures, and pyrethrins is a mixture of several esters, "
        "so one SMILES does not represent everything sold under the name."),
    "66_structural_motifs.csv": (
        9, "66_structural_basis.py",
        "derived from 66a_insecticide_smiles.csv + 01d_identity_all32.csv",
        "one substance x substructure query, present or absent",
        "A SUBSTRUCTURE MATCH SAYS THE ATOMS ARE DRAWN IN THE MOLECULE. It does "
        "not say the molecule performs the function associated with that group, "
        "and it is not a measurement of activity, potency or toxicity. The "
        "relevance text on each row repeats what the literature attributes to "
        "the group; this project did not test it."),
    "66_motif_arm_summary.csv": (
        9, "66_structural_basis.py", "derived from 66_structural_motifs.csv",
        "one substructure with how many substances in each arm carry it",
        "Methylenedioxyphenyl is carried by exactly one of the 47 substances, "
        "piperonyl butoxide, which is the structural reason the literature "
        "gives for its being a designed synergist. Every other motif is "
        "arm-exclusive except halogen. An arm-exclusive group is a fact about "
        "the chemistry of the two lists as assembled, not evidence that the "
        "group causes a cross-arm interaction."),
    "66_pairwise_similarity.csv": (
        9, "66_structural_basis.py", "derived (RDKit Morgan fingerprint, r=2)",
        "one substance pair with its Tanimoto similarity and scaffold match",
        "Structure similarity only. Across the 480 cross-domain pairs the "
        "maximum is 0.215 and NO pair reaches 0.4, so the two arms share no "
        "structure; within the insecticide arm the maximum is 1.000 because "
        "stereoisomers share connectivity. A low score is not evidence against "
        "a shared target, and a high one is not evidence for it."),
    "66_structural_gaps.csv": (
        9, "66_structural_basis.py", "derived",
        "one substance or query whose structure could not be built, with why",
        "Empty once 66a supplied the insecticide structures. On the first run "
        "it held 15 rows, which is how the missing SMILES column was found "
        "rather than silently counted as zero matches."),
    "67_mechanism_family_overlap.csv": (
        9, "67_convergence_level.py",
        "derived from 04_drug_gene_nodes.csv + 45_insecticide_gene_nodes.csv",
        "one gene family with its membership in each arm and in the shared set",
        "THE TEST THAT RESTATES THE CONVERGENCE CLAIM. GABA-A receptor "
        "subunits: 16 in the drug arm, 0 in the insecticide arm, 0 in any "
        "shared set. Voltage-gated sodium channels: 8 in the insecticide arm, "
        "1 in the drug arm, and exactly one member (SCN3A) in the shared set - "
        "the asymmetry is clear but not absolute and must not be stated as "
        "zero. A family absent from an arm means no retrieved record named it "
        "for that arm, which may reflect what was screened."),
    "67_shared_gene_provenance.csv": (
        9, "67_convergence_level.py", "derived from the two arm node files",
        "one arm x database with how many shared-gene records it supplied",
        "ChEMBL and PubChem BioAssay supply the shared genes on BOTH arms, "
        "which is consistent with the overlap being common screening-panel "
        "content rather than shared biology. Counts records, not genes, and a "
        "database on both sides does not by itself prove the same assay."),
    "69_docking_cyp3a4.csv": (
        9, "no script: produced in an interactive session on 2026-12-19; the "
           "receptor/ligand preparation, the gnina command lines and the "
           "contact-residue measurement are recorded in "
           "experiment/attempts_log.md rows 211-213, and the inputs and docked "
           "poses are kept in data/docking/",
        "RCSB PDB 5TE8 (midazolam-bound human CYP3A4, 2.7 A) + gnina v1.3.3",
        "one docked pose (or the crystal pose) x its heme distance, contact "
        "residues and orientation",
        "A DOCKED POSE IS A PREDICTION, NOT A MEASUREMENT. The validation "
        "FAILED: redocking midazolam into its own crystal structure did not "
        "reproduce the crystal pose (best RMSD 3.54 A against the 2.0 A "
        "convention; CNN rescoring made the top-ranked pose worse, 3.68 -> "
        "5.39 A), which is consistent with the known large, promiscuous CYP3A4 "
        "cavity. NO POSE GEOMETRY IN THIS FILE IS RELIABLE and the file must "
        "not be used to state where or how PBO sits. What survives that "
        "failure is orientation and region, read across poses rather than from "
        "any one of them: 8 of 9 PBO poses place the benzodioxole "
        "(methylenedioxyphenyl) closest to the heme iron, median 3.41 A, and "
        "the top PBO pose shares 6 of the crystal midazolam's 10 contact "
        "residues. gnina ran ON CPU because the bundled libtorch crashed on "
        "this machine's RTX 5080 (Blackwell, sm_120), so exhaustiveness was "
        "raised only to 32. Affinities are gnina scores, not measured "
        "constants; the measured CYP3A4 numbers are in 50_bindingdb_affinity.csv."),
    "67_convergence_verdict.csv": (
        9, "67_convergence_level.py", "derived from layers 04, 45, 49, 65, 66",
        "one question about the level of convergence, with its answer",
        "An argument assembled from the layers named, not a new measurement. "
        "Its conclusion is that the two arms converge at the ADVERSE-OUTCOME "
        "level and not at the target or structural level, which is the "
        "situation concentration addition assumes and the one EFSA names when "
        "it recommends dose addition for substances eliciting the same adverse "
        "effect by different modes of action."),
    "66a_smiles_gaps.csv": (
        9, "66a_fetch_insecticide_smiles.py", "PubChem PUG REST",
        "one ingredient whose structure was not accepted, with the reason",
        "Includes the InChIKey-mismatch guard: a structure PubChem serves for a "
        "CID is rejected if its InChIKey differs from the one the identity "
        "layer recorded, because the CID may not point at the molecule the "
        "project means."),
    "63_nhanes_biomonitoring.csv": (
        9, "63_human_exposure_concentrations.py",
        "CDC NHANES public XPT laboratory files",
        "one cycle x analyte x subgroup summary of a urinary pyrethroid metabolite",
        "THE SUMMARY STATISTICS ARE COMPUTED HERE, NOT PUBLISHED BY CDC: survey "
        "weights are applied but strata and PSUs are ignored and no "
        "Taylor-series or replicate-weight variance is computed, so there are no "
        "confidence intervals and the figures are not CDC's. No independent "
        "check was possible because www.cdc.gov/exposurereport refuses this "
        "client. 3-PBA is a metabolite shared by several pyrethroids AND an "
        "absorbable environmental degradate of them, so it is not the "
        "concentration of any one parent compound. NHANES URXCB3 is DBCA, a "
        "deltamethrin metabolite, NOT cis-DCCA (which is URXCCC, 1999-2002 only)."),
    "63_nhanes_file_inventory.csv": (
        9, "63_human_exposure_concentrations.py", "CDC NHANES file index",
        "one NHANES cycle with the analytes, weight variable and creatinine source",
        "Records which cycle measured what, so a gap between cycles is read as a "
        "change in what was measured rather than a change in exposure."),
    "63_indoor_residential_exposure.csv": (
        9, "63_human_exposure_concentrations.py",
        "Europe PMC + PubMed E-utilities",
        "one measured indoor concentration of an insecticide-arm substance",
        "An indoor air, dust or surface concentration is an EXTERNAL "
        "concentration and is not a concentration at any enzyme or receptor. "
        "Six rows survive a clause-level attribution screen; the rows dropped by "
        "it are in 63_exposure_gaps.csv with their reason."),
    "63_toxicokinetics.csv": (
        9, "63_human_exposure_concentrations.py",
        "Europe PMC + PubMed E-utilities",
        "one human kinetic record for a substance in the insecticide arm",
        "TWO ROWS, BOTH URINARY. No measured human plasma or blood "
        "concentration of piperonyl butoxide was retrieved from any source, and "
        "no human pharmacokinetic or PBPK model for it. That absence is the "
        "reason the project cannot place PBO on the same axis as its IC50."),
    "63_regulatory_exposure_estimates.csv": (
        9, "63_human_exposure_concentrations.py",
        "EPA archive + WHO PQT/VCP primary PDFs",
        "one regulatory human exposure figure with its value_class",
        "MODEL OUTPUT, NOT MEASUREMENT, except where value_class says measured: "
        "nobody sampled a person for these. EPA's air concentration is "
        "box-model output and is labelled estimate. Every transcribed quote was "
        "verified verbatim against the PDF the pipeline itself downloaded "
        "(24/24), so this file re-runs without any agent web-reading route."),
    "63_literature_screened.csv": (
        9, "63_human_exposure_concentrations.py",
        "Europe PMC + PubMed E-utilities",
        "one query with its hit count and how many rows it yielded",
        "Makes the negatives auditable: a query that returned papers but no "
        "usable concentration is different from a query that returned nothing."),
    "63_pbo_enzyme_concentration_verdict.csv": (
        9, "63_human_exposure_concentrations.py",
        "derived from the other 63_* files + 60_cyp_inhibitor_potency.csv",
        "one quantity the PBO relevance question needs, with whether it is in hand",
        "THE FILE THAT SETTLES WHAT MAY BE SAID ABOUT PBO. Of the 9 quantities "
        "needed, 2 are in hand. The sentence 'PBO's CYP3A4 inhibition is "
        "relevant at human exposure levels' CANNOT be written: a dose in "
        "mg/kg/day and an IC50 in nM are not commensurable, and the three "
        "quantities that would convert between them (a measured human plasma "
        "concentration, the plasma unbound fraction, a human PK/PBPK model) do "
        "not exist in any retrieved source. This is a characterised absence, "
        "not a retrieval failure, and belongs in the Discussion."),
    "63_exposure_gaps.csv": (
        9, "63_human_exposure_concentrations.py",
        "CDC + EPA + WHO + Europe PMC + PubMed",
        "one query, fetch or candidate row that yielded nothing usable, with why",
        "Includes the explicit record that PBO was NEVER measured in NHANES "
        "(the full laboratory variable list contains 'piperonyl' 0 times "
        "against 'phenoxybenzoic' 24 times), and the access_blocked rows for "
        "cdc.gov, epa.gov, downloads.regulations.gov, EFSA and ECHA. The 2017 "
        "EPA PBO registration-review human health risk assessment is the most "
        "important document this layer could not read."),
    "60_cyp_interaction_magnitude.csv": (
        9, "60_cyp_interaction_magnitude.py",
        "openFDA /drug/label.json + Europe PMC + PubMed E-utilities",
        "one victim drug x perpetrator x pharmacokinetic endpoint, measured",
        "MEASURED BY OTHERS, NOT BY THIS PROJECT, and read out of abstract or "
        "label text by clause-level pattern matching. A SCREENED CANDIDATE SET: "
        "60b_auc_row_audit.csv marks 6 of the 48 AUC-ratio rows as wrong and 3 "
        "as needing a qualifier, so no number here may be cited without checking "
        "that audit row first. The perpetrators are clinical drugs and foods "
        "(ritonavir, voriconazole, grapefruit juice), NOT the insecticide arm; "
        "this layer measures how inhibitable each grid drug is, not any "
        "insecticide interaction."),
    "60_victim_auc_ratio_range.csv": (
        9, "60_cyp_interaction_magnitude.py",
        "derived from 60_cyp_interaction_magnitude.csv",
        "one grid drug with its measured AUC-ratio range, including the empty ones",
        "The per-drug ranges here are computed BEFORE the row audit. After "
        "60b_auc_row_audit.csv, 11 drugs and not 12 keep an AUC ratio "
        "(pethidine's only row is a metabolite value), and the min or max of "
        "several drugs moves. Use the audit file as the gate."),
    "60_cyp_inhibitor_potency.csv": (
        9, "60_cyp_interaction_magnitude.py",
        "ChEMBL REST + data/50_bindingdb_affinity.csv",
        "one inhibitor x CYP enzyme x in-vitro IC50/Ki record",
        "Values are pooled across heterogeneous assays: substrate, probe "
        "reaction, enzyme source and pre-incubation differ between records, and "
        "the spread inside one drug reaches four orders of magnitude "
        "(ketoconazole 0.9-80000 nM over 165 values). An in-vitro IC50 is not a "
        "clinical AUC ratio."),
    "60_pbo_vs_clinical_inhibitors.csv": (
        9, "60_cyp_interaction_magnitude.py",
        "derived from 60_cyp_inhibitor_potency.csv + 60_fda_inhibitor_classification.csv",
        "one inhibitor's median potency against one CYP, with its FDA band",
        "PBO's four CYP3A4 values are all exactly 3000 nM, and their sources are "
        "NOT independent: the two ChEMBL records are US-9138393-B2 and "
        "US-9144538-B2, two 2015 cosmetic-composition patents of one family, and "
        "the two BindingDB records carry only BindingDB dataset DOIs with no "
        "primary citation. The rank is therefore built on one round-numbered "
        "screening value, measured in a retinoic-acid skin-metabolism assay, and "
        "is a rank of enzyme-level potency only."),
    "60_cyp_threshold_definitions.csv": (
        9, "60_cyp_interaction_magnitude.py",
        "FDA guidance pages + openFDA label text + Europe PMC full text",
        "one regulatory strong/moderate/weak definition, quoted verbatim",
        "The three primary FDA pages return HTTP 404 to this repository's own "
        "urllib client; the refusals are recorded in 60_cyp_gaps.csv as "
        "access_blocked and the definitions were read from the same URLs with an "
        "agent web-reading tool instead. Each such row says so in "
        "retrieval_note. RE-RUNNING THIS REPOSITORY WILL NOT REPRODUCE THOSE "
        "ROWS from fda.gov; the other 31 rows are secondary restatements."),
    "60_fda_inhibitor_classification.csv": (
        9, "60_cyp_interaction_magnitude.py", "FDA drug-interaction table",
        "one drug x CYP x strong/moderate/weak band, as FDA assigns it",
        "All 110 rows were read with an agent web-reading tool because fda.gov "
        "refuses this project's client, so they are not reproducible by re-running "
        "the pipeline. A band is assigned per drug and CYP, so a row's band may "
        "name a different CYP than the row's own cyp column."),
    "60_cyp_gaps.csv": (
        9, "60_cyp_interaction_magnitude.py",
        "openFDA + Europe PMC + PubMed + ChEMBL + FDA",
        "one query or fetch that returned nothing usable, with its reason",
        "Far larger than the kept set: 4600 gap rows against 105 kept. The three "
        "access_blocked rows are a public regulator's site refusing automated "
        "clients, not a defect in this code."),
    "60b_auc_row_audit.csv": (
        9, "60b_audit_auc_rows.py",
        "derived from 60_cyp_interaction_magnitude.csv",
        "one AUC-ratio row with a hand verdict read off its own source sentence",
        "THE GATE FOR LAYER 60's NUMBERS. 6 rows are wrong (a Cmax read as an "
        "AUC, a 90% CI bound read as a point estimate, two metabolite AUCs read "
        "as the parent's, a 42-hour plasma concentration read as an AUC) and 3 "
        "need a qualifier (two censored bounds, one change the source itself "
        "calls non-significant). A verdict of ok means the sentence attributes "
        "the number to that drug's AUC, not that the study design is sound."),
    "61_db_contribution.csv": (
        9, "61_db_contribution.py", "derived from evidence_table.csv",
        "one database with its records, nodes and sole-source nodes",
        "Counts cover only databases that reach the evidence table; 30 collected "
        "resources contribute files but no evidence-table claim, which is a limit "
        "of the table's scope, not a measurement that they added nothing."),
    "61_join_graph.csv": (
        9, "61_db_contribution.py", "derived from the collected files",
        "one database pair x join identifier with records crossing",
        "Four identifiers joined files WITHIN one database and are not "
        "inter-database joins. The ATC join returns zero as stored because RxNav "
        "holds 5th-level codes and DDInter 1st-level letters."),
    "61_leave_one_out.csv": (
        9, "61_db_contribution.py", "derived from the arm gene-node files",
        "one removed database with the recomputed cross-domain result",
        "The permutation null was not re-run; an exact hypergeometric tail was "
        "substituted (134 vs 137 pairs at q<0.05). No single database removal "
        "destroys the result, but the top pair's identity is not robust."),
    "61_single_source_claims.csv": (
        9, "61_db_contribution.py", "derived from evidence_table.csv",
        "one database x relation group asserted by that database alone",
        "These are the project's fragile points: a claim with one source has no "
        "replication, whatever the source's authority."),
    "61_silence_vs_absence.csv": (
        9, "61_db_contribution.py", "derived from the collected files",
        "one fact x database, queried and empty versus returning rows",
        "The central methodological record: a database's zero is that database's "
        "zero, not the substance's. Five facts would have been misread from a "
        "single source."),
    "61_db_name_mapping.csv": (
        9, "61_db_contribution.py", "derived from source_db strings",
        "one raw source_db string with its normalised database name",
        "Exported so the grouping is auditable. Unmapped strings are carried "
        "through and flagged rather than fuzzy-matched."),
    "61_db_contribution_gaps.csv": (
        9, "61_db_contribution.py", "derived",
        "one computation not performed, with the reason",
        "Includes the EFSA/WHO attribution defect this layer found."),
    "62_null_model_sensitivity.csv": (
        7, "62_null_model_sensitivity_mea.py", "derived from 58 (ICE MEA)",
        "one pair x assumed Hill slope with each null model's prediction",
        "THE HILL SLOPE IS ASSUMED, NOT MEASURED: ICE does not report it. Bliss "
        "and HSA values here are a sensitivity range and must never be quoted as "
        "results. Concentration addition requires no slope, which is why it is "
        "the only null model these data support."),
    "62_null_model_summary.csv": (
        7, "62_null_model_sensitivity_mea.py", "derived",
        "one pair with the spread of the Bliss prediction across slopes",
        "'Depends on the null model' is flagged above a spread of 0.20 of "
        "normalised effect, a reporting convention chosen here, not a standard."),
    "62_null_model_gaps.csv": (
        7, "62_null_model_sensitivity_mea.py", "derived",
        "one quantity that could not be computed",
        "Records that the dose-response slope does not exist in ICE output."),
    # ── 층 64: 약물 팔의 측정 신경활성 폭 ────────────────────────────────
    "64_drug_screening_inventory.csv": (
        7, "64_drug_arm_activity_breadth.py",
        "NICEATM ICE over EPA invitroDB v4.2, crossed with the INCB list",
        "one of the 32 grid drugs x its invitroDB screening state",
        "'never tested' is a statement about invitroDB coverage as ICE exposes "
        "it, not about the published literature."),
    "64_schedule_association.csv": (
        7, "64_drug_arm_activity_breadth.py", "derived",
        "one split level (INCB list, class or schedule) x screening counts",
        "INCB list membership is a proxy for procurement difficulty, not a "
        "measurement of it; with n=32 the test cannot separate scheduling from "
        "a molecule's age or commercial status."),
    "64_drug_arm_potency_extended.csv": (
        7, "64_drug_arm_activity_breadth.py",
        "NICEATM ICE over EPA invitroDB v4.2, full endpoint space",
        "one drug x assay that is measured, active, and has an ACC",
        "Rows outside the MEA developmental-neurotoxicity battery are not "
        "neurotoxicity endpoints; their ACCs are not interchangeable with "
        "the MEA ones."),
    "64_cross_arm_assay_matrix.csv": (
        7, "64_drug_arm_activity_breadth.py", "derived",
        "one invitroDB assay x how each arm fared in it",
        "Being tested on both arms is necessary but not sufficient for "
        "concentration addition."),
    "64_candidate_addition_pairs.csv": (
        7, "64_drug_arm_activity_breadth.py", "derived",
        "one drug x insecticide x assay concentration-addition candidate",
        "A prediction, not a measurement; the non-neuro rows are not the "
        "project's neurodevelopmental claim and carry a warning column."),
    "64_external_db_breadth.csv": (
        7, "64_drug_arm_activity_breadth.py",
        "the project's committed ChEMBL and PubChem extracts",
        "one external database x its cross-arm assay-identifier overlap",
        "Sharing an assay identifier is not sharing a comparable potency: "
        "neither database reports the cytotoxicity, QC and max-effect fields "
        "that 58's guards need."),
    "64_activity_gaps.csv": (
        7, "64_drug_arm_activity_breadth.py", "derived",
        "one absence or guard rejection",
        "never_tested, tested_inactive and a guard rejection are three "
        "different facts and are kept in three different gap_type values."),
    "65_regulatory_documents.csv": (
        9, "65_regulatory_mixture_frameworks.py",
        "EPA website / EPA web archive / EPA Superfund repository / IPCS INCHEM / "
        "NCBI PMC (issuing bodies are US EPA, WHO/IPCS and EFSA; the database "
        "queried is a separate column)",
        "one primary regulatory document this layer tried to retrieve",
        "sha256 is of the bytes served, not of the extracted text: pdfminer "
        "orders subscript glyphs inside displayed equations differently between "
        "runs, so a text hash would change while the file did not."),
    "65_framework_statements.csv": (
        9, "65_regulatory_mixture_frameworks.py",
        "the retrieved primary documents listed in 65_regulatory_documents.csv",
        "one verbatim statement located by an anchor phrase in one document",
        "Verbatim after whitespace normalisation and unification of Unicode "
        "hyphens and quotation marks, so not byte-identical to the source. The "
        "quote is the document's own wording; EPA's common mechanism group and "
        "EFSA's nervous-system CAGs cover pesticide chemicals only, and no quote "
        "here covers a pesticide-plus-medicinal-product mixture."),
    "65_substance_in_framework.csv": (
        9, "65_regulatory_mixture_frameworks.py",
        "substring search of this project's substance names in the retrieved documents",
        "one substance x document pair, with the occurrence count",
        "Being named in a document is not membership of an assessment group: a "
        "name can occur in a reference list, a use table or an exclusion. Counts "
        "of 0 mean the name as spelled in this project does not occur."),
    "65_cns_drug_absence_scan.csv": (
        9, "65_regulatory_mixture_frameworks.py",
        "term counts over the retrieved documents",
        "one document x search term, with the occurrence count",
        "A zero means the string does not occur in that document, not that the "
        "issuing body has no view on the substance class. This is how the "
        "absence of any CNS-depressant-plus-insecticide grouping is recorded."),
    "65_framework_gaps.csv": (
        9, "65_regulatory_mixture_frameworks.py", "retrieval and extraction gaps",
        "one blocked document, missing anchor or documented absence",
        "access_blocked rows are regulations.gov and Wiley returning HTTP 403 to "
        "this repository's urllib client on the retrieval date; nothing was "
        "circumvented, so the primary text of EPA-HQ-OPP-2008-0489-0006 and "
        "EPA-HQ-OPP-2011-0746 is not in this project."),
    "evidence_table_summary.csv": (
        5, "10_build_evidence_table.py", "aggregate of evidence_table.csv",
        "one source x relation x grade x observed/inferred combination",
        "A count of claims, not of distinct facts: one fact asserted by three "
        "databases appears three times, which is the point of the table."),
    "03_faers_pair_totals.csv": (
        3, "11_repair_layer3.py", "openFDA /drug/event.json (FAERS)",
        "one opioid x benzodiazepine pair with its three report totals",
        "Split out of the superseded 03_faers_pair_counts.csv because these three "
        "columns came from meta.results.total (limit=1) and were never touched by the "
        "HTTP 403 that corrupted that file's count= derived columns. 03a3 reads these "
        "as ROR denominators, so the evidence table no longer depends on a file it "
        "excludes. Token matching applies: totals include combination products."),
    "03_faers_country_confounding.csv": (
        3, "21_country_confounding.py", "openFDA count=primarysourcecountry.exact",
        "one scorable drug pair and the concentration of its reports by country",
        "29 of 81 scorable pairs draw at least 80% of their reports from one country, "
        "including the top three raw signals. A dominated pair is not necessarily a "
        "false signal, but its ROR cannot be separated from that country's reporting "
        "practice, so this project does not rank it without adjustment."),
    "03_faers_ror_country_adjusted.csv": (
        3, "22_country_adjusted_ror.py", "openFDA /drug/event.json (FAERS)",
        "one drug pair with its raw and country-stratified ROR",
        "Mantel-Haenszel with Robins-Breslow-Greenland CI, strata = up to 4 reporter "
        "countries, strata below a=3 or 10 pair reports dropped. Adjusts reporting "
        "PROPENSITY, not exposure: still not an incidence, a risk or a causal "
        "estimate. 44 of 81 pairs are adjustable; the rest have one usable stratum."),
    "03_faers_dedup_diagnostics.csv": (
        3, "11_repair_layer3.py", "computed from 03_faers_reports.parquet",
        "one duplication or classification diagnostic",
        "Counts candidate duplicates; removes none. companynumb is a manufacturer "
        "report number, not a case identifier, so these are upper bounds."),
    "04_pubchem_assays.csv": (
        4, "04a_pubchem_chembl.py", "PubChem PUG REST assaysummary",
        "one assay result for one substance against one target gene",
        "An 'Active' call is specific to that assay and species; it is not a human "
        "effect. Large screening panels inflate shared-node counts."),
    "04_chembl_targets.csv": (
        4, "04a_pubchem_chembl.py", "ChEMBL mechanism and activity records",
        "one substance x ChEMBL target record",
        "mechanism rows are curated; activity rows are single measurements."),
    "04_chembl_target_genes.csv": (
        4, "04a_pubchem_chembl.py", "ChEMBL target components",
        "one ChEMBL target x gene symbol",
        "Includes non-human organisms; filter on organism before use."),
    "04_layer4a_gaps.csv": (
        4, "04a_pubchem_chembl.py", "collection gaps",
        "one source x substance that returned nothing",
        "Recorded so that absence is visible rather than silent."),
    "04_drug_gene_nodes.csv": (
        4, "04b_nodes_network_pathways.py", "PubChem + ChEMBL + FDA PGx + label text",
        "one drug x gene claim from one database",
        "Sources are not interchangeable. evidence_grade A/B/C separates regulatory, "
        "curated and single-measurement claims; pooling them moves the shared-node "
        "count by a large margin; the current figures are in "
        "methods_m1_sensitivity.csv and are reported from there, not here."),
    "04_kegg_pathways.csv": (
        4, "04b_nodes_network_pathways.py", "KEGG REST",
        "one gene x KEGG pathway membership",
        "Pathway membership is an annotation, not evidence that a drug perturbs it."),
    "04_reactome_pathways.csv": (
        4, "04b_nodes_network_pathways.py", "Reactome AnalysisService",
        "one enriched Reactome pathway for the submitted gene set",
        "Enrichment is over the submitted set, which is itself shaped by study bias."),
    "04_string_edges.csv": (
        4, "04b_nodes_network_pathways.py", "STRING v12 API",
        "one gene-gene functional association edge",
        "Score is confidence of functional association, not physical binding; "
        "well-studied genes carry more edges."),
    "04_clinpgx_annotations.csv": (
        4, "04c_clinpgx_ctd_aop.py", "ClinPGx API v1 (formerly PharmGKB)",
        "one drug x gene clinical, variant, guideline or label annotation",
        "Level of evidence grades the literature, not a regulatory determination."),
    "04_aop_candidates.csv": (
        4, "04c_clinpgx_ctd_aop.py", "AOP-Wiki aops.json, filtered locally",
        "one AOP whose title matched a respiratory or sedation keyword",
        "Keyword match on title only; a candidate to read, not evidence."),
    "04_ctd_chem_gene.csv": (
        4, "04c_clinpgx_ctd_aop.py", "CTD bulk CTD_chem_gene_ixns.tsv.gz",
        "one curated chemical-gene interaction",
        "A curated reported observation, not a quantified effect."),
    "04_layer4b_gaps.csv": (
        4, "04b_nodes_network_pathways.py", "collection gaps", "one unreachable source",
        "Recorded rather than hidden."),
    "04_layer4c_gaps.csv": (
        4, "04c_clinpgx_ctd_aop.py", "collection gaps", "one unreachable source",
        "Recorded rather than hidden."),
    # ── 2026-12-18 이후 추가된 수집물 ──────────────────────────────────────
    "01b_third_class.csv": (
        1, "01b_third_class_probe.py", "INCB lists + openFDA FAERS report counts",
        "one selected third-class substance",
        "선정 기준은 FAERS 보고 300건 이상 하나뿐이다. 동시보고 수는 기록만 하고 거르지 않았다."),
    "01b_third_class_probe.csv": (
        1, "01b_third_class_probe.py", "INCB lists + openFDA FAERS",
        "one candidate substance considered for the third class",
        "탈락 사유는 조회한 이름 목록과 함께 읽어야 한다. 0 은 '그 이름으로는 없다'다."),
    "03d_class_singles.csv": (
        3, "03d_class_control_grid.py", "openFDA /drug/event.json (FAERS)",
        "one substance in the 32-substance class grid",
        "grid_class 는 분석자가 붙인 꼬리표다. 17_atc_classes.csv 로 대조했고 졸피뎀이 불일치다."),
    "03d_class_pair_totals.csv": (
        3, "03d_class_control_grid.py", "openFDA /drug/event.json (FAERS)",
        "one substance pair, co-report total",
        "동시보고는 같이 처방되었다는 뜻이 아니라 한 보고서에 같이 적혔다는 뜻이다."),
    "03d_class_ao_grid.csv": (
        3, "03d_class_control_grid.py", "openFDA /drug/event.json (FAERS)",
        "one pair x one MedDRA PT cell",
        "노출 분모가 없다. ROR 은 보고 간 비교지 위험 추정치가 아니다."),
    "03e_single_outcomes.csv": (
        3, "03e_single_outcomes.py", "openFDA /drug/event.json (FAERS)",
        "one substance x one MedDRA PT cell",
        "쌍 ROR 과 같은 공식과 같은 비교군을 쓴다. 단독값 없이는 기준선을 만들 수 없다."),
    "04d_tox21_neuro_assays.csv": (
        4, "04d_tox21_neuro.py", "PubChem BioAssay (assaysummary)",
        "one substance x assay x annotated target row",
        "PubChem 은 표적 단백질마다 한 행을 낸다. Summary AID 와 성분 AID 가 겹친다."),
    "04d_tox21_excluded_assays.csv": (
        4, "04d_tox21_neuro.py", "PubChem BioAssay, exclusion audit",
        "one assay excluded from the neuro filter",
        "거른 근거를 남긴 감사 기록이다. 정규식 오탐은 여기서만 보인다."),
    "04d_tox21_gaps.csv": (
        4, "04d_tox21_neuro.py", "collection gaps", "one substance with no assay",
        "기록하되 숨기지 않는다."),
    "04e_gene_species.csv": (
        4, "04e_gene_species.py", "NCBI Gene (E-utilities esummary)",
        "one NCBI GeneID resolved to symbol and species",
        "직교유전자는 종마다 다른 GeneID 다. GeneID 를 세면 표적 수가 부풀어 오른다."),
    "05_ddinter_pairs.csv": (
        5, "05_ddinter_mixture.py", "DDInter 2.0 ATC-code CSV distribution",
        "one curated drug-drug interaction with severity",
        "등급이 없는 쌍은 안전이 아니라 기록 없음이다."),
    "05_ddinter_coverage.csv": (
        5, "05_ddinter_mixture.py", "DDInter 2.0",
        "one pair with no severity record",
        "커버리지를 같이 읽어야 등급 분포를 해석할 수 있다."),
    "06_twosides_pairs.csv": (
        5, "06_twosides_signals.py", "TWOSIDES / nSides (Tatonetti lab)",
        "one drug pair x adverse event with a 2x2 table",
        "TWOSIDES 는 임계값을 넘은 쌍만 공개한다. 중앙값에 선택 바닥이 있다."),
    "06_twosides_coverage.csv": (
        5, "06_twosides_signals.py", "TWOSIDES / nSides",
        "one substance or pair coverage record",
        "빠진 쌍은 신호 없음이 아니라 공개 기준 미달이다."),
    "07_uniprot_proteins.csv": (
        4, "07_uniprot_proteins.py", "UniProtKB (reviewed/Swiss-Prot)",
        "one (gene symbol, species) resolved to a reviewed protein",
        "reviewed 기록 없음은 단백질 없음이 아니다."),
    "07_uniprot_gaps.csv": (
        4, "07_uniprot_proteins.py", "collection gaps",
        "one unresolved (symbol, species)",
        "기록하되 unreviewed 로 대체하지 않는다."),
    "08_hpa_tissue.csv": (
        4, "08_hpa_tissue.py", "Human Protein Atlas (consensus tissue RNA)",
        "one human gene with tissue nTPM values",
        "nTPM 은 mRNA 이지 단백질도 약물 작용도 아니다."),
    "08_hpa_gaps.csv": (
        4, "08_hpa_tissue.py", "collection gaps", "one gene with no HPA row",
        "요청한 열 중 HPA 가 모르는 코드는 조용히 빠진다. 돌아온 열 수를 같이 적었다."),
    "15_opentargets_endpoint.csv": (
        5, "15_opentargets_endpoint.py", "Open Targets Platform (GraphQL v4)",
        "one disease/phenotype x associated target",
        "연관 점수는 증거 합성값이지 인과가 아니다. MedDRA 와 EFO 는 다른 어휘다."),
    "15_opentargets_gaps.csv": (
        5, "15_opentargets_endpoint.py", "collection gaps",
        "one outcome term that could not be mapped",
        "이름이 정확히 일치하는 것만 매핑했다. 20개 중 13개만 성공했다."),
    "16_clinicaltrials.csv": (
        5, "16_clinicaltrials.py", "ClinicalTrials.gov API v2",
        "one registered trial x one of our substances as intervention",
        "등록 기록이지 결과가 아니다. 브랜드명/조합제 표기는 놓친다."),
    "16_clinicaltrials_combination.csv": (
        5, "16_clinicaltrials.py", "ClinicalTrials.gov API v2",
        "one trial registering two or more of our substances",
        "같은 시험에 등재되었다는 것이지 같이 투여되었다는 보장은 아니다."),
    "16_clinicaltrials_gaps.csv": (
        5, "16_clinicaltrials.py", "collection gaps",
        "one substance with no matching trial", "하한선이다."),
    "17_atc_classes.csv": (
        1, "17_atc_classes.py", "RxNav RxClass (WHO ATC)",
        "one substance x ATC class code",
        "ATC 는 용도 기준 분류지 기전 분류가 아니다. 불일치가 곧 오류는 아니다."),
    "17_atc_gaps.csv": (
        1, "17_atc_classes.py", "collection gaps",
        "one substance with no ATC record", "RxNav 는 미국 등재명 위주다."),
    "18_pdbe_structures.csv": (
        4, "18_pdbe_structures.py", "PDBe best_structures mapping",
        "one UniProt accession x PDB entry chain",
        "구조가 있다는 것은 결정화되었다는 뜻이지 약물 결합 구조라는 뜻이 아니다."),
    "18_pdbe_gaps.csv": (
        4, "18_pdbe_structures.py", "collection gaps",
        "one protein with no experimental structure",
        "막단백질은 구조를 풀기 어렵다. 구조 없음이 표적 아님이 아니다."),
    "19_geo_datasets.csv": (
        4, "19_geo_datasets.py", "NCBI GEO DataSets (E-utilities)",
        "one GEO series or dataset record",
        "검색어 일치지 처리 실험의 보장이 아니다. 건수는 상한선이다."),
    "19_geo_coverage.csv": (
        4, "19_geo_datasets.py", "NCBI GEO DataSets",
        "one substance x total GEO hit count",
        "페노바르비탈 상위는 CYP 유도 표준물질로 쓰인 결과지 연구량이 아니다."),
    "19_geo_gaps.csv": (
        4, "19_geo_datasets.py", "collection gaps",
        "one substance with no GEO record", "기록하되 숨기지 않는다."),
    "20_sider_all_effects.csv": (
        5, "20_sider_label_effects.py", "SIDER 4.1 (label-derived side effects)",
        "one drug x MedDRA PT side effect",
        "SIDER 4.1 은 2015년 배포본이라 2016년 FDA 병용 박스경고 이후 변경이 없다."),
    "20_sider_our_terms.csv": (
        5, "20_sider_label_effects.py", "SIDER 4.1",
        "one drug x one of our 20 outcome terms",
        "라벨에 없다고 부작용이 없는 것이 아니다."),
    "20_sider_coverage.csv": (
        5, "20_sider_label_effects.py", "SIDER 4.1",
        "one substance x outcome term cell, present or absent",
        "빈 칸은 안전이 아니라 라벨 미기재다."),
    "21_label_warning_hits.csv": (
        5, "21_label_combination_warnings.py", "openFDA /drug/label.json (SPL)",
        "one matched class term or named substance with a 120-char snippet",
        "문자열 일치라 부정문은 가리지 못한다. 조각을 읽어야 방향을 안다."),
    "21_label_warning_matrix.csv": (
        5, "21_label_combination_warnings.py", "openFDA /drug/label.json (SPL)",
        "one substance x which classes its label warns about",
        "경고의 유무는 위험의 크기가 아니라 규제가 주목한 시점을 반영한다."),
    "21_label_warning_gaps.csv": (
        5, "21_label_combination_warnings.py", "collection gaps",
        "one substance with no US label", "미국 미등재 물질은 라벨이 없다."),
    "22_lincs_signatures.csv": (
        4, "22_lincs_coverage.py", "SigCom LINCS (L1000 signature metadata)",
        "one L1000 signature with its cell line and tissue",
        "서명이 있다는 것과 그 맥락이 우리 질문에 쓸 수 있다는 것은 다르다."),
    "22_lincs_coverage.csv": (
        4, "22_lincs_coverage.py", "SigCom LINCS",
        "one substance x signature and cell-line counts",
        "신경계 맥락 비율을 같이 읽어야 한다."),
    "22_lincs_gaps.csv": (
        4, "22_lincs_coverage.py", "collection gaps",
        "one substance with no signature", "이름 일치라 염 형태는 놓친다."),
    "23_ice_all_endpoints.csv": (
        4, "23_ice_neuro_assays.py", "NICEATM ICE (EPA invitroDB v4.2)",
        "one chemical x assay x endpoint value",
        "체외 자료다. 세포 변화가 사람 신경독성을 뜻하지 않는다."),
    "23_ice_neuro_endpoints.csv": (
        4, "23_ice_neuro_assays.py", "NICEATM ICE (EPA invitroDB v4.2)",
        "one neuro-filtered endpoint row",
        "신경 종점은 9개 물질만 덮는다. MEA 신경망 시험은 2개뿐이다."),
    "23_ice_excluded_assays.csv": (
        4, "23_ice_neuro_assays.py", "exclusion audit",
        "one assay excluded from the neuro filter", "거른 근거를 남긴다."),
    "23_ice_gaps.csv": (
        4, "23_ice_neuro_assays.py", "collection gaps",
        "one substance with no CASRN or no ICE endpoint", "기록하되 숨기지 않는다."),
    "24_ctd_diseases_all.csv": (
        5, "24_ctd_diseases.py", "CTD chemicals-diseases (official bulk file)",
        "one chemical x disease association with its evidence grade",
        "93%가 유전자를 거친 추론이고, 직접 증거 중 일부는 therapeutic(치료)이다."),
    "24_ctd_diseases_neuro_resp.csv": (
        5, "24_ctd_diseases.py", "CTD chemicals-diseases",
        "one nervous-system or respiratory disease association",
        "therapeutic 행을 독성 근거로 읽으면 안 된다."),
    "24_ctd_gaps.csv": (
        5, "24_ctd_diseases.py", "collection gaps",
        "one substance with no CTD chemical match", "기록하되 숨기지 않는다."),
    "25_ld50_by_substance.csv": (
        5, "25_toxic_units.py", "NICEATM ICE acute oral toxicity",
        "one substance x experimental and CATMoS-predicted LD50",
        "실험값과 예측값을 섞지 않았다. 펜타닐은 6배 어긋난다."),
    "25_toxic_units_pairs.csv": (
        5, "25_toxic_units.py", "ICE LD50 + FAERS + DDInter",
        "one pair x concentration-addition predicted mixture LD50",
        "LD50 은 설치류 급성 경구 치사량이라 치료용량 호흡 억제와 다른 종점이다."),
    "01d_identity_all32.csv": (
        1, "01d_identity_all32.py", "INCB (via course workbook INCB_PubChem_대조표.xlsx)",
        "one substance x INCB identity and PubChem identifiers",
        "수업 자료 안내대로 CAS 기반 연결도 화학적 동일성을 보증하지 않는다. INCB 목록은 "
        "대한민국 현행 마약류 목록과 같지 않다."),
    "39d_dedup_screen.csv": (
        5, "39d_dedup_screen.py", "openFDA FAERS",
        "one pair x reaction cell with duplication, specificity and era gates",
        "사례 지문은 (발생국, 나이, 성별, 문헌출처) 근사다. 보수적인 방향으로 틀린다."),
    "39e_interaction_or.csv": (
        5, "39e_interaction_or.py", "openFDA FAERS",
        "one pair x reaction interaction odds ratio from a four-cell table",
        "보고 집단 안의 연관이며 처방 모집단이 아니다. 교란을 보정하지 못한다."),
    "45_published_mixtures.csv": (
        6, "45_insecticide_mixture.py", "Yoon & Tak Pest Manag Sci 2026 doi:10.1002/ps.70998",
        "one published mixture with its measured and recomputed Loewe synergy ratio",
        "집파리 감수성계통 암컷 국소처리값이다. 사람 용량이 아니다."),
    "45_insecticide_mixture_ca.csv": (
        6, "45_insecticide_mixture.py", "course workbook + published LD50",
        "one two-active combination with its concentration addition prediction",
        "제품 농도는 생체가 받은 용량이 아니다. PBO 는 살충 활성이 없어 농도가산 대상이 아니다."),
    "39_synergy_tests_all.csv": (
        5, "39_synergy_screen.py", "openFDA FAERS",
        "one pair x reaction binomial test against Bliss independence",
        "기대 비율을 상수로 두는 검정이라 p값이 낙관적이다. 선별 도구이지 효과 추정이 아니다."),
    "39_synergy_candidates.csv": (
        5, "39_synergy_screen.py", "openFDA FAERS + mechanism + label CYP",
        "one surviving synergy candidate with mechanism annotation",
        "FAERS 동시보고는 동시복용이 아니다. '후보'는 기대보다 자주 적혔다는 뜻이다."),
    "39b_synergy_negative_control.csv": (
        5, "39b_synergy_negative_control.py", "openFDA FAERS",
        "one control comparison (unrelated partner drug or unrelated reaction)",
        "대조약의 무상호작용은 약리 계열에 근거한 가정이며 문헌 확인이 아니다."),
    "26_cms_prescription_volume.csv": (
        5, "26_cms_prescription_volume.py", "CMS Medicare Part D Spending by Drug (2024)",
        "one substance x 2024 claims, beneficiaries, dosage units",
        "Part D 는 65세 이상/장애 수혜자 중심이고 주사제와 입원 투여는 잡히지 않는다."),
    "26_expected_coexposure_pairs.csv": (
        5, "26_cms_prescription_volume.py", "CMS Part D 2024 + openFDA FAERS",
        "one pair x expected co-exposure and observed co-report count",
        "두 처방량의 곱은 독립 가정 아래 기대 동시처방일 뿐 실제 병용 관측이 아니다."),
    "26_volume_tests.csv": (
        5, "26_cms_prescription_volume.py", "CMS Part D 2024 + openFDA FAERS",
        "one correlation test", "쌍 단위 검정에는 가짜 반복이 있다. 방향만 읽는다."),
    "26_cms_gaps.csv": (
        5, "26_cms_prescription_volume.py", "collection gaps",
        "one substance with no Part D record", "미국 미등재/병원용 약은 잡히지 않는다."),
    "27_europepmc_literature.csv": (
        5, "27_europepmc_literature.py", "Europe PMC REST search",
        "one publication x one class-pair/outcome cell",
        "건수는 연구 수가 아니라 단어 공기 빈도다. 주목의 지표로만 읽는다."),
    "27_europepmc_coverage.csv": (
        5, "27_europepmc_literature.py", "Europe PMC REST search",
        "one class-pair x outcome cell with its hit count and query",
        "질의문을 그대로 남겼다. 재현하려면 질의문을 읽어야 한다."),
    "27_europepmc_gaps.csv": (
        5, "27_europepmc_literature.py", "collection gaps",
        "one failed cell query", "기록하되 숨기지 않는다."),
    "28_fda_marketed_products.csv": (
        2, "28_fda_products_approvals.py", "openFDA /drug/ndc.json",
        "one substance x marketed product counts, routes, dosage forms",
        "등재 포장 단위라 제품 수가 처방량이 아니다."),
    "28_fda_approvals.csv": (
        2, "28_fda_products_approvals.py", "openFDA /drug/drugsfda.json",
        "one substance x US approval history",
        "미국 승인만 담는다. 최초 승인 연도는 신청 단위라 성분 최초 시판과 다를 수 있다."),
    "28_fda_products_gaps.csv": (
        2, "28_fda_products_approvals.py", "collection gaps",
        "one substance x endpoint with no record",
        "없음은 '미국에 없음'이지 '존재하지 않음'이 아니다."),
    "29_aopwiki_aops.csv": (
        4, "29_aopwiki_neuro.py", "AOP-Wiki XML distribution (2026-10-01)",
        "one adverse outcome pathway with neuro/respiratory key events",
        "OECD 승인 단계는 이 XML 에 스칼라로 없어 추출하지 못했다. 승인 여부로 가를 수 없다."),
    "29_aopwiki_key_events.csv": (
        4, "29_aopwiki_neuro.py", "AOP-Wiki XML distribution (2026-10-01)",
        "one key event within a filtered AOP",
        "경로는 가설의 정리이지 측정이 아니다."),
    "29_aopwiki_our_stressors.csv": (
        4, "29_aopwiki_neuro.py", "AOP-Wiki XML distribution (2026-10-01)",
        "one of our substances matched to AOP-Wiki by CASRN",
        "31종 중 페노바르비탈 1종만 맞았고 그 2개 AOP 는 간/갑상선 종양 경로다."),
    # ── glob 을 넓히자 드러난 층 30~39 와 methods 산출물 ───────────────────
    # 이 26개 파일은 디스크에 있었고 본문이 인용하고 있었는데도, 옛 glob 이
    # "0*.csv" 뿐이어서 manifest 에도 입력 검증에도 한 번도 올라오지 않았다.
    "30_individual_distributions.csv": (
        3, "30_individual.py", "openFDA FAERS 개인 보고 (03_faers_reports.parquet)",
        "one covariate stratum x reported respiratory-depression share",
        "분모가 전부 *보고* 이지 환자가 아니다. 비율은 '보고될 확률'이지 '생길 확률'이 아니다."),
    "30_individual_missingness.csv": (
        3, "30_individual.py", "same parquet",
        "one covariate x missing share",
        "체중 약 66%, 연령 약 24% 결측이고 무작위 결측이 아니다. 결측을 버리지 않고 한 수준으로 둔다."),
    "30_individual_model.csv": (
        3, "30_individual.py", "same parquet",
        "one logistic-regression coefficient",
        "관찰 보고 자료의 연관이지 인과가 아니다. 용량 정보가 없어 약동학을 적합하지 않았다."),
    "31_psych_faers_signals.csv": (
        3, "31_psychiatric.py", "openFDA /drug/event.json, 정신과 MedDRA PT",
        "one grid pair x psychiatric PT with its ROR",
        "적응증 혼란이 결정적이다. 벤조디아제핀은 불안,불면에 처방되므로 정신과 사건의 "
        "동시보고가 약의 효과인지 처방된 이유인지 이 자료로는 가를 수 없다."),
    "31_psych_pathway_membership.csv": (
        3, "31_psychiatric.py", "evidence_table.csv 의 MEMBER_OF_PATHWAY",
        "one substance x neuro/psychiatric KEGG pathway",
        "경로 멤버십은 주석이지 그 약이 그 경로를 건드린다는 증거가 아니다."),
    "32_prediction_metrics.csv": (
        3, "32_prediction.py", "openFDA FAERS 개인 보고",
        "one model (B0 metadata / B1 patient / M both) x split performance",
        "메타데이터만 쓴 B0 와 반드시 같이 읽어야 한다. M 이 B0 를 못 넘으면 '개인 특성으로 "
        "예측된다'고 말할 수 없다. 연도 기준 분할이라 무작위 분할보다 수치가 낮고 더 정직하다."),
    "32_prediction_importance.csv": (
        3, "32_prediction.py", "same",
        "one feature x importance in the full model",
        "중요도는 예측 기여지 인과 기여가 아니다."),
    "33_neuro_assay_coverage.csv": (
        3, "33_neuro_mechanism.py", "PubChem BioAssay, 측정 단위로 접은 것",
        "one drug class x assay coverage",
        "PubChem 은 표적 단백질마다 한 행을 낸다. (물질, AID) 로 접지 않으면 GABA-A 소단위 "
        "때문에 벤조 계열만 3.64배 부풀어 계열 비교가 깨진다."),
    "33_neuro_potency.csv": (
        3, "33_neuro_mechanism.py", "PubChem BioAssay",
        "one substance x target symbol x potency measurement",
        "계열 사이 역가 순위를 내지 않는다(강의 w2-2). 서로 다른 측정량은 겨루지 않는다."),
    "33_neuro_target_overlap.csv": (
        3, "33_neuro_mechanism.py", "PubChem BioAssay, 유전자 기호 기준",
        "one class pair x shared target symbols",
        "직교유전자를 GeneID 로 세면 표적이 부풀고 Jaccard 분모가 커져 중첩이 작게 나온다. "
        "기호 기준으로 세고 종 구성을 따로 적었다."),
    "34_pair_hsa.csv": (
        3, "34_class_comparison.py", "03d_class_ao_grid + 03e_single_outcomes",
        "one pair x outcome term with both singles and the HSA ratio",
        "HSA 비는 기준선이지 판정이 아니다. 자발보고에 노출 분모가 없고, 중증일수록 한 "
        "보고에 약이 많이 적힌다."),
    "34_class_summary.csv": (
        3, "34_class_comparison.py", "aggregate of 34_pair_hsa.csv",
        "one class pair x outcome group summary",
        "계열 요약은 쌍 단위 값을 모은 것이라 가짜 반복이 있다. 방향만 읽는다."),
    "34_source_agreement.csv": (
        3, "34_class_comparison.py", "34_pair_hsa + 05_ddinter_pairs",
        "one pair x FAERS signal vs curated severity",
        "DDInter 에 등급이 없는 쌍은 안전이 아니라 기록 없음이다."),
    "35_pair_all_nulls.csv": (
        3, "35_null_sensitivity.py", "같은 쌍을 네 기준선으로 다시 계산",
        "one pair x outcome x four null-model ratios",
        "ROR 은 확률이 아니므로 ROR 로 하는 Bliss 는 근거가 약하다. ror_prod 는 해석이 "
        "분명하지 않아 참고로만 싣는다."),
    "35_null_sensitivity.csv": (
        3, "35_null_sensitivity.py", "aggregate",
        "one null model x its verdict on the benzodiazepine effect",
        "기준선을 바꾸자 결과가 갈렸다(p=0.007 ~ 0.14). 그 사실 자체가 결과다."),
    "35_class_by_null.csv": (
        3, "35_null_sensitivity.py", "aggregate",
        "one class pair x null model", "같은 주의가 적용된다."),
    "36_zolpidem_sensitivity.csv": (
        3, "36_zolpidem_sensitivity.py", "35_pair_all_nulls + 17_atc_classes",
        "one zolpidem assignment x null model result",
        "ATC 는 용도 기준 분류라 불일치가 곧 우리 배정의 오류는 아니다. 다만 졸피뎀은 "
        "구조와 ATC 가 함께 벤조가 아니라고 말한다. 세 배정의 결과를 모두 남겼다."),
    "37_source_triangulation.csv": (
        3, "37_source_triangulation.py", "FAERS, DDInter, TWOSIDES, SIDER, 라벨, 시험등록",
        "one class pair x one data source's summary value",
        "자료마다 재는 것이 다르므로 한 칸에 섞어 평균내지 않는다. 빠진 칸은 '안전'이 "
        "아니라 '기록 없음'이다. 커버리지 열을 같이 읽어야 한다."),
    "38_mechanism_shared_test.csv": (
        3, "38_mixture_models.py", "04d_tox21_neuro_assays",
        "one test of whether a pair shares a measured target",
        "기전 공유를 가정하지 않고 측정값으로 정한다. 공유 표적이 없다는 것은 기전이 "
        "다르다는 증명이 아니라 공통 측정이 없다는 뜻이다."),
    "38_mixture_model_assignment.csv": (
        3, "38_mixture_models.py", "same",
        "one pair x assigned null model (concentration addition or independent action)",
        "EPA/EFSA 의 표준 구분을 따른다. 어느 쪽을 쓰느냐에 따라 '상승작용'의 정의가 달라진다."),
    "38_mixture_model_by_class.csv": (
        3, "38_mixture_models.py", "aggregate",
        "one class pair x assigned model counts", "쌍 단위 가짜 반복이 있다."),
    "39c_omega_interaction.csv": (
        3, "39c_omega_interaction.py", "openFDA FAERS",
        "one pair x reaction interaction-term estimate",
        "자발보고 기반 상호작용 항이다. 노출 분모가 없으므로 효과 추정이 아니라 선별이다."),
    "methods_scores.csv": (
        5, "20_methods.py", "evidence_table.csv 하나만 읽는다",
        "one pair x four mixture-priority methods with their inputs",
        "주장은 '어느 방법이 옳다'가 아니라 '방법을 바꾸면 순위가 바뀐다'다. 네 점수를 "
        "한 칸에 합치지 않는다."),
    "methods_agreement.csv": (
        5, "20_methods.py", "aggregate of methods_scores.csv",
        "one method pair x Kendall tau-b and top-20 overlap",
        "일치도가 낮다는 것은 방법이 서로 다른 것을 재고 있다는 뜻이지 하나가 틀렸다는 뜻이 아니다."),
    "methods_m1_sensitivity.csv": (
        5, "20_methods.py", "evidence_table.csv, 근거 등급별",
        "one evidence-grade threshold x shared-node pair count",
        "등급 C 를 받아주면 공유 쌍이 20 에서 148 로 뛴다. M1 의 숫자는 반드시 임계값과 "
        "같이 인용해야 한다(attempts_log #12)."),
    "methods_cyp_roles_used.csv": (
        5, "20_methods.py", "evidence_table.csv 의 라벨/FDA CYP 역할",
        "one drug x CYP isoform x role actually used by M3",
        "라벨에서 뽑은 19건이 전부 substrate 다. 억제제가 없으므로 약물 팔만으로는 "
        "대사 경쟁의 한쪽을 만들 수 없다. 이것이 살충제 팔을 들인 이유다."),
    # ── 2026-12-19 교차 도메인(살충제 x 신경 축) 확장 ──────────────────────
    "44_insecticide_identity.csv": (
        1, "44_insecticide_ingredients.py",
        "Insecticide_Ingredient_Combinations_Classroom.xlsx + PubChem PUG-REST",
        "one insecticide ingredient resolved to PubChem",
        "워크북 CAS 와 PubChem CAS 가 어긋나는 성분이 있다. cas_agrees 를 먼저 읽는다."),
    "44_insecticide_components.csv": (
        1, "44_insecticide_ingredients.py", "classroom workbook",
        "one ingredient slot of one product case",
        "제품 표기를 정리한 것이라 농도 단위가 섞여 있다. cleanup_note 가 무엇을 고쳤는지 적는다."),
    "44_insecticide_combinations.csv": (
        1, "44_insecticide_ingredients.py", "classroom workbook",
        "one product case pairing two ingredients",
        "한 제품에 같이 들었다는 기록이지 사람이 받은 용량이 아니다."),
    "44_insecticide_ctd.csv": (
        4, "44_insecticide_ingredients.py", "CTD",
        "one insecticide x gene or disease row",
        "쉼표가 든 질환명을 따옴표 없이 써서 disease_name 이후 모든 열이 한 칸씩 밀렸다. "
        "48_ctd_neuro_disease.csv 로 대체되었고 근거표에 들어가지 않는다."),
    "44_insecticide_aopwiki.csv": (
        4, "44_insecticide_ingredients.py", "AOP-Wiki",
        "one insecticide matched to an AOP stressor",
        "CASRN 일치만 본다. 이름만 같은 경우는 잡지 못한다."),
    "44_insecticide_ice_endpoints.csv": (
        4, "44_insecticide_ingredients.py", "NICEATM ICE",
        "one insecticide x in vitro endpoint",
        "첫 수집 때 ICE 가 응답하지 않아 머리글만 남았다. 46 이 다시 수집한다."),
    "44_insecticide_gaps.csv": (
        4, "44_insecticide_ingredients.py", "collection gaps",
        "one substance x source that returned nothing", "기록하되 숨기지 않는다."),
    "45_insecticide_assays.csv": (
        4, "45_insecticide_mechanism.py", "PubChem BioAssay (assaysummary)",
        "one assay result for one insecticide against one target gene",
        "Active 는 그 시험과 그 종에 한정된 판정이다. 비활성 행이 전체의 3분의 2다."),
    "45_insecticide_chembl.csv": (
        4, "45_insecticide_mechanism.py", "ChEMBL REST",
        "one insecticide x ChEMBL mechanism or activity record",
        "곤충/설치류 표적이 섞여 있다. organism 으로 거르지 않으면 사람 이야기가 아니다."),
    "45_insecticide_ctd_chem_gene.csv": (
        4, "45_insecticide_mechanism.py", "CTD curated chemical-gene interactions",
        "one curated insecticide-gene interaction",
        "CTD 는 deltamethrin 을 decamethrin 으로 큐레이션한다. 이름 대조 없이 조인하면 어긋난다."),
    "45_insecticide_gene_nodes.csv": (
        4, "45_insecticide_mechanism.py", "PubChem + ChEMBL + CTD, 통합",
        "one insecticide x gene claim from one database",
        "04_drug_gene_nodes.csv 와 열이 같다. 두 팔을 같은 규칙으로 비교하려고 맞췄다."),
    "45_insecticide_mech_gaps.csv": (
        4, "45_insecticide_mechanism.py", "collection gaps",
        "one substance x source with no record", "기록하되 숨기지 않는다."),
    "47_literature_mixture.csv": (
        5, "47_literature_mixture.py", "Europe PMC + PubMed",
        "one publication retrieved for one evidence axis",
        "검색 엔진이 맞혔다는 것이지 주제가 맞다는 것이 아니다. 47b 의 선별을 같이 읽는다."),
    "47_literature_counts.csv": (
        5, "47_literature_mixture.py", "Europe PMC + PubMed",
        "one query x total hit count",
        "건수는 연구 수가 아니라 단어 공기 빈도다."),
    "47_authority_documents.csv": (
        5, "47_literature_mixture.py", "EFSA, WHO, EPA 등 기관 간행물",
        "one authority publication with a resolvable identifier",
        "PMID 나 DOI 가 붙은 것만 남겼다. 출처가 불분명한 자료는 과제 규칙상 품질을 떨어뜨린다."),
    "47_literature_gaps.csv": (
        5, "47_literature_mixture.py", "collection gaps",
        "one query that returned nothing", "기록하되 숨기지 않는다."),
    "47b_literature_screened.csv": (
        5, "47b_literature_relevance.py", "47_literature_mixture.csv, 주제 선별",
        "one publication with its topic-match verdict",
        "행을 지우지 않는다. topic_match=False 는 '검색어는 맞았으나 주제가 아니다'라는 기록이다. "
        "permethrin 은 옴 치료제이기도 해서 인용수 정렬이 성병 치료지침을 1위로 올린다."),
    "47b_relevance_summary.csv": (
        5, "47b_literature_relevance.py", "aggregate of 47b_literature_screened.csv",
        "one evidence axis x match rate",
        "비율이지 품질 평가가 아니다."),
    "48_neuro_gene_reference.csv": (
        6, "48_neuro_axis.py", "CTD + Open Targets + KEGG + AOP-Wiki + UniProt",
        "one gene annotated to one neuro axis by one source",
        "기준집합 자체가 연구 편향을 탄다. 잘 연구된 유전자가 더 많이 주석된다. "
        "교차 수렴은 strict/medium/broad 세 겹으로 모두 검정한다."),
    "48_aopwiki_neuro_events.csv": (
        6, "48_neuro_axis.py", "AOP-Wiki XML",
        "one key event of one AOP, with nervous-system flag",
        "경로는 가설의 정리이지 측정이 아니다."),
    "48_ctd_neuro_disease.csv": (
        6, "48_neuro_axis.py", "CTD chemicals-diseases",
        "one substance x neuro or psychiatric disease association",
        "대부분이 유전자를 거친 추론이다. direct_evidence 가 빈 행은 큐레이션된 직접 근거가 아니다. "
        "44_insecticide_ctd.csv 의 열 밀림을 고쳐 다시 받은 파일이다."),
    "48_neuro_pathways.csv": (
        6, "48_neuro_axis.py", "KEGG + Reactome",
        "one gene x pathway membership with neuro/drug-metabolism flags",
        "주석이지 교란의 증거가 아니다."),
    "48_neuro_axis_gaps.csv": (
        6, "48_neuro_axis.py", "collection gaps",
        "one term or source that returned nothing", "기록하되 숨기지 않는다."),
    "49_crossdomain_shared_genes.csv": (
        7, "49_cross_domain_neuro.py", "derived: 04_drug_gene_nodes x 45_insecticide_gene_nodes",
        "one drug x insecticide pair with its shared neuro-gene count",
        "어느 DB 도 이 쌍을 함께 기록하지 않았다. 전부 추론이다. 2000회 치환 귀무분포와 "
        "BH FDR 을 붙였고, 연구 편향을 보정한 역빈도 가중 순위도 같이 적었다."),
    "49_neuro_specificity.csv": (
        7, "49_cross_domain_neuro.py", "derived, negative control",
        "one gene class (neuro / non_neuro) with observed and pool-expected share",
        "음성 대조다. 유전자 풀 자체가 이미 신경 쪽으로 치우쳐 있으므로 관측 비율만 보면 안 되고 "
        "풀 기준선 대비 비(enrichment)를 읽어야 한다."),
    "49_neuro_tier_sensitivity.csv": (
        7, "49_cross_domain_neuro.py", "derived, sensitivity",
        "one pair x neuro reference tier",
        "기준집합을 좁히고 넓혀도 상위 쌍이 바뀌지 않는지 보는 표다."),
    "49_cyp_bridge.csv": (
        7, "49_cross_domain_neuro.py", "derived: FDA label CYP role x CTD chemical-gene",
        "one drug x insecticide x CYP gene configuration",
        "약물 쪽 역할은 라벨 문장에서 뽑은 것이고 살충제 쪽 방향은 CTD 가 적은 것이다. "
        "설치류 CYP3A 유사유전자는 CYP3A4 가 아니므로 is_human_record 로 걸러야 한다. "
        "PBO 는 설계상 CYP 억제제인데 CTD 에는 억제 행이 없다. 기대가 아니라 기록을 적는다."),
    "49_pathway_convergence.csv": (
        7, "49_cross_domain_neuro.py", "derived: KEGG membership x both arms",
        "one pathway reached by genes from both arms",
        "같은 경로에 두 팔의 유전자가 있다는 주석이지 같은 지점을 건드린다는 측정이 아니다."),
    "49_crossdomain_summary.csv": (
        7, "49_cross_domain_neuro.py", "aggregate",
        "one headline number of the cross-domain analysis",
        "본문이 인용하는 숫자의 출처다. 손으로 옮겨 적지 않는다."),
    "49_crossdomain_gaps.csv": (
        7, "49_cross_domain_neuro.py", "analysis gaps",
        "one expected link that the data did not support",
        "기대와 다른 결과를 지우지 않고 남긴 자리다."),
    "51_aop_network_edges.csv": (
        7, "51_aop_network.py", "AOP-Wiki, 공유 key event 로 이은 무방향 그래프",
        "one undirected edge between two AOPs sharing a key event",
        "강의 w14-1 의 규칙을 그대로 쓴다. 공유 노드가 많을수록 상호작용 가능성이 크다는 "
        "해석은 연결 구조에 대한 것이지 용량에 대한 것이 아니다."),
    "51_aop_substance_links.csv": (
        7, "51_aop_network.py", "AOP-Wiki stressor(실선) + 단백질/제목 일치(점선)",
        "one substance placed on one AOP",
        "link_type=observed 만 DB 가 적어 둔 것이다. 102건 중 실선은 2건뿐이고 나머지는 "
        "분석자가 제안한 점선이다. 둘을 섞으면 그림이 거짓말을 한다."),
    "51_shared_node_pairs.csv": (
        7, "51_aop_network.py", "derived from the AOP network",
        "one substance pair with its shared key events",
        "같은 팔끼리의 쌍도 들어 있다. 교차 질문에는 pair_type=cross 만 쓴다."),
    "51_aop_network_gaps.csv": (
        7, "51_aop_network.py", "analysis gaps",
        "one substance that could not be placed on any AOP", "기록하되 숨기지 않는다."),
    "52_figures_skipped.csv": (
        7, "52_crossdomain_figures.py", "figure build log",
        "one figure that was not drawn, with the reason",
        "그림이 빠지면 조용히 비는 대신 여기에 이유가 남는다."),
}


def _read_any(path, fname):
    """빈 파일(헤더조차 없는 것)은 None 을 돌려준다. 예외로 죽지 않게 한다."""
    try:
        if fname.endswith(".parquet"):
            return pd.read_parquet(path)
        return pd.read_csv(path, encoding="utf-8-sig", low_memory=False)
    except pd.errors.EmptyDataError:
        return None


def main():
    rows = []
    for fname, (layer, script, source, unit, limit) in SPEC.items():
        p = os.path.join(DATA, fname)
        if not os.path.exists(p):
            rows.append({"layer": layer, "file": fname, "status": "NOT COLLECTED",
                         "n_rows": None, "n_cols": None, "size_kb": None,
                         "produced_by": script, "source": source,
                         "record_unit": unit, "key_limitation": limit, "mtime": ""})
            continue
        df = _read_any(p, fname)
        if df is None:
            rows.append({"layer": layer, "file": fname, "status": "EMPTY FILE",
                         "n_rows": 0, "n_cols": 0,
                         "size_kb": round(os.path.getsize(p) / 1024, 1),
                         "produced_by": script, "source": source,
                         "record_unit": unit,
                         "key_limitation": "File exists but has no header row. An "
                                           "empty CSV in a submission is a liability: "
                                           "either write a header with zero rows and "
                                           "say so, or delete the file. " + limit,
                         "mtime": ""})
            continue
        rows.append({
            "layer": layer, "file": fname, "status": "ok",
            "n_rows": len(df), "n_cols": df.shape[1],
            "size_kb": round(os.path.getsize(p) / 1024, 1),
            "produced_by": script, "source": source,
            "record_unit": unit, "key_limitation": limit,
            "mtime": time.strftime("%Y-%m-%d %H:%M",
                                   time.localtime(os.path.getmtime(p))),
        })

    # ── 디스크를 훑어 SPEC 에 없는 파일을 드러낸다 ────────────────────────
    # 첫 판은 SPEC 하드코딩 화이트리스트뿐이었고, 그래서 data/ 의 8개 파일이
    # manifest 에도 _input_validation.csv 에도 **영원히** 등장하지 않았다.
    # manifest 가 data/ 의 목록이 아니라 손으로 유지하는 별도 목록이었던 셈이다.
    # 이제 빠뜨림은 UNDOCUMENTED 로 눈에 보인다.
    # 첫 판의 glob 은 "0*.csv" 였다. 그래서 층 번호가 10 을 넘어가자마자
    # (14_, 44_, 48_ ...) 새 수집물은 UNDOCUMENTED 로도 잡히지 않고 다시
    # 보이지 않게 되었다. 같은 실수를 두 번 하지 않도록 data/ 의 csv 를
    # 전부 훑고, 분석 중간 산출물임을 뜻하는 밑줄 접두어만 뺀다.
    known = set(SPEC)
    found = sorted(
        os.path.basename(x) for x in
        glob.glob(os.path.join(DATA, "*.csv")) +
        glob.glob(os.path.join(DATA, "*.parquet"))
        if not os.path.basename(x).startswith("_"))
    for fname in found:
        if fname in known:
            continue
        p = os.path.join(DATA, fname)
        df = _read_any(p, fname)
        if df is None:
            continue
        rows.append({
            "layer": int(fname[0]) if fname[0].isdigit() else 9,
            "file": fname, "status": "UNDOCUMENTED",
            "n_rows": len(df), "n_cols": df.shape[1],
            "size_kb": round(os.path.getsize(p) / 1024, 1),
            "produced_by": "", "source": "",
            "record_unit": "", 
            "key_limitation": "This file is on disk but has no SPEC entry in "
                              "99_build_manifest.py, so its source, record unit and "
                              "limitation are unrecorded. Add a SPEC entry or delete "
                              "the file; do not cite it as evidence.",
            "mtime": time.strftime("%Y-%m-%d %H:%M",
                                   time.localtime(os.path.getmtime(p))),
        })

    man = pd.DataFrame(rows).sort_values(["layer", "file"])

    # ── 11_repair_layer3.py 가 남긴 한계 문구를 덧붙인다 ──────────────────
    patch = os.path.join(DATA, "_manifest_limitation_patch.csv")
    if os.path.exists(patch):
        pt = pd.read_csv(patch, encoding="utf-8-sig")
        for _, r in pt.iterrows():
            m = man.file == r.file
            if not m.any():
                continue
            cur = str(man.loc[m, "key_limitation"].iloc[0] or "")
            add = str(r.append_limitation)
            if add not in cur:
                man.loc[m, "key_limitation"] = (cur + " " + add).strip()
        print("한계 문구 패치 %d건 반영" % len(pt))
    out = os.path.join(DATA, "_manifest.csv")
    man.to_csv(out, index=False, encoding="utf-8-sig")
    print(man[["layer", "file", "status", "n_rows", "n_cols", "size_kb"]].to_string(index=False))
    miss = man[man.status != "ok"]
    print("\n%d / %d files collected" % (len(man) - len(miss), len(man)))
    if not miss.empty:
        print("missing: %s" % ", ".join(miss.file))
    print("wrote %s" % out)


if __name__ == "__main__":
    main()
