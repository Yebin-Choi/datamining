# -*- coding: utf-8 -*-
"""
GEO 에서 이 물질들을 다룬 발현 실험이 실제로 있는지 센다 (강의 w8-1).

왜 필요한가
  w8-1 은 GEO 를 다룬다. 이 프로젝트에는 발현 데이터가 한 줄도 없었다.
  여기서 GEO 를 쓰는 목적은 발현값을 분석하는 것이 아니라, 물질마다
  "사람 조직에서의 발현 실험이 존재하는가" 를 세는 것이다. 이것 자체가
  증거 가용성의 지도이고, 어떤 물질이 기전 연구에서 통째로 비어 있는지를
  보여 준다. w8-2 의 "문서화된 공백도 결과다" 를 그대로 따른다.

방법
  E-utilities esearch(db=gds) 로 물질명을 질의하고 esummary 로 메타데이터를
  받는다. 종을 반드시 기록한다. 사람 실험과 쥐 실험을 한 칸에 섞지 않는다.

한계
  검색어 일치지 "그 물질을 처리한 실험" 의 보장이 아니다. 제목이나 요약에
  이름이 나온 것만으로도 걸린다. 건수는 상한선이고, 종 구분 없이 합치면
  안 된다. 결과값은 여기서 전혀 읽지 않는다.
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

EUT = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
TOOL = "dswu_datamining_final"      # 연락처(이메일)는 보내지 않는다
RETMAX = 60
LIMIT = ("검색어 일치지 '그 물질을 처리한 실험'의 보장이 아니다. 제목/요약에 "
         "이름만 나와도 걸린다. 건수는 상한선이며 종을 섞어 합치면 안 된다.")

ALIAS = {
    "gamma-hydroxybutiric acid": ["gamma-hydroxybutyric acid", "sodium oxybate"],
    "pethidine": ["meperidine"], "methylphenobarbital": ["mephobarbital"],
}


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
    subs = []
    with open(os.path.join(DATA, "03d_class_singles.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            subs.append((r["substance"].strip(), r.get("grid_class", "").strip()))

    rows, gaps, summary = [], [], []
    for i, (sub, klass) in enumerate(subs, 1):
        names = [sub] + ALIAS.get(sub.lower(), [])
        term = " OR ".join('"%s"[All Fields]' % n for n in names)
        q = {"db": "gds", "term": term, "retmax": str(RETMAX),
             "retmode": "json", "tool": TOOL}
        res = get(EUT + "esearch.fcgi?" + urllib.parse.urlencode(q))
        if "__error__" in res:
            gaps.append({"substance": sub, "reason": "esearch_failed",
                         "detail": res["__error__"][:200]})
            continue
        er = res.get("esearchresult") or {}
        total = int(er.get("count", "0") or 0)
        ids = er.get("idlist") or []
        summary.append({"substance": sub, "grid_class": klass,
                        "queried_names": "; ".join(names),
                        "n_geo_series_total": total,
                        "n_retrieved": len(ids),
                        "source_db": "NCBI GEO DataSets (E-utilities esearch db=gds)",
                        "source_url": "https://www.ncbi.nlm.nih.gov/gds/?term="
                                      + urllib.parse.quote(term),
                        "retrieved_date": TODAY, "limitation": LIMIT})
        if not ids:
            gaps.append({"substance": sub, "reason": "no_geo_record", "detail": ""})
            print("  %2d/%d %-28s 0건" % (i, len(subs), sub))
            continue

        time.sleep(0.4)
        sres = get(EUT + "esummary.fcgi?" + urllib.parse.urlencode(
            {"db": "gds", "id": ",".join(ids), "retmode": "json", "tool": TOOL}))
        if "__error__" in sres:
            gaps.append({"substance": sub, "reason": "esummary_failed",
                         "detail": sres["__error__"][:200]})
            continue
        res_obj = sres.get("result") or {}
        for uid in res_obj.get("uids") or []:
            d = res_obj.get(uid) or {}
            acc = d.get("accession", "")
            rows.append({
                "substance": sub, "grid_class": klass, "geo_uid": uid,
                "accession": acc, "title": (d.get("title") or "")[:300],
                "organism": d.get("taxon", ""), "entry_type": d.get("entrytype", ""),
                "gds_type": d.get("gdstype", ""),
                "n_samples": d.get("n_samples", ""),
                "pubmed_ids": "; ".join(str(x) for x in (d.get("pubmedids") or [])),
                "gpl": d.get("gpl", ""), "pdat": d.get("pdat", ""),
                "is_human": "Homo sapiens" in (d.get("taxon") or ""),
                "source_db": "NCBI GEO DataSets (E-utilities esummary db=gds)",
                "source_url": "https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=" + acc,
                "retrieved_date": TODAY, "limitation": LIMIT,
            })
        print("  %2d/%d %-28s 전체 %-6d 받음 %d" % (i, len(subs), sub, total, len(ids)))
        time.sleep(0.4)

    p = os.path.join(DATA, "19_geo_datasets.csv")
    cols = ["substance", "grid_class", "geo_uid", "accession", "title", "organism",
            "entry_type", "gds_type", "n_samples", "pubmed_ids", "gpl", "pdat",
            "is_human", "source_db", "source_url", "retrieved_date", "limitation"]
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    ps = os.path.join(DATA, "19_geo_coverage.csv")
    with open(ps, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()) if summary else
                           ["substance", "grid_class", "queried_names",
                            "n_geo_series_total", "n_retrieved", "source_db",
                            "source_url", "retrieved_date", "limitation"])
        w.writeheader()
        w.writerows(summary)

    pg = os.path.join(DATA, "19_geo_gaps.csv")
    with open(pg, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["substance", "reason", "detail"])
        w.writeheader()
        w.writerows(gaps)

    print("\n받은 GEO 레코드 %d행, 사람 실험 %d행"
          % (len(rows), sum(1 for r in rows if r["is_human"])))
    print("전체 건수 기준 상위:")
    for s in sorted(summary, key=lambda x: -x["n_geo_series_total"])[:10]:
        print("   %-28s %-16s %d" % (s["substance"], s["grid_class"],
                                     s["n_geo_series_total"]))
    zero = [s["substance"] for s in summary if s["n_geo_series_total"] == 0]
    print("GEO 에 기록이 전혀 없는 물질 %d개: %s" % (len(zero), ", ".join(zero)))
    print("저장: %s / %s / %s" % (p, ps, pg))


if __name__ == "__main__":
    main()
