# -*- coding: utf-8 -*-
"""보고서에 실릴 표 T1~T5 를 만든다.

T1 은 왜 다시 만드는가
----------------------
report/tables/T1_data_sources.csv 는 손으로 쓴 표였고 **층 5 에서 멈춰** 있었다.
층 44~69 (살충제 쪽, 교차 격자, CYP 다리, 도킹) 가 통째로 빠져 있어, 교차
연구라고 해 놓고 표에는 약물 쪽만 있는 상태였다.

그리고 세는 방법 자체를 고쳤다
------------------------------
근거표의 source_db 는 44 가지지만 **서로 다른 44 개 데이터베이스가 아니다.**
openFDA 가 6 가지(동물용 이상사례, FAERS, 라벨 구획, 라벨 원문, 임상약리,
상호작용), CTD 가 5 가지, BindingDB 가 3 가지, Europe PMC / PubMed / ChEMBL 이
각 3 가지로 들어 있다. (CTD 6 / BindingDB 4 로 적혀 있었는데 틀렸다.
`startswith` 로 세면 CTD 는 5 고, "derived: FDA label role x CTD ..." 는 CTD 가
준 경로가 아니라 우리가 만든 파생이다. build_inputs.py 가 이 숫자를 근거표와
대조한다.) 같은 데이터베이스에 **다른 경로로 물은 것**이다.
"44 개 데이터베이스" 라고 쓰면 과장이므로, 아래 DB_GROUP 으로 묶어 세고 표에
경로 수를 같이 적는다. 접근 경로 하나하나는 experiment/per_file_provenance.csv 와
data/_manifest.csv 에 그대로 남아 있다.
"""

import os

import pandas as pd

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(PROJ, "data")
TAB = os.path.join(PROJ, "report", "tables")

# source_db 문자열 -> 실제 데이터베이스. 접두사로 맞춘다.
DB_GROUP = [
    ("openFDA /animalandveterinary", "openFDA (FDA CVM animal ADE)"),
    ("openFDA /drug/event", "openFDA (FAERS)"),
    ("openFDA /drug/label", "openFDA (drug labels)"),
    ("openFDA label free text", "openFDA (drug labels)"),
    ("PubChem BioAssay", "PubChem BioAssay"),
    ("PubChem PUG-REST", "PubChem PUG-REST"),
    ("CTD", "Comparative Toxicogenomics Database"),
    ("Open Targets", "Open Targets Platform"),
    ("KEGG", "KEGG"),
    ("STRING", "STRING"),
    ("ClinPGx", "ClinPGx"),
    ("ChEMBL", "ChEMBL"),
    ("BindingDB", "BindingDB"),
    ("AOP-Wiki", "AOP-Wiki"),
    ("Europe PMC", "Europe PMC"),
    ("PubMed", "PubMed"),
    ("Reactome", "Reactome"),
    ("FDA Table of Pharmacogenetic", "FDA guidance tables"),
    ("FDA Drug Development", "FDA guidance tables"),
    ("FDA, Drug Interactions", "FDA guidance tables"),
    ("INCB", "INCB Yellow/Green List"),
    ("ICE (Integrated Chemical Environment", "NICEATM ICE"),
    ("NICEATM ICE", "NICEATM ICE"),
    ("Insecticide_Ingredient_Combinations", "Course chemical list"),
    ("RCSB PDB", "RCSB PDB"),
    ("derived:", "derived in this project"),
]

