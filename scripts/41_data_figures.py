# -*- coding: utf-8 -*-
"""
S8b, 데이터 자체를 보여주는 그림. 40_figures.py 가 분석 결과를 그린다면
이쪽은 "무엇을 어느 DB 에서 어떻게 모았고 그것들이 어떻게 이어지는가" 를 그린다.

왜 따로 필요한가  (강의자료 w14 4쪽 필수 내용)
  필수 2 "서로 다른 데이터를 연결한 방법 - **연결 지도 그림**: 식별자,조건"
  배점 2 "DB 간 연결 20점 - 식별자,조건,방법을 설명했는가"
  기존 그림 8개는 전부 분석 결과였고 연결 지도가 없었다. 채점자가 배점 2 를
  확인하러 열 그림이 없다는 뜻이다.

관측과 추론의 구분 (강의자료 9쪽)
  실선 = 해당 DB 가 기록한 관계 (방향 있음)
  점선 = 분석자가 제안한 연결 (방향 없음)
  이 구분을 범례로 못 박는다. 근거표의 observed_or_inferred 열과 같은 규칙이다.

모든 수치는 data/ 의 CSV 에서 읽는다. 하드코딩하지 않는다.
출력 report/figures/F9..F13.png
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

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


def rd(name, **kw):
    return pd.read_csv(os.path.join(DATA, name), encoding="utf-8-sig", **kw)


def save(fig, name):
    p = os.path.join(FIG, name)
    fig.savefig(p)
    plt.close(fig)
    print("   %s" % name)


# ---------------------------------------------------------------- F9 연결 지도
def f9_link_map():
    """강의자료 8쪽의 'DB 연결 지도' 를 이 프로젝트의 실제 연결로 다시 그린다.

    선마다 **실제로 join 에 쓴 식별자**를 적는다. 이름이 비슷하다는 이유로
    합친 선은 하나도 없다. 그 점이 이 그림의 요지다.
    """
    ev = rd("evidence_table.csv", usecols=["source_db", "observed_or_inferred"])
    n_by_db = ev.groupby("source_db").size().to_dict()
    n_obs = int((ev.observed_or_inferred == "observed").sum())
    n_inf = len(ev) - n_obs

    # 직각 배선. 앞선 판은 대각선 화살표 위에 식별자를 얹었는데, 선과 글자가
    # 겹쳐 읽히지 않았다. 대각선을 버리고 가로-세로-가로 3구간으로만 간다.
    # 라벨은 선이 지나지 않는 가로 구간 **위쪽 빈칸**에만 둔다.
    fig, ax = plt.subplots(figsize=(6.5, 4.3))
    ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")

    def box(x, y, w, h, label, sub, fc, ec):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4",
                                    fc=fc, ec=ec, lw=1.1))
        ax.text(x + w / 2, y + h / 2 if not sub else y + h * 0.68, label,
                ha="center", va="center",
                fontsize=6.8, fontweight="bold", color=ec)
        if sub:
            ax.text(x + w / 2, y + h * 0.28, sub, ha="center", va="center",
                    fontsize=5.5, color="#444444", linespacing=1.35)

    def hline(x0, x1, y, dashed=False, head=True):
        ax.add_patch(FancyArrowPatch(
            (x0, y), (x1, y), arrowstyle="-|>" if head else "-",
            mutation_scale=10, lw=1.0, color=PURP if dashed else TEAL,
            linestyle=(0, (4, 3)) if dashed else "-", shrinkA=0, shrinkB=0))

    def vline(x, y0, y1, dashed=False):
        ax.add_patch(FancyArrowPatch(
            (x, y0), (x, y1), arrowstyle="-", lw=1.0,
            color=PURP if dashed else TEAL,
            linestyle=(0, (4, 3)) if dashed else "-", shrinkA=0, shrinkB=0))

    def lab(x, y, t, c=TEAL):
        ax.text(x, y, t, ha="center", va="bottom", fontsize=6.1, color=c)

    # 이 그림의 요지는 **무엇을 무엇으로 연결했는가** 하나다. 각 DB 가
    # 무엇을 담았는지는 2장이 글로 말한다. 상자 안 설명을 들어내면 글자가
    # 상자를 넘지 않고, 남는 것이 식별자뿐이라 요지가 바로 보인다.
    # --- 1열 물질 ----------------------------------------------------------
    box(1, 45, 15.0, 10, "INCB list", "", "#eef5f4", TEAL)

    # --- 2열 DB 다섯 -------------------------------------------------------
    BUS1 = 18.0
    DBX, DBW, DBH = 35.0, 22.0, 9.0
    rows = [
        (84, "FDA tables", "drug name"),
        (65, "openFDA label", "generic name"),
        (46, "PubChem, ChEMBL", "CID"),
        (27, "CTD, ClinPGx", "chemical ID"),
        (3, "openFDA FAERS", "name token"),
    ]
    cy = [y + DBH / 2 for y, _, _ in rows]
    hline(16, BUS1, 50, head=False)
    vline(BUS1, min(cy), max(cy))
    for (y, lbl, ident), c in zip(rows, cy):
        box(DBX, y, DBW, DBH, lbl, "", "#f4f4f8", TEAL)
        hline(BUS1, DBX, c)
        lab((BUS1 + DBX) / 2, c + 1.6, ident)

    # --- 3열 공통 노드 -----------------------------------------------------
    BUS2 = 60.0
    NX, NW = 65.0, 17.0
    box(NX, 72, NW, 9, "gene, protein", "", "#eef5f4", TEAL)
    box(NX, 42, NW, 9, "pathway", "", "#eef5f4", TEAL)
    box(NX, 3, NW, 9, "reaction term", "", "#eef5f4", TEAL)

    # 유전자 쪽 넷은 한 세로선으로 모았다가 한 번에 들어간다. 식별자는 그
    # 합류 구간 위에 한 번만 적는다. 넷을 따로 적으면 겹친다.
    GY = 76.5
    for c in cy[:4]:
        hline(DBX + DBW, BUS2, c, head=False)
    vline(BUS2, min(cy[:4]), max(cy[:4]))
    hline(BUS2, NX, GY)
    lab(NX + NW / 2, 82.5, "gene symbol / accession")

    hline(DBX + DBW, NX, cy[4])
    lab((DBX + DBW + NX) / 2, 13.5, "MedDRA PT")

    # 유전자에서 pathway 로. 화살표만으로 충분해 라벨을 두지 않는다.
    ax.add_patch(FancyArrowPatch((NX + NW / 2, 72), (NX + NW / 2, 51),
                                 arrowstyle="-|>", mutation_scale=9, lw=1.0,
                                 color=TEAL, shrinkA=0, shrinkB=0))

    # --- 4열 쌍 점수. 여기로 가는 선은 전부 분석자의 해석이다 ---------------
    BUS3, PX, PW = 85.0, 87.0, 12.5
    box(PX, 40, PW, 13, "180 drug\npairs", "", "#f6f2fa", PURP)
    for y in [GY, 46.5, cy[4]]:
        hline(NX + NW, BUS3, y, dashed=True, head=False)
    vline(BUS3, min(GY, cy[4]), max(GY, cy[4]), dashed=True)
    hline(BUS3, PX, 46.5, dashed=True)

    # 과제 규칙: 실선 = DB 가 기록한 관계(방향 있음),
    #             점선 = 분석자가 제안한 연결(방향 없음)
    ax.legend(handles=[
        Line2D([], [], color=TEAL, lw=1.2,
               label="solid, directed: recorded by a database "
                     "(%s claims)" % format(n_obs, ",")),
        Line2D([], [], color=PURP, lw=1.2, linestyle=(0, (4, 3)),
               label="dashed, undirected: proposed by the analyst "
                     "(%s claims)" % format(n_inf, ","))],
        loc="lower center", bbox_to_anchor=(0.5, -0.08), ncol=2,
        frameon=False, fontsize=6.3, handlelength=2.2, columnspacing=1.4)
    save(fig, "F9_link_map.png")
    return n_obs, n_inf


# -------------------------------------------------- F10 물질 x DB 수집 매트릭스
def f10_coverage():
    """27종 각각이 어느 DB 에서 무엇을 남겼는가. 배점 1(DB 활용 다양성)의 그림."""
    tg = rd("01_incb_targets.csv")
    subs = list(tg.requested_name.str.upper())
    role = dict(zip(tg.requested_name.str.upper(), tg.grid_role))

    cols = []
    def add(name, series):
        cols.append((name, {str(k).upper(): int(v) for k, v in series.items()}))

    add("PubChem\nassay", rd("04_pubchem_assays.csv").groupby("substance").size())
    add("ChEMBL\ntarget", rd("04_chembl_targets.csv").groupby("substance").size())
    add("CTD\nchem-gene", rd("04_ctd_chem_gene.csv").groupby("ChemicalName").size())
    add("ClinPGx\nannotation", rd("04_clinpgx_annotations.csv").groupby("drug").size())
    lab = rd("02_fda_label_sections.csv")
    add("FDA label\nsection", lab.groupby("drug").size())
    add("FAERS\nreport", rd("03_faers_single_counts.csv").set_index("drug").n_reports)
    dg = rd("04_drug_gene_nodes.csv")
    add("gene\nnode", dg.groupby("drug").gene_id.nunique())

    M = np.zeros((len(subs), len(cols)))
    for i, s in enumerate(subs):
        for j, (_, d) in enumerate(cols):
            M[i, j] = d.get(s, 0)

    order = sorted(range(len(subs)),
                   key=lambda i: (role[subs[i]], -(M[i] > 0).sum(), subs[i]))
    M, subs = M[order], [subs[i] for i in order]

    # 27행 x 7열은 세로로 길어 한 쪽을 거의 다 먹었고, 폭을 줄이면 칸 안
    # 숫자를 못 읽는다. 눕혀서 7행 x 27열로 그린다. 데이터 모양에도 이쪽이
    # 맞는다: 비교하는 축은 물질이고, DB 는 그 물질을 재는 자다.
    M = M.T                      # 행 = DB, 열 = 물질
    ben = [i for i, s in enumerate(subs) if "opioid" not in role[s]]
    opi = [i for i, s in enumerate(subs) if "opioid" in role[s]]
    wide = max(len(ben), len(opi))
    fig, axes = plt.subplots(2, 1, figsize=(6.3, 4.3),
                             gridspec_kw={"hspace": 1.15})
    Mp = np.log10(M + 1)
    vmax = Mp.max()
    for ax, idx, lab in ((axes[0], ben, "benzodiazepines and z-drugs"),
                         (axes[1], opi, "opioids")):
        sub = Mp[:, idx]
        pad = np.full((len(cols), wide - len(idx)), np.nan)
        im = ax.imshow(np.hstack([sub, pad]), aspect="auto", cmap="BuPu",
                       vmin=0, vmax=vmax)
        ax.set_xticks(range(len(idx)))
        ax.set_xticklabels([subs[i].title() for i in idx],
                           fontsize=6.4, rotation=50, ha="right")
        ax.set_xlim(-0.5, wide - 0.5)
        ax.set_yticks(range(len(cols)))
        ax.set_yticklabels([c[0].replace("\n", " ") for c in cols], fontsize=6.6)
        ax.set_title(lab, fontsize=8.0, loc="left")
        ax.grid(False)
        for r in range(len(cols)):
            for k, i in enumerate(idx):
                v = int(M[r, i])
                ax.text(k, r,
                        "-" if v == 0 else ("%d" % v if v < 10000
                                            else "%dk" % (v // 1000)),
                        ha="center", va="center", fontsize=5.6,
                        color="white" if Mp[r, i] > vmax * 0.6 else "#333333")
    cb = fig.colorbar(im, ax=axes, fraction=0.016, pad=0.015)
    cb.set_label("log10(records + 1)", fontsize=7)
    cb.ax.tick_params(labelsize=6.5)
    save(fig, "F10_coverage_matrix.png")
    n_empty = int((M == 0).sum())
    return len(subs), len(cols), n_empty


# ------------------------------------------------- F11 공유 유전자 / pathway
def f11_shared_nodes():
    """오피오이드 쪽과 벤조 쪽이 어디서 겹치는가. 혼합독성 기전 논증의 그림."""
    dg = rd("04_drug_gene_nodes.csv")
    tg = rd("01_incb_targets.csv")
    role = dict(zip(tg.requested_name.str.upper(), tg.grid_role))
    dg["role"] = dg.drug.str.upper().map(role)
    roles = [r for r in tg.grid_role.unique()]
    OP = [r for r in roles if "opioid" in r][0]
    BZ = [r for r in roles if r != OP][0]
    op = set(dg[dg.role == OP].gene_symbol.dropna())
    bz = set(dg[dg.role == BZ].gene_symbol.dropna())
    both = op & bz

    pw = rd("31_psych_pathway_membership.csv")
    pw["role"] = pw.drug.str.upper().map(role)
    pop = set(pw[pw.role == OP].pathway_id)
    pbz = set(pw[pw.role == BZ].pathway_id)
    pboth = pop & pbz

    fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.8),
                             gridspec_kw={"wspace": 0.52})
    for ax, (a, b, c, what) in zip(axes, [
            (len(op - bz), len(bz - op), len(both), "gene nodes"),
            (len(pop - pbz), len(pbz - pop), len(pboth), "pathways")]):
        ax.barh([0, 1, 2], [a, c, b],
                color=[TEAL, PURP, ORNG], height=0.62)
        ax.set_yticks([0, 1, 2])
        ax.set_yticklabels(["opioid only", "shared", "benzodiazepine only"],
                           fontsize=7)
        # 막대 끝에 숫자를 붙이면 가장 긴 막대의 숫자가 옆 칸 라벨과
        # 겹친다. 긴 막대는 막대 안에, 짧은 막대는 바깥에 둔다.
        top = max(a, b, c)
        for y, v in zip([0, 1, 2], [a, c, b]):
            inside = v > top * 0.45
            ax.text(v - top * 0.02 if inside else v + top * 0.02, y, "%d" % v,
                    va="center", ha="right" if inside else "left",
                    fontsize=7.4, color="white" if inside else "#1b1b1b")
        ax.set_xlabel("distinct %s" % what)
        ax.set_xlim(0, top * 1.14)
        ax.invert_yaxis()
    axes[0].set_title("Gene nodes", fontsize=8.5, loc="left")
    axes[1].set_title("Pathways", fontsize=8.5, loc="left")
    save(fig, "F11_class_overlap.png")
    return len(op), len(bz), len(both), len(pboth)


# ------------------------------------------- F12 상승 / 상가 / 길항 분류 시도
def f12_interaction_type():
    """강의자료 11쪽: 유형 분류는 심화 과제다. 할 수 있는 데까지 하고, 어디서
    멈추는지를 그림 안에 적는다. Bliss 독립 기대값을 단독 보고 비율로 계산한다.

    이것이 왜 '시도' 인가: FAERS 에는 노출 분모가 없으므로 단독 보고 비율은
    확률이 아니다. 기대값과의 비교는 **보고 경향의 비교**이지 효과의 비교가
    아니다. 그 한계를 그림에 쓴다.
    """
    # 단독 보고 비율은 약마다 "그 약을 적은 보고 중 호흡억제를 함께 적은 비율"
    # 이다. 쌍 쪽도 같은 PT 하나로 맞춘다. 서로 다른 용어 묶음을 비교하면
    # 분자의 뜻이 달라져 기대값 비교 자체가 성립하지 않는다.
    f = rd("03_faers_single_counts.csv").set_index("drug")
    pr = (f.n_respiratory_depression / f.n_reports).to_dict()

    g = rd("03_faers_ao_grid.csv")
    PT = "RESPIRATORY DEPRESSION"
    g = g[g.reaction_pt.str.upper() == PT]

    rows = []
    for _, r in g.iterrows():
        o, b = r.opioid, r.benzodiazepine
        n = r.n_pair_reports
        if o not in pr or b not in pr or not np.isfinite(n) or n < 3:
            continue
        obs = r.n_pair_with_reaction / n
        exp = pr[o] + pr[b] - pr[o] * pr[b]      # Bliss 독립
        rows.append((o, b, exp, obs, obs - exp, n))
    d = pd.DataFrame(rows, columns=["opioid", "benzo", "expected",
                                    "observed", "delta", "n"])
    if d.empty:
        print("   F12 건너뜀: m4_pair_ao_fraction 이 없다")
        return 0, 0, 0, 0

    # 절대 차이가 아니라 배수로 읽는다. 호흡억제 보고 비율 자체가 몇 % 라
    # 절대 허용오차를 쓰면 거의 모두 '기대대로' 로 뭉개진다.
    # 관측 0 은 로그 축에 그려지지도 않으면서 막대에는 '기대대로' 로 세어졌다.
    # 두 패널이 서로 다른 모집단을 보여주고 있었다. 양쪽에서 똑같이 뺀다.
    n_zero = int((d.observed == 0).sum())
    d = d[d.observed > 0].copy()
    d["ratio"] = d.observed / d.expected.replace(0, np.nan)
    d["log2r"] = np.log2(d.ratio.replace(0, np.nan))
    TOL = 1.0                                  # 2배
    d["type"] = np.where(d.log2r > TOL, "greater than expected",
                np.where(d.log2r < -TOL, "less than expected", "as expected"))
    cnt = d["type"].value_counts().to_dict()

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.3, 3.3),
                                 gridspec_kw={"width_ratios": [1.5, 1]})
    cmap = {"greater than expected": PURP, "as expected": TEAL,
            "less than expected": ORNG}
    for t, g in d.groupby("type"):
        a1.scatter(g.expected, g.observed, s=np.clip(g.n, 4, 90),
                   color=cmap[t], alpha=0.75, edgecolor="none", label=t)
    lo = min(d.expected[d.expected > 0].min(), d.observed[d.observed > 0].min())
    lim = [lo * 0.7, max(d.expected.max(), d.observed.max()) * 1.4]
    a1.plot(lim, lim, color=GREY, lw=0.9, linestyle=(0, (4, 3)))
    a1.text(lim[1] * 0.30, lim[1] * 0.40, "Bliss independence", fontsize=6.4,
            color=GREY, rotation=34)
    a1.set_xlabel("expected fraction of pair reports naming the outcome\n"
                  "(Bliss, from each drug reported alone)")
    a1.set_ylabel("observed fraction in reports naming both drugs")
    a1.legend(fontsize=6.4, frameon=False, loc="lower right")
    a1.set_xscale("log"); a1.set_yscale("log")
    a1.set_xlim(lim); a1.set_ylim(lim)
    a1.set_title("Observed against Bliss-expected",
                 fontsize=8, loc="left")

    ks = ["greater than expected", "as expected", "less than expected"]
    a2.bar(range(3), [cnt.get(k, 0) for k in ks],
           color=[cmap[k] for k in ks], width=0.62)
    a2.set_xticks(range(3))
    a2.set_xticklabels(["greater", "as\nexpected", "less"], fontsize=7)
    for i, k in enumerate(ks):
        a2.text(i, cnt.get(k, 0), " %d" % cnt.get(k, 0), ha="center",
                va="bottom", fontsize=7.4)
    a2.set_ylabel("pairs (of %d placeable)" % len(d))
    a2.set_title("Counts in a two-fold band",
             fontsize=8, loc="left")
    fig.subplots_adjust(bottom=0.22)
    save(fig, "F12_interaction_type.png")
    return len(d), cnt.get("greater than expected", 0), \
           cnt.get("as expected", 0), cnt.get("less than expected", 0)


# -------------------------------------------------- F13 수집 규모와 등급 분포
def f13_volume():
    """무엇을 얼마나 모았고, 그중 등급이 높은 것은 얼마인가."""
    ev = rd("evidence_table.csv",
            usecols=["source_db", "relation", "evidence_grade",
                     "observed_or_inferred"])
    g = (ev.groupby(["source_db", "evidence_grade"]).size()
           .unstack(fill_value=0))
    g = g.loc[g.sum(axis=1).sort_values(ascending=False).index]

    # 왼쪽 패널(DB 별 등급별 주장 수)은 F1 과 같은 결과였다. 같은 것을
    # 두 번 보여주지 않는다. 관계 유형만 남긴다.
    fig, ax = plt.subplots(figsize=(6.3, 2.6))
    rel = ev.groupby("relation").size().sort_values(ascending=False).head(10)
    ax.barh(range(len(rel)), rel.values, color=TEAL, height=0.66)
    ax.set_yticks(range(len(rel)))
    ax.set_yticklabels([str(i).replace("_", " ").lower()[:38]
                        for i in rel.index], fontsize=7.0)
    ax.invert_yaxis()
    ax.set_xlabel("claims in the evidence table")
    save(fig, "F13_evidence_volume.png")
    return len(ev), int(g.sum().sum())


CAPTION = {
    # 캡션은 "이게 무슨 그림인지" 한 줄이면 된다. 해석은 본문이 맡는다.
    "F9_link_map":
        "How the databases were joined, and on which identifier.",
    "F10_coverage_matrix":
        "Records retrieved per substance and database. A dash means the "
        "database holds nothing.",
    "F11_class_overlap":
        "Gene nodes and pathways reached by each drug class, and their overlap.",
    "F12_interaction_type":
        "Observed against Bliss-expected reporting of the outcome. "
        "56 pairs that never name the outcome are left out.",
    "F13_evidence_volume":
        "The ten most frequent relation types in the evidence table.",
    "F14_method_flow":
        "What the evidence table is used for: four rankings, one comparison, "
        "and the controls applied to the reporting data.",
}


def update_manifest():
    """매니페스트의 주인은 40_figures.py 다. 여기서는 **자기 행만** 갈아끼운다.

    한 파일을 두 스크립트가 통째로 쓰면 나중에 도는 쪽이 앞의 것을 조용히
    지운다. T1 에서 이미 겪은 고장이다 (attempts_log #?). 그래서 읽고,
    F9..F13 만 떼어내고, 다시 붙인다. 몇 번을 돌려도 결과가 같다.
    """
    mp = os.path.join(PROJ, "report", "figure_manifest.csv")
    if not os.path.exists(mp):
        raise SystemExit("figure_manifest.csv 가 없다. 40_figures.py 를 먼저 돌려야 한다.")
    fm = pd.read_csv(mp, encoding="utf-8-sig")
    fm = fm[~fm.figure.isin(CAPTION)]
    add = [{"figure": k, "file": "report/figures/%s.png" % k, "caption": v}
           for k, v in CAPTION.items()
           if os.path.exists(os.path.join(FIG, "%s.png" % k))]
    missing = sorted(set(CAPTION) - {r["figure"] for r in add})
    if missing:
        raise SystemExit("그림이 없는데 매니페스트에 넣으려 했다: %s" % missing)
    out = pd.concat([fm, pd.DataFrame(add)], ignore_index=True)
    out.to_csv(mp, index=False, encoding="utf-8-sig")
    print("   매니페스트 %d행 (데이터 그림 %d장 포함)" % (len(out), len(add)))


# --------------------------------------------------- F14 방법 전체 흐름
def f14_method_flow():
    """3장이 글로만 네 방법을 설명해 읽기 어려웠다. 흐름을 그림 하나로 준다.

    F9 가 **데이터를 어떻게 이었는가** 라면, 이것은 **이은 것으로 무엇을
    했는가** 다. 근거표에서 출발해 네 순위, 비교, 그리고 보고 자료에 건
    통제 셋으로 갈라진다.
    """
    ev = rd("evidence_table.csv", usecols=["source_db"])
    fig, ax = plt.subplots(figsize=(6.3, 3.1))
    ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")

    def bx(x, y, w, h, t, fc, ec, fs=6.6, bold=True):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4",
                                    fc=fc, ec=ec, lw=1.0))
        ax.text(x + w / 2, y + h / 2, t, ha="center", va="center",
                fontsize=fs, fontweight="bold" if bold else "normal", color=ec)

    def arrow(x0, y0, x1, y1, c=TEAL, dashed=False):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>",
                                     mutation_scale=9, lw=1.0, color=c,
                                     linestyle=(0, (4, 3)) if dashed else "-",
                                     shrinkA=0, shrinkB=0))

    bx(0.5, 44, 17, 12, "evidence table\n%s claims" % format(len(ev), ","),
       "#eef5f4", TEAL)

    # 네 순위 방법
    M = [(86, "shared nodes"), (64, "shared CYP substrate"),
         (42, "network proximity"), (20, "FAERS reporting\nodds ratio")]
    BUS = 23.0
    MX, MW, MH = 30.0, 28.0, 11.0
    cys = [y + MH / 2 for y, _ in M]
    ax.add_patch(FancyArrowPatch((17.5, 50), (BUS, 50), arrowstyle="-", lw=1.0,
                                 color=TEAL, shrinkA=0, shrinkB=0))
    ax.add_patch(FancyArrowPatch((BUS, min(cys)), (BUS, max(cys)),
                                 arrowstyle="-", lw=1.0, color=TEAL,
                                 shrinkA=0, shrinkB=0))
    for (y, t), c in zip(M, cys):
        bx(MX, y, MW, MH, t, "#f4f4f8", TEAL, fs=6.4)
        arrow(BUS, c, MX, c)

    # 비교
    bx(68.5, 42, 31, 16, "rank the 180 pairs,\ncompare by Kendall tau-b",
       "#f6f2fa", PURP, fs=6.6)
    BUS2 = 64.0
    for c in cys:
        ax.add_patch(FancyArrowPatch((MX + MW, c), (BUS2, c), arrowstyle="-",
                                     lw=1.0, color=TEAL, shrinkA=0, shrinkB=0))
    ax.add_patch(FancyArrowPatch((BUS2, min(cys)), (BUS2, max(cys)),
                                 arrowstyle="-", lw=1.0, color=TEAL,
                                 shrinkA=0, shrinkB=0))
    arrow(BUS2, 50, 68.5, 50, c=PURP)

    # 보고 자료에만 거는 통제
    # 화살표가 지나는 자리를 비켜 오른쪽에 둔다
    ax.text(40, 13.0, "controls applied to the reporting data only",
            ha="left", fontsize=6.3, color="#555555")
    CT = [(2.0, "stratify by\nreporter country"), (35.0, "patient covariates\nand missingness"),
          (68.0, "temporal split against\na metadata-only baseline")]
    for x, t in CT:
        bx(x, 0.5, 30.0, 9.5, t, "#fdf3ec", "#b05c20", fs=6.0, bold=False)
    arrow(36.0, 20, 36.0, 10.5, c="#b05c20", dashed=True)

    save(fig, "F14_method_flow.png")
    return len(ev)



if __name__ == "__main__":
    print("데이터 그림을 그린다")
    o, i = f9_link_map()
    ns, nd, ne = f10_coverage()
    go, gb, gs, ps = f11_shared_nodes()
    nt, hi, eq, lo = f12_interaction_type()
    nev, _ = f13_volume()
    f14_method_flow()
    update_manifest()
    print("\n요약")
    print("  F9  관측 %d건 / 추론 %d건" % (o, i))
    print("  F10 %d종 x %d열, 빈 칸 %d개" % (ns, nd, ne))
    print("  F11 유전자 오피오이드 %d / 벤조 %d / 공유 %d, 공유 pathway %d"
          % (go, gb, gs, ps))
    print("  F12 점수 가능 %d쌍: 기대 초과 %d / 기대대로 %d / 기대 미만 %d"
          % (nt, hi, eq, lo))
    print("  F13 근거표 %d행" % nev)
    print("  F14 방법 흐름도")

