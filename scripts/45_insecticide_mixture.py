# -*- coding: utf-8 -*-
"""살충제 배합에 농도가산을 적용하고 문헌의 측정값과 맞춰 본다.

왜 이쪽이 FAERS 보다 나은가
  FAERS 에서는 상승작용을 못 가렸다. 상위 후보가 환자 한 명의 중복 보고였고
  (39d 참조), 같은 통계가 아동학대를 호흡억제보다 높게 매겼다. 자발보고에는
  용량도 노출도 없다.

  살충제 배합은 다르다. 제품에 실제로 든 농도가 적혀 있고, 성분 단독
  독성값이 문헌에 있고, 상호작용 지수를 실제로 측정한 논문이 있다.

핵심 연결
  수업 자료 C-009 는 d-Phenothrin 0.11% + Prallethrin 0.085% 다.
  무게비로 1 : 0.773 이다.

  Yoon J, Tak J-H. Pest Manag Sci 2026;82(10):9614-9627.
  doi:10.1002/ps.70998
  이 논문이 측정한 배합비가 d-phenothrin : prallethrin = 1.00 : 0.77 이다.
  소수점 둘째 자리까지 같은 배합이다. 측정 결과는 Loewe 가산 기준
  SR 0.922 (LD20), 1.000 (LD50), 1.076 (LD80) 으로 **정확히 가산**이다.

  같은 논문이 d-phenothrin : tetramethrin = 1.00 : 1.80 에서는
  SR 2.519 / 2.551 / 2.564 로 **상승작용**을 측정했다. 한 성분만 바꾸면
  가산이 상승으로 바뀐다. 이것이 과제가 요구한 "왜 상승작용이 나타날
  가능성이 있는지" 에 대한 측정된 답이다.

방법
  Loewe 농도가산. 무게분율 p_i 인 혼합물의 예측 LD50 은
      1 / LD50_mix = sum( p_i / LD50_i )
  상승비 SR = 예측 LD50 / 관측 LD50. SR > 1.5 상승, 0.67~1.5 가산,
  < 0.67 길항 (Yoon & Tak 의 기준을 그대로 쓴다).

  먼저 논문의 두 혼합물로 이 계산을 재현해 맞는지 확인하고, 그 다음에
  우리 배합에 적용한다. 재현이 안 되면 적용하지 않는다.

PBO 는 왜 따로 다루는가
  PBO 는 살충 활성이 없다. 단독 LD50 이 없으므로 농도가산을 적용할 수
  없다. CYP 를 억제해 상대 성분의 분해를 막는 **대사적** 상승작용제다.
  그래서 농도가산이 아니라 상승비(SR = 단독 LD50 / PBO 병용 LD50)로 잰다.

  중요한 단서: 포유류에서는 다르다. US EPA 재등록 결정(2006)은
  "PBO 가 포유류에서 피레스로이드 상승작용제로 효과적으로 작용한다는
  증거가 없다" 고 명시한다. 곤충의 상승작용을 사람에게 옮기면 안 된다.

한계
  문헌 LD50 은 집파리 국소처리값이다. 제품 농도는 사람이 받는 용량이
  아니다. 예측값은 같은 종 같은 투여경로 안에서만 비교할 수 있다.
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

YT = ("Yoon J, Tak J-H. Pest Manag Sci 2026;82(10):9614-9627. "
      "doi:10.1002/ps.70998")
YT_URL = "https://doi.org/10.1002/ps.70998"
LIMIT = ("문헌 LD50 은 집파리(Musca domestica) 감수성계통 암컷 국소처리값이다. "
         "제품 농도는 사람이 받는 용량이 아니다. 예측값은 같은 종 같은 "
         "투여경로 안에서만 비교할 수 있다.")

# ── 문헌 단독 독성값. 한 행이 한 주장이고 출처를 단다 ────────────────────
LD50 = {   # 성분: (LD50 ug/insect, 95% CI 하한, 상한)
    "d-Phenothrin":       (1.324, 0.858, 2.066),
    "Prallethrin":        (1.229, 0.806, 1.907),
    "Tetramethrin":       (0.949, 0.653, 1.387),
    "Permethrin":         (1.541, 0.804, 3.085),
    "Lambda-cyhalothrin": (1.939, 1.084, 3.460),
    "α-Cypermethrin":     (3.042, 1.768, 5.344),
}

# ── 문헌이 실제로 측정한 혼합물. 재현 확인에 쓴다 ───────────────────────
MEASURED = [
    {"mix": "d-Phenothrin + Prallethrin", "a": "d-Phenothrin",
     "b": "Prallethrin", "ratio_b_per_a": 0.77, "observed_ld50": 1.276,
     "sr_ld20": 0.922, "sr_ld50": 1.000, "sr_ld80": 1.076,
     "verdict": "additive"},
    {"mix": "d-Phenothrin + Tetramethrin", "a": "d-Phenothrin",
     "b": "Tetramethrin", "ratio_b_per_a": 1.80, "observed_ld50": 0.414,
     "sr_ld20": 2.519, "sr_ld50": 2.551, "sr_ld80": 2.564,
     "verdict": "synergism"},
]

# SR 판정 기준도 논문 것을 그대로 쓴다
def verdict(sr):
    if not np.isfinite(sr):
        return "계산 불가"
    return "상승작용" if sr > 1.50 else ("길항" if sr < 0.67 else "가산")


def ca_ld50(a, b, ratio_b_per_a):
    """Loewe 농도가산 예측 LD50. 무게비 a : ratio_b_per_a 인 혼합물."""
    if a not in LD50 or b not in LD50:
        return np.nan
    pa = 1.0 / (1.0 + ratio_b_per_a)
    pb = 1.0 - pa
    return 1.0 / (pa / LD50[a][0] + pb / LD50[b][0])


def main():
    # ── 1. 논문의 계산을 재현한다. 안 맞으면 쓰지 않는다 ────────────────
    print("문헌이 측정한 두 혼합물로 농도가산 계산을 재현한다")
    ok = True
    rep = []
    for m in MEASURED:
        pred = ca_ld50(m["a"], m["b"], m["ratio_b_per_a"])
        sr = pred / m["observed_ld50"]
        d = abs(sr - m["sr_ld50"])
        ok &= d < 0.02
        print("   %-30s 예측 %.4f  관측 %.4f  SR 계산 %.3f  논문 %.3f  "
              "차이 %.4f  %s"
              % (m["mix"], pred, m["observed_ld50"], sr, m["sr_ld50"], d,
                 "일치" if d < 0.02 else "불일치"))
        rep.append({**m, "ca_predicted_ld50": pred, "sr_recomputed": sr,
                    "abs_diff_vs_published": d, "source": YT,
                    "source_url": YT_URL, "retrieved_date": TODAY,
                    "limitation": LIMIT})
    pd.DataFrame(rep).to_csv(
        os.path.join(DATA, "45_published_mixtures.csv"),
        index=False, encoding="utf-8-sig")
    if not ok:
        print("\n재현에 실패했다. 우리 배합에 적용하지 않는다.")
        return
    print("   재현 성공. 같은 계산을 우리 배합에 적용한다.\n")

    # ── 2. 우리 배합에 적용한다 ────────────────────────────────────────
    c = pd.read_csv(os.path.join(DATA, "44_insecticide_combinations.csv"),
                    encoding="utf-8-sig")
    rows = []
    for _, r in c.iterrows():
        a, b = r.ingredient_a, r.ingredient_b
        ca_, cb = r.conc_a_pct, r.conc_b_pct
        ratio = (cb / ca_) if (pd.notna(ca_) and pd.notna(cb) and ca_) else np.nan
        pred = ca_ld50(a, b, ratio) if np.isfinite(ratio) else np.nan
        # 이 배합비가 문헌이 실제로 측정한 배합비와 같은가
        match, msr, mver = "", np.nan, ""
        for m in MEASURED:
            same = ({a, b} == {m["a"], m["b"]})
            if not same or not np.isfinite(ratio):
                continue
            # 어느 쪽이 분모인지 맞춘다
            rr = ratio if a == m["a"] else (1.0 / ratio if ratio else np.nan)
            if np.isfinite(rr) and abs(rr - m["ratio_b_per_a"]) < 0.03:
                match, msr, mver = m["mix"], m["sr_ld50"], m["verdict"]
        rows.append({
            "case_id": r.case_id, "ingredient_a": a, "ingredient_b": b,
            "conc_a_pct": ca_, "conc_b_pct": cb,
            "weight_ratio_b_per_a": ratio,
            "both_have_published_ld50": (a in LD50) and (b in LD50),
            "ca_predicted_mixture_ld50_ug_per_insect": pred,
            "matches_published_mixture": match,
            "published_sr_at_ld50": msr,
            "published_verdict": mver,
            "involves_pbo": bool(r.involves_pbo),
            "ld50_source": YT if (a in LD50 and b in LD50) else "",
            "ld50_source_url": YT_URL if (a in LD50 and b in LD50) else "",
            "method": "Loewe concentration addition: 1/LD50mix = sum(p_i/LD50_i)",
            "retrieved_date": TODAY, "limitation": LIMIT,
        })
    o = pd.DataFrame(rows)
    o.to_csv(os.path.join(DATA, "45_insecticide_mixture_ca.csv"),
             index=False, encoding="utf-8-sig")

    cov = o.both_have_published_ld50.sum()
    print("두 활성 배합 %d건 중 양쪽 다 문헌 LD50 이 있는 배합 %d건"
          % (len(o), cov))
    print("PBO 포함 %d건 (PBO 는 살충 활성이 없어 농도가산 대상이 아니다)"
          % int(o.involves_pbo.sum()))

    g = o[o.both_have_published_ld50]
    if len(g):
        print("\n농도가산 예측")
        print("%-8s %-20s %-20s %8s %12s %s"
              % ("배합", "성분 A", "성분 B", "무게비", "예측 LD50", "문헌 측정"))
        for _, r in g.sort_values("case_id").iterrows():
            print("%-8s %-20s %-20s %8.3f %12.4f %s"
                  % (r.case_id, r.ingredient_a[:20], r.ingredient_b[:20],
                     r.weight_ratio_b_per_a,
                     r.ca_predicted_mixture_ld50_ug_per_insect,
                     ("%s SR %.3f (%s)" % (r.matches_published_mixture,
                                           r.published_sr_at_ld50,
                                           r.published_verdict))
                     if r.matches_published_mixture else ""))

    hit = o[o.matches_published_mixture != ""]
    print("\n문헌이 실제로 측정한 배합비와 일치하는 우리 배합: %d건" % len(hit))
    for _, r in hit.iterrows():
        print("   %s  %s %.4f%% + %s %.4f%%  무게비 1 : %.3f"
              % (r.case_id, r.ingredient_a, r.conc_a_pct, r.ingredient_b,
                 r.conc_b_pct, r.weight_ratio_b_per_a
                 if r.ingredient_a == "d-Phenothrin"
                 else 1 / r.weight_ratio_b_per_a))
        print("      -> %s, Loewe SR %.3f = %s"
              % (r.matches_published_mixture, r.published_sr_at_ld50,
                 r.published_verdict))
    print("\n저장: data/45_published_mixtures.csv, "
          "data/45_insecticide_mixture_ca.csv")


if __name__ == "__main__":
    main()