# 데이터베이스 -> (무엇을 물었나, 무엇을 보탰나). 기계가 못 쓰는 칸이다.
EDITORIAL = {
    "INCB Yellow/Green List": (
        "Which substances are internationally scheduled, and under which "
        "schedule",
        "Defines the depressant side of the grid as a closed list rather than "
        "the analyst's choice"),
    "Course chemical list": (
        "Which insecticide ingredients the assignment names",
        "Defines the insecticide side of the grid"),
    "PubChem PUG-REST": (
        "Which structure belongs to each named substance",
        "InChIKey and SMILES for every grid substance, so later joins are on "
        "structure rather than on name"),
    "openFDA (drug labels)": (
        "What the approved label says about interactions, CYP role and "
        "clinical pharmacology",
        "Regulator-reviewed statements of CYP substrate role, which is what "
        "the cytochrome bridge rests on"),
    "openFDA (FAERS)": (
        "How often a depressant pair and an adverse outcome appear in the "
        "same spontaneous report",
        "Disproportionality signals and the patient covariates behind the "
        "individual-difference analysis"),
    "openFDA (FDA CVM animal ADE)": (
        "Whether veterinary reports mention insecticide and drug exposure "
        "together",
        "The only large record set in this project where both sides can "
        "appear in one report"),
    # **이 행의 접근 경로 3개 중 하나는 약물유전학 연관 표다.** 설명이
    # 상호작용 표만 말하고 있어서, 보고서가 §4.7 에서 그 표를 인용하면 T1 이
    # 그런 자료를 받은 적 없다고 말하는 꼴이 된다. 세 경로를 다 적는다.
    "FDA guidance tables": (
        "Which CYP inhibitors, inducers and substrates the FDA lists, and "
        "which drug-gene pairs it recognises as pharmacogenetic associations",
        "A regulator's own classification, used instead of the analyst's "
        "reading of the primary literature, and the bound on how far the "
        "individual-difference claim may be taken"),
    "ChEMBL": (
        "What bioactivity has been measured against each target",
        "Potency values and target identity from curated assay records"),
    "PubChem BioAssay": (
        "Which assays tested each substance, and whether the result was "
        "active",
        "Assay-level coverage, which is what makes the absence argument in "
        "the negative-results section measurable"),
    "BindingDB": (
        "What binding affinities are measured for each target",
        "The measured CYP3A4 affinity for both a depressant and the "
        "insecticide synergist, independent of ChEMBL"),
    "Comparative Toxicogenomics Database": (
        "Which chemical-gene and chemical-disease interactions are curated",
        "The insecticide side's gene sets, which have no label equivalent"),
    "Open Targets Platform": (
        "Which genes are associated with neurological and psychiatric disease",
        "The disease anchor that makes a shared gene relevant rather than "
        "merely shared"),
    "STRING": (
        "Which proteins interact with the shared genes",
        "Network proximity, used to test whether shared genes sit together "
        "or apart"),
    "KEGG": (
        "Which pathways contain the shared genes",
        "Pathway membership for both sides, used for the convergence test"),
    "Reactome": (
        "Which reactions contain the shared genes",
        "A second, independently curated pathway source"),
    "ClinPGx": (
        "Which variants change the response to these drugs",
        "The pharmacogenetic basis of individual differences"),
    "AOP-Wiki": (
        "Which adverse outcome pathways share key events",
        "The level at which the two sides actually converge, which is the "
        "adverse outcome rather than the target"),
    "NICEATM ICE": (
        "What in-vitro neurotoxicity endpoints exist for the insecticides",
        "Measured neuroactivity concentrations, the input to concentration "
        "addition"),
    "Europe PMC": (
        "Which papers report a measured interaction between the two sides",
        "The measured-synergy screen and the mammalian pharmacokinetic "
        "records"),
    "PubMed": (
        "Which papers describe these substances together",
        "A second literature index, used to check what Europe PMC missed"),
    "RCSB PDB": (
        "What the experimental structure of CYP3A4 with a bound depressant "
        "looks like",
        "The crystal pose that the docking was validated against, and failed "
        "to reproduce"),
    "derived in this project": (
        "Questions no single database answers, built by joining the above",
        "The cross grid, the cytochrome bridge and the AOP network; every "
        "row names the files it came from"),
}


def norm(s):
    s = str(s)
    for prefix, name in DB_GROUP:
        if s.startswith(prefix):
            return name
    return s


