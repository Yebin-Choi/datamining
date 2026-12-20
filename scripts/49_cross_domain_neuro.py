# -*- coding: utf-8 -*-
"""두 노출군이 신경 관련 유전자·단백질에서 만나는지 검정한다.

이 파일이 과제의 중심 질문에 답한다. 묻는 것은 하나다.
  **중추신경 억제 의약품과 살충제 성분이 같은 신경 관련 유전자·단백질에
  수렴하는가. 수렴한다면 그것이 혼합 독성의 경로가 될 수 있는가.**

왜 유전자를 축으로 두는가
  두 노출군은 쓰임도 투여 경로도 규제 체계도 다르다. FAERS 같은 보고 자료로는
  둘을 한 격자에 올릴 수 없다. 살충제는 자발보고 의약품 감시망에 거의 올라오지
  않기 때문이다. 둘이 실제로 만나는 곳은 **분자 수준**이고, 그래서 유전자와
  단백질이 유일하게 공통인 좌표계다. 강의자료 w8-2 의 조인 규칙 그대로,
  이름이 아니라 식별자에서 만나게 한다.

세 가지를 따로 계산한다. 셋은 서로 다른 주장이고 섞으면 안 된다.

  (1) 공유 신경 유전자   두 물질의 기록이 같은 유전자를 지목하는가.
      이것은 **기록이 같은 유전자를 가리킨다**는 뜻이지 같은 방향으로
      작용한다는 뜻이 아니다. 두 물질이 GABRA1 에 모두 붙어도 하나는
      강화하고 하나는 억제할 수 있다.

  (2) 대사 경로 다리     한쪽이 억제하는 CYP 를 다른 쪽이 기질로 쓰는가.
      이것이 혼합 독성의 고전적 배치다. 기질과 억제제가 만나야 내부 용량이
      올라간다. 우리 의약품 32종은 라벨 문장 165개를 검토했을 때 **전부
      기질이고 억제제가 0종**이었다(02_label_cyp_summary.csv). 즉 의약품끼리는
      이 배치가 성립하지 않는다. PBO(피페로닐 부톡사이드)는 살충 활성이 없고
      오로지 CYP 를 억제해 상대 성분의 분해를 막으려고 배합에 넣는, **설계된
      상승작용제**다. 빠져 있던 절반이 다른 노출군에 있다.

  (3) 경로 수렴          유전자가 달라도 같은 경로에 모이는가.

음성 대조를 반드시 같이 낸다
  공유 유전자 수는 그냥 두면 **잘 연구된 유전자를 가진 물질**의 순위가 된다.
  두 물질이 각각 유전자를 많이 가지면 교집합은 저절로 커진다. 그래서 셋을 건다.

  (가) 비신경 대조: 같은 계산을 신경 기준 집합 **밖의** 유전자로 한다.
       신경 유전자에서만 수렴이 크면 그 수렴은 축에 특이적이다. 비신경에서도
       같으면 그것은 '유전자를 많이 가진 물질끼리 만난다'는 말일 뿐이다.
  (나) 순열 귀무분포: 각 물질의 유전자 수를 고정한 채 전체 유전자 풀에서
       무작위로 뽑아 교집합 분포를 만든다. 관측값이 이 분포 안이면 신호가 아니다.
  (다) 연구 편향 보정: 유전자가 몇 개 물질에 걸쳐 나오는지로 역빈도 가중한다.
       모든 물질이 건드리는 CYP3A4 한 칸과 두 물질만 공유하는 칸은 같은 무게일
       수 없다. 원값과 가중값을 **둘 다** 적는다. 하나만 적으면 고른 쪽이 답이 된다.

종 처리
  33 에서 밟은 함정을 그대로 피한다. 직교 유전자는 GeneID 가 다르므로
  GeneID 로 세면 같은 OPRM1 이 사람·쥐·생쥐로 여러 번 세어져 분모가 부푼다.
  **유전자 기호**를 노드 하나로 보고 종 구성은 따로 적는다.

한계 (결과 파일에 같이 적는다)
  * 공유 노드는 기록의 일치이지 생물학적 주장이 아니다. 방향도 세기도 말하지 않는다.
  * 살충제의 assay 활성은 시험관 값이고 사람이 받는 용량이 아니다.
  * 같은 제품에 함께 들어 있다는 것은 함께 노출된다는 뜻이지 상승작용의 증거가 아니다.
  * 여기서 '혼합 독성 가능성'은 **경로가 존재한다**는 뜻이지 그 경로가 사람에서
    작동한다는 것을 보였다는 뜻이 아니다. 작동 여부는 이 자료로 답할 수 없다.

입력  data/04_drug_gene_nodes.csv            의약품 arm 유전자 노드
      data/45_insecticide_gene_nodes.csv     살충제 arm 유전자 노드        (45)
      data/48_neuro_gene_reference.csv       신경·정신 기준 유전자 집합    (48)
      data/04e_gene_species.csv              종 구성
      data/02_label_cyp_summary.csv          의약품 CYP 역할 (전부 기질)
      data/45_insecticide_ctd_chem_gene.csv  살충제 CTD 상호작용 (억제/증가 방향) (45)
      data/48_neuro_pathways.csv             경로 멤버십                   (48)

출력  data/49_crossdomain_shared_genes.csv   쌍별 공유 노드 (원값·가중값·순열 p)
      data/49_neuro_specificity.csv          신경 대 비신경 음성 대조
      data/49_cyp_bridge.csv                 억제제x기질 배치
      data/49_pathway_convergence.csv        경로 수렴
      data/49_crossdomain_summary.csv        facts.json 으로 갈 머릿수
      data/49_crossdomain_gaps.csv           비어 있던 입력과 그 이유
"""
import re
import os
import sys
import time

