# -*- coding: utf-8 -*-
"""
S5, 혼합 독성 우선순위를 네 방법으로 매기고, 순위가 서로 얼마나 다른지를 센다.

과제 필수내용 3번("혼합 독성 예측 방법")에 대한 답이고, 이 프로젝트의 주장은
"어느 방법이 옳다"가 아니라 **"방법을 바꾸면 순위가 바뀐다, 그 폭이 이만큼이다"** 다.
그래서 네 방법을 전부 계산하고 일치도를 측정한다.

  M1  공유 분자 노드 수          강의에서 쓰는 기본 지표. 근거 등급별 민감도 띠로 낸다.
  M3  CYP 경쟁 지수              A가 기질이고 B가 억제제인가 / 둘이 같은 효소의 기질인가.
  M4  FAERS 과다보고 신호         ROR 의 하한 95% 로 정렬, 최소 보고수 3건.
  M5  네트워크 근접성             STRING 그래프에서 A의 표적과 B의 표적 사이 최단거리.

읽는 것은 ../data/evidence_table.csv **하나뿐**이다. 원본 CSV 를 다시 읽지 않는다.
그래야 "서로 다른 DB 를 어떻게 연결했는가"가 근거표 한 곳에만 있게 된다.

M1 의 민감도에 대하여
  attempts_log #12 에 적힌 대로, 등급 C(개별 측정,스크리닝 패널)를 받아주면 공유 쌍이
  20 에서 148 로 뛴다. 같은 패널에 들어갔다는 이유로 "공통 노드"가 되기 때문이다.
  따라서 M1 은 세 임계값에서 계산하고, 순위가 임계값에 따라 뒤집히는지를 같이 낸다.

출력
  ../data/methods_scores.csv       180쌍 x 각 방법의 점수와 계산 근거
  ../data/methods_agreement.csv    방법 쌍별 Kendall tau-b, 상위 20 겹침
  ../data/methods_m1_sensitivity.csv
"""
import itertools
import os
import sys

import networkx as nx
import numpy as np
import pandas as pd
from scipy.stats import kendalltau

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
AO = "RESPIRATORY DEPRESSION"
MIN_REPORTS = 3           # 이보다 적으면 점추정이 연속성 보정에 지배된다
GRADES = {"A": 3, "B": 2, "C": 1}


def load():
    e = pd.read_csv(os.path.join(DATA, "evidence_table.csv"),
                    encoding="utf-8-sig", low_memory=False)
    used = e[e.exclusion_reason.isna() | (e.exclusion_reason == "")]
    # 근거표에 살충제 팔과 신경 기준집합이 들어오면서, 여기서 arm 을 거르지
    # 않으면 M1/M3 이 조용히 다른 모집단을 보게 된다. 이 파일의 네 방법은
    # 약물 x 약물 격자에 대한 것이므로 약물 팔만 쓴다. 교차 도메인은 49 가
    # 따로 계산하고 그 쪽 결과를 섞지 않는다.
    if "arm" in used.columns:
        used = used[used.arm.isin(["drug", "n/a"])]
    return e, used


def grid(e):
    ids = e.loc[e.relation == "HAS_PUBCHEM_CID", "node_from"].str.replace("CHEM:", "",
                                                                         regex=False)
    pairs = e[e.relation == "DISPROPORTIONATE_REPORTING_OF"]
    ops = sorted(pairs.pair_opioid.dropna().unique())
    bzs = sorted(pairs.pair_benzodiazepine.dropna().unique())
    assert ops and bzs, "격자를 근거표에서 복원하지 못했다"
    return ops, bzs, set(ids)


# ───────────────────────────────────────────────────────────── M1
GENE_RELATIONS = ("TARGETS_OR_METABOLISED_BY", "PGX_ASSOCIATED_WITH",
                  "PGX_ANNOTATED_WITH", "CTD_INTERACTS_WITH",
                  "LABEL_SUBSTRATE_OF", "LABEL_INHIBITOR_OF", "LABEL_INDUCER_OF",
                  "FDA_INDEX_SUBSTRATE", "FDA_INDEX_INHIBITOR", "FDA_INDEX_INDUCER")


def drug_genes(used, min_grade):
    """약물 -> 유전자 집합. min_grade 이상 등급만 받는다."""
    g = used[used.relation.isin(GENE_RELATIONS) & used.node_to.str.startswith("GENE:")]
    g = g[g.evidence_grade.map(lambda x: GRADES.get(x, 0)) >= min_grade]
    g = g.assign(drug=g.node_from.str.replace("CHEM:", "", regex=False),
                 gene=g.node_to.str.replace("GENE:", "", regex=False))
    return g.groupby("drug").gene.apply(set).to_dict()


