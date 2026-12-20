# -*- coding: utf-8 -*-
"""
독성 단위 합산(toxic unit summation)으로 쌍의 급성 독성을 예측하고,
그 예측이 임상 등급과 FAERS 신호를 설명하는지 본다.

왜 이것을 하는가
  38 에서 기전에 따라 기준선을 골랐지만, 그건 결합 친화도(Ki) 기준이었다.
  혼합독성학의 가장 고전적인 정량 방법은 독성 단위 합산이다. 성분마다
  "치사량의 몇 분의 일을 썼는가" 를 독성 단위로 환산해 더하고, 합이 1이 되면
  혼합물이 그 효과를 낸다고 본다. 농도가산의 용량 버전이다.

  ICE(EPA invitroDB)가 급성 경구 독성값을 준다. 실험 LD50 과 CATMoS 로 예측한
  값 두 가지인데, **절대 섞지 않는다.** 예측값은 예측값으로만 센다.

  1:1 등독성 혼합의 예측 LD50 은 조화평균이다.
      1/LD50_mix = 0.5/LD50_a + 0.5/LD50_b

무엇을 묻는가
  이 고전적 예측이 DDInter 의 임상 중증도 등급이나 FAERS 호흡 신호를
  설명하는가. 설명하지 못한다면, 그것이 결과다. 급성 경구 치사독성과
  치료용량에서의 호흡 억제는 다른 현상이라는 뜻이기 때문이다.

한계
  LD50 은 설치류 급성 경구 치사량이다. 사람이 치료용량에서 겪는 호흡 억제와
  같은 것이 아니다. 경로도 종도 종점도 다르다. 그래서 이 표는 "고전적
  혼합독성 모형이 임상 조합 위험을 재현하는가" 라는 질문의 답이지
  "이 조합의 사람 독성" 이 아니다. CATMoS 예측값은 모형 출력이지 측정이 아니다.
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr, mannwhitneyu

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
TODAY = pd.Timestamp.today().strftime("%Y-%m-%d")

LIMIT = ("LD50 은 설치류 급성 경구 치사량이라 치료용량에서의 호흡 억제와 다른 종점이다. "
         "실험값과 CATMoS 예측값을 섞지 않았다. 예측값은 모형 출력이지 측정이 아니다.")


def num(x):
    try:
        v = float(str(x).strip().split()[0])
        return v if v > 0 else np.nan
    except Exception:
        return np.nan


def main():
    ice = pd.read_csv(os.path.join(DATA, "23_ice_all_endpoints.csv"),
                      encoding="utf-8-sig", low_memory=False)
    singles = pd.read_csv(os.path.join(DATA, "03d_class_singles.csv"),
                          encoding="utf-8-sig")
    cmap = dict(zip(singles["substance"], singles["grid_class"]))

    ld = ice[(ice["endpoint"].astype(str).str.strip() == "LD50")].copy()
    ld["value_num"] = ld["value"].map(num)
    ld = ld[ld["value_num"].notna()]
    ld["is_predicted"] = ld["assay"].astype(str).str.contains("CATMoS", case=False)

    exp = (ld[~ld["is_predicted"]].groupby("substance")["value_num"]
           .median().rename("ld50_experimental_mgkg"))
    pred = (ld[ld["is_predicted"]].groupby("substance")["value_num"]
            .median().rename("ld50_catmos_mgkg"))
    tox = pd.concat([exp, pred], axis=1).reset_index()
    tox["grid_class"] = tox["substance"].map(cmap)
    tox.to_csv(os.path.join(DATA, "25_ld50_by_substance.csv"),
               index=False, encoding="utf-8-sig")

    print("급성 경구 LD50 이 있는 물질")
    print("  실험값 %d개, CATMoS 예측값 %d개, 둘 다 %d개"
          % (int(tox["ld50_experimental_mgkg"].notna().sum()),
             int(tox["ld50_catmos_mgkg"].notna().sum()),
             int((tox["ld50_experimental_mgkg"].notna()
                  & tox["ld50_catmos_mgkg"].notna()).sum())))
    print(tox.sort_values("grid_class").to_string(index=False))

    both = tox.dropna(subset=["ld50_experimental_mgkg", "ld50_catmos_mgkg"])
    if len(both) >= 4:
        rho, p = spearmanr(both["ld50_experimental_mgkg"], both["ld50_catmos_mgkg"])
        ratio = (both["ld50_catmos_mgkg"] / both["ld50_experimental_mgkg"])
        worst = both.loc[(ratio - 1).abs().idxmax()]
        print("\n실험값과 예측값: 순위상관 rho=%.3f p=%.4g (n=%d)." % (rho, p, len(both)))
        print("  순위는 잘 맞지만 개별 값은 어긋난다. 가장 큰 차이는 %s "
              "(실험 %.0f, 예측 %.0f, %.1f배)."
              % (worst["substance"], worst["ld50_experimental_mgkg"],
                 worst["ld50_catmos_mgkg"],
                 worst["ld50_catmos_mgkg"] / worst["ld50_experimental_mgkg"]))
        print("  순위가 맞는 것과 값을 섞어도 되는 것은 다르다. 따로 센다.")

    nulls = pd.read_csv(os.path.join(DATA, "35_pair_all_nulls.csv"),
                        encoding="utf-8-sig")
    dd = pd.read_csv(os.path.join(DATA, "05_ddinter_pairs.csv"), encoding="utf-8-sig")
    sev = {(min(a, b), max(a, b)): s for a, b, s in
           zip(dd["drug_a"], dd["drug_b"], dd["severity"])}

    resp = nulls[nulls["ao_group"] == "respiratory"]
    pair_ror = (resp.groupby(["drug_a", "drug_b"])[["hsa", "bliss"]]
                .median().reset_index())

    rows = []
    for src, col in (("experimental", "ld50_experimental_mgkg"),
                     ("catmos_predicted", "ld50_catmos_mgkg")):
        m = dict(zip(tox["substance"], tox[col]))
        for _, r in pair_ror.iterrows():
            a, b = r["drug_a"], r["drug_b"]
            la, lb = m.get(a, np.nan), m.get(b, np.nan)
            if not (np.isfinite(la) and np.isfinite(lb)):
                continue
            ca = 1.0 / (0.5 / la + 0.5 / lb)      # 1:1 등독성 혼합, 조화평균
            hsa = min(la, lb)                      # 더 독한 쪽 단독
            rows.append({
                "drug_a": a, "drug_b": b,
                "class_pair": "-".join(sorted([cmap.get(a, ""), cmap.get(b, "")])),
                "ld50_source": src,
                "ld50_a_mgkg": round(la, 2), "ld50_b_mgkg": round(lb, 2),
                "ca_predicted_mixture_ld50_mgkg": round(ca, 2),
                "more_toxic_single_ld50_mgkg": round(hsa, 2),
                "ca_over_hsa": round(ca / hsa, 4),
                "ddinter_severity": sev.get((min(a, b), max(a, b)), ""),
                "faers_hsa_respiratory": round(float(r["hsa"]), 4),
                "faers_bliss_respiratory": round(float(r["bliss"]), 4),
                "source_db": "NICEATM ICE acute oral toxicity + openFDA FAERS + DDInter",
                "retrieved_date": TODAY, "limitation": LIMIT,
            })

    out = pd.DataFrame(rows)
    p1 = os.path.join(DATA, "25_toxic_units_pairs.csv")
    out.to_csv(p1, index=False, encoding="utf-8-sig")
    print("\n독성 단위 예측을 낸 쌍 %d행 (자료원별)" % len(out))
    if out.empty:
        print("LD50 이 양쪽에 있는 쌍이 없어 여기서 멈춘다. 공백으로 기록한다.")
        return
    print(out.groupby("ld50_source")["drug_a"].count().to_string())

    for src in out["ld50_source"].unique():
        s = out[out["ld50_source"] == src]
        print("\n[%s] 계열 쌍별 농도가산 예측 혼합 LD50 중앙값 (mg/kg, 작을수록 독함)"
              % src)
        g = (s.groupby("class_pair")["ca_predicted_mixture_ld50_mgkg"]
             .agg(["size", "median"]).round(1))
        print(g.to_string())

        maj = s[s["ddinter_severity"] == "Major"]["ca_predicted_mixture_ld50_mgkg"]
        oth = s[s["ddinter_severity"].isin(["Moderate", "Unknown"])][
            "ca_predicted_mixture_ld50_mgkg"]
        if len(maj) >= 5 and len(oth) >= 5:
            u, p = mannwhitneyu(maj, oth, alternative="two-sided")
            print("  DDInter Major 쌍의 예측 혼합 LD50 중앙값 %.1f vs 그 외 %.1f, p=%.4g"
                  % (maj.median(), oth.median(), p))
            print("  (쌍 단위라 가짜 반복이 있다. 방향만 읽는다)")

        ok = s[np.isfinite(s["faers_hsa_respiratory"])]
        if len(ok) >= 8:
            rho, p = spearmanr(ok["ca_predicted_mixture_ld50_mgkg"],
                               ok["faers_hsa_respiratory"])
            print("  예측 혼합 LD50 과 FAERS 호흡 HSA 비의 순위상관 rho=%.3f p=%.4g (n=%d)"
                  % (rho, p, len(ok)))

    print("\n저장: %s / %s" % (p1, os.path.join(DATA, "25_ld50_by_substance.csv")))


if __name__ == "__main__":
    main()
