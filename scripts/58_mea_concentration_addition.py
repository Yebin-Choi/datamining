# -*- coding: utf-8 -*-
"""
58. MEA 발달신경독성 종점 위에서의 농도가산 (concentration addition)

이 프로젝트가 지금까지 두 팔을 이은 방식은 **유전자 기호**였다. 약물이 어떤
유전자에 결합하고 살충제가 같은 유전자의 발현을 바꾼다는 식이다. 그 연결은
기전을 말해 주지만 **양을 말하지 못한다.** 그래서 혼합 독성의 크기에 대해
아무 말도 할 수 없었다.

여기서 쓰는 연결은 다르다. 같은 실험실(CCTE Shafer Lab)이 **같은 assay 로**
두 팔의 물질을 각각 측정한 농도가 있다. 1차 피질세포 배양의 미세전극배열
(MEA) 에서 망 활성이 꺾이는 농도다. 단위가 같고 종점이 같으므로 더할 수 있다.

더하는 방식은 농도가산이다. 같은 자리를 놓고 경쟁하거나 같은 하류 결과를
내는 물질들에 대한 기본 귀무모형이다.

    독성단위(TU) = 실제농도 / 그 물질 단독의 임계농도
    혼합물의 TU 합이 1 에 이르면 임계 효과가 예측된다

**이 계산의 요점은 상승작용이 아니다.** 상승작용 없이, 순수한 가산만으로도
각 성분이 자기 임계의 절반에 있을 때 혼합물은 임계에 닿는다는 것이다. 즉
"각각은 무영향 농도인데 섞으면 영향이 나온다" 가 가산에서 이미 따라 나온다.
이것이 혼합 독성 유발 가능성의 정량적 진술이다.

**이것은 예측이지 측정이 아니다.** 디아제팜과 비펜트린을 실제로 같은 MEA
접시에 섞어 올린 사람은 없다. 상승작용을 주장하려면 혼합 팔이 있어야 하고
우리에겐 없다(49, 39 계열 참조). 여기서 나오는 숫자는 "가산이라면 이렇다"
이며, 그보다 세다는 주장이 아니다.

가드를 넣지 않으면 이 분석은 쓰레기가 된다. 넣은 가드는 넷이다.

  1. 세포독성 선행 — 활성 농도가 세포독성 POD 보다 높거나 비슷하면, 그
     "신경 활성" 은 그냥 세포가 죽은 것일 수 있다. ICE 는 assay 마다
     세포독성 POD 를 같이 준다. 배수 margin 을 계산해 2배 미만이면 배제한다.
     (에토펜프록스가 여기서 걸린다: POD 1.98 < ACC 4.15)
  2. QC-Omit — ICE 자신이 화학 QC 실패로 표시한 행은 배제한다.
     (PBO 와 프랄레트린이 여기서 걸린다)
  3. 세포독성 POD 의 출처 — 'AC50' 은 측정이고 'Median estimate /
     Burst Estimate' 는 추정 기본값(50, 1000 같은 값)이다. 같은 열에 들어
     있다고 같은 등급의 근거가 아니다. 등급을 나눠 적는다.
  4. 최대효과 높이 — 농도가산은 두 물질이 **비슷한 최대효과**에 도달할 때
     성립한다. 디아제팜의 Top of curve 는 -50.8 이고 피레트로이드는 -100
     근처다. 즉 디아제팜은 망 활성을 절반까지만 꺾는다. 50% 를 넘는 효과
     수준에서는 디아제팜의 등가농도가 정의되지 않으므로 농도가산을 그
     수준까지 밀 수 없다. 임계(ACC) 수준에서만 쓰고, 이 제약을 모든 행에
     한계로 적는다.

출력
  data/58_mea_arm_potency.csv          물질 x assay 별 역가와 가드 판정
  data/58_mea_concentration_addition.csv  쓸 수 있는 쌍의 가산 예측
  data/58_mea_gaps.csv                 배제된 것과 그 사유
"""

import os
import datetime
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
TODAY = datetime.date.today().isoformat()

DRUG_FILE = "23_ice_neuro_endpoints.csv"
INS_FILE = "46_insecticide_ice_neuro.csv"

# 세포독성이 활성보다 이만큼은 뒤에 와야 활성을 신경 효과로 읽는다
CYTOTOX_MARGIN = 2.0
# 세포독성 POD 가 측정인 경우의 readout 값
MEASURED_READOUT = "AC50"

SRC = ("ICE (Integrated Chemical Environment, NICEATM) invitroDB endpoints, "
       "CCTE Shafer Lab MEA developmental neurotoxicity assays")
URL = "https://ice.ntp.niehs.nih.gov/"


def rd(name):
    p = os.path.join(DATA, name)
    if not os.path.exists(p):
        raise SystemExit("없는 파일: %s" % p)
    return pd.read_csv(p, encoding="utf-8-sig", low_memory=False)