import numpy as np
import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
TODAY = time.strftime("%Y-%m-%d")

RNG = np.random.default_rng(20261219)
N_PERM = 2000

LIMIT_SHARED = (
    "A shared gene node means two records name the same gene. It does not mean the "
    "two substances act on it in the same direction or with comparable potency. "
    "Counts are collapsed to gene symbol, so orthologs in different species are one "
    "node; the species mix is reported separately."
)
LIMIT_CYP = (
    "An inhibitor-substrate configuration is the route by which one substance can "
    "raise another's internal dose. Its presence here is a route, not a demonstrated "
    "interaction: no measurement in this project shows the route operating in a human."
)

GAPS = []


def gap(step, reason, detail=""):
    GAPS.append({"step": step, "reason": reason, "detail": detail,
                 "retrieved_date": TODAY})
    print("  [gap] %s: %s %s" % (step, reason, detail))


def read(fname, required=True):
    """결과가 아니라 입력이 없는 것이므로, 없으면 조용히 비우지 않고 기록한다."""
    fp = os.path.join(DATA, fname)
    if not os.path.exists(fp):
        gap(fname, "input_missing",
            "이 파일을 만드는 수집 단계가 아직 실행되지 않았다")
        if required:
            print("  !! %s 없음 - 그 블록은 건너뛴다" % fname)
        return pd.DataFrame()
    df = pd.read_csv(fp, encoding="utf-8-sig", low_memory=False)
    print("  %-42s %6d행" % (fname, len(df)))
    return df


def norm_sym(s):
    return str(s).strip().upper()


# ───────────────────────────────────────────────────────────────────
# 1. 두 arm 의 유전자 노드를 기호 기준으로 모은다
# ───────────────────────────────────────────────────────────────────
def load_arms():
    drug = read("04_drug_gene_nodes.csv")
    ins = read("45_insecticide_gene_nodes.csv")

    frames = []
    if not drug.empty:
        d = drug.rename(columns={"drug": "substance"}).copy()
        d["arm"] = "drug"
        frames.append(d)
    if not ins.empty:
        i = ins.rename(columns={"drug": "substance"}).copy()
        i["arm"] = "insecticide"
        frames.append(i)
    if not frames:
        return pd.DataFrame()

    nodes = pd.concat(frames, ignore_index=True, sort=False)
    nodes["gene_symbol"] = nodes["gene_symbol"].map(norm_sym)
    nodes["substance"] = nodes["substance"].astype(str).str.strip()
    nodes = nodes[nodes.gene_symbol.notna() & (nodes.gene_symbol != "NAN")]
    nodes = nodes[nodes.gene_symbol != ""]
    return nodes


def neuro_set():
    """신경 기준 집합. 분석가가 고른 목록이 아니라 48 이 DB 에서 받은 것이다.

    **한 가지 기준만 쓰지 않는다.** 48 이 받아온 집합은 유전자 4천 개 규모이고,
    그 정도면 사람 유전자의 상당 부분이다. 그렇게 넓은 집합으로 '신경 유전자를
    공유한다' 고 말하면 거의 모든 쌍이 공유하게 되어 말 자체가 비어 버린다.

    그래서 근거 등급으로 세 겹을 만들고 **세 겹 모두에서** 답을 낸다.
    답이 겹에 따라 뒤집히면, 그것이 결과다 (20_methods.py 가 M1 을 세 문턱에서
    돌리는 것과 같은 이유다).

      strict  A      규제기관 판단이나 그에 준하는 기록
      medium  A+B    큐레이션된 기록까지
      broad   A+B+C  단일 측정과 스크리닝까지 (48 이 준 그대로)
    """
    ref = read("48_neuro_gene_reference.csv")
    if ref.empty:
        gap("neuro_reference", "input_missing",
            "신경 기준 집합이 없으면 신경 특이성을 말할 수 없다")
        return {}, pd.DataFrame()
    col = "gene_symbol" if "gene_symbol" in ref.columns else ref.columns[1]
    ref[col] = ref[col].map(norm_sym)
    ref = ref[ref[col].notna() & ~ref[col].isin(["", "NAN"])]

    g = ref.get("evidence_grade")
    tiers = {}
    if g is None:
        gap("neuro_reference", "no_evidence_grade",
            "등급 열이 없어 한 겹으로만 쓴다")
        tiers["broad"] = set(ref[col])
    else:
        gu = ref["evidence_grade"].astype(str).str.upper().str[0]
        tiers["strict"] = set(ref.loc[gu == "A", col])
        tiers["medium"] = set(ref.loc[gu.isin(["A", "B"]), col])
        tiers["broad"] = set(ref[col])
    for k, v in tiers.items():
        print("  신경 기준 %-7s %5d 유전자" % (k, len(v)))
    return tiers, ref


