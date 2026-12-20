# -*- coding: utf-8 -*-
"""Norén 의 Omega 로 상호작용을 다시 잰다. 39 의 Bliss 를 대체하는 계산이다.

왜 다시 재는가
  Noren GN, Sundberg R, Bate A, Edwards IR.
  "A statistical methodology for drug-drug interaction surveillance."
  Statistics in Medicine 2008;27(16):3057-70. doi:10.1002/sim.3247

  이 논문의 주장은 우리 39 를 정면으로 겨냥한다. 기존 상호작용 탐지법이
  잘 안 된 이유가 "상호작용이 없다 = 위험이 곱셈으로 결합한다" 라고 가정한
  데 있다는 것이다. 우리가 쓴 Bliss 독립(p_a + p_b - p_a*p_b)이 바로 그
  곱셈 모형이다. Omega 는 대신 **덧셈** 위험 모형을 귀무가설로 둔다.

차이가 어디서 나는가
  39 의 p_a 는 그 약의 **모든** 보고에서 계산했다. 상대 약이 같이 적힌
  보고까지 분자와 분모에 들어가 있다. Omega 는 네 칸을 나눈다.
      f11  두 약이 다 적힌 보고에서 그 반응의 비율 (관측)
      f10  A 는 있고 B 는 없는 보고에서의 비율
      f01  B 는 있고 A 는 없는 보고에서의 비율
      f00  둘 다 없는 보고에서의 비율 (배경)
  기대값은 max(f10 + f01 - f00, f10, f01, f00) 이다. 덧셈 초과분을 쓰되
  어떤 단독 비율보다도 낮아지지 않게 막는다. HSA 를 바닥으로 깐 덧셈 모형이다.

  f00 을 빼는 것이 중요하다. 배경에서 이미 흔한 반응이면 그만큼 기대가
  올라간다. 39 에는 이 보정이 없었다.

판정
  Omega025 는 신용구간 하한의 근사다. Omega025 > 0 일 때만 신호로 본다.
  점추정이 아니라 하한으로 자르는 이유는 보고 수가 적은 조합이 큰 비를
  우연히 내기 때문이다.

이 계산은 새로 받아오는 자료가 없다. 이미 모은 네 CSV 의 칸을 다시
나눌 뿐이다.
"""
import os
import sys

import numpy as np
import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
TODAY = pd.Timestamp.today().strftime("%Y-%m-%d")
A = 0.5   # Noren 의 수축 상수

CITE = ("Noren GN et al. A statistical methodology for drug-drug interaction "
        "surveillance. Stat Med 2008;27:3057-70. doi:10.1002/sim.3247")
LIMIT = ("Omega 는 덧셈 위험 모형을 귀무가설로 둔다. FAERS 동시보고는 동시복용이 "
         "아니며, 적응증 교란과 보고 경로 편향을 보정하지 못한다. "
         "Omega025 > 0 은 신호 후보이지 상호작용의 증명이 아니다.")


