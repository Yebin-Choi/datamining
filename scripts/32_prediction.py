# -*- coding: utf-8 -*-
"""
추가작업, 개인 특성에서 호흡 억제 보고를 예측하는 모델. GPU 사용.

왜 기준선 비교가 **필수**인가
  목표 변수는 "이 보고가 호흡 억제를 언급하는가"다. 그런데 중대한 보고일수록 더 많은
  사건을 싣고, 사건을 많이 실은 보고일수록 호흡 억제도 실릴 확률이 높다. 즉 보고서
  메타데이터(사건 수,약물 수,중대성 플래그)만으로도 상당히 맞출 수 있는데, 그것은
  환자 특성을 안다는 뜻이 아니라 **동어반복에 가깝다.**

  그래서 세 모델을 같은 분할에서 비교한다.
    B0  메타데이터만        n_drugs, n_reactions, is_serious, 중대성 하위 플래그, 연도
    B1  환자 특성만        성별, 연령, 체중, 보고국가
    M   둘 다
  M 이 B0 보다 의미 있게 낫지 않다면, "개인 특성으로 예측된다"고 말할 수 없다.
  이 비교를 하지 않으면 높은 AUC 가 그대로 거짓 주장이 된다.

연도 기준 분할
  무작위 분할은 같은 사례의 개정판이 훈련,검증에 흩어져 성능을 부풀린다
  (03_faers_dedup_diagnostics.csv: 개정번호 접미사를 가진 id 23,434개).
  그래서 수신 연도로 자른다 - 2019년 이전 훈련, 2020년 이후 검증.
  이것은 시간에 따른 외삽이기도 해서 더 어렵고 더 정직한 과제다.

출력
  ../data/32_prediction_metrics.csv     모델별 성능
  ../data/32_prediction_importance.csv  변수 중요도 (전체 모델)
"""
import os
import sys

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import average_precision_score, roc_auc_score

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
PQ = os.path.join(DATA, "03_faers_reports.parquet")
SPLIT_YEAR = 2020
SEED = 20261213

META = ["n_drugs", "n_reactions", "is_serious", "seriousnessdeath",
        "seriousnesslifethreatening", "seriousnesshospitalization",
        "seriousnessdisabling", "seriousnessother", "partition_year"]
PATIENT = ["patientsex", "age_years", "patientweight", "country_code"]


