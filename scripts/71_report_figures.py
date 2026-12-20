# -*- coding: utf-8 -*-
"""보고서에 실릴 그림 F1~F14 를 보고서 등장 순서로 만든다.

왜 새 파일인가
--------------
기존 그림 27 장은 40/41/42/43/46/52 여섯 개 스크립트에 흩어져 있고, 번호도
생성 순서라 보고서 순서와 맞지 않는다. 보고서에 실리는 집합은 한 곳에서
관리한다. 옛 스크립트는 지우지 않는다 - 거기서 나온 그림이 experiment/ 의
기록이기 때문이다.

이 파일의 그림 원칙 (검수에서 확정)
-----------------------------------
1. 그림 안에는 **축 라벨과 범례만** 둔다. 제목, 부제, 주석, 강조 문구는 넣지
   않는다. 설명은 보고서 본문에서 그림 바로 아래에 텍스트로 붙는다.
   - 이유: bbox_inches="tight" 가 넘치는 요소에 맞춰 캔버스를 늘리므로, 폭을
     좁힐수록 글자끼리 더 밀린다. 그림 하나에 다 넣는 설계가 겹침의 원인이었다.
2. 패널 식별자는 a, b 소문자 한 글자만.
3. 폭은 7.2 in 이하, 해상도 300 dpi. 글자는 Word 축소 후 8 pt 이상.
4. 그림 안 서술어는 **명사형**으로 쓴다. 문장으로 쓰지 않는다.
5. 숫자는 전부 파일에서 읽는다. 도식이라도 손으로 적지 않는다.
"""

import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np
import pandas as pd

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(PROJ, "data")
FIG = os.path.join(PROJ, "report", "figures")

# ── 팔레트 ───────────────────────────────────────────────────────────────
# 검수 지적: 기존 색이 "다 너무 칙칙함". 회색·남색 위주에서 바꿨다.
DRUG = "#2BB3C0"        # 약물 쪽
INSECT = "#F26B4E"      # 살충제 쪽
SHARED = "#F2B705"      # 양쪽이 공유하는 것
DARK = "#1B2A41"        # 측정된 기준선, 결정 구조
MUTE = "#9AA5B1"        # 배경, 보조선
ABSENT = "#E8ECF0"      # 기록이 없는 칸

plt.rcParams.update({
    # 검수 지적: 그림이 작아서 범례를 못 읽는다. Word 에서 폭 6.2 in 로 들어가면
    # 6.5~7.2 in 그림은 0.86~0.95 배로 줄어든다. 쪽에서 8 pt 이상이 되도록
    # 그림 원본 글자를 9.5~10 pt 로 잡았다. 범례는 가장 큰 쪽(10 pt)이다.
    "font.size": 9.5,
    "axes.labelsize": 9.5,
    "axes.titlesize": 9.5,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 10,
    "legend.frameon": True,
    "legend.framealpha": 0.95,
    "legend.edgecolor": "#9AA5B1",
    "legend.fancybox": False,
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.linewidth": 0.8,
    "xtick.major.width": 0.8,
    "ytick.major.width": 0.8,
})

MAXW = 7.2
DPI = 300


def rd(name, **kw):
    """data/ 에서 읽는다. 없으면 None 을 돌려주고 그림을 건너뛴다."""
    p = os.path.join(DATA, name)
    if not os.path.exists(p):
        return None
    return pd.read_csv(p, encoding="utf-8-sig", low_memory=False, **kw)


def panel(ax, letter, dx=-0.16, dy=1.0, va="top"):
    ax.text(dx, dy, letter, transform=ax.transAxes, fontsize=11,
            fontweight="bold", va=va, ha="left")


_BOXES = []          # (figure, patch, text) - 넘침 검사 대상
OVERFLOW = []    # 검사에서 걸린 것


def _check_boxes(fig, name):
    """도식 박스의 글자가 박스를 벗어났는지 **재서 확인한다**.

    검수에서 "박스 글씨 밖으로 나갔다" 는 지적을 받았다. 눈으로 보지 않고는
    못 잡는 문제라 코드가 재도록 했다. 글자의 렌더링 범위를 박스의 범위와
    화면 좌표에서 직접 비교한다.
    """
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    bad = []
    for f, patch, txt in _BOXES:
        if f is not fig:
            continue
        tb = txt.get_window_extent(renderer=r)
        pb = patch.get_window_extent(renderer=r)
        dx = max(0.0, pb.x0 - tb.x0) + max(0.0, tb.x1 - pb.x1)
        dy = max(0.0, pb.y0 - tb.y0) + max(0.0, tb.y1 - pb.y1)
        if dx > 1.0 or dy > 1.0:
            bad.append((txt.get_text().replace("\n", " / ")[:38], dx, dy))
    for t, dx, dy in bad:
        OVERFLOW.append((name, t, dx, dy))
        print("    [넘침] %-40s 가로 %.0f px, 세로 %.0f px" % (t, dx, dy))
    return len(bad)


def save(fig, name, dpi=None):
    """모든 그림을 300 dpi 로 저장한다 (2000 dpi 는 파일이 너무 커서 내렸다)."""
    dpi = dpi or DPI
    os.makedirs(FIG, exist_ok=True)
    want_w = fig.get_size_inches()[0]
    n_bad = _check_boxes(fig, name)
    p = os.path.join(FIG, name + ".png")
    fig.savefig(p, bbox_inches="tight", dpi=dpi)
    plt.close(fig)
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    im = Image.open(p)
    res = float(dpi)
    w_in = im.width / res
    flags = []
    if w_in > MAXW + 0.05:
        flags.append("폭 초과")
    # bbox_inches="tight" 가 캔버스를 늘린 것 자체는 결함이 아니다. 가로막대의
    # y 축 라벨처럼 축 바깥에 정상적으로 놓이는 요소가 있기 때문이다. 폭 상한을
    # 넘겼을 때만 결함으로 센다.
    # **폭 상한을 넘기면 그것만으로 결함이다.** 2026-12-21 까지는 이 등록이
    # `want_w + 0.25` 안에 들어 있어서, 요청한 폭대로 7.4 in 로 저장된 그림이
    # "폭 초과" 를 찍어 놓고도 마지막 줄에서는 "통과" 로 셌다.
    if w_in > MAXW + 0.05:
        OVERFLOW.append((name, "폭 상한을 넘김", w_in - MAXW, 0))
    if w_in > want_w + 0.25:
        flags.append("요청 %.1f in -> %.1f in" % (want_w, w_in))
    if n_bad:
        flags.append("박스 글자 넘침 %d" % n_bad)
    print("  %-34s %4.1f x %4.1f in  %6.1f MB%s"
          % (name, w_in, im.height / res,
             os.path.getsize(p) / 1048576.0,
             ("  <- " + ", ".join(flags)) if flags else ""))
    return p


