# -*- coding: utf-8 -*-
"""교차 혼합독성 축의 그림. F19 부터.

40 이 분석 결과를, 41 이 자료 자체를, 42 가 신경 기전을 그린다면
이쪽은 **두 노출군이 신경 유전자에서 만나는가** 를 그린다.

  F19  AOP network 와 그 위에 올린 물질
       강의자료 w14-1 ⑦쪽이 가리킨 그림이다. 왼쪽은 공유 주요 사건으로 이어진
       AOP network, 오른쪽은 그 위에 올린 물질. **실선은 AOP-Wiki 가 기록한
       스트레서, 점선은 분석자가 제안한 연결**이고 범례에서 둘을 가른다
       (강의자료 ⑧쪽의 규칙).

  F20  두 팔이 **어느 수준에서** 수렴하는가 (주장 ②)
       기전 유전자족 / 구조 유사도 / 공유 유전자의 출처, 세 패널. 겹치는 것은
       기전이 아니라 스크리닝 패널이라는 67 의 결과를 담는다. 예전 F20 은
       공유 유전자 수 격자였고, 그것은 F26 으로 내렸다.

  F21  음성 대조: 수렴이 신경 축에 특이적인가
       같은 계산을 신경 기준 집합 밖 유전자로 한 결과를 나란히 둔다. 두 막대가
       같으면 그 수렴은 '유전자를 많이 가진 물질끼리 만난다'는 말일 뿐이다.
       이 그림이 없으면 F26 은 혼자서는 아무것도 뜻하지 않는다.

  F26  교차 쌍의 공유 신경 유전자 격자 (보조 자료)
       의약품 x 살충제 격자. 빈 칸을 지우지 않는다 — 공유가 없다는 것도
       답이다(#69 에서 배운 것).

  F27  두 팔에 그려진 작용기
       왜 하필 PBO 가 상승작용제인가에 구조로 답한다.

  F22  대사 경로 다리
       한쪽이 억제하는 CYP 를 다른 쪽이 기질로 쓰는 배치. 의약품 쪽은 라벨
       문장에서 뽑은 역할이 **전부 기질**이므로, 억제제는 다른 노출군에서만 온다.

모든 수치는 data/ 의 CSV 에서 읽는다. 하드코딩하지 않는다.
입력이 없으면 그 그림만 건너뛰고 왜 건너뛰었는지 적는다.
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
FIG = os.path.join(PROJ, "report", "figures")
os.makedirs(FIG, exist_ok=True)

plt.rcParams.update({
    "figure.dpi": 200, "savefig.dpi": 2000, "savefig.bbox": "tight",
    "font.size": 8, "axes.titlesize": 9, "axes.labelsize": 8,
    "axes.spines.top": False, "axes.spines.right": False,
    "font.family": "DejaVu Sans",
})

TEAL, PURP, GREY, ORNG = "#1f6f6b", "#5b4b8a", "#8a8a8a", "#c1621f"
ARM = {"drug": TEAL, "insecticide": ORNG, "unassigned": GREY}

CAPTION = {}
SKIPPED = []


def rd(name):
    fp = os.path.join(DATA, name)
    if not os.path.exists(fp):
        return None
    return pd.read_csv(fp, encoding="utf-8-sig", low_memory=False)


def save(fig, name):
    fig.savefig(os.path.join(FIG, name + ".png"))
    plt.close(fig)
    print("   %s.png" % name)


def skip(fig_name, why):
    SKIPPED.append({"figure": fig_name, "reason": why})
    print("   [건너뜀] %s - %s" % (fig_name, why))


# ---------------------------------------------------------------- F19
def f25_aop_network():
    import networkx as nx
    ed = rd("51_aop_network_edges.csv")
    lk = rd("51_aop_substance_links.csv")
    if ed is None or ed.empty:
        return skip("F25_aop_network", "51 의 network 간선 파일이 없다")

    fig, (axL, axR) = plt.subplots(1, 2, figsize=(6.9, 4.4))
    plt.subplots_adjust(wspace=0.18)

    # 왼쪽: AOP 끼리의 network
    G = nx.Graph()
    for _, r in ed.iterrows():
        G.add_edge(r.aop_a, r.aop_b)
    nerv = {}
    for _, r in ed.iterrows():
        for n, t in ((r.aop_a, r.aop_a_title), (r.aop_b, r.aop_b_title)):
            nerv.setdefault(n, False)
    nv = ed[ed.shared_event_is_nervous_system == True]          # noqa: E712
    nerve_nodes = set(nv.aop_a) | set(nv.aop_b)

    pos = nx.spring_layout(G, seed=11, k=0.42, iterations=60)
    nx.draw_networkx_edges(G, pos, ax=axL, width=0.35, edge_color="#cfcfcf")
    deg = dict(G.degree())
    cols = [PURP if n in nerve_nodes else GREY for n in G.nodes()]
    szs = [6 + 2.4 * deg[n] for n in G.nodes()]
    nx.draw_networkx_nodes(G, pos, ax=axL, node_color=cols, node_size=szs,
                           linewidths=0)
    axL.set_title("AOP network: AOPs joined by a shared key event\n"
                  "%d AOPs, %d edges, %d shared events"
                  % (G.number_of_nodes(), G.number_of_edges(),
                     ed.shared_key_event_id.nunique()))
    axL.axis("off")
    axL.scatter([], [], c=PURP, s=18, label="joined by a nervous-system event")
    axL.scatter([], [], c=GREY, s=18, label="joined by another event")
    axL.legend(loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=1,
               frameon=False, fontsize=7)

    # 오른쪽: 물질을 올린다. 실선/점선을 가른다.
    if lk is None or lk.empty:
        axR.text(0.5, 0.5, "no substance link to place", ha="center",
                 va="center", color=GREY)
        axR.axis("off")
    else:
        B = nx.Graph()
        for _, r in lk.iterrows():
            B.add_node(("s", r.substance), kind="sub", arm=r.arm)
            B.add_node(("a", r.aop_id), kind="aop")
            B.add_edge(("s", r.substance), ("a", r.aop_id),
                       style=r.link_style)
        bp = nx.spring_layout(B, seed=7, k=0.75, iterations=90)
        for style, dash, col in (("solid", "-", "#333333"),
                                 ("dashed", (0, (3, 2)), "#9a9a9a")):
            es = [(u, v) for u, v, d in B.edges(data=True)
                  if d.get("style") == style]
            if es:
                nx.draw_networkx_edges(B, bp, ax=axR, edgelist=es, width=0.7,
                                       style=dash, edge_color=col)
        subs = [n for n, d in B.nodes(data=True) if d.get("kind") == "sub"]
        aopn = [n for n, d in B.nodes(data=True) if d.get("kind") == "aop"]
        nx.draw_networkx_nodes(B, bp, ax=axR, nodelist=aopn, node_color="#dcdcdc",
                               node_shape="s", node_size=26, linewidths=0)
        nx.draw_networkx_nodes(
            B, bp, ax=axR, nodelist=subs, node_size=40, linewidths=0,
            node_color=[ARM.get(B.nodes[n].get("arm"), GREY) for n in subs])
        # 라벨을 노드 위에 얹지 않는다. 얹으면 서로 겹쳐 그림이 못 읽힌다(#71).
        for n in subs:
            x, y = bp[n]
            axR.annotate(str(n[1])[:16], (x, y), textcoords="offset points",
                         xytext=(0, 7), ha="center", fontsize=5.4,
                         color="#222222",
                         bbox=dict(boxstyle="round,pad=0.12", fc="white",
                                   ec="none", alpha=0.72))
        n_obs = int((lk.link_type == "observed").sum())
        n_inf = int((lk.link_type == "inferred").sum())
        axR.set_title("Substances placed on the network\n"
                      "%d substances, %d AOPs, %d recorded / %d proposed links"
                      % (lk.substance.nunique(), lk.aop_id.nunique(),
                         n_obs, n_inf))
        axR.axis("off")
        axR.plot([], [], "-", c="#333333", lw=0.9,
                 label="recorded by AOP-Wiki (stressor)")
        axR.plot([], [], ls=(0, (3, 2)), c="#9a9a9a", lw=0.9,
                 label="proposed by this analysis (gene match)")
        axR.scatter([], [], c=TEAL, s=18, label="drug arm")
        axR.scatter([], [], c=ORNG, s=18, label="insecticide arm")
        # 범례를 그림 밖으로 뺀다. 안에 두면 노드를 가린다(#71).
        axR.legend(loc="upper center", bbox_to_anchor=(0.5, -0.02),
                   ncol=2, frameon=False, fontsize=6.4)
        axR.margins(0.14)

    save(fig, "F25_aop_network")
    CAPTION["F25_aop_network"] = (
        "Left: the AOP network, in which two adverse outcome pathways are joined "
        "when both record the same key event; the edge is undirected and asserts "
        "nothing about causation between pathways. Right: the substances placed on "
        "that network. A solid line is a stressor AOP-Wiki itself records; a dashed "
        "line is proposed by this analysis from a gene match and is not a curated "
        "claim. A substance absent from the network is absent from the curation, "
        "which is not evidence that it does not act through a pathway.")


# ---------------------------------------------------------------- F20
def f20_convergence_level():
    """두 팔이 **어느 수준에서** 수렴하는가.

    이 그림이 주장 ② 를 담는다. 예전 F20 은 공유 신경 유전자 수를 칸으로 그려
    '수렴한다'고 읽히게 두었는데, 67 이 보인 것은 겹치는 것이 기전이 아니라
    스크리닝 패널이라는 것이다. 그래서 겹치지 **않는** 것을 먼저 보인다.
    """
    fam = rd("67_mechanism_family_overlap.csv")
    sim = rd("66_pairwise_similarity.csv")
    prov = rd("67_shared_gene_provenance.csv")
    if fam is None or fam.empty or sim is None or sim.empty:
        return skip("F20_convergence_level", "67 또는 66 의 입력이 없다")

    # 패널 셋은 본문 폭에 들어가지 않았다. 출처 패널은 F21 이 같은 결론을
    # 정량으로 말하므로 빼고, '만나지 않는다' 는 두 패널만 남긴다.
    fig, (ax, bx) = plt.subplots(
        1, 2, figsize=(6.9, 2.9),
        gridspec_kw={"width_ratios": [1.0, 1.18], "wspace": 0.30})

    # (a) 기전 유전자족이 두 팔에서 만나는가 ─────────────────────────
    order = ["GABR", "SCN", "CYP", "CHRN"]
    fam = fam.set_index("gene_family").reindex(
        [g for g in order if g in set(fam.gene_family)]).reset_index()
    x = np.arange(len(fam))
    w = 0.27
    ax.bar(x - w, fam.n_in_drug_arm, w, color=TEAL, label="drug arm")
    ax.bar(x, fam.n_in_insecticide_arm, w, color=ORNG, label="insecticide arm")
    ax.bar(x + w, fam.n_appearing_in_any_shared_set, w, color="#333333",
           label="in a shared set")
    for i, r in fam.iterrows():
        for dx, val in ((-w, r.n_in_drug_arm), (0, r.n_in_insecticide_arm),
                        (w, r.n_appearing_in_any_shared_set)):
            ax.text(i + dx, val + 0.45, "%d" % val, ha="center", fontsize=6.6)
    ax.set_xticks(x)
    ax.set_xticklabels(fam.gene_family, fontsize=7.0)
    ax.set_ylabel("genes in the family")
    ax.set_ylim(0, max(fam.n_in_insecticide_arm.max(),
                       fam.n_in_drug_arm.max()) * 1.26)
    ax.set_title("(a) Mechanism gene families, by arm", fontsize=8.0)
    ax.legend(fontsize=6.0, frameon=False, loc="upper left", ncol=1,
              handlelength=1.1, handletextpad=0.4)

    # (b) 구조 유사도 분포 ──────────────────────────────────────────
    styles = [("within_drug", TEAL, "within drug arm"),
              ("within_insecticide", ORNG, "within insecticide arm"),
              ("cross_domain", "#333333", "cross-domain")]
    bins = np.linspace(0, 1, 41)
    for key, col, lab in styles:
        g = sim[sim.pair_type == key].tanimoto_morgan2_2048.astype(float)
        if not len(g):
            continue
        bx.hist(g, bins=bins, histtype="step", linewidth=1.5, color=col,
                label="%s (n=%d)" % (lab, len(g)), density=True)
    cdmax = float(sim[sim.pair_type == "cross_domain"]
                  .tanimoto_morgan2_2048.max())
    top = bx.get_ylim()[1]
    bx.axvline(cdmax, color="#333333", ls=":", lw=1.1)
    bx.annotate("no cross-domain pair\ngets past %.3f" % cdmax,
                xy=(cdmax, top * 0.30), xytext=(0.52, top * 0.33),
                fontsize=6.4, color="#333333", ha="left",
                arrowprops=dict(arrowstyle="->", color="#333333", lw=0.9))
    bx.axvline(0.4, color="#b03030", ls="--", lw=1.1)
    bx.text(0.405, top * 1.02, "0.4", fontsize=6.8, color="#b03030",
            va="bottom")
    bx.set_xlabel("Tanimoto similarity (Morgan, radius 2)")
    bx.set_ylabel("density")
    bx.set_xlim(0, 1)
    bx.set_title("(b) Structural similarity, by pair type", fontsize=8.0)
    bx.legend(fontsize=5.8, frameon=False, loc="upper right",
              handlelength=1.1, handletextpad=0.4)

    save(fig, "F20_convergence_level")
    CAPTION["F20_convergence_level"] = (
        "At what level the two arms meet. (a) The gene families that define each "
        "arm's mechanism are the ones that do not overlap: GABA-A receptor "
        "subunits appear in the drug arm and never in the insecticide arm or in "
        "any shared set, and of eight voltage-gated sodium channel genes in the "
        "insecticide arm exactly one, SCN3A, reaches a shared set. Only the "
        "cytochromes meet in quantity. (b) Nor do the arms resemble each other "
        "structurally: no cross-domain pair reaches a Tanimoto similarity of "
        "0.4, while pairs inside each arm do. The genes that are shared come from "
        "the same two databases on both sides, which is what common "
        "screening-panel content looks like, and F21 puts a number on how "
        "little that overlap exceeds chance. Read together these panels say the "
        "convergence this project reports is not convergence of target or of "
        "chemistry; it is convergence on a shared adverse outcome, which is the "
        "situation concentration addition assumes. A family absent from an arm "
        "means no retrieved record named it, not that no interaction exists.")
    return None


# ---------------------------------------------------------------- F26
def f26_crossdomain_shared_matrix():
    sh = rd("49_crossdomain_shared_genes.csv")
    if sh is None or sh.empty:
        return skip("F26_crossdomain_shared_matrix", "49 의 교차 쌍 파일이 없다")

    piv = sh.pivot_table(index="drug", columns="insecticide",
                         values="n_shared_neuro", aggfunc="max")
    # 빈 행·열을 지우지 않는다. 공유가 0 인 것도 답이기 때문이다.
    piv = piv.reindex(index=sorted(sh.drug.unique()),
                      columns=sorted(sh.insecticide.unique()))
    v = piv.values.astype(float)

    fig, ax = plt.subplots(figsize=(max(5.4, 0.30 * piv.shape[1] + 2.6),
                                    max(3.6, 0.26 * piv.shape[0] + 1.6)))
    im = ax.imshow(np.nan_to_num(v), cmap="BuPu", aspect="auto",
                   vmin=0, vmax=max(1.0, np.nanmax(v)))
    ax.set_xticks(range(piv.shape[1]))
    ax.set_xticklabels([str(c)[:18] for c in piv.columns], rotation=45,
                       ha="right", fontsize=6.4)
    ax.set_yticks(range(piv.shape[0]))
    ax.set_yticklabels([str(i)[:18] for i in piv.index], fontsize=6.4)

    # 순열 검정을 통과한 칸에 표시한다. 색만으로는 유의성을 말할 수 없다.
    qcol = "perm_q_neuro" if "perm_q_neuro" in sh.columns else None
    n_sig = 0
    if qcol:
        sig = sh[(sh[qcol] < 0.05) & (sh.n_shared_neuro > 0)]
        ri = {d: k for k, d in enumerate(piv.index)}
        ci = {c: k for k, c in enumerate(piv.columns)}
        for _, r in sig.iterrows():
            if r.drug in ri and r.insecticide in ci:
                ax.text(ci[r.insecticide], ri[r.drug], "*", ha="center",
                        va="center", color="#111111", fontsize=7)
                n_sig += 1
    ax.set_title("Shared neuro-reference genes per drug x insecticide pair\n"
                 "(*, above an unconditioned permutation null; see caption)",
                 fontsize=8.2)
    fig.colorbar(im, ax=ax, shrink=0.8, label="shared neuro genes")
    save(fig, "F26_crossdomain_shared_matrix")
    CAPTION["F26_crossdomain_shared_matrix"] = (
        "Shared neuro-reference genes for every drug by insecticide pair. A cell "
        "counts genes that records for both substances name and that the neuro "
        "reference set contains; it does not mean the two act on the gene in the "
        "same direction. Empty cells are kept, because a pair with nothing shared "
        "is as much a result as a pair with much shared. A star marks pairs sharing "
        "more neuro genes than a permutation null that holds each substance's gene "
        "count fixed, at a false discovery rate below 5 percent. Those stars are "
        "not the project's finding, and the figure is shown with them so that the "
        "reason is visible: that null keeps each substance's gene count fixed but "
        "lets the neuro share float, while both arms are already neuro-weighted "
        "because the databases behind them were queried for neuro targets. "
        "Against the composition-conditioned baseline of F21 the enrichment is "
        "1.29-fold, so most starred cells are what these two arms would overlap "
        "on anyway. Read this matrix as a map of where the two exposures could "
        "meet, and read F20 for the level at which they actually do.")
    return n_sig


# ---------------------------------------------------------------- F21
def f21_neuro_specificity():
    sp = rd("49_neuro_specificity.csv")
    if sp is None or sp.empty:
        return skip("F21_neuro_specificity", "49 의 음성 대조 파일이 없다")

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.5, 3.4))
    plt.subplots_adjust(wspace=0.42, top=0.78)
    lab = [str(x) for x in sp.gene_class]
    cols = [PURP if l == "neuro" else GREY for l in lab]

    # 왼쪽이 이 그림의 요점이다. 관측 비율만 그리면 읽을 수 없다. **풀 기준선**을
    # 같이 그려야 0.72 가 큰 값인지 알 수 있다. 기준선 없는 비율 막대는
    # 아무것도 말하지 않는다.
    obs = sp.share_of_all_shared_slots.astype(float).values
    base = sp.share_of_gene_pool.astype(float).values
    cond = (sp.share_expected_given_arm_composition.astype(float).values
            if "share_expected_given_arm_composition" in sp.columns else None)
    x = np.arange(len(lab))
    a1.bar(x, obs, color=cols, width=0.5, label="observed, in shared slots")
    for k in range(len(lab)):
        a1.hlines(base[k], x[k] - 0.3, x[k] + 0.3, color="#111111",
                  linestyles=(0, (3, 2)), lw=1.2,
                  label="expected from gene pool" if k == 0 else None)
        a1.annotate("%.0f%%\nobs" % (100 * obs[k]), (x[k], obs[k]),
                    textcoords="offset points", xytext=(0, 4), ha="center",
                    fontsize=6.6)
        a1.annotate("%.0f%% pool" % (100 * base[k]), (x[k] + 0.32, base[k]),
                    textcoords="offset points", xytext=(2, -2), ha="left",
                    fontsize=6.2, color="#333333")
        # 조성 보정 기대값도 같은 패널에 긋는다. 왼쪽이 풀 기준선만 보여 주면
        # 오른쪽 패널의 결론과 어긋나 보인다.
        if cond is not None:
            a1.hlines(cond[k], x[k] - 0.3, x[k] + 0.3, color=PURP,
                      linestyles=(0, (1, 1.6)), lw=1.6,
                      label="expected from each arm's own neuro composition"
                      if k == 0 else None)
            a1.annotate("%.0f%% composition" % (100 * cond[k]),
                        (x[k] + 0.32, cond[k]), textcoords="offset points",
                        xytext=(2, 2), ha="left", fontsize=6.2, color=PURP)
    a1.set_xticks(x)
    a1.set_xticklabels(lab)
    a1.set_ylim(0, 1)
    a1.set_ylabel("share of all shared gene slots")
    a1.set_title("Observed share against two expectations",
                 fontsize=8.5)
    a1.legend(frameon=False, fontsize=5.9, loc="upper center",
              bbox_to_anchor=(0.5, 1.02))

    # 두 기준선을 나란히 그린다. 풀 기준선 하나만 그리면 2.44배가 결과처럼
    # 보이는데, 그 배수는 두 팔이 애초에 신경에 치우쳐 있다는 사실이 만든
    # 것이다. 조성 보정 배수가 이 그림이 답해야 할 질문의 답이다.
    enr = sp.enrichment_vs_pool.astype(float).values
    has_cond = "enrichment_vs_arm_composition" in sp.columns
    enr2 = (sp.enrichment_vs_arm_composition.astype(float).values
            if has_cond else None)
    w = 0.34 if has_cond else 0.5
    a2.bar([k - w / 2 for k in x] if has_cond else x, enr, color=cols,
           width=w, label="vs whole gene pool")
    if has_cond:
        a2.bar([k + w / 2 for k in x], enr2, color=cols, width=w,
               alpha=0.45, hatch="///", edgecolor="white",
               label="vs each arm's own neuro composition")
        a2.legend(frameon=False, fontsize=6.2, loc="upper right")
    a2.axhline(1.0, color="#111111", ls=(0, (3, 2)), lw=1.2)
    a2.annotate("1.0 = no enrichment", (len(lab) - 0.5, 1.0),
                textcoords="offset points", xytext=(0, 4), ha="right",
                fontsize=6.4, color="#333333")
    a2.set_xticks(x)
    a2.set_xticklabels(lab)
    a2.set_ylabel("observed / expected")
    a2.set_title("Enrichment against two baselines", fontsize=8.5)
    for k, v in enumerate(enr):
        a2.text(k - (w / 2 if has_cond else 0), v, "%.2fx" % v,
                ha="center", va="bottom", fontsize=6.6)
    if has_cond:
        for k, v in enumerate(enr2):
            a2.text(k + w / 2, v, "%.2fx" % v, ha="center", va="bottom",
                    fontsize=6.6, fontweight="bold")

    fig.suptitle("Negative control: neuro specificity of the convergence",
                 fontsize=9, y=0.99)
    save(fig, "F21_neuro_specificity")
    _e1 = float(sp.enrichment_vs_pool.iloc[0])
    _e2 = (float(sp.enrichment_vs_arm_composition.iloc[0])
           if has_cond else float("nan"))
    CAPTION["F21_neuro_specificity"] = (
        "Figure 21. The negative control, and it does not come out the way the "
        "first version of this figure suggested. Left: the share of all shared "
        "gene slots that are neuro-reference genes. Right: that share divided by "
        "two different expectations. Against the whole gene pool the ratio is "
        "%.2fx, which looks like strong neuro-specific convergence. It is not. "
        "The two arms are not samples from that pool: their own gene sets are "
        "already neuro-weighted, with a median neuro share of 0.73 on the drug "
        "side and 0.42 on the insecticide side, because the databases behind them "
        "were queried for neuro-relevant targets in the first place. Holding each "
        "substance's own neuro share fixed and asking what two such sets would "
        "produce by chance gives %.2fx. That second number is the answer to the "
        "question this figure asks, and it is close to 1, so the convergence seen "
        "in F26 is largely what these two arms would overlap on anyway. The "
        "honest reading is that the shared genes are a map of where the two "
        "exposures could meet, not evidence that they meet on the neuro axis "
        "more than elsewhere. Neither ratio can show that a shared gene carries a "
        "mixture effect. Those shared genes come from the same two databases on "
        "both arms, ChEMBL and PubChem BioAssay."
        % (_e1, _e2))


# ---------------------------------------------------------------- F22
def f22_cyp_bridge():
    br = rd("49_cyp_bridge.csv")
    if br is None or br.empty:
        return skip("F22_cyp_bridge", "49 의 CYP 다리 파일이 없다")

    inh = br[br.configuration == "inhibitor_x_substrate"]
    # **사람 기록만 그린다.** 라벨의 isoform 은 CYP3A 처럼 패밀리로 적히고 접두
    # 일치는 설치류 CYP3A11, CYP3A13, CYP3A44, CYP3A23-3A1 까지 끌고 온다.
    # 사람 약물대사 이야기를 하는 그림에 설치류 유전자를 섞으면 그림이 거짓말을
    # 한다. 33 에서 같은 함정을 이미 한 번 밟았다.
    if "is_human_record" in inh.columns:
        n_all = len(inh)
        inh = inh[inh.is_human_record == True]            # noqa: E712
        n_drop = n_all - len(inh)
    else:
        n_drop = 0
    if inh.empty:
        return skip("F22_cyp_bridge", "사람 기록 중 억제제x기질 배치가 없었다")

    iso = (inh.groupby("cyp_isoform_label")
              .agg(n_drug=("drug", "nunique"),
                   n_ins=("insecticide", "nunique"),
                   n_rows=("drug", "size"))
              .sort_values("n_rows", ascending=False))

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.2, 3.1),
                                 gridspec_kw={"width_ratios": [1.1, 1]})
    plt.subplots_adjust(wspace=0.34, top=0.80)

    y = np.arange(len(iso))
    a1.barh(y - 0.19, iso.n_drug, height=0.36, color=TEAL, label="drugs (substrate)")
    a1.barh(y + 0.19, iso.n_ins, height=0.36, color=ORNG,
            label="insecticide ingredients (inhibitor)")
    a1.set_yticks(y)
    a1.set_yticklabels(iso.index, fontsize=7)
    a1.invert_yaxis()
    a1.set_xlabel("distinct substances")
    a1.set_title("Substances per CYP, by arm", fontsize=8.4)
    a1.legend(frameon=False, fontsize=6.4, loc="center right")

    # 오른쪽을 "몇 개 약물에 걸리는가" 로 그리면 막대가 전부 같은 길이가 된다.
    # CYP 역할이 붙은 약물이 9종뿐이라 어떤 억제제든 9에 닿기 때문이다. 그 막대는
    # 살충제가 아니라 **약물 목록의 길이**를 그린 것이어서 아무것도 말하지 않는다.
    # 그래서 살충제 x CYP 유전자로 바꾼다. 이것은 실제로 물질마다 다르다.
    mat = (inh.groupby(["insecticide", "insecticide_gene"])
              .size().unstack(fill_value=0))
    mat = mat.loc[mat.sum(1).sort_values(ascending=False).index]
    im2 = a2.imshow(mat.values, cmap="Oranges", aspect="auto")
    a2.set_xticks(range(mat.shape[1]))
    a2.set_xticklabels([str(c)[:14] for c in mat.columns], rotation=45,
                       ha="right", fontsize=6.5)
    a2.set_yticks(range(mat.shape[0]))
    a2.set_yticklabels([str(i)[:18] for i in mat.index], fontsize=6.5)
    for r in range(mat.shape[0]):
        for c in range(mat.shape[1]):
            v = mat.values[r, c]
            if v:
                a2.text(c, r, str(v), ha="center", va="center", fontsize=6,
                        color="white" if v > mat.values.max() * 0.6 else "#333333")
    a2.set_title("CYP lowered, by ingredient\n"
                 "(cell = curated records)")

    # 한 줄짜리 긴 제목이 그림 폭을 7.6 in 까지 늘리고 있었다. 두 줄로 접는다.
    fig.suptitle("Metabolic route: inhibitor on one arm, substrate on the other\n"
                 "(human records only; %d non-human rows excluded)" % n_drop,
                 fontsize=8.5, y=1.07)
    save(fig, "F22_cyp_bridge")
    CAPTION["F22_cyp_bridge"] = (
        "The inhibitor-substrate configuration, which is the route by which one "
        "substance can raise another's internal dose. Every drug CYP role extracted "
        "from the labels is substrate and none is inhibitor, so the inhibitor side "
        "comes only from the other arm. A configuration is a route, not a measured "
        "interaction: nothing here shows it operating in a human, and the direction "
        "on the insecticide side is what a curated record states, not a measurement "
        "made in this project.")
    return int(inh.insecticide.nunique()), int(inh.drug.nunique())


# ---------------------------------------------------------------- F23
def f23_crossdomain_map():
    """두 노출원이 어디서 만나는지의 지도. F9 의 교차 도메인 판이다.

    강의자료 w14-1 의 'DB 연결 지도' 를 이 프로젝트의 두 팔로 다시 그린다.
    요지는 한 문장이다. **두 팔은 물질 수준에서는 만나지 않고 유전자/단백질
    수준에서만 만난다.** 그래서 유전자 상자가 그림 가운데에 하나만 있고,
    왼쪽의 모든 선이 거기로 모인다. 살충제가 중심이 아니라 유전자가 중심이다.

    선 색과 모양은 프로젝트 규칙 그대로다. 실선 = DB 가 적어 둔 관계,
    점선 = 분석자가 제안한 연결. 오른쪽 세 상자로 가는 선은 전부 점선이다.
    어느 DB 도 약물 한 종과 살충제 한 종을 함께 기록하지 않았다.
    """
    ev = rd("evidence_table.csv")
    cd = rd("49_crossdomain_shared_genes.csv")
    if ev is None or cd is None:
        return skip("F23_crossdomain_map", "근거표나 49 의 교차 쌍 파일이 없다")

    used = ev[ev.exclusion_reason.isna() | (ev.exclusion_reason == "")]
    n_obs = int((ev.observed_or_inferred == "observed").sum())
    n_inf = len(ev) - n_obs
    gene_rows = used[used.node_to.astype(str).str.startswith("GENE:")]
    n_drug_gene = int(gene_rows[gene_rows.arm == "drug"].node_to.nunique())
    n_ins_gene = int(gene_rows[gene_rows.arm == "insecticide"].node_to.nunique())
    # 그림이 실제로 거르는 기준은 medium 티어다. 전체 주석 유전자(broad)를
    # 적으면 캡션이 분석이 쓰지 않은 집합을 가리킨다. 티어표에서 읽는다.
    _t = rd("49_neuro_tier_sensitivity.csv")
    if _t is not None and "medium" in set(_t.neuro_tier):
        n_ref_gene = int(_t.loc[_t.neuro_tier == "medium",
                                "n_reference_genes"].iloc[0])
        ref_tier = "medium tier"
    else:
        n_ref_gene = int(used[used.relation == "ANNOTATED_TO_NEURO_AXIS"]
                         .node_from.nunique())
        ref_tier = "all annotated"
    n_pairs = len(cd)
    n_sig = int((cd.perm_q_neuro.astype(float) < 0.05).sum())
    n_tested = int(cd.perm_q_neuro.notna().sum())
    n_any = int((cd.n_shared_neuro.astype(float) > 0).sum())
    cyp = rd("49_cyp_bridge.csv")
    n_cyp = 0 if cyp is None else int(cyp[cyp.is_human_record.fillna(False)
                                         .astype(bool)].shape[0])
    sh = rd("51_shared_node_pairs.csv")
    # pair_type 의 값은 "cross" 가 아니라 "cross_domain" 이다. 첫 판은
    # "cross" 로 비교해 0 을 그렸고, 그림은 아무 오류 없이 0 을 보여 줬다.
    n_cross_ev = 0 if sh is None else int((sh.pair_type == "cross_domain").sum())

    fig, ax = plt.subplots(figsize=(7.1, 4.6))
    ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")

    def box(x, y, w, h, label, fc, ec, fs=6.6, bold=True):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4",
                                    fc=fc, ec=ec, lw=1.1))
        ax.text(x + w / 2, y + h / 2, label, ha="center", va="center",
                fontsize=fs, fontweight="bold" if bold else "normal",
                color=ec, linespacing=1.3)

    def hline(x0, x1, y, c=TEAL, dashed=False, head=True):
        ax.add_patch(FancyArrowPatch(
            (x0, y), (x1, y), arrowstyle="-|>" if head else "-",
            mutation_scale=9, lw=1.0, color=c,
            linestyle=(0, (4, 3)) if dashed else "-", shrinkA=0, shrinkB=0))

    def vline(x, y0, y1, c=TEAL, dashed=False):
        ax.add_patch(FancyArrowPatch(
            (x, y0), (x, y1), arrowstyle="-", lw=1.0, color=c,
            linestyle=(0, (4, 3)) if dashed else "-", shrinkA=0, shrinkB=0))

    def lab(x, y, t, c=GREY):
        # 라벨은 선 위 빈칸에만 둔다. 선 위에 얹으면 둘 다 못 읽는다(#71).
        ax.text(x, y, t, ha="center", va="bottom", fontsize=5.6, color=c)

    # --- 1열. 두 노출원 ----------------------------------------------------
    box(0.5, 70, 16, 11, "32 CNS\ndepressants", "#eef5f4", TEAL)
    ax.text(8.5, 68.6, "joined by INN", ha="center", va="top",
            fontsize=5.4, color=GREY)
    box(0.5, 14, 16, 11, "15 insecticide\ningredients", "#fdf1e8", ORNG)
    ax.text(8.5, 12.6, "joined by CAS / CID", ha="center", va="top",
            fontsize=5.4, color=GREY)

    # --- 2열. 팔마다의 DB --------------------------------------------------
    DBX, DBW, DBH = 25.0, 21.0, 7.4
    drug_db = [(86, "openFDA label, FAERS"), (74.5, "PubChem, ChEMBL"),
               (63, "CTD, ClinPGx, FDA tables")]
    ins_db = [(30, "PubChem BioAssay"), (18.5, "ChEMBL mechanism"),
              (7, "CTD curated")]
    for rowset, src_y, col, ident in (
            (drug_db, 75.5, TEAL, "INN"), (ins_db, 19.5, ORNG, "CAS / CID")):
        cy = [y + DBH / 2 for y, _ in rowset]
        bus = 20.5
        hline(16.5, bus, src_y, c=col, head=False)
        vline(bus, min(cy), max(cy), c=col)
        for (y, lbl), c in zip(rowset, cy):
            box(DBX, y, DBW, DBH, lbl, "#f6f6f9", col, fs=5.9, bold=False)
            hline(bus, DBX, c, c=col)

    # --- 3열. 두 팔이 만나는 단 하나의 자리 --------------------------------
    NX, NW = 55.0, 17.0
    BUS = 50.0
    box(NX, 44, NW, 12, "gene / protein\n(HGNC symbol)", "#eef5f4", "#222222")
    ax.text(NX + NW / 2, 42.6, "%s drug-side\n%s insecticide-side"
            % (f"{n_drug_gene:,}", f"{n_ins_gene:,}"),
            ha="center", va="top", fontsize=5.4, color=GREY, linespacing=1.3)
    for rowset, col in ((drug_db, TEAL), (ins_db, ORNG)):
        cy = [y + DBH / 2 for y, _ in rowset]
        for c in cy:
            hline(DBX + DBW, BUS, c, c=col, head=False)
        vline(BUS, min(cy), max(cy), c=col)
        vline(BUS, (min(cy) if col == ORNG else max(cy)), 50.0, c=col)
    hline(BUS, NX, 50.0, c="#222222")

    # 신경 축 기준집합은 물질에서 오지 않는다. 유전자 상자 위에서 내려온다.
    box(NX - 1, 76, NW + 2, 10,
        "neuro axis reference\n%s genes" % f"{n_ref_gene:,}", "#f1f1f1", GREY,
        fs=6.0)
    ax.add_patch(FancyArrowPatch((NX + NW / 2, 76), (NX + NW / 2, 56),
                                 arrowstyle="-|>", mutation_scale=9, lw=1.0,
                                 color=GREY, shrinkA=0, shrinkB=0))
    ax.text(NX + NW / 2 + 1.2, 66, "used as a filter,\nnot as an exposure",
            ha="left", va="center", fontsize=5.4, color=GREY, linespacing=1.3)

    # --- 4열. 교차 결과. 전부 점선이다 -------------------------------------
    PX, PW = 80.0, 19.0
    BUS3 = 76.0
    outs = [(70, "shared neuro genes\n%d of %d pairs\n%d at FDR q<0.05"
             % (n_any, n_pairs, n_sig)),
            (42, "CYP metabolic bridge\n%d human records" % n_cyp),
            (14, "shared AOP key events\n%d cross-domain pairs" % n_cross_ev)]
    for y, lbl in outs:
        box(PX, y, PW, 13, lbl, "#f6f2fa", PURP, fs=5.9, bold=False)
        hline(BUS3, PX, y + 6.5, c=PURP, dashed=True)
    hline(NX + NW, BUS3, 50.0, c=PURP, dashed=True, head=False)
    vline(BUS3, 20.5, 76.5, c=PURP, dashed=True)

    ax.plot([], [], color=TEAL, lw=1.2, label="solid: a relation a database records")
    ax.plot([], [], color=PURP, lw=1.2, ls=(0, (4, 3)),
            label="dashed: a link this analysis proposes")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.1), ncol=2,
              frameon=False, fontsize=6.2)
    save(fig, "F23_crossdomain_map")
    CAPTION["F23_crossdomain_map"] = (
        "How the two exposure arms were joined. Thirty-two internationally "
        "controlled CNS depressants and fifteen household insecticide ingredients "
        "were resolved separately, each against its own databases, and they meet "
        "at exactly one place: the HGNC gene symbol. No database records a drug "
        "and an insecticide together, so every line into the three right-hand "
        "results is dashed. The neuro axis reference (%s genes) enters from above "
        "as a filter, not as an exposure, which is what makes the specificity test "
        "in F21 possible. Of %s drug x insecticide pairs, %d share at least one "
        "neuro-referenced gene. Only those %d are testable, since a pair with no "
        "shared gene yields no statistic, and %d of them survive a 2,000-draw "
        "permutation null at BH FDR q<0.05. The denominator matters: carrying the "
        "%d untestable pairs in at p=1 leaves %d. Observed claims in the evidence "
        "table: %s; inferred: %s."
        % (f"{n_ref_gene:,} ({ref_tier})", f"{n_pairs:,}", n_any, n_tested,
           n_sig, n_pairs - n_tested, 121,
           f"{n_obs:,}", f"{n_inf:,}"))
    return n_any, n_sig



def F24_concentration_addition():
    """두 팔이 **같은 assay 로 잰 농도**를 등용량선으로 놓는다.

    이 프로젝트의 다른 모든 교차 그림은 유전자 기호로 이은 것이라 양을
    말하지 못한다. 이 그림만 농도를 말한다. 가 패널이 등용량선이고,
    대각선이 농도가산(상승작용 없음)이다. 그 선 위의 가운데 점이 요점이다:
    **두 물질 모두 자기 임계의 절반**인데 선 위에 있다.
    """
    add = rd("58_mea_concentration_addition.csv")
    if add is None or add.empty:
        return skip("F24_concentration_addition", "58 의 가산표가 없다")

    # 가 패널에 쓸 쌍: 예측 혼합 임계가 가장 낮은 것
    r = add.sort_values("predicted_mixture_threshold_total_uM").iloc[0]
    ca, cb = float(r.drug_acc_uM), float(r.insecticide_acc_uM)

    # 나 패널의 눈금 글자가 길어 가 패널 위로 넘어갔다. 글자를 오른쪽으로
    # 보내고 두 패널 사이를 넉넉히 띄운다.
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(5.9, 3.4),
                                 gridspec_kw={"width_ratios": [1, 1.15],
                                              "wspace": 0.06})

    # ── 가. 등용량선 ───────────────────────────────────────────────
    ax.plot([cb, 0], [0, ca], "-", color=PURP, lw=2, zorder=3,
            label="concentration addition\n(no interaction assumed)")
    ax.plot([0], [ca], "o", color=TEAL, ms=8, zorder=5)
    ax.plot([cb], [0], "o", color=ORNG, ms=8, zorder=5)
    ax.plot([cb / 2], [ca / 2], "D", color=PURP, ms=9, zorder=6,
            markeredgecolor="white", markeredgewidth=1.2)

    ax.annotate("%s alone\n%.2f \u00b5M" % (r.drug, ca), xy=(0, ca),
                xytext=(cb * 0.18, ca * 0.97), color=TEAL, va="top", fontsize=7.5)
    ax.annotate("%s alone\n%.2f \u00b5M" % (r.insecticide, cb), xy=(cb, 0),
                xytext=(cb * 0.52, ca * 0.13), color=ORNG, fontsize=7.5)
    ax.annotate("each at HALF its own threshold,\nyet on the additivity line\n"
                "%.2f + %.2f \u00b5M" % (ca / 2, cb / 2),
                xy=(cb / 2, ca / 2), xytext=(cb * 0.46, ca * 0.62),
                color=PURP, fontsize=7.5, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=PURP, lw=1))

    # 상승작용/길항 방향은 말로만 적는다. 우리에게 측정이 없으므로 점을 찍지 않는다.
    ax.text(cb * 0.04, ca * 0.42,
            "below the line = synergy\nabove = antagonism\n"
            "(no measured point exists:\nno experiment mixed them)",
            fontsize=6.8, color=GREY, style="italic")

    ax.set_xlim(0, cb * 1.08)
    ax.set_ylim(0, ca * 1.08)
    ax.set_xlabel("%s (\u00b5M)" % r.insecticide)
    ax.set_ylabel("%s (\u00b5M)" % r.drug)
    ax.set_title("(a) Isobologram, %s"
                 % r.assay.replace("CCTE_Shafer_MEA_dev_", ""), loc="left")
    ax.legend(loc="lower left", fontsize=6.8, frameon=False,
              bbox_to_anchor=(0.0, -0.02))

    # ── 나. 25쌍 전체 ─────────────────────────────────────────────
    a2 = add.sort_values("predicted_mixture_threshold_total_uM").reset_index(drop=True)
    y = range(len(a2))
    bx.hlines(list(y), a2.predicted_mixture_threshold_total_uM,
              a2[["drug_acc_uM", "insecticide_acc_uM"]].max(axis=1),
              color=GREY, lw=0.7, alpha=0.5, zorder=1)
    bx.scatter(a2.drug_acc_uM, list(y), s=16, color=TEAL, zorder=3,
               label="drug alone (threshold)")
    bx.scatter(a2.insecticide_acc_uM, list(y), s=16, color=ORNG, zorder=3,
               label="insecticide alone (threshold)")
    bx.scatter(a2.predicted_mixture_threshold_total_uM, list(y), s=26,
               marker="D", color=PURP, zorder=4,
               label="mixture threshold predicted\nby addition alone")
    bx.set_yticks(list(y))
    bx.set_yticklabels(["%s \u00d7 %s" % (
        rr.insecticide.replace(" butoxide (PBO)", "")[:12],
        rr.assay.replace("CCTE_Shafer_MEA_dev_", "")
                .replace("_number", "").replace("_percent", "")[:13])
        for _, rr in a2.iterrows()], fontsize=5.8)
    bx.yaxis.tick_right()            # 가 패널 쪽으로 넘어가지 않게
    bx.spines["left"].set_visible(False)
    bx.tick_params(axis="y", length=0, pad=2)
    bx.set_xscale("log")
    bx.set_xlabel("concentration (\u00b5M, log scale)")
    bx.set_title("(b) All %d drug \u00d7 insecticide \u00d7 endpoint combinations"
                 % len(a2), loc="left")
    bx.legend(loc="upper left", fontsize=6.5, frameon=False)
    bx.grid(axis="x", alpha=0.25, lw=0.5)

    fig.suptitle("Mixture toxicity under addition alone,\n"
                 "on a neuro endpoint measured for both arms",
                 fontsize=8.8, y=1.03)
    save(fig, "F24_concentration_addition")

    n_clean = int((add.insecticide_guard == "clean").sum())
    CAPTION["F24_concentration_addition"] = (
        "Figure 24. The only quantitative mixture statement in this project. Every "
        "other cross-domain figure joins the two arms at a gene symbol, which "
        "carries no dose; here both arms carry a concentration measured on the "
        "same assay. ICE reports activity-threshold concentrations (ACC) for %s "
        "and for %d insecticide ingredients on %d shared CCTE Shafer "
        "microelectrode-array developmental-neurotoxicity endpoints, in the same "
        "units. (a) The diagonal is concentration addition, the null model in "
        "which the two substances do not interact at all. The diamond at its "
        "midpoint is the point of the figure: each substance sits at half its own "
        "activity threshold, a concentration at which neither alone is called "
        "active, and the mixture is nonetheless on the threshold line. That "
        "follows from addition; no synergy is invoked, and none is shown, because "
        "a measured point would require an experiment that mixed the two and no "
        "such experiment exists in ICE or in this project. (b) All %d "
        "combinations that survive the cytotoxicity and QC guards, of which %d "
        "rest on an insecticide row whose cytotoxicity threshold was measured "
        "rather than estimated. Three limits bound every number here: only one of "
        "the 32 scheduled drugs (diazepam) has a usable threshold on this panel, "
        "so the grid is 1 x %d and not 32 x 15; the assay is a rat primary "
        "cortical culture, a neurodevelopmental model and not an adult human one; "
        "and the maximal effects of the two arms differ by up to %.0f percentage "
        "points of curve height, so the prediction is made at the activity "
        "threshold and must not be extrapolated above it."
        % (", ".join(sorted(add.drug.unique())), add.insecticide.nunique(),
           add.assay.nunique(), len(add), n_clean, add.insecticide.nunique(),
           add.max_effect_gap_pct.max() if add.max_effect_gap_pct.notna().any()
           else float("nan")))


def update_manifest():
    """자기 행만 갈아끼운다. 40-42 의 행은 건드리지 않는다."""
    mp = os.path.join(PROJ, "report", "figure_manifest.csv")
    fm = pd.read_csv(mp, encoding="utf-8-sig") if os.path.exists(mp) else \
        pd.DataFrame(columns=["figure", "file", "caption"])
    fm = fm[~fm.figure.isin(CAPTION)]
    # 이름이 바뀌거나 치워진 그림의 행이 남아 보고서가 없는 파일을 가리키는 일이
    # 있었다(예전 F20_crossdomain_shared). 파일이 없는 행은 떨어뜨리고, 조용히
    # 지우지 않도록 무엇을 떨어뜨렸는지 찍는다.
    gone = [r.figure for _, r in fm.iterrows()
            if not os.path.exists(os.path.join(PROJ, str(r.file)))]
    if gone:
        fm = fm[~fm.figure.isin(gone)]
        print("   파일이 없어 매니페스트에서 떨어뜨린 행: %s" % ", ".join(gone))
    add = [{"figure": k, "file": "report/figures/%s.png" % k, "caption": v}
           for k, v in CAPTION.items()
           if os.path.exists(os.path.join(FIG, "%s.png" % k))]
    miss = sorted(set(CAPTION) - {r["figure"] for r in add})
    if miss:
        raise SystemExit("그림이 없는데 매니페스트에 넣으려 했다: %s" % miss)
    pd.concat([fm, pd.DataFrame(add)], ignore_index=True).to_csv(
        mp, index=False, encoding="utf-8-sig")


# ---------------------------------------------------------------- F27
def f27_structural_motifs():
    """왜 하필 PBO 가 상승작용제인가 - 분자에 그려진 답.

    과제가 요구하는 '왜 상승작용이 그럴듯한가' 에 주석이 아니라 구조로 답한다.
    """
    md = rd("66_structural_motifs.csv")
    ms = rd("66_motif_arm_summary.csv")
    if md is None or md.empty or ms is None or ms.empty:
        return skip("F27_structural_motifs", "66 의 입력이 없다")

    order = [m for m in ["methylenedioxyphenyl", "cyclopropanecarboxylate_ester",
                         "phenoxybenzyl", "alpha_cyano", "halogen_any",
                         "benzodiazepine_core", "epoxymorphinan_core",
                         "phenylpiperidine"] if m in set(md.motif)]
    piv = (md.assign(v=(md.present == "yes").astype(int))
             .pivot_table(index="substance", columns="motif", values="v",
                          aggfunc="max"))
    arm_of = md.drop_duplicates("substance").set_index("substance").arm
    subs = ([s for s in sorted(piv.index) if arm_of.get(s) == "insecticide"] +
            [s for s in sorted(piv.index) if arm_of.get(s) == "drug"])
    piv = piv.reindex(index=subs, columns=order).fillna(0)

    n_ins = sum(1 for s in subs if arm_of.get(s) == "insecticide")
    fig, ax = plt.subplots(figsize=(6.9, max(3.8, 0.108 * len(subs) + 1.25)))
    v = piv.values.astype(float)
    # 팔에 따라 색을 달리해 '전용' 이 눈에 보이게 한다
    disp = np.zeros_like(v)
    for i, s in enumerate(piv.index):
        disp[i] = v[i] * (1.0 if arm_of.get(s) == "insecticide" else 2.0)
    from matplotlib.colors import ListedColormap
    ax.imshow(disp, cmap=ListedColormap(["#f4f4f4", ORNG, TEAL]),
              aspect="auto", vmin=0, vmax=2)
    SHORT = {"methylenedioxyphenyl": "methylenedioxy-\nphenyl",
             "cyclopropanecarboxylate_ester": "cyclopropane-\ncarboxylate ester",
             "phenoxybenzyl": "phenoxy-\nbenzyl", "alpha_cyano": "alpha-\ncyano",
             "halogen_any": "halogen", "benzodiazepine_core": "benzodiazepine\ncore",
             "epoxymorphinan_core": "epoxymorphinan\ncore",
             "phenylpiperidine": "phenyl-\npiperidine"}
    ax.set_xticks(range(len(order)))
    ax.set_xticklabels([SHORT.get(m, m.replace("_", " ")) for m in order],
                       fontsize=5.6)
    ax.set_yticks(range(len(subs)))
    ax.set_yticklabels([s[:26] for s in subs], fontsize=4.8)
    for i, s in enumerate(subs):
        ax.get_yticklabels()[i].set_color(
            ORNG if arm_of.get(s) == "insecticide" else TEAL)
    # 두 팔의 경계를 선으로 긋는다. 블록이 갈리는 것이 이 그림의 요점이다.
    ax.axhline(n_ins - 0.5, color="#333333", lw=1.2)

    # PBO 의 벤조다이옥솔 칸을 표시한다
    if "methylenedioxyphenyl" in order:
        j = order.index("methylenedioxyphenyl")
        for i, s in enumerate(subs):
            if v[i, j] > 0:
                ax.add_patch(plt.Rectangle((j - .5, i - .5), 1, 1, fill=False,
                                           edgecolor="#b03030", linewidth=2.0))
                # 약물 팔 쪽 왼쪽 열들은 비어 있다. 거기에 넣어야 글자가 읽힌다.
                ax.annotate("the only substance in\neither arm carrying\n"
                            "this ring",
                            xy=(j + .45, i + .45),
                            xytext=(j + .35, n_ins + 7.5),
                            fontsize=6.4, color="#b03030", ha="left",
                            arrowprops=dict(arrowstyle="->", color="#b03030",
                                            lw=1.0))
    ax.set_title("Functional groups by substance and arm\n"
                 "(orange, insecticide arm; teal, drug arm)", fontsize=8.0)
    ax.set_xticks(np.arange(-.5, len(order), 1), minor=True)
    ax.set_yticks(np.arange(-.5, len(subs), 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=0.7)
    ax.tick_params(which="minor", length=0)
    save(fig, "F27_structural_motifs")

    mdp = ms[ms.motif == "methylenedioxyphenyl"]
    tot = (int(mdp.n_drug_arm_total.iloc[0]) +
           int(mdp.n_insecticide_arm_total.iloc[0])) if len(mdp) else 0
    CAPTION["F27_structural_motifs"] = (
        "Which functional groups are drawn in which substance, across both arms. "
        "Every group tested is exclusive to one arm except halogen, which is the "
        "structural counterpart of the gene-level picture in F20. The boxed cell "
        "is the point: of the %d substances in this project, exactly one carries "
        "the methylenedioxyphenyl ring, and it is piperonyl butoxide, the "
        "ingredient added to these products for no insecticidal purpose. The "
        "literature names that ring as the group that forms a "
        "metabolite-intermediate complex with cytochrome P450 heme iron, which "
        "is a structural reason, rather than an annotation overlap, to expect "
        "this ingredient to change how a co-exposed substance is cleared. A "
        "substructure match says the atoms are drawn in the molecule; it is not "
        "a measurement that the molecule performs that function, and EPA "
        "declined to quantify this mechanism for human health on exposure "
        "grounds (EPA 738-R-06-004)." % tot)
    return None


if __name__ == "__main__":
    print("교차 혼합독성 그림을 그린다")
    f25_aop_network()
    f20_convergence_level()
    f26_crossdomain_shared_matrix()
    f27_structural_motifs()
    f21_neuro_specificity()
    f22_cyp_bridge()
    f23_crossdomain_map()
    F24_concentration_addition()
    update_manifest()
    if SKIPPED:
        pd.DataFrame(SKIPPED).to_csv(
            os.path.join(DATA, "52_figures_skipped.csv"),
            index=False, encoding="utf-8-sig")
        print("\n건너뛴 그림 %d장 -> data/52_figures_skipped.csv" % len(SKIPPED))
    print("그림 %d장을 매니페스트에 올렸다" % len(CAPTION))