# ───────────────────────────────────────────────────────────────────
# 2. 쌍별 공유 노드. 원값, 역빈도 가중값, 순열 p 를 같이 낸다
# ───────────────────────────────────────────────────────────────────
def shared_genes(nodes, tiers):
    # 주 기준은 medium 이다. 가장 좁은 겹은 교집합이 거의 비어 순위가 서지 않고,
    # 가장 넓은 겹은 거의 모든 쌍이 걸려 구별이 안 된다. 세 겹을 다 적되
    # 하나를 주로 삼아야 순위를 말할 수 있으므로 가운데를 주로 둔다.
    primary = ("medium" if tiers.get("medium") else
               "broad" if tiers.get("broad") else None)
    neuro = tiers.get(primary, set()) if primary else set()
    print("  주 기준: %s (%d 유전자)" % (primary, len(neuro)))

    drugs = sorted(nodes[nodes.arm == "drug"].substance.unique())
    inss = sorted(nodes[nodes.arm == "insecticide"].substance.unique())
    if not drugs or not inss:
        gap("shared_genes", "one_arm_empty",
            "arm 한쪽이 비어 교차 쌍을 만들 수 없다")
        return pd.DataFrame(), {}

    gset = {s: set(g.gene_symbol) for s, g in nodes.groupby("substance")}

    # 역빈도 가중: 많은 물질이 공유하는 유전자일수록 한 칸의 무게를 줄인다
    n_sub = nodes.substance.nunique()
    freq = nodes.drop_duplicates(["substance", "gene_symbol"]) \
                .gene_symbol.value_counts()
    weight = {g: np.log(1.0 + n_sub / float(c)) for g, c in freq.items()}

    pool = sorted(set(nodes.gene_symbol))
    pool_neuro = np.array([g in neuro for g in pool])
    pool_idx = {g: k for k, g in enumerate(pool)}

    # 순열 귀무분포는 (크기_a, 크기_b) 에만 의존하므로 크기쌍별로 한 번만 만든다
    null_cache = {}

    def perm_p(na, nb, observed):
        if observed == 0 or not neuro:
            return np.nan, np.nan
        key = (na, nb)
        if key not in null_cache:
            draws = np.empty(N_PERM, dtype=np.int32)
            for t in range(N_PERM):
                a = RNG.choice(len(pool), size=na, replace=False)
                b = RNG.choice(len(pool), size=nb, replace=False)
                inter = np.intersect1d(a, b, assume_unique=True)
                draws[t] = int(pool_neuro[inter].sum())
            null_cache[key] = draws
        d = null_cache[key]
        p = float((d >= observed).sum() + 1) / float(N_PERM + 1)
        return p, float(d.mean())

    rows = []
    for a in drugs:
        ga = gset[a]
        for b in inss:
            gb = gset[b]
            inter = ga & gb
            inter_neuro = inter & neuro
            na, nb = len(ga), len(gb)
            p, null_mean = perm_p(na, nb, len(inter_neuro))
            row_tiers = {"n_shared_neuro_%s" % k: len(inter & v)
                         for k, v in tiers.items()}
            rows.append({
                "drug": a,
                "insecticide": b,
                "n_genes_drug": na,
                "n_genes_insecticide": nb,
                "n_shared": len(inter),
                "n_shared_neuro": len(inter_neuro),
                "neuro_tier_used": primary,
                **row_tiers,
                "n_shared_non_neuro": len(inter) - len(inter_neuro),
                "jaccard": len(inter) / float(len(ga | gb)) if (ga | gb) else 0.0,
                "shared_weighted": round(sum(weight.get(g, 0.0) for g in inter), 4),
                "shared_neuro_weighted": round(
                    sum(weight.get(g, 0.0) for g in inter_neuro), 4),
                "perm_p_neuro": p,
                "perm_null_mean_neuro": null_mean,
                "shared_neuro_symbols": ";".join(sorted(inter_neuro)),
                "shared_symbols": ";".join(sorted(inter)),
                "source_db": "derived from 04_drug_gene_nodes.csv + "
                             "45_insecticide_gene_nodes.csv + "
                             "48_neuro_gene_reference.csv",
                "retrieved_date": TODAY,
                "limitation": LIMIT_SHARED,
            })
    df = pd.DataFrame(rows)
    if not df.empty and df.perm_p_neuro.notna().any():
        # 480쌍을 검정하므로 FDR 을 통제한다
        m = df.perm_p_neuro.notna()
        p = df.loc[m, "perm_p_neuro"].values
        order = np.argsort(p)
        q = np.empty_like(p)
        n = len(p)
        prev = 1.0
        for rank in range(n - 1, -1, -1):
            i = order[rank]
            val = p[i] * n / (rank + 1)
            prev = min(prev, val)
            q[i] = min(prev, 1.0)
        df.loc[m, "perm_q_neuro"] = q
    return df, weight


