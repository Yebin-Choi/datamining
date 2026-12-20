# -*- coding: utf-8 -*-
"""47 이 받아온 문헌을 주제 적합성으로 걸러 **표시한다**. 지우지 않는다.

왜 필요한가
  47 은 Europe PMC 를 인용수 내림차순으로 받았다. 인용수는 영향력이지 주제
  적합성이 아니다. 그래서 `pyrethroid_pbo_synergy` 축의 최상위가 이렇게 나왔다.

    1,936회  Sexually Transmitted Infections Treatment Guidelines, 2021
    1,476회  Sexually transmitted diseases treatment guidelines, 2015
    1,002회  Recent advances in 2D and 3D in vitro systems using primary hepatocytes

  첫 둘은 permethrin 이 옴·이 치료에 쓰이기 때문에 질의에 걸린 것이다. 검색은
  제대로 작동했고 논문도 진짜다. 다만 **우리가 묻는 것과 다른 것을 다룬다.**

  이 상태로 "PBO 상승작용 문헌 187건을 모았다" 고 쓰면 그 187 은 거짓 숫자다.
  과제는 출처 불명 자료를 쓰지 말라고 하는데, 출처가 분명해도 **주제가 다른**
  문헌을 근거로 세우는 것은 같은 종류의 잘못이다.

무엇을 하는가
  축마다 그 축이 실제로 묻는 낱말 집합을 두고 제목에서 찾는다. 맞으면
  `topic_match=True`, 아니면 False 로 **표시만** 한다. 행은 지우지 않는다.
  지우면 몇 건을 왜 뺐는지 아무도 확인할 수 없기 때문이다(#6 과 같은 원칙).

  그리고 중복을 센다. 같은 PMID 가 Europe PMC 와 PubMed 양쪽에서 와서 두 행이
  되는 경우가 있다. 문헌 '건수' 를 말할 때는 고유 PMID 로 세야 한다.

한계
  제목만 본다. 초록을 받지 않았으므로 제목에 낱말이 없고 본문에서만 다루는
  논문은 False 가 된다. 즉 이 거름은 **정밀도를 위해 재현율을 버린다.**
  False 는 '관련 없음' 이 아니라 '제목으로는 확인되지 않음' 이다.
  그래서 지우지 않고 표시만 하는 것이다.

입력  data/47_literature_mixture.csv
출력  data/47b_literature_screened.csv   topic_match 와 matched_terms 가 붙은 전체
      data/47b_relevance_summary.csv     축별 적합/부적합 건수
"""
import os
import re
import sys
import time

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
TODAY = time.strftime("%Y-%m-%d")

# 축마다 '이 축이 실제로 묻는 것' 의 낱말. 넓게 잡되 축 밖으로는 안 나가게 한다.
AXIS_TERMS = {
    "pyrethroid_pbo_synergy": [
        "piperonyl", "pbo", "synergis", "pyrethroid", "pyrethrin", "permethrin",
        "deltamethrin", "cypermethrin", "prallethrin", "bifenthrin",
        "cyhalothrin", "phenothrin", "transfluthrin", "metofluthrin",
        "etofenprox", "imiprothrin",
    ],
    "cyp_mediated_interaction": [
        "cyp", "cytochrome p450", "p450", "metabolic interaction",
        "drug interaction", "drug-drug interaction", "inhibitor", "inhibition",
        "induction", "microsomal", "biotransformation", "clearance",
    ],
    # 'receptor', 'neuro', 'channel' 같은 낱말은 뺐다. 그것들을 넣으면
    # 신경과학 총설 전부가 걸린다("Neurotrophins: roles in neuronal development",
    # "Lactobacillus ... regulates central GABA receptor"). 우리가 묻는 것은
    # **전압의존 나트륨통로와 GABA-A 라는 특정 표적**이다.
    "shared_neuro_target": [
        "sodium channel", "nav1", "scn1", "scn2", "scn8", "scn9",
        "voltage-gated", "voltage gated", "gaba-a", "gabaa", "gabra",
        "gabaergic", "neurotox",
    ],
    "cumulative_risk_assessment": [
        "cumulative", "mixture", "combined exposure", "multiple chemical",
        "co-exposure", "coexposure", "aggregate exposure", "assessment group",
        "risk assessment",
    ],
}

