# -*- coding: utf-8 -*-
"""
CTD 화학물질-질병 연관을 공식 배포 파일에서 받는다 (신경독성 결과축 보강).

왜 필요한가
  04c 에서 CTD 는 화학물질-유전자 관계만 썼다. CTD 에는 화학물질-질병 연관도
  있고, 여기에 신경계 질환과 호흡 관련 질환이 들어 있다. 이건 우리 결과축
  (신경독성, 호흡)에 대한 큐레이션된 외부 근거다.

  ctdbase.org 의 batchQuery 화면은 비로그인 요청에 HTML 을 돌려주므로(이미
  기록된 사실) 우회하지 않고 공식 배포 파일을 받아 쓴다.

가장 중요한 구분
  DirectEvidence 열이 세 가지다.
    marker/mechanism : 그 물질이 그 질병의 표지자이거나 기전에 관여한다
    therapeutic      : 그 물질이 그 질병을 **치료**한다
    (빈 칸)          : 직접 증거가 아니라 유전자를 거쳐 **추론**된 연관
  이 셋을 합치면 "디아제팜이 경련과 연관" 같은 행이 독성 근거처럼 보인다.
  실제로는 치료다. 합치지 않고 등급으로 나눠 센다.

한계
  추론 연관(InferenceScore)은 공유 유전자 수에 기반한 것이라 인과가 아니다.
  OrganismTerms 가 비어 있는 행도 많아 종을 확정할 수 없는 경우가 있고,
  그런 행은 종 미상으로 남긴다. CTD 이용 조건상 출판물에는 CTD 인용이 필요하다.
"""
import csv
import gzip
import os
import re
import sys
import time

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
SRC = os.path.join(DATA, "_parts", "ctd", "CTD_chemicals_diseases.csv.gz")
TODAY = time.strftime("%Y-%m-%d")

NEURO_DIS = re.compile(
    r"nerv\w*|neuro\w*|neural|brain|cerebr\w*|encephal\w*|seizure|epilep\w*|"
    r"coma|consciousness|cognit\w*|dementia|amnesia|ataxia|tremor|myoclon\w*|"
    r"sedation|somnolence|sleep|hypnot\w*|delirium|psychomotor|dysarthria|"
    r"substance.related|drug depend\w*|addict\w*|withdrawal", re.I)
RESP_DIS = re.compile(
    r"respirat\w*|apnea|apnoea|hypoventilat\w*|hypoxia|asphyx\w*|"
    r"pulmonary insufficien\w*|lung diseases", re.I)

LIMIT = ("DirectEvidence 가 marker/mechanism, therapeutic, 추론 세 가지로 다르다. "
         "합치면 치료 근거가 독성 근거처럼 보인다. 추론 연관은 공유 유전자 수 기반이라 "
         "인과가 아니다. CTD 인용 조건이 있다.")

ALIAS = {
    "gamma-hydroxybutiric acid": ["sodium oxybate", "gamma-hydroxybutyric acid",
                                  "oxybate sodium", "hydroxybutyrate"],
    "pethidine": ["meperidine"], "methylphenobarbital": ["mephobarbital"],
}