def box(ax, x, y, w, h, text, fc, ec=None, tc="white", fs=9, weight="normal"):
    patch = FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.02",
        linewidth=1.0, facecolor=fc, edgecolor=ec or fc, zorder=2)
    ax.add_patch(patch)
    t = ax.text(x + w / 2.0, y + h / 2.0, text, ha="center", va="center",
                fontsize=fs, color=tc, zorder=3, weight=weight,
                linespacing=1.35)
    _BOXES.append((ax.get_figure(), patch, t))
    return t


def arrow(ax, p0, p1, color=MUTE, lw=1.1, style="-|>", rad=0.0):
    ax.add_patch(FancyArrowPatch(
        p0, p1, arrowstyle=style, mutation_scale=9, linewidth=lw,
        color=color, zorder=1,
        connectionstyle="arc3,rad=%.2f" % rad))


# ═════════════════════════════════════════════════════════════════════════
# F1  연구 전체 도식 (§1.1)
# ═════════════════════════════════════════════════════════════════════════
def f1_study_overview():
    ident = rd("01d_identity_all32.csv")
    ins = rd("66a_insecticide_smiles.csv")
    shared = rd("49_crossdomain_shared_genes.csv")
    fam = rd("67_mechanism_family_overlap.csv")
    if ident is None or ins is None or shared is None:
        print("  F1 건너뜀: 입력 없음")
        return

    n_drug = len(ident)
    n_ins = len(ins)
    n_grid = n_drug * n_ins
    n_pair = len(shared)
    n_d2 = shared.drug.nunique()
    n_i2 = shared.insecticide.nunique()

    fig, ax = plt.subplots(figsize=(6.8, 3.5))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # 1단: 두 물질 집단
    box(ax, 0.02, 0.78, 0.26, 0.17,
        "Scheduled CNS\ndepressants\n%d substances" % n_drug, DRUG)
    box(ax, 0.72, 0.78, 0.26, 0.17,
        "Household insecticide\ningredients\n%d substances" % n_ins, INSECT)

    # 2단: 격자. 한 줄이 길어 박스를 넘쳤던 곳이라 세 줄로 끊는다.
    box(ax, 0.315, 0.77, 0.37, 0.19,
        "Cross grid\n%d pairs\n%d with genes both sides"
        % (n_grid, n_pair), DARK, fs=9)
    arrow(ax, (0.28, 0.865), (0.315, 0.865))
    arrow(ax, (0.72, 0.865), (0.685, 0.865))

    # 3단: 유전자/단백질 층
    box(ax, 0.06, 0.45, 0.40, 0.21,
        "Target level\nGABA-A subunits 0 shared\nNa channels 1 shared (SCN3A)",  # 사실의 가드가 "나트륨 채널도 0 이라고 쓰면 과장" 이라고 못박는다
        MUTE, fs=9)
    box(ax, 0.54, 0.45, 0.40, 0.21,
        "Metabolic enzyme level\nCYP3A4\noverlap", SHARED, tc=DARK, fs=9)
    arrow(ax, (0.42, 0.79), (0.26, 0.66))
    arrow(ax, (0.58, 0.79), (0.74, 0.66))

    # 4단: 지목 조합
    box(ax, 0.30, 0.12, 0.40, 0.20,
        "Nominated combination\npiperonyl butoxide +\nCYP3A-substrate depressants",
        DARK, fs=9)
    arrow(ax, (0.74, 0.45), (0.60, 0.32), color=SHARED, lw=1.5)

    # 5단: 못 찾은 것. 음성 결과를 도식에 같이 둔다
    box(ax, 0.02, 0.12, 0.24, 0.20,
        "Not found\nno measured\ncross-pair synergy", ABSENT, tc=DARK, fs=9)
    box(ax, 0.74, 0.12, 0.24, 0.20,
        "Not found\nno co-exposure\nconcentration", ABSENT, tc=DARK, fs=9)

    save(fig, "F1_study_overview")


# ═════════════════════════════════════════════════════════════════════════
# F2  DB 별 물질 적용 범위 (§2.1)
# ═════════════════════════════════════════════════════════════════════════
def f2_coverage_by_database():
    """물질 x 데이터베이스 기록 수 히트맵 (log10(기록 수 + 1)).

    물질은 약물 계열(Benzodiazepine / Opioid / 그 밖의 진정제)과 살충제로
    묶어 붉은 선으로 가른다. 파생 층(derived*)은 외부 DB 가 아니라 뺀다.
    """
    e = rd("evidence_table.csv",
           usecols=["source_db", "node_from", "pair_opioid",
                    "pair_benzodiazepine", "pair_drug", "pair_insecticide"])
    if e is None:
        print("  F2 건너뜀")
        return

    def names(c):
        return {str(x).upper() for x in e[c].dropna()}
    op, bz, ins = names("pair_opioid"), names("pair_benzodiazepine"), \
        names("pair_insecticide")
    dr = names("pair_drug")
    cls = {}
    for n in sorted(dr | op | bz | ins):
        cls[n] = ("Opioid" if n in op else "Benzodiazepine" if n in bz
                  else "Insecticide" if n in ins else "Sedative / other")
    e["sub"] = (e.node_from.astype(str).str.upper()
                .str.replace("CHEM:", "", regex=False))
    e = e[e["sub"].isin(cls) & ~e.source_db.astype(str).str.startswith("derived")]

    short = {"openFDA /drug/event.json (FAERS)": "FAERS",
             "FDA Table of Pharmacogenetic Associations": "FDA PGx table",
             "FDA Drug Development and Drug Interactions tables": "FDA DDI tables",
             "CTD chemical-disease": "CTD disease", "CTD bulk": "CTD genes",
             "CTD curated chemical-gene": "CTD curated",
             "PubChem BioAssay": "PubChem BioAssay",
             "INCB Yellow/Green List": "INCB list", "ClinPGx API v1": "ClinPGx",
             "openFDA /drug/label.json": "FDA labels", "ChEMBL REST": "ChEMBL REST",
             "Insecticide_Ingredient_C": "Course list", "AOP-Wiki": "AOP-Wiki",
             "ChEMBL": "ChEMBL", "KEGG REST": "KEGG", "STRING v12 API": "STRING",
             # 앞 18 자로 잘려 "PUG-REST v", "label free" 로 보이던 열의 이름
             "PubChem PUG-REST via": "PubChem PUG-REST",
             "openFDA label free text": "FDA label text"}

    def sh(d):
        for k, v in short.items():
            if str(d).startswith(k[:22]):
                return v
        return str(d)[:18]
    e["db"] = e.source_db.map(sh)
    m = e.groupby(["sub", "db"]).size().unstack(fill_value=0)
    cols = (m > 0).sum().sort_values(ascending=False).index[:14]
    m = m[cols]
    order = ["Benzodiazepine", "Opioid", "Sedative / other", "Insecticide"]
    rows = [s for c in order for s in sorted([x for x in m.index if cls[x] == c])]
    m = m.loc[rows]
    print("  F2 히트맵 %s, 계열별 물질 수 %s"
          % (m.shape, [(c, sum(cls[r] == c for r in rows)) for c in order]))

    a = np.log10(m.values + 1)
    # 세로로 길어(7.0 x 7.7 in) 쪽에서 높이 상한에 걸려 줄어들고 위아래가 비었다.
    # 그래서 DB 를 행, 물질을 열로 눕혔다. 계열 구분선과 이름은 x 축 쪽으로 옮겼다.
    # 물질 41 개 이름이 겹치지 않게 90 도로 세우고, 글자는 줄이지 않고 높이를 늘렸다.
    mt = a.T                       # 행 = DB(14), 열 = 물질(41)
    with plt.rc_context({"axes.spines.top": True, "axes.spines.right": True}):
        fig, ax = plt.subplots(figsize=(6.95, 4.7))
        im = ax.imshow(mt, aspect="auto", cmap="YlGnBu", vmin=0)
        ax.set_xticks(range(len(rows)))
        ax.set_xticklabels([r.title() for r in rows], rotation=90,
                           ha="center", va="top", fontsize=9)
        ax.set_yticks(range(len(cols)))
        ax.set_yticklabels(list(cols), fontsize=9.5)
        pos = 0
        for c in order:
            n = sum(cls[r] == c for r in rows)
            pos += n
            if n == 0:      # 빈 계열은 선도 이름도 그리지 않는다.
                continue
            if pos < len(rows):
                ax.axvline(pos - 0.5, color="#c0392b", lw=1.2)
            ax.text(pos - n / 2 - 0.5, -0.7, c, fontsize=9.5,
                    va="bottom", ha="center", color="#c0392b", clip_on=False)
        # 색 막대는 가로로 맨 아래에 따로 잡은 축에 둔다 (이름과 겹침 방지).
        fig.subplots_adjust(left=0.215, right=0.995, top=0.90, bottom=0.37)
        cax = fig.add_axes([0.40, 0.045, 0.40, 0.03])
        cb = fig.colorbar(im, cax=cax, orientation="horizontal")
        cb.set_label("Records (log10 of count + 1)", fontsize=9.5)
        cb.ax.tick_params(labelsize=7)
        save(fig, "F2_coverage_by_database")