def rd(name, base=DATA, **kw):
    p = os.path.join(base, name)
    if not os.path.exists(p):
        return None
    return pd.read_csv(p, encoding="utf-8-sig", low_memory=False, **kw)


# ── T1 ───────────────────────────────────────────────────────────────────
def t1_data_sources():
    ev = rd("evidence_table.csv",
            usecols=["source_db", "relation", "evidence_grade",
                     "exclusion_reason", "arm"])
    man = rd("_manifest.csv")
    if ev is None:
        print("  T1 건너뜀")
        return
    ev["database"] = ev.source_db.map(norm)
    ev["usable"] = ev.exclusion_reason.isna()

    rows = []
    for db, g in ev.groupby("database"):
        arms = sorted(a for a in g.arm.dropna().astype(str).unique() if a)
        asked, gave = EDITORIAL.get(db, ("", ""))
        rows.append({
            "database": db,
            "access routes": g.source_db.nunique(),
            "question it answered": asked,
            "records": len(g),
            "usable records": int(g.usable.sum()),
            "relation types": g.relation.nunique(),
            "sides it covers": ", ".join(arms) if arms else "both",
            "what it contributes": gave,
        })
    # 도킹은 근거표에 넣지 않았다 - 예측이지 측정이 아니기 때문이다. 그래도
    # 쓴 데이터베이스이므로 표에는 적고, 근거표에 없다는 것을 칸에 밝힌다.
    dk = rd("69_docking_cyp3a4.csv")
    if dk is not None and len(dk):
        asked, gave = EDITORIAL["RCSB PDB"]
        rows.append({
            "database": "RCSB PDB",
            "access routes": 1,
            "question it answered": asked,
            "records": 0,
            "usable records": 0,
            "relation types": 0,
            "sides it covers": "both",
            "what it contributes": gave + ". Not in the evidence table: a "
                                  "docked pose is a prediction, and the "
                                  "redocking validation failed. Kept in "
                                  "data/69_docking_cyp3a4.csv instead",
        })

    t = pd.DataFrame(rows).sort_values("records", ascending=False)

    os.makedirs(TAB, exist_ok=True)
    t.to_csv(os.path.join(TAB, "T1_data_sources.csv"), index=False,
             encoding="utf-8-sig")
    missing = [r["database"] for _, r in t.iterrows()
               if not r["question it answered"]]
    print("  T1_data_sources.csv  %d 데이터베이스 / source_db 문자열 %d 가지"
          % (len(t), ev.source_db.nunique()))
    print("     기록 %s행 중 사용가능 %s행"
          % (format(len(ev), ","), format(int(ev.usable.sum()), ",")))
    if missing:
        print("     [설명문 비어 있음] %s" % ", ".join(missing))
    if man is not None:
        print("     (참고) 수집 파일 %d개, 총 %s행"
              % (len(man), format(int(man.n_rows.sum()), ",")))