# ───────────────────────────────────────────────────────────────────
# 3. 음성 대조: 신경 대 비신경
# ───────────────────────────────────────────────────────────────────
def neuro_specificity(shared, neuro, pool, _pair_expect=None):
    """수렴이 신경 축에 특이적인가, 아니면 유전자를 많이 가져서인가.

    **기준선이 없으면 이 표는 읽을 수 없다.** 공유 칸의 72%가 신경 유전자라는
    말은, 애초에 우리 유전자 풀의 몇 %가 신경 유전자인지를 같이 적어야만
    뜻이 생긴다. 풀의 72%가 신경 유전자라면 72%는 그냥 기대값이다.
    그래서 풀 비율과 농축비를 같은 표에 넣는다.
    """
    if shared.empty or not neuro:
        gap("neuro_specificity", "no_input", "공유표 또는 기준집합 없음")
        return pd.DataFrame()

    rows = []
    for label, col in (("neuro", "n_shared_neuro"),
                       ("non_neuro", "n_shared_non_neuro")):
        v = shared[col].astype(float)
        rows.append({
            "gene_class": label,
            "n_pairs": int(len(v)),
            "n_pairs_with_any": int((v > 0).sum()),
            "share_pairs_with_any": round(float((v > 0).mean()), 4),
            "mean_shared": round(float(v.mean()), 4),
            "median_shared": float(v.median()),
            "max_shared": float(v.max()),
        })
    out = pd.DataFrame(rows)

    # 신경 유전자가 전체 풀에서 차지하는 비율 대비, 공유 칸에서 차지하는 비율
    tot_n = float(shared.n_shared_neuro.sum())
    tot_x = float(shared.n_shared_non_neuro.sum())
    out["share_of_all_shared_slots"] = [
        round(tot_n / (tot_n + tot_x), 4) if (tot_n + tot_x) else np.nan,
        round(tot_x / (tot_n + tot_x), 4) if (tot_n + tot_x) else np.nan,
    ]
    # 기준선: 우리 유전자 풀에서 신경 기준에 드는 비율. 이것이 기대값이다.
    n_pool = len(pool)
    n_pool_neuro = len(pool & neuro)
    base = (n_pool_neuro / float(n_pool)) if n_pool else np.nan
    out["n_genes_in_pool"] = n_pool
    out["share_of_gene_pool"] = [round(base, 4), round(1 - base, 4)]
    out["enrichment_vs_pool"] = [
        round(out.loc[0, "share_of_all_shared_slots"] / base, 3)
        if base else np.nan,
        round(out.loc[1, "share_of_all_shared_slots"] / (1 - base), 3)
        if base < 1 else np.nan,
    ]
    # ── 두 번째 기준선. 이것이 진짜 대조다 ────────────────────────────────
    # 풀 기준선(29.7%)은 틀린 비교였다. 우리 두 팔은 애초에 풀이 아니다.
    # 약물 팔의 유전자 집합은 그 자체로 54~100% 가 신경이고(중앙 73%),
    # 살충제 팔은 0~50%(중앙 42%)다. 신경에 치우친 두 집합을 겹치면 겹친
    # 자리도 신경이 많은 것이 **당연하다.** 풀과 견주면 그 당연한 것이
    # 2.44배로 보인다.
    #
    # 그래서 각 물질이 가진 자기 신경 비율을 고정한 채, 두 집합이 무작위로
    # 겹쳤다면 겹친 자리가 신경일 확률을 쌍마다 계산해 공유 칸 수로 가중
    # 평균한다. 이것과 견주어야 "신경 축으로 모였다" 를 물을 수 있다.
    #
    # #124 와 같은 실패였다. 대조군이 낮게 나올 수 없는 설계면 그것은
    # 대조가 아니다.
    if _pair_expect is not None and _pair_expect[1] > 0:
        exp_cond = _pair_expect[0] / _pair_expect[1]
        out["share_expected_given_arm_composition"] = [
            round(exp_cond, 4), round(1 - exp_cond, 4)]
        out["enrichment_vs_arm_composition"] = [
            round(out.loc[0, "share_of_all_shared_slots"] / exp_cond, 3)
            if exp_cond else np.nan,
            round(out.loc[1, "share_of_all_shared_slots"] / (1 - exp_cond), 3)
            if exp_cond < 1 else np.nan,
        ]
    else:
        exp_cond = np.nan
        out["share_expected_given_arm_composition"] = np.nan
        out["enrichment_vs_arm_composition"] = np.nan

    out["interpretation"] = [
        "Two baselines, and they do not agree. Against the whole gene pool "
        "(%.1f%% neuro of %d genes) the observed %.1f%% of shared slots is %.2fx. "
        "But the two arms are not drawn from that pool: their own gene sets are "
        "already neuro-weighted. Holding each substance's own neuro share fixed, "
        "the expected share of shared slots is %.1f%%, and the observed share is "
        "%.2fx that. The second number is the one that answers the question."
        % (100 * base, n_pool, 100 * out.loc[0, "share_of_all_shared_slots"],
           out.loc[0, "share_of_all_shared_slots"] / base,
           100 * exp_cond if exp_cond == exp_cond else float("nan"),
           (out.loc[0, "share_of_all_shared_slots"] / exp_cond)
           if exp_cond == exp_cond and exp_cond else float("nan")),
        "The non-neuro row is the control. If its enrichment is also near 1, the "
        "convergence is a gene-count effect and not specific to neurotoxicity.",
    ]
    out["source_db"] = "derived from 49_crossdomain_shared_genes.csv"
    out["retrieved_date"] = TODAY
    out["limitation"] = (
        "This contrast tests whether convergence is concentrated on the neuro axis. "
        "It cannot show that a shared neuro gene mediates a mixture effect."
    )
    return out