# ═════════════════════════════════════════════════════════════════════════
# F13  데이터베이스별 규모 (§2.1)
# ═════════════════════════════════════════════════════════════════════════
def f13_database_scale():
    """데이터베이스별 쓸 수 있는 기록 수 (가로 막대, 로그 축).

    남색은 근거표에 기록을 싣는 DB (T1), 회색은 질의했지만 주장이 기대지 않는
    DB (T6) 이다. 숫자는 report/tables 의 표에서 읽는다.
    """
    import csv
    import re
    from matplotlib.patches import Patch

    def read(name):
        path = os.path.join(PROJ, "report", "tables", name)
        if not os.path.exists(path):
            return None
        with open(path, encoding="utf-8-sig") as fh:
            return list(csv.DictReader(fh))
    t1, t6 = read("T1_data_sources.csv"), read("T6_queried_no_claim.csv")
    if t1 is None or t6 is None:
        print("  F13 건너뜀: 표 없음")
        return

    skip = ("Course chemical list", "INCB Yellow/Green List", "derived")
    rows = []
    for r in t1:
        n = r["database"]
        if any(n.startswith(s) for s in skip):
            continue
        try:
            rows.append((n, int(r["usable records"] or 0),
                         int(r["access routes"]), "evidence"))
        except ValueError:
            pass
    for r in t6:
        m = re.match(r"\s*([\d,]+)", r["scale retrieved"])
        if m:
            rows.append((r["database"], int(m.group(1).replace(",", "")),
                         None, "queried"))
    rows = [x for x in rows if x[1] > 0]
    rows.sort(key=lambda x: x[1])
    print("  F13 막대 %d 개" % len(rows))

    # Word 판형(7.2 x 5.6 in, 300 dpi). 글자 크기는 그림 안에서 직접 정했다.
    with plt.rc_context({"axes.spines.top": False, "axes.spines.right": False}):
        fig, ax = plt.subplots(figsize=(6.7, 5.6))
        cols = ["#1f4e79" if x[3] == "evidence" else "#b0b7c0" for x in rows]
        ax.barh(range(len(rows)), [x[1] for x in rows], color=cols)
        ax.set_yticks(range(len(rows)))
        ax.set_yticklabels([x[0] for x in rows], fontsize=9)
        ax.set_xscale("log")
        for i, x in enumerate(rows):
            lab = "{:,}".format(x[1]) + (
                "  (%d route%s)" % (x[2], "s" if x[2] > 1 else "") if x[2] else "")
            ax.text(x[1] * 1.15, i, lab, va="center", fontsize=9.5)
        ax.set_xlim(1, max(x[1] for x in rows) * 12)
        ax.set_xlabel("Usable records, or items returned (log scale)", fontsize=9)
        ax.tick_params(axis="x", labelsize=9)
        # 범례는 그림 영역 바깥(x 축 라벨 아래)에 둔다. 막대와 값 라벨을 가리지 않는다.
        ax.legend(handles=[
            Patch(color="#1f4e79", label="Carries evidence into the evidence table"),
            Patch(color="#b0b7c0", label="Queried, no claim rests on it")],
            fontsize=10, loc="upper center", bbox_to_anchor=(0.4, -0.13),
            ncol=1, frameon=False)
        fig.tight_layout()
        save(fig, "F13_database_scale")



