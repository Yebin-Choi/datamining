# -*- coding: utf-8 -*-
"""조합이 단독보다 더한가. 계열 쌍끼리 견준다.

이 파일이 답하려는 질문
  "오피오이드 + 벤조디아제핀이 특별한가, 아니면 중추를 누르는 약 아무
  둘이나 비슷한가."

  앞까지는 오피오이드 x 벤조 180쌍만 보고 있어서 이 질문을 물을 수조차
  없었다. 비교할 대조군이 없으면 "높다" 는 말에 기준이 없다.

null model
  강의자료 w2-2: "PROVEN SYNERGY: BLOCKED UNTIL COMBINATION DATA:
  A alone, B alone, A+B, null model."

  쓰는 기준선은 **highest single agent (HSA)** 다. 두 약이 서로를 바꾸지
  않는다면, 쌍에서 보이는 신호는 둘 중 센 쪽을 크게 넘지 않는다고 본다.
      hsa_ratio = ROR(A+B) / max(ROR(A), ROR(B))
  1 보다 크면 단독으로 설명되지 않는 몫이 남는다는 뜻이고, 1 근처거나
  작으면 조합 탓으로 돌릴 근거가 없다는 뜻이다.

  이것은 상승작용의 증명이 아니다. 자발보고에는 노출 분모가 없고, 한
  보고에 두 약이 같이 적히는 것 자체가 중증일수록 흔하다. **기준선이지
  판정이 아니다.** 이 문장을 출력의 limitation 에 그대로 싣는다.

입력  data/03d_class_ao_grid.csv   쌍 x 결과어
      data/03e_single_outcomes.csv 단독 x 결과어
      data/05_ddinter_pairs.csv    큐레이션된 조합 심각도 (있으면)
출력  data/34_pair_hsa.csv          쌍 x 결과어, 단독 둘과 HSA 비
      data/34_class_summary.csv     계열 쌍 x 결과군 요약
      data/34_source_agreement.csv  FAERS 와 DDInter 가 같은 말을 하는가
"""
import os
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _openfda as of

DATA = of.DATA
RETRIEVED = time.strftime("%Y-%m-%d")
HSA_NOTE = ("highest single agent baseline: ROR of the pair divided by the "
            "larger of the two single-substance RORs for the same term; "
            "above 1 means the pair signal is not explained by either "
            "substance alone. This is a baseline, not a test of synergy: "
            "spontaneous reports have no exposure denominator and severe "
            "cases name more drugs")


def main():
    g = pd.read_csv(os.path.join(DATA, "03d_class_ao_grid.csv"),
                    encoding="utf-8-sig")
    s = pd.read_csv(os.path.join(DATA, "03e_single_outcomes.csv"),
                    encoding="utf-8-sig")
    one = s.set_index(["substance", "reaction_pt"]).ror_single

    g["ror_a_alone"] = [one.get((a, t), np.nan)
                        for a, t in zip(g.drug_a, g.reaction_pt)]
    g["ror_b_alone"] = [one.get((b, t), np.nan)
                        for b, t in zip(g.drug_b, g.reaction_pt)]
    g["ror_higher_single"] = g[["ror_a_alone", "ror_b_alone"]].max(axis=1)
    g["hsa_ratio"] = (g.ror / g.ror_higher_single).round(4)
    # 쌍의 하한이 센 단독의 값을 넘으면 "단독으로는 설명이 안 된다" 쪽
    g["exceeds_single"] = g.ror_lo95 > g.ror_higher_single
    g["hsa_definition"] = HSA_NOTE
    g["retrieved_date"] = RETRIEVED

    cols = ["drug_a", "drug_b", "class_pair", "same_class", "reaction_pt",
            "ao_group", "n_pair_reports", "n_pair_with_reaction", "ror",
            "ror_lo95", "ror_hi95", "ror_a_alone", "ror_b_alone",
            "ror_higher_single", "hsa_ratio", "exceeds_single", "signal",
            "hsa_definition", "source_db", "source_url", "retrieved_date",
            "limitation"]
    g[cols].to_csv(os.path.join(DATA, "34_pair_hsa.csv"),
                   index=False, encoding="utf-8-sig")

    rows = []
    for (cp, ao), x in g.groupby(["class_pair", "ao_group"]):
        rows.append({
            "class_pair": cp, "ao_group": ao,
            "n_pairs": len(set(zip(x.drug_a, x.drug_b))),
            "n_cells": len(x),
            "median_ror_pair": round(x.ror.median(), 3),
            "median_ror_higher_single": round(x.ror_higher_single.median(), 3),
            "median_hsa_ratio": round(x.hsa_ratio.median(), 3),
            "pct_exceeds_single": round(100.0 * x.exceeds_single.mean(), 1),
            "pct_signal": round(100.0 * x.signal.mean(), 1),
            "hsa_definition": HSA_NOTE, "source_db": "openFDA FAERS",
            "retrieved_date": RETRIEVED})
    summ = pd.DataFrame(rows)
    summ.to_csv(os.path.join(DATA, "34_class_summary.csv"),
                index=False, encoding="utf-8-sig")

    print("계열 쌍별 HSA 비 중앙값 (1 이면 센 단독으로 전부 설명된다)")
    print(summ.pivot_table(index="class_pair", columns="ao_group",
                           values="median_hsa_ratio").round(2).to_string())
    print("\n단독을 넘는 칸의 비율 %")
    print(summ.pivot_table(index="class_pair", columns="ao_group",
                           values="pct_exceeds_single").round(1).to_string())

    # FAERS 와 DDInter 가 같은 말을 하는가
    p = os.path.join(DATA, "05_ddinter_pairs.csv")
    if os.path.exists(p):
        dd = pd.read_csv(p, encoding="utf-8-sig")
        key = g[g.ao_group == "respiratory"].groupby(
            ["drug_a", "drug_b", "class_pair"], as_index=False).agg(
            median_hsa=("hsa_ratio", "median"), median_ror=("ror", "median"))
        m = key.merge(dd[["drug_a", "drug_b", "severity"]],
                      on=["drug_a", "drug_b"], how="left")
        m["severity"] = m.severity.fillna("not in DDInter")
        m["source_db"] = "openFDA FAERS + DDInter"
        m["retrieved_date"] = RETRIEVED
        m["limitation"] = ("the two sources answer different questions: FAERS "
                           "measures how often an outcome is reported with the "
                           "pair, DDInter records how severe curators judged the "
                           "interaction to be")
        m.to_csv(os.path.join(DATA, "34_source_agreement.csv"),
                 index=False, encoding="utf-8-sig")
        print("\n큐레이션 심각도별 FAERS 호흡억제 중앙 ROR")
        print(m.groupby("severity").agg(
            쌍=("drug_a", "size"), 중앙ROR=("median_ror", "median"),
            중앙HSA=("median_hsa", "median")).round(2).to_string())
        print("\n계열 쌍 x 심각도")
        print(pd.crosstab(m.class_pair, m.severity).to_string())


if __name__ == "__main__":
    main()
