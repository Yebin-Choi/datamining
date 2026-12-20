# -*- coding: utf-8 -*-
"""
59. 수의학 유해사례에서 "성분이 많을수록 중증인가" 를 검정한다 - 그리고 아니다.

57 이 openFDA 수의학 종점에서 살충제 3,314건을 가져왔다. 살충제 팔은 그때까지
결과(outcome) 자료가 **하나도 없었다.** 기전 기록뿐이었다. 그래서 이 파일은
그 자체로 값지다.

그리고 거기엔 눈에 띄는 기울기가 있다.

    성분 1개  n=3,110  사망·안락사  4.4%
    성분 2개+ n=  204  사망·안락사 10.8%     약 2.5배

종을 고정해도 방향이 같다(개 3.5->5.9, 고양이 4.2->15.0, 소 42.4->63.6).
혼합 독성 보고서에 그대로 싣고 싶어지는 숫자다.

**그런데 이 비교는 혼합물을 비교하는 것이 아니다.** 성분 2개 이상인 보고는
대부분 PBO+피레트린(87), 퍼메트린+PBO(32) 같은 **다른 상품**이다. 농도도
제형도 적용 경로도 다르다. "성분이 하나 더 있다" 와 "다른 제품이다" 가 완전히
엉켜 있다. 분모(노출된 동물 수)도 없다.

그래서 교란을 줄인 비교를 한다. **같은 기본 유효성분**을 PBO 가 있을 때와
없을 때로 나누는 것이다. PBO 는 살충 활성이 없고 오직 CYP 억제로 피레트로이드를
증강하려고 넣는 물질이다. 설계된 상승작용제다. 만약 혼합이 중증도를 올린다면
여기서 보여야 한다.

결과는 이 스크립트가 출력한다. 요약하면 **지지되지 않는다**:
  - 퍼메트린 단독 vs 퍼메트린+PBO 는 겉보기에 유의하지만, 종을 개로 고정하면
    +PBO 20건에서 사망이 **0건**이다. 전체의 사망 6건이 전부 개 바깥에서 왔다.
  - 피레트린 단독 vs 피레트린+PBO 는 **반대 방향**이다.
  두 기본 성분이 서로 반대 답을 준다. 일관된 상승작용제 효과가 아니라
  제품·보고경로 차이와 잡음으로 읽는 것이 옳다.

이 파일의 결론은 음성이다. 음성을 적는 것이 이 분석의 목적이다. 57 의 값은
"살충제 팔에 결과 자료가 생겼다" 이지 "혼합이 더 치명적이다" 가 아니다.

출력
  data/59_vet_severity_by_count.csv     성분 수별, 종별 중증도
  data/59_vet_pbo_controlled.csv        같은 유효성분 x PBO 유무 비교
  data/59_vet_severity_gaps.csv         못 한 비교와 그 이유
"""

import os
import datetime
import pandas as pd

try:
    from scipy import stats
except ImportError:
    stats = None

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
TODAY = datetime.date.today().isoformat()

SRC = "openFDA /animalandveterinary/event via 57_vet_adverse_events.csv"
URL = "https://api.fda.gov/animalandveterinary/event.json"
LIM = ("Spontaneous veterinary reports with no exposure denominator. A rate "
       "here is a share of reports, never an incidence or a risk.")

MIN_N = 10          # 이보다 적으면 비교하지 않고 공백으로 남긴다


def rd(name):
    p = os.path.join(DATA, name)
    if not os.path.exists(p):
        raise SystemExit("없는 파일: %s" % p)
    return pd.read_csv(p, encoding="utf-8-sig", low_memory=False)


def load():
    v = rd("57_vet_adverse_events.csv").drop_duplicates("report_id").copy()
    v = v[v.project_arms.astype(str).str.contains("insecticide", na=False)]
    v["ps"] = v.project_substances.astype(str)
    # 사망과 안락사를 함께 센다. 수의 자료에서 안락사는 중증의 종점이다.
    v["dead"] = v.outcome_medical_status.astype(str).str.contains(
        "Died|Euthan", na=False)
    v["n_sub"] = pd.to_numeric(v.n_project_substances, errors="coerce")
    return v


def by_count(v):
    rows = []
    for sp in ["(all species)"] + sorted(v.species.dropna().unique().tolist()):
        g = v if sp == "(all species)" else v[v.species == sp]
        one, multi = g[g.n_sub == 1], g[g.n_sub >= 2]
        if len(one) < MIN_N or len(multi) < MIN_N:
            continue
        rows.append({
            "species": sp,
            "n_reports_one_ingredient": len(one),
            "pct_died_or_euthanized_one": round(100 * one.dead.mean(), 1),
            "n_reports_two_or_more": len(multi),
            "pct_died_or_euthanized_multi": round(100 * multi.dead.mean(), 1),
            "ratio": round(multi.dead.mean() / one.dead.mean(), 2)
                     if one.dead.mean() else None,
            "source_db": SRC, "source_url": URL, "retrieved_date": TODAY,
            "limitation": LIM + (
                " The two groups are different commercial products, not the same "
                "product with and without an extra ingredient, so ingredient "
                "count is confounded with formulation, concentration and route."),
        })
    return pd.DataFrame(rows)