def main():
    cols = (["ao_respiratory_depression", "primarysourcecountry", "qualification"]
            + META + ["patientsex", "age_years", "patientweight"])
    df = pd.read_parquet(PQ, columns=sorted(set(cols)))
    for c in ["n_drugs", "n_reactions", "age_years", "patientweight", "patientsex",
              "partition_year", "qualification"]:
        df[c] = pd.to_numeric(df[c].astype("object"), errors="coerce").astype("float64")
    for c in ["is_serious", "seriousnessdeath", "seriousnesslifethreatening",
              "seriousnesshospitalization", "seriousnessdisabling", "seriousnessother"]:
        # parquet 의 bool/arrow 타입을 거쳐야 하므로 numpy 로 내린 뒤 채운다
        df[c] = pd.to_numeric(df[c].astype("object"), errors="coerce").astype(
            "float64").fillna(0.0)
    codes = {k: i for i, k in enumerate(
        sorted(df.primarysourcecountry.fillna("NA").astype(str).unique()))}
    df["country_code"] = df.primarysourcecountry.fillna("NA").astype(str).map(codes)
    y = (df.ao_respiratory_depression.astype("object")
         .map({True: 1, False: 0, 1: 1, 0: 0}).fillna(0).astype(int))

    tr = df.partition_year < SPLIT_YEAR
    te = ~tr
    print("훈련 %s건 (%d년 이전)  검증 %s건 (%d년 이후)"
          % (f"{tr.sum():,}", SPLIT_YEAR, f"{te.sum():,}", SPLIT_YEAR))
    print("양성 비율  훈련 %.4f  검증 %.4f" % (y[tr].mean(), y[te].mean()))

    base_rate = y[te].mean()
    rows, imp = [], None
    specs = [("B0_report_metadata_only", [c for c in META if c != "partition_year"]),
             ("B1_patient_covariates_only", PATIENT),
             ("M_both", [c for c in META if c != "partition_year"] + PATIENT)]

    for name, feats in specs:
        dtr = xgb.DMatrix(df.loc[tr, feats], label=y[tr], feature_names=feats,
                          missing=np.nan)
        dte = xgb.DMatrix(df.loc[te, feats], label=y[te], feature_names=feats,
                          missing=np.nan)
        params = {"objective": "binary:logistic", "eval_metric": "aucpr",
                  "device": "cuda", "tree_method": "hist",
                  "max_depth": 5, "eta": 0.05, "subsample": 0.8,
                  "colsample_bytree": 0.8, "min_child_weight": 20,
                  "seed": SEED,
                  # 양성이 약 1%뿐이다. 가중치를 주지 않으면 전부 음성으로 찍는다.
                  "scale_pos_weight": float((1 - y[tr].mean()) / y[tr].mean())}
        bst = xgb.train(params, dtr, num_boost_round=400,
                        evals=[(dte, "test")], early_stopping_rounds=40,
                        verbose_eval=False)
        p = bst.predict(dte, iteration_range=(0, bst.best_iteration + 1))
        auc = roc_auc_score(y[te], p)
        ap = average_precision_score(y[te], p)
        rows.append({"model": name, "n_features": len(feats),
                     "features": ";".join(feats),
                     "roc_auc": round(auc, 4),
                     "average_precision": round(ap, 5),
                     "ap_over_base_rate": round(ap / base_rate, 2),
                     "test_base_rate": round(base_rate, 5),
                     "best_iteration": int(bst.best_iteration),
                     "n_train": int(tr.sum()), "n_test": int(te.sum()),
                     "device": "cuda (RTX 5080)"})
        print("   %-28s ROC-AUC %.4f  AP %.5f  (기저율의 %.1f배)"
              % (name, auc, ap, ap / base_rate))
        if name == "M_both":
            g = bst.get_score(importance_type="gain")
            imp = (pd.DataFrame({"feature": list(g), "gain": list(g.values())})
                   .sort_values("gain", ascending=False))
            imp["gain_share"] = (imp.gain / imp.gain.sum()).round(4)
            imp["feature_group"] = np.where(imp.feature.isin(PATIENT),
                                            "patient covariate", "report metadata")

    out = pd.DataFrame(rows)
    b0 = out.loc[out.model == "B0_report_metadata_only", "average_precision"].iloc[0]
    mb = out.loc[out.model == "M_both", "average_precision"].iloc[0]
    lift = mb / b0 if b0 else None
    out["verdict"] = (
        "Average precision rises from %.5f (report metadata only) to %.5f (metadata + "
        "patient covariates), a factor of %.2f. %s The outcome is whether a report "
        "MENTIONS respiratory depression, so part of any model's skill comes from "
        "report completeness, not from the patient. Split is by receive year, not at "
        "random, because revisions of one case share a case id and a random split "
        "would leak them across train and test."
        % (b0, mb,       lift,
           ("Patient covariates add real signal beyond report metadata."
            if lift and lift >= 1.10 else
            "Patient covariates add little beyond report metadata, so this model must "
            "NOT be described as predicting respiratory depression from patient "
            "characteristics.")))
    out["key_limitation"] = (
        "Not a clinical prediction model. There is no exposure denominator, no dose, no "
        "indication and no outcome ascertainment; the target is a text field in a "
        "spontaneous report. It must not be used for any individual's medication "
        "decision.")
    out.to_csv(os.path.join(DATA, "32_prediction_metrics.csv"),
               index=False, encoding="utf-8-sig")
    if imp is not None:
        imp["model"] = "M_both"
        imp.to_csv(os.path.join(DATA, "32_prediction_importance.csv"),
                   index=False, encoding="utf-8-sig")
        print("\n변수 중요도 상위 10")
        print(imp.head(10)[["feature", "gain_share", "feature_group"]]
              .to_string(index=False))
        print("\n환자 특성이 차지하는 gain 비중: %.1f%%"
              % (100 * imp.loc[imp.feature_group == "patient covariate",
                               "gain_share"].sum()))
    print("\n판정: %s" % out.verdict.iloc[0][:300])


if __name__ == "__main__":
    main()
