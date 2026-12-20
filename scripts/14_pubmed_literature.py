# -*- coding: utf-8 -*-
"""
S4b, DB 밖 문헌. NCBI E-utilities (esearch + esummary).

왜 필요한가  (강의자료 w14 4쪽, 필수 내용 4)
  "DB 밖 논문,공신력 기관 자료. 출처 필수. 출처 불명 자료,블로그는 쓰지 않는다"
  critic 감사에서 6.3 절의 내용이 전부 **이미 쓴 DB 안 자료**였고 PMID/DOI 가
  0건이었다. 재료는 근거표에 이미 있었는데(CTD 행이 PubMed 링크 2,303건을
  들고 있다) 쓰지 않았다.

이 스크립트가 가져오는 것
  격자 상위 조합과 두 계열 일반에 대해 동료심사 문헌의 서지사항.
  초록 본문은 가져오지 않는다. 저작권 문제도 있고, 우리가 필요한 것은
  "이 주장을 뒷받침하는 문헌이 존재하며 여기서 확인할 수 있다" 이기 때문이다.
  한 행 = 한 문헌 = 한 주장. source_url 은 PubMed 의 영구 링크다.

예절
  NCBI 는 키 없이 초당 3건을 허용한다. 그 아래로 간다. tool 이름을 보내되
  이메일은 보내지 않는다(선택 항목이고, 사용자의 개인정보다).
  차단을 우회하지 않는다. 실패하면 사유를 파일에 남긴다.

출력 data/14_pubmed_literature.csv
     data/14_pubmed_gaps.csv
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
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
TOOL = "dswu-datamining-final"
PAUSE = 0.40                      # 초당 3건 아래로
RETRIEVED = time.strftime("%Y-%m-%d")

# 질의마다 "무엇을 묻는가" 를 적어 둔다. 근거표가 claim 으로 받을 문장이다.
QUERIES = [
    ("coexposure_risk",
     '("Analgesics, Opioid"[Mesh] OR opioid[tiab]) AND '
     '("Benzodiazepines"[Mesh] OR benzodiazepine[tiab]) AND '
     '("Respiratory Insufficiency"[Mesh] OR "respiratory depression"[tiab]) AND '
     'humans[Filter]',
     "Does the peer-reviewed literature report respiratory depression from "
     "opioid and benzodiazepine co-exposure in humans?"),
    ("pharmacovigilance_method",
     '("reporting odds ratio"[tiab] OR "disproportionality analysis"[tiab]) AND '
     '("Adverse Drug Reaction Reporting Systems"[Mesh] OR FAERS[tiab])',
     "Is the reporting odds ratio an established way to read a spontaneous "
     "report database, and what do its authors say it cannot measure?"),
    ("cyp_interaction",
     '("Cytochrome P-450 CYP3A4"[Mesh] OR CYP3A4[tiab]) AND '
     '("Drug Interactions"[Mesh]) AND '
     '("Benzodiazepines"[Mesh] OR "Analgesics, Opioid"[Mesh])',
     "Is competition at a shared cytochrome P450 isoform a documented route "
     "for an opioid and a benzodiazepine to interact?"),
    ("fda_boxed_warning",
     '("opioid"[tiab] AND "benzodiazepine"[tiab]) AND '
     '("boxed warning"[tiab] OR "black box warning"[tiab])',
     "Has the regulatory boxed warning on this class pair been examined in "
     "the literature, and with what effect?"),
]
PER_QUERY = 5


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": TOOL})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def esearch(term):
    q = urllib.parse.urlencode({
        "db": "pubmed", "term": term, "retmax": PER_QUERY,
        "retmode": "json", "sort": "relevance", "tool": TOOL})
    js = json.loads(get("%s/esearch.fcgi?%s" % (EUTILS, q)))
    res = js.get("esearchresult", {})
    return res.get("idlist", []), int(res.get("count", 0))


def esummary(pmids):
    q = urllib.parse.urlencode({
        "db": "pubmed", "id": ",".join(pmids), "retmode": "json", "tool": TOOL})
    js = json.loads(get("%s/esummary.fcgi?%s" % (EUTILS, q)))
    return js.get("result", {})


def main():
    rows, gaps = [], []
    for key, term, question in QUERIES:
        print("질의 %s" % key)
        try:
            ids, total = esearch(term)
            time.sleep(PAUSE)
        except Exception as e:
            gaps.append({"query": key, "reason": "esearch 실패: %s" % e,
                         "retrieved_date": RETRIEVED})
            print("   실패: %s" % e)
            continue
        if not ids:
            gaps.append({"query": key, "reason": "일치하는 문헌 없음 (count=0)",
                         "retrieved_date": RETRIEVED})
            print("   0건")
            continue
        try:
            summ = esummary(ids)
            time.sleep(PAUSE)
        except Exception as e:
            gaps.append({"query": key, "reason": "esummary 실패: %s" % e,
                         "retrieved_date": RETRIEVED})
            continue
        for pmid in ids:
            r = summ.get(pmid) or {}
            if not r:
                continue
            doi = ""
            for aid in r.get("articleids", []):
                if aid.get("idtype") == "doi":
                    doi = aid.get("value", "")
            au = r.get("authors") or []
            first = au[0].get("name", "") if au else ""
            rows.append({
                "claim_group": key,
                "question_it_answers": question,
                "pmid": pmid,
                "doi": doi,
                "first_author": first,
                "n_authors": len(au),
                "year": (r.get("pubdate") or "")[:4],
                "journal": r.get("source", ""),
                "title": (r.get("title") or "").rstrip("."),
                "publication_type": "; ".join(r.get("pubtype") or []),
                "n_matching_records_in_pubmed": total,
                "search_term": term,
                "source_db": "PubMed (NCBI E-utilities)",
                "source_url": "https://pubmed.ncbi.nlm.nih.gov/%s/" % pmid,
                "retrieved_date": RETRIEVED,
                "record_unit": "one indexed article",
                "key_limitation":
                    "Bibliographic metadata only. The abstract and full text were "
                    "not retrieved, so this row records that the article exists and "
                    "what it is indexed as, not what it concluded. Relevance ranking "
                    "is PubMed's, not an appraisal of quality.",
            })
        print("   %d건 (PubMed 전체 일치 %d건)" % (len(ids), total))

    for name, data, cols in [
            ("14_pubmed_literature.csv", rows, None),
            ("14_pubmed_gaps.csv", gaps, ["query", "reason", "retrieved_date"])]:
        p = os.path.join(DATA, name)
        hdr = cols or (list(data[0].keys()) if data else ["note"])
        with open(p, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=hdr)
            w.writeheader()
            w.writerows(data)
        print("%s  %d행" % (name, len(data)))


if __name__ == "__main__":
    main()