def wide(df, arm):
    """endpoint 가 행으로 길게 쌓여 있다. assay x substance 로 눕힌다."""
    keep = df[df.endpoint.notna()]
    w = keep.pivot_table(index=["substance", "assay"], columns="endpoint",
                         values="value", aggfunc="first").reset_index()
    w.columns.name = None
    w["arm"] = arm
    return w


def num(s):
    return pd.to_numeric(s, errors="coerce")


def judge(r):
    """가드 넷을 적용해 쓸 수 있는지와 사유를 돌려준다."""
    call = str(r.get("Call", ""))
    acc = r.get("acc")
    pod = r.get("cytotox_pod")
    readout = str(r.get("Cytotoxicity readout", ""))

    if call.startswith("QC-Omit"):
        return "no", "qc_omit", ("ICE 가 화학 QC 실패로 표시한 행이다. "
                                 "농도를 믿을 근거가 없다")
    if call.startswith("Flag-Omit"):
        return "no", "flag_omit", "곡선 방향이 의도와 반대라 ICE 가 제외했다"
    if call != "Active":
        return "no", "not_active", "이 assay 에서 활성으로 판정되지 않았다"
    if acc != acc:
        return "no", "no_acc", "활성은 있으나 임계농도(ACC)가 비어 있다"

    # 세포독성 선행 여부
    if pod != pod:
        # POD 가 비어 있는 이유가 두 가지다. 세포독성을 **재서 못 찾은** 경우와
        # 비교 자체를 못 한 경우. 앞쪽은 우리가 묻는 질문("이 활성이 세포가
        # 죽은 것인가")에 POD 비교보다 **직접** 답한다. 섞어 놓으면 안 된다.
        ctcall = str(r.get("Cytotoxicity call", ""))
        if ctcall == "Inactive":
            return "yes", "cytotox_tested_inactive", (
                "세포독성을 같은 assay 계열(%s)에서 재서 활성이 아니었다. "
                "POD 가 없는 것은 넘을 지점이 없었기 때문이다"
                % str(r.get("Cytotoxicity source", "")))
        return "no", "cytotox_not_assessed", (
            "세포독성 POD 도 없고 call 도 Inactive 가 아니다(%r). 이 활성이 "
            "세포 죽음인지 판단할 근거가 없다" % ctcall)
    if pod < acc * CYTOTOX_MARGIN:
        return "no", "cytotox_first", (
            "세포독성 POD %.3f 가 활성 임계 %.3f 의 %.1f배 미만이다. 이 "
            "'신경 활성' 은 세포 죽음과 구분되지 않는다"
            % (pod, acc, CYTOTOX_MARGIN))
    if readout != MEASURED_READOUT:
        return "yes", "cytotox_pod_estimated", (
            "세포독성 POD 가 측정(AC50)이 아니라 추정(%s)이다. 선행 여부 "
            "판정의 근거 등급이 낮다" % readout)
    return "yes", "clean", ""


def potency():
    d = wide(rd(DRUG_FILE), "drug")
    i = wide(rd(INS_FILE), "insecticide")
    both = pd.concat([d, i], ignore_index=True, sort=False)

    both["acc"] = num(both.get("ACC"))
    both["ac50"] = num(both.get("AC50"))
    both["bmd"] = num(both.get("BMD"))
    both["cytotox_pod"] = num(both.get("Cytotoxicity POD"))
    both["top_of_curve"] = num(both.get("Top of curve"))
    both["cytotox_margin"] = (both.cytotox_pod / both.acc).round(2)

    v = both.apply(judge, axis=1, result_type="expand")
    both["usable"] = v[0]
    both["guard_verdict"] = v[1]
    both["guard_note"] = v[2]

    both["source_db"] = SRC
    both["source_url"] = URL
    both["retrieved_date"] = TODAY
    both["limitation"] = (
        "ACC is the concentration at which the assay's activity cutoff is "
        "crossed, not a human exposure. The assay is a rat primary cortical "
        "culture; it is a neurodevelopmental model, not an adult human one.")
    return both