# ───────────────────────────────────────────────────────────────────
# 4. 대사 경로 다리: 억제제 x 기질
# ───────────────────────────────────────────────────────────────────
def cyp_bridge(nodes):
    """한쪽이 억제하는 CYP 를 다른 쪽이 기질로 쓰는 배치를 찾는다.

    의약품 쪽 역할은 FDA 라벨 문장에서 뽑은 것이고 전부 '기질'이다.
    살충제 쪽 방향은 CTD 의 InteractionActions 에 적힌 것만 쓴다.
    둘 다 **기록된 것**이고, 우리가 약리 지식으로 붙인 것이 아니다.
    """
    lab = read("02_label_cyp_summary.csv")
    ctd = read("45_insecticide_ctd_chem_gene.csv")
    if lab.empty or ctd.empty:
        gap("cyp_bridge", "input_missing", "라벨 역할 또는 살충제 CTD 없음")
        return pd.DataFrame()

    lab = lab.copy()
    lab["isoform_u"] = lab["isoform"].map(norm_sym)
    subs = lab[lab.role.str.lower() == "substrate"]

    # CTD 의 InteractionActions 에서 CYP 활성/발현을 내리는 방향만 고른다.
    act_col = "InteractionActions" if "InteractionActions" in ctd.columns else None
    gene_col = "GeneSymbol" if "GeneSymbol" in ctd.columns else None
    # CTD 는 자기 MeSH 이름을 쓴다. deltamethrin 은 "decamethrin" 으로 들어 있다.
    # 그대로 쓰면 보고서에 같은 물질이 두 이름으로 나온다. 45 가 붙여 둔
    # ingredient(우리 교재 이름) 를 쓰고, CTD 이름은 따로 적는다.
    chem_col = ("ingredient" if "ingredient" in ctd.columns
                else "ChemicalName" if "ChemicalName" in ctd.columns else None)
    if not (act_col and gene_col and chem_col):
        gap("cyp_bridge", "schema_mismatch",
            "CTD 열 이름이 예상과 다르다: %s" % ",".join(ctd.columns[:12]))
        return pd.DataFrame()

    ctd = ctd.copy()
    ctd["gene_u"] = ctd[gene_col].map(norm_sym)
    cyp = ctd[ctd.gene_u.str.startswith("CYP")]
    if cyp.empty:
        gap("cyp_bridge", "no_cyp_rows", "살충제 CTD 에 CYP 행이 없다")
        return pd.DataFrame()

    acts = cyp[act_col].astype(str).str.lower()
    cyp = cyp.assign(
        lowers_activity=acts.str.contains("decreases.*activity", regex=True),
        raises_activity=acts.str.contains("increases.*activity", regex=True),
        lowers_expression=acts.str.contains("decreases.*expression", regex=True),
        raises_expression=acts.str.contains("increases.*expression", regex=True),
    )

    # 종을 반드시 들고 간다. 33 에서 배운 것이다: 설치류 CYP2B1 과 사람 CYP2B6 은
    # 다른 유전자다. 라벨의 CYP2B6 에 설치류 행을 붙이면 사람 이야기가 아니게 된다.
    org_col = "Organism" if "Organism" in ctd.columns else None
    if org_col is None:
        gap("cyp_bridge", "no_organism_column",
            "CTD 에 종 열이 없어 사람/동물을 가르지 못한다")

    rows = []
    for _, s in subs.iterrows():
        iso = s["isoform_u"]
        # 라벨은 CYP3A 처럼 패밀리로 적기도 한다. 그래서 접두 일치를 썼는데,
        # 접두 일치는 **숫자가 이어 붙는 쪽**까지 잡는다. 라벨의 CYP3A4 가
        # 생쥐 Cyp3a44 와 Cyp3a41a 를 끌어왔다(54행). CYP3A4 는 CYP3A44 의
        # 접두어다. 이것은 의도한 패밀리 확장이 아니라 문자열 사고다.
        #
        # 규칙을 명시한다. 라벨이 패밀리(CYP + 숫자 + 문자, 끝에 숫자 없음)면
        # 그 패밀리의 구성원을 받고, 라벨이 특정 효소(끝이 숫자)면 **정확히
        # 같은 기호만** 받는다. 종 필터는 그 다음 관문이지 이 관문의 대역이
        # 아니다. 하류에서 걸러진다고 상류의 잘못된 결합을 남겨 두면,
        # 그 수가 요약표(524, 141)에 그대로 실린다.
        if re.fullmatch(r"CYP\d+[A-Z]+", iso):          # 예: CYP3A  (패밀리)
            hit = cyp[cyp.gene_u.str.fullmatch(re.escape(iso) + r"\d+[A-Z]*")
                      | cyp.gene_u.eq(iso)]
        else:                                           # 예: CYP3A4 (특정 효소)
            hit = cyp[cyp.gene_u.eq(iso)]
        for _, c in hit.iterrows():
            direction = ("decreases_activity" if c.lowers_activity else
                         "increases_activity" if c.raises_activity else
                         "decreases_expression" if c.lowers_expression else
                         "increases_expression" if c.raises_expression else
                         "other_or_unspecified")
            organism = str(c[org_col]) if org_col else ""
            is_human = organism.startswith("Homo sapiens")
            # 유도(발현 증가)도 내부 용량을 바꾼다. 다만 **방향이 반대**이므로
            # 억제와 한 칸에 넣으면 안 된다. 세 번째 배치로 따로 적는다.
            if direction in ("decreases_activity", "decreases_expression"):
                conf = "inhibitor_x_substrate"
            elif direction in ("increases_expression", "increases_activity"):
                conf = "inducer_x_substrate"
            else:
                conf = "modulator_x_substrate"
            rows.append({
                "drug": s["drug"],
                "drug_role": "substrate",
                "drug_role_source": "openFDA label free text (02_label_cyp_summary)",
                "cyp_isoform_label": s["isoform"],
                "insecticide": c[chem_col],
                "insecticide_name_in_ctd": c.get("ChemicalName", ""),
                "name_match_type": c.get("match_type", ""),
                "insecticide_gene": c["gene_u"],
                "organism": organism,
                "is_human_record": is_human,
                "insecticide_action_raw": c[act_col],
                "insecticide_direction": direction,
                "configuration": conf,
                "pubmed_ids": c.get("PubMedIDs", ""),
                "source_db": "openFDA label + CTD curated chemical-gene interaction",
                "retrieved_date": TODAY,
                "limitation": LIMIT_CYP,
            })
    out = pd.DataFrame(rows)
    if out.empty:
        gap("cyp_bridge", "no_overlap",
            "라벨이 적은 isoform 과 CTD 가 적은 CYP 가 겹치지 않았다")
        return out

    # PBO 는 CYP 를 억제하라고 넣는 상승작용제인데, CTD 의 큐레이션은 **유도**가
    # 주를 이룬다. 기대와 다르면 기대가 아니라 자료를 적는다. 몇 건인지 센다.
    pbo = out[out.insecticide.str.contains("iperonyl", case=False, na=False)]
    if not pbo.empty:
        n_inh = int((pbo.configuration == "inhibitor_x_substrate").sum())
        if n_inh == 0:
            gap("cyp_bridge", "pbo_no_inhibition_row",
                "PBO 는 CYP 억제 목적으로 배합되는 물질인데 CTD 가 적은 방향은 "
                "유도(발현 증가)가 주다. 억제 행 0건, 전체 %d행. 기대가 아니라 "
                "기록을 적는다" % len(pbo))
    if org_col is not None:
        n_h = int(out.is_human_record.sum())
        if n_h == 0:
            gap("cyp_bridge", "no_human_record",
                "다리 행이 전부 비사람 종이다. 사람 이야기로 읽으면 안 된다")
    return out