def main():
    t = pd.read_csv(os.path.join(DATA, "39_synergy_tests_all.csv"),
                    encoding="utf-8-sig")
    s = pd.read_csv(os.path.join(DATA, "03e_single_outcomes.csv"),
                    encoding="utf-8-sig")

    one = s.set_index(["substance", "reaction_pt"])
    N = float(s.faers_total_reports.dropna().iloc[0])
    glob = s.groupby("reaction_pt").n_reaction_global.max()
    print("FAERS 전체 보고 %d건, 반응 %d종" % (N, len(glob)))

    rows, skipped = [], 0
    for _, r in t.iterrows():
        try:
            a = one.loc[(r.drug_a, r.reaction_pt)]
            b = one.loc[(r.drug_b, r.reaction_pt)]
        except KeyError:
            skipped += 1
            continue
        nA, kA = float(a.n_substance_reports), float(a.n_substance_with_reaction)
        nB, kB = float(b.n_substance_reports), float(b.n_substance_with_reaction)
        n11, k11 = float(r.n_pair_reports), float(r.n_pair_with_reaction)
        NE = float(glob.get(r.reaction_pt, np.nan))
        if not np.isfinite(NE) or n11 <= 0:
            skipped += 1
            continue

        # 네 칸으로 나눈다. 쌍 보고는 단독 보고 안에 포함되어 있으므로 뺀다.
        nA0, kA0 = nA - n11, kA - k11          # A 있고 B 없음
        nB0, kB0 = nB - n11, kB - k11          # B 있고 A 없음
        n00 = N - nA - nB + n11                 # 둘 다 없음
        k00 = NE - kA - kB + k11
        if min(nA0, nB0, n00) <= 0 or min(kA0, kB0, k00) < 0:
            skipped += 1
            continue

        f10, f01, f00 = kA0 / nA0, kB0 / nB0, k00 / n00
        f_exp = max(f10 + f01 - f00, f10, f01, f00)
        E111 = n11 * f_exp
        om = np.log2((k11 + A) / (E111 + A))
        # Noren 2008 의 하한 근사 (IC025 와 같은 꼴)
        om025 = om - 3.3 * (k11 + A) ** -0.5 - 2.0 * (k11 + A) ** -1.5

        rows.append({
            "drug_a": r.drug_a, "drug_b": r.drug_b,
            "class_pair": r.class_pair, "ao_group": r.ao_group,
            "reaction_pt": r.reaction_pt,
            "n_pair_reports": int(n11), "n_pair_with_reaction": int(k11),
            "f11_observed": k11 / n11, "f10_a_only": f10, "f01_b_only": f01,
            "f00_background": f00, "f_expected_additive": f_exp,
            "expected_count": E111, "omega": om, "omega_025": om025,
            "omega_signal": bool(om025 > 0),
            "bliss_fold": (r.p_obs / r.p_exp_bliss)
            if r.p_exp_bliss and r.p_exp_bliss > 0 else np.nan,
            "bliss_candidate": bool(r.synergy_candidate),
            "source_db": "openFDA FAERS", "method_citation": CITE,
            "retrieved_date": TODAY, "limitation": LIMIT,
        })

    o = pd.DataFrame(rows)
    o.to_csv(os.path.join(DATA, "39c_omega_interaction.csv"),
             index=False, encoding="utf-8-sig")
    print("계산한 쌍-반응 %d개, 계산 불가 %d개" % (len(o), skipped))

    sig = o[o.omega_signal]
    print("\nOmega025 > 0 인 신호 %d개 (Bliss 후보는 %d개였다)"
          % (len(sig), int(o.bliss_candidate.sum())))

    both = o[o.omega_signal & o.bliss_candidate]
    only_b = o[o.bliss_candidate & ~o.omega_signal]
    only_o = o[o.omega_signal & ~o.bliss_candidate]
    print("   둘 다 통과       %d" % len(both))
    print("   Bliss 만 통과    %d  (덧셈 귀무가설에서는 탈락)" % len(only_b))
    print("   Omega 만 통과    %d  (Bliss 가 놓친 것)" % len(only_o))

    print("\nOmega 상위 15개")
    top = o.nlargest(15, "omega_025")
    for _, r in top.iterrows():
        print("   %-13s + %-15s %-24s Om %5.2f (025 %5.2f) "
              "f11 %.3f 기대 %.3f  %3d/%4d  Bliss %6.1f배 %s"
              % (r.drug_a, r.drug_b, r.reaction_pt[:24], r.omega, r.omega_025,
                 r.f11_observed, r.f_expected_additive,
                 r.n_pair_with_reaction, r.n_pair_reports,
                 r.bliss_fold, "통과" if r.bliss_candidate else "탈락"))

    print("\nBliss 상위 10개가 Omega 에서 어떻게 되었나")
    for _, r in o.nlargest(10, "bliss_fold").iterrows():
        print("   %-13s + %-15s %-24s Bliss %6.1f배 -> Om025 %6.2f  %s"
              % (r.drug_a, r.drug_b, r.reaction_pt[:24], r.bliss_fold,
                 r.omega_025, "신호 유지" if r.omega_signal else "탈락"))

    print("\n계열 쌍별 Omega 신호")
    g = o.groupby("class_pair").agg(
        tested=("omega", "size"), signals=("omega_signal", "sum"),
        median_omega=("omega", "median"))
    g["pct"] = (100 * g.signals / g.tested).round(1)
    print(g.sort_values("signals", ascending=False).to_string())

    print("\n저장: data/39c_omega_interaction.csv")


if __name__ == "__main__":
    main()
