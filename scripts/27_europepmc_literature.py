# -*- coding: utf-8 -*-
"""
Europe PMC 로 문헌 근거를 계열 쌍 x 결과축 격자로 모은다.

왜 필요한가
  14_pubmed_literature.csv 는 19행뿐이다. 근거표 규칙(한 행 = 한 주장,
  source_url 필수)은 지켰지만 양이 결론을 받치지 못한다. 그리고 지금까지의
  문헌 수집은 "오피오이드 + 벤조디아제핀" 한 조합만 찾았다.

  이 프로젝트의 주장은 계열 쌍 여섯 개와 결과축 세 개에 걸쳐 있으므로,
  문헌도 그 격자대로 세어야 한다. 어느 칸이 문헌으로 받쳐지고 어느 칸이
  비어 있는지가 그 자체로 결과다.

  Europe PMC 를 쓰는 이유는 PubMed 초록뿐 아니라 전문과 전임상 문헌까지
  같은 질의로 덮고, 키 없이 쓸 수 있고, 인용수와 공개 전문 여부를 함께
  주기 때문이다.

방법
  계열 쌍 6개 x 결과축 3개 = 18칸마다 질의를 만들고, 칸마다 상위 문헌을
  받는다. 계열은 ATC 로 확인된 어휘를 쓴다. 한 행 = 한 문헌 x 한 칸이고
  source_url 은 그 문헌의 Europe PMC 레코드다.

한계
  검색 건수는 그 조합을 다룬 연구의 수가 아니라 그 단어들이 같이 나온 문헌의
  수다. 초록에 두 계열이 언급되기만 해도 걸린다. 문헌이 많다고 위험이 큰 것이
  아니라 연구 관심이 컸다는 뜻이며, 이 프로젝트의 결론(주목이 신호를 만든다)과
  같은 편향을 문헌도 공유한다. 그래서 건수는 **주목의 지표로만** 읽는다.
"""
import csv
import json
import os
import sys
import time
import urllib.parse
import urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
TODAY = time.strftime("%Y-%m-%d")

API = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
PER_CELL = 25
LIMIT = ("검색 건수는 연구 수가 아니라 단어 공기 빈도다. 초록에 언급만 되어도 걸린다. "
         "문헌량은 위험이 아니라 연구 관심의 지표이며, 이 프로젝트가 지적하는 "
         "주목 편향을 문헌도 공유한다.")

CLASS_TERMS = {
    "benzodiazepine": '("benzodiazepine" OR "benzodiazepines")',
    "opioid": '("opioid" OR "opioids" OR "opiate")',
    "sedative": '("barbiturate" OR "barbiturates" OR "sedative-hypnotic" '
                'OR "z-drug" OR "carisoprodol" OR "meprobamate" OR "sodium oxybate")',
}
OUTCOME_TERMS = {
    "respiratory": '("respiratory depression" OR "respiratory failure" OR '
                   '"apnoea" OR "apnea" OR "hypoventilation" OR "respiratory arrest")',
    "neurotoxicity": '("neurotoxicity" OR "cognitive impairment" OR "delirium" '
                     'OR "encephalopathy" OR "sedation" OR "coma")',
    "death": '("mortality" OR "overdose death" OR "fatal overdose" OR "death")',
}
PAIRS = [("benzodiazepine", "benzodiazepine"), ("benzodiazepine", "opioid"),
         ("benzodiazepine", "sedative"), ("opioid", "opioid"),
         ("opioid", "sedative"), ("sedative", "sedative")]


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:
            if i == tries - 1:
                return {"__error__": str(e)}
            time.sleep(2.0 * (i + 1))
    return {"__error__": "unreachable"}


