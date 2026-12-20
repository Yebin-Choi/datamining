# -*- coding: utf-8 -*-
"""
여섯 계열 쌍을 일곱 개 자료에서 동시에 본다 (자료 간 삼각측량).

왜 이 표가 이 프로젝트의 중심인가
  혼합독성을 한 자료로 판정하려는 순간 그 자료의 편향이 결론이 된다.
  FAERS 는 보고된 것을 재고, DDInter 는 큐레이터가 판단한 것을 재고,
  SIDER 는 라벨에 적힌 것을 재고, 라벨 경고는 규제가 명문화한 것을 재고,
  TWOSIDES 는 남이 계산한 FAERS 신호를 재고, ClinicalTrials 는 사람에게
  실제로 같이 투여하도록 설계된 시험을 센다. 여섯 가지가 재는 것이 다 다르다.

  그래서 이 표의 쓸모는 "어느 쌍이 위험한가" 가 아니라 "자료마다 다른 답이
  나오는가, 그렇다면 그 불일치가 체계적인가" 다. 불일치가 무작위면 잡음이고,
  체계적이면 각 자료가 무엇을 재는지를 드러낸다.

방법
  계열 쌍(6개)마다 여섯 자료의 요약값을 한 행으로 모은다. 자료마다 단위가
  다르므로 **한 칸에 섞어 평균내지 않는다**. 각 값은 그 자료 안에서만 비교한다.
  w2-2 의 "서로 다른 분석의 값을 서로 겨루지 말 것" 을 계열 쌍 수준에서 지킨다.

한계
  각 자료의 쌍 포함 여부가 다르다. DDInter 는 465쌍 중 334쌍만 등급이 있고,
  TWOSIDES 는 임계값을 넘은 쌍만 공개하므로 중앙값에 바닥이 있다. 포함 자체가
  선택이라 빠진 칸은 "안전" 이 아니라 "기록 없음" 이다. 커버리지 열을 반드시
  같이 읽어야 한다.
"""
import os
import sys

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")


def rd(name, **kw):
    p = os.path.join(DATA, name)
    return pd.read_csv(p, encoding="utf-8-sig", **kw) if os.path.exists(p) else None


def norm_pair(a, b, cmap):
    ca, cb = cmap.get(a, ""), cmap.get(b, "")
    return "-".join(sorted([ca, cb])) if ca and cb else ""


