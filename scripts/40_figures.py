# -*- coding: utf-8 -*-
"""
S8, 그림과 표. 모든 숫자는 data/ 의 CSV 에서 읽는다. 하드코딩하지 않는다.

배치 원칙
  * 같은 결과를 표와 그림으로 두 번 넣지 않는다. 분포와 결과는 그림, 출처와
    검증 장치는 표로 간다.
  * 각 그림은 하나의 주장만 한다. 축 제목에 분모를 적는다 - "비율"이라고만 쓰면
    분모가 무엇인지 사라진다.
  * 관측과 추론을 선 종류로 구분한다(실선/점선).

출력 report/figures/F*.png, report/tables/T*.csv
"""
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
FIG = os.path.join(PROJ, "report", "figures")
TAB = os.path.join(PROJ, "report", "tables")
os.makedirs(FIG, exist_ok=True)
os.makedirs(TAB, exist_ok=True)

plt.rcParams.update({
    "figure.dpi": 200, "savefig.dpi": 2000, "savefig.bbox": "tight",
    "font.size": 8, "axes.titlesize": 9, "axes.labelsize": 8,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.25, "grid.linewidth": 0.5,
    "legend.frameon": False, "legend.fontsize": 7,
})
INK = "#1b1b1b"
ACC = "#2b6cb0"
WARN = "#c53030"
MUTE = "#9aa5b1"
made = []


def short_db(name, width=24):
    """그림 축에 쓸 짧은 DB 이름.

    source_db 이름은 최장 122 자다. 그대로 축에 쓰면 bbox_inches="tight" 가
    그림을 가로로 두 배 가까이 늘려(F1 이 6.3 -> 11.9 in) 문서에 넣을 때
    축소되고, 그만큼 그림 안 글씨가 작아진다. 괄호를 떼고 자른다.
    원본 이름은 자료에 그대로 있고 줄이는 것은 표시뿐이다.
    """
    t = re.sub(r"\s*\([^)]*\)", "", str(name)).strip()
    return t if len(t) <= width else t[:width - 1].rstrip(" ,-") + "\u2026"



def read(n):
    p = os.path.join(DATA, n)
    return pd.read_csv(p, encoding="utf-8-sig", low_memory=False) if os.path.exists(p) else None


def save(fig, name, caption):
    p = os.path.join(FIG, name + ".png")
    fig.savefig(p)
    plt.close(fig)
    made.append({"figure": name, "file": "report/figures/%s.png" % name,
                 "caption": caption})
    print("  %-6s %s" % (name, caption[:84]))


# ───────────────────────────────────────────── F1 근거표 구성
def f1():
    e = read("evidence_table.csv")
    if e is None:
        return
    used = e[e.exclusion_reason.isna() | (e.exclusion_reason == "")]
    t = (used.groupby(["source_db", "evidence_grade"]).size()
         .unstack(fill_value=0).reindex(columns=["A", "B", "C"], fill_value=0))
    t["tot"] = t.sum(axis=1)
    t = t.sort_values("tot").drop(columns="tot")
    fig, ax = plt.subplots(figsize=(6.3, 3.6))
    y = np.arange(len(t))
    H = 0.26
    for k, (g, col, lab) in enumerate(
            [("A", "#1a365d", "A  regulatory determination"),
             ("B", ACC, "B  curated / structured"),
             ("C", "#a3bffa", "C  single measurement or screen")]):
        # 누적이 아니라 나란히 둔다. 로그 축에서는 막대가 축에서 시작해야
        # 길이가 값을 뜻한다.
        ax.barh(y + (1 - k) * H, t[g].values, color=col, label=lab, height=H)
    ax.set_yticks(y)
    ax.set_yticklabels([short_db(i) for i in t.index], fontsize=7.5)
    ax.set_xscale("symlog", linthresh=1)
    ax.set_xlim(left=0)
    ax.set_xlabel("claims in the evidence table (log scale)")
    ax.legend(loc="lower right", fontsize=7.5)
    ax.grid(axis="y", visible=False)
    save(fig, "F1_evidence_composition",
         "Claims per source database, split by evidence grade.")


