# -*- coding: utf-8 -*-
"""TWOSIDES 에서 **같은 질문에 대한 남의 답** 을 가져온다.

왜 필요한가
  우리 격자도 FAERS 에서 쌍마다 결과어 빈도를 세어 ROR 을 낸다. 그런데
  "우리가 센 것이 맞다" 를 우리 계산으로 보일 수는 없다. TWOSIDES 는
  Tatonetti 연구진이 더 오래된 FAERS 스냅숏에서, 다른 보정 방법으로,
  약물 쌍마다 이상반응 신호를 미리 계산해 둔 것이다. 자료원은 같지만
  **스냅숏도 처리도 우리와 다르다.** 그래서 우리 순위가 이것과 맞는지
  틀리는지를 물을 수 있다.

TWOSIDES 가 주는 것
  쌍 x 이상반응마다 2x2 분할표(A,B,C,D)와 PRR. 분할표가 그대로 있으므로
  우리 쪽 공식(Haldane-Anscombe 보정 ROR)으로 다시 계산해 **지표가 아니라
  자료를 맞춰 볼 수 있다.**

한계
  1. 스냅숏이 우리보다 오래됐다. 최근 보고는 들어 있지 않다.
  2. 쌍이 기록되려면 양쪽 약이 **같은 보고에 함께 적혀야** 한다. 우리 자료와
     같은 동시보고 편향을 그대로 물려받는다. 독립적인 것은 계산이지 자료가
     아니다. 이 구분을 출력에 남긴다.
  3. 성분명이 RxNorm 표기라 우리 INCB 표기와 다를 수 있다. 맞춘 이름과
     못 맞춘 이름을 둘 다 남긴다.

출처  https://tatonettilab-resources.s3.amazonaws.com/nsides/TWOSIDES.csv.gz
출력  data/06_twosides_pairs.csv     우리 32종 안에서 양쪽이 다 잡힌 쌍
      data/06_twosides_coverage.csv  물질별로 TWOSIDES 에 있었는지
"""
import csv
import gzip
import os
import sys
import time

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _openfda as of

DATA = of.DATA
SRC = os.path.join(DATA, "_parts", "nsides", "TWOSIDES.csv.gz")
RETRIEVED = time.strftime("%Y-%m-%d")
URL = "https://tatonettilab-resources.s3.amazonaws.com/nsides/TWOSIDES.csv.gz"


def substances():
    tgt = pd.read_csv(os.path.join(DATA, "01_incb_targets.csv"))
    role = {}
    for _, r in tgt.iterrows():
        n = str(r.name_inn).lower().strip()
        if n and n != "nan":
            role[n] = "opioid" if r.grid_role == "opioid" else "benzodiazepine"
    p = os.path.join(DATA, "01b_third_class.csv")
    if os.path.exists(p):
        for _, r in pd.read_csv(p).iterrows():
            role[str(r["name"]).lower().strip()] = "sedative"
    return role


def ror(a, b, c, d):
    """Haldane-Anscombe 0.5 보정. 우리 격자와 같은 공식이어야 비교가 된다."""
    a, b, c, d = a + 0.5, b + 0.5, c + 0.5, d + 0.5
    return (a * d) / (b * c)


def main():
    role = substances()
    # RxNorm 표기를 우리 이름으로 되돌리는 표. _openfda.ALIAS 를 뒤집어 쓴다.
    lookup = {}
    for canon in role:
        for nm in of.names_for(canon):
            lookup[nm] = canon
    print("물질 %d종, 이름 변형 %d개로 찾는다" % (len(role), len(lookup)))

    rows, seen = [], set()
    n = 0
    with gzip.open(SRC, "rt", encoding="utf-8", errors="replace", newline="") as f:
        for r in csv.DictReader(f):
            n += 1
            a = lookup.get((r["drug_1_concept_name"] or "").lower().strip())
            b = lookup.get((r["drug_2_concept_name"] or "").lower().strip())
            if not a or not b or a == b:
                continue
            seen.add(a); seen.add(b)
            x, y = sorted([a, b])
            try:
                A, B, C, D = (int(r["A"]), int(r["B"]), int(r["C"]), int(r["D"]))
            except (TypeError, ValueError):
                continue
            rows.append({
                "drug_a": x, "drug_b": y,
                "class_a": role[x], "class_b": role[y],
                "class_pair": "-".join(sorted([role[x], role[y]])),
                "same_class": role[x] == role[y],
                "outcome_pt": r["condition_concept_name"],
                "meddra_id": r["condition_meddra_id"],
                "a_pair_with_event": A, "b_pair_without_event": B,
                "c_other_with_event": C, "d_other_without_event": D,
                "ror_recomputed": round(ror(A, B, C, D), 4),
                "prr_source": r["PRR"],
                "mean_reporting_frequency": r["mean_reporting_frequency"],
                "evidence_type": "independently computed FAERS pair signal",
                "evidence_grade": "C_computed_external",
                "observed_or_inferred": "observed",
                "source_db": "TWOSIDES (nSides, Tatonetti lab)",
                "source_url": URL,
                "retrieved_date": RETRIEVED,
                "limitation": ("an older FAERS snapshot processed by others; the "
                               "computation is independent of ours but the "
                               "underlying reports and their co-reporting bias "
                               "are not"),
            })
            if n % 5000000 == 0:
                print("   %s행 읽음, %s행 보관" % (format(n, ","), format(len(rows), ",")),
                      flush=True)
    print("전체 %s행 중 우리 쌍 %s행" % (format(n, ","), format(len(rows), ",")))

    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(DATA, "06_twosides_pairs.csv"),
               index=False, encoding="utf-8-sig")

    cov = pd.DataFrame([{"substance": s, "grid_class": role[s],
                         "found_in_twosides": s in seen,
                         "names_tried": "; ".join(of.names_for(s)),
                         "source_db": "TWOSIDES", "retrieved_date": RETRIEVED}
                        for s in sorted(role)])
    cov.to_csv(os.path.join(DATA, "06_twosides_coverage.csv"),
               index=False, encoding="utf-8-sig")

    print("\n물질 수록: %d / %d" % (cov.found_in_twosides.sum(), len(cov)))
    miss = cov[~cov.found_in_twosides].substance.tolist()
    if miss:
        print("없는 물질:", ", ".join(miss))
    if len(out):
        print("\n계열 쌍별 (쌍 개수 / 쌍x결과어 행 수):")
        g = out.groupby("class_pair").agg(
            pairs=("drug_a", lambda s: len(set(zip(s, out.loc[s.index, "drug_b"])))),
            rows=("drug_a", "size"),
            median_ror=("ror_recomputed", "median"))
        print(g.to_string())


if __name__ == "__main__":
    main()
