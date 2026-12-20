# -*- coding: utf-8 -*-
"""
Medicare Part D 처방량을 받아 'FAERS 가 위험이 아니라 드묾을 잰다' 를 직접 검정한다.

왜 이것이 결정적인가
  37 에서 FAERS 순위가 고전 독성학 및 임상 등급과 거의 반대라는 것을 보았고,
  그 이유로 "오피오이드 병용은 일상 진료라 동시보고가 분모에 깔려 ROR 이
  희석된다" 를 제시했다. 그런데 그건 ClinicalTrials 공동 등재 건수로 **간접**
  측정한 것이었다. 시험 등재는 처방이 아니다.

  CMS Medicare Part D 는 실제 조제 건수(Tot_Clms)와 수혜자 수(Tot_Benes)를
  약 단위로 공개한다. 이것이 노출의 직접 대리값이다. FAERS 에 없는 바로 그
  분모다.

무엇을 묻는가
  1. 물질의 처방량과 그 물질이 낀 쌍의 FAERS 호흡 비가 음의 관계인가.
  2. 두 물질의 처방량 곱(독립 가정 아래 기대 동시처방)과 FAERS 동시보고 수가
     어떤 관계인가. 비례한다면 동시보고는 위험이 아니라 노출을 따라간다.

한계
  Part D 는 65세 이상과 장애 수혜자 중심이라 전체 인구가 아니다. 주사제와
  입원 중 투여는 Part D 에 잡히지 않으므로 미다졸람, 펜토바르비탈 같은
  병원용 약은 과소평가된다. FAERS 는 전 세계 보고라 모집단이 다르다.
  **그래서 이 비교는 인과 추정이 아니라 방향 확인이다.**
  조제 건수는 처방이지 복용이 아니고, 동시처방 자체는 여기서 관측되지 않는다
  (두 약의 곱은 독립 가정 아래의 기대값일 뿐 실제 병용이 아니다).
"""
import csv
import os
import re
import sys
import urllib.request

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
PARTS = os.path.join(DATA, "_parts", "cms")
CSV_URL = ("https://data.cms.gov/sites/default/files/2026-06/"
           "98218f98-166c-4723-8438-c344a4ef96a6/DSD_PTD_RY26_P04_V10_DY24_BGM.csv")
LOCAL = os.path.join(PARTS, "part_d_spending_by_drug_2024.csv")
TODAY = pd.Timestamp.today().strftime("%Y-%m-%d")

LIMIT = ("Medicare Part D 는 65세 이상/장애 수혜자 중심이라 전체 인구가 아니다. "
         "주사제와 입원 투여는 잡히지 않아 미다졸람/펜토바르비탈 같은 병원용 약은 "
         "과소평가된다. 조제 건수는 처방이지 복용이 아니며, 두 약의 곱은 독립 가정 "
         "아래 기대 동시처방일 뿐 실제 병용 관측이 아니다.")

ALIAS = {
    "gamma-hydroxybutiric acid": ["sodium oxybate", "oxybate"],
    "pethidine": ["meperidine"], "methylphenobarbital": ["mephobarbital"],
}


