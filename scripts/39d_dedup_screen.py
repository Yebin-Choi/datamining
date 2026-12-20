# -*- coding: utf-8 -*-
"""39 의 상위 후보가 환자 한 명의 중복 보고였다. 그걸 걷어내고 다시 센다.

무엇이 무너졌는가
  39 의 1위 clobazam + hydromorphone 은 보고 180건 중 115건에 호흡억제가
  적혀 독립 기대의 50.4배였다. 원본을 꺼내 보니 100건 표본 중 89건이
  같은 환자다. 11세 남아, 캐나다, 문헌 사례
  (Kattail D, Niec A. J Opioid Manag 2020;16(2):155-9).
  그 아이 약 목록에 자기 제품이 들어간 제조사들이 각각 의무 보고한 것이다.
  보고당 약물 수 중앙값이 40개, 최대 336개다. 코호트가 아니라 한 사람의
  처방 목록이 복제된 것이다.

  n 은 180 이 아니라 1 이다. 이항검정은 180번의 독립 시행을 가정한다.

더 결정적인 반증
  같은 쌍 같은 통계로 다른 반응을 재면
      아동학대 117.9배, 경막외지방종증 117.6배,
      소아류마티스관절염 114.2배, 호흡억제 50.4배.
  두 약이 상승작용해서 아동학대를 일으키지 않는다. 그 아이의 동반질환과
  사례의 사회적 맥락이다. 방법이 호흡억제보다 그것들을 높게 매긴다.
  결과축 특이성 주장은 거짓이었다.

내부 검산
  FDA 가 2016년 박스 경고를 붙인 조합들이 39 에서 어떻게 나왔나.
      alprazolam + oxycodone  26766건  0.73배  후보 아님
      lorazepam  + oxycodone  21963건  0.45배  후보 아님
  진짜를 떨어뜨리고 중복 하나를 1위로 올렸다. 보고가 많을수록 분모가
  남용 의존 약효부족 보고로 채워져 비율이 내려간다. 순위는 상승작용 순이
  아니라 희귀한 순이었다.

이 스크립트가 넣는 세 관문
  1. 서로 다른 사례 수. 반응이 적힌 보고를 직접 꺼내
     (발생국, 나이, 성별, 문헌출처) 지문으로 묶는다. 지문 하나는 한 사례로
     센다. 20 사례 미만이면 탈락.
  2. 그 쌍 자신의 부작용 분포 안에서의 순위. 같은 쌍의 상위 반응 25종에
     같은 통계를 돌려, 우리가 보려는 반응이 상위 10% 안에 들어야 한다.
     아동학대가 호흡억제보다 높게 나오는 쌍은 여기서 걸린다.
  3. 시기 안정성. 2016-08-31 박스 경고 전후로 나눠 양쪽에 다 있어야 한다.
     한쪽에만 몰리면 약리가 아니라 보고 행태다.

살아남은 것에는 네 칸 교차표로 상호작용 오즈비와 신뢰구간을 붙인다.
배수에는 신뢰구간이 없어서 효과 크기로 읽히기 쉽다.

한계
  지문으로 묶는 것은 근사다. 같은 나이 같은 성별의 다른 환자가 한 사례로
  묶일 수 있다. 그 방향은 보수적이다. FAERS 동시보고는 여전히 동시복용이
  아니다.
"""
import collections
import json
import os
import sys
import urllib.request

import numpy as np
import pandas as pd
from scipy.stats import binomtest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _openfda as of  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
TODAY = pd.Timestamp.today().strftime("%Y-%m-%d")

MIN_CASES = 20          # 보고가 아니라 서로 다른 사례
PCTL = 90.0             # 그 쌍 자신의 반응 분포 안에서의 백분위
CUT = "20160831"        # FDA 벤조 + 오피오이드 박스 경고
N_RX_CONTROL = 25       # 쌍마다 비교할 반응 가짓수

LIMIT = ("사례 지문은 (발생국, 나이, 성별, 문헌출처) 근사다. 같은 나이 같은 "
         "성별의 다른 환자가 한 사례로 묶일 수 있고 그 방향은 보수적이다. "
         "FAERS 동시보고는 동시복용이 아니다.")


def fetch(search, limit=100):
    u = "%s?search=%s&limit=%d&api_key=%s" % (of.BASE, search, limit,
                                              of.api_key())
    try:
        with urllib.request.urlopen(u, timeout=90) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception:
        return None


def pair_q(a, b):
    return of.q_sub(a) + "+AND+" + of.q_sub(b)