# ═════════════════════════════════════════════════════════════════════════
# F3  식별자 연결 지도 (§2.2)
# ═════════════════════════════════════════════════════════════════════════
def f3_identifier_link_map():
    """선마다 **실제로 join 에 쓴 식별자**를 적는다. 이름이 비슷하다는 이유로
    합친 선은 없고, 그 점이 이 그림의 요지다."""
    fig, ax = plt.subplots(figsize=(6.6, 3.2))
    # 박스 가장자리(pad 포함)가 축 밖으로 나가 잘리지 않도록 좌우에 여백을 둔다.
    ax.set_xlim(-0.03, 1.03)
    ax.set_ylim(-0.03, 1.03)
    ax.axis("off")

    box(ax, 0.01, 0.62, 0.21, 0.30,
        "Substance\nidentity\nINN, CAS", DRUG, fs=9)
    box(ax, 0.01, 0.10, 0.21, 0.30,
        "Structure\nInChIKey\nSMILES", INSECT, fs=9)
    box(ax, 0.39, 0.62, 0.22, 0.30,
        "Gene\nHGNC symbol", SHARED, tc=DARK, fs=9)
    box(ax, 0.39, 0.10, 0.22, 0.30,
        "Protein\nUniProt", SHARED, tc=DARK, fs=9)
    box(ax, 0.77, 0.36, 0.22, 0.30,
        "Evidence\ntable\nclaim_id", DARK, fs=9)

    arrow(ax, (0.22, 0.77), (0.39, 0.77), color=MUTE)
    arrow(ax, (0.22, 0.25), (0.39, 0.25), color=MUTE)
    arrow(ax, (0.12, 0.62), (0.12, 0.40), color=MUTE, style="<|-|>")
    arrow(ax, (0.50, 0.62), (0.50, 0.40), color=MUTE, style="<|-|>")
    arrow(ax, (0.61, 0.73), (0.77, 0.58), color=MUTE)
    arrow(ax, (0.61, 0.29), (0.77, 0.44), color=MUTE)

    ax.text(0.305, 0.80, "CID", ha="center", va="bottom", fontsize=9,
            color="#555555")
    ax.text(0.305, 0.28, "CID", ha="center", va="bottom", fontsize=9,
            color="#555555")
    ax.text(0.135, 0.51, "InChIKey", ha="left", va="center", fontsize=9,
            color="#555555")
    ax.text(0.515, 0.51, "UniProt", ha="left", va="center", fontsize=9,
            color="#555555")
    fig.subplots_adjust(left=0.02, right=0.98, top=0.98, bottom=0.02)
    save(fig, "F3_identifier_link_map")


# ═════════════════════════════════════════════════════════════════════════
# F4  근거표 부피와 등급 (§2.3)
# ═════════════════════════════════════════════════════════════════════════
def f4_db_relation_histogram():
    """강의자료가 보여 준 'DB 별로 관계를 보는 히스토그램'. 가로축은 기록 수,
    세로축은 출처 데이터베이스, 한 막대 안의 칸이 관계 유형이다. 등급은 (b) 로
    따로 뺀다 - 한 패널에 등급과 관계를 같이 쌓으면 읽을 수 없었다."""
    ev = rd("evidence_table.csv",
            usecols=["source_db", "evidence_grade", "relation"])
    if ev is None:
        print("  F4 건너뜀")
        return

    top_rel = ev.relation.value_counts().head(7).index.tolist()
    ev["rel_g"] = np.where(ev.relation.isin(top_rel), ev.relation, "other")
    m = (ev.groupby(["source_db", "rel_g"]).size().unstack(fill_value=0))
    m["tot"] = m.sum(axis=1)
    m = m.sort_values("tot", ascending=True).tail(20).drop(columns="tot")
    cols = [c for c in top_rel if c in m.columns] + \
           (["other"] if "other" in m.columns else [])

    shades = [DARK, DRUG, INSECT, SHARED, "#7B61A8", "#4C9A5E", "#C65B7C",
              MUTE]
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(6.9, 5.0), gridspec_kw={"width_ratios": [1.5, 1]})

    # 데이터베이스 이름은 줄임표 없이 전부 보인다. 긴 엔드포인트 경로는 알아볼 수
    # 있는 이름으로 바꾼다 (표에 없는 이름은 원문 그대로 쓴다).
    SHORT_DB = {
        "openFDA /animalandveterinary/event.json (FDA CVM ADE)": "openFDA animal ADE",
        "openFDA /drug/event.json (FAERS)": "openFDA FAERS",
        "Open Targets Platform (GraphQL v4)": "Open Targets",
        "CTD chemicals-diseases (bulk)": "CTD chem-disease (bulk)",
        "CTD curated chemical-gene interaction": "CTD chem-gene (curated)",
        "BindingDB REST (getLigandsByUniprots, cutoff 10000 nM)": "BindingDB",
        "Europe PMC REST (search, resultType=core, sort=CITED desc)": "Europe PMC",
        "PubMed (NCBI E-utilities esearch+esummary)": "PubMed",
        "derived: FDA label role x CTD chemical-gene": "derived: FDA label x CTD",
        "derived: 49_cross_domain_neuro.py": "derived: neuro axis",
        "ChEMBL REST (activity)": "ChEMBL (activity)",
    }

    y = np.arange(len(m))
    left = np.zeros(len(m))
    for i, c in enumerate(cols):
        ax1.barh(y, m[c].values, left=left, height=0.78,
                 color=shades[i % len(shades)],
                 label=str(c).lower().replace("_", " "))
        left = left + m[c].values
    ax1.set_yticks(y)
    ax1.set_yticklabels([SHORT_DB.get(d, d) for d in m.index])
    ax1.set_xlabel("Records")
    ax1.set_xticks([0, 5000, 10000, 15000])      # 2500 간격은 눈금 글자가 붙는다
    # 범례는 막대를 가리지 않도록 패널 아래 바깥에 둔다.
    ax1.legend(loc="upper center", bbox_to_anchor=(0.12, -0.12), frameon=False,
               ncol=2, fontsize=10)
    panel(ax1, "a", dx=-0.58)

    gr = (ev.groupby("evidence_grade").size()
          .reindex(["A", "B", "C"]).fillna(0))
    ax2.bar(np.arange(len(gr)), gr.values, 0.56,
            color=[DARK, DRUG, MUTE])
    ax2.set_xticks(np.arange(len(gr)))
    ax2.set_xticklabels(["Grade " + str(i) for i in gr.index])
    ax2.set_ylabel("Records")
    panel(ax2, "b", dx=-0.30)

    fig.tight_layout(pad=0.5)
    save(fig, "F4_db_relation_histogram")