def main():
    os.makedirs(PARTS, exist_ok=True)
    if not os.path.exists(LOCAL):
        print("CMS CSV 를 내려받는다 ...")
        urllib.request.urlretrieve(CSV_URL, LOCAL)
    print("파일 %.1f MB" % (os.path.getsize(LOCAL) / 1e6))

    d = pd.read_csv(LOCAL, encoding="utf-8-sig", low_memory=False)
    print("원본 %d행, 열 %d" % d.shape)
    # 제조사별 행과 Overall 행이 섞여 있다. Overall 만 써서 중복 합산을 막는다.
    if "Mftr_Name" in d.columns:
        d = d[d["Mftr_Name"].astype(str).str.strip().str.lower() == "overall"]
    print("Overall 행 %d개" % len(d))

    singles = pd.read_csv(os.path.join(DATA, "03d_class_singles.csv"),
                          encoding="utf-8-sig")
    cmap = dict(zip(singles["substance"], singles["grid_class"]))

    g = d["Gnrc_Name"].astype(str).str.lower()
    rows, gaps = [], []
    for sub, klass in cmap.items():
        names = [sub.lower()] + [a.lower() for a in ALIAS.get(sub.lower(), [])]
        pat = "|".join(r"\b" + re.escape(n) + r"\b" for n in names)
        m = d[g.str.contains(pat, regex=True, na=False)]
        if m.empty:
            gaps.append({"substance": sub, "grid_class": klass,
                         "reason": "no_part_d_record",
                         "detail": "; ".join(names)})
            continue
        # 단일 성분 행과 복합제 행을 나눈다. 슬래시가 있으면 복합제다.
        gm = m["Gnrc_Name"].astype(str)
        single = m[~gm.str.contains("/", na=False)]
        combo = m[gm.str.contains("/", na=False)]

        def tot(frame, col):
            v = pd.to_numeric(frame.get(col), errors="coerce")
            return float(v.sum()) if v is not None else np.nan

        rows.append({
            "substance": sub, "grid_class": klass,
            "n_part_d_rows": len(m),
            "n_single_ingredient_rows": len(single),
            "n_combination_product_rows": len(combo),
            "claims_2024_single": tot(single, "Tot_Clms_2024"),
            "claims_2024_combination": tot(combo, "Tot_Clms_2024"),
            "claims_2024_total": tot(m, "Tot_Clms_2024"),
            "beneficiaries_2024_total": tot(m, "Tot_Benes_2024"),
            "dosage_units_2024_total": tot(m, "Tot_Dsg_Unts_2024"),
            "matched_generic_names": "; ".join(sorted(set(gm))[:6]),
            "source_db": "CMS Medicare Part D Spending by Drug (2024)",
            "source_url": "https://data.cms.gov/summary-statistics-on-use-and-payments/"
                          "medicare-medicaid-spending-by-drug",
            "retrieved_date": TODAY, "limitation": LIMIT,
        })

    vol = pd.DataFrame(rows)
    p1 = os.path.join(DATA, "26_cms_prescription_volume.csv")
    vol.to_csv(p1, index=False, encoding="utf-8-sig")
    pg = os.path.join(DATA, "26_cms_gaps.csv")
    pd.DataFrame(gaps or [{"substance": "", "grid_class": "", "reason": "",
                           "detail": ""}][:0]).to_csv(
        pg, index=False, encoding="utf-8-sig")

    print("\nPart D 에 잡힌 물질 %d / %d" % (len(vol), len(cmap)))
    if gaps:
        print("안 잡힌 물질: %s" % ", ".join(x["substance"] for x in gaps))
    print(vol.sort_values("claims_2024_total", ascending=False)
          [["substance", "grid_class", "claims_2024_total",
            "beneficiaries_2024_total", "n_combination_product_rows"]]
          .to_string(index=False))

    print("\n계열별 2024 조제 건수 합계")
    print(vol.groupby("grid_class")["claims_2024_total"].agg(["size", "sum"])
          .to_string())

    # ── 검정 1: 물질 처방량과 그 물질이 낀 쌍의 FAERS 호흡 비 ──────────────
    nulls = pd.read_csv(os.path.join(DATA, "35_pair_all_nulls.csv"),
                        encoding="utf-8-sig")
    resp = nulls[nulls["ao_group"] == "respiratory"]
    per = {}
    for sub in cmap:
        m = resp[(resp["drug_a"] == sub) | (resp["drug_b"] == sub)]
        if len(m):
            per[sub] = (m["hsa"].median(), m["bliss"].median())

    vv = vol[vol["claims_2024_total"] > 0].copy()
    vv["hsa_median"] = vv["substance"].map(lambda s: per.get(s, (np.nan,))[0])
    vv["bliss_median"] = vv["substance"].map(
        lambda s: per.get(s, (np.nan, np.nan))[1])
    ok = vv.dropna(subset=["hsa_median"])
    tests = []
    if len(ok) >= 8:
        for col in ("hsa_median", "bliss_median"):
            sub_ok = ok.dropna(subset=[col])
            rho, p = spearmanr(np.log10(sub_ok["claims_2024_total"]), sub_ok[col])
            tests.append({"test": "substance_volume_vs_" + col,
                          "n": len(sub_ok), "spearman_rho": round(float(rho), 3),
                          "p_value": float(p),
                          "note": "물질 단위. 처방량은 log10 조제 건수."})
            print("\n처방량(log10 조제건수) 대 %s: rho=%.3f p=%.4g (n=%d)"
                  % (col, rho, p, len(sub_ok)))

    # ── 검정 2: 두 물질 처방량의 곱과 FAERS 동시보고 수 ───────────────────
    vmap = dict(zip(vol["substance"], vol["claims_2024_total"]))
    pair_tot = (nulls[["drug_a", "drug_b", "n_pair_reports"]]
                .drop_duplicates(subset=["drug_a", "drug_b"]))
    pair_tot["vol_a"] = pair_tot["drug_a"].map(vmap)
    pair_tot["vol_b"] = pair_tot["drug_b"].map(vmap)
    pt = pair_tot.dropna(subset=["vol_a", "vol_b"])
    pt = pt[(pt["vol_a"] > 0) & (pt["vol_b"] > 0) & (pt["n_pair_reports"] > 0)]
    pt["expected_coexposure_log10"] = np.log10(pt["vol_a"]) + np.log10(pt["vol_b"])
    if len(pt) >= 10:
        rho, p = spearmanr(pt["expected_coexposure_log10"],
                           np.log10(pt["n_pair_reports"]))
        tests.append({"test": "expected_coexposure_vs_coreport_count",
                      "n": len(pt), "spearman_rho": round(float(rho), 3),
                      "p_value": float(p),
                      "note": ("쌍 단위라 가짜 반복이 있다. 방향만 읽는다. "
                               "곱은 독립 가정 아래 기대 동시처방이다.")})
        print("\n기대 동시처방(두 처방량 log 합) 대 FAERS 동시보고 수: "
              "rho=%.3f p=%.4g (n=%d쌍)" % (rho, p, len(pt)))
        print("  양의 상관이면 동시보고는 위험이 아니라 노출 빈도를 따라간다는 뜻이다.")

    pt_out = pt.copy()
    pt_out["class_pair"] = [
        "-".join(sorted([cmap.get(a, ""), cmap.get(b, "")]))
        for a, b in zip(pt_out["drug_a"], pt_out["drug_b"])]
    pt_out["source_db"] = "CMS Part D 2024 + openFDA FAERS"
    pt_out["retrieved_date"] = TODAY
    pt_out["limitation"] = LIMIT
    p2 = os.path.join(DATA, "26_expected_coexposure_pairs.csv")
    pt_out.to_csv(p2, index=False, encoding="utf-8-sig")

    if tests:
        p3 = os.path.join(DATA, "26_volume_tests.csv")
        t = pd.DataFrame(tests)
        t["source_db"] = "CMS Part D 2024 + openFDA FAERS"
        t["retrieved_date"] = TODAY
        t["limitation"] = LIMIT
        t.to_csv(p3, index=False, encoding="utf-8-sig")
        print("\n저장: %s / %s / %s" % (p1, p2, p3))
    else:
        print("\n저장: %s / %s" % (p1, p2))


if __name__ == "__main__":
    main()