# ───────────────────────────────────────────── F2 격자 커버리지
def f2():
    sc = read("methods_scores.csv")
    if sc is None:
        return
    tg = read("01_incb_targets.csv")
    ro = sorted(tg[tg.grid_role == "opioid"].requested_name.str.upper().unique())
    rb = sorted(tg[tg.grid_role != "opioid"].requested_name.str.upper().unique())
    piv = (sc.pivot_table(index="opioid", columns="benzodiazepine",
                          values="m4_ror_lo95")
           .reindex(index=ro, columns=rb))
    cnt = (sc.pivot_table(index="opioid", columns="benzodiazepine", values="m4_n")
           .reindex(index=ro, columns=rb))
    fig, ax = plt.subplots(figsize=(6.3, 3.6))
    m = np.log10(piv.values.astype(float))
    im = ax.imshow(m, cmap="YlOrRd", aspect="auto")
    ax.set_xticks(range(len(piv.columns)))
    ax.set_xticklabels([c.title() for c in piv.columns], rotation=55,
                       ha="right", fontsize=7.5)
    ax.set_yticks(range(len(piv.index)))
    ax.set_yticklabels([i.title() for i in piv.index], fontsize=7.5)
    # 점수를 줄 수 없는 셀은 색이 아니라 기호로 표시한다, 흰색은 "0"으로 읽힌다
    for i in range(m.shape[0]):
        for j in range(m.shape[1]):
            if np.isnan(m[i, j]):
                ax.text(j, i, "-", ha="center", va="center", color=MUTE, fontsize=9)
    cb = fig.colorbar(im, ax=ax, pad=0.015)
    cb.set_label("log10 lower 95% bound of ROR")
    ax.grid(False)
    save(fig, "F2_grid_coverage",
         "Which of the 180 pairs carry enough reports to be scored.")


# ───────────────────────────────────────────── F3 M1 민감도
def f3():
    s = read("methods_m1_sensitivity.csv")
    if s is None:
        return
    order = ["A_only", "A_plus_B", "all_grades"]
    s = s.set_index("grade_filter").reindex(order).reset_index()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.3, 2.6))
    lab = ["A only\n(regulatory)", "A + B\n(+ curated)", "A + B + C\n(+ screens)"]
    a1.bar(lab, s.pairs_with_shared_node, color=[MUTE, ACC, WARN], width=0.6)
    for i, v in enumerate(s.pairs_with_shared_node):
        a1.text(i, v + 4, "%d" % v, ha="center", fontsize=8)
    a1.set_ylabel("pairs with >=1 shared gene\n(of 180)")
    a1.set_ylim(0, 195)
    a1.set_title("Scorable pairs")
    a2.bar(lab, s.mean_genes_per_drug, color=[MUTE, ACC, WARN], width=0.6)
    for i, v in enumerate(s.mean_genes_per_drug):
        a2.text(i, v + 1.6, "%.1f" % v, ha="center", fontsize=8)
    a2.set_ylabel("mean genes per substance")
    a2.set_title("Evidence admitted")
    save(fig, "F3_m1_sensitivity",
         "The shared-node count under three evidence inclusion rules.")


# ───────────────────────────────────────────── F4 방법 간 일치도
def f4():
    ag = read("methods_agreement.csv")
    if ag is None:
        return
    # 번호를 쓰면 빠진 번호가 눈에 띄고, 그것을 설명하는 문장이 따라붙는다.
    # 읽는 사람에게 아무 쓸모가 없는 문장이다. 이름만 쓴다.
    PRETTY = {"M1_all_grades": "shared nodes\n(all grades)",
              "M1_A_plus_B": "shared nodes\n(regulatory + curated)",
              "M3": "shared CYP\nsubstrate",
              "M4": "FAERS reporting\nodds ratio",
              "M5": "network\nproximity"}
    names = sorted(set(ag.method_a) | set(ag.method_b))
    M = pd.DataFrame(np.nan, index=names, columns=names, dtype=float)
    for _, r in ag.iterrows():
        if pd.notna(r.kendall_tau_b):
            M.loc[r.method_a, r.method_b] = r.kendall_tau_b
            M.loc[r.method_b, r.method_a] = r.kendall_tau_b
    np.fill_diagonal(M.values, 1.0)
    lab = [PRETTY.get(n, n) for n in names]
    npairs = {}
    for _, r in ag.iterrows():
        npairs[(r.method_a, r.method_b)] = r.n_comparable_pairs
        npairs[(r.method_b, r.method_a)] = r.n_comparable_pairs
    fig, ax = plt.subplots(figsize=(6.0, 4.6))
    im = ax.imshow(M.values, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(names)))
    ax.set_xticklabels(lab, rotation=40, ha="right", fontsize=7)
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels(lab, fontsize=7)
    for i in range(len(names)):
        for j in range(len(names)):
            v = M.values[i, j]
            if np.isnan(v):
                continue
            col = "white" if abs(v) > 0.55 else INK
            ax.text(j, i, "%.2f" % v, ha="center", va="center", fontsize=7.5, color=col)
            n = npairs.get((names[i], names[j]))
            if i != j and n:
                ax.text(j, i + 0.3, "n=%d" % n, ha="center", va="center",
                        fontsize=5.6, color=col, alpha=0.8)
    fig.colorbar(im, ax=ax, pad=0.02).set_label("Kendall tau-b")
    ax.grid(False)
    save(fig, "F4_method_agreement",
         "Kendall tau-b between the method rankings, over pairs both methods can score.")