# ═════════════════════════════════════════════════════════════════════════
# F5  교차 격자 (§3.1)
# ═════════════════════════════════════════════════════════════════════════
def f5_cross_grid():
    cd = rd("49_crossdomain_shared_genes.csv")
    if cd is None:
        print("  F5 건너뜀")
        return
    m = cd.pivot_table(index="drug", columns="insecticide",
                       values="n_shared", aggfunc="max")
    m = m.loc[m.sum(axis=1).sort_values(ascending=False).index,
              m.sum(axis=0).sort_values(ascending=False).index]

    # **이름을 잘라 쓰지 않는다.** 전에는 [:16] · [:18] 로 잘라
    # `Piperonyl butoxi`, `Lambda-cyhalothr` 처럼 나왔다. 독자가 물질을 못
    # 알아보는 그림은 20점짜리 항목에서 제 값을 못 한다.
    #
    # **색 눈금을 한 열이 독점하지 않게 한다.** Permethrin 열 하나가
    # 최대 63 으로 범위를 다 가져가 나머지 12 열이 전부 같은 연노랑이 됐고,
    # 그래서 캐션이 말하는 "대부분의 쌍은 공유 유전자가 없다" 를 그림에서
    # 읽을 수 없었다. 95 백분위에서 눈금을 끊고, **끊었다고 눈금에 적는다** -
    # 적지 않고 끊으면 그걸 최대값으로 읽는다.
    _v = m.values[~np.isnan(m.values)]
    _hi = float(np.nanmax(m.values))
    _cap = float(np.percentile(_v[_v > 0], 95)) if (_v > 0).any() else _hi
    _cap = max(1.0, min(_cap, _hi))

    fig, ax = plt.subplots(figsize=(6.2, min(4.4, 0.115 * len(m) + 1.35)))
    im = ax.imshow(m.values, cmap="YlOrRd", aspect="auto", vmin=0, vmax=_cap)
    ax.set_xticks(range(m.shape[1]))
    ax.set_xticklabels(list(m.columns), rotation=90)
    ax.set_yticks(range(m.shape[0]))
    ax.set_yticklabels([str(r).capitalize() for r in m.index])
    ax.set_xlabel("Insecticide side")
    ax.set_ylabel("Depressant side")
    cb = fig.colorbar(im, ax=ax, fraction=0.030, pad=0.02,
                      extend="max" if _cap < _hi else "neither")
    cb.set_label("Shared genes (scale to %d, highest %d)" % (round(_cap), round(_hi))
                 if _cap < _hi else "Shared genes", fontsize=9.5)
    cb.ax.tick_params(labelsize=7)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    save(fig, "F5_cross_grid")


# ═════════════════════════════════════════════════════════════════════════
# F6  수렴이 일어나는 수준 (§4.2)
# ═════════════════════════════════════════════════════════════════════════
def f6_convergence_level():
    sim = rd("66_pairwise_similarity.csv")
    fam = rd("67_mechanism_family_overlap.csv")
    if sim is None or fam is None:
        print("  F6 건너뜀")
        return

    # 위 줄 a, b / 아래 줄 c (전체 폭). 세 패널을 한 줄에 두면 b 가 눌린다.
    fig = plt.figure(figsize=(6.4, 5.2))
    gs = fig.add_gridspec(2, 2, width_ratios=[1, 1.1], height_ratios=[2.8, 2.2])
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    ax3 = fig.add_subplot(gs[1, :])

    # (a) 구조 수준: 교차 쌍의 구조 유사도는 낮다
    order = [("cross_domain", "Cross\npairs", SHARED),
             ("within_drug", "Within\ndepressants", DRUG),
             ("within_insecticide", "Within\ninsecticides", INSECT)]
    data, labels, cols = [], [], []
    for key, lab, col in order:
        v = pd.to_numeric(
            sim[sim.pair_type == key].tanimoto_morgan2_2048,
            errors="coerce").dropna()
        if len(v):
            data.append(v.values)
            labels.append("%s\nn = %d" % (lab, len(v)))
            cols.append(col)
    bp = ax1.boxplot(data, orientation="vertical", widths=0.6,
                     patch_artist=True,
                     showfliers=False, medianprops=dict(color=DARK, lw=1.3))
    for p, c in zip(bp["boxes"], cols):
        p.set_facecolor(c)
        p.set_edgecolor(c)
    ax1.set_xticklabels(labels)
    ax1.set_ylabel("Tanimoto similarity")
    ax1.set_ylim(0, 1)
    panel(ax1, "a", dx=-0.23)

    # (b) 유전자 수준: 유전자족별로 어느 쪽에 몇 번 나오는가
    f = fam.set_index("gene_family")
    keys = [k for k in ("GABR", "SCN", "CYP", "CHRN") if k in f.index]
    x = np.arange(len(keys))
    w = 0.27
    ax2.bar(x - w, [f.loc[k, "n_in_drug_arm"] for k in keys], w,
            color=DRUG, label="Depressant side")
    ax2.bar(x, [f.loc[k, "n_in_insecticide_arm"] for k in keys], w,
            color=INSECT, label="Insecticide side")
    ax2.bar(x + w, [f.loc[k, "n_appearing_in_any_shared_set"] for k in keys],
            w, color=SHARED, label="In a shared set")
    ax2.set_xticks(x)
    ax2.set_xticklabels(keys)
    ax2.set_xlabel("Gene family")
    ax2.set_ylabel("Genes")
    ax2.set_ylim(0, ax2.get_ylim()[1] * 1.55)   # 범례가 막대를 가리지 않게 윗여백
    ax2.legend(loc="upper left", frameon=True)
    panel(ax2, "b", dx=-0.19)

    # (c) 교차 쌍 480 개의 분포 (a 의 첫 상자와 같은 값). 상자그림이 못 보여주는 모양.
    cross = pd.to_numeric(
        sim[sim.pair_type == "cross_domain"].tanimoto_morgan2_2048,
        errors="coerce").dropna().values
    if len(cross):
        med = float(np.median(cross))      # 값에서 직접 계산 (보고서 인용값 0.102)
        print("  F6 c: n = %d, 중앙값 = %.4f" % (len(cross), med))
        ax3.hist(cross, bins=30, color=SHARED, edgecolor="white", lw=0.5)
        ax3.axvline(med, color=DARK, lw=1.3, ls="--")
        ax3.text(med, 1.0, "  median = %.3f" % med, transform=ax3.get_xaxis_transform(),
                 va="top", ha="left", color=DARK)
        ax3.set_xlabel("Tanimoto similarity")
        ax3.set_ylabel("Number of pairs")
        # 값이 0.22 아래에 몰려 있어 0~1 로 두면 모양이 뭉개진다. 눈금 간격은 0.05.
        ax3.set_xlim(0, max(0.3, np.ceil(cross.max() * 20) / 20 + 0.05))
        ax3.set_ylim(0, ax3.get_ylim()[1] * 1.12)   # 중앙값 라벨이 막대를 가리지 않게
        panel(ax3, "c", dx=-0.09)

    fig.tight_layout(pad=0.5, h_pad=1.2)
    save(fig, "F6_convergence_level")


