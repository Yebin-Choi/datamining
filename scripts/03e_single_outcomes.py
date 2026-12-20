# -*- coding: utf-8 -*-
"""물질 **하나씩** 의 결과어 빈도. 조합 효과를 말하려면 이것이 있어야 한다.

왜 이것이 빠져 있었나
  격자(03d)는 쌍마다 ROR 을 내는데, 그 ROR 은 "쌍이 적힌 보고" 를 FAERS
  전체와 견준 값이다. 그러면 벤조 둘이 적힌 보고에서 진정 관련 이상반응이
  많이 나오는 것은 **조합 때문인지 벤조 때문인지** 구분이 안 된다.

  강의자료 w2-2 가 이 점을 이미 못 박고 있다:
    "PROVEN SYNERGY: BLOCKED UNTIL COMBINATION DATA:
     A alone, B alone, A+B, null model."
  우리에게 A+B 는 있었고 A 단독, B 단독, null model 이 없었다.

무엇을 모으는가
  물질 32종 x 결과어 20개 = 640 칸. 각 물질이 단독으로 적힌 보고에서
  그 결과어가 몇 번 나오는지. 이것으로 쌍의 ROR 을 **두 단독 ROR 에서
  기대되는 값** 과 견줄 수 있다.

null model
  두 약이 서로 영향을 주지 않는다면, 쌍에서의 ROR 은 대략 두 단독 ROR 중
  큰 쪽을 넘지 않는다고 본다(독립 작용). 이보다 크면 더 볼 거리가 있고,
  작으면 조합 탓으로 돌릴 근거가 없다. **이것은 상승작용의 증명이 아니라
  기준선이다.** 자발보고에는 노출 분모가 없어 증명은 애초에 불가능하다.

출력  data/03e_single_outcomes.csv
"""
import os
import sys
import time

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _openfda as of
import importlib.util

DATA = of.DATA
RETRIEVED = time.strftime("%Y-%m-%d")


def load_terms():
    """03d 가 쓴 결과어 목록을 그대로 쓴다. 두 벌로 갈라지면 비교가 깨진다."""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "03d_class_control_grid.py")
    spec = importlib.util.spec_from_file_location("grid", p)
    m = importlib.util.module_from_spec(spec)
    sys.modules["grid"] = m
    spec.loader.exec_module.__self__ if False else None
    src = open(p, encoding="utf-8").read()
    ns = {"__file__": p}
    exec(src[:src.index("def ")], ns)
    groups = [("respiratory", ns["AO_RESP"]), ("neurotoxicity", ns["AO_NEURO"]),
              ("contrast", ns["AO_CONTRAST"])]
    return [(t, g) for g, ts in groups for t in ts]


def main():
    s = pd.read_csv(os.path.join(DATA, "03d_class_singles.csv"),
                    encoding="utf-8-sig")
    terms = load_terms()
    print("물질 %d종 x 결과어 %d개 = %d칸"
          % (len(s), len(terms), len(s) * len(terms)))

    total = of.total(None)
    jobs = [(r.substance, r.grid_class, int(r.n_reports), t, grp)
            for _, r in s.iterrows() for t, grp in terms]

    def one(j):
        sub, cls, n, t, grp = j
        return of.total(of.q_sub(sub) + "+AND+" + of.q_rx(t))

    hits = of.pmap(one, jobs, label="단독x결과어")

    rows = []
    for (sub, cls, n, t, grp), h in zip(jobs, hits):
        h = h or 0
        gl = None
        rows.append({"substance": sub, "grid_class": cls, "reaction_pt": t,
                     "ao_group": grp, "n_substance_reports": n,
                     "n_substance_with_reaction": h,
                     "pct_of_substance_reports": round(100.0 * h / n, 3) if n else None,
                     "faers_total_reports": total,
                     "source_db": "openFDA FAERS",
                     "source_url": "https://api.fda.gov/drug/event.json",
                     "retrieved_date": RETRIEVED,
                     "limitation": ("reports naming this substance, alone or with "
                                    "others; FAERS has no exposure denominator")})
    out = pd.DataFrame(rows)

    # 단독 ROR. 격자와 같은 Haldane-Anscombe 보정, 같은 비교군(FAERS 나머지).
    glob = {}
    for t, grp in terms:
        glob[t] = of.total(of.q_rx(t)) or 0
    out["n_reaction_global"] = out.reaction_pt.map(glob)
    a = out.n_substance_with_reaction + 0.5
    b = out.n_substance_reports - out.n_substance_with_reaction + 0.5
    c = out.n_reaction_global - out.n_substance_with_reaction + 0.5
    d = (out.faers_total_reports - out.n_substance_reports
         - out.n_reaction_global + out.n_substance_with_reaction + 0.5)
    out["ror_single"] = ((a * d) / (b * c)).round(4)
    out["ror_definition"] = ("reporting odds ratio of the term within reports "
                             "naming this one substance, against the rest of FAERS; "
                             "Haldane-Anscombe 0.5")
    out.to_csv(os.path.join(DATA, "03e_single_outcomes.csv"),
               index=False, encoding="utf-8-sig")

    print("\n계열별 단독 ROR 중앙값")
    print(out.pivot_table(index="grid_class", columns="ao_group",
                          values="ror_single", aggfunc="median").round(2).to_string())
    print("\n호흡억제 단독 ROR 상위 10")
    r = out[out.ao_group == "respiratory"].nlargest(10, "ror_single")
    for _, x in r.iterrows():
        print("  %-16s %-24s %8.1f" % (x.substance, x.reaction_pt[:24], x.ror_single))


if __name__ == "__main__":
    main()
