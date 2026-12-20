# -*- coding: utf-8 -*-
"""상승작용 그림 다시. F17, F18, F19.

예전 F17 은 "조합에도 결과축에도 특이적" 이라고 주장했고 그것은 거짓이었다.
이번 세 장은 실제로 일어난 일을 보인다.

F17  자발보고 선별이 왜 틀렸는가
F18  네 칸 교차표가 말하는 것. 박스 경고 조합이 전부 곱셈 기대 미만이다
F19  측정된 상승작용. 살충제 배합

모든 수치는 data/ 의 CSV 에서 읽는다.
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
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
TEAL, PURP, GREY, RED = "#1f6f6b", "#5b4b8a", "#8a8a8a", "#b3352e"
ORNG, DARK = "#c1621f", "#1b1b1b"
CAPTION = {}


def rd(n):
    return pd.read_csv(os.path.join(DATA, n), encoding="utf-8-sig")


def save(fig, name):
    fig.savefig(os.path.join(FIG, name))
    plt.close(fig)
    print("   %s" % name)


def f17():
    d = rd("39d_dedup_screen.csv")
    fig = plt.figure(figsize=(6.6, 3.1))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.25, 1.0, 0.85], wspace=0.5)
    a1, a2, a3 = (fig.add_subplot(gs[0]), fig.add_subplot(gs[1]),
                  fig.add_subplot(gs[2]))

    # 왼쪽: 1위 후보의 쌍 자신의 반응들. 호흡억제가 어디 있는지 보인다.
    top = d.nlargest(1, "fold_over_independence").iloc[0]
    peers = [p.strip() for p in str(top.peer_top_reactions).split(";") if p.strip()]
    lab, val = [], []
    for p in peers:
        nm, v = p.rsplit(" ", 1)
        lab.append(nm.strip())
        val.append(float(v.rstrip("x")))
    lab.append(top.reaction_pt)
    val.append(float(top.fold_over_independence))
    order = np.argsort(val)
    y = np.arange(len(val))
    cols = [RED if lab[i] == top.reaction_pt else GREY for i in order]
    a1.barh(y, [val[i] for i in order], color=cols, height=0.62)
    for i, k in enumerate(order):
        a1.text(val[k] + 2.5, i, "%.0fx" % val[k], va="center", fontsize=6.6,
                color=DARK if lab[k] == top.reaction_pt else "#5a5a5a",
                fontweight="bold" if lab[k] == top.reaction_pt else "normal")
    a1.set_yticks(y)
    a1.set_yticklabels([(lab[i].title() + ("..." if len(lab[i]) >= 26
                                       else "")) for i in order],
                       fontsize=6.2)
    a1.set_xlim(0, max(val) * 1.22)
    a1.set_xlabel("observed / Bliss expected")
    a1.set_title("%s + %s" % (top.drug_a, top.drug_b), fontsize=8.2)
    a1.text(0.97, 0.10, "red = the outcome\nthe screen claimed",
            transform=a1.transAxes, ha="right", va="bottom", fontsize=6.2,
            color=RED, linespacing=1.4)

    # 가운데: 보고 수 대 서로 다른 사례 수
    v = d.dropna(subset=["est_distinct_cases"])
    a2.scatter(v.n_pair_with_reaction, v.est_distinct_cases, s=11,
               color=GREY, alpha=0.5, linewidths=0)
    big = v.nlargest(5, "fold_over_independence")
    a2.scatter(big.n_pair_with_reaction, big.est_distinct_cases, s=26,
               color=RED, zorder=3, linewidths=0)
    lim = [1, max(v.n_pair_with_reaction.max(), 10) * 1.3]
    a2.plot(lim, lim, ls="--", lw=1.0, color=DARK)
    a2.text(lim[1] * 0.95, lim[1] * 0.80, "no duplication", fontsize=6.2,
            ha="right", color=DARK, rotation=0)
    a2.annotate("top candidates", xy=(big.n_pair_with_reaction.max(),
                                      big.est_distinct_cases.max()),
                xytext=(0.30, 0.86), textcoords="axes fraction",
                fontsize=6.4, color=RED,
                arrowprops=dict(arrowstyle="->", color=RED, lw=0.8))
    a2.set_xscale("log")
    a2.set_yscale("log")
    a2.set_xlim(*lim)
    a2.set_ylim(0.7, lim[1])
    a2.set_xlabel("reports with the reaction")
    a2.set_ylabel("distinct source cases")
    a2.set_title("Reports are not cases")

    # 오른쪽: 관문 깔때기
    gates = [("present before\nand after 2016", int(d.passes_era.sum()), GREY),
             ("20+ distinct\ncases", int(d.passes_case_count.sum()), GREY),
             ("top 10% of the\npair's own effects",
              int(d.passes_specificity.sum()), PURP),
             ("all four together", int(d.survives.sum()), RED)]
    gates.sort(key=lambda g: -g[1])
    steps = [("tested", len(d), DARK)] + gates
    yy = np.arange(len(steps))[::-1]
    a3.barh(yy, [g[1] for g in steps], color=[g[2] for g in steps],
            height=0.6)
    for i, (nm, n, _c) in enumerate(steps):
        a3.text(n + len(d) * 0.02, yy[i], "%d" % n, va="center",
                fontsize=7.0, fontweight="bold")
    a3.set_yticks(yy)
    a3.set_yticklabels([g[0] for g in steps], fontsize=6.0)
    a3.set_xlim(0, len(d) * 1.2)
    a3.set_xlabel("pair and outcome combinations")
    a3.set_title("Passing each gate")
    a3.text(0.97, 0.03, "each gate counted on its own",
            transform=a3.transAxes, ha="right", fontsize=5.8,
            color="#5a5a5a")

    save(fig, "F17_screen_diagnosis.png")
    CAPTION["F17_screen_diagnosis"] = (
        "Why a conventional disproportionality screen reported synergy that is not "
        "there. Left: for the pair the screen ranked first, the same statistic "
        "applied to that pair's own other reported effects. Comorbidity and social "
        "context terms score above the respiratory outcome. Middle: reports carrying "
        "the reaction against the number of distinct source cases behind them, "
        "estimated from country, age, sex and literature reference. Points far below "
        "the diagonal are one case filed many times. Right: how many pair and outcome "
        "combinations each gate leaves.")


def f18():
    o = rd("39e_interaction_or.csv")
    o = o.sort_values("interaction_or")
    fig, ax = plt.subplots(figsize=(5.4, 2.9))
    y = np.arange(len(o))
    cols = [RED if g == "survivor" else TEAL for g in o.group]
    for i, (_, r) in enumerate(o.iterrows()):
        ax.plot([r.ci_low, r.ci_high], [i, i], color=cols[i], lw=1.5,
                solid_capstyle="round")
        ax.plot([r.interaction_or], [i], "o", color=cols[i], ms=4.6, zorder=3)
    ax.axvline(1, color=DARK, ls="--", lw=1.0)
    ax.set_yticks(y)
    ax.set_yticklabels(["%s + %s\n%s" % (r.drug_a, r.drug_b,
                                         r.reaction_pt.title())
                        for _, r in o.iterrows()], fontsize=5.9)
    ax.set_ylim(-0.7, len(o) - 0.3)
    ax.set_xscale("log")
    ax.set_xlim(0.09, 30)
    ax.set_xlabel("interaction odds ratio (95% CI)")
    ax.text(1.06, len(o) - 0.55, "multiplicative\nexpectation", fontsize=6.0,
            color=DARK, va="top")
    ax.legend(handles=[
        plt.Line2D([], [], marker="o", ls="-", color=RED, ms=4.6,
                   label="survived every gate"),
        plt.Line2D([], [], marker="o", ls="-", color=TEAL, ms=4.6,
                   label="FDA boxed-warning pair")],
        fontsize=6.0, frameon=False, loc="lower right")
    save(fig, "F18_interaction_or.png")
    CAPTION["F18_interaction_or"] = (
        "Interaction odds ratios from a four-cell exposure table, which unlike a "
        "ratio to an expectation carries a confidence interval. The pairs that "
        "carry the 2016 FDA boxed warning for concomitant benzodiazepine and opioid "
        "use all fall below the multiplicative expectation. A screen that cannot "
        "recover the one interaction established by cohort studies is not measuring "
        "pharmacology.")


def f19():
    m = rd("45_published_mixtures.csv")
    c = rd("45_insecticide_mixture_ca.csv")
    fig, (a1, a2) = plt.subplots(
        1, 2, figsize=(7.0, 2.95),
        gridspec_kw={"wspace": 0.42, "width_ratios": [1, 1.12]})

    # 왼쪽: 예측 대 관측. 가산이면 대각선 위에 앉는다.
    for _, r in m.iterrows():
        col = RED if r.sr_recomputed > 1.5 else TEAL
        a1.plot([r.ca_predicted_ld50], [r.observed_ld50], "o", color=col,
                ms=8, zorder=3)
        a1.annotate("%s\nSR %.3f" % (r["mix"].replace(" + ", " +\n  "),
                                     r.sr_ld50),
                    xy=(r.ca_predicted_ld50, r.observed_ld50),
                    xytext=(10, -4 if r.sr_recomputed > 1.5 else -22),
                    textcoords="offset points", fontsize=6.2, color=col,
                    va="center")
    lim = [0.3, 1.9]
    a1.plot(lim, lim, ls="--", lw=1.0, color=DARK)
    a1.text(1.52, 1.33, "additivity", fontsize=6.4, ha="left", color=DARK,
            rotation=38, rotation_mode="anchor")
    a1.set_xlim(*lim)
    a1.set_ylim(0.25, 1.62)
    a1.set_xlabel("concentration addition prediction\n(LD50, ug per insect)")
    a1.set_ylabel("measured LD50")
    a1.set_title("Measured mixture toxicity")
    a1.text(0.03, 0.95, "below the line = more toxic\nthan additivity predicts",
            transform=a1.transAxes, fontsize=6.0, va="top", color="#4a4a4a")

    # 오른쪽: 우리 배합이 어디에 있나
    g = c.copy()
    g["matches_published_mixture"] = g.matches_published_mixture.fillna("")
    g["both_have_published_ld50"] = g.both_have_published_ld50.fillna(False)
    g["involves_pbo"] = g.involves_pbo.fillna(False)
    g["kind"] = np.where(g.matches_published_mixture.astype(str).str.len() > 0,
                         "ratio measured in the literature",
                         np.where(g.both_have_published_ld50,
                                  "both actives have a published LD50",
                                  np.where(g.involves_pbo,
                                           "contains PBO (a CYP inhibitor)",
                                           "no published LD50")))
    order = ["ratio measured in the literature",
             "both actives have a published LD50",
             "contains PBO (a CYP inhibitor)", "no published LD50"]
    cnt = [int((g.kind == k).sum()) for k in order]
    cols = [RED, PURP, ORNG, GREY]
    yy = np.arange(len(order))[::-1]
    a2.barh(yy, cnt, color=cols, height=0.6)
    for i, n in enumerate(cnt):
        a2.text(n + 0.35, yy[i], "%d" % n, va="center", fontsize=7.4,
                fontweight="bold")
    a2.set_yticks(yy)
    a2.set_yticklabels(["ratio measured\nin the literature",
                        "both actives have\na published LD50",
                        "contains PBO\n(a CYP inhibitor)",
                        "no published LD50"], fontsize=6.3)
    a2.set_xlim(0, max(cnt) * 1.22)
    a2.set_xlabel("two-active combinations in the course dataset")
    a2.set_title("Coverage of the %d combinations" % len(g))

    save(fig, "F19_insecticide_mixture.png")
    CAPTION["F19_insecticide_mixture"] = (
        "Synergy that can be measured, because the formulations carry real "
        "concentrations and the single actives have published toxicity. Left: two "
        "household aerosol mixtures measured against a Loewe concentration addition "
        "prediction by Yoon and Tak 2026. Swapping prallethrin for tetramethrin turns "
        "exact additivity into a 2.55 fold excess. Both predictions were recomputed "
        "here and agree with the published ratios to within 0.004. Right: how far the "
        "published toxicity data reach across the course dataset's two-active "
        "combinations.")


def update_manifest():
    mp = os.path.join(PROJ, "report", "figure_manifest.csv")
    fm = pd.read_csv(mp, encoding="utf-8-sig") if os.path.exists(mp) else \
        pd.DataFrame(columns=["figure", "file", "caption"])
    # 틀린 주장을 담은 옛 항목을 지운다
    fm = fm[~fm.figure.isin(list(CAPTION) + ["F17_synergy_evidence",
                                             "F18_synergy_candidates"])]
    add = [{"figure": k, "file": "report/figures/%s.png" % k, "caption": v}
           for k, v in CAPTION.items()]
    pd.concat([fm, pd.DataFrame(add)], ignore_index=True).to_csv(
        mp, index=False, encoding="utf-8-sig")
    for old in ("F17_synergy_evidence.png", "F18_synergy_candidates.png"):
        p = os.path.join(FIG, old)
        if os.path.exists(p):
            os.remove(p)
            print("   지움: %s (특이성 주장이 거짓이었다)" % old)


if __name__ == "__main__":
    print("상승작용 그림을 다시 그린다")
    f17()
    f18()
    f19()
    update_manifest()