# ── T3 ───────────────────────────────────────────────────────────────────
def t3_null_models():
    """영모형마다 무엇을 요구하고, 우리 데이터로 계산되는지."""
    rows = [
        {"null model": "Loewe additivity / concentration addition",
         "what it assumes": "Same adverse effect; one substance acts as a "
                            "dilution of the other",
         "what it needs": "A potency threshold for each substance on a common "
                          "endpoint",
         "computable here": "yes",
         "where": "Section 4.5, Figure 13",
         "why or why not": "NICEATM ICE gives a neuroactivity concentration "
                           "for insecticides on one assay family, so toxic "
                           "units can be summed. This is the regulatory "
                           "default of EPA, WHO-IPCS and EFSA for substances "
                           "causing the same adverse effect."},
        {"null model": "Bliss independence",
         "what it assumes": "Independent action; effects multiply as "
                            "probabilities",
         "what it needs": "A full concentration-response curve, including the "
                          "slope, for each substance",
         "computable here": "no",
         "where": "stated as a limitation",
         "why or why not": "The ICE records give threshold concentrations, "
                           "not curves. A slope cannot be recovered from a "
                           "threshold, so Bliss cannot be evaluated without "
                           "inventing the missing parameter."},
        {"null model": "Highest single agent",
         "what it assumes": "The mixture does no more than its strongest "
                            "component",
         "what it needs": "A comparable effect size per substance",
         "computable here": "partly",
         "where": "stated as a limitation",
         "why or why not": "Thresholds can be ranked, but the two sides are "
                           "measured on different endpoints, so a shared "
                           "effect scale does not exist for most pairs."},
        {"null model": "Multiplicative reporting odds ratio",
         "what it assumes": "Reporting of a pair is the product of the two "
                            "single-substance reporting rates",
         "what it needs": "Spontaneous reports naming both substances",
         "computable here": "no for cross pairs",
         "where": "Section 4.6",
         "why or why not": "FAERS collects drug reports; household "
                           "insecticide ingredients are not drug products, so "
                           "cross pairs have no reports to count. This is an "
                           "absence in the collection system, not evidence of "
                           "no interaction."},
    ]
    t = pd.DataFrame(rows)
    t.to_csv(os.path.join(TAB, "T3_null_models.csv"), index=False,
             encoding="utf-8-sig")
    print("  T3_null_models.csv   %d 영모형 (계산 가능 %d)"
          % (len(t), int((t["computable here"] == "yes").sum())))


# ── T5 ───────────────────────────────────────────────────────────────────
def t5_prediction():
    m = rd("32_prediction_metrics.csv")
    if m is None:
        print("  T5 건너뜀")
        return
    t = m.copy()
    t.to_csv(os.path.join(TAB, "T5_prediction_models.csv"), index=False,
             encoding="utf-8-sig")
    print("  T5_prediction_models.csv  %d 모형, 열 %s"
          % (len(t), ", ".join(list(t.columns)[:7])))