# ───────────────────────────────────────────── F5 국가 혼란
def f5():
    cc = read("03_faers_country_confounding.csv")
    adj = read("03_faers_ror_country_adjusted.csv")
    if cc is None:
        return
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.3, 2.9),
                                 gridspec_kw={"width_ratios": [1, 1.2], "wspace": 0.42})
    a1.hist(cc.top_country_fraction.dropna(), bins=20, color=ACC, edgecolor="white")
    a1.axvline(0.80, color=WARN, ls="--", lw=1.2)
    a1.text(0.80, a1.get_ylim()[1] * 0.92, " 80%", color=WARN, fontsize=7)
    a1.set_xlabel("share of the pair's reports from its single\nmost frequent reporter country")
    a1.set_ylabel("pairs")
    a1.set_title("Country concentration", fontsize=8.5)

    if adj is not None and adj.adjustable.any():
        d = adj[adj.adjustable & adj.ror_mh.notna()]
        a2.scatter(d.ror_raw_point, d.ror_mh,
                   c=np.where(d.single_country_dominated, WARN, ACC),
                   s=16, alpha=0.85, edgecolor="none")
        lim = [max(1e-2, min(d.ror_raw_point.min(), d.ror_mh.min())) * 0.6,
               max(d.ror_raw_point.max(), d.ror_mh.max()) * 1.6]
        a2.plot(lim, lim, color=MUTE, lw=0.8, ls=":")
        a2.set_xscale("log")
        a2.set_yscale("log")
        a2.set_xlim(lim)
        a2.set_ylim(lim)
        a2.set_xlabel("raw ROR (point estimate)")
        a2.set_ylabel("country-stratified\nMantel-Haenszel ROR")
        a2.legend(handles=[Line2D([], [], marker="o", ls="", color=WARN,
                                  label="single country > 80%"),
                           Line2D([], [], marker="o", ls="", color=ACC,
                                  label="multi-country")], loc="lower right",
                  fontsize=6.8, frameon=False)
        a2.set_title("Raw against country-stratified", fontsize=8.5)
    else:
        a2.axis("off")
        a2.text(0.5, 0.5, "country-adjusted ROR not available",
                ha="center", va="center", color=MUTE)
    save(fig, "F5_country_confounding",
         "Reporter-country concentration, and raw against country-stratified ROR.")


# ───────────────────────────────────────────── F6 개인차
def f6():
    d = read("30_individual_distributions.csv")
    if d is None:
        return
    order = {"sex": ["female", "male", "missing"],
             "age_band": ["0-17", "18-44", "45-64", "65-74", "75+", "missing"],
             "weight_band": ["<50kg", "50-69kg", "70-89kg", "90kg+", "missing"],
             "polypharmacy": ["1", "2-3", "4-6", "7-10", "11+"]}
    titles = {"sex": "Sex", "age_band": "Age band",
              "weight_band": "Body weight", "polypharmacy": "Co-reported drugs"}
    fig, axes = plt.subplots(1, 4, figsize=(6.3, 2.7))
    fig.subplots_adjust(wspace=0.42)
    for ax, (var, lv) in zip(axes, order.items()):
        g = d[d.covariate == var].set_index("level").reindex(lv).dropna(subset=["n_reports"])
        y = g.ao_reported_fraction.values * 100
        lo = (g.ao_reported_fraction - g.wilson_lo95).values * 100
        hi = (g.wilson_hi95 - g.ao_reported_fraction).values * 100
        cols = [MUTE if i == "missing" else ACC for i in g.index]
        ax.bar(range(len(g)), y, yerr=[lo, hi], color=cols, width=0.66,
               error_kw={"lw": 0.8, "capsize": 2, "ecolor": INK})
        ax.set_xticks(range(len(g)))
        ax.set_xticklabels(g.index, rotation=55, ha="right", fontsize=7)
        ax.set_title(titles[var])
        if ax is axes[0]:
            ax.set_ylabel("reports mentioning respiratory\ndepression (% of reports)")
    save(fig, "F6_individual_differences",
         "Share of reports mentioning respiratory depression, by patient covariate. "
         "Grey is the not-recorded level.")


