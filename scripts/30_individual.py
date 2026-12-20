# -*- coding: utf-8 -*-
"""
S6, 개인별 부작용 차이. 과제 필수내용 5번.

151,153건의 보고에서 성별,연령,체중,보고국가,병용 약물 수에 따라 호흡 억제가 보고될
확률이 어떻게 달라지는지 본다.

세 가지를 조심한다.

1. **분모가 없다.** 이것은 "호흡 억제가 보고된 보고의 비율"이고 "호흡 억제가 생길
   확률"이 아니다. 여기서 쓰는 비율의 분모는 전부 *보고* 이며 *환자* 나 *복용자* 가
   아니다. 그래서 변수명에 reported 를 붙인다.

2. **공변량이 무작위로 결측이 아니다.** 체중은 약 66%, 연령은 약 24%가 결측이고,
   기록된 보고가 기록되지 않은 보고의 대표가 아니다. 그래서 결측을 버리지 않고
   "결측" 자체를 하나의 수준으로 넣어 비교한다.

3. **parquet 의 n_opioids/n_benzos/opioids_present/benzos_present 로 층화하지
   않는다.** 완전일치 분류여서 151,153행 중 70,331행이 n_opioids=0 으로 잘못
   떨어진다(출처 감사 치명-2, 11_repair_layer3.py 참조). 약물 수준 층화는 API
   질의에서 와야 한다.

Allometry 에 대하여
  청소율이 체중의 0.75 승에 비례한다는 관계는 체중 층화를 **정당화하는 근거**로만
  쓴다. 체중이 2/3 결측이고 용량 정보가 없으므로, 이 데이터로 개인별 약동학을
  적합하는 것은 불가능하다. 적합하지 않는다.

출력
  ../data/30_individual_distributions.csv   층별 보고 비율
  ../data/30_individual_model.csv           로지스틱 회귀 계수
  ../data/30_individual_missingness.csv
"""
import math
import os
import sys
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
PQ = os.path.join(DATA, "03_faers_reports.parquet")
RETRIEVED = pd.Timestamp.today().strftime("%Y-%m-%d")

DENOM_NOTE = ("Denominator is REPORTS, not patients and not people exposed. FAERS has "
              "no exposure denominator, so none of these numbers is an incidence or a "
              "risk.")


def age_band(v):
    if pd.isna(v):
        return "missing"
    for lo, hi, lab in [(0, 18, "0-17"), (18, 45, "18-44"), (45, 65, "45-64"),
                        (65, 75, "65-74"), (75, 200, "75+")]:
        if lo <= v < hi:
            return lab
    return "missing"


def weight_band(v):
    if pd.isna(v) or v <= 0:
        return "missing"
    for lo, hi, lab in [(0, 50, "<50kg"), (50, 70, "50-69kg"), (70, 90, "70-89kg"),
                        (90, 500, "90kg+")]:
        if lo <= v < hi:
            return lab
    return "missing"


def sex_label(v):
    return {1: "male", 1.0: "male", 2: "female", 2.0: "female"}.get(v, "missing")


