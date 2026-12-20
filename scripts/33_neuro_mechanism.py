# -*- coding: utf-8 -*-
"""시험관 신경 표적 자료를 계열별로 정리한다. 순위는 매기지 않는다.

이 파일은 한 번 통째로 다시 썼다. 앞 판에서 틀린 것이 넷이었다.

1. 행을 세었다. PubChem 은 주석된 표적 단백질 하나당 한 행을 뱉는다.
   GABA-A 처럼 소단위가 많은 수용체는 **측정 한 번이 16행** 이 된다.
   3,322행이 실제로는 1,367개 측정이었고, 부풀림이 계열마다 달랐다
   (벤조 3.64배, 진정 1.58배, 오피오이드 1.18배). 비교하려는 바로 그
   축에서 분모가 세 배 차이로 틀어져 있었다. 지금은 (물질, AID) 하나를
   한 측정으로 접는다.

2. 같은 실험을 두 번 세었다. 구성 AID 와 "... : Summary" AID 가 따로
   실려 있다. Summary 행을 뺀다.

3. 표적을 GeneID 숫자로 셌다. 같은 OPRM1 이 사람,쥐,생쥐,소,기니피그로
   다섯 번 세어진다 (04e 에서 확인: 표적 103개 중 사람은 44개뿐). 직교
   유전자가 따로 세어지면 표적 개수가 부풀고 Jaccard 의 분모도 부풀어
   중첩이 실제보다 작게 나온다. 지금은 **유전자 기호** 를 표적 하나로
   보고, 종 구성을 따로 적는다. 강의자료 w8-2 의 조인 규칙이다.

4. 역가에 숨은 필터가 있었다. 표적 주석이 있는 행만 남기고 있었는데
   역가와는 상관이 없는 조건이고 어디에도 적혀 있지 않았다. Ki 값의
   23%가 그렇게 조용히 빠졌다. 뺐다.

그리고 **계열 사이 역가 순위를 내지 않는다.** 강의자료 w2-2:
"NEVER RANK [AChE IC50 vs CYP IC50] AGAINST EACH OTHER" 와 "Higher
potency only in comparable contexts." 오피오이드 Ki 는 mu,kappa,delta 를
섞은 값이고 벤조 Ki 는 거의 전부 벤조디아제핀 결합부위 하나다. 표적이
다르면 중앙값을 나란히 놓는 것 자체가 비교가 아니다. 표적을 고정했을
때의 값만 적는다.

입력  data/04d_tox21_neuro_assays.csv, data/04e_gene_species.csv
출력  data/33_neuro_assay_coverage.csv   계열별 활성 비율 (측정 단위)
      data/33_neuro_target_overlap.csv   계열 사이 표적 중첩 (기호 기준)
      data/33_neuro_potency.csv          표적을 고정한 Ki
"""
import itertools
import math
import os
import sys
import time

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _openfda as of

DATA = of.DATA
RETRIEVED = time.strftime("%Y-%m-%d")
POTENCY_MEASURE = "Ki"
LIMIT = ("in vitro assay calls; an Active call is an assay result, not "
         "inhibition in the body, and concentrations here are not human doses")


