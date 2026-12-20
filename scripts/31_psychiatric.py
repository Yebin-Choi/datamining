# -*- coding: utf-8 -*-
"""
S7, 정신질환,신경계와의 연관성. 과제 내용 2번,필수내용 4번.

두 방향에서 접근하고, 둘이 같은 곳을 가리키는지 본다.

A. 분자 쪽   격자 27종의 표적 유전자가 신경,정신 관련 KEGG 경로에 얼마나 들어 있는가.
             근거표의 MEMBER_OF_PATHWAY 를 쓴다. 경로 멤버십은 주석이지 그 약물이
             그 경로를 건드린다는 증거가 아니므로, 이것은 "그럼직함"의 근거다.

B. 보고 쪽   격자 쌍을 지명한 보고에서 정신과 이상반응이 같이 보고되는가.
             openFDA 에 정신과 MedDRA PT 별로 묻고, 전역 대비 과다보고(ROR)를 본다.

이 분석이 답할 수 있는 것과 없는 것
  답할 수 있다  "이 약들의 표적이 GABA성,도파민성 시냅스 경로에 모여 있고, 이 약들을
                지명한 보고에서 어떤 정신과 사건이 전역보다 자주 보고되는가."
  답할 수 없다  "이 약이 정신질환을 일으키는가", "정신질환자가 이 약에 더 취약한가."
                적응증 혼란(confounding by indication)이 결정적이다, 벤조디아제핀은
                불안,불면에 처방되므로, 정신과 사건이 같이 보고되는 것은 약의 효과일
                수도 있고 처방된 이유일 수도 있다. 이 데이터로는 구분할 수 없다.

출력
  ../data/31_psych_pathway_membership.csv
  ../data/31_psych_faers_signals.csv
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
BASE = "https://api.fda.gov/drug/event.json"
UA = "datamining-coursework/1.0 (python-urllib)"
RETRIEVED = time.strftime("%Y-%m-%d")
CACHE = os.path.join(DATA, "_cache_psych.json")
cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
NREQ = [0]

NEURO_PSYCH = re.compile(
    r"synap|addict|alcohol|depress|schizo|psych|neuro|dopamin|serotoner|gaba|"
    r"glutamat|cholinerg|anxi|bipolar|morphine|nicotine|amphetamine|cocaine", re.I)

# 정신과 MedDRA PT. 진정,호흡 억제가 아니라 정신 증상만 고른다.
PSYCH_PT = [
    "DEPRESSION", "SUICIDAL IDEATION", "COMPLETED SUICIDE", "SUICIDE ATTEMPT",
    "ANXIETY", "CONFUSIONAL STATE", "HALLUCINATION", "DELIRIUM",
    "AGITATION", "AGGRESSION", "PSYCHOTIC DISORDER", "PANIC ATTACK",
    "INSOMNIA", "DISORIENTATION", "MEMORY IMPAIRMENT", "AMNESIA",
    "DRUG ABUSE", "DRUG DEPENDENCE", "WITHDRAWAL SYNDROME", "INTENTIONAL OVERDOSE",
]

# 음성 대조군. 정신과와 무관한 흔한 PT 들이다.
# 이것들까지 비슷하게 올라간다면, 정신과 PT 의 상승은 **특이적이지 않다**는 뜻이다
# (비교군이 FAERS 전체이므로, 통제약물을 복용하는 복잡한 환자의 보고가 전반적으로
#  더 많은 사건을 싣는 데서 오는 일반 효과일 수 있다).
CONTROL_PT = [
    "RASH", "PRURITUS", "PYREXIA", "URTICARIA", "ARTHRALGIA",
    "COUGH", "BACK PAIN", "ANAEMIA", "ALOPECIA", "SINUSITIS",
]


def total(q, key):
    if key in cache:
        return cache[key]
    url = "%s?search=%s&limit=1" % (BASE, urllib.parse.quote(q, safe='":()[]+'))
    for i in range(3):
        NREQ[0] += 1
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                js = json.loads(r.read().decode("utf-8", "replace"))
            n = js.get("meta", {}).get("results", {}).get("total", 0)
            cache[key] = n
            json.dump(cache, open(CACHE, "w", encoding="utf-8"))
            time.sleep(0.25)
            return n
        except urllib.error.HTTPError as e:
            if e.code == 404:
                cache[key] = 0
                return 0
            if e.code in (429, 500, 502, 503) and i < 2:
                time.sleep(5 * (i + 1))
                continue
            raise
    return None


def ror(a, b, c, d):
    """a=약물&반응 b=약물&비반응 c=비약물&반응 d=나머지. Haldane-Anscombe 0.5 보정."""
    corrected = min(a, b, c, d) == 0
    if corrected:
        a, b, c, d = a + 0.5, b + 0.5, c + 0.5, d + 0.5
    r = (a / b) / (c / d)
    import math
    se = math.sqrt(1 / a + 1 / b + 1 / c + 1 / d)
    return r, r * math.exp(-1.96 * se), r * math.exp(1.96 * se), corrected


def pathways():
    e = pd.read_csv(os.path.join(DATA, "evidence_table.csv"),
                    encoding="utf-8-sig", low_memory=False)
    used = e[e.exclusion_reason.isna() | (e.exclusion_reason == "")]
    kg = pd.read_csv(os.path.join(DATA, "04_kegg_pathways.csv"), encoding="utf-8-sig")
    nodes = pd.read_csv(os.path.join(DATA, "04_drug_gene_nodes.csv"),
                        encoding="utf-8-sig")

    neuro = kg[kg.pathway_name.str.contains(NEURO_PSYCH, na=False)]
    gene2path = (neuro.merge(
        nodes[nodes.gene_id.notna()][["gene_id", "gene_symbol"]].drop_duplicates(),
        left_on=kg.columns[0] if False else "gene_id", right_on="gene_id", how="inner"))
    print("신경,정신 KEGG 경로 %d개 | 연결된 유전자 %d개"
          % (neuro.pathway_id.nunique(), gene2path.gene_symbol.nunique()))

    dg = nodes[["drug", "gene_symbol", "evidence_grade"]].drop_duplicates()
    m = dg.merge(gene2path[["gene_symbol", "pathway_id", "pathway_name"]]
                 .drop_duplicates(), on="gene_symbol", how="inner")
    rows = []
    for (drug, pid), g in m.groupby(["drug", "pathway_id"]):
        rows.append({"drug": drug, "pathway_id": pid,
                     "pathway_name": g.pathway_name.iloc[0],
                     "n_genes": g.gene_symbol.nunique(),
                     "genes": ";".join(sorted(g.gene_symbol.unique())[:14]),
                     "best_evidence_grade": sorted(g.evidence_grade.unique())[0]})
    out = pd.DataFrame(rows)
    out["source_db"] = "KEGG REST pathway membership x drug-gene nodes"
    out["retrieved_date"] = RETRIEVED
    out["key_limitation"] = (
        "Pathway membership is an ANNOTATION. A drug whose target sits in the "
        "GABAergic synapse pathway is not thereby shown to perturb that pathway, and "
        "perturbing it is not the same as causing a psychiatric outcome. This supports "
        "plausibility, nothing stronger.")
    out.to_csv(os.path.join(DATA, "31_psych_pathway_membership.csv"),
               index=False, encoding="utf-8-sig")
    print("\n경로별 약물 수 상위")
    print(out.groupby(["pathway_id", "pathway_name"]).drug.nunique()
          .sort_values(ascending=False).head(10).to_string())
    return out


def faers_signals():
    tg = pd.read_csv(os.path.join(DATA, "01_incb_targets.csv"),
                     encoding="utf-8-sig").drop_duplicates("name_inn")
    ops = sorted(tg.loc[tg.grid_role == "opioid", "name_inn"].str.lower())
    bzs = sorted(tg.loc[tg.grid_role == "benzodiazepine_or_zdrug",
                        "name_inn"].str.lower())
    op_q = " OR ".join('patient.drug.medicinalproduct:"%s"' % x for x in ops)
    bz_q = " OR ".join('patient.drug.medicinalproduct:"%s"' % x for x in bzs)
    pair_q = "(%s) AND (%s)" % (op_q, bz_q)

    n_total = total("", "all") if False else total(
        'receivedate:[19000101 TO 20991231]', "all")
    n_pair = total(pair_q, "pair_all")
    print("\nFAERS 전체 %s | 격자 쌍 지명 %s" % (f"{n_total:,}", f"{n_pair:,}"))

    rows = []
    for pt in PSYCH_PT + CONTROL_PT:
        a = total('%s AND patient.reaction.reactionmeddrapt:"%s"' % (pair_q, pt),
                  "pair_rx:%s" % pt)
        g = total('patient.reaction.reactionmeddrapt:"%s"' % pt, "rx:%s" % pt)
        if a is None or g is None:
            continue
        b = max(0, n_pair - a)
        c = max(0, g - a)
        d = max(0, n_total - a - b - c)
        r, lo, hi, corr = ror(a, b, c, d)
        rows.append({"reaction_pt": pt,
                     "pt_group": "psychiatric" if pt in PSYCH_PT else "negative_control",
                     "n_pair_with_reaction": a,
                     "n_pair_reports": n_pair, "n_reaction_global": g,
                     "n_reports_global": n_total,
                     "ror": round(r, 3), "ror_lo95": round(lo, 3),
                     "ror_hi95": round(hi, 3),
                     "zero_cell_corrected": corr,
                     "signal": bool(lo > 1 and a >= 3)})
        print("   %-22s n=%7d  ROR %8.2f [%7.2f, %8.2f]%s"
              % (pt, a, r, lo, hi, "  *" if lo > 1 and a >= 3 else ""))

    out = pd.DataFrame(rows)
    out["source_db"] = "openFDA /drug/event.json (FAERS)"
    out["retrieved_date"] = RETRIEVED
    out["denominator_definition"] = "reports naming at least one grid opioid AND one grid benzodiazepine"
    out["key_limitation"] = (
        "CONFOUNDING BY INDICATION is decisive here and is not adjustable with these "
        "data. Benzodiazepines are prescribed for anxiety and insomnia, so anxiety or "
        "insomnia appearing as a co-reported event may be the reason for the "
        "prescription rather than an effect of it. Disproportionate reporting is also "
        "not incidence, risk or causality: FAERS has no exposure denominator. Queries "
        "are token matches and include combination products.")
    out.to_csv(os.path.join(DATA, "31_psych_faers_signals.csv"),
               index=False, encoding="utf-8-sig")
    # ── 기준선을 1 이 아니라 음성대조 분포로 잡는다 ────────────────────
    # 비교군이 FAERS 전체이므로 ROR>1 은 "정신과 사건"의 증거가 되지 못한다.
    # 통제약물을 쓰는 복잡한 환자의 보고는 무관한 사건도 더 많이 싣는다.
    # 실제로 음성대조 10개 중 9개가 ROR>1 로 "신호"가 된다.
    # 따라서 각 정신과 PT 를 음성대조 분포의 상한과 비교한다.
    ctl = out[out.pt_group == "negative_control"].ror
    base_hi = float(ctl.max())
    base_med = float(ctl.median())
    out["ror_over_control_median"] = (out.ror / base_med).round(2)
    out["exceeds_control_range"] = out.ror > base_hi
    out["baseline_note"] = (
        "Negative-control PTs (unrelated to psychiatry) span ROR %.2f-%.2f with median "
        "%.2f against the same comparator, so ROR > 1 alone is NOT evidence of a "
        "psychiatric association. exceeds_control_range marks terms above the entire "
        "control range; those are the only ones this project treats as specific."
        % (ctl.min(), base_hi, base_med))

    # 특이성 판정: 정신과 PT 의 ROR 중앙값이 대조군보다 뚜렷이 높은가
    ps = out[out.pt_group == "psychiatric"]
    ct = out[out.pt_group == "negative_control"]
    mp, mc = ps.ror.median(), ct.ror.median()
    ratio = mp / mc if mc else None
    out["specificity_check"] = (
        "Psychiatric PT median ROR %.2f vs negative-control PT median ROR %.2f "
        "(ratio %.2f). Every comparison here is against ALL of FAERS, so a general "
        "elevation across unrelated terms would mean the psychiatric elevation is not "
        "specific to psychiatric outcomes. %s"
        % (mp, mc, ratio,
           ("The psychiatric terms are elevated well above the controls, so the "
            "elevation is not merely a general reporting effect."
            if ratio and ratio >= 1.5 else
            "The controls are elevated to a similar degree, so these psychiatric "
            "signals should NOT be read as specific to psychiatric outcomes.")))
    out.to_csv(os.path.join(DATA, "31_psych_faers_signals.csv"),
               index=False, encoding="utf-8-sig")
    print("\n특이성 검사  정신과 ROR 중앙값 %.2f  vs  음성대조 %.2f  (비 %.2f)"
          % (mp, mc, ratio))
    print("음성대조 ROR 범위 %.2f - %.2f, 이 범위를 넘는 정신과 PT 만 특이적이다"
          % (ctl.min(), base_hi))
    spec = out[(out.pt_group == "psychiatric") & out.exceeds_control_range]
    print("\n대조군 범위를 넘는 정신과 PT %d / %d개"
          % (len(spec), (out.pt_group == "psychiatric").sum()))
    print(spec.sort_values("ror", ascending=False)[
        ["reaction_pt", "n_pair_with_reaction", "ror", "ror_lo95",
         "ror_over_control_median"]].to_string(index=False))
    print("신호 %d / %d개 PT | 요청 %d회"
          % (int(out.signal.sum()), len(out), NREQ[0]))
    return out


if __name__ == "__main__":
    pathways()
    faers_signals()