def m1(used, ops, bzs):
    rows, sens = [], []
    for label, mg in (("A_only", 3), ("A_plus_B", 2), ("all_grades", 1)):
        gs = drug_genes(used, mg)
        n_pairs = 0
        for o in ops:
            for b in bzs:
                sh = gs.get(o, set()) & gs.get(b, set())
                if sh:
                    n_pairs += 1
                rows.append({"opioid": o, "benzodiazepine": b, "grade_filter": label,
                             "m1_shared_nodes": len(sh),
                             "m1_jaccard": (len(sh) / len(gs.get(o, set()) | gs.get(b, set()))
                                            if (gs.get(o) or gs.get(b)) else np.nan),
                             "shared_genes": ";".join(sorted(sh)[:20])})
        sens.append({"grade_filter": label, "min_grade": mg,
                     "pairs_with_shared_node": n_pairs, "pairs_total": len(ops) * len(bzs),
                     "mean_genes_per_drug": (np.mean([len(v) for v in gs.values()])
                                             if gs else 0.0),
                     "drugs_with_any_gene": len(gs)})
    return pd.DataFrame(rows), pd.DataFrame(sens)


# ───────────────────────────────────────────────────────────── M3
def cyp_roles(used):
    """약물 -> {isoform: {roles}}. 규제 표와 라벨 추출을 합치되 출처를 들고 간다."""
    pat = used[used.relation.str.contains("SUBSTRATE|INHIBITOR|INDUCER", na=False)]
    out = {}
    prov = []
    for _, r in pat.iterrows():
        d = str(r.node_from).replace("CHEM:", "")
        iso = str(r.node_to).replace("GENE:", "")
        if not iso.startswith("CYP"):
            continue
        role = ("substrate" if "SUBSTRATE" in r.relation
                else "inhibitor" if "INHIBITOR" in r.relation else "inducer")
        out.setdefault(d, {}).setdefault(iso, set()).add(role)
        prov.append({"drug": d, "isoform": iso, "role": role,
                     "source_db": r.source_db, "evidence_grade": r.evidence_grade})
    return out, pd.DataFrame(prov)


def m3(roles, ops, bzs):
    rows = []
    for o in ops:
        for b in bzs:
            ro, rb = roles.get(o, {}), roles.get(b, {})
            inhib, compete, reasons = 0, 0, []
            for iso in set(ro) | set(rb):
                a, c = ro.get(iso, set()), rb.get(iso, set())
                # 비대칭: A가 기질이고 B가 억제제 (또는 그 반대)
                if "substrate" in a and "inhibitor" in c:
                    inhib += 1
                    reasons.append("%s: %s substrate x %s inhibitor" % (iso, o, b))
                if "substrate" in c and "inhibitor" in a:
                    inhib += 1
                    reasons.append("%s: %s substrate x %s inhibitor" % (iso, b, o))
                # 대칭: 둘이 같은 효소의 기질 -> 경쟁적 대사 저해가 그럼직하다
                if "substrate" in a and "substrate" in c:
                    compete += 1
                    reasons.append("%s: both are substrates (competition)" % iso)
            rows.append({"opioid": o, "benzodiazepine": b,
                         "m3_inhibition_pairs": inhib,
                         "m3_shared_substrate_pairs": compete,
                         "m3_score": 2 * inhib + compete,
                         "m3_reasons": " | ".join(reasons[:6])})
    df = pd.DataFrame(rows)
    # 비대칭 항(A 기질 x B 억제제)이 0 이라면, 그것이 "경쟁이 없다"는 뜻인지
    # "억제제 근거가 애초에 없다"는 뜻인지 구분해 적는다. 후자다.
    if df.m3_inhibition_pairs.sum() == 0:
        df["m3_inhibition_term_status"] = (
            "NOT SCORABLE for this grid, not zero. The asymmetric term needs one drug "
            "to be a recorded CYP inhibitor, and no grid substance is: the FDA Drug "
            "Interactions tables list index inhibitors as probes for study design "
            "(ketoconazole, gemfibrozil, sertraline, ...), none of which is an opioid "
            "or benzodiazepine in this grid, and the label extractor recovered zero "
            "inhibitor sentences (02_label_cyp_selfcheck.csv). M3 therefore rests on "
            "the symmetric term only: two substrates of one isoform competing for it.")
    else:
        df["m3_inhibition_term_status"] = "scored"
    df["m3_symmetric_term_meaning"] = (
        "Both drugs being substrates of one isoform makes competitive inhibition "
        "PLAUSIBLE. It is not evidence that the interaction occurs, and shared "
        "metabolism is not the same thing as synergistic toxicity.")
    return df


