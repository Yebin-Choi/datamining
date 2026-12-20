# -*- coding: utf-8 -*-
"""
67: 두 팔은 '어느 수준에서' 수렴하는가.

주장 ②(유전자 수렴)를 측정 기반으로 다시 세우려다 나온 결론은 **다시 세울 게
아니라 다시 말해야 한다** 는 것이었다.

49 가 낸 공유 유전자 110종을 보면 ADORA/ADRB/CHRM/DRD/HTR/OPR/SLC6/ESR/CYP 다.
이것은 기전이 아니라 **상업용 off-target 안전성약리 패널의 목록**이다. 두 팔이
그 위에서 겹치는 것은 두 팔이 같은 패널에 올려졌기 때문이지 같은 생물학을
공유하기 때문이 아닐 수 있다. 이 레이어는 그 가설을 세 가지로 검정한다.

  (1) 각 팔의 **기전을 정의하는** 유전자족이 겹치는가.
      - 약물 팔: GABA-A 수용체 아단위(GABR*)
      - 살충제 팔: 전압개폐 나트륨채널(SCN*)
  (2) 공유 유전자를 적어 둔 DB 가 양쪽 팔에서 같은가(= 패널 출처 공유).
  (3) 두 팔이 구조적으로 닮았는가(66 의 결과를 끌어와 대조).

결론이 음성이어도 그것이 결과다. 이 프로젝트의 혼합 독성 주장은 표적 공유가
아니라 **같은 유해영향** 위에 서 있고, 그것이 58 이 농도가산을 쓰는 이유이자
EFSA 가 서로 다른 MoA 에 농도가산을 권고하는 근거와 같은 자리다(65 레이어).
"""
import os
import re
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
TODAY = "2026-12-19"

FAMILIES = [
    ("GABR", r"^GABR", "GABA-A 수용체 아단위",
     "drug", "벤조디아제핀이 양성 알로스테릭 조절을 하는 수용체 복합체"),
    ("SCN", r"^SCN\d", "전압개폐 나트륨채널 알파/베타 아단위",
     "insecticide", "피레트로이드가 불활성화를 지연시키는 채널"),
    ("CYP", r"^CYP\d", "사이토크롬 P450",
     "both", "두 팔이 만나는 대사 다리이며 PBO 의 표적"),
    ("CHRN", r"^CHRN", "니코틴성 아세틸콜린 수용체",
     "neither", "대조용. 어느 팔의 주 기전도 아니다"),
]

LIMIT = ("Gene membership here is membership in this project's own arm node "
         "files, which are themselves assembled from what the queried "
         "databases record. A family being absent from an arm means no "
         "retrieved record named it for that arm, not that the substance does "
         "not interact with it. In particular, absence of a family that is not "
         "on a common screening panel may reflect what was screened rather "
         "than what is true.")


def rd(name):
    p = os.path.join(DATA, name)
    if not os.path.exists(p):
        sys.exit("없음: %s" % p)
    return pd.read_csv(p, encoding="utf-8-sig", low_memory=False)


