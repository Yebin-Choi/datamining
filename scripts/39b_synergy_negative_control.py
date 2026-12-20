# -*- coding: utf-8 -*-
"""39 의 상승작용 후보가 진짜 신호인지 동시보고 편향인지 가른다.

왜 필요한가
  39 에서 clobazam + hydromorphone 의 호흡억제 비율이 독립 기대의 50배로
  나왔다. 숫자가 크다고 좋아할 일이 아니다. 기대 비율 p_a 는 그 약의 **모든**
  보고에서 계산한 값이고, 두 약이 **함께** 적힌 보고는 애초에 심각한 사례일
  가능성이 높다. 중대한 사건일수록 신고자가 복용 약을 빠짐없이 적기 때문이다.
  그렇다면 어떤 두 약을 짝지어도 비율이 치솟아야 한다.

  그걸 확인하지 않고 "상승작용을 찾았다" 고 쓰면 안 된다.

두 가지 음성 대조
  (가) 짝 대조: 우리 약을 **호흡과 무관한 흔한 약**(메트포르민, 아토르바스타틴
      등)과 짝지어 같은 통계를 낸다. 여기서도 20배가 나오면 그 배수는
      약 조합이 아니라 '함께 보고되었다'는 사실 자체가 만든 것이다.
  (나) 부작용 대조: 우리 조합 그대로 두고 **호흡과 무관한 부작용**(오심, 두통,
      발진, 설사)을 본다. 호흡억제만 올라가고 두통은 안 올라가면 그 상승은
      결과축에 특이적이다.

  둘 다 통과해야 신호라고 말할 수 있다.

한계
  대조약이 정말로 상호작용이 없다는 것은 가정이다. 문헌으로 확인한 것이 아니라
  약리 계열이 다르다는 이유로 골랐다. 그리고 FAERS 의 어떤 분석도 동시복용을
  관측하지 못한다. 이 검정은 '배수가 조합에 특이적인가' 만 가른다.
"""
import csv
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
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
TODAY = pd.Timestamp.today().strftime("%Y-%m-%d")

# 호흡 억제와 약리학적 관련이 없고 보고량이 많아 짝이 생기는 약들.
# 계열이 다르다는 이유로 고른 것이지 상호작용 없음을 문헌으로 확인한 것은 아니다.
CONTROL_DRUGS = ["metformin", "atorvastatin", "levothyroxine", "amlodipine",
                 "omeprazole", "lisinopril", "allopurinol",
                 "hydrochlorothiazide"]
TARGET_RX = "RESPIRATORY DEPRESSION"
CONTROL_RX = ["NAUSEA", "HEADACHE", "RASH", "DIARRHOEA"]

LIMIT = ("대조약이 상호작용이 없다는 것은 약리 계열에 근거한 가정이며 문헌 확인이 "
         "아니다. FAERS 는 동시복용을 관측하지 못한다. 이 검정은 배수가 조합에 "
         "특이적인지만 가른다.")


def pair_search(a, b):
    return of.q_sub(a) + "+AND+" + of.q_sub(b)


def frac(search, rx):
    """search 범위 안에서 rx 가 적힌 비율. (분자, 분모) 를 돌려준다."""
    n = of.total(search)
    if not n:
        return 0, 0
    k = of.total(search + "+AND+" + of.q_rx(rx))
    return (k or 0), n