# ── T4 ───────────────────────────────────────────────────────────────────
def t4_combination():
    """지목 조합의 근거와 반대 근거를 나란히 둔다.

    과제 필수 항목은 "최종 조합과 왜 시너지가 그럴듯한가" 다. 근거만 늘어놓으면
    주장이 되고, 반대 근거를 같은 표에 두어야 논증이 된다. claim_id 로 주장
    등록부에 묶어 두므로, 보고서를 쓰는 쪽이 출처를 되짚을 수 있다.
    """
    rows = [
        # ── 조합을 떠받치는 쪽 ──────────────────────────────────────────
        {"direction": "supports", "link": "Structure",
         "statement": "Piperonyl butoxide carries a methylenedioxyphenyl "
                      "(benzodioxole) group, the substructure that defines "
                      "this class of cytochrome inhibitor",
         "rests on": "RDKit substructure match on the PubChem structure, 9 "
                     "atoms matched",
         "claim": "CL118",
         "how strong": "structural fact, not an inference"},
        {"direction": "supports", "link": "Mechanism",
         "statement": "That group coordinates the heme iron of cytochrome "
                      "P450 and forms a metabolite-intermediate complex, "
                      "which inactivates the enzyme",
         "rests on": "PMID 789067, Environmental Health Perspectives 1976, "
                     "the 455 nm complex",
         "claim": "-",
         "how strong": "established mechanism, reported by others, not "
                       "measured here"},
        {"direction": "supports", "link": "Measured potency",
         "statement": "The inhibition of human CYP3A4 by piperonyl butoxide "
                      "is measured, at IC50 3,000 nM",
         "rests on": "BindingDB, InChIKey-exact, two deposited records",
         "claim": "CL085, CL099",
         "how strong": "measurement by others on human enzyme"},
        {"direction": "supports", "link": "Shared target, measured",
         "statement": "Both sides have a measured affinity for the same human "
                      "enzyme: midazolam as well as piperonyl butoxide",
         "rests on": "BindingDB UniProt P08684, five midazolam records and "
                     "two PBO records, all InChIKey-exact",
         "claim": "-",
         "how strong": "measurement by others, different laboratories, same "
                       "target"},
        {"direction": "supports", "link": "Partners",
         "statement": "Nine grid depressants are labelled CYP3A substrates by "
                      "the regulator, so the enzyme PBO inhibits is the one "
                      "that clears them",
         "rests on": "FDA label role joined to CTD chemical-gene, 437 records",
         "claim": "CL086",
         "how strong": "regulator's own classification"},
        {"direction": "supports", "link": "Operates in mammals",
         "statement": "Co-administered piperonyl butoxide changes the "
                      "pharmacokinetics of co-dosed drugs in mammals, "
                      "including a raised brain concentration",
         "rests on": "Four papers, every sentence hand-audited; four verdicts "
                     "ok of seven",
         "claim": "CL120",
         "how strong": "measurement by others, but in mice and sheep, not "
                       "human"},
        {"direction": "supports", "link": "Docking orientation",
         "statement": "Docking places the benzodioxole closest to the heme "
                      "iron in 8 of 9 poses, median 3.41 A, and PBO shares 6 "
                      "of the crystal midazolam's 10 contact residues",
         "rests on": "gnina v1.3.3 against PDB 5TE8",
         "claim": "CL125, CL126",
         "how strong": "prediction, and the pose validation failed; read as "
                       "orientation only"},
        {"direction": "supports", "link": "Outcome in common",
         "statement": "Both sides are linked to adverse outcome pathways that "
                      "share nervous-system key events, which is the level at "
                      "which dose addition is the regulatory default",
         "rests on": "AOP-Wiki, 102 substance links and the shared key events",
         "claim": "CL119",
         "how strong": "curated pathway annotation, not a measurement of the "
                       "mixture"},
        # ── 조합을 깎는 쪽 ──────────────────────────────────────────────
        {"direction": "counters", "link": "No mixture measurement",
         "statement": "No record anywhere in this project measures piperonyl "
                      "butoxide together with any grid depressant. The "
                      "combination is assembled, never observed",
         "rests on": "The measured-synergy screen over 5,007 retrieved "
                     "papers; is_grid_drug is zero in the pharmacokinetic "
                     "layer",
         "claim": "CL122",
         "how strong": "this is the decisive limitation"},
        {"direction": "counters", "link": "Potency records not independent",
         "statement": "The two deposited IC50 values for piperonyl butoxide "
                      "are identical, so they are one measurement cited "
                      "twice rather than two agreeing measurements",
         "rests on": "BindingDB deposition identifiers",
         "claim": "CL100",
         "how strong": "weakens the potency evidence"},
        {"direction": "counters", "link": "Regulator declined to quantify",
         "statement": "EPA did not quantify a human pharmacokinetic "
                      "interaction for piperonyl butoxide in its "
                      "re-registration decision",
         "rests on": "EPA RED 2006",
         "claim": "CL112",
         "how strong": "the body with the most data chose not to state the "
                       "effect"},
        {"direction": "counters", "link": "Direction of the gene records",
         "statement": "The curated chemical-gene records for pyrethroids "
                      "describe induction of cytochromes, not inhibition, so "
                      "the gene layer does not support the inhibition story",
         "rests on": "CTD curated chemical-gene interactions",
         "claim": "CL087",
         "how strong": "points the opposite way at the gene level"},
        {"direction": "counters", "link": "No exposure level",
         "statement": "The sentence that matters clinically, how much of each "
                      "substance a person carries at the same time, cannot be "
                      "written from these sources",
         "rests on": "NHANES gives urinary metabolites, not parent "
                     "concentrations at a target site",
         "claim": "CL108",
         "how strong": "blocks the step from plausible to predicted"},
        {"direction": "counters", "link": "Docking validation failed",
         "statement": "Redocking midazolam into its own crystal structure did "
                      "not reproduce the crystal pose, best RMSD 3.54 A "
                      "against the 2.0 A convention",
         "rests on": "gnina against PDB 5TE8; CNN rescoring made the top pose "
                     "worse",
         "claim": "CL124",
         "how strong": "no pose geometry from this layer is reliable"},
        {"direction": "counters", "link": "Only one pair is measured",
         "statement": "Of the nine nominated partners, only midazolam has a "
                      "measured CYP3A4 affinity, and its values span 62 to "
                      "8,100 nM, a 130-fold spread",
         "rests on": "BindingDB records for P08684",
         "claim": "-",
         "how strong": "the measured shared-target result covers one pair, "
                       "not nine"},
    ]
    t = pd.DataFrame(rows)
    t.to_csv(os.path.join(TAB, "T4_combination_evidence.csv"), index=False,
             encoding="utf-8-sig")
    n_s = int((t.direction == "supports").sum())
    n_c = int((t.direction == "counters").sum())
    print("  T4_combination_evidence.csv  근거 %d / 반대 근거 %d" % (n_s, n_c))