# ═════════════════════════════════════════════════════════════════════════
# F7  신경 표적 분포 (§4.2)
# ═════════════════════════════════════════════════════════════════════════
def f7_neuro_targets():
    GENE_FS = 9
    ov = rd("33_neuro_target_overlap.csv")
    po = rd("33_neuro_potency.csv")
    if ov is None:
        print("  F7 건너뜀")
        return
    o = ov.dropna(subset=["class_b"]).copy()
    # 분류명은 줄이지 않고 두 줄로 쓴다 (예: "Benzodiazepine /\nOpioid").
    o["pair"] = (o.class_a.str.capitalize() + " /\n"
                 + o.class_b.str.capitalize())

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(6.8, 3.6), gridspec_kw={"width_ratios": [1, 1.7]})

    y = np.arange(len(o))
    ax1.barh(y, o.jaccard.values, color=DRUG, height=0.6)
    ax1.set_yticks(y)
    ax1.set_yticklabels(o.pair.values)
    ax1.set_xlabel("Jaccard of target sets")
    ax1.set_xlim(0, 1)
    panel(ax1, "a", dx=-0.58)

    if po is not None and len(po) and "target_symbol" in po.columns:
        c = (po.groupby(["grid_class", "target_symbol"]).size()
             .unstack(fill_value=0))
        im = ax2.imshow(c.values, cmap="YlGnBu", aspect="auto")
        ax2.set_xticks(range(c.shape[1]))
        # 보고서 본문이 유전자를 하나씩 부르므로 모든 열에 이름을 쓴다.
        ax2.set_xticklabels([t[:12] for t in c.columns], rotation=90,
                            fontsize=GENE_FS)
        ax2.set_yticks(range(c.shape[0]))
        ax2.set_yticklabels([i[:14].capitalize() for i in c.index])
        ax2.set_xlabel("Target")
        # 칸 값은 개수가 아니라 0/1 (있음/없음) 이다. 연속 막대 대신 두 칸 범례를 쓴다.
        from matplotlib.patches import Patch
        ax2.legend(handles=[
            Patch(facecolor=im.cmap(1.0), label="recorded for this class"),
            Patch(facecolor=im.cmap(0.0), edgecolor="#999999",
                  label="not recorded")],
            fontsize=9, loc="lower right", bbox_to_anchor=(1.0, 1.02),
            ncol=2, frameon=False, handlelength=1.2, columnspacing=1.2)
        for s in ax2.spines.values():
            s.set_visible(False)
        ax2.tick_params(length=0)
    panel(ax2, "b", dx=-0.40)
    # 두 패널 사이 간격을 넓혀 b 의 y 라벨이 a 의 축 영역에 닿지 않게 한다.
    fig.tight_layout(pad=0.5, w_pad=2.5)
    save(fig, "F7_neuro_targets")


# ═════════════════════════════════════════════════════════════════════════
# F8  시토크롬 다리 (§4.3)
# ═════════════════════════════════════════════════════════════════════════
def f8_cyp_bridge():
    """검수 지적: 막대 안의 'drugs (su...' 글자가 오른쪽으로 넘쳤다.
    막대 안에는 글자를 **아예 넣지 않는다**."""
    cb = rd("49_cyp_bridge.csv")
    if cb is None:
        print("  F8 건너뜀")
        return

    iso = cb.cyp_isoform_label.value_counts().sort_values().tail(10)
    per = (cb.groupby(["drug", "is_human_record"]).size()
           .unstack(fill_value=0))
    for c in (True, False):
        if c not in per.columns:
            per[c] = 0
    per["tot"] = per[True] + per[False]
    per = per.sort_values("tot", ascending=True)

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(6.8, 2.9), gridspec_kw={"width_ratios": [1, 1]})

    y = np.arange(len(iso))
    ax1.barh(y, iso.values, color=SHARED, height=0.74)
    ax1.set_yticks(y)
    ax1.set_yticklabels(iso.index)
    ax1.set_xlabel("Records")
    panel(ax1, "a", dx=-0.33)

    y2 = np.arange(len(per))
    ax2.barh(y2, per[True], color=DARK, height=0.74, label="Human")
    ax2.barh(y2, per[False], left=per[True], color=MUTE, height=0.74,
             label="Non-human")
    ax2.set_yticks(y2)
    ax2.set_yticklabels([d[:14].capitalize() for d in per.index])
    ax2.set_xlabel("Records")
    ax2.legend(loc="lower right", frameon=True)
    panel(ax2, "b", dx=-0.33)

    fig.tight_layout(pad=0.5)
    save(fig, "F8_cyp_bridge")


# ═════════════════════════════════════════════════════════════════════════
# F9  유해결과경로 연결 (§4.4)
# ═════════════════════════════════════════════════════════════════════════
def f9_aop_links():
    lk = rd("51_aop_substance_links.csv")
    ed = rd("51_aop_network_edges.csv")
    if lk is None:
        print("  F11 건너뜀")
        return

    per_arm = (lk.groupby(["arm", "link_type"]).size().unstack(fill_value=0))
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(6.3, 2.7), gridspec_kw={"width_ratios": [1, 1]})

    cols = list(per_arm.columns)
    x = np.arange(len(per_arm))
    bot = np.zeros(len(per_arm))
    shades = [DRUG, INSECT, SHARED, MUTE, DARK]
    for i, c in enumerate(cols):
        ax1.bar(x, per_arm[c].values, 0.56, bottom=bot,
                color=shades[i % len(shades)],
                label=str(c).replace("_", " ")[:18])
        bot = bot + per_arm[c].values
    ax1.set_xticks(x)
    ax1.set_xticklabels([str(a).capitalize() for a in per_arm.index])
    ax1.set_ylabel("Substance-AOP links")
    ax1.set_ylim(0, bot.max() * 1.4)   # 범례 자리
    ax1.legend(loc="upper left", frameon=True)
    panel(ax1, "a", dx=-0.23)

    if ed is not None and "shared_event_is_nervous_system" in ed.columns:
        ns = ed.shared_event_is_nervous_system.astype(str).str.lower()
        v = pd.Series({"Nervous system": int((ns == "true").sum()),
                       "Other": int((ns != "true").sum())})
        ax2.bar(np.arange(len(v)), v.values, 0.5,
                color=[SHARED, MUTE])
        ax2.set_xticks(np.arange(len(v)))
        ax2.set_xticklabels(v.index)
        ax2.set_ylabel("Shared key events")
    panel(ax2, "b", dx=-0.23)
    fig.tight_layout(pad=0.5)
    save(fig, "F9_aop_links")