def pbo_controlled(v):
    """같은 기본 유효성분을 PBO 유무로 가른다. 교란을 가장 많이 줄인 비교다."""
    rows, gaps = [], []
    PBO = "Piperonyl butoxide (PBO)"

    def has(s, name):
        return name.lower() in s.lower()

    for base in ("Permethrin", "Pyrethrins", "Etofenprox", "d-Phenothrin",
                 "Cyphenothrin", "Deltamethrin"):
        sel = v[v.ps.apply(lambda s: has(s, base))]
        alone = sel[sel.n_sub == 1]
        with_pbo = sel[(sel.n_sub == 2) & sel.ps.apply(lambda s: has(s, PBO))]

        for sp in ("(all species)", "Dog", "Cat"):
            a = alone if sp == "(all species)" else alone[alone.species == sp]
            b = with_pbo if sp == "(all species)" else \
                with_pbo[with_pbo.species == sp]
            if len(a) < MIN_N or len(b) < MIN_N:
                gaps.append({
                    "comparison": "%s alone vs %s + PBO" % (base, base),
                    "species": sp, "gap_type": "too_few_reports",
                    "detail": "단독 %d건, +PBO %d건. %d건 미만이면 비교하지 "
                              "않는다" % (len(a), len(b), MIN_N)})
                continue
            tbl = [[int(a.dead.sum()), int(len(a) - a.dead.sum())],
                   [int(b.dead.sum()), int(len(b) - b.dead.sum())]]
            if stats is not None:
                orr, p = stats.fisher_exact(tbl)
            else:
                orr, p = float("nan"), float("nan")
            # fisher_exact 는 [단독, +PBO] 순서의 오즈비를 준다. 우리가 묻는
            # 것은 "+PBO 가 더 나쁜가" 이므로 뒤집어 적는다.
            or_pbo = (1.0 / orr) if orr not in (0, float("inf")) and orr == orr \
                else float("inf") if orr == 0 else float("nan")
            rows.append({
                "base_active": base, "species": sp,
                "n_alone": len(a),
                "pct_died_alone": round(100 * a.dead.mean(), 1),
                "n_with_pbo": len(b),
                "pct_died_with_pbo": round(100 * b.dead.mean(), 1),
                "deaths_alone": tbl[0][0], "deaths_with_pbo": tbl[1][0],
                "odds_ratio_pbo_worse": (round(or_pbo, 2)
                                         if or_pbo == or_pbo else None),
                "fisher_p": (round(p, 5) if p == p else None),
                "direction": ("PBO worse" if b.dead.mean() > a.dead.mean()
                              else "PBO not worse"),
                "source_db": SRC, "source_url": URL, "retrieved_date": TODAY,
                "limitation": LIM + (
                    " PBO has no insecticidal activity of its own and is added to "
                    "potentiate pyrethroids, so this is the closest available "
                    "approximation to a with/without-synergist contrast. It is "
                    "still not one: the products differ in more than PBO."),
            })
    return pd.DataFrame(rows), gaps


def main():
    print("59. 수의 자료의 혼합 중증도 검정\n")
    v = load()
    print("살충제가 적힌 수의 보고 %d건 | 사망·안락사 %d건 (%.1f%%)"
          % (len(v), int(v.dead.sum()), 100 * v.dead.mean()))

    bc = by_count(v)
    bc.to_csv(os.path.join(DATA, "59_vet_severity_by_count.csv"),
              index=False, encoding="utf-8-sig")
    print("\n1. 성분 수별 (교란이 큰 비교)")
    for _, r in bc.iterrows():
        print("   %-14s 1성분 %5.1f%% (n=%4d) -> 2성분+ %5.1f%% (n=%3d)  %sx"
              % (r.species, r.pct_died_or_euthanized_one,
                 r.n_reports_one_ingredient, r.pct_died_or_euthanized_multi,
                 r.n_reports_two_or_more, r.ratio))

    pc, gaps = pbo_controlled(v)
    print("\n2. 같은 유효성분 x PBO 유무 (교란을 줄인 비교)")
    if pc.empty:
        print("   비교 가능한 쌍이 없다")
    else:
        pc.to_csv(os.path.join(DATA, "59_vet_pbo_controlled.csv"),
                  index=False, encoding="utf-8-sig")
        for _, r in pc.iterrows():
            print("   %-12s %-14s 단독 %5.1f%% (n=%4d, 사망%3d) | +PBO %5.1f%% "
                  "(n=%3d, 사망%2d)  p=%s  -> %s"
                  % (r.base_active, r.species, r.pct_died_alone, r.n_alone,
                     r.deaths_alone, r.pct_died_with_pbo, r.n_with_pbo,
                     r.deaths_with_pbo, r.fisher_p, r.direction))
        dirs = set(pc.direction)
        print("\n   방향: %s" % ", ".join(sorted(dirs)))
        if len(dirs) > 1:
            print("   **기본 성분마다 답이 반대다. 일관된 상승작용제 효과가 "
                  "아니다.**")

    gp = pd.DataFrame(gaps)
    if not gp.empty:
        for c, val in (("source_db", SRC), ("source_url", URL),
                       ("retrieved_date", TODAY),
                       ("limitation", "비교하지 않은 것도 기록이다.")):
            gp[c] = val
        gp.to_csv(os.path.join(DATA, "59_vet_severity_gaps.csv"),
                  index=False, encoding="utf-8-sig")
    print("\n3. 수가 모자라 못 한 비교 %d건" % len(gp))


if __name__ == "__main__":
    main()