def main():
    if not os.path.exists(SRC):
        raise SystemExit("CTD 배포 파일이 없다: " + SRC)

    subs = {}
    with open(os.path.join(DATA, "03d_class_singles.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            subs[r["substance"].strip().lower()] = r.get("grid_class", "").strip()

    name_to_sub = {}
    for s in subs:
        for n in [s] + [a.lower() for a in ALIAS.get(s, [])]:
            name_to_sub[n] = s

    cas_to_sub = {}
    p = os.path.join(DATA, "01_incb_targets.csv")
    if os.path.exists(p):
        with open(p, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                nm = (r.get("requested_name") or "").strip().lower()
                c = (r.get("cas_incb") or "").strip()
                if nm in subs and c:
                    cas_to_sub[c] = nm

    rows, subset = [], []
    seen_sub = set()
    n_read = 0
    with gzip.open(SRC, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("#"):
                continue
            n_read += 1
            p_ = next(csv.reader([line.rstrip("\n")]))
            if len(p_) < 11:
                continue
            (cname, cid, cas, dname, did, direct, orgs, gene, score,
             omim, pmids) = p_[:11]
            key = name_to_sub.get(cname.strip().lower()) or cas_to_sub.get(cas.strip())
            if not key:
                continue
            seen_sub.add(key)
            grade = ("direct_" + direct.strip().replace("/", "_")) if direct.strip() \
                else "inferred_via_gene"
            rec = {
                "substance": key, "grid_class": subs[key],
                "ctd_chemical_name": cname, "ctd_chemical_id": cid, "casrn": cas,
                "disease_name": dname, "disease_id": did,
                "direct_evidence": direct.strip(),
                "evidence_grade": grade,
                "organism_terms": orgs,
                "inference_gene": gene, "inference_score": score,
                "n_pubmed": len([x for x in pmids.split("|") if x.strip()]),
                "pubmed_ids": pmids[:200],
                "is_nervous_system": bool(NEURO_DIS.search(dname)),
                "is_respiratory": bool(RESP_DIS.search(dname)),
                "source_db": "CTD chemicals-diseases (official bulk distribution)",
                "source_url": "https://ctdbase.org/detail.go?type=chem&acc=" + cid,
                "retrieved_date": TODAY, "limitation": LIMIT,
            }
            rows.append(rec)
            if rec["is_nervous_system"] or rec["is_respiratory"]:
                subset.append(rec)
            if n_read % 5000000 == 0:
                print("  읽은 행 %d만, 우리 물질 %d행" % (n_read // 10000, len(rows)))

    cols = list(rows[0].keys()) if rows else []
    p1 = os.path.join(DATA, "24_ctd_diseases_all.csv")
    with open(p1, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    p2 = os.path.join(DATA, "24_ctd_diseases_neuro_resp.csv")
    with open(p2, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(subset)

    missing = sorted(set(subs) - seen_sub)
    pg = os.path.join(DATA, "24_ctd_gaps.csv")
    with open(pg, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["substance", "reason"])
        w.writeheader()
        w.writerows([{"substance": m, "reason": "no_ctd_chemical_match"}
                     for m in missing])

    print("\n배포 파일 %d행을 읽어 우리 물질 %d행" % (n_read, len(rows)))
    print("물질 %d / %d 가 CTD 에 있다. 없는 것: %s"
          % (len(seen_sub), len(subs), ", ".join(missing) or "없음"))

    print("\n증거 등급별 행 수 (합치면 안 되는 이유)")
    byg = {}
    for r in rows:
        byg[r["evidence_grade"]] = byg.get(r["evidence_grade"], 0) + 1
    for g, n in sorted(byg.items(), key=lambda x: -x[1]):
        print("   %-28s %d" % (g, n))

    print("\n신경계 질환, 증거 등급별 (물질, 질병) 칸")
    for g in sorted(byg):
        cells = {(r["substance"], r["disease_name"]) for r in subset
                 if r["is_nervous_system"] and r["evidence_grade"] == g}
        if cells:
            print("   %-28s %d" % (g, len(cells)))
    print("\n호흡 질환, 증거 등급별 (물질, 질병) 칸")
    for g in sorted(byg):
        cells = {(r["substance"], r["disease_name"]) for r in subset
                 if r["is_respiratory"] and r["evidence_grade"] == g}
        if cells:
            print("   %-28s %d" % (g, len(cells)))

    print("\n직접 증거(marker/mechanism)로 호흡 질환이 붙은 (물질, 질병)")
    for r in sorted({(r["substance"], r["disease_name"]) for r in subset
                     if r["is_respiratory"]
                     and r["direct_evidence"] == "marker/mechanism"}):
        print("   %-26s %s" % r)
    print("\n저장: %s / %s / %s" % (p1, p2, pg))


if __name__ == "__main__":
    main()
