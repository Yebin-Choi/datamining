# -*- coding: utf-8 -*-
"""
62. 귀무모형을 바꾸면 혼합 예측이 얼마나 달라지는가 (MEA 자료)

상승작용은 **귀무모형에 대해서만** 정의된다. "기대보다 크다" 의 기대가 무엇인지
정하지 않으면 상승작용이라는 말에 내용이 없다. 그리고 귀무모형은 하나가 아니다.

  농도가산(Loewe)  : 두 물질이 같은 일을 한다고 본다. 서로의 희석액처럼 다룬다.
                     필요한 것은 **등효과 농도**뿐이다. 우리에게 있다(ACC).
  Bliss 독립       : 두 물질이 독립적으로 작용한다고 본다. 필요한 것은
                     **각 농도에서의 효과 크기**다. 그러려면 용량반응 곡선의
                     기울기가 있어야 한다. **ICE 는 기울기를 주지 않는다.**

이 차이가 이 파일의 요점이다. 58 이 농도가산만 쓴 것은 그것이 멋져서가 아니라
**자료가 지지하는 유일한 모형이기 때문이다.** Bliss 를 쓰려면 없는 기울기를
가정해야 하고, 가정한 기울기에서 나온 수를 측정처럼 적으면 안 된다.

그래서 Bliss 는 결과가 아니라 **민감도**로만 쓴다. Hill 기울기를 1, 2, 3 으로
두고 예측이 어디까지 움직이는지 보여 주고, 그 폭 자체를 "우리가 모르는 양"
으로 보고한다. 폭이 좁으면 모형 선택이 결론을 좌우하지 않는다는 뜻이고,
넓으면 어느 쪽도 주장할 수 없다는 뜻이다. 둘 다 보고할 가치가 있다.

세 번째 모형(HSA, 둘 중 센 쪽)도 같이 낸다. HSA 는 기울기가 필요 없고
가장 느슨한 기준이라, 혼합이 HSA 조차 넘지 못하면 할 말이 없다.

참고: 왜 기울기가 없는가. ICE 가 주는 것은 AC50, ACC, BMD, BMR, 곡선 최고값
이다. 곡선의 가파름은 없다. 그것을 추정하려면 원자료(invitroDB level 4)가
필요하고 우리에겐 없다. 없는 것을 없다고 적는다.

출력
  data/62_null_model_sensitivity.csv   쌍 x 모형 x 가정 기울기별 예측
  data/62_null_model_summary.csv       모형 선택이 결론을 바꾸는가
  data/62_null_model_gaps.csv          계산하지 못한 것과 이유
"""

import os
import datetime
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
TODAY = datetime.date.today().isoformat()

SLOPES = (1.0, 2.0, 3.0)        # 가정한 Hill 기울기. 측정값이 아니다.
SRC = "derived from 58_mea_concentration_addition.csv (ICE CCTE Shafer MEA)"
URL = "https://ice.ntp.niehs.nih.gov/"


def rd(name):
    p = os.path.join(DATA, name)
    if not os.path.exists(p):
        raise SystemExit("없는 파일: %s" % p)
    return pd.read_csv(p, encoding="utf-8-sig", low_memory=False)


def hill(conc, ac50, slope, top=1.0):
    """효과 비율. top 은 1 로 정규화한다 (최고값 차이는 따로 보고한다)."""
    return top / (1.0 + (ac50 / float(conc)) ** slope)