# ───────────────────────────────────────────────────────────────────
# 5. 경로 수렴
# ───────────────────────────────────────────────────────────────────
def pathway_convergence(nodes):
    pw = read("48_neuro_pathways.csv")
    kegg = read("04_kegg_pathways.csv")
    if pw.empty and kegg.empty:
        gap("pathway_convergence", "input_missing", "경로 멤버십 파일 없음")
        return pd.DataFrame()

    # 48 과 04 의 경로 파일을 둘 다 쓴다. 한쪽만 쓰면 한 arm 의 경로가 통째로 빠진다.
    src = pd.concat([d for d in (pw, kegg) if not d.empty],
                    ignore_index=True, sort=False)
    sym_col = next((c for c in ("gene_symbol", "symbol", "gene") if c in src.columns),
                   None)
    pid = next((c for c in ("pathway_id", "pathway") if c in src.columns), None)
    pname = next((c for c in ("pathway_name", "name") if c in src.columns), None)
    if not pid:
        gap("pathway_convergence", "schema_mismatch",
            "경로 파일에 경로 식별자 열이 없다: %s" % ",".join(src.columns[:12]))
        return pd.DataFrame()

    src = src.copy()
    # KEGG 는 Entrez GeneID 로만 적는다. 노드표의 (gene_id -> 기호) 로 옮긴다.
    # 옮기지 못하면 그 행은 기호 좌표계에 올릴 수 없으므로 기록하고 버린다.
    if sym_col is None or src[sym_col].isna().all():
        if "gene_id" not in src.columns:
            gap("pathway_convergence", "schema_mismatch",
                "유전자 기호도 GeneID 도 없다: %s" % ",".join(src.columns[:12]))
            return pd.DataFrame()
        id2sym = (nodes.dropna(subset=["gene_id"])
                       .assign(_i=lambda x: x.gene_id.astype(float).astype("Int64")
                                             .astype(str))
                       .drop_duplicates("_i")
                       .set_index("_i").gene_symbol.to_dict())
        src["_i"] = (pd.to_numeric(src.gene_id, errors="coerce")
                       .astype("Int64").astype(str))
        sym_col = "gene_symbol_mapped"
        src[sym_col] = src["_i"].map(id2sym)
        n_lost = int(src[sym_col].isna().sum())
        if n_lost:
            gap("pathway_convergence", "geneid_not_in_node_table",
                "경로 %d행의 GeneID 가 노드표에 없어 기호로 옮기지 못했다" % n_lost)
        src = src[src[sym_col].notna()]

    src[sym_col] = src[sym_col].map(norm_sym)
    arm_of = nodes.groupby("gene_symbol").arm.agg(lambda s: set(s))

    rows = []
    for p, grp in src.groupby(pid):
        genes = set(grp[sym_col]) & set(arm_of.index)
        if not genes:
            continue
        d = {g for g in genes if "drug" in arm_of[g]}
        i = {g for g in genes if "insecticide" in arm_of[g]}
        if not (d and i):
            continue
        rows.append({
            "pathway_id": p,
            "pathway_name": (grp[pname].iloc[0] if pname else ""),
            "n_genes_in_pathway_total": int(grp[sym_col].nunique()),
            "n_genes_drug_arm": len(d),
            "n_genes_insecticide_arm": len(i),
            "n_genes_both_arms": len(d & i),
            "genes_drug_arm": ";".join(sorted(d)),
            "genes_insecticide_arm": ";".join(sorted(i)),
            "genes_both_arms": ";".join(sorted(d & i)),
            "source_db": "KEGG / Reactome pathway membership",
            "retrieved_date": TODAY,
            "limitation": (
                "Pathway membership is an annotation. Two arms appearing in one "
                "pathway means their genes are annotated to it, not that either "
                "substance perturbs the pathway."
            ),
        })
    if not rows:
        gap("pathway_convergence", "no_pathway_holds_both_arms",
            "두 arm 의 유전자가 함께 들어 있는 경로가 없었다")
        return pd.DataFrame()
    return pd.DataFrame(rows).sort_values(
        ["n_genes_both_arms", "n_genes_insecticide_arm"], ascending=False)


