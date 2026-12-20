# -*- coding: utf-8 -*-
"""기준선을 바꿔도 결론이 남는가. 네 가지 null model 로 같은 질문을 묻는다.

왜 이 파일이 있는가
  34 에서 HSA 기준선 하나로 결론을 냈다. 기준선을 고른 것은 나지 자료가
  아니다. 다른 기준선으로도 같은 말이 나오는지 보지 않으면, 결론이 아니라
  **내가 고른 공식** 을 보고하는 셈이 된다.

  실제로 기준선을 바꾸자 결과가 갈렸다. 그 사실 자체가 결과이므로 표로
  남긴다. 강의자료 w8-2: "Completion alone is not the grade. A documented
  gap can be a sound result."

네 기준선
  hsa        ROR(A+B) / max(ROR A, ROR B)
             두 약이 서로를 바꾸지 않으면 쌍은 센 쪽을 크게 못 넘는다.
  mean       ROR(A+B) / ((ROR A + ROR B)/2)
             센 쪽만 보면 약한 쪽 기여를 버리므로 평균도 같이 본다.
  bliss      p(A+B) / (pA + pB - pA*pB)       <- 비율 척도
             확률 척도에서의 독립 작용. **이것이 Bliss 독립의 제 정의다.**
             ROR 은 확률이 아니므로 ROR 로 하는 Bliss 는 근거가 약하다.
  ror_prod   ROR(A+B) / (ROR A * ROR B)
             ROR 을 곱하는 기준. 해석이 분명하지 않아 참고로만 싣는다.

읽는 법
  1 보다 크면 두 약 단독으로 설명되지 않는 몫이 남는다. 1 보다 작으면
  조합이 단독의 합보다 **덜하다**. 어느 쪽이든 상승작용의 증명은 아니다.
  자발보고에는 노출 분모가 없고, 중증일수록 약이 많이 적힌다.

입력  data/03d_class_ao_grid.csv, data/03e_single_outcomes.csv
출력  data/35_null_sensitivity.csv   기준선 x 질문 x 검정 결과
      data/35_class_by_null.csv      기준선 x 계열쌍 x 결과군 중앙값
      data/35_pair_all_nulls.csv     쌍 x 결과어, 네 기준선 전부
"""
import os
import sys
import time

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu, wilcoxon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _openfda as of

DATA = of.DATA
RETRIEVED = time.strftime("%Y-%m-%d")
NULLS = [("hsa", "ROR(A+B) / max(ROR A, ROR B)"),
         ("mean", "ROR(A+B) / mean(ROR A, ROR B)"),
         ("bliss", "p(A+B) / (pA + pB - pA*pB), proportion scale"),
         ("ror_prod", "ROR(A+B) / (ROR A * ROR B)")]
LIMIT = ("a baseline, not a test of synergy: spontaneous reports have no "
         "exposure denominator and severe cases name more drugs")


def build():
    g = pd.read_csv(os.path.join(DATA, "03d_class_ao_grid.csv"),
                    encoding="utf-8-sig")
    s = pd.read_csv(os.path.join(DATA, "03e_single_outcomes.csv"),
                    encoding="utf-8-sig")
    one = s.set_index(["substance", "reaction_pt"])
    rs, pp = one.ror_single, one.n_substance_with_reaction / one.n_substance_reports
    for tag, src in (("a", "drug_a"), ("b", "drug_b")):
        g["ror_" + tag] = [rs.get((d, t), np.nan)
                           for d, t in zip(g[src], g.reaction_pt)]
        g["p_" + tag] = [pp.get((d, t), np.nan)
                         for d, t in zip(g[src], g.reaction_pt)]
    g["p_obs"] = g.n_pair_with_reaction / g.n_pair_reports
    g["hsa"] = g.ror / g[["ror_a", "ror_b"]].max(axis=1)
    g["mean"] = g.ror / ((g.ror_a + g.ror_b) / 2.0)
    g["bliss"] = g.p_obs / (g.p_a + g.p_b - g.p_a * g.p_b)
    g["ror_prod"] = g.ror / (g.ror_a * g.ror_b)
    g["n_zero_observed"] = (g.p_obs == 0).astype(int)
    return g


def per_substance(g, col, group, cls):
    d = g[np.isfinite(g[col]) & (g.ao_group == group)]
    pr = d.groupby(["drug_a", "drug_b"], as_index=False)[col].median()
    lg = pd.concat([pr.assign(sub=pr.drug_a), pr.assign(sub=pr.drug_b)])
    lg["grid_class"] = lg["sub"].map(cls)
    return lg.groupby(["sub", "grid_class"], as_index=False)[col].median()