# ───────────────────────────────────────────── F7 정신과 신호 vs 대조군
def f7():
    s = read("31_psych_faers_signals.csv")
    if s is None or "pt_group" not in s.columns:
        return
    ctl = s[s.pt_group == "negative_control"]
    psy = s[s.pt_group == "psychiatric"].sort_values("ror")
    hi = float(ctl.ror.max())
    fig, ax = plt.subplots(figsize=(6.3, 3.4))
    ax.axvspan(float(ctl.ror.min()), hi, color=MUTE, alpha=0.22, zorder=0)
    ax.text(float(np.sqrt(ctl.ror.min() * hi)), len(psy) - 0.3,
            "range spanned by 10 clinically\nunrelated control terms",
            fontsize=6.8, color="#5a6472", ha="center", va="top")
    y = np.arange(len(psy))
    ax.errorbar(psy.ror, y,
                xerr=[psy.ror - psy.ror_lo95, psy.ror_hi95 - psy.ror],
                fmt="o", ms=3.2, lw=0.8, capsize=1.6,
                color=INK, ecolor="#6b7280")
    for i, (_, r) in enumerate(psy.iterrows()):
        if r.ror > hi:
            ax.plot(r.ror, i, "o", ms=5.4, color=WARN, zorder=3)
    ax.axvline(1.0, color=INK, lw=0.8)
    ax.set_yticks(y)
    ax.set_yticklabels([t.title() for t in psy.reaction_pt], fontsize=7)
    ax.set_xscale("log")
    ax.set_xlabel("reporting odds ratio against all of FAERS (log scale)")
    ax.set_ylim(-1.0, len(psy) + 0.6)
    ax.grid(axis="y", visible=False)
    save(fig, "F7_psychiatric_specificity",
         "Psychiatric terms with 95% intervals, against a control-term band.")


# ───────────────────────────────────────────── F8 예측 모델
def f8():
    m = read("32_prediction_metrics.csv")
    i = read("32_prediction_importance.csv")
    if m is None:
        return
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.3, 2.9),
                                 gridspec_kw={"width_ratios": [1, 1.35],
                                              "wspace": 0.52})
    lab = {"B0_report_metadata_only": "report\nmetadata",
           "B1_patient_covariates_only": "patient\ncovariates",
           "M_both": "both"}
    # FAERS 의 원 열 이름은 길어서 옆 패널까지 넘어간다. 뜻은 그대로 두고
    # 읽을 수 있게 줄인다.
    FEAT = {"seriousnesslifethreatening": "serious: life-threatening",
            "seriousnesshospitalization": "serious: hospitalised",
            "seriousnessdeath": "serious: death",
            "seriousnessother": "serious: other",
            "seriousnessdisabling": "serious: disabling",
            "n_reactions": "reactions per report",
            "n_drugs": "drugs per report",
            "is_serious": "serious at all",
            "country_code": "reporter country",
            "patientsex": "sex", "age_years": "age"}
    m = m.set_index("model").reindex(list(lab)).reset_index()
    a1.bar([lab[x] for x in m.model], m.average_precision,
           color=[MUTE, MUTE, ACC], width=0.6)
    a1.tick_params(axis="x", labelsize=7.5)
    a1.axhline(m.test_base_rate.iloc[0], color=WARN, ls="--", lw=1.0)
    # 막대 위가 아니라 왼쪽 여백에 둔다
    a1.text(-0.42, m.test_base_rate.iloc[0], "base rate", color=WARN,
            fontsize=7, va="bottom", ha="left")
    for k, v in enumerate(m.average_precision):
        a1.text(k, v + 0.0022, "%.3f" % v, ha="center", fontsize=7.5)
    a1.set_ylabel("average precision\n(held-out years)")
    a1.set_title("Model variants", fontsize=8.5)
    if i is not None:
        t = i.head(10).iloc[::-1]
        a2.barh([FEAT.get(f, f) for f in t.feature], t.gain_share * 100,
                color=[ACC if g == "patient covariate" else MUTE
                       for g in t.feature_group], height=0.68)
        a2.set_xlabel("share of model gain (%)")
        a2.tick_params(axis="y", labelsize=7.5)
        a2.set_title("Ten largest feature shares",
                     fontsize=9)
        a2.legend(handles=[Line2D([], [], marker="s", ls="", color=ACC,
                                  label="patient covariate"),
                           Line2D([], [], marker="s", ls="", color=MUTE,
                                  label="report metadata")], loc="lower right")
        a2.grid(axis="y", visible=False)
    save(fig, "F8_prediction_baseline",
         "Average precision on held-out later years, against a metadata-only baseline.")