# 좁은 축의 낱말은 그 자체로 주제를 고정하지만, 넓은 축(CYP, 누적위해)은
# 낱말 하나로는 의약 일반 문헌까지 들어온다. 그래서 그 두 축에는 **맥락 낱말**을
# 하나 더 요구한 엄격판을 같이 낸다. 인용할 때는 엄격판을 쓴다.
CONTEXT_TERMS = [
    "pesticide", "insecticide", "pyrethroid", "pyrethrin", "permethrin",
    "deltamethrin", "cypermethrin", "piperonyl", "prallethrin",
    "benzodiazepine", "opioid", "sedative", "hypnotic", "zolpidem",
    "midazolam", "diazepam", "morphine", "fentanyl", "methadone",
    "toxic", "exposure", "mixture", "synergis", "neurotox",
]
STRICT_AXES = {"cyp_mediated_interaction", "shared_neuro_target",
               "cumulative_risk_assessment", "pyrethroid_pbo_synergy"}

LIMIT = (
    "topic_match is decided from the title alone, because abstracts were not "
    "retrieved. False means the title does not confirm the topic, not that the "
    "article is irrelevant; the screen favours precision over recall and no row is "
    "removed. A count of articles must use distinct PMIDs, because one article can "
    "appear twice when both Europe PMC and PubMed return it."
)


def main():
    fp = os.path.join(DATA, "47_literature_mixture.csv")
    if not os.path.exists(fp):
        print("47_literature_mixture.csv 가 없다. 47 을 먼저 돌린다.")
        return 1
    d = pd.read_csv(fp, encoding="utf-8-sig", low_memory=False)
    print("문헌 %d행, 고유 PMID %d개"
          % (len(d), d.pmid.dropna().nunique()))

    t = d.title.astype(str).str.lower()
    match, terms = [], []
    for i, ax in enumerate(d.evidence_axis.astype(str)):
        words = AXIS_TERMS.get(ax, [])
        hit = [w for w in words if w in t.iloc[i]]
        match.append(bool(hit))
        terms.append(";".join(hit))
    d["topic_match"] = match
    d["matched_terms"] = terms

    ctx, strict = [], []
    for i, ax in enumerate(d.evidence_axis.astype(str)):
        hit = [w for w in CONTEXT_TERMS if w in t.iloc[i]]
        ctx.append(";".join(hit))
        strict.append(bool(match[i]) and (bool(hit) or ax not in STRICT_AXES))
    d["matched_context_terms"] = ctx
    d["topic_match_strict"] = strict
    d["screen_rule"] = "title contains an axis term (see 47b AXIS_TERMS)"
    d["screened_on"] = TODAY
    d["screen_limitation"] = LIMIT

    out = os.path.join(DATA, "47b_literature_screened.csv")
    d.to_csv(out, index=False, encoding="utf-8-sig")

    rows = []
    for ax, g in d.groupby("evidence_axis"):
        on = g[g.topic_match]
        rows.append({
            "evidence_axis": ax,
            "n_rows": len(g),
            "n_rows_topic_match": int(g.topic_match.sum()),
            "n_unique_articles": int(g.pmid.dropna().nunique()),
            "n_unique_articles_topic_match": int(on.pmid.dropna().nunique()),
            "n_unique_articles_strict": int(
                g[g.topic_match_strict].pmid.dropna().nunique()),
            "share_topic_match": round(float(g.topic_match.mean()), 3),
            "share_strict": round(float(g.topic_match_strict.mean()), 3),
            "source_db": "derived from 47_literature_mixture.csv",
            "retrieved_date": TODAY,
            "limitation": LIMIT,
        })
    s = pd.DataFrame(rows).sort_values("evidence_axis")
    s.to_csv(os.path.join(DATA, "47b_relevance_summary.csv"),
             index=False, encoding="utf-8-sig")

    print()
    print(s[["evidence_axis", "n_rows", "n_unique_articles_topic_match",
             "n_unique_articles_strict", "share_strict"]]
          .to_string(index=False))
    print("\n주제 적합 고유 논문 %d건 (전체 고유 %d건)"
          % (d[d.topic_match].pmid.dropna().nunique(),
             d.pmid.dropna().nunique()))
    print("\n엄격 기준 상위 (인용수순):")
    top = (d[d.topic_match_strict].drop_duplicates("pmid")
             .sort_values("cited_by_count", ascending=False).head(8))
    for _, r in top.iterrows():
        print("  %-4s %-6s %s" % (r.pub_year, r.cited_by_count,
                                  str(r.title)[:86]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