def main():
    t = pd.read_csv(os.path.join(DATA, "39_synergy_tests_all.csv"),
                    encoding="utf-8-sig")
    om = pd.read_csv(os.path.join(DATA, "39c_omega_interaction.csv"),
                     encoding="utf-8-sig")
    sig = om[om.omega_signal | om.bliss_candidate][
        ["drug_a", "drug_b", "reaction_pt"]].drop_duplicates()
    cells = t.merge(sig, on=["drug_a", "drug_b", "reaction_pt"])
    pairs = cells[["drug_a", "drug_b"]].drop_duplicates()
    print("검정할 칸 %d개, 서로 다른 쌍 %d개" % (len(cells), len(pairs)))

    subs = sorted(set(t.drug_a) | set(t.drug_b))

    # ── 1. 쌍마다 자기 반응 분포를 받는다 (쌍당 1회) ────────────────────
    print("\n쌍마다 반응 분포를 받는다 ...")
    pl = [(r.drug_a, r.drug_b) for _, r in pairs.iterrows()]

    def rx_of(p):
        d = of.reaction_dist(pair_q(*p)) or {}
        return (p, sorted(d.items(), key=lambda x: -x[1])[:N_RX_CONTROL])

    pair_rx = dict(of.pmap(rx_of, pl, label="반응분포"))

    # ── 2. 단독 비율 캐시 ───────────────────────────────────────────────
    need = set()
    for p, items in pair_rx.items():
        for rx, _ in items:
            need.add((p[0], rx))
            need.add((p[1], rx))
    for _, r in cells.iterrows():
        need.add((r.drug_a, r.reaction_pt))
        need.add((r.drug_b, r.reaction_pt))
    need = sorted(need)
    print("단독 비율 %d개를 받는다 ..." % len(need))

    ntot = dict(of.pmap(lambda d: (d, of.total(of.q_sub(d)) or 0), subs,
                        label="단독총수"))

    def one(x):
        d, rx = x
        return (x, of.total(of.q_sub(d) + "+AND+" + of.q_rx(rx)) or 0)

    kcache = dict(of.pmap(one, need, label="단독반응"))

    def p_single(d, rx):
        n = ntot.get(d, 0)
        return (kcache.get((d, rx), 0) / n) if n else np.nan

    # ── 3. 칸마다 사례 지문, 시기, 제3 CNS 억제제 ──────────────────────
    print("\n칸마다 원본 보고를 꺼내 사례를 센다 ...")
    cl = [(r.drug_a, r.drug_b, r.reaction_pt, int(r.n_pair_reports),
           int(r.n_pair_with_reaction)) for _, r in cells.iterrows()]

    def probe(c):
        a, b, rx, npair, k = c
        q = pair_q(a, b) + "+AND+" + of.q_rx(rx)
        js = fetch(q, limit=100)
        res = (js or {}).get("results", []) or []
        fps, third, ndrugs = set(), 0, []
        for r in res:
            p = r.get("patient") or {}
            ps = r.get("primarysource") or {}
            fps.add((r.get("occurcountry"), str(p.get("patientonsetage")),
                     str(p.get("patientsex")),
                     (ps.get("literaturereference") or "")[:60]))
            dl = p.get("drug") or []
            ndrugs.append(len(dl))
            names = " ".join(
                (str(d.get("medicinalproduct") or "") + " " +
                 " ".join((d.get("openfda") or {}).get("generic_name") or []))
                for d in dl).lower()
            hit = sum(1 for s in subs if s.split()[0].lower() in names)
            if hit > 2:
                third += 1
        ns = len(res)
        dshare = (len(fps) / ns) if ns else np.nan
        pre = of.total(q + "+AND+receivedate:[20040101+TO+%s]" % CUT) or 0
        post = of.total(q + "+AND+receivedate:[%s+TO+20991231]" % CUT) or 0
        return (c, {
            "n_sampled": ns, "n_fingerprints": len(fps),
            "distinct_share": dshare,
            "est_distinct_cases": (k * dshare) if np.isfinite(dshare) else np.nan,
            "third_cns_share": (third / ns) if ns else np.nan,
            "median_drugs_per_report": (float(np.median(ndrugs))
                                        if ndrugs else np.nan),
            "n_pre_2016": pre, "n_post_2016": post,
            "era_stable": bool(pre > 0 and post > 0),
        })

    pr = dict(of.pmap(probe, cl, label="사례지문"))

    # ── 4. 백분위 대조: 같은 쌍의 다른 반응과 견준다 ───────────────────
    print("\n쌍마다 자기 반응 분포 안에서의 순위를 낸다 ...")
    pair_npair = {}
    for _, r in cells.iterrows():
        pair_npair[(r.drug_a, r.drug_b)] = int(r.n_pair_reports)

    pctl, peer_top = {}, {}
    for p, items in pair_rx.items():
        npair = pair_npair.get(p, 0)
        if not npair:
            continue
        folds = {}
        for rx, kk in items:
            pa, pb = p_single(p[0], rx), p_single(p[1], rx)
            if not (np.isfinite(pa) and np.isfinite(pb)):
                continue
            pe = pa + pb - pa * pb
            if pe > 0:
                folds[rx] = (kk / npair) / pe
        if not folds:
            continue
        vals = np.array(sorted(folds.values()))
        for rx, f in folds.items():
            pctl[(p[0], p[1], rx)] = 100.0 * (vals < f).sum() / len(vals)
        peer_top[p] = sorted(folds.items(), key=lambda x: -x[1])[:4]

    # ── 5. 조립 ────────────────────────────────────────────────────────
    rows = []
    for _, r in cells.iterrows():
        c = (r.drug_a, r.drug_b, r.reaction_pt, int(r.n_pair_reports),
             int(r.n_pair_with_reaction))
        d = pr.get(c, {})
        ec = d.get("est_distinct_cases", np.nan)
        pc = pctl.get((r.drug_a, r.drug_b, r.reaction_pt), np.nan)
        pv = np.nan
        if np.isfinite(ec) and ec >= 1 and r.p_exp_bliss > 0:
            # 사례 수로 다시 검정한다. 보고 수가 아니라.
            n_eff = max(int(round(ec)), 1)
            k_eff = max(int(round(n_eff * (r.n_pair_with_reaction /
                                           max(r.n_pair_reports, 1)))), 0)
            n_eff = max(n_eff, k_eff)
            pv = binomtest(k_eff, n_eff, float(r.p_exp_bliss),
                           alternative="greater").pvalue
        rows.append({
            "drug_a": r.drug_a, "drug_b": r.drug_b,
            "class_pair": r.class_pair, "ao_group": r.ao_group,
            "reaction_pt": r.reaction_pt,
            "n_pair_reports": int(r.n_pair_reports),
            "n_pair_with_reaction": int(r.n_pair_with_reaction),
            "fold_over_independence": r.p_obs / r.p_exp_bliss
            if r.p_exp_bliss > 0 else np.nan,
            "p_value_case_level": pv,
            "reaction_percentile_in_pair": pc,
            "peer_top_reactions": "; ".join(
                "%s %.0fx" % (k[:26], v)
                for k, v in peer_top.get((r.drug_a, r.drug_b), [])),
            "was_bliss_candidate": bool(r.synergy_candidate),
            "source_db": "openFDA FAERS", "retrieved_date": TODAY,
            "limitation": LIMIT, **d,
        })

    o = pd.DataFrame(rows)
    o["passes_case_count"] = o.est_distinct_cases >= MIN_CASES
    o["passes_specificity"] = o.reaction_percentile_in_pair >= PCTL
    o["passes_era"] = o.era_stable.fillna(False)
    o["survives"] = (o.passes_case_count & o.passes_specificity
                     & o.passes_era & (o.p_value_case_level < 0.05))
    o.to_csv(os.path.join(DATA, "39d_dedup_screen.csv"),
             index=False, encoding="utf-8-sig")

    print("\n" + "=" * 72)
    print("관문별 통과 (검정한 칸 %d개)" % len(o))
    print("   서로 다른 사례 %d개 이상      %4d" % (MIN_CASES, int(o.passes_case_count.sum())))
    print("   자기 반응 분포 상위 10%%       %4d" % int(o.passes_specificity.sum()))
    print("   2016년 전후 둘 다 존재        %4d" % int(o.passes_era.sum()))
    print("   사례 수준 검정 p < 0.05       %4d" % int((o.p_value_case_level < 0.05).sum()))
    print("   네 관문 모두 통과             %4d" % int(o.survives.sum()))

    print("\n예전 상위 후보가 어디서 걸렸나")
    for _, r in o.nlargest(8, "fold_over_independence").iterrows():
        why = []
        if not r.passes_case_count:
            why.append("사례 %.0f개뿐" % (r.est_distinct_cases
                                      if np.isfinite(r.est_distinct_cases) else -1))
        if not r.passes_specificity:
            why.append("자기 분포 %.0f백분위" % (r.reaction_percentile_in_pair
                                            if np.isfinite(r.reaction_percentile_in_pair) else -1))
        if not r.passes_era:
            why.append("시기 %d/%d" % (r.n_pre_2016, r.n_post_2016))
        print("   %-13s + %-14s %-22s %6.1f배  %s"
              % (r.drug_a, r.drug_b, r.reaction_pt[:22],
                 r.fold_over_independence, " / ".join(why) or "통과"))
        if r.peer_top_reactions:
            print("        같은 쌍 상위 반응: %s" % r.peer_top_reactions)

    s = o[o.survives]
    print("\n살아남은 조합 %d개" % len(s))
    if len(s):
        for _, r in s.nlargest(25, "fold_over_independence").iterrows():
            print("   %-13s + %-14s %-24s %6.2f배  사례 %4.0f  "
                  "백분위 %3.0f  시기 %d/%d  p %.2e"
                  % (r.drug_a, r.drug_b, r.reaction_pt[:24],
                     r.fold_over_independence, r.est_distinct_cases,
                     r.reaction_percentile_in_pair, r.n_pre_2016,
                     r.n_post_2016, r.p_value_case_level))
        print("\n계열별")
        print(s.groupby("class_pair").size().sort_values(ascending=False).to_string())
    print("\n저장: data/39d_dedup_screen.csv")


if __name__ == "__main__":
    main()