def main():
    singles = rd("03d_class_singles.csv")
    cmap = dict(zip(singles["substance"], singles["grid_class"]))

    nulls = rd("35_pair_all_nulls.csv")
    nulls["pair_key"] = [norm_pair(a, b, cmap)
                         for a, b in zip(nulls["drug_a"], nulls["drug_b"])]
    resp = nulls[nulls["ao_group"] == "respiratory"]

    dd = rd("05_ddinter_pairs.csv")
    tw = rd("06_twosides_pairs.csv")
    sid = rd("20_sider_our_terms.csv")
    lab = rd("21_label_warning_matrix.csv")
    ct = rd("16_clinicaltrials_combination.csv")
    tu = rd("25_toxic_units_pairs.csv")

    # SIDER: 물질별로 호흡 결과어가 라벨에 적혀 있는가
    sider_resp = set()
    if sid is not None:
        sider_resp = set(sid[sid["ao_group"] == "respiratory"]["substance"])

    # 라벨 상호경고: a 의 라벨이 b 의 계열을 경고하는가 (양쪽 다)
    warns = {}
    if lab is not None:
        for _, r in lab.iterrows():
            warns[r["substance"]] = {
                "benzodiazepine": bool(r.get("warns_benzodiazepine", False)),
                "opioid": bool(r.get("warns_opioid", False)),
                "sedative": bool(r.get("warns_sedative_hypnotic", False)
                                 or r.get("warns_barbiturate", False)),
            }

    # ClinicalTrials: 계열 쌍별 공동 등재 시험 수
    ct_count = {}
    if ct is not None:
        for _, r in ct.iterrows():
            subs = [s.strip() for s in str(r["substances"]).split(";") if s.strip()]
            for i in range(len(subs)):
                for j in range(i + 1, len(subs)):
                    k = norm_pair(subs[i], subs[j], cmap)
                    if k:
                        ct_count[k] = ct_count.get(k, set())
                        ct_count[k].add(r["nct_id"])

    pairs = sorted(set(resp["pair_key"]) - {""})
    rows = []
    for k in pairs:
        r = resp[resp["pair_key"] == k]
        n_pairs = len(r[["drug_a", "drug_b"]].drop_duplicates())

        d = dd[dd["class_pair"] == k] if dd is not None else None
        if d is not None and len(d):
            graded = d[d["severity"].isin(["Major", "Moderate", "Minor"])]
            n_major = int((d["severity"] == "Major").sum())
            n_graded = int(len(graded))
            pct_major = round(100.0 * n_major / n_graded, 1) if n_graded else None
        else:
            n_major = n_graded = 0
            pct_major = None

        t = tw[tw["class_pair"] == k] if tw is not None else None
        tw_med = round(float(t["ror_recomputed"].median()), 2) if t is not None and len(t) else None
        tw_n = int(len(t[["drug_a", "drug_b"]].drop_duplicates())) if t is not None and len(t) else 0

        # SIDER: 이 계열 쌍에 속한 물질 중 호흡 결과어가 라벨에 있는 비율
        members = sorted({s for s, c in cmap.items() if c in k.split("-")})
        sid_hit = sum(1 for m in members if m in sider_resp)

        # 라벨 상호경고 비율: 쌍의 양쪽이 서로의 계열을 경고하는 쌍의 비율
        ca, cb = k.split("-")[0], k.split("-")[-1]
        both, checked = 0, 0
        for _, rr in r[["drug_a", "drug_b"]].drop_duplicates().iterrows():
            a, b = rr["drug_a"], rr["drug_b"]
            if a in warns and b in warns:
                checked += 1
                if warns[a].get(cmap[b], False) and warns[b].get(cmap[a], False):
                    both += 1
        recip = round(100.0 * both / checked, 1) if checked else None

        # 독성 단위 합산 예측 (CATMoS 쪽이 커버리지가 넓다. 실험값과 섞지 않는다)
        tu_med = tu_n = None
        if tu is not None:
            tt = tu[(tu["class_pair"] == k)
                    & (tu["ld50_source"] == "catmos_predicted")]
            if len(tt):
                tu_med = round(float(tt["ca_predicted_mixture_ld50_mgkg"].median()), 1)
                tu_n = int(len(tt))

        rows.append({
            "class_pair": k,
            "n_pairs_faers": n_pairs,
            "faers_hsa_median": round(float(r["hsa"].median()), 3),
            "faers_bliss_median": round(float(r["bliss"].median()), 3),
            "faers_exceeds_independence": bool(float(r["bliss"].median()) > 1.0),
            "ddinter_n_graded": n_graded,
            "ddinter_pct_major": pct_major,
            "twosides_n_pairs": tw_n,
            "twosides_ror_median": tw_med,
            "sider_members": len(members),
            "sider_members_with_respiratory_label": sid_hit,
            "label_pairs_checked": checked,
            "label_pct_reciprocal_warning": recip,
            "trials_with_both_registered": len(ct_count.get(k, set())),
            "ca_predicted_mixture_ld50_mgkg_catmos": tu_med,
            "n_pairs_with_ld50": tu_n,
            "note": ("단위가 다른 여섯 자료다. 한 칸에 섞어 평균내지 않는다. "
                     "빈 칸은 안전이 아니라 기록 없음이다."),
        })

    out = pd.DataFrame(rows).sort_values("faers_hsa_median", ascending=False)
    p = os.path.join(DATA, "37_source_triangulation.csv")
    out.to_csv(p, index=False, encoding="utf-8-sig")

    pd.set_option("display.width", 220)
    print("계열 쌍 x 자료 일곱 가지\n")
    show = out[["class_pair", "faers_hsa_median", "faers_bliss_median",
                "ddinter_pct_major", "ca_predicted_mixture_ld50_mgkg_catmos",
                "twosides_ror_median", "sider_members_with_respiratory_label",
                "label_pct_reciprocal_warning", "trials_with_both_registered"]]
    print(show.to_string(index=False))

    print("\n읽는 법")
    print("  faers_hsa_median      1 을 넘으면 센 쪽 단독보다 쌍이 높다 (기준선 의존)")
    print("  faers_bliss_median    확률척도 독립 기준. 1 을 넘어야 상승작용")
    print("  ddinter_pct_major     등급이 있는 쌍 중 Major 비율")
    print("  twosides_ror_median   남이 계산한 FAERS 쌍 신호. 공개 임계값 때문에 바닥이 있다")
    print("  label_pct_reciprocal  양쪽 라벨이 서로의 계열을 경고하는 쌍의 비율")
    print("  ca_predicted_..._ld50 독성 단위 합산 예측 혼합 LD50, 설치류 경구. 작을수록 독함")
    print("  trials_with_both      사람 시험에 두 물질이 함께 등재된 건수")
    print("\n저장: %s" % p)


if __name__ == "__main__":
    main()