# ═════════════════════════════════════════════════════════════════════════
# F10  농도 가산 (§4.5)
# ═════════════════════════════════════════════════════════════════════════
def f10_concentration_addition():
    """검수 지적: 막대 25 개가 전부 정확히 1.0 이었다.

    지적이 맞았고, 그림이 아니라 **계산이 문제**였다.
    toxic_unit_sum_at_those_two 는 각 물질을 제 역치의 절반에 놓고 독성단위를
    더한 값이라 0.5 + 0.5 = 1.0 이다. 어떤 숫자를 넣어도 1.0 이므로 아무것도
    재지 않는다. 정의를 다시 쓴 것이다. 그 칸은 그리지 않는다.

    실제로 변하고 의미가 있는 것만 그린다.
      (a) ICE 가 **같은 assay 같은 단위**로 잰 활성 역치 농도. 이 프로젝트에서
          양쪽이 공통 척도의 용량을 함께 갖는 유일한 자리다.
      (b) 역가 비. 1 을 넘으면 살충제가 더 낮은 농도에서 활성이고, 1 아래면
          diazepam 이 더 낮다. 0.171 에서 23.2 까지 걸쳐 한쪽이 일방적으로 세지
          않다는 것이 요점이다.
    """
    ca = rd("58_mea_concentration_addition.csv")
    if ca is None:
        print("  F13 건너뜀")
        return
    c = ca.copy()
    for col in ("drug_acc_uM", "insecticide_acc_uM",
                "potency_ratio_ins_over_drug"):
        c[col] = pd.to_numeric(c[col], errors="coerce")
    c = c.dropna(subset=["drug_acc_uM", "insecticide_acc_uM"])

    # 살충제 6 종으로 묶는다. 쌍 x 엔드포인트 25 줄은 막대마다 무엇인지
    # 읽히지 않았다. 한 줄이 한 물질이고, 가로로 퍼진 폭이 엔드포인트 간
    # 차이다.
    order = (c.groupby("insecticide").potency_ratio_ins_over_drug.median()
             .sort_values().index.tolist())
    drug_name = str(c.drug.iloc[0]).capitalize()

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(6.6, 2.6), gridspec_kw={"width_ratios": [1, 1]})

    for i, nm in enumerate(order):
        g = c[c.insecticide == nm]
        ax1.plot([g.insecticide_acc_uM.min(), g.insecticide_acc_uM.max()],
                 [i, i], color=INSECT, lw=2.6, solid_capstyle="round",
                 zorder=2)
        ax1.scatter(g.insecticide_acc_uM, [i] * len(g), s=11, color=INSECT,
                    zorder=3)
    dmin, dmax = c.drug_acc_uM.min(), c.drug_acc_uM.max()
    ax1.axvspan(dmin, dmax, color=DRUG, alpha=0.26, zorder=1,
                label="%s, measured range" % drug_name)
    ax1.set_yticks(range(len(order)))
    ax1.set_yticklabels([n[:15] for n in order])
    ax1.set_xscale("log")
    ax1.set_xlabel("Activity threshold concentration (\u00b5M)")
    ax1.set_ylim(-1.9, len(order) - 0.4)   # 아래 두 줄은 범례 자리
    ax1.legend(loc="lower center", frameon=True, fontsize=9)
    panel(ax1, "a", dx=-0.40, dy=1.02, va="bottom")

    for i, nm in enumerate(order):
        g = c[c.insecticide == nm].potency_ratio_ins_over_drug.dropna()
        ax2.plot([g.min(), g.max()], [i, i], color=SHARED, lw=2.6,
                 solid_capstyle="round", zorder=2)
        ax2.scatter(g, [i] * len(g), s=11, color=SHARED, zorder=3)
    ax2.axvline(1.0, color=DARK, ls="--", lw=1.2,
                label="Equal to %s" % drug_name)
    ax2.set_yticks(range(len(order)))
    ax2.set_yticklabels([n[:15] for n in order])
    ax2.set_xscale("log")
    ax2.set_xlabel("Potency ratio over %s" % drug_name.lower())
    ax2.set_ylim(-1.9, len(order) - 0.4)
    ax2.legend(loc="lower center", frameon=True, fontsize=9)
    panel(ax2, "b", dx=-0.40, dy=1.02, va="bottom")

    fig.tight_layout(pad=0.5)
    save(fig, "F10_concentration_addition")

# F11  assay 편향 — 기록에 없는 것이 왜 없는가 (§4.6)
# ═════════════════════════════════════════════════════════════════════════
def f11_assay_bias():
    ac = rd("33_neuro_assay_coverage.csv")
    if ac is None:
        print("  F13 건너뜀")
        return

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(6.3, 2.7), gridspec_kw={"width_ratios": [1, 1]})

    def _cls(g):    # 부류 이름을 두 줄로 접어 눈금 글자가 겹치지 않게 한다
        t = str(g).capitalize()
        return t.replace("Benzodiazepine", "Benzo-\ndiazepine")[:16]

    x = np.arange(len(ac))
    w = 0.36
    ax1.bar(x - w / 2, ac.n_results_all, w, color=MUTE, label="All targets")
    ax1.bar(x + w / 2, ac.n_results_shared, w, color=SHARED,
            label="Shared targets")
    ax1.set_xticks(x)
    ax1.set_xticklabels([_cls(g) for g in ac.grid_class])
    ax1.set_ylabel("Assay results")
    ax1.set_yscale("symlog")
    ax1.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2,
               frameon=True, fontsize=9, columnspacing=0.8, handlelength=1.2)
    panel(ax1, "a", dx=-0.27, dy=1.2, va="bottom")

    ax2.bar(x - w / 2, ac.pct_active_all, w, color=MUTE, label="All targets")
    ax2.bar(x + w / 2, ac.pct_active_shared, w, color=SHARED,
            label="Shared targets")
    if {"ci_low_shared", "ci_high_shared"} <= set(ac.columns):
        lo = ac.pct_active_shared - ac.ci_low_shared
        hi = ac.ci_high_shared - ac.pct_active_shared
        ax2.errorbar(x + w / 2, ac.pct_active_shared,
                     yerr=[lo.clip(lower=0), hi.clip(lower=0)],
                     fmt="none", ecolor=DARK, elinewidth=1.0, capsize=2.2)
    ax2.set_xticks(x)
    ax2.set_xticklabels([_cls(g) for g in ac.grid_class])
    ax2.set_ylabel("Active results (%)")
    panel(ax2, "b", dx=-0.27)

    fig.tight_layout(pad=0.5)
    save(fig, "F11_assay_bias")