def main():
    rows, cov, gaps = [], [], []
    for ca, cb in PAIRS:
        for og, oterm in OUTCOME_TERMS.items():
            if ca == cb:
                combo = '%s AND ("combination" OR "concomitant" OR "co-prescri*" ' \
                        'OR "polypharmacy")' % CLASS_TERMS[ca]
            else:
                combo = "%s AND %s" % (CLASS_TERMS[ca], CLASS_TERMS[cb])
            q = "(%s) AND (%s)" % (combo, oterm)
            url = "%s?%s" % (API, urllib.parse.urlencode(
                {"query": q, "format": "json", "pageSize": str(PER_CELL),
                 "resultType": "core", "sort": "CITED desc"}))
            res = get(url)
            cell = "%s-%s | %s" % tuple(sorted([ca, cb])) + (" | %s" % og) \
                if False else "%s | %s" % ("-".join(sorted([ca, cb])), og)
            if "__error__" in res:
                gaps.append({"cell": cell, "reason": "request_failed",
                             "detail": res["__error__"][:200]})
                continue
            hits = int(res.get("hitCount", 0) or 0)
            results = ((res.get("resultList") or {}).get("result") or [])
            cov.append({
                "class_pair": "-".join(sorted([ca, cb])), "ao_group": og,
                "query": q, "hit_count": hits, "n_retrieved": len(results),
                "source_db": "Europe PMC REST (search)",
                "source_url": "https://europepmc.org/search?query="
                              + urllib.parse.quote(q),
                "retrieved_date": TODAY, "limitation": LIMIT,
            })
            for r in results:
                pid = r.get("pmid") or ""
                pmcid = r.get("pmcid") or ""
                eid = r.get("id") or ""
                src = r.get("source") or ""
                if pid:
                    u = "https://europepmc.org/article/MED/" + pid
                elif pmcid:
                    u = "https://europepmc.org/article/PMC/" + pmcid
                else:
                    u = "https://europepmc.org/article/%s/%s" % (src, eid)
                rows.append({
                    "class_pair": "-".join(sorted([ca, cb])), "ao_group": og,
                    "pmid": pid, "pmcid": pmcid, "doi": r.get("doi", ""),
                    "title": (r.get("title") or "")[:300],
                    "journal": ((r.get("journalInfo") or {}).get("journal") or {})
                               .get("title", ""),
                    "pub_year": r.get("pubYear", ""),
                    "pub_type": "; ".join((r.get("pubTypeList") or {})
                                          .get("pubType", []))[:120],
                    "cited_by_count": r.get("citedByCount", ""),
                    "is_open_access": r.get("isOpenAccess", ""),
                    "hit_count_for_cell": hits,
                    "source_db": "Europe PMC REST (search, sorted by citations)",
                    "source_url": u,
                    "retrieved_date": TODAY, "limitation": LIMIT,
                })
            print("  %-32s %-14s 전체 %-7d 받음 %d"
                  % ("-".join(sorted([ca, cb])), og, hits, len(results)))
            time.sleep(0.5)

    def dump(name, data, cols=None):
        p = os.path.join(DATA, name)
        c = cols or (list(data[0].keys()) if data else [])
        with open(p, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=c, restval="")
            w.writeheader()
            w.writerows(data)
        return p

    p1 = dump("27_europepmc_literature.csv", rows)
    p2 = dump("27_europepmc_coverage.csv", cov)
    p3 = dump("27_europepmc_gaps.csv", gaps, ["cell", "reason", "detail"])

    print("\n문헌 행 %d, 서로 다른 문헌 %d, 칸 %d개"
          % (len(rows), len({(r["pmid"], r["pmcid"], r["doi"]) for r in rows}),
             len(cov)))
    print("\n계열 쌍 x 결과축 문헌 건수 격자 (주목의 지표로만 읽는다)")
    ogs = list(OUTCOME_TERMS)
    print("%-32s %s" % ("", "  ".join("%12s" % o for o in ogs)))
    for cp in sorted({c["class_pair"] for c in cov}):
        line = []
        for o in ogs:
            v = [c["hit_count"] for c in cov
                 if c["class_pair"] == cp and c["ao_group"] == o]
            line.append("%12s" % (v[0] if v else "-"))
        print("%-32s %s" % (cp, "  ".join(line)))
    empty = [(c["class_pair"], c["ao_group"]) for c in cov if c["hit_count"] == 0]
    print("\n문헌이 0건인 칸 %d개: %s" % (len(empty), empty or "없음"))
    print("저장: %s / %s / %s" % (p1, p2, p3))


if __name__ == "__main__":
    main()