def addition(pot):
    """양쪽 팔 모두 쓸 수 있는 (약물, 살충제, assay) 삼중항에 농도가산."""
    ok = pot[pot.usable == "yes"]
    rows, gaps = [], []

    for assay, g in ok.groupby("assay"):
        dr = g[g.arm == "drug"]
        ins = g[g.arm == "insecticide"]
        if dr.empty or ins.empty:
            gaps.append({
                "stage": "addition", "assay": assay,
                "gap_type": "one_arm_only",
                "detail": "쓸 수 있는 행이 한쪽 팔에만 있다 (약물 %d, 살충제 %d)"
                          % (len(dr), len(ins))})
            continue

        for _, a in dr.iterrows():
            for _, b in ins.iterrows():
                ca, cb = a.acc, b.acc
                # 등효과 1:1 혼합(농도 기준)의 예측 임계 총농도
                mix_1to1 = 1.0 / (0.5 / ca + 0.5 / cb)
                # 각자 자기 임계의 절반씩 섞었을 때의 독성단위 합. 정의상 1.0
                # 이다. 이 행의 의미는 숫자가 아니라 **그 농도쌍**이다.
                half_a, half_b = ca / 2.0, cb / 2.0

                top_gap = None
                if a.top_of_curve == a.top_of_curve and b.top_of_curve == b.top_of_curve:
                    top_gap = round(abs(abs(a.top_of_curve) - abs(b.top_of_curve)), 1)

                rows.append({
                    "assay": assay,
                    "drug": a.substance,
                    "insecticide": b.substance,
                    "drug_acc_uM": round(ca, 4),
                    "insecticide_acc_uM": round(cb, 4),
                    "potency_ratio_ins_over_drug": round(ca / cb, 3),
                    "null_model": "concentration addition (Loewe), threshold level",
                    "predicted_mixture_threshold_total_uM": round(mix_1to1, 4),
                    "drug_conc_at_half_own_threshold_uM": round(half_a, 4),
                    "insecticide_conc_at_half_own_threshold_uM": round(half_b, 4),
                    "toxic_unit_sum_at_those_two": 1.0,
                    "statement": (
                        "At %.3f uM %s plus %.3f uM %s each component sits at half "
                        "its own activity threshold, yet the toxic units sum to "
                        "1.0, so concentration addition alone predicts a threshold "
                        "effect on %s. No synergy is invoked."
                        % (half_a, a.substance, half_b, b.substance, assay)),
                    "drug_cytotox_margin": a.cytotox_margin,
                    "insecticide_cytotox_margin": b.cytotox_margin,
                    "drug_guard": a.guard_verdict,
                    "insecticide_guard": b.guard_verdict,
                    "max_effect_gap_pct": top_gap,
                    "evidence_grade": (
                        "prediction_from_two_single_substance_measurements"),
                    "source_db": SRC,
                    "source_url": URL,
                    "retrieved_date": TODAY,
                    "limitation": (
                        "This is a prediction, not a measurement: no experiment in "
                        "this project or in ICE mixed these two substances. "
                        "Concentration addition also assumes comparable maximal "
                        "effects, and the two differ by %s percentage points of "
                        "curve top here, so the prediction is made only at the "
                        "activity threshold and must not be extrapolated to higher "
                        "effect levels. Neither concentration is a human exposure."
                        % ("unknown" if top_gap is None else top_gap)),
                })
    return pd.DataFrame(rows), gaps


def main():
    print("58. MEA 종점 위의 농도가산\n")
    pot = potency()
    pot.to_csv(os.path.join(DATA, "58_mea_arm_potency.csv"),
               index=False, encoding="utf-8-sig")
    print("1. 역가표 %d행" % len(pot))
    print("   가드 판정:")
    for k, v in pot.guard_verdict.value_counts().items():
        print("     %-24s %d" % (k, v))

    shared = (pot[pot.usable == "yes"].groupby("assay").arm.nunique() == 2)
    print("   양쪽 팔 모두 쓸 수 있는 assay: %d개" % int(shared.sum()))

    add, gaps = addition(pot)
    print("\n2. 농도가산 예측 %d행" % len(add))
    if not add.empty:
        add = add.sort_values("predicted_mixture_threshold_total_uM")
        for _, r in add.head(8).iterrows():
            print("   %-14s + %-22s %-46s 혼합임계 %7.3f uM"
                  % (r.drug, r.insecticide, r.assay.replace(
                      "CCTE_Shafer_MEA_dev_", "")[:44],
                     r.predicted_mixture_threshold_total_uM))
        add.to_csv(os.path.join(DATA, "58_mea_concentration_addition.csv"),
                   index=False, encoding="utf-8-sig")

    # 배제된 것을 전부 남긴다. 조용히 사라지면 안 된다.
    for _, r in pot[pot.usable == "no"].iterrows():
        gaps.append({"stage": "potency", "assay": r.assay,
                     "substance": r.substance, "arm": r.arm,
                     "gap_type": r.guard_verdict, "detail": r.guard_note})
    gp = pd.DataFrame(gaps)
    for c, v in (("source_db", SRC), ("source_url", URL),
                 ("retrieved_date", TODAY),
                 ("limitation", "배제는 결과다. 사유 없이 사라진 행은 없다.")):
        gp[c] = v
    gp.to_csv(os.path.join(DATA, "58_mea_gaps.csv"),
              index=False, encoding="utf-8-sig")
    print("\n3. 배제/공백 %d행" % len(gp))
    for k, v in gp.gap_type.value_counts().items():
        print("     %-24s %d" % (k, v))


if __name__ == "__main__":
    main()
