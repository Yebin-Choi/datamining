# -*- coding: utf-8 -*-
"""보고서 본문용 짧은 표 T1~T6 을 report/tables/ 의 전체 표에서 다시 만든다.

report/tables_display/ 의 표는 보고서에 실리는 **짧은 판**이고,
report/tables/ 에는 **전체 표**가 있다. 렌더러(70_render_report.py)는 같은 이름의
짧은 표가 있으면 그것을 먼저 쓴다.

짧은 판은 손으로 줄인 글이라 규칙만으로는 못 만든다. 그래서 이 스크립트는
  * 열 선택, 머리글, 행 순서, 숫자 서식은 전체 표에서 규칙으로 뽑고
  * 손으로 줄인 문구는 아래 *_SHORT 매핑에 그대로 둔다. 문구를 바꾸려면 여기를
    고치고 다시 돌린다. 매핑에 없는 행이 전체 표에 생기면 조용히 넘기지 않고
    멈춘다.
"""

import csv
import os

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FULL = os.path.join(PROJ, "report", "tables")
DISP = os.path.join(PROJ, "report", "tables_display")


def read(name):
    with open(os.path.join(FULL, name + ".csv"), encoding="utf-8-sig",
              newline="") as fh:
        return list(csv.DictReader(fh))


def write(name, header, rows):
    os.makedirs(DISP, exist_ok=True)
    with open(os.path.join(DISP, name + ".csv"), "w", encoding="utf-8-sig",
              newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    print("  %-26s %2d 행" % (name, len(rows)))


def need(table, key, name):
    if key not in table:
        raise SystemExit("%s: 짧은 판 문구가 없는 행 %r - 매핑에 추가한다" % (name, key))
    return table[key]


# ── T1  전체 표의 database 열 -> (자료 종류, 표기 이름, 짧은 설명).
# 순서가 곧 짧은 판의 행 순서다. 여기에 없는 행(과정 내 파생 층, 강의 제공
# 화학물질 목록, INCB 목록)은 짧은 판에서 빠진다.
T1_SHORT = [
    ("openFDA (FDA CVM animal ADE)", "Adverse events", "openFDA (FDA CVM animal ADE)", "Veterinary reports naming both arms"),
    ("openFDA (FAERS)", "Adverse events", "openFDA (FAERS)", "Depressant pairs and outcomes per report"),
    ("PubChem BioAssay", "Assays", "PubChem BioAssay", "Which assays were run, and outcome"),
    ("NICEATM ICE", "Assays", "NICEATM ICE", "In-vitro neurotoxicity endpoints"),
    ("ChEMBL", "Bioactivity", "ChEMBL", "Measured activity against each target"),
    ("BindingDB", "Bioactivity", "BindingDB", "Measured binding affinities"),
    ("Comparative Toxicogenomics Database", "Chemical-gene", "CTD", "Curated chemical-gene, disease links"),
    ("Open Targets Platform", "Genes", "Open Targets Platform", "Genes tied to neurological, psychiatric disease"),
    ("Europe PMC", "Literature", "Europe PMC", "Papers reporting measured interactions"),
    ("PubMed", "Literature", "PubMed", "Papers describing these substances together"),
    ("KEGG", "Pathways", "KEGG", "Pathways containing the shared genes"),
    ("AOP-Wiki", "Pathways", "AOP-Wiki", "Shared adverse-outcome key events"),
    ("Reactome", "Pathways", "Reactome", "Reactions containing the shared genes"),
    ("ClinPGx", "Pharmacogenetics", "ClinPGx", "Variants that change drug response"),
    ("STRING", "Proteins", "STRING", "Protein interactions among shared genes"),
    ("FDA guidance tables", "Regulatory", "FDA guidance tables", "CYP inhibitors, substrates, pharmacogenetic pairs"),
    ("openFDA (drug labels)", "Regulatory", "openFDA (drug labels)", "Label text on interactions, CYP role"),
    ("PubChem PUG-REST", "Structure", "PubChem PUG-REST", "Structure for each named substance"),
    ("RCSB PDB", "Structure", "RCSB PDB", "CYP3A4 crystal structure with bound drug"),
    # INCB 목록은 2026-12-21 에 다시 넣었다. 본문과 초록이 세는 외부 자료원
    # 20 개에 이 목록이 들어 있는데 짧은 판에만 빠져 있어서, 표를 세어 본
    # 사람에게는 19 개로 보였다. 세는 수와 보이는 표가 어긋나면 안 된다.
    ("INCB Yellow/Green List", "Substance list", "INCB Yellow/Green List",
     "Which substances are internationally scheduled"),
]

# ── T3  null model -> (표기 이름, 가정, 이유)
T3_SHORT = {
    "Loewe additivity / concentration addition": ("Concentration addition", "One substance dilutes the other", "Thresholds exist for both arms (regulatory default)"),
    "Bliss independence": ("Bliss independence", "Effects multiply as probabilities", "ICE reports thresholds, no dose-response slope"),
    "Highest single agent": ("Highest single agent", "Mixture no stronger than best component", "Two sides share no effect scale"),
    "Multiplicative reporting odds ratio": ("Multiplicative reporting odds ratio", "Pair rate = product of single rates", "Insecticides have no drug reports to count"),
}

# ── T4  link -> (표기 링크, 진술, 강도)
T4_SHORT = {
    "Structure": ("Structure", "PBO carries the methylenedioxyphenyl group of CYP inhibitors", "Structural fact"),
    "Mechanism": ("Mechanism", "That group binds heme iron and inactivates P450", "Reported by others"),
    "Measured potency": ("Potency", "PBO inhibits human CYP3A4, IC50 3,000 nM", "Measured by others"),
    "Shared target, measured": ("Shared target", "Midazolam and PBO both bind CYP3A4 (BindingDB)", "Measured, different labs"),
    "Partners": ("Partners", "9 grid drugs are labelled CYP3A substrates", "Regulator's classification"),
    "Operates in mammals": ("Mammals", "PBO raises co-dosed drug exposure in mice and sheep", "Measured by others, not human"),
    "Docking orientation": ("Docking", "Benzodioxole nearest heme in 8 of 9 poses; 6 of 10 contacts shared", "Prediction, orientation only"),
    "Outcome in common": ("Outcome", "434 of 1,150 shared key events are nervous-system events", "Curated, not measured"),
    "No mixture measurement": ("No mixture data", "No record measures PBO with any grid depressant", "Decisive limitation"),
    "Potency records not independent": ("Not independent", "The four PBO IC50 records are one measurement deposited four times", "Weakens potency"),
    "Regulator declined to quantify": ("Regulator", "EPA declined to quantify a human PBO interaction", "Exposure grounds"),
    "Direction of the gene records": ("Gene records", "No curated bridge row records blocking; 3 of 20 record induction", "No support for blocking"),
    "No exposure level": ("No exposure", "No human PBO concentration or unbound fraction", "Blocks plausible to predicted"),
    "Docking validation failed": ("Docking", "Redocking midazolam failed: 3.54 Å against 2.0 Å", "No pose geometry usable"),
    "Only one pair is measured": ("One pair only", "Only midazolam has CYP3A4 affinity, 62 to 8,100 nM", "Covers 1 pair of 9"),
}
T4_SIDE = {"supports": "For", "counters": "Against"}

# ── T5  model -> 표기 이름
T5_SHORT = {
    "B0_report_metadata_only": "Report metadata only",
    "B1_patient_covariates_only": "Patient covariates only",
    "M_both": "Both",
}


# 열 "records"(조회로 받은 행 수)를 "Records"로 쓴다. 쓸 수 있는 행 수("usable
# records")는 걸러낸 뒤의 수라 "받은 수"가 아니어서 쓰지 않는다.
# 행이 아니라 구조 파일을 받은 데이터베이스는 0 을 찍으면 "아무것도 못 받음"으로
# 읽히므로 숫자 대신 이 낱말을 둔다. 전체 표의 값이 0 이 아니게 되면 멈춘다.
T1_NO_COUNT = {"RCSB PDB": "Structure"}


def t1():
    full = {r["database"]: r for r in read("T1_data_sources")}
    rows = []
    for key, kind, name, answered in T1_SHORT:
        r = need(full, key, "T1")
        if key in T1_NO_COUNT:
            if int(r["records"]) != 0:
                raise SystemExit("T1: %s 의 records 가 0 이 아니다 - T1_NO_COUNT 를 고친다" % key)
            count = T1_NO_COUNT[key]
        else:
            count = "{:,}".format(int(r["records"]))
        rows.append([kind, name, r["access routes"], count, answered])
    write("T1_data_sources",
          ["Data type", "Database", "Routes", "Records", "What it answered"], rows)


def t2():
    # 전체 표에서 detail 열만 뺀다. 행은 그대로.
    rows = [[r["check_family"], r["check"], r["verdict"]]
            for r in read("T2_verification")]
    write("T2_verification", ["Check family", "Check", "Verdict"], rows)


def t3():
    rows = []
    for r in read("T3_null_models"):
        name, assumes, reason = need(T3_SHORT, r["null model"], "T3")
        # "no for cross pairs" 처럼 뒤에 붙은 말은 버리고 첫 낱말만 쓴다.
        yes = r["computable here"].split()[0].capitalize()
        rows.append([name, assumes, yes, reason])
    write("T3_null_models", ["Null model", "Assumes", "Computable here?", "Reason"], rows)


def t4():
    rows = []
    for r in read("T4_combination_evidence"):
        link, statement, strength = need(T4_SHORT, r["link"], "T4")
        rows.append([T4_SIDE[r["direction"]], link, statement, strength])
    write("T4_combination_evidence", ["", "Link", "Statement", "Strength"], rows)


def t5():
    rows = []
    for r in read("T5_prediction_models"):
        rows.append([need(T5_SHORT, r["model"], "T5"), r["n_features"],
                     r["roc_auc"], r["average_precision"],
                     r["ap_over_base_rate"] + "x"])
    write("T5_prediction_models",
          ["Feature set", "Features", "ROC AUC", "Average precision",
           "Lift over base rate"], rows)


def t6():
    rows = [[r["database"], r["what it was queried for"], r["scale retrieved"]]
            for r in read("T6_queried_no_claim")]
    write("T6_queried_no_claim", ["Database", "Queried for", "Scale retrieved"], rows)


def main():
    print("짧은 표 -> %s" % DISP)
    for fn in (t1, t2, t3, t4, t5, t6):
        fn()


if __name__ == "__main__":
    main()