def main():
    print("62. 귀무모형 민감도\n")
    add = rd("58_mea_concentration_addition.csv")
    # 첫 판은 ACC 를 Hill 중점으로 썼다. 그러면 평가 지점이 늘 중점의 0.5배라
    # **모든 쌍이 같은 수**가 나온다(기울기만의 함수). 쌍별 정보가 0 인 표를
    # 쌍별 표처럼 낼 뻔했다. 실제 중점은 AC50 이고 ACC 와 다르다. 역가표에서
    # 가져온다.
    pot = rd("58_mea_arm_potency.csv")
    AC50 = {(str(r.substance), str(r.assay)): r.ac50
            for _, r in pot.iterrows() if r.ac50 == r.ac50}
    rows, gaps = [], []

    gaps.append({
        "stage": "bliss", "gap_type": "field_does_not_exist",
        "detail": "ICE 는 용량반응 곡선의 기울기(Hill slope)를 주지 않는다. "
                  "AC50, ACC, BMD, BMR, 곡선 최고값만 있다. 따라서 Bliss 독립은 "
                  "자료에서 계산할 수 없고, 가정한 기울기에서만 계산된다. "
                  "여기 나오는 Bliss 수치는 측정이 아니라 민감도다.",
        "source_db": SRC, "source_url": URL, "retrieved_date": TODAY,
        "limitation": "없는 양을 가정했다는 사실이 이 행의 내용이다."})

    for _, r in add.iterrows():
        ca_drug = float(r.drug_acc_uM)
        ca_ins = float(r.insecticide_acc_uM)
        # 58 이 쓴 지점: 각자 임계의 절반씩
        ha, hb = ca_drug / 2.0, ca_ins / 2.0

        # 농도가산. 독성단위 합이 1 이면 임계. 기울기가 필요 없다.
        tu = ha / ca_drug + hb / ca_ins

        for sl in SLOPES:
            # 그 농도에서 각 물질 단독의 효과(임계=ACC 를 효과 1 로 잡는 대신,
            # AC50 기준 Hill 로 계산한다. ACC 가 아니라 AC50 을 쓰는 이유는
            # Hill 의 중점이 AC50 이기 때문이다.)
            a50 = AC50.get((str(r.drug), str(r.assay)), float("nan"))
            b50 = AC50.get((str(r.insecticide), str(r.assay)), float("nan"))
            if not (a50 == a50 and b50 == b50):
                gaps.append({
                    "stage": "hill_midpoint", "gap_type": "ac50_missing",
                    "detail": "%s + %s on %s: AC50 이 없어 이 쌍은 Bliss/HSA 를 "
                              "계산하지 않는다. ACC 로 대신하면 평가 지점이 늘 "
                              "중점의 0.5배가 되어 쌍별 정보가 사라진다"
                              % (r.drug, r.insecticide, r.assay),
                    "source_db": SRC, "source_url": URL,
                    "retrieved_date": TODAY,
                    "limitation": "계산하지 않은 것을 기록한다."})
                continue
            a50, b50 = float(a50), float(b50)
            basis = "AC50 used as the Hill midpoint (measured, from ICE)"
            ea = hill(ha, a50, sl)
            eb = hill(hb, b50, sl)
            bliss = ea + eb - ea * eb          # 독립
            hsa = max(ea, eb)                  # 둘 중 센 쪽
            rows.append({
                "drug": r.drug, "insecticide": r.insecticide, "assay": r.assay,
                "point": "each at half its own activity threshold",
                "drug_conc_uM": round(ha, 4), "insecticide_conc_uM": round(hb, 4),
                "assumed_hill_slope": sl,
                "effect_drug_alone": round(ea, 4),
                "effect_insecticide_alone": round(eb, 4),
                "bliss_independence_predicted_effect": round(bliss, 4),
                "hsa_predicted_effect": round(hsa, 4),
                "bliss_over_hsa": round(bliss / hsa, 3) if hsa else np.nan,
                "concentration_addition_toxic_unit_sum": round(tu, 3),
                "ca_predicts_threshold": bool(tu >= 1.0),
                "hill_midpoint_basis": basis,
                "source_db": SRC, "source_url": URL, "retrieved_date": TODAY,
                "limitation": (
                    "The Hill slope is ASSUMED, not measured: ICE does not report "
                    "it. Bliss and HSA values here are a sensitivity range, not a "
                    "result. Concentration addition needs no slope, which is why "
                    "it is the model the data support."),
            })

    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(DATA, "62_null_model_sensitivity.csv"),
               index=False, encoding="utf-8-sig")
    print("쌍 x 기울기 조합 %d행" % len(out))

    # 모형 선택이 결론을 바꾸는가
    summ = []
    for (d, i, a), g in out.groupby(["drug", "insecticide", "assay"]):
        bl = g.bliss_independence_predicted_effect
        summ.append({
            "drug": d, "insecticide": i, "assay": a,
            "ca_predicts_threshold": bool(g.ca_predicts_threshold.iloc[0]),
            "ca_toxic_unit_sum": g.concentration_addition_toxic_unit_sum.iloc[0],
            "bliss_min_over_slopes": round(bl.min(), 4),
            "bliss_max_over_slopes": round(bl.max(), 4),
            "bliss_spread": round(bl.max() - bl.min(), 4),
            "conclusion_depends_on_null_model": bool(
                (bl.max() - bl.min()) > 0.20),
            "source_db": SRC, "retrieved_date": TODAY,
            "limitation": (
                "'Depends on the null model' is flagged when an assumed slope "
                "between 1 and 3 moves the Bliss prediction by more than 0.20 of "
                "the normalised effect. The threshold is a reporting convention "
                "chosen here, not a standard."),
        })
    sm = pd.DataFrame(summ)
    sm.to_csv(os.path.join(DATA, "62_null_model_summary.csv"),
              index=False, encoding="utf-8-sig")

    print("\n농도가산이 임계를 예측하는 쌍: %d / %d"
          % (int(sm.ca_predicts_threshold.sum()), len(sm)))
    print("Bliss 예측이 기울기 가정에 크게 흔들리는 쌍: %d / %d"
          % (int(sm.conclusion_depends_on_null_model.sum()), len(sm)))
    print("Bliss 변동폭  중앙 %.3f  최소 %.3f  최대 %.3f"
          % (sm.bliss_spread.median(), sm.bliss_spread.min(),
             sm.bliss_spread.max()))
    print("\n기울기별 Bliss 예측 (전체 쌍 중앙값):")
    for sl in SLOPES:
        g = out[out.assumed_hill_slope == sl]
        print("   기울기 %.0f -> Bliss %.3f | HSA %.3f"
              % (sl, g.bliss_independence_predicted_effect.median(),
                 g.hsa_predicted_effect.median()))

    gp = pd.DataFrame(gaps)
    gp.to_csv(os.path.join(DATA, "62_null_model_gaps.csv"),
              index=False, encoding="utf-8-sig")
    print("\n공백 %d건" % len(gp))


if __name__ == "__main__":
    main()
