# -*- coding: utf-8 -*-
"""상승작용 후보를 제대로 선별한다. 중앙값이 아니라 쌍 하나하나를 검정한다.

왜 다시 하는가
  37 과 38 에서 계열 쌍의 **중앙값**을 보고 "독립 기대값을 넘는 조합이 없다" 고
  적었다. 그건 틀린 요약이었다. 중앙값은 분포의 가운데를 말할 뿐 윗꼬리를
  가린다. 실제로는 호흡 결과축 2220행 중 521행이 Bliss 기대값을 넘는다.

  계열 전체가 상승작용을 보이지 않는 것과, 그 안에 상승작용 후보가 없는 것은
  다른 말이다. 과제가 묻는 것은 후자다. "최종적으로 찾아낸 조합" 하나를
  고르라고 했지 계열 평균을 내라고 하지 않았다.

어떻게 거르는가
  비율이 크다고 후보가 아니다. 보고 건수가 10건인데 7건에 반응이 적히면 비율은
  치솟지만 아무것도 뜻하지 않는다. 그래서 세 겹으로 거른다.

  1. 최소 보고 수와 최소 사건 수를 둔다.
  2. 관측 건수를 Bliss 기대 비율에 대고 이항검정한다(단측, 기대보다 큰 쪽).
  3. 2220번 검정하므로 Benjamini-Hochberg 로 FDR 을 통제한다.

  살아남은 쌍에만 기전을 붙인다. 공유 표적(38)과 CYP 역할(02)을 join 해서
  "왜 상승작용이 나타날 수 있는가" 에 답할 재료를 만든다.

한계
  기대 비율 p_exp 는 단독 보고에서 추정한 값이라 그 자체에 오차가 있는데,
  이항검정은 그것을 상수로 둔다. 그래서 p값은 실제보다 낙관적이다. 선별
  도구이지 효과 추정이 아니다. 그리고 FAERS 는 자발보고라 동시보고가
  동시복용을 뜻하지 않고, 보고 편향이 그대로 남는다. 여기서 '상승작용 후보'
  는 '함께 보고되었을 때 그 반응이 기대보다 자주 적혔다' 는 뜻이지
  약리학적 상승작용이 증명되었다는 뜻이 아니다.
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import binomtest

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
TODAY = pd.Timestamp.today().strftime("%Y-%m-%d")

MIN_REPORTS = 20     # 쌍의 전체 동시보고 수
MIN_EVENTS = 5       # 그 중 해당 반응이 적힌 수
FDR = 0.05

LIMIT = ("기대 비율은 단독 보고에서 추정한 값인데 이항검정은 그것을 상수로 둔다. "
         "따라서 p값은 낙관적이며 이 표는 선별 도구이지 효과 추정이 아니다. "
         "FAERS 동시보고는 동시복용이 아니고 보고 편향이 남는다. "
         "'상승작용 후보'는 함께 보고되었을 때 그 반응이 기대보다 자주 적혔다는 뜻이다.")


def bh(p):
    """Benjamini-Hochberg q값. 입력 순서를 유지해 돌려준다."""
    p = np.asarray(p, dtype=float)
    n = len(p)
    order = np.argsort(p)
    q = np.empty(n, dtype=float)
    prev = 1.0
    for rank, i in enumerate(order[::-1], start=1):
        k = n - rank + 1
        val = min(prev, p[i] * n / k)
        q[i] = val
        prev = val
    return q


def main():
    d = pd.read_csv(os.path.join(DATA, "35_pair_all_nulls.csv"),
                    encoding="utf-8-sig")
    print("전체 %d행, 결과축 %s" % (len(d), sorted(d.ao_group.unique())))

    d = d[d.ao_group != "contrast"].copy()
    keep = ((d.n_pair_reports >= MIN_REPORTS)
            & (d.n_pair_with_reaction >= MIN_EVENTS)
            & d.p_a.notna() & d.p_b.notna())
    print("검정 대상: 보고 %d건 이상이고 사건 %d건 이상인 %d행 (전체 %d행 중)"
          % (MIN_REPORTS, MIN_EVENTS, int(keep.sum()), len(d)))
    t = d[keep].copy()

    # Bliss 독립 기대 비율. 비율 눈금에서 계산한다.
    t["p_exp_bliss"] = t.p_a + t.p_b - t.p_a * t.p_b
    t["p_exp_bliss"] = t.p_exp_bliss.clip(1e-9, 1 - 1e-9)

    pv = []
    for _, r in t.iterrows():
        k = int(r.n_pair_with_reaction)
        n = int(r.n_pair_reports)
        k = min(k, n)
        pv.append(binomtest(k, n, float(r.p_exp_bliss),
                            alternative="greater").pvalue)
    t["p_value"] = pv
    t["q_value"] = bh(pv)
    t["exceeds_independence"] = t.p_obs > t.p_exp_bliss
    t["synergy_candidate"] = (t.q_value < FDR) & t.exceeds_independence

    print("\n기대값을 넘는 행 %d, FDR %.0f%% 에서 살아남은 행 %d"
          % (int(t.exceeds_independence.sum()), FDR * 100,
             int(t.synergy_candidate.sum())))

    s = t[t.synergy_candidate].copy()
    s["fold_over_independence"] = s.p_obs / s.p_exp_bliss

    # ── 기전 붙이기: 공유 표적과 CYP ────────────────────────────────────
    asg = pd.read_csv(os.path.join(DATA, "38_mixture_model_assignment.csv"),
                      encoding="utf-8-sig")
    key = {}
    for _, r in asg.iterrows():
        key[tuple(sorted([r.drug_a, r.drug_b]))] = (
            r.get("n_shared_targets"), r.get("shared_targets"),
            r.get("applicable_null") if "applicable_null" in asg.columns else "")
    cyp = pd.read_csv(os.path.join(DATA, "02_label_cyp_roles.csv"),
                      encoding="utf-8-sig")
    cmap = {}
    for drug, g in cyp.groupby(cyp.drug.str.lower()):
        cmap[drug] = "; ".join(sorted({"%s %s" % (a, b) for a, b
                                       in zip(g.isoform, g.role)}))

    def ann(r):
        k = tuple(sorted([r.drug_a, r.drug_b]))
        n_sh, sh, nul = key.get(k, (np.nan, "", ""))
        return pd.Series({
            "n_shared_targets": n_sh, "shared_targets": sh,
            "applicable_null": nul,
            "cyp_a": cmap.get(str(r.drug_a).lower(), ""),
            "cyp_b": cmap.get(str(r.drug_b).lower(), ""),
        })

    if len(s):
        s = pd.concat([s.reset_index(drop=True),
                       s.apply(ann, axis=1).reset_index(drop=True)], axis=1)
        s["both_cyp_substrate"] = (s.cyp_a.str.contains("substrate")
                                   & s.cyp_b.str.contains("substrate"))
    s["source_db"] = "openFDA FAERS + 38 mechanism + openFDA label CYP"
    s["retrieved_date"] = TODAY
    s["limitation"] = LIMIT
    t["source_db"] = "openFDA FAERS"
    t["retrieved_date"] = TODAY
    t["limitation"] = LIMIT

    p1 = os.path.join(DATA, "39_synergy_tests_all.csv")
    p2 = os.path.join(DATA, "39_synergy_candidates.csv")
    t.to_csv(p1, index=False, encoding="utf-8-sig")
    s.sort_values("fold_over_independence", ascending=False).to_csv(
        p2, index=False, encoding="utf-8-sig")

    if len(s):
        print("\n결과축별 상승작용 후보")
        print(s.groupby("ao_group").size().to_string())
        print("\n계열 쌍별 상승작용 후보")
        print(s.groupby("class_pair").size().sort_values(ascending=False)
              .to_string())
        print("\n상위 후보 (독립 기대 대비 배수)")
        cols = ["drug_a", "drug_b", "class_pair", "ao_group", "reaction_pt",
                "n_pair_reports", "n_pair_with_reaction", "p_obs",
                "p_exp_bliss", "fold_over_independence", "q_value",
                "n_shared_targets"]
        top = s.nlargest(15, "fold_over_independence")[cols]
        with pd.option_context("display.width", 250,
                               "display.max_colwidth", 26):
            print(top.to_string(index=False))

        print("\n후보 중 두 물질 모두 CYP 기질로 적힌 쌍: %d / %d"
              % (int(s.both_cyp_substrate.sum()), len(s)))
        wsh = s[s.n_shared_targets.fillna(0) > 0]
        print("후보 중 측정된 공유 표적이 있는 쌍: %d / %d" % (len(wsh), len(s)))
        print("\n서로 다른 물질쌍 %d개가 후보에 들어 있다"
              % s[["drug_a", "drug_b"]].drop_duplicates().shape[0])
    print("\n저장: %s / %s" % (p1, p2))


if __name__ == "__main__":
    main()