# ───────────────────────────────────────────── 표
def tables():
    man = read("_manifest.csv")
    if man is not None:
        t1 = man[["layer", "file", "source", "n_rows", "record_unit", "key_limitation"]]
        t1 = t1.sort_values(["layer", "file"])
        # T1 은 여기서 쓰지 않는다. build_inputs.py 가 데이터베이스 단위로 만들고
        # report/tables/ 에 직접 쓴다. 두 곳에서 같은 파일을 쓰면, 나중에 돈 쪽이
        # 조용히 덮어쓴다 - 실제로 파일 단위 41행이 데이터베이스 단위 15행을 덮었다.
        # **report/tables/ 에 두지 않는다.** 그 폴더는 보고서가 실제로 싣는
        # 표만 담아야 한다. 스킬은 표를 T1~T5 다섯 개로 선언하는데 이 파일이
        # 여섯 번째로 섞여 있었고, 스킬·설계 어디에도 이 이름이 없었다.
        # 보고서를 재현하는 쪽에서 보면 "선언 다섯, 파일 여섯" 이 된다.
        # 248 행이라 16 쪽 본문에 실을 수도 없다. 근거 자체는 데이터베이스
        # 다양성의 증거라 버리지 않고 experiment/ 로 보낸다.
        prov = os.path.join(PROJ, "experiment", "per_file_provenance.csv")
        os.makedirs(os.path.dirname(prov), exist_ok=True)
        t1.to_csv(prov, index=False, encoding="utf-8-sig")
        print("  (참고)  experiment/per_file_provenance.csv  파일 단위 출처 "
              "%d개 (본문 표 아님)" % len(t1))
    g = read("02_fda_table_guards.csv")
    v = read("_input_validation.csv")
    if g is not None and v is not None:
        rows = [{"check_family": "FDA transcription guard", "check": r.guard,
                 "verdict": r.verdict, "detail": r.detail} for _, r in g.iterrows()]
        fails = v[v.verdict == "FAIL"]
        rows += [{"check_family": "input validation", "check": r.check,
                  "verdict": "FAIL (file excluded)", "detail": "%s: %s"
                  % (r.file, str(r.detail)[:120])} for _, r in fails.iterrows()]
        rows.append({"check_family": "input validation",
                     "check": "all other checks",
                     "verdict": "ok",
                     "detail": "%d checks over %d files passed"
                               % (len(v) - len(fails), v.file.nunique())})
        pd.DataFrame(rows).to_csv(os.path.join(TAB, "T2_verification.csv"),
                                  index=False, encoding="utf-8-sig")
        print("  T2     verification devices and what they caught (%d rows)" % len(rows))


def main():
    print("그림")
    for fn in (f1, f2, f3, f4, f5, f6, f7, f8):
        try:
            fn()
        except Exception as ex:
            print("  !! %s 실패: %r" % (fn.__name__, ex))
    print("\n표")
    tables()
    # 41_data_figures.py 가 같은 파일에 F9.. 행을 넣는다. 통째로 쓰면
    # 나중에 도는 쪽이 앞의 것을 조용히 지운다. 41 은 이미 자기 행만
    # 갈아끼우게 고쳤는데 여기만 그대로였다. 남의 행은 보존한다.
    mp = os.path.join(PROJ, "report", "figure_manifest.csv")
    mine = {r["figure"] for r in made}
    rows = pd.DataFrame(made)
    if os.path.exists(mp):
        old = pd.read_csv(mp, encoding="utf-8-sig")
        keep = old[~old.figure.isin(mine)]
        if len(keep):
            rows = pd.concat([rows, keep], ignore_index=True)
    rows.to_csv(mp, index=False, encoding="utf-8-sig")
    print("\n그림 %d개 / report/figures" % len(made))


if __name__ == "__main__":
    main()