def main():
    g = build()
    cls = dict(pd.read_csv(os.path.join(DATA, "03d_class_singles.csv"),
                           encoding="utf-8-sig")[["substance",
                                                  "grid_class"]].values)
    zero = g.n_zero_observed.mean()
    print("칸 %d개, 관측 0인 칸 %.0f%% (Bliss 중앙값을 끌어내린다)"
          % (len(g), 100 * zero))

    keep = ["drug_a", "drug_b", "class_pair", "ao_group", "reaction_pt",
            "n_pair_reports", "n_pair_with_reaction", "ror", "ror_a", "ror_b",
            "p_obs", "p_a", "p_b"] + [c for c, _ in NULLS]
    out = g[keep].copy()
    out["source_db"] = "openFDA FAERS"
    out["retrieved_date"] = RETRIEVED
    out["limitation"] = LIMIT
    out.to_csv(os.path.join(DATA, "35_pair_all_nulls.csv"),
               index=False, encoding="utf-8-sig")

    rows = []
    for col, desc in NULLS:
        d = g[np.isfinite(g[col])]
        for (cp, ao), x in d.groupby(["class_pair", "ao_group"]):
            rows.append({"null_model": col, "null_definition": desc,
                         "class_pair": cp, "ao_group": ao,
                         "n_pairs": len(set(zip(x.drug_a, x.drug_b))),
                         "median_ratio": round(x[col].median(), 3),
                         "pct_above_1": round(100.0 * (x[col] > 1).mean(), 1),
                         "source_db": "openFDA FAERS",
                         "retrieved_date": RETRIEVED, "limitation": LIMIT})
    cb = pd.DataFrame(rows)
    cb.to_csv(os.path.join(DATA, "35_class_by_null.csv"),
              index=False, encoding="utf-8-sig")

    # 두 질문을 네 기준선으로. 물질을 단위로 센다. 쌍을 단위로 세면
    # 벤조 15 x 오피오이드 12 라 같은 물질이 수십 번 세어진다.
    tests = []
    for col, desc in NULLS:
        per = per_substance(g, col, "respiratory", cls)
        a = per[per.grid_class == "benzodiazepine"][col]
        b = per[per.grid_class != "benzodiazepine"][col]
        tests.append({
            "null_model": col, "null_definition": desc,
            "question": "does a benzodiazepine in the pair raise the "
                        "respiratory ratio",
            "unit_of_analysis": "substance", "n_unit": len(per),
            "group_a": "benzodiazepine", "median_a": round(a.median(), 3),
            "group_b": "other classes", "median_b": round(b.median(), 3),
            "test": "Mann-Whitney U",
            "p_value": float(mannwhitneyu(a, b, alternative="two-sided")[1])})

        d = g[np.isfinite(g[col])]
        ar = d[d.ao_group == "respiratory"].groupby(["drug_a", "drug_b"])[col].median()
        bn = d[d.ao_group == "neurotoxicity"].groupby(["drug_a", "drug_b"])[col].median()
        j = pd.concat([ar.rename("r"), bn.rename("n")], axis=1).dropna().reset_index()
        l2 = pd.concat([j.assign(sub=j.drug_a), j.assign(sub=j.drug_b)])
        ps = l2.groupby("sub")[["r", "n"]].median().dropna()
        tests.append({
            "null_model": col, "null_definition": desc,
            "question": "is the ratio higher for respiratory than for "
                        "neurotoxicity outcomes",
            "unit_of_analysis": "substance", "n_unit": len(ps),
            "group_a": "respiratory", "median_a": round(ps.r.median(), 3),
            "group_b": "neurotoxicity", "median_b": round(ps.n.median(), 3),
            "test": "Wilcoxon signed rank, paired within substance",
            "p_value": float(wilcoxon(ps.r, ps.n)[1])})
    t = pd.DataFrame(tests)
    t["significant_at_05"] = t.p_value < 0.05
    t["same_direction"] = t.median_a > t.median_b
    t["source_db"] = "openFDA FAERS"
    t["retrieved_date"] = RETRIEVED
    t["limitation"] = LIMIT
    t.to_csv(os.path.join(DATA, "35_null_sensitivity.csv"),
             index=False, encoding="utf-8-sig")

    print("\n%-10s | %-46s | %-22s | p" % ("기준선", "질문", "중앙값"))
    print("-" * 104)
    for _, r in t.iterrows():
        print("%-10s | %-46s | %6.2f vs %6.2f       | %-9.4g %s"
              % (r.null_model, r.question[:46], r.median_a, r.median_b,
                 r.p_value, "유의" if r.significant_at_05 else "x"))

    print("\n호흡 결과에서 1 을 넘는 계열 쌍 수 (여섯 중)")
    for col, _ in NULLS:
        x = cb[(cb.null_model == col) & (cb.ao_group == "respiratory")]
        print("  %-9s %d/6   최대 %-30s %.2f"
              % (col, int((x.median_ratio > 1).sum()),
                 x.loc[x.median_ratio.idxmax(), "class_pair"],
                 x.median_ratio.max()))


if __name__ == "__main__":
    main()
