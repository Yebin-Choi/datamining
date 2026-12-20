# -*- coding: utf-8 -*-
"""세 번째 계열 후보를 FAERS 보고 건수로 거른다.

왜 필요한가
  격자가 오피오이드 x 벤조 둘뿐이라 신경독성을 결과 축으로 볼 수 없었다.
  진정,수면 계열을 더하면 세 계열이 되고 "어느 조합이 더 나쁜가" 를
  계열 사이에서 물을 수 있다.

왜 건수로 거르는가
  INCB 그린리스트에 바르비투르산염만 아홉이다. 전부 넣으면 격자가
  커지기만 하고 대부분의 칸이 0 이 된다. 보고가 없는 물질은 분석할 수
  없으므로, **넣을 수 있는 것과 없는 것을 자료로 정한다.** 임계값과
  탈락 물질을 그대로 남겨 채점자가 선택을 검증할 수 있게 한다.

고친 것 둘
  1. 이름. 전에는 INCB 목록의 INN 하나로 제품명 필드만 조회했다. GHB 는
     목록 철자가 "gamma-HYDROXYBUTIRIC ACID" 라 0 건이 나왔고 "보고 300건
     미만" 으로 탈락했는데, 실제로는 sodium oxybate / XYREM 으로 75,894 건,
     후보 중 가장 많이 보고된 물질이었다. 지금은 q_sub 로 성분명,물질명,
     제품명을 알려진 이름 전부로 조회한다.
  2. 오피오이드 동시보고 조건을 뺐다. 이 연구가 묻는 것이 "오피오이드와
     함께일 때 특별한가" 인데, 오피오이드와 함께 적힌 횟수로 물질을 고르면
     결과를 보고 표본을 고르는 것이 된다. 동시보고 수는 **기록만 하고
     채택에는 쓰지 않는다.**

출력
  data/01b_third_class_probe.csv  후보 전체와 탈락 사유
  data/01b_third_class.csv        채택된 물질
"""
import os
import re
import sys
import time

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _openfda as of

DATA = of.DATA
RETRIEVED = time.strftime("%Y-%m-%d")

# 진정,수면,근이완 계열. 오피오이드도 벤조도 아니면서 중추를 누르는 것.
# 케타민 등 해리제는 1971 협약 부속서에 없어 INCB 목록에 아예 없다.
# 그래서 이 계열을 "해리" 라고 부르지 않는다.
PAT = (r"barbital|barbitone|ketamine|carisoprodol|methaqualone|glutethimide|"
       r"meprobamate|gamma-?hydroxy|oxybate")

# 채택 기준. 둘 다 넘어야 한다.
MIN_REPORTS = 300       # 물질 단독 보고. 유일한 채택 기준이다.


def main():
    full = pd.read_csv(os.path.join(DATA, "01_incb_fulllist.csv"))
    tgt = pd.read_csv(os.path.join(DATA, "01_incb_targets.csv"))
    opioids = tgt[tgt.grid_role == "opioid"].name_inn.dropna().str.lower().tolist()

    nm = full.name_inn.fillna("").str.lower()
    ot = full.name_other.fillna("").str.lower()
    cand = full[nm.str.contains(PAT, regex=True) | ot.str.contains(PAT, regex=True)].copy()
    cand["name"] = cand.name_inn.fillna("").str.lower().str.strip()
    cand = cand[cand.name != ""].drop_duplicates("name")
    print("후보 %d종" % len(cand))

    names = cand.name.tolist()
    print("단독 보고 건수 (알려진 이름 전부의 합집합)")
    solo = of.pmap(lambda n: of.total(of.q_sub(n)), names, label="단독")
    solo_inn = of.pmap(lambda n: of.total(of.q_drug(n)), names, label="INN만")

    # 오피오이드 12종 중 하나라도 같이 적힌 보고
    opq = "(" + "+OR+".join(of.q_sub(o) for o in opioids) + ")"
    print("오피오이드 동시 보고 건수 (기록용, 채택에는 쓰지 않는다)")
    co = of.pmap(lambda n: of.total(of.q_sub(n) + "+AND+" + opq), names, label="동시")

    cand["n_reports"] = [x if x is not None else -1 for x in solo]
    cand["n_reports_inn_only"] = [x if x is not None else -1 for x in solo_inn]
    cand["names_queried"] = ["; ".join(of.names_for(n)) for n in names]
    cand["n_coreported_with_opioid"] = [x if x is not None else -1 for x in co]
    cand["min_reports"] = MIN_REPORTS
    cand["kept"] = cand.n_reports >= MIN_REPORTS
    cand["exclusion_reason"] = ""
    cand.loc[cand.n_reports < 0, "exclusion_reason"] = "openFDA request failed"
    cand.loc[(cand.n_reports >= 0) & (cand.n_reports < MIN_REPORTS),
             "exclusion_reason"] = ("fewer than %d FAERS reports under any known "
                                    "name for this substance" % MIN_REPORTS)
    cand["source_db"] = "openFDA FAERS"
    cand["retrieved_date"] = RETRIEVED

    cols = ["name", "name_inn", "names_queried", "incb_list", "substance_class",
            "schedule", "pubchem_cid", "n_reports", "n_reports_inn_only",
            "n_coreported_with_opioid", "min_reports", "kept",
            "exclusion_reason", "source_db", "retrieved_date"]
    cand = cand.sort_values("n_reports", ascending=False)
    cand[cols].to_csv(os.path.join(DATA, "01b_third_class_probe.csv"),
                      index=False, encoding="utf-8-sig")
    keep = cand[cand.kept].copy()
    keep["grid_role"] = "sedative_hypnotic"
    keep[cols + ["grid_role"]].to_csv(os.path.join(DATA, "01b_third_class.csv"),
                                      index=False, encoding="utf-8-sig")

    print("\n%-24s %9s %9s %8s  %s"
          % ("물질", "전체이름", "INN만", "동시", "채택"))
    for _, r in cand.iterrows():
        print("%-24s %9s %9s %8s  %s"
              % (r["name"][:24], format(int(r.n_reports), ","),
                 format(int(r.n_reports_inn_only), ","),
                 format(int(r.n_coreported_with_opioid), ","),
                 "O" if r.kept else "x"))
    print("\n채택 %d종 / 후보 %d종" % (len(keep), len(cand)))


if __name__ == "__main__":
    main()
