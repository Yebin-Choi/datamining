# -*- coding: utf-8 -*-
"""
졸피뎀 꼬리표 오류가 '벤조디아제핀 효과' 주장을 흔드는지 검정한다.

왜 이 검정이 생겼나
  17_atc_classes.py 가 WHO ATC 를 받아 우리 계열 배정과 대조했더니 32개 중
  31개는 맞았고 하나가 틀렸다. 졸피뎀을 우리는 benzodiazepine 으로 꼬리표를
  달았는데 ATC 는 N05CF "Benzodiazepine related drugs" 로 분류한다. 졸피뎀은
  이미다조피리딘계 Z-drug 이다. GABA-A 의 벤조디아제핀 결합자리에 붙지만
  벤조디아제핀이 아니다.

  이 프로젝트의 중심 주장 하나가 "쌍에 벤조디아제핀이 끼면 호흡 비가 높다"
  이므로, 벤조 15종 중 하나가 벤조가 아니라면 그 주장을 다시 재야 한다.
  외부 분류를 받아 온 것이 우리 꼬리표의 오류를 잡아냈다는 사실 자체가
  기록할 결과다.

방법
  물질 단위(가짜 반복을 피한다)로 벤조 유무 비교를 세 가지 배정에서 각각 한다.
  (1) 원래대로 졸피뎀을 벤조로 둔 경우
  (2) 졸피뎀을 sedative 로 옮긴 경우 (ATC 와 일치)
  (3) 졸피뎀을 아예 뺀 경우
  네 기준선(hsa, mean, bliss, ror_prod) 모두에서 본다.

한계
  ATC 는 용도 기준 분류다. 불일치가 곧 우리 배정의 오류라고 단정할 수는 없다.
  다만 졸피뎀의 경우는 화학 구조와 ATC 가 함께 벤조가 아니라고 말하므로
  꼬리표 오류로 본다. 이 판단은 기록해 두고, 세 배정의 결과를 모두 남긴다.
"""
import os
import sys

import pandas as pd
from scipy.stats import mannwhitneyu

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")

NULLS = ("hsa", "mean", "bliss", "ror_prod")


def main():
    d = pd.read_csv(os.path.join(DATA, "35_pair_all_nulls.csv"), encoding="utf-8-sig")
    singles = pd.read_csv(os.path.join(DATA, "03d_class_singles.csv"),
                          encoding="utf-8-sig")
    base = dict(zip(singles["substance"], singles["grid_class"]))

    scenarios = {
        "as_labelled": dict(base),
        "zolpidem_as_sedative": {**base, "zolpidem": "sedative"},
        "zolpidem_dropped": {k: v for k, v in base.items() if k != "zolpidem"},
    }

    resp = d[d["ao_group"] == "respiratory"].copy()
    rows = []

    for sname, cmap in scenarios.items():
        r = resp[resp["drug_a"].isin(cmap) & resp["drug_b"].isin(cmap)].copy()
        r["class_a"] = r["drug_a"].map(cmap)
        r["class_b"] = r["drug_b"].map(cmap)
        r["has_benzo"] = (r["class_a"] == "benzodiazepine") | (r["class_b"] == "benzodiazepine")

        for null in NULLS:
            # 물질 단위로 접는다. 한 물질이 낀 모든 쌍의 중앙값이 그 물질의 값이다.
            long = pd.concat([
                r[["drug_a", null, "has_benzo"]].rename(columns={"drug_a": "sub"}),
                r[["drug_b", null, "has_benzo"]].rename(columns={"drug_b": "sub"}),
            ])
            per = long.groupby("sub")[null].median()
            benzo = sorted([s for s, c in cmap.items() if c == "benzodiazepine"])
            a = per[per.index.isin(benzo)].dropna()
            b = per[~per.index.isin(benzo)].dropna()
            if len(a) < 3 or len(b) < 3:
                continue
            u, p = mannwhitneyu(a, b, alternative="two-sided")
            rows.append({
                "scenario": sname, "null_model": null,
                "n_benzo_substances": len(a), "n_other_substances": len(b),
                "median_benzo": round(float(a.median()), 4),
                "median_other": round(float(b.median()), 4),
                "p_value": float(p),
                "significant_at_0.05": bool(p < 0.05),
                "test": "Mann-Whitney U, substance level (clustering-robust)",
                "source_db": "openFDA FAERS via 35_pair_all_nulls.csv",
                "limitation": ("물질 단위로 접어 가짜 반복을 피했다. 물질 수가 적어 "
                               "검정력이 낮다; 유의하지 않음이 차이 없음은 아니다."),
            })

    out = pd.DataFrame(rows)
    p = os.path.join(DATA, "36_zolpidem_sensitivity.csv")
    out.to_csv(p, index=False, encoding="utf-8-sig")

    print("졸피뎀 배정에 따른 '쌍에 벤조가 끼면 호흡 비가 높은가' 재검정")
    print("(물질 단위, 양측 Mann-Whitney)\n")
    print("%-22s %-10s %5s %5s %9s %9s %11s" %
          ("배정", "기준선", "벤조", "나머지", "벤조중앙", "나머지중앙", "p"))
    for _, x in out.iterrows():
        print("%-22s %-10s %5d %5d %9.3f %9.3f %11.4g %s" %
              (x["scenario"], x["null_model"], x["n_benzo_substances"],
               x["n_other_substances"], x["median_benzo"], x["median_other"],
               x["p_value"], "유의" if x["significant_at_0.05"] else "x"))

    print("\n기준선별로 세 배정 사이의 p 값 변화")
    for null in NULLS:
        s = out[out["null_model"] == null]
        if s.empty:
            continue
        print("  %-10s %s" % (null, "  ".join(
            "%s=%.4g" % (r["scenario"].replace("zolpidem_", "z_"), r["p_value"])
            for _, r in s.iterrows())))
    print("\n저장: %s" % p)


if __name__ == "__main__":
    main()