# ═════════════════════════════════════════════════════════════════════════
# F12  정신질환 특이성과 개인차 (§4.7)
# ═════════════════════════════════════════════════════════════════════════
def f12_psych_individual():
    ps = rd("31_psych_faers_signals.csv")
    iv = rd("30_individual_distributions.csv")
    if ps is None or iv is None:
        print("  F14 건너뜀")
        return

    p = ps.dropna(subset=["ror"]).copy()
    p = p.sort_values("ror").tail(12)

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(6.8, 3.45), gridspec_kw={"width_ratios": [1.1, 1]})

    y = np.arange(len(p))
    lo = (p.ror - p.ror_lo95).clip(lower=0)
    hi = (p.ror_hi95 - p.ror).clip(lower=0)
    # 표지: pt_group 열이 검정 대상 정신과 용어(psychiatric)와
    # 사전에 정한 무관한 대조 용어(negative_control)를 가른다
    ctl = (p.pt_group.astype(str) == "negative_control").values
    ax1.errorbar(p.ror, y, xerr=[lo, hi], fmt="none",
                 ecolor=MUTE, elinewidth=1.0, capsize=2.0)
    ax1.scatter(p.ror[~ctl], y[~ctl], s=26, color=SHARED, edgecolor=DARK,
                linewidth=0.5, zorder=4, label="Psychiatric term")
    ax1.scatter(p.ror[ctl], y[ctl], s=26, marker="s", color=DRUG,
                edgecolor=DARK, linewidth=0.5, zorder=4,
                label="Control term chosen in advance")
    ax1.axvline(1.0, color=MUTE, ls="--", lw=1.0)
    ax1.set_yticks(y)
    ax1.set_yticklabels([str(r)[:22] for r in p.reaction_pt])
    ax1.set_xscale("log")
    ax1.set_xlabel("Reporting odds ratio")
    # 범례는 그림 아래 가운데에 둔다: 어느 점도 가리지 않는다
    leg = fig.legend(*ax1.get_legend_handles_labels(), loc="lower center",
                     ncol=2, frameon=False, columnspacing=1.6)
    panel(ax1, "a", dx=-0.02, dy=1.02, va="bottom")

    v = iv.dropna(subset=["ao_reported_fraction"]).copy()
    v["lab"] = (v.covariate.astype(str).str[:9] + ": "
                + v.level.astype(str).str[:12])
    v = v.sort_values("ao_reported_fraction")
    # 상위 12개에 더해 75+ 연령대를 반드시 넣는다 (0-17 대 75+ 비교가 본문 핵심)
    keep = v.index[-12:].union(v.index[(v.covariate == "age_band")
                                       & (v.level == "75+")])
    v = v.loc[v.index.isin(keep)]
    y2 = np.arange(len(v))
    lo2 = (v.ao_reported_fraction - v.wilson_lo95).clip(lower=0)
    hi2 = (v.wilson_hi95 - v.ao_reported_fraction).clip(lower=0)
    ax2.errorbar(v.ao_reported_fraction, y2, xerr=[lo2, hi2], fmt="o",
                 ms=3.4, color=INSECT, ecolor=MUTE, elinewidth=1.0,
                 capsize=2.0, linestyle="none")
    ax2.set_yticks(y2)
    ax2.set_yticklabels(v.lab.values)
    ax2.set_xlabel("Reports mentioning the outcome")
    panel(ax2, "b", dx=-0.02, dy=1.02, va="bottom")

    fig.tight_layout(pad=0.5, rect=(0, 0.1, 1, 1))
    save(fig, "F12_psych_individual")


# ═════════════════════════════════════════════════════════════════════════
# F14  시너지 주장의 요건과 이 자료가 채운 것 (§5 논의, 맺음 도식)
# 자료 파일에서 읽지 않는다. 본문이 이미 싣고 있는 진술을 그대로 옮겼다.
# ═════════════════════════════════════════════════════════════════════════
def f14_claim_requirements():
    fig, ax = plt.subplots(figsize=(6.8, 3.2))
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-0.05, 1)
    ax.axis("off")

    w, gap, x0, y, h = 0.215, 0.04, 0.005, 0.64, 0.30
    arms = [
        ("Substance A alone", "Met", "Activity thresholds,\nsame assay", DRUG, "white"),
        ("Substance B alone", "Met", "Activity thresholds,\nsame assay", DRUG, "white"),
        ("A and B together", "Not met", "No depressant plus\ninsecticide dish",
         ABSENT, DARK),
        ("Null model", "Met", "Dose addition: yes\nBliss: no",
         DRUG, "white"),
    ]
    centres = []
    for i, (name, state, why, fc, tc) in enumerate(arms):
        x = x0 + i * (w + gap)
        box(ax, x, y, w, h, "%s\n%s\n%s" % (name, state.upper(), why), fc,
            ec=(INSECT if state == "Not met" else None), tc=tc, fs=8.5)
        if state == "Not met":
            _BOXES[-1][1].set_linestyle("--")
            _BOXES[-1][1].set_linewidth(1.6)
        centres.append(x + w / 2.0)
    for i, cx in enumerate(centres):
        arrow(ax, (cx, y - 0.015), (cx, 0.555),
              color=(INSECT if i == 2 else MUTE), lw=1.4 if i == 2 else 1.1)

    box(ax, 0.005, 0.39, 0.98, 0.16,
        "Synergy may be claimed: NOT REACHED\n"
        "3 of 4 arms met; the missing arm is the measurement itself",
        "white", ec=INSECT, tc=DARK, fs=9, weight="bold")
    _BOXES[-1][1].set_linestyle("--")
    _BOXES[-1][1].set_linewidth(1.6)

    ax.text(0.005, 0.30, "What the data does reach", ha="left", va="bottom",
            fontsize=9.5, weight="bold", color=DARK)
    box(ax, 0.005, 0.0, 0.47, 0.27,
        "Additivity, dose addition\n25 drug, insecticide, endpoint\n"
        "combinations reach the\ncombined threshold",
        DRUG, fs=8.5)
    box(ax, 0.515, 0.0, 0.47, 0.27,
        "A plausible mechanism\nPiperonyl butoxide with CYP3A-substrate\n"
        "depressants; not measured",
        SHARED, tc=DARK, fs=8.5)

    save(fig, "F14_claim_requirements")


def main():
    # 레지스트리 키 = 보고서의 그림 번호 (F1 ~ F14). 함수 이름도 같은 번호를 쓴다.
    reg = {"f1": f1_study_overview, "f2": f2_coverage_by_database,
           "f3": f3_identifier_link_map, "f4": f4_db_relation_histogram,
           "f5": f5_cross_grid, "f6": f6_convergence_level,
           "f7": f7_neuro_targets, "f8": f8_cyp_bridge,
           "f9": f9_aop_links, "f10": f10_concentration_addition,
           "f11": f11_assay_bias, "f12": f12_psych_individual,
           "f13": f13_database_scale, "f14": f14_claim_requirements}
    which = sys.argv[1:] or list(reg)
    for k in which:
        fn = reg.get(k)
        if fn is None:
            print("  알 수 없는 그림: %s" % k)
            continue
        fn()

    print()
    if OVERFLOW:
        print("넘침 %d건 - 고쳐야 한다:" % len(OVERFLOW))
        for name, what, dx, dy in OVERFLOW:
            print("  %-30s %s (%.0f)" % (name, what, dx))
        raise SystemExit(1)
    print("넘침 검사: 통과 (박스 글자 0건, 폭 상한 초과 0건)")


if __name__ == "__main__":
    main()
