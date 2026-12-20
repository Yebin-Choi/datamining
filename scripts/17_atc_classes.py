# -*- coding: utf-8 -*-
"""
RxNav 로 WHO ATC 분류를 받아 우리 계열 배정을 외부 기준과 대조한다.

왜 필요한가
  grid_class (benzodiazepine / opioid / sedative_hypnotic) 는 우리가 손으로
  붙인 꼬리표다. 그런데 보고서의 중심 주장이 "계열에 따라 다르다" 이므로,
  그 꼬리표가 틀리면 주장 전체가 무너진다. 꼬리표를 꼬리표로 검증할 수는 없으니
  외부 표준 분류(WHO ATC)를 독립적으로 받아 대조한다.

  이건 데이터를 더 모으는 일인 동시에 이미 한 분석의 전제를 검사하는 일이다.

방법
  RxNav(미국 국립의학도서관)의 rxclass byDrugName 에 relaSource=ATC 로 질의한다.
  ATC 4단계 코드(예: N05BA 벤조디아제핀 유도체, N02A 오피오이드)를 받아
  우리 계열과 맞는지 행마다 적는다. 맞지 않는 것을 지우지 않고 남긴다.

한계
  ATC 는 치료 용도 기준 분류지 약리 기전 분류가 아니다. 같은 기전이라도 용도가
  다르면 다른 코드를 받는다 (예: 클로나제팜은 항경련제 N03AE 로도 분류된다).
  따라서 불일치가 곧 우리 배정의 오류는 아니다. 불일치는 두 분류 체계가 다른
  것을 재고 있다는 뜻일 수 있고, 어느 쪽인지는 코드를 보고 판단해야 한다.
  RxNav 는 미국에서 쓰이는 이름 위주라 미등재 물질은 잡히지 않는다.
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

API = "https://rxnav.nlm.nih.gov/REST/rxclass/class/byDrugName.json"
LIMIT = ("ATC 는 치료 용도 기준 분류지 기전 분류가 아니다. 불일치가 곧 우리 배정의 "
         "오류는 아니다. RxNav 는 미국 등재명 위주라 미등재 물질은 잡히지 않는다.")

ALIAS = {
    "gamma-hydroxybutiric acid": ["sodium oxybate", "gamma-hydroxybutyric acid"],
    "pethidine": ["meperidine"], "phenobarbital": ["phenobarbital"],
    "methylphenobarbital": ["mephobarbital"],
}

# ATC 1단계 코드 앞자리로 본 기대 계열. 판정이 아니라 대조용 기준이다.
EXPECT = {
    "benzodiazepine": ("N05BA", "N05CD", "N03AE"),
    "opioid": ("N02A", "N07BC", "R05DA", "N01AH"),
    "sedative": ("N05CA", "N05CB", "N05CM", "N05CF", "N03AA",
                 "N05BC", "M03BA", "N01AX", "N07XX"),
}


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:
            if i == tries - 1:
                return {"__error__": str(e)}
            time.sleep(1.5 * (i + 1))
    return {"__error__": "unreachable"}


def main():
    subs = []
    with open(os.path.join(DATA, "03d_class_singles.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            subs.append((r["substance"].strip(), r.get("grid_class", "").strip()))

    rows, gaps = [], []
    for sub, klass in subs:
        names = [sub] + ALIAS.get(sub.lower(), [])
        found = []
        used = ""
        for nm in names:
            res = get(API + "?" + urllib.parse.urlencode(
                {"drugName": nm, "relaSource": "ATC"}))
            if "__error__" in res:
                gaps.append({"substance": sub, "queried_name": nm,
                             "reason": "request_failed", "detail": res["__error__"][:200]})
                continue
            items = ((res.get("rxclassDrugInfoList") or {}).get("rxclassDrugInfo") or [])
            if items:
                found = items
                used = nm
                break
            time.sleep(0.2)

        if not found:
            gaps.append({"substance": sub, "queried_name": "|".join(names),
                         "reason": "no_atc_record", "detail": ""})
            rows.append({
                "substance": sub, "grid_class": klass, "queried_name": "|".join(names),
                "rxcui": "", "atc_code": "", "atc_name": "", "class_type": "",
                "matches_grid_class": "", "resolved": False,
                "source_db": "RxNav RxClass (WHO ATC)",
                "source_url": "https://rxnav.nlm.nih.gov/REST/rxclass/class/byDrugName.json?drugName="
                              + urllib.parse.quote(sub) + "&relaSource=ATC",
                "retrieved_date": TODAY, "limitation": LIMIT,
            })
            continue

        seen = set()
        for it in found:
            mc = it.get("minConcept") or {}
            ci = it.get("rxclassMinConceptItem") or {}
            code = ci.get("classId", "")
            if (code, ci.get("className", "")) in seen:
                continue
            seen.add((code, ci.get("className", "")))
            exp = EXPECT.get(klass, ())
            rows.append({
                "substance": sub, "grid_class": klass, "queried_name": used,
                "rxcui": mc.get("rxcui", ""), "atc_code": code,
                "atc_name": ci.get("className", ""),
                "class_type": ci.get("classType", ""),
                "matches_grid_class": any(code.startswith(e) for e in exp),
                "resolved": True,
                "source_db": "RxNav RxClass (WHO ATC)",
                "source_url": "https://rxnav.nlm.nih.gov/REST/rxclass/class/byDrugName.json?drugName="
                              + urllib.parse.quote(used) + "&relaSource=ATC",
                "retrieved_date": TODAY, "limitation": LIMIT,
            })
        time.sleep(0.2)

    cols = ["substance", "grid_class", "queried_name", "rxcui", "atc_code",
            "atc_name", "class_type", "matches_grid_class", "resolved",
            "source_db", "source_url", "retrieved_date", "limitation"]
    p = os.path.join(DATA, "17_atc_classes.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    pg = os.path.join(DATA, "17_atc_gaps.csv")
    with open(pg, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["substance", "queried_name", "reason", "detail"])
        w.writeheader()
        w.writerows(gaps)

    bysub = {}
    for r in rows:
        if r["resolved"]:
            bysub.setdefault((r["substance"], r["grid_class"]), []).append(r)
    agree = [k for k, v in bysub.items() if any(x["matches_grid_class"] for x in v)]
    disagree = [k for k, v in bysub.items() if not any(x["matches_grid_class"] for x in v)]
    unresolved = [s for s, k in subs if (s, k) not in bysub]

    print("ATC 가 확인된 물질 %d / %d" % (len(bysub), len(subs)))
    print("우리 계열 배정과 맞는 물질 %d개" % len(agree))
    print("맞는 코드가 하나도 없는 물질 %d개" % len(disagree))
    for s, k in sorted(disagree):
        codes = ["%s(%s)" % (x["atc_code"], x["atc_name"][:28]) for x in bysub[(s, k)]]
        print("   %-26s 우리=%-18s ATC=%s" % (s, k, ", ".join(codes[:4])))
    print("ATC 기록을 못 찾은 물질 %d개: %s" % (len(unresolved), ", ".join(unresolved)))
    print("저장: %s / %s (%d행)" % (p, pg, len(rows)))


if __name__ == "__main__":
    main()
