# -*- coding: utf-8 -*-
"""상승작용 근거 그림. F17, F18.

F17 은 "상승작용을 찾았다" 를 한 장으로 보이는 그림이다. 세 칸이 하나의 논증이다.
  왼쪽  모든 검정의 분포. 어디쯤에서 후보를 잘랐는지 보인다.
  가운데 음성 대조 두 종류와 우리 조합을 같은 눈금에 올린다. 이것이 핵심이다.
  오른쪽 같은 조합에서 호흡억제와 무관한 부작용을 짝지어 잇는다.

F18 은 살아남은 후보를 물질 쌍 단위로 보인다.

모든 수치는 data/ 의 CSV 에서 읽는다. 하드코딩하지 않는다.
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

TEAL, PURP, GREY, ORNG = "#1f6f6b", "#5b4b8a", "#8a8a8a", "#c1621f"
RED = "#b3352e"
FLOOR = 0.01   # 배수 0 을 로그 눈금에 올리기 위한 바닥. 캡션에 밝힌다.
CAPTION = {}


def rd(n):
    return pd.read_csv(os.path.join(DATA, n), encoding="utf-8-sig")


def save(fig, name):
    fig.savefig(os.path.join(FIG, name))
    plt.close(fig)
    print("   %s" % name)


def f17():
    t = rd("39_synergy_tests_all.csv")
    c = rd("39b_synergy_negative_control.csv")
    t["fold"] = t.p_obs / t.p_exp_bliss

    fig = plt.figure(figsize=(7.9, 3.25))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.05, 1.12], wspace=0.58)
    a1, a2, a3 = (fig.add_subplot(gs[0]), fig.add_subplot(gs[1]),
                  fig.add_subplot(gs[2]))

    # ── 왼쪽: 모든 검정의 배수 분포 ─────────────────────────────────────
    v = t.fold.replace([np.inf, -np.inf], np.nan).dropna()
    v = v[v > 0]
    bins = np.logspace(np.log10(max(v.min(), 1e-3)), np.log10(v.max()), 46)
    sig = t[t.synergy_candidate.fillna(False)].fold.dropna()
    a1.hist(v, bins=bins, color=GREY, alpha=0.45, label="all tests")
    a1.hist(sig[sig > 0], bins=bins, color=RED, alpha=0.85,
            label="FDR 5%% survivors (%d)" % len(sig))
    a1.axvline(1, color="#1b1b1b", lw=1.0, ls="--")
    a1.text(1, a1.get_ylim()[1] * 0.97, " independence", fontsize=6.4,
            va="top", ha="left", color="#1b1b1b")
    a1.set_xscale("log")
    a1.set_xlabel("observed / Bliss expected")
    a1.set_ylabel("number of tests")
    a1.set_title("All %d tests" % len(v))
    a1.legend(fontsize=6.2, frameon=False, loc="upper left",
              bbox_to_anchor=(0.0, 0.88))

    # ── 가운데: 음성 대조 ───────────────────────────────────────────────
    order = [("our_pair_target_reaction", "our pairs\nrespiratory", RED),
             ("our_pair_unrelated_reaction", "our pairs\nother\neffects", TEAL),
             ("unrelated_partner_drug", "unrelated\npartner\ndrug", PURP)]
    rng = np.random.default_rng(7)
    for i, (k, lab, col) in enumerate(order):
        x = (c[c.control_type == k].fold_over_independence
             .replace([np.inf, -np.inf], np.nan).dropna())
        xp = x.clip(lower=FLOOR)
        a2.scatter(rng.normal(i, 0.075, len(xp)), xp, s=13, color=col,
                   alpha=0.6, linewidths=0, zorder=3)
        a2.plot([i - 0.28, i + 0.28], [x.median()] * 2, color="#1b1b1b",
                lw=1.6, zorder=4)
        # 숫자를 점 위에 얹으면 점과 겹친다. 중앙값 선 오른쪽 끝에 붙인다.
        a2.text(i, 108, "%.2f" % x.median(), ha="center", va="center",
                fontsize=7.4, fontweight="bold", color=col, zorder=5)
    a2.axhline(1, color="#1b1b1b", lw=1.0, ls="--")
    a2.set_yscale("log")
    a2.set_ylim(FLOOR * 0.55, 190)
    a2.set_xticks(range(3))
    a2.set_xticklabels([l for _, l, _ in order], fontsize=6.3)
    a2.set_xlim(-0.62, 2.62)
    a2.set_ylabel("observed / Bliss expected")
    a2.set_title("Negative controls")
    a2.text(0.02, 0.03, "zeros drawn at %.2f" % FLOOR, transform=a2.transAxes,
            fontsize=5.8, color=GREY)

    # ── 오른쪽: 같은 조합, 다른 결과 ───────────────────────────────────
    tgt = c[c.control_type == "our_pair_target_reaction"]
    unr = c[c.control_type == "our_pair_unrelated_reaction"]
    tgt = tgt.sort_values("fold_over_independence")
    for i, (_, r) in enumerate(tgt.iterrows()):
        o = unr[(unr.drug_a == r.drug_a) & (unr.drug_b == r.drug_b)]
        om = (o.fold_over_independence.replace([np.inf, -np.inf], np.nan)
              .dropna().median())
        om = max(om if np.isfinite(om) else FLOOR, FLOOR)
        a3.plot([om, r.fold_over_independence], [i, i], color=GREY, lw=0.9,
                zorder=1)
        a3.plot([om], [i], "o", color=TEAL, ms=4.0, zorder=3)
        a3.plot([r.fold_over_independence], [i], "o", color=RED, ms=4.6,
                zorder=3)
    a3.axvline(1, color="#1b1b1b", lw=1.0, ls="--")
    a3.set_yticks(range(len(tgt)))
    a3.set_yticklabels(["%s +\n%s" % (r.drug_a, r.drug_b)
                        for _, r in tgt.iterrows()], fontsize=5.6)
    a3.set_ylim(-0.7, len(tgt) - 0.3)
    a3.set_xscale("log")
    a3.set_xlim(FLOOR * 0.45, 400)
    a3.set_xlabel("observed / Bliss expected")
    a3.set_title("Same pair, two outcomes")
    a3.legend(handles=[
        plt.Line2D([], [], marker="o", ls="", color=RED,
                   label="respiratory depression", ms=4.6),
        plt.Line2D([], [], marker="o", ls="", color=TEAL,
                   label="unrelated effects (median)", ms=4.0)],
        fontsize=5.8, frameon=False, loc="upper left",
        bbox_to_anchor=(-0.02, 1.02))

    save(fig, "F17_synergy_evidence.png")
    CAPTION["F17_synergy_evidence"] = (
        "Evidence that the excess is specific to the combination and to the outcome. "
        "Left: all pair tests against the Bliss independence expectation, with the "
        "survivors of a 5 percent false discovery rate in red. Middle: the same "
        "statistic for two negative controls. Right: each top pair measured on "
        "respiratory depression and on four unrelated effects. Ratios of zero are "
        "drawn at 0.01 so that they fit a logarithmic axis.")


def f18():
    s = rd("39_synergy_candidates.csv")
    fig, (a1, a2) = plt.subplots(
        1, 2, figsize=(7.0, 3.0),
        gridspec_kw={"wspace": 0.5, "width_ratios": [1.3, 1]})

    top = s.nlargest(14, "fold_over_independence").sort_values(
        "fold_over_independence")
    cols = {"respiratory": RED, "neurotoxicity": PURP}
    y = np.arange(len(top))
    a1.barh(y, top.fold_over_independence,
            color=[cols.get(g, GREY) for g in top.ao_group], height=0.62)
    for i, (_, r) in enumerate(top.iterrows()):
        a1.text(r.fold_over_independence + 1.0, i,
                "%d/%d reports" % (r.n_pair_with_reaction, r.n_pair_reports),
                va="center", fontsize=5.9, color="#4a4a4a")
    a1.set_yticks(y)
    a1.set_yticklabels(["%s + %s\n%s" % (r.drug_a, r.drug_b, r.reaction_pt)
                        for _, r in top.iterrows()], fontsize=5.7)
    a1.set_xlim(0, top.fold_over_independence.max() * 1.42)
    a1.set_xlabel("observed / Bliss expected")
    a1.set_title("Strongest candidates")
    a1.legend(handles=[plt.Rectangle((0, 0), 1, 1, fc=v, label=k)
                       for k, v in cols.items()],
              fontsize=6.2, frameon=False, loc="lower right")

    g = (s.groupby(["class_pair", "ao_group"]).size().unstack(fill_value=0))
    g = g.loc[g.sum(axis=1).sort_values().index]
    left = np.zeros(len(g))
    for ao in g.columns:
        a2.barh(np.arange(len(g)), g[ao], left=left, height=0.6,
                color=cols.get(ao, GREY), label=ao)
        left = left + g[ao].values
    for i, tot in enumerate(left):
        a2.text(tot + max(left) * 0.02, i, "%d" % tot, va="center", fontsize=6.6)
    a2.set_yticks(np.arange(len(g)))
    a2.set_yticklabels([i.replace("-", "\n") for i in g.index], fontsize=6.2)
    a2.set_xlim(0, max(left) * 1.2)
    a2.set_xlabel("surviving candidates")
    a2.set_title("Where the candidates sit")

    save(fig, "F18_synergy_candidates.png")
    CAPTION["F18_synergy_candidates"] = (
        "Pair and outcome combinations that exceed Bliss independence after false "
        "discovery rate control. Left: the strongest candidates with the report "
        "counts behind each. Right: how the surviving candidates divide across "
        "drug class pairs and outcome axes.")


def update_manifest():
    mp = os.path.join(PROJ, "report", "figure_manifest.csv")
    fm = pd.read_csv(mp, encoding="utf-8-sig") if os.path.exists(mp) else \
        pd.DataFrame(columns=["figure", "file", "caption"])
    fm = fm[~fm.figure.isin(CAPTION)]
    add = [{"figure": k, "file": "report/figures/%s.png" % k, "caption": v}
           for k, v in CAPTION.items()
           if os.path.exists(os.path.join(FIG, "%s.png" % k))]
    pd.concat([fm, pd.DataFrame(add)], ignore_index=True).to_csv(
        mp, index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    print("상승작용 그림을 그린다")
    f17()
    f18()
    update_manifest()