def main():
    # patientweight / patientsex 는 FAERS 원문에서 문자열로 오는 경우가 있다.
    # 숫자로 강제하고 변환 실패는 결측으로 둔다, 임의로 0 으로 만들지 않는다.
    cols = ["ao_respiratory_depression", "ao_somnolence", "ao_sedation", "ao_coma",
            "ao_death", "patientsex", "age_years", "patientweight",
            "primarysourcecountry", "n_drugs", "is_serious", "partition_year"]
    df = pd.read_parquet(PQ, columns=cols)
    print("보고 %s건" % f"{len(df):,}")

    for c in ("age_years", "patientweight", "n_drugs"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["patientsex"] = pd.to_numeric(df.patientsex, errors="coerce")
    df["sex"] = df.patientsex.map(sex_label)
    df["age_band"] = df.age_years.map(age_band)
    df["weight_band"] = df.patientweight.map(weight_band)
    df["country"] = df.primarysourcecountry.fillna("missing").replace("", "missing")
    df["polypharmacy"] = pd.cut(df.n_drugs.fillna(0),
                                [-1, 1, 3, 6, 10, 1e9],
                                labels=["1", "2-3", "4-6", "7-10", "11+"])
    df["ao"] = df.ao_respiratory_depression.fillna(False).astype(bool).astype(int)

    # ── 결측 구조 ─────────────────────────────────────────────────────
    miss = []
    for c, lab in [("patientsex", "sex"), ("age_years", "age"),
                   ("patientweight", "weight"),
                   ("primarysourcecountry", "reporter country")]:
        n = int(df[c].isna().sum() + (df[c] == "").sum()
                if df[c].dtype == object else df[c].isna().sum())
        # 결측 여부가 결과와 상관이 있는가, 있으면 결측이 무작위가 아니다
        flag = df[c].isna()
        miss.append({"covariate": lab, "n_missing": n,
                     "fraction_missing": round(n / len(df), 4),
                     "ao_reported_rate_when_present": round(df.loc[~flag, "ao"].mean(), 5),
                     "ao_reported_rate_when_missing": round(df.loc[flag, "ao"].mean(), 5)
                                                      if flag.any() else None,
                     "missing_is_informative":
                         bool(flag.any() and abs(df.loc[~flag, "ao"].mean()
                                                 - df.loc[flag, "ao"].mean()) > 0.002)})
    md = pd.DataFrame(miss)
    md["why_it_matters"] = (
        "If the AO rate differs between reports that record a covariate and reports "
        "that do not, the covariate is not missing at random and dropping those rows "
        "would bias the comparison. Missing is therefore kept as its own level.")
    md["denominator_note"] = DENOM_NOTE
    md.to_csv(os.path.join(DATA, "30_individual_missingness.csv"),
              index=False, encoding="utf-8-sig")
    print("\n공변량 결측 구조")
    print(md[["covariate", "fraction_missing", "ao_reported_rate_when_present",
              "ao_reported_rate_when_missing", "missing_is_informative"]]
          .to_string(index=False))

    # ── 층별 보고 비율 ────────────────────────────────────────────────
    rows = []
    for var in ["sex", "age_band", "weight_band", "polypharmacy"]:
        for lvl, g in df.groupby(var, observed=True):
            n = len(g)
            k = int(g.ao.sum())
            p = k / n if n else np.nan
            # Wilson 95% 구간. 작은 층에서 정규근사보다 정직하다.
            if n:
                z = 1.96
                c = (p + z * z / (2 * n)) / (1 + z * z / n)
                h = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
                     / (1 + z * z / n)) if n else np.nan
                lo, hi = max(0.0, c - h), min(1.0, c + h)
            else:
                lo = hi = np.nan
            rows.append({"covariate": var, "level": str(lvl), "n_reports": n,
                         "n_ao_reported": k,
                         "ao_reported_fraction": round(p, 5),
                         "wilson_lo95": round(lo, 5), "wilson_hi95": round(hi, 5)})
    dist = pd.DataFrame(rows)
    dist["denominator_definition"] = "reports in this stratum naming a grid pair"
    dist["denominator_note"] = DENOM_NOTE
    dist.to_csv(os.path.join(DATA, "30_individual_distributions.csv"),
                index=False, encoding="utf-8-sig")
    print("\n층별 호흡억제 보고 비율")
    print(dist.to_string(index=False))

    # ── 로지스틱 회귀 ─────────────────────────────────────────────────
    import statsmodels.formula.api as smf
    top_c = df.country.value_counts().head(8).index
    d = df.assign(country_g=np.where(df.country.isin(top_c), df.country, "other"))
    d = d[["ao", "sex", "age_band", "weight_band", "polypharmacy", "country_g"]].dropna()
    print("\n로지스틱 회귀 표본 %s건" % f"{len(d):,}")
    m = smf.logit("ao ~ C(sex) + C(age_band) + C(weight_band) + C(polypharmacy) "
                  "+ C(country_g)", data=d).fit(disp=0)
    res = pd.DataFrame({"term": m.params.index, "coef": m.params.values,
                        "std_err": m.bse.values, "p_value": m.pvalues.values})
    res["odds_ratio"] = np.exp(res.coef)
    res["or_lo95"] = np.exp(res.coef - 1.96 * res.std_err)
    res["or_hi95"] = np.exp(res.coef + 1.96 * res.std_err)
    res["n_observations"] = len(d)
    res["outcome"] = "respiratory depression REPORTED in this report"
    res["key_limitation"] = (
        "This models whether a report MENTIONS respiratory depression, conditional on "
        "the report existing. It is not a model of who develops respiratory depression. "
        "Reporter country is included because it is a strong confounder (36% of "
        "scorable drug pairs are dominated by a single country). Weight bands are "
        "justified by allometric clearance scaling (CL proportional to BW^0.75) but no "
        "pharmacokinetic model is fitted: weight is missing for about two thirds of "
        "reports and dose is not recorded. " + DENOM_NOTE)
    res.to_csv(os.path.join(DATA, "30_individual_model.csv"),
               index=False, encoding="utf-8-sig")
    print("\n유의한 항 (p<0.01), 오즈비 순")
    sig = res[(res.p_value < 0.01) & (res.term != "Intercept")]
    print(sig.sort_values("odds_ratio", ascending=False)[
        ["term", "odds_ratio", "or_lo95", "or_hi95", "p_value"]].to_string(index=False))


if __name__ == "__main__":
    main()