# ───────────────────────────────────────────────────────────── M4
def m4(e, ops, bzs):
    f = e[(e.relation == "DISPROPORTIONATE_REPORTING_OF") & (e.node_to == "AO:" + AO)]
    rows = []
    for o in ops:
        for b in bzs:
            m = f[(f.pair_opioid == o) & (f.pair_benzodiazepine == b)]
            if m.empty:
                rows.append({"opioid": o, "benzodiazepine": b, "m4_ror_lo95": np.nan,
                             "m4_ror": np.nan, "m4_n": np.nan, "m4_scorable": False,
                             "m4_exclusion": "cell absent from the FAERS grid"})
                continue
            r = m.iloc[0]
            n = r.denominator
            cnt = r.cell_status
            ok = str(cnt) == "scored"
            rows.append({"opioid": o, "benzodiazepine": b,
                         "m4_ror_lo95": r.ci_lo if ok else np.nan,
                         "m4_ror": r.value, "m4_n": n, "m4_scorable": ok,
                         "m4_exclusion": "" if ok else str(r.exclusion_reason)})
    return pd.DataFrame(rows)


# ───────────────────────────────────────────────────────────── M5
def m5(used, ops, bzs):
    ed = used[used.relation == "FUNCTIONALLY_ASSOCIATED_WITH"]
    G = nx.Graph()
    for _, r in ed.iterrows():
        a = str(r.node_from).replace("GENE:", "")
        b = str(r.node_to).replace("GENE:", "")
        try:
            w = float(r.value)
        except (TypeError, ValueError):
            w = 400.0
        # STRING 점수가 높을수록 가깝다 -> 거리로 뒤집는다
        G.add_edge(a, b, dist=max(1e-3, (1000.0 - w) / 1000.0))
    gs = drug_genes(used, 1)
    print("   STRING 그래프 노드 %d , 간선 %d" % (G.number_of_nodes(), G.number_of_edges()))

    # 각 약물의 표적 중 그래프에 있는 것만
    tg = {d: sorted(set(v) & set(G.nodes)) for d, v in gs.items()}
    cache = {}

    def dmin(A, B):
        best = np.inf
        for a in A[:40]:
            if a not in cache:
                try:
                    cache[a] = nx.single_source_dijkstra_path_length(
                        G, a, cutoff=4.0, weight="dist")
                except Exception:
                    cache[a] = {}
            lens = cache[a]
            for b in B[:40]:
                if b in lens:
                    best = min(best, lens[b])
        return best

    rows = []
    for o in ops:
        for b in bzs:
            A, B = tg.get(o, []), tg.get(b, [])
            if not A or not B:
                rows.append({"opioid": o, "benzodiazepine": b, "m5_min_distance": np.nan,
                             "m5_score": np.nan, "m5_n_targets_opioid": len(A),
                             "m5_n_targets_benzo": len(B),
                             "m5_exclusion": "one drug has no STRING-mapped target"})
                continue
            d = dmin(A, B)
            rows.append({"opioid": o, "benzodiazepine": b,
                         "m5_min_distance": (None if d == np.inf else round(d, 4)),
                         "m5_score": (0.0 if d == np.inf else 1.0 / (1.0 + d)),
                         "m5_n_targets_opioid": len(A), "m5_n_targets_benzo": len(B),
                         "m5_exclusion": "no path within cutoff" if d == np.inf else ""})
    return pd.DataFrame(rows)