def main():
    cand = pd.read_csv(os.path.join(DATA, "39_synergy_candidates.csv"),
                       encoding="utf-8-sig")
    resp = cand[(cand.ao_group == "respiratory")
                & (cand.reaction_pt == TARGET_RX)]
    top = (resp.nlargest(8, "fold_over_independence")
           [["drug_a", "drug_b", "fold_over_independence"]]
           .reset_index(drop=True))
    print("검정할 상위 조합 %d개" % len(top))
    print(top.to_string(index=False))

    ours = sorted(set(top.drug_a) | set(top.drug_b))
    print("\n여기에 쓰인 우리 물질 %d종: %s" % (len(ours), ", ".join(ours)))

    # ── 단독 비율: 우리 물질과 대조약, 대상 부작용과 대조 부작용 전부 ─────
    print("\n단독 보고 비율을 받는다 ...")
    singles = {}
    jobs = [(d, rx) for d in ours + CONTROL_DRUGS
            for rx in [TARGET_RX] + CONTROL_RX]

    def one_single(j):
        d, rx = j
        k, n = frac(of.q_sub(d), rx)
        return (d, rx, k, n)

    for d, rx, k, n in of.pmap(one_single, jobs, label="단독"):
        singles[(d, rx)] = (k, n)
        if rx == TARGET_RX:
            print("   %-20s %-24s %7d / %9d = %.5f"
                  % (d, rx, k, n, (k / n) if n else float("nan")))

    def p_single(d, rx):
        k, n = singles.get((d, rx), (0, 0))
        return (k / n) if n else np.nan

    rows = []

    # ── (가) 짝 대조: 우리 물질 x 무관한 흔한 약 ────────────────────────
    print("\n(가) 짝 대조를 받는다 ...")
    pj = [(a, c) for a in ours for c in CONTROL_DRUGS]

    def one_pair(j):
        a, c = j
        k, n = frac(pair_search(a, c), TARGET_RX)
        return (a, c, k, n)

    for a, c, k, n in of.pmap(one_pair, pj, label="짝대조"):
        pa, pb = p_single(a, TARGET_RX), p_single(c, TARGET_RX)
        exp = pa + pb - pa * pb if np.isfinite(pa) and np.isfinite(pb) else np.nan
        obs = (k / n) if n else np.nan
        rows.append({
            "control_type": "unrelated_partner_drug", "drug_a": a, "drug_b": c,
            "reaction_pt": TARGET_RX, "n_pair_reports": n,
            "n_pair_with_reaction": k, "p_obs": obs, "p_exp_bliss": exp,
            "fold_over_independence": (obs / exp) if (exp and exp > 0) else np.nan,
        })

    # ── (나) 부작용 대조: 우리 조합 x 무관한 부작용 ─────────────────────
    print("(나) 부작용 대조를 받는다 ...")
    rj = [(r.drug_a, r.drug_b, rx) for _, r in top.iterrows()
          for rx in [TARGET_RX] + CONTROL_RX]

    def one_rx(j):
        a, b, rx = j
        k, n = frac(pair_search(a, b), rx)
        return (a, b, rx, k, n)

    for a, b, rx, k, n in of.pmap(one_rx, rj, label="부작용대조"):
        pa, pb = p_single(a, rx), p_single(b, rx)
        exp = pa + pb - pa * pb if np.isfinite(pa) and np.isfinite(pb) else np.nan
        obs = (k / n) if n else np.nan
        rows.append({
            "control_type": ("our_pair_target_reaction" if rx == TARGET_RX
                             else "our_pair_unrelated_reaction"),
            "drug_a": a, "drug_b": b, "reaction_pt": rx,
            "n_pair_reports": n, "n_pair_with_reaction": k,
            "p_obs": obs, "p_exp_bliss": exp,
            "fold_over_independence": (obs / exp) if (exp and exp > 0) else np.nan,
        })

    out = pd.DataFrame(rows)
    out["source_db"] = "openFDA FAERS"
    out["retrieved_date"] = TODAY
    out["limitation"] = LIMIT
    p = os.path.join(DATA, "39b_synergy_negative_control.csv")
    out.to_csv(p, index=False, encoding="utf-8-sig")

    print("\n" + "=" * 70)
    print("배수 분포 (중앙값, 사분위, 최대). 1 이면 독립 기대와 같다.")
    for t, g in out.groupby("control_type"):
        v = g.fold_over_independence.replace([np.inf, -np.inf], np.nan).dropna()
        if len(v):
            print("   %-32s n=%3d  중앙값 %7.2f  Q1 %6.2f  Q3 %7.2f  최대 %8.2f"
                  % (t, len(v), v.median(), v.quantile(.25), v.quantile(.75),
                     v.max()))

    print("\n우리 조합의 호흡억제 배수 대 같은 조합의 무관한 부작용 배수")
    a = out[out.control_type == "our_pair_target_reaction"]
    b = out[out.control_type == "our_pair_unrelated_reaction"]
    for _, r in a.iterrows():
        o = b[(b.drug_a == r.drug_a) & (b.drug_b == r.drug_b)]
        ov = o.fold_over_independence.replace([np.inf, -np.inf], np.nan).dropna()
        print("   %-14s + %-14s  호흡 %7.2f   무관한 부작용 중앙값 %6.2f (n=%d)"
              % (r.drug_a, r.drug_b, r.fold_over_independence,
                 ov.median() if len(ov) else float("nan"), len(ov)))

    print("\n판정 기준")
    c = out[out.control_type == "unrelated_partner_drug"]
    cv = c.fold_over_independence.replace([np.inf, -np.inf], np.nan).dropna()
    av = a.fold_over_independence.replace([np.inf, -np.inf], np.nan).dropna()
    bv = b.fold_over_independence.replace([np.inf, -np.inf], np.nan).dropna()
    print("   무관한 약과 짝지었을 때 중앙값 %.2f" % (cv.median() if len(cv) else float("nan")))
    print("   우리 조합 호흡억제 중앙값      %.2f" % (av.median() if len(av) else float("nan")))
    print("   우리 조합 무관한 부작용 중앙값 %.2f" % (bv.median() if len(bv) else float("nan")))
    if len(cv) and len(av):
        print("\n   짝 대조 대비 우리 조합 배수비: %.1f" % (av.median() / cv.median())
              if cv.median() else "")
    print("\n저장: %s" % p)


if __name__ == "__main__":
    main()