def main():
    shared_tbl = rd("49_crossdomain_shared_genes.csv")
    ins = rd("45_insecticide_gene_nodes.csv")
    drg = rd("04_drug_gene_nodes.csv")

    shared = set()
    for v in shared_tbl.shared_symbols.dropna():
        shared |= {g for g in str(v).split(";") if g}

    gi = set(ins.gene_symbol.astype(str))
    gd = set(drg.gene_symbol.astype(str))

    # ── (1) 기전 유전자족이 겹치는가 ──────────────────────────────────
    frows = []
    for key, pat, label, belongs, why in FAMILIES:
        rx = re.compile(pat)
        di = {g for g in gd if rx.match(g)}
        ii = {g for g in gi if rx.match(g)}
        sh = {g for g in shared if rx.match(g)}
        frows.append({
            "gene_family": key, "family_label": label,
            "which_arm_this_family_defines": belongs,
            "why_this_family_matters": why,
            "n_in_drug_arm": len(di), "n_in_insecticide_arm": len(ii),
            "n_in_both_arms": len(di & ii),
            "n_appearing_in_any_shared_set": len(sh),
            "drug_arm_members": ";".join(sorted(di)),
            "insecticide_arm_members": ";".join(sorted(ii)),
            "shared_members": ";".join(sorted(sh)),
            "verdict": ("the two arms do NOT meet on this family"
                        if not (di & ii) else
                        "the two arms meet on this family"),
            "source_db": ("derived from 04_drug_gene_nodes.csv + "
                          "45_insecticide_gene_nodes.csv + "
                          "49_crossdomain_shared_genes.csv"),
            "source_url": "", "retrieved_date": TODAY, "limitation": LIMIT,
        })

    # ── (2) 공유 유전자의 출처 DB 가 양쪽에서 같은가 ─────────────────
    prows = []
    for arm, df in (("drug", drg), ("insecticide", ins)):
        sub = df[df.gene_symbol.isin(shared)]
        tot = len(sub)
        for db, n in sub.source_db.value_counts().items():
            prows.append({
                "arm": arm, "source_db_of_shared_records": str(db),
                "n_records": int(n), "n_records_in_arm_total": tot,
                "share_of_arm_records": round(n / tot, 4) if tot else 0.0,
                "source_db": "derived from the two arm node files",
                "source_url": "", "retrieved_date": TODAY,
                "limitation": (
                    "Counts records, not genes: one gene may be named by "
                    "several records in one database. A database appearing on "
                    "both sides means it supplied records for both arms, which "
                    "is consistent with a shared screening panel but does not "
                    "by itself prove the same assay was used."),
            })
    pdf = pd.DataFrame(prows)
    both = (set(pdf[pdf.arm == "drug"].source_db_of_shared_records)
            & set(pdf[pdf.arm == "insecticide"].source_db_of_shared_records))

    # ── (3) 구조 대조 ────────────────────────────────────────────────
    sim_max = sim_med = float("nan")
    simp = os.path.join(DATA, "66_pairwise_similarity.csv")
    if os.path.exists(simp):
        sim = pd.read_csv(simp, encoding="utf-8-sig")
        cd = sim[sim.pair_type == "cross_domain"]
        if len(cd):
            sim_max = float(cd.tanimoto_morgan2_2048.max())
            sim_med = float(cd.tanimoto_morgan2_2048.median())

    # ── 결론 표 ──────────────────────────────────────────────────────
    gabr_d = len([g for g in gd if g.startswith("GABR")])
    gabr_i = len([g for g in gi if g.startswith("GABR")])
    scn_d = len([g for g in gd if re.match(r"^SCN\d", g)])
    scn_i = len([g for g in gi if re.match(r"^SCN\d", g)])

    verdict = [{
        "question": "두 팔은 표적 수준에서 수렴하는가",
        "answer": "no",
        "evidence": ("각 팔의 기전을 정의하는 유전자족이 상대 팔에 거의 없다. "
                     "GABA-A 수용체 아단위는 약물 팔 %d종 대 살충제 팔 %d종으로 "
                     "공유 집합에 **한 종도** 들어오지 않는다. 전압개폐 "
                     "나트륨채널은 약물 팔 %d종 대 살충제 팔 %d종이고, 공유 "
                     "집합에 들어오는 것은 SCN3A **하나뿐**이다. 비대칭은 "
                     "분명하지만 절대적이지는 않으며, 그 하나를 빼고 말하면 "
                     "과장이 된다."
                     % (gabr_d, gabr_i, scn_d, scn_i)),
    }, {
        "question": "두 팔은 구조 수준에서 닮았는가",
        "answer": "no",
        "evidence": ("교차 도메인 480쌍의 Morgan 지문 Tanimoto 유사도는 "
                     "중앙값 %.3f, 최대 %.3f 이고 0.4 이상인 쌍이 하나도 없다. "
                     "66 레이어의 작용기 조회에서도 메틸렌다이옥시페닐, "
                     "사이클로프로판카복실산 에스터, 페녹시벤질, 알파-시아노는 "
                     "살충제 팔 전용이고 벤조디아제핀 핵, 에폭시모르피난 핵, "
                     "페닐피페리딘은 약물 팔 전용이다."
                     % (sim_med, sim_max)),
    }, {
        "question": "그럼 49 가 센 공유 유전자 %d종은 무엇인가" % len(shared),
        "answer": "largely shared screening-panel content",
        "evidence": ("공유 유전자를 적은 DB 가 양쪽 팔에서 같다: %s. 그 목록은 "
                     "아민성 GPCR, 핵수용체, CYP 로 상업용 off-target 안전성약리 "
                     "패널의 구성과 겹친다. 49 의 조성 보정 농축비가 1.295배로 "
                     "1에 가까웠던 것과 같은 방향이다."
                     % ", ".join(sorted(both))),
    }, {
        "question": "그렇다면 이 프로젝트의 혼합 독성 주장은 무엇 위에 서는가",
        "answer": "convergence at the adverse-outcome level, not the target level",
        "evidence": ("표적도 구조도 공유하지 않는 두 물질이 같은 종점에서 함께 "
                     "작용할 수 있다는 것이 바로 농도가산이 전제하는 상황이고, "
                     "EFSA 가 '서로 다른 MoA 로 같은 유해영향을 내는' 물질에 "
                     "농도가산을 권고하는 자리다(65 레이어). 58 이 같은 assay, "
                     "같은 종점, 같은 노출에서 독성단위를 더하는 것은 표적 공유를 "
                     "주장하지 않기 때문에 정당하다. 다만 이 선택의 근거는 "
                     "자료의 제약이지 측정의 지지가 아니다 - 교차 축에는 측정이 "
                     "하나도 없다. 한때 PMID 2826762 이 가산을 보고한다고 "
                     "적었으나 그것은 초록의 설계 문장을 결과로 읽은 것이었고 "
                     "53b 감사에서 반박됐다(#197)."),
    }]
    for v in verdict:
        v.update({"source_db": "derived from layers 45, 04, 49, 65, 66",
                  "source_url": "", "retrieved_date": TODAY,
                  "limitation": (
                      "This is an argument about what the evidence supports, "
                      "assembled from the layers named. The negative answers "
                      "are bounded by what was retrieved: an arm not naming a "
                      "gene family means no retrieved record named it.")})

    def dump(n, df):
        df.to_csv(os.path.join(DATA, n), index=False, encoding="utf-8-sig")
        print("  wrote %-38s %4d rows" % (n, len(df)))

    dump("67_mechanism_family_overlap.csv", pd.DataFrame(frows))
    dump("67_shared_gene_provenance.csv", pdf)
    dump("67_convergence_verdict.csv", pd.DataFrame(verdict))

    print("\n== 기전 유전자족이 두 팔에서 만나는가 ==")
    for r in frows:
        print("  %-5s 약물 %2d / 살충제 %2d / 양쪽 %d / 공유집합 %d  -> %s"
              % (r["gene_family"], r["n_in_drug_arm"],
                 r["n_in_insecticide_arm"], r["n_in_both_arms"],
                 r["n_appearing_in_any_shared_set"], r["verdict"]))
    print("\n== 공유 유전자를 적은 DB 가 양쪽 팔에 다 있는 것 ==")
    for d in sorted(both):
        print("   ", d)
    print("\n== 판정 ==")
    for v in verdict:
        print("  Q. %s\n     -> %s" % (v["question"], v["answer"]))


if __name__ == "__main__":
    main()