# ──────────────────────────────────────────────────── 방법 간 일치도
def agreement(df):
    cols = {"M1_all_grades": "m1_shared_nodes_all_grades",
            "M1_A_plus_B": "m1_shared_nodes_A_plus_B",
            "M3": "m3_score", "M4": "m4_ror_lo95", "M5": "m5_score"}
    rows = []
    for (na, ca), (nb, cb) in itertools.combinations(cols.items(), 2):
        sub = df[[ca, cb]].dropna()
        # 둘 다 점수가 매겨진 쌍에서만 비교한다. 결측을 0으로 채우면
        # "점수를 못 준 것"이 "점수가 낮은 것"으로 바뀌어 일치도가 부풀어 오른다.
        if len(sub) < 5:
            rows.append({"method_a": na, "method_b": nb, "n_comparable_pairs": len(sub),
                         "kendall_tau_b": None, "p_value": None, "top20_overlap": None,
                         "note": "fewer than 5 pairs scorable by both methods"})
            continue
        t, p = kendalltau(sub[ca], sub[cb], variant="b")
        ta = set(df.dropna(subset=[ca]).nlargest(20, ca).index)
        tb = set(df.dropna(subset=[cb]).nlargest(20, cb).index)
        rows.append({"method_a": na, "method_b": nb, "n_comparable_pairs": len(sub),
                     "kendall_tau_b": round(float(t), 4),
                     "p_value": float(p),
                     "top20_overlap": len(ta & tb),
                     "note": ""})
    out = pd.DataFrame(rows)
    out["key_limitation"] = (
        "Restricted to pairs scorable by BOTH methods, so n differs per row. Filling "
        "unscorable cells with zero would turn 'could not score' into 'scored low' and "
        "inflate agreement. tau-b handles the heavy ties in M1 and M3.")
    return out


def main():
    e, used = load()
    ops, bzs = grid(e)[0], grid(e)[1]
    print("격자 %d x %d = %d쌍" % (len(ops), len(bzs), len(ops) * len(bzs)))

    print("\nM1 공유 분자 노드")
    m1_long, m1_sens = m1(used, ops, bzs)
    print(m1_sens.to_string(index=False))
    m1_sens.to_csv(os.path.join(DATA, "methods_m1_sensitivity.csv"),
                   index=False, encoding="utf-8-sig")

    wide = None
    for label in ("A_only", "A_plus_B", "all_grades"):
        part = (m1_long[m1_long.grade_filter == label]
                .set_index(["opioid", "benzodiazepine"])[["m1_shared_nodes", "m1_jaccard"]]
                .add_suffix("_" + label))
        wide = part if wide is None else wide.join(part)
    wide = wide.reset_index()

    print("\nM3 CYP 경쟁 지수")
    roles, prov = cyp_roles(used)
    prov.to_csv(os.path.join(DATA, "methods_cyp_roles_used.csv"),
                index=False, encoding="utf-8-sig")
    print("   역할 근거 %d행 | 약물 %d종 | 억제제 근거 %d행"
          % (len(prov), prov.drug.nunique(), (prov.role == "inhibitor").sum()))
    d3 = m3(roles, ops, bzs)
    print("   억제 쌍이 있는 조합 %d | 공통 기질 조합 %d"
          % (int((d3.m3_inhibition_pairs > 0).sum()),
             int((d3.m3_shared_substrate_pairs > 0).sum())))

    print("\nM4 FAERS 과다보고")
    d4 = m4(e, ops, bzs)
    print("   점수 가능 %d / %d" % (int(d4.m4_scorable.sum()), len(d4)))

    print("\nM5 네트워크 근접성")
    d5 = m5(used, ops, bzs)
    print("   거리 계산 가능 %d / %d" % (int(d5.m5_score.notna().sum()), len(d5)))

    df = (wide.merge(d3, on=["opioid", "benzodiazepine"])
              .merge(d4, on=["opioid", "benzodiazepine"])
              .merge(d5, on=["opioid", "benzodiazepine"]))
    df["pair"] = df.opioid + " x " + df.benzodiazepine
    df.to_csv(os.path.join(DATA, "methods_scores.csv"), index=False, encoding="utf-8-sig")

    print("\n방법 간 일치도 (Kendall tau-b)")
    ag = agreement(df)
    ag.to_csv(os.path.join(DATA, "methods_agreement.csv"),
              index=False, encoding="utf-8-sig")
    print(ag[["method_a", "method_b", "n_comparable_pairs",
              "kendall_tau_b", "top20_overlap"]].to_string(index=False))

    print("\nM4 상위 10 (ROR 하한 95%%, 보고 %d건 이상)" % MIN_REPORTS)
    top = df[df.m4_scorable].nlargest(10, "m4_ror_lo95")
    print(top[["pair", "m4_ror_lo95", "m4_ror", "m4_n",
               "m1_shared_nodes_all_grades", "m3_score"]].to_string(index=False))


if __name__ == "__main__":
    main()
