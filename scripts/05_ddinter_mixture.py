# -*- coding: utf-8 -*-
"""DDInter 에서 **조합 자체에 매겨진 심각도** 를 가져온다.

왜 이것이 빠져 있었나
  지금까지의 근거는 전부 단일 물질이었다. FAERS 동시보고는 "같이 적혔다"
  이지 "같이 쓰면 위험하다" 가 아니고, Tox21 은 한 물질씩 측정한 값이다.
  **조합을 대상으로 누군가 판단을 내린 자료** 가 하나도 없었다.

DDInter 가 주는 것
  약물 쌍마다 Major / Moderate / Minor / Unknown 등급. 임상 문헌에서
  큐레이션된 것이라 우리 FAERS 계산과 **독립** 이다. 그래서 우리 순위가
  이것과 맞는지 틀리는지를 물을 수 있다. 맞으면 보강이고 틀리면 설명할
  거리가 생긴다. 어느 쪽이든 보고서가 할 말이 는다.

한계
  큐레이션 자료는 **문헌이 있는 쌍만** 담는다. 등급이 없다는 것은 안전하다는
  뜻이 아니라 아무도 적어 두지 않았다는 뜻이다. 이 구분을 출력에 남긴다.

출처  http://ddinter.scbdd.com/  ATC 코드별 CSV 14개
출력  data/05_ddinter_pairs.csv       우리 물질 쌍에 매겨진 등급
      data/05_ddinter_coverage.csv    쌍별로 등급이 있었는지 없었는지
"""
import io
import itertools
import os
import sys
import time
import urllib.request

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _openfda as of

DATA = of.DATA
RAW = os.path.join(DATA, "_parts", "ddinter")
RETRIEVED = time.strftime("%Y-%m-%d")
UA = "datamining-coursework/1.0 (python-urllib)"
URL = "http://ddinter.scbdd.com/static/media/download/ddinter_downloads_code_%s.csv"
CODES = list("ABCDGHJLMNPRSV")
PAGE = "http://ddinter.scbdd.com/ddinter/interact/%s/%s/"


def grab(code):
    os.makedirs(RAW, exist_ok=True)
    p = os.path.join(RAW, "ddinter_%s.csv" % code)
    if os.path.exists(p) and os.path.getsize(p) > 1000:
        return p
    req = urllib.request.Request(URL % code, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
    open(p, "wb").write(data)
    return p


def substances():
    """격자 물질 목록. 세 번째 계열이 다시 뽑히면 그대로 따라간다."""
    tgt = pd.read_csv(os.path.join(DATA, "01_incb_targets.csv"))
    out = []
    for _, r in tgt.iterrows():
        n = str(r.name_inn).lower().strip()
        if n and n != "nan":
            out.append((n, "opioid" if r.grid_role == "opioid" else "benzodiazepine"))
    p = os.path.join(DATA, "01b_third_class.csv")
    if os.path.exists(p):
        for _, r in pd.read_csv(p).iterrows():
            out.append((str(r["name"]).lower().strip(), "sedative"))
    return dict(sorted(set(out)))


def main():
    role = substances()
    names = set(role)
    print("물질 %d종, DDInter 파일 %d개를 받는다" % (len(names), len(CODES)))

    frames = []
    for c in CODES:
        p = grab(c)
        df = pd.read_csv(p, encoding="utf-8", on_bad_lines="skip")
        df["atc_code"] = c
        frames.append(df)
        print("   code %s: %d행" % (c, len(df)))
    allp = pd.concat(frames, ignore_index=True).drop_duplicates()
    print("DDInter 전체 %s쌍" % format(len(allp), ","))

    allp["a"] = allp.Drug_A.astype(str).str.lower().str.strip()
    allp["b"] = allp.Drug_B.astype(str).str.lower().str.strip()
    hit = allp[allp.a.isin(names) & allp.b.isin(names)].copy()
    # 방향을 없애고 한 쌍을 한 행으로
    hit["p1"] = hit[["a", "b"]].min(axis=1)
    hit["p2"] = hit[["a", "b"]].max(axis=1)
    hit = hit.sort_values("Level").drop_duplicates(["p1", "p2"])

    out = pd.DataFrame({
        "drug_a": hit.p1, "drug_b": hit.p2,
        "class_a": [role[x] for x in hit.p1], "class_b": [role[x] for x in hit.p2],
        "class_pair": ["-".join(sorted([role[x], role[y]]))
                       for x, y in zip(hit.p1, hit.p2)],
        "same_class": [role[x] == role[y] for x, y in zip(hit.p1, hit.p2)],
        "severity": hit.Level,
        "ddinter_id_a": hit.DDInterID_A, "ddinter_id_b": hit.DDInterID_B,
        "atc_code": hit.atc_code,
        "evidence_type": "curated clinical interaction severity",
        "evidence_grade": "B_curated",
        "observed_or_inferred": "observed",
        "source_db": "DDInter",
        "source_url": [PAGE % (x, y) for x, y in zip(hit.DDInterID_A, hit.DDInterID_B)],
        "retrieved_date": RETRIEVED,
        "limitation": ("a curated database holds only pairs someone wrote about; the "
                       "absence of a severity level means no record, not safety"),
    })
    out.to_csv(os.path.join(DATA, "05_ddinter_pairs.csv"),
               index=False, encoding="utf-8-sig")

    # 등급이 없는 쌍도 남긴다. 없다는 사실 자체가 결과다.
    have = set(zip(out.drug_a, out.drug_b))
    rows = []
    for x, y in itertools.combinations(sorted(names), 2):
        rows.append({"drug_a": x, "drug_b": y,
                     "class_pair": "-".join(sorted([role[x], role[y]])),
                     "same_class": role[x] == role[y],
                     "has_severity": (x, y) in have,
                     "severity": out.set_index(["drug_a", "drug_b"]).severity.get((x, y), ""),
                     "source_db": "DDInter", "retrieved_date": RETRIEVED})
    cov = pd.DataFrame(rows)
    cov.to_csv(os.path.join(DATA, "05_ddinter_coverage.csv"),
               index=False, encoding="utf-8-sig")

    print("\n우리 물질 쌍 중 등급이 있는 것 %d / 전체 %d쌍" % (len(out), len(cov)))
    print("\n계열 쌍별 심각도:")
    print(pd.crosstab(out.class_pair, out.severity).to_string())
    print("\n계열 쌍별 수록률:")
    print((cov.groupby("class_pair").has_severity.agg(["sum", "size"])
           .assign(pct=lambda t: (100 * t["sum"] / t["size"]).round(1))).to_string())


if __name__ == "__main__":
    main()
