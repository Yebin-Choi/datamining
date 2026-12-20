# -*- coding: utf-8 -*-
"""살아남은 조합에 네 칸 교차표로 상호작용 오즈비와 신뢰구간을 붙인다.

왜 배수를 버리는가
  "독립 기대의 50배" 에는 신뢰구간이 없다. 효과 크기로 읽히기 쉽고,
  39 에서 실제로 그렇게 읽혔다. 그리고 분모가 작을수록 배수가 커지는
  설계라 순위가 희귀한 순이 된다.

  네 칸 교차표는 다르다. 보고 전체를 노출 네 칸으로 나누고 각 칸에서
  반응이 적힌 비율을 본다.
      n11 둘 다 / n10 A만 / n01 B만 / n00 둘 다 아님
  상호작용 오즈비는
      OR_int = (OR11) / (OR10 * OR01)
  이고, 1 이면 두 약의 효과가 곱셈으로 결합한다는 뜻이다. 1 보다 크면
  곱셈 기대를 넘는다. 신뢰구간이 나오므로 정밀도를 같이 읽을 수 있다.

  문헌 조사에서 확인한 것: 오피오이드 x 벤조디아제핀 과량복용에 대해
  RERI 나 상승지수 같은 **상호작용 항**을 보고한 코호트 연구가 없다.
  코호트가 내는 것은 "오피오이드 단독 대비" 위험비이고 그것은 층화된
  효과이지 상호작용이 아니다. 그래서 이 계산에 의미가 있다.

같이 재는 것
  FDA 가 2016년 박스 경고를 붙인 고용량 벤조 + 오피오이드 쌍들을 같은
  방법으로 잰다. 이들이 어떻게 나오는지가 방법 자체의 검산이다.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _openfda as of  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
TODAY = pd.Timestamp.today().strftime("%Y-%m-%d")

# 박스 경고가 붙은 조합. 방법의 검산용이다.
BOXED = [("alprazolam", "oxycodone"), ("lorazepam", "oxycodone"),
         ("alprazolam", "hydrocodone"), ("clonazepam", "oxycodone"),
         ("diazepam", "oxycodone")]
BOXED_RX = "RESPIRATORY DEPRESSION"

LIMIT = ("네 칸 교차표는 보고 집단 안의 연관이다. 처방 모집단이 아니므로 "
         "교란을 보정하지 못한다. 오즈비 1 은 곱셈 기대와 같다는 뜻이지 "
         "약리적 무상호작용의 증명이 아니다.")


def cells(a, b, rx):
    """노출 네 칸과 각 칸의 반응 수를 센다. 뺄셈으로 겹침을 없앤다."""
    qa, qb, qr = of.q_sub(a), of.q_sub(b), of.q_rx(rx)
    N = of.total() or 0
    nA = of.total(qa) or 0
    nB = of.total(qb) or 0
    n11 = of.total(qa + "+AND+" + qb) or 0
    kA = of.total(qa + "+AND+" + qr) or 0
    kB = of.total(qb + "+AND+" + qr) or 0
    k11 = of.total(qa + "+AND+" + qb + "+AND+" + qr) or 0
    NE = of.total(qr) or 0
    n10, k10 = nA - n11, kA - k11
    n01, k01 = nB - n11, kB - k11
    n00 = N - nA - nB + n11
    k00 = NE - kA - kB + k11
    return dict(n11=n11, k11=k11, n10=n10, k10=k10, n01=n01, k01=k01,
                n00=n00, k00=k00)


def interaction_or(c):
    """곱셈 기대 대비 상호작용 오즈비와 95% 신뢰구간. Haldane 0.5 보정."""
    a = {k: v + 0.5 for k, v in c.items()}
    o11 = a["k11"] / (a["n11"] - a["k11"])
    o10 = a["k10"] / (a["n10"] - a["k10"])
    o01 = a["k01"] / (a["n01"] - a["k01"])
    o00 = a["k00"] / (a["n00"] - a["k00"])
    ratio = (o11 / o00) / ((o10 / o00) * (o01 / o00))
    se = np.sqrt(sum(1.0 / a["k%s" % s] + 1.0 / (a["n%s" % s] - a["k%s" % s])
                     for s in ("11", "10", "01", "00")))
    return ratio, ratio * np.exp(-1.96 * se), ratio * np.exp(1.96 * se)


def main():
    d = pd.read_csv(os.path.join(DATA, "39d_dedup_screen.csv"),
                    encoding="utf-8-sig")
    surv = d[d.survives]
    jobs = [(r.drug_a, r.drug_b, r.reaction_pt, "survivor",
             float(r.est_distinct_cases), float(r.fold_over_independence))
            for _, r in surv.iterrows()]
    jobs += [(a, b, BOXED_RX, "boxed_warning_reference", np.nan, np.nan)
             for a, b in BOXED]
    print("상호작용 오즈비를 낸다. 살아남은 조합 %d개 + 박스 경고 참조 %d개"
          % (len(surv), len(BOXED)))

    def run(j):
        a, b, rx, kind, cases, fold = j
        c = cells(a, b, rx)
        r, lo, hi = interaction_or(c)
        return {"drug_a": a, "drug_b": b, "reaction_pt": rx, "group": kind,
                "est_distinct_cases": cases, "fold_over_independence": fold,
                "interaction_or": r, "ci_low": lo, "ci_high": hi,
                "significant": bool(lo > 1 or hi < 1),
                "direction": ("above multiplicative" if lo > 1
                              else ("below multiplicative" if hi < 1
                                    else "not distinguishable")),
                **c, "source_db": "openFDA FAERS", "retrieved_date": TODAY,
                "limitation": LIMIT}

    rows = of.pmap(run, jobs, label="교차표")
    o = pd.DataFrame(rows)
    o.to_csv(os.path.join(DATA, "39e_interaction_or.csv"),
             index=False, encoding="utf-8-sig")

    for g, lab in [("survivor", "네 관문을 통과한 조합"),
                   ("boxed_warning_reference", "FDA 박스 경고 조합 (검산)")]:
        s = o[o.group == g]
        if not len(s):
            continue
        print("\n%s" % lab)
        print("%-13s %-13s %-24s %10s %22s %s"
              % ("약 A", "약 B", "반응", "상호작용 OR", "95% 신뢰구간", "판정"))
        for _, r in s.sort_values("interaction_or", ascending=False).iterrows():
            print("%-13s %-13s %-24s %10.2f   %8.2f - %8.2f   %s"
                  % (r.drug_a, r.drug_b, r.reaction_pt[:24], r.interaction_or,
                     r.ci_low, r.ci_high,
                     "곱셈 기대 초과" if r.ci_low > 1 else
                     ("곱셈 기대 미만" if r.ci_high < 1 else "구분 안 됨")))
            print("    네 칸: 둘 다 %d건 중 %d / A만 %d 중 %d / B만 %d 중 %d"
                  % (r.n11, r.k11, r.n10, r.k10, r.n01, r.k01))
    print("\n저장: data/39e_interaction_or.csv")


if __name__ == "__main__":
    main()