# ── T6 ────────────────────────────────────────────────────────
# 소유자: "데이터 파트에서는 꼭 데이터 수집한 출처, 방법과 규모를 적어야 함
#  그렇다고 막 나열하지말고 욬만하면 table로 해결하기".
# 질의해서 행을 받았지만 보고서가 주장을 기대지 않는 DB 열 곳은 T1 에도
# 근거표에도 없어서, 본문 192단어 목록이 배점 1 에서 이것들이 점수를 받는
# 유일한 자리였다. 그 목록을 표로 옮긴다. 숫자는 수집 파일에서 직접 센다.
T6_ROWS = [
    ("DDInter", "05_ddinter_pairs.csv",
     "Curated drug-drug interaction pairs among the grid drugs", "interaction pairs"),
    ("TWOSIDES", "06_twosides_coverage.csv",
     "Whether each depressant appears in post-marketing interaction signals", "depressants matched"),
    ("SIDER 4.1", "20_sider_coverage.csv",
     "Side effects printed on the drugs' own labels", "label side-effect rows"),
    ("SigCom LINCS", "22_lincs_coverage.csv",
     "Transcriptional signatures recorded for each depressant", "depressants with signatures"),
    ("NCBI GEO", "19_geo_coverage.csv",
     "Expression series mentioning each depressant", "depressants covered"),
    ("ClinicalTrials.gov", "16_clinicaltrials.csv",
     "Registered trials naming a depressant", "registrations"),
    ("ClinicalTrials.gov (multi-substance)", "16_clinicaltrials_combination.csv",
     "Trials registering more than one grid substance", "multi-substance trials"),
    ("WHO ATC via RxNav", "17_atc_classes.csv",
     "Anatomical-therapeutic-chemical class of each depressant", "class assignments"),
    ("UniProt", "07_uniprot_proteins.csv",
     "Reviewed human protein entries for the shared genes", "reviewed proteins"),
    ("Human Protein Atlas", "08_hpa_tissue.csv",
     "Consensus tissue RNA for the shared genes", "genes with tissue RNA"),
    ("PDBe", "18_pdbe_structures.csv",
     "Experimentally solved structures for the shared proteins", "structures"),
]


def t6_queried_no_claim():
    rows = []
    for db, fn, asked, unit in T6_ROWS:
        d = rd(fn)
        if d is None:
            print("  T6: %s 없음" % fn)
            return
        rows.append({"database": db, "what it was queried for": asked,
                     "scale retrieved": "%s %s" % (format(len(d), ","), unit),
                     "collected file": fn})
    t = pd.DataFrame(rows)
    t.to_csv(os.path.join(TAB, "T6_queried_no_claim.csv"), index=False,
             encoding="utf-8-sig")
    print("  T6_queried_no_claim.csv  %d 데이터베이스" % len(t))


def main():
    t1_data_sources()
    t3_null_models()
    t4_combination()
    t5_prediction()
    t6_queried_no_claim()


if __name__ == "__main__":
    main()
