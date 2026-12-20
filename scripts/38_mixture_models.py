# -*- coding: utf-8 -*-
"""
혼합독성의 기준선을 쌍마다 기전으로 고른다 (농도가산 대 독립작용).

왜 이것이 방법론적으로 다른가
  35_null_sensitivity.py 는 네 기준선(HSA, 평균, Bliss, ROR 곱)을 496쌍 **전부**에
  똑같이 적용했다. 그런데 혼합독성학에서 기준선은 임의 선택이 아니다.

    * 두 물질이 같은 표적에 같은 방식으로 작용하면 -> 농도가산
      (concentration addition, CA). 같은 약을 묽혀 섞은 것과 다를 바 없으므로
      독성 단위(toxic unit)를 더한다.
    * 작용 기전이 서로 다르면 -> 독립작용
      (independent action, IA = Bliss). 확률을 곱한다.

  이 구분은 EPA 와 EFSA 의 혼합물 위해평가가 쓰는 표준이고, 어느 쪽을 쓰느냐에
  따라 '상승작용' 의 정의 자체가 달라진다. 35 에서 벤조 효과가 기준선에 따라
  p=0.007 에서 0.14 까지 흔들린 것은 우연이 아니라, 기전이 다른 쌍과 같은 쌍에
  같은 자를 들이댔기 때문일 수 있다.

  그래서 여기서는 먼저 **측정값으로** 기전 공유 여부를 정하고(같은 표적에서
  같은 측정량으로 양쪽 모두 값이 있는가), 쌍마다 맞는 기준선을 배정한 다음,
  그 기준선의 결과만 읽는다. 기전 공유를 가정하지 않고 자료로 정한다는 것이
  이 절의 요점이다.

  공유 표적이 있는 쌍에는 상대역가(RPF)를 계산한다. 기준물질 대비 몇 배
  강한가로 환산하면, 두 물질을 하나의 공통 척도에 올려 농도가산 예측
  혼합역가를 낼 수 있다. 이것도 표준 방법(상대역가계수/독성등가)이다.

방법
  1. 04d_tox21_neuro_assays.csv 에서 Summary AID 를 빼고 (물질, 표적기호, 종,
     측정량) 별 중앙값을 만든다. 표적 정체는 기호, 종은 행에 남긴다(w8-2).
  2. 쌍마다 같은 (기호, 종, 측정량) 에 양쪽 값이 있으면 기전 공유로 본다.
  3. 공유 쌍: 1:1 농도비 혼합의 CA 예측 역가 = 1/(0.5/K1 + 0.5/K2) (조화평균).
     HSA(=더 센 쪽 K) 와의 비를 내면 두 기준선이 역가 단위에서 얼마나 벌어지는지
     바로 보인다.
  4. 쌍마다 배정된 기준선으로 FAERS 결과를 다시 읽는다.

한계
  CA 는 '같은 표적에 같은 방향으로' 를 요구하는데, 우리 자료에는 작용 방향
  (작용제/길항제)이 일관되게 없다. 같은 표적에 값이 있다는 것은 기전 공유의
  필요조건이지 충분조건이 아니다. 그래서 이 배정은 가설이지 확정이 아니며,
  배정 근거(공유 표적, 받침 물질 수, 종)를 행마다 남긴다.
  Ki 는 결합이지 기능이 아니다. 결합 친화도로 낸 CA 예측은 기능적 혼합효과의
  대리값일 뿐이다.
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu, wilcoxon

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
TODAY = pd.Timestamp.today().strftime("%Y-%m-%d")

MEASURES = ("Ki",)          # 결합 친화도만. 기능값과 섞지 않는다.
LIMIT = ("같은 표적에 값이 있다는 것은 기전 공유의 필요조건이지 충분조건이 아니다 "
         "(작용 방향을 확인하지 못했다). Ki 는 결합이지 기능이 아니다. "
         "이 배정은 가설이며 근거 열을 같이 읽어야 한다.")


def main():
    tox = pd.read_csv(os.path.join(DATA, "04d_tox21_neuro_assays.csv"),
                      encoding="utf-8-sig")
    genes = pd.read_csv(os.path.join(DATA, "04e_gene_species.csv"),
                        encoding="utf-8-sig")
    singles = pd.read_csv(os.path.join(DATA, "03d_class_singles.csv"),
                          encoding="utf-8-sig")
    cmap = dict(zip(singles["substance"], singles["grid_class"]))

    if "is_summary_aid" in tox.columns:
        tox = tox[~tox["is_summary_aid"].astype(str).str.lower().isin(["true", "1"])]
    tox = tox[tox["activity_name"].isin(MEASURES)]
    tox = tox[pd.to_numeric(tox["activity_value_um"], errors="coerce").notna()]
    tox["activity_value_um"] = tox["activity_value_um"].astype(float)
    tox = tox[tox["activity_value_um"] > 0]

    g = genes[["gene_id", "symbol", "scientific_name"]].copy()
    g["gene_id"] = pd.to_numeric(g["gene_id"], errors="coerce")
    tox["target_gene_id"] = pd.to_numeric(tox["target_gene_id"], errors="coerce")
    tox = tox.merge(g, left_on="target_gene_id", right_on="gene_id", how="inner")
    tox["symbol"] = tox["symbol"].str.upper()

    # (물질, 표적기호, 종) 별 중앙값. 한 분석에서 여러 행이 나온 것은 이미 접혔다.
    pot = (tox.groupby(["substance", "symbol", "scientific_name"])
              ["activity_value_um"].median().reset_index()
              .rename(columns={"activity_value_um": "ki_um"}))
    pot["grid_class"] = pot["substance"].map(cmap)
    pot = pot[pot["grid_class"].notna()]
    print("Ki 가 있는 (물질, 표적, 종) 칸 %d개, 물질 %d개, 표적 %d개"
          % (len(pot), pot["substance"].nunique(), pot["symbol"].nunique()))

    nulls = pd.read_csv(os.path.join(DATA, "35_pair_all_nulls.csv"),
                        encoding="utf-8-sig")
    pairs = nulls[["drug_a", "drug_b"]].drop_duplicates()

    idx = {}
    for _, r in pot.iterrows():
        idx.setdefault(r["substance"], {})[(r["symbol"], r["scientific_name"])] = r["ki_um"]

    rows = []
    for _, pr in pairs.iterrows():
        a, b = pr["drug_a"], pr["drug_b"]
        ka, kb = idx.get(a, {}), idx.get(b, {})
        shared = sorted(set(ka) & set(kb))
        ca_pred = hsa_pred = rpf = None
        best = ""
        if shared:
            # 공유 표적 중 두 값의 기하평균이 가장 강한(작은) 표적을 대표로 쓴다
            best_key = min(shared, key=lambda k: (ka[k] * kb[k]) ** 0.5)
            k1, k2 = float(ka[best_key]), float(kb[best_key])
            ca_pred = 1.0 / (0.5 / k1 + 0.5 / k2)      # 1:1 농도비 CA 예측
            hsa_pred = min(k1, k2)                      # 더 센 쪽 단독
            rpf = max(k1, k2) / min(k1, k2)             # 상대역가 (약한쪽/센쪽)
            best = "%s (%s)" % (best_key[0], best_key[1])
        rows.append({
            "drug_a": a, "drug_b": b,
            "class_a": cmap.get(a, ""), "class_b": cmap.get(b, ""),
            "class_pair": "-".join(sorted([cmap.get(a, ""), cmap.get(b, "")])),
            "n_shared_targets": len(shared),
            "shared_targets": "; ".join("%s(%s)" % s for s in shared[:8]),
            "representative_target": best,
            "mechanism_shared_by_measurement": bool(shared),
            "applicable_null_model": "concentration_addition" if shared
                                     else "independent_action",
            "ki_a_um": ka.get(min(shared, key=lambda k: (ka[k] * kb[k]) ** 0.5))
                       if shared else None,
            "ki_b_um": kb.get(min(shared, key=lambda k: (ka[k] * kb[k]) ** 0.5))
                       if shared else None,
            "ca_predicted_mixture_ki_um": round(ca_pred, 5) if ca_pred else None,
            "hsa_predicted_mixture_ki_um": round(hsa_pred, 5) if hsa_pred else None,
            "ca_over_hsa_potency_ratio": round(ca_pred / hsa_pred, 4)
                                          if ca_pred and hsa_pred else None,
            "relative_potency_factor": round(rpf, 3) if rpf else None,
            "both_measured": a in idx and b in idx,
            "source_db": "PubChem BioAssay Ki via 04d + NCBI Gene species via 04e",
            "retrieved_date": TODAY, "limitation": LIMIT,
        })

    asg = pd.DataFrame(rows)
    p1 = os.path.join(DATA, "38_mixture_model_assignment.csv")
    asg.to_csv(p1, index=False, encoding="utf-8-sig")

    print("\n쌍 %d개 중" % len(asg))
    print("  양쪽 다 Ki 측정이 있는 쌍        %d" % int(asg["both_measured"].sum()))
    print("  공유 표적이 측정된 쌍            %d -> 농도가산 적용"
          % int(asg["mechanism_shared_by_measurement"].sum()))
    print("  공유 표적이 없는 쌍              %d -> 독립작용(Bliss) 적용"
          % int((~asg["mechanism_shared_by_measurement"]).sum()))

    print("\n계열 쌍별로 어느 기준선이 적용되는가")
    t = (asg.groupby("class_pair")["mechanism_shared_by_measurement"]
            .agg(["size", "sum"]).reset_index())
    t["pct_concentration_addition"] = (100.0 * t["sum"] / t["size"]).round(1)
    t = t.rename(columns={"size": "n_pairs", "sum": "n_shared_mechanism"})
    print(t.to_string(index=False))

    # 적용 기준선으로만 FAERS 결과를 읽는다
    resp = nulls[nulls["ao_group"] == "respiratory"].merge(
        asg[["drug_a", "drug_b", "applicable_null_model",
             "mechanism_shared_by_measurement", "class_pair"]],
        on=["drug_a", "drug_b"], how="left")
    resp["ratio_under_applicable_null"] = np.where(
        resp["applicable_null_model"] == "concentration_addition",
        resp["mean"],        # CA 의 FAERS 대응: 두 단독의 (가중)평균 대비
        resp["bliss"])       # IA 의 FAERS 대응: 확률척도 Bliss

    out2 = (resp.groupby(["class_pair_y", "applicable_null_model"])
                ["ratio_under_applicable_null"]
                .agg(["size", "median"]).reset_index()
                .rename(columns={"class_pair_y": "class_pair", "size": "n_cells",
                                 "median": "median_ratio"}))
    out2["exceeds_1"] = out2["median_ratio"] > 1.0
    p2 = os.path.join(DATA, "38_mixture_model_by_class.csv")
    out2.to_csv(p2, index=False, encoding="utf-8-sig")
    print("\n적용 기준선으로만 읽은 호흡 결과 (중앙값)")
    print(out2.to_string(index=False))

    # 기전 공유 여부가 관측된 비에 차이를 만드는가.
    # 반드시 **같은 물질 안에서 짝지어** 비교한다. 공유 쌍이 있는 물질은 Ki 측정이
    # 있는 물질(17개)뿐이라, 공유 쌍이 있는 물질과 없는 물질을 짝 없이 비교하면
    # 기전이 아니라 '측정이 되어 있는가' 를 비교하게 된다.
    sub_rows = []
    for null_name, col in (("mean(CA 대응 근사)", "mean"), ("bliss(IA)", "bliss")):
        pa, pb, names = [], [], []
        for sub in sorted(set(resp["drug_a"]) | set(resp["drug_b"])):
            m = resp[(resp["drug_a"] == sub) | (resp["drug_b"] == sub)]
            s_ = m[m["mechanism_shared_by_measurement"] == True][col].median()
            o_ = m[m["mechanism_shared_by_measurement"] == False][col].median()
            if pd.notna(s_) and pd.notna(o_):
                pa.append(float(s_))
                pb.append(float(o_))
                names.append(sub)
        if len(pa) >= 6:
            st, p = wilcoxon(pa, pb)
            sub_rows.append({
                "column": col, "label": null_name,
                "n_substances_with_both": len(pa),
                "median_shared_pairs": round(float(np.median(pa)), 4),
                "median_nonshared_pairs": round(float(np.median(pb)), 4),
                "p_value": float(p),
                "test": "Wilcoxon signed-rank, paired within substance",
                "substances": "; ".join(names),
                "limitation": ("짝지어 비교했으므로 측정 가용성 차이는 통제되지만, "
                               "짝이 생기는 물질 자체가 Ki 측정이 있는 물질로 편향되어 "
                               "있다. 이 결과는 그 17개 물질 안에서만 해석된다."),
            })
    if sub_rows:
        sr = pd.DataFrame(sub_rows)
        sr.to_csv(os.path.join(DATA, "38_mechanism_shared_test.csv"),
                  index=False, encoding="utf-8-sig")
        print("\n같은 물질 안에서 짝지어 본, 기전 공유 쌍 대 비공유 쌍")
        print(sr[["column", "n_substances_with_both", "median_shared_pairs",
                  "median_nonshared_pairs", "p_value"]].to_string(index=False))
    else:
        print("\n짝지어 비교할 물질이 6개 미만이라 검정하지 않았다")

    print("\n저장: %s / %s" % (p1, p2))


if __name__ == "__main__":
    main()