# ───────────────────────────────────────────────────────────────────
def main():
    print("입력 읽기")
    nodes = load_arms()
    if nodes.empty:
        print("\n유전자 노드가 없다. 45 가 먼저 돌아야 한다.")
        pd.DataFrame(GAPS).to_csv(
            os.path.join(DATA, "49_crossdomain_gaps.csv"),
            index=False, encoding="utf-8-sig")
        return 1
    tiers, ref = neuro_set()
    neuro = tiers.get("medium") or tiers.get("broad") or set()
    print("  arm: 의약품 %d종 / 살충제 %d종, 유전자 기호 %d개"
          % (nodes[nodes.arm == "drug"].substance.nunique(),
             nodes[nodes.arm == "insecticide"].substance.nunique(),
             nodes.gene_symbol.nunique()))

    print("\n2. 쌍별 공유 노드 + 순열 귀무분포 (%d회)" % N_PERM)
    shared, weight = shared_genes(nodes, tiers)
    if not shared.empty:
        shared = shared.sort_values(
            ["n_shared_neuro", "shared_neuro_weighted"], ascending=False)
        shared.to_csv(os.path.join(DATA, "49_crossdomain_shared_genes.csv"),
                      index=False, encoding="utf-8-sig")
        print("  %d쌍, 신경 유전자를 공유하는 쌍 %d개"
              % (len(shared), int((shared.n_shared_neuro > 0).sum())))
        top = shared.head(5)
        for _, r in top.iterrows():
            print("    %-16s x %-24s 공유신경 %2d  p=%s"
                  % (r.drug, r.insecticide, r.n_shared_neuro,
                     ("%.4f" % r.perm_p_neuro) if pd.notna(r.perm_p_neuro) else "na"))

    # 2b. 기준 집합을 좁히고 넓히면 1위가 바뀌는가. 바뀌면 그것이 결과다.
    if not shared.empty:
        sens = []
        for k in ("strict", "medium", "broad"):
            c = "n_shared_neuro_%s" % k
            if c not in shared.columns:
                continue
            s = shared.sort_values(c, ascending=False)
            top = s.iloc[0] if len(s) and s.iloc[0][c] > 0 else None
            sens.append({
                "neuro_tier": k,
                "n_reference_genes": len(tiers.get(k, set())),
                "n_pairs_sharing_any": int((shared[c] > 0).sum()),
                "max_shared": int(shared[c].max()),
                "top_pair": ("%s + %s" % (top.drug, top.insecticide))
                            if top is not None else "none",
                "source_db": "derived", "retrieved_date": TODAY,
                "limitation": (
                    "The top pair is reported per reference tier precisely because "
                    "it can change with the tier. A result that holds at one tier "
                    "only is a result about the inclusion rule."),
            })
        if sens:
            sd = pd.DataFrame(sens)
            sd.to_csv(os.path.join(DATA, "49_neuro_tier_sensitivity.csv"),
                      index=False, encoding="utf-8-sig")
            print("\n2b. 기준 집합 민감도")
            print(sd[["neuro_tier", "n_reference_genes", "n_pairs_sharing_any",
                      "max_shared", "top_pair"]].to_string(index=False))

    print("\n3. 음성 대조 (신경 대 비신경)")
    # 쌍마다 "두 집합이 각자의 신경 비율을 유지한 채 겹쳤다면" 의 기대값을
    # 미리 계산해 넘긴다. 공유 칸 수로 가중한 분자와 분모다.
    _arm_genes = {a: {k: set(v.str.upper()) for k, v in
                      nodes[nodes.arm == a].groupby("substance").gene_symbol}
                  for a in ("drug", "insecticide")}
    _num = _den = 0.0
    for _, _r in shared.iterrows():
        _nd, _ni = float(_r.n_genes_drug), float(_r.n_genes_insecticide)
        _sh = float(_r.n_shared_neuro) + float(_r.n_shared_non_neuro)
        if not (_nd and _ni and _sh):
            continue
        _fd = len(_arm_genes["drug"].get(_r.drug, set()) & neuro) / _nd
        _fi = len(_arm_genes["insecticide"].get(_r.insecticide, set()) & neuro) / _ni
        _d = _fd * _fi + (1 - _fd) * (1 - _fi)
        if _d <= 0:
            continue
        _num += (_fd * _fi / _d) * _sh
        _den += _sh
    spec = neuro_specificity(shared, neuro, set(nodes.gene_symbol),
                             _pair_expect=(_num, _den))
    if not spec.empty:
        spec.to_csv(os.path.join(DATA, "49_neuro_specificity.csv"),
                    index=False, encoding="utf-8-sig")
        print(spec[["gene_class", "n_pairs_with_any", "mean_shared",
                    "share_of_all_shared_slots", "share_of_gene_pool",
                    "enrichment_vs_pool"]].to_string(index=False))

    print("\n4. 대사 경로 다리 (억제제 x 기질)")
    br = cyp_bridge(nodes)
    if not br.empty:
        br.to_csv(os.path.join(DATA, "49_cyp_bridge.csv"),
                  index=False, encoding="utf-8-sig")
        print("  %d행, 그 중 inhibitor_x_substrate %d행"
              % (len(br), int((br.configuration == "inhibitor_x_substrate").sum())))
        print("  관련 살충제: %s"
              % ", ".join(sorted(br.insecticide.unique())[:8]))

    print("\n5. 경로 수렴")
    pc = pathway_convergence(nodes)
    if not pc.empty:
        pc.to_csv(os.path.join(DATA, "49_pathway_convergence.csv"),
                  index=False, encoding="utf-8-sig")
        print("  두 arm 이 함께 등장하는 경로 %d개" % len(pc))
        for _, r in pc.head(5).iterrows():
            print("    %-10s %-46s 양쪽 %d"
                  % (r.pathway_id, str(r.pathway_name)[:46], r.n_genes_both_arms))

    # ── 요약: facts.json 으로 갈 숫자만 ──
    summ = [{
        "metric": "n_drug_substances_with_genes",
        "value": int(nodes[nodes.arm == "drug"].substance.nunique())},
        {"metric": "n_insecticide_substances_with_genes",
         "value": int(nodes[nodes.arm == "insecticide"].substance.nunique())},
        {"metric": "n_gene_symbols_total", "value": int(nodes.gene_symbol.nunique())},
        {"metric": "n_neuro_reference_genes", "value": int(len(neuro))},
        {"metric": "n_cross_pairs", "value": int(len(shared))},
        {"metric": "n_cross_pairs_sharing_neuro_gene",
         "value": int((shared.n_shared_neuro > 0).sum()) if not shared.empty else 0},
        {"metric": "n_cyp_bridge_rows", "value": int(len(br))},
        {"metric": "n_inhibitor_x_substrate",
         "value": int((br.configuration == "inhibitor_x_substrate").sum())
         if not br.empty else 0},
        {"metric": "n_pathways_both_arms", "value": int(len(pc))},
    ]
    s = pd.DataFrame(summ)
    s["source_db"] = "derived"
    s["retrieved_date"] = TODAY
    s.to_csv(os.path.join(DATA, "49_crossdomain_summary.csv"),
             index=False, encoding="utf-8-sig")

    pd.DataFrame(GAPS or [{"step": "", "reason": "", "detail": "",
                           "retrieved_date": TODAY}]).to_csv(
        os.path.join(DATA, "49_crossdomain_gaps.csv"),
        index=False, encoding="utf-8-sig")
    print("\n요약 -> data/49_crossdomain_summary.csv, 빈 입력 %d건" % len(GAPS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
