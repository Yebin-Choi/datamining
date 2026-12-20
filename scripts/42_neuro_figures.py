# -*- coding: utf-8 -*-
"""신경독성 자료 그림. F15 부터.

40_figures.py 가 분석 결과, 41_data_figures.py 가 자료 자체를 그린다면
이쪽은 신경 기전 축을 그린다.

33_neuro_mechanism.py 가 고쳐지면서 이 스크립트가 읽던 열이 사라졌다
(cov.pct_active, pot.n). 열 이름만 갈아끼우면 되는 문제가 아니었다.
없어진 열은 **계열 단위로 뭉뚱그린 값**이었고, 그걸 뭉뚱그리면 안 된다는 것이
33 을 고친 이유였기 때문이다. 그래서 그림도 다시 설계했다.

  F15 오른쪽: 예전에는 계열별 활성 농도를 한 상자그림에 모았다. 계열마다
    측정된 표적이 다르므로 그 분포는 물질의 역가가 아니라 어떤 표적이
    측정되었는지를 비췄다. 지금은 **표적별로** 사분위를 그린다.
  F16 오른쪽: 예전에는 활성 비율 하나만 그렸다. 지금은 전체 분석에서의 비율과
    세 계열이 **모두** 검사된 공통 분석에서의 비율을 나란히 그린다. 이 둘이
    크게 다르다는 것이 이 그림의 요점이다.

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
CLS = {"opioid": TEAL, "benzodiazepine": PURP, "sedative": ORNG}
ORDER = ["opioid", "benzodiazepine", "sedative"]

CAPTION = {}


def rd(name, **kw):
    return pd.read_csv(os.path.join(DATA, name), encoding="utf-8-sig", **kw)


def save(fig, name):
    fig.savefig(os.path.join(FIG, name))
    plt.close(fig)
    print("   %s" % name)


# ------------------------------------------------- F15 표적 중첩과 표적별 역가
def f15_neuro_mechanism():
    """왼쪽은 어느 계열끼리 같은 신경 표적에 걸리는가, 오른쪽은 표적별 역가.

    오른쪽을 계열로 묶지 않는 이유: 벤조디아제핀은 GABA-A 소단위에서,
    오피오이드는 오피오이드 수용체에서 측정됐다. 두 분포를 한 축에 겹치면
    역가 차이처럼 보이지만 실제로는 측정된 표적이 다른 것이다.
    """
    ov = rd("33_neuro_target_overlap.csv")
    pot = rd("33_neuro_potency.csv")

    fig, (a1, a2) = plt.subplots(
        1, 2, figsize=(6.6, 3.2),
        gridspec_kw={"wspace": 0.52, "width_ratios": [1, 1.25]})

    # ── 왼쪽: 측정된 표적 중첩 ───────────────────────────────────────────
    p = ov[(ov.class_a != "all three") & ov.n_shared.notna()].copy()
    p["lab"] = [("%s\n%s" % (r.class_a, r.class_b)) for _, r in p.iterrows()]
    p = p.sort_values("n_shared")
    # 근거가 물질 1종뿐인 쌍은 색을 빼서 "셀 수는 있으나 받치지 못한다" 를 표시
    cols = [ORNG if s >= 2 else GREY for s in p.narrowest_support.fillna(0)]
    bars = a1.barh(p.lab, p.n_shared, color=cols, height=0.58)
    xmax = max(p.n_shared) if len(p) else 1
    for b, n, j, s in zip(bars, p.n_shared, p.jaccard, p.narrowest_support):
        a1.text(b.get_width() + xmax * 0.04, b.get_y() + b.get_height() / 2,
                "%d   J=%.2f" % (n, j), va="center", fontsize=7.2)
        a1.text(b.get_width() + xmax * 0.04,
                b.get_y() + b.get_height() / 2 - 0.30,
                "substances behind it: %d" % int(s), va="center",
                fontsize=6.3, color=GREY)
    a1.set_xlim(0, xmax * 1.75)
    a1.set_xlabel("shared neuro targets (genes)")
    a1.set_title("Measured target overlap")
    a1.tick_params(axis="y", labelsize=7.2)

    # ── 오른쪽: 표적별 역가. 계열로 묶지 않는다 ─────────────────────────
    q = pot[pot.comparable_within_target & (pot.measure == "Ki")].copy()
    q = q.sort_values(["grid_class", "median"])
    y = np.arange(len(q))
    for i, (_, r) in enumerate(q.iterrows()):
        c = CLS.get(r.grid_class, GREY)
        a2.plot([r.q1, r.q3], [i, i], color=c, lw=2.2, alpha=0.55,
                solid_capstyle="butt")
        a2.plot([r["median"]], [i], "o", color=c, ms=4.2, zorder=3)
    a2.set_yticks(y)
    a2.set_yticklabels(q.target_symbol, fontsize=6.6)
    a2.set_ylim(-0.8, len(q) - 0.2)
    a2.set_xscale("log")
    a2.set_xlabel("Ki (uM, log). Dot = median, bar = IQR")
    a2.set_title("Potency per target, not pooled")
    for i, (_, r) in enumerate(q.iterrows()):
        a2.text(1.005, i, "n=%d" % int(r.n_values),
                transform=a2.get_yaxis_transform(), va="center",
                fontsize=5.9, color=GREY)
    handles = [plt.Line2D([], [], color=CLS[c], lw=2.6, label=c)
               for c in ORDER if (q.grid_class == c).any()]
    a2.legend(handles=handles, fontsize=6.6, loc="lower right",
              frameon=False, handlelength=1.4)

    save(fig, "F15_neuro_mechanism.png")
    CAPTION["F15_neuro_mechanism"] = (
        "Left: neuro targets measured for more than one drug class, with the Jaccard "
        "index and the number of substances the overlap rests on. Grey marks an "
        "overlap carried by a single substance. Right: binding affinity per target. "
        "Affinities are never pooled across classes, because each class was measured "
        "at different targets.")
    return len(q), int(ov[ov.class_a == "all three"].n_shared.iloc[0])


# ------------------------------------------------- F16 분석 편중
def f16_assay_bias():
    """활성 비율을 계열 비교에 쓰면 안 되는 이유를 숫자 두 벌로 못 박는다.

    왼쪽은 각 계열이 무엇을 검사받았는지, 오른쪽은 같은 활성 비율을 두 범위에서
    잰 것이다. 전체 범위에서는 계열 차이가 커 보이지만, 세 계열이 모두 검사된
    공통 분석으로 좁히면 그 차이가 사라진다. 비율이 재던 것은 신경활성이 아니라
    표적 선택이었다.
    """
    cov = rd("33_neuro_assay_coverage.csv")
    cov = cov.set_index("grid_class").loc[
        [c for c in ORDER if c in set(cov.grid_class)]]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.6, 2.7),
                                 gridspec_kw={"wspace": 0.42,
                                              "width_ratios": [1, 1.3]})
    x = np.arange(len(cov))

    # ── 왼쪽: 무엇이 검사되었나 ─────────────────────────────────────────
    a1.bar(x, cov.n_assays_all, color=[CLS[c] for c in cov.index], width=0.52)
    a1.bar(x, cov.n_assays_shared, color="white", width=0.52,
           edgecolor=[CLS[c] for c in cov.index], hatch="///", lw=0.8)
    # 막대 위 두 줄짜리 주석은 막대보다 넓어서 축 밖으로 잘리거나 옆 막대를
    # 침범한다. 물질 수는 눈금 이름으로 내리고 막대 위에는 숫자 하나만 둔다.
    for i, (n, ns) in enumerate(zip(cov.n_assays_all, cov.n_assays_shared)):
        a1.text(i, n + cov.n_assays_all.max() * 0.025, "%d" % n,
                ha="center", va="bottom", fontsize=7.4)
        a1.text(i, ns + cov.n_assays_all.max() * 0.025, "%d" % ns,
                ha="center", va="bottom", fontsize=6.4, color="#4a4a4a")
    a1.set_xticks(x)
    # 눈금 이름 두 번째 줄이 옆 칸과 맞붙지 않도록 짧게 쓴다.
    a1.set_xticklabels(["%s\n(%d subs.)" % (c, s)
                        for c, s in zip(cov.index, cov.n_substances_all)],
                       fontsize=6.8)
    a1.set_ylim(0, cov.n_assays_all.max() * 1.45)
    a1.set_ylabel("distinct assays")
    a1.set_title("What was screened")
    a1.legend(handles=[
        plt.Rectangle((0, 0), 1, 1, fc=GREY, label="all assays"),
        plt.Rectangle((0, 0), 1, 1, fc="white", ec=GREY, hatch="///",
                      label="assays common to all three")],
        fontsize=6.3, loc="upper right", frameon=False,
        bbox_to_anchor=(1.0, 1.02))

    # ── 오른쪽: 같은 비율, 두 범위 ──────────────────────────────────────
    w = 0.34
    a2.bar(x - w / 2, cov.pct_active_all, width=w, color=GREY, alpha=0.55,
           label="all assays")
    lo = (cov.pct_active_shared - cov.ci_low_shared).clip(lower=0)
    hi = (cov.ci_high_shared - cov.pct_active_shared).clip(lower=0)
    a2.bar(x + w / 2, cov.pct_active_shared, width=w,
           color=[CLS[c] for c in cov.index],
           yerr=[lo, hi], capsize=2.5, error_kw={"lw": 0.9, "ecolor": "#1b1b1b"})
    for i, (va, vs, hic, ok) in enumerate(zip(cov.pct_active_all,
                                             cov.pct_active_shared,
                                             cov.ci_high_shared,
                                             cov.comparable)):
        a2.text(i - w / 2, va + 2.5, "%.0f%%" % va, ha="center", fontsize=6.8,
                color="#4a4a4a")
        # 값 글자는 막대가 아니라 신뢰구간 위끝 위에 올린다. 그러지 않으면
        # 0% 막대에서 글자가 오차막대 위에 겹쳐 앉는다.
        top = max(vs, hic)
        a2.text(i + w / 2, top + 3.0, "%.1f%%" % vs, ha="center", fontsize=6.8)
        if not ok:
            a2.text(i + w / 2, top + 10.5, "too few\nto compare", ha="center",
                    fontsize=5.9, color=ORNG, linespacing=1.15)
    a2.set_xticks(x)
    a2.set_xticklabels(cov.index, fontsize=7.0)
    a2.set_ylim(0, 126)
    a2.set_ylabel("share scored Active (%)")
    a2.set_title("The same share, measured two ways")
    a2.legend(handles=[
        plt.Rectangle((0, 0), 1, 1, fc=GREY, alpha=0.55, label="all assays"),
        plt.Rectangle((0, 0), 1, 1, fc="#1b1b1b",
                      label="common assays only (colour = class)")],
        fontsize=6.3, loc="upper right", frameon=False, ncol=1)

    save(fig, "F16_assay_bias.png")
    CAPTION["F16_assay_bias"] = (
        "Left: how many distinct neuro assays each class was screened in, and how "
        "many of those assays all three classes share. Right: the share scored "
        "Active over all assays, next to the share over the common assays only, with "
        "95 percent intervals. The large class differences in the first measure "
        "disappear in the second, so the share reflects which targets were chosen "
        "for screening rather than neuroactivity.")
    return int(cov.n_assays_all.sum()), int(cov.n_assays_shared.max())


def update_manifest():
    """자기 행만 갈아끼운다. 40 과 41 의 행은 건드리지 않는다 (#91)."""
    mp = os.path.join(PROJ, "report", "figure_manifest.csv")
    fm = pd.read_csv(mp, encoding="utf-8-sig") if os.path.exists(mp) else \
        pd.DataFrame(columns=["figure", "file", "caption"])
    fm = fm[~fm.figure.isin(CAPTION)]
    add = [{"figure": k, "file": "report/figures/%s.png" % k, "caption": v}
           for k, v in CAPTION.items()
           if os.path.exists(os.path.join(FIG, "%s.png" % k))]
    miss = sorted(set(CAPTION) - {r["figure"] for r in add})
    if miss:
        raise SystemExit("그림이 없는데 매니페스트에 넣으려 했다: %s" % miss)
    pd.concat([fm, pd.DataFrame(add)], ignore_index=True).to_csv(
        mp, index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    print("신경독성 그림을 그린다")
    ntarget, three = f15_neuro_mechanism()
    nall, nshared = f16_assay_bias()
    update_manifest()
    print("\n요약")
    print("  F15 표적별 비교 가능한 Ki 행 %d개, 세 계열 공통 표적 %d개"
          % (ntarget, three))
    print("  F16 전체 신경 분석 %d종, 세 계열 공통 분석 %d종" % (nall, nshared))