def wilson(k, n, z=1.96):
    """비율의 신뢰구간. n 이 작고 비율이 0 에 붙을 때 정규근사는 못 쓴다."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (c - r) / d), min(1.0, (c + r) / d))


def load():
    d = pd.read_csv(os.path.join(DATA, "04d_tox21_neuro_assays.csv"),
                    encoding="utf-8-sig")
    sp = pd.read_csv(os.path.join(DATA, "04e_gene_species.csv"),
                     encoding="utf-8-sig")
    sp["gene_id"] = sp.gene_id.astype(str)
    d["gene_id"] = d.target_gene_id.apply(
        lambda x: "" if pd.isna(x) or str(x).strip() == ""
        else str(int(float(x))))
    d = d.merge(sp[["gene_id", "symbol", "scientific_name", "tax_id",
                    "is_human"]], on="gene_id", how="left")
    d["symbol_up"] = d.symbol.fillna("").str.upper()

    n0 = len(d)
    if "is_summary_aid" in d.columns:
        d = d[~d.is_summary_aid.fillna(False).astype(bool)]
    print("Summary AID 제거: %d -> %d행" % (n0, len(d)))
    return d


def results(d):
    """(물질, AID) 를 한 측정으로 접는다. 하나라도 Active 면 Active."""
    g = d.groupby(["substance", "grid_class", "aid"], as_index=False).agg(
        activity_outcome=("activity_outcome",
                          lambda s: "Active" if (s == "Active").any()
                          else ("Inactive" if (s == "Inactive").any()
                                else "Inconclusive")),
        assay_name=("assay_name", "first"))
    print("행 %d -> 측정 %d (물질 x 분석)" % (len(d), len(g)))
    return g


def coverage(res):
    """계열마다 몇 개를 쟀고 몇 개가 Active 였나.

    전체 비율은 쓰지 않는다. 계열마다 **어떤 분석을 받았는지** 가 달라서
    전체 비율은 약리보다 분석 구성을 반영한다. 둘 이상의 계열을 같이 잰
    분석 안에서만 비교하고, 거기서도 순위를 말하지 않는다. 받침이
    몇 물질인지를 같은 행에 적는다.
    """
    multi = (res.groupby("aid").grid_class.nunique() >= 2)
    shared = set(multi[multi].index)
    res = res.assign(in_shared_assay=res.aid.isin(shared))

    rows = []
    for cls, x in res.groupby("grid_class"):
        s = x[x.in_shared_assay]
        k, n = int((s.activity_outcome == "Active").sum()), len(s)
        lo, hi = wilson(k, n)
        ka, na = int((x.activity_outcome == "Active").sum()), len(x)
        rows.append({
            "grid_class": cls,
            "n_results_all": na, "n_active_all": ka,
            "pct_active_all": round(100.0 * ka / na, 1) if na else None,
            "n_substances_all": x.substance.nunique(),
            "n_assays_all": x.aid.nunique(),
            "n_results_shared": n, "n_active_shared": k,
            "pct_active_shared": round(100.0 * k / n, 1) if n else None,
            "ci_low_shared": round(100 * lo, 1), "ci_high_shared": round(100 * hi, 1),
            "n_substances_shared": s.substance.nunique(),
            "n_assays_shared": s.aid.nunique(),
            "n_substances_active_shared": s[s.activity_outcome == "Active"]
                                          .substance.nunique(),
            "share_of_class_data_in_shared":
                round(100.0 * n / na, 1) if na else None,
            "unit_of_count": "one result per substance x assay",
            "comparable": None,
            "source_db": "PubChem BioAssay", "retrieved_date": RETRIEVED,
            "limitation": LIMIT})
    cov = pd.DataFrame(rows)
    # 받침이 세 물질도 안 되거나 측정이 서른도 안 되면 옆에 세우지 않는다.
    cov["comparable"] = ((cov.n_substances_shared >= 3)
                         & (cov.n_results_shared >= 30))
    # 활성 결과가 한 분석에 쏠려 있으면 그것도 적는다.
    top = []
    for cls, x in res[res.in_shared_assay].groupby("grid_class"):
        a = x[x.activity_outcome == "Active"]
        if len(a):
            c = a.aid.value_counts()
            top.append((cls, c.index[0], int(c.iloc[0]), len(a)))
        else:
            top.append((cls, "", 0, 0))
    t = pd.DataFrame(top, columns=["grid_class", "top_active_aid",
                                   "n_active_in_top_aid", "n_active_shared2"])
    cov = cov.merge(t[["grid_class", "top_active_aid", "n_active_in_top_aid"]],
                    on="grid_class", how="left")
    return cov, shared


def overlap(d):
    """계열 사이 표적 중첩. 표적 하나는 **유전자 기호** 하나다.

    GeneID 로 세면 직교유전자가 따로 세어져 중첩이 작게 나온다. 기호로
    접되, 그 기호가 어느 종에서 온 것인지를 행에 남긴다. 받침이 한
    물질뿐이면 계열의 성질이 아니라 그 물질 하나의 성질이다.
    """
    act = d[(d.activity_outcome == "Active") & (d.symbol_up != "")]
    sets, meta = {}, {}
    for cls, x in act.groupby("grid_class"):
        sets[cls] = set(x.symbol_up)
        meta[cls] = x
    rows = []
    for a, b in itertools.combinations(sorted(sets), 2):
        sh = sets[a] & sets[b]
        ua = sets[a] | sets[b]
        xa = meta[a][meta[a].symbol_up.isin(sh)]
        xb = meta[b][meta[b].symbol_up.isin(sh)]
        rows.append({
            "class_a": a, "class_b": b,
            "n_targets_a": len(sets[a]), "n_targets_b": len(sets[b]),
            "n_shared": len(sh), "n_union": len(ua),
            "jaccard": round(len(sh) / len(ua), 4) if ua else None,
            "shared_symbols": "; ".join(sorted(sh)[:20]),
            "n_substances_a": xa.substance.nunique(),
            "n_substances_b": xb.substance.nunique(),
            "n_assays_a": xa.aid.nunique(), "n_assays_b": xb.aid.nunique(),
            "narrowest_support": min(xa.substance.nunique(),
                                     xb.substance.nunique()) if len(sh) else 0,
            "species_a": "; ".join(sorted(xa.scientific_name.dropna().unique())),
            "species_b": "; ".join(sorted(xb.scientific_name.dropna().unique())),
            "target_identity": "NCBI gene symbol, orthologs collapsed",
            "source_db": "PubChem BioAssay + NCBI Gene",
            "retrieved_date": RETRIEVED,
            "limitation": ("a shared symbol means both classes were measured at "
                           "the same gene product, possibly in different species; "
                           "narrowest_support = 1 means one substance carries it")})
    tri = sets.get("opioid", set()) & sets.get("benzodiazepine", set()) \
        & sets.get("sedative", set())
    rows.append({"class_a": "all three", "class_b": "", "n_shared": len(tri),
                 "shared_symbols": "; ".join(sorted(tri)),
                 "target_identity": "NCBI gene symbol, orthologs collapsed",
                 "source_db": "PubChem BioAssay + NCBI Gene",
                 "retrieved_date": RETRIEVED})
    return pd.DataFrame(rows)


def potency(d):
    """표적을 고정했을 때의 Ki. 계열 사이 순위는 내지 않는다.

    앞 판의 잘못 둘: 측정량을 섞었고 (Ki, IC50, EC50, ED50, Kd),
    표적 주석이 있는 행만 쓰는 숨은 조건이 있었다. 지금은 Ki 만,
    전체 자료에서, 중복을 접고, **유전자 기호별로** 낸다. 계열 중앙값은
    표적이 섞여 있어 비교가 되지 않으므로 내지 않는다.
    """
    k = d[(d.activity_outcome == "Active")
          & (d.activity_name.astype(str).str.strip() == POTENCY_MEASURE)
          & d.activity_value_um.notna()].copy()
    k = k.drop_duplicates(["substance", "aid", "symbol_up", "activity_value_um"])
    rows = []
    for (cls, sym), x in k.groupby(["grid_class", "symbol_up"]):
        if sym == "":
            continue
        v = x.drop_duplicates(["substance", "aid"]).activity_value_um
        if len(v) < 3:
            continue
        rows.append({
            "grid_class": cls, "target_symbol": sym,
            "species": "; ".join(sorted(x.scientific_name.dropna().unique())),
            "measure": POTENCY_MEASURE, "unit": "uM",
            "n_values": len(v), "n_substances": x.substance.nunique(),
            "n_assays": x.aid.nunique(),
            "q1": round(v.quantile(.25), 4), "median": round(v.median(), 4),
            "q3": round(v.quantile(.75), 4),
            "comparable_within_target": x.substance.nunique() >= 3,
            "source_db": "PubChem BioAssay", "retrieved_date": RETRIEVED,
            "limitation": ("Ki at one gene product; values at different targets "
                           "are not comparable and no cross-class ranking is "
                           "reported")})
    return pd.DataFrame(rows).sort_values(["grid_class", "n_values"],
                                          ascending=[True, False])


def main():
    d = load()
    res = results(d)
    cov, shared = coverage(res)
    ov = overlap(d)
    pot = potency(d)

    cov.to_csv(os.path.join(DATA, "33_neuro_assay_coverage.csv"),
               index=False, encoding="utf-8-sig")
    ov.to_csv(os.path.join(DATA, "33_neuro_target_overlap.csv"),
              index=False, encoding="utf-8-sig")
    pot.to_csv(os.path.join(DATA, "33_neuro_potency.csv"),
               index=False, encoding="utf-8-sig")

    print("\n둘 이상 계열을 잰 분석 %d개" % len(shared))
    print("\n활성 비율 (측정 단위, 공유 분석 안)")
    for _, r in cov.iterrows():
        print("  %-15s %4d/%-4d = %5s%% [%4s, %5s]  물질 %d, 분석 %d, 비교가능 %s"
              % (r.grid_class, r.n_active_shared, r.n_results_shared,
                 r.pct_active_shared, r.ci_low_shared, r.ci_high_shared,
                 r.n_substances_shared, r.n_assays_shared, r.comparable))
        if r.n_active_in_top_aid:
            print("      활성 %d개 중 %d개가 AID %s 하나에서 나왔다"
                  % (r.n_active_shared, r.n_active_in_top_aid, r.top_active_aid))

    print("\n표적 중첩 (유전자 기호 기준)")
    for _, r in ov.iterrows():
        if r.class_a == "all three":
            print("  세 계열 공통  %d개  %s" % (r.n_shared, r.shared_symbols))
        else:
            print("  %-14s-%-14s 공유 %2d  J=%s  받침 최소 %s물질"
                  % (r.class_a, r.class_b, r.n_shared, r.jaccard,
                     r.narrowest_support))
            if r.n_shared:
                print("      %s" % r.shared_symbols[:92])

    print("\n역가 (Ki, 표적 고정)")
    if len(pot):
        for _, r in pot.iterrows():
            print("  %-15s %-9s n=%-3d 물질 %d  중앙값 %8.4f uM  %s"
                  % (r.grid_class, r.target_symbol, r.n_values,
                     r.n_substances, r["median"], r.species[:34]))
    print("\n계열 사이 역가 순위는 내지 않는다. 표적이 다르면 비교가 아니다.")


if __name__ == "__main__":
    main()
