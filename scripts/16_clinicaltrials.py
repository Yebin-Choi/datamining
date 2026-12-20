# -*- coding: utf-8 -*-
"""
ClinicalTrials.gov 에서 32개 물질의 시험 기록을 받는다 (강의 w13-1).

왜 필요한가
  두 가지를 얻는다.
  1. 결과축 보강: 이 물질들이 실제로 어떤 적응증에서 시험되었는지. FAERS 는
     부작용 보고만 보여 주지 의도된 용도를 보여 주지 않는다.
  2. 혼합 노출의 직접 증거: 한 시험의 intervention 목록에 우리 물질이 둘 이상
     들어 있으면, 그 조합이 사람에게 의도적으로 같이 투여된 기록이다. FAERS 의
     "같이 보고되었다" 와는 다른 종류의 증거다.

방법
  물질마다 AREA[InterventionName] 로 범위를 좁혀 질의한다. 전문 검색은 본문
  어디에나 걸려서 무관한 시험을 돌려주므로(예: diazepam 자유검색이 에볼라
  시험을 돌려준다) 반드시 필드를 지정한다. 받은 뒤에도 intervention 이름에
  그 물질이 실제로 들어 있는 행만 남긴다.

한계
  등록된 시험이지 결과가 아니다. 등록 자체가 효과나 안전성을 말하지 않는다.
  intervention 이름은 자유 기술이라 브랜드명이나 조합제로 적힌 것은 놓친다.
  놓친 수는 셀 수 없으므로 이 표는 하한선이다.
"""
import csv
import json
import os
import re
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

API = "https://clinicaltrials.gov/api/v2/studies"
PAGE = 100
LIMIT = ("등록 기록이지 결과가 아니다. intervention 이름은 자유 기술이라 "
         "브랜드명/조합제 표기는 놓친다. 이 표는 하한선이다.")

# _openfda.ALIAS 와 같은 철자 문제를 여기서도 겪는다. 같은 별칭을 쓴다.
ALIAS = {
    "gamma-hydroxybutiric acid": ["sodium oxybate", "xyrem",
                                  "gamma-hydroxybutyric acid", "ghb"],
    "carisoprodol": ["soma"], "meprobamate": ["miltown", "equanil"],
    "phenobarbital": ["phenobarbitone", "luminal"],
    "pentobarbital": ["pentobarbitone", "nembutal"],
    "pethidine": ["meperidine", "demerol"], "dihydrocodeine": ["dhc"],
}


def names_for(s):
    return [s] + ALIAS.get(s.lower(), [])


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
    print("물질 %d개" % len(subs))

    allnames = {}
    for s, _ in subs:
        for n in names_for(s):
            allnames[n.lower()] = s

    rows, gaps = [], []
    seen_trial_subs = {}

    for i, (sub, klass) in enumerate(subs, 1):
        got = 0
        for nm in names_for(sub):
            token = None
            expr = 'AREA[InterventionName]"%s"' % nm
            while True:
                q = {"query.intr": expr, "pageSize": str(PAGE), "countTotal": "true",
                     "fields": ("NCTId,BriefTitle,OverallStatus,Phase,StudyType,"
                                "EnrollmentCount,Condition,InterventionName,"
                                "StartDate,PrimaryCompletionDate")}
                if token:
                    q["pageToken"] = token
                res = get(API + "?" + urllib.parse.urlencode(q))
                if "__error__" in res:
                    gaps.append({"substance": sub, "queried_name": nm,
                                 "reason": "request_failed",
                                 "detail": res["__error__"][:200]})
                    break
                for st in res.get("studies") or []:
                    ps = st.get("protocolSection") or {}
                    ident = ps.get("identificationModule") or {}
                    nct = ident.get("nctId", "")
                    ivs = [(x.get("name") or "") for x in
                           ((ps.get("armsInterventionsModule") or {}).get("interventions") or [])]
                    iv_join = "; ".join(ivs)
                    low = iv_join.lower()
                    if not re.search(r"\b" + re.escape(nm.lower()) + r"\b", low):
                        continue  # 필드 질의도 느슨하다. 실제로 들어 있는 것만 쓴다.
                    conds = (ps.get("conditionsModule") or {}).get("conditions") or []
                    ph = (ps.get("designModule") or {}).get("phases") or []
                    des = ps.get("designModule") or {}
                    enr = ((des.get("enrollmentInfo") or {}).get("count") or "")
                    rows.append({
                        "substance": sub, "grid_class": klass, "queried_name": nm,
                        "nct_id": nct, "brief_title": ident.get("briefTitle", ""),
                        "overall_status": (ps.get("statusModule") or {}).get("overallStatus", ""),
                        "phases": "; ".join(ph),
                        "study_type": des.get("studyType", ""),
                        "enrollment": enr,
                        "conditions": "; ".join(conds),
                        "interventions": iv_join,
                        "source_db": "ClinicalTrials.gov API v2",
                        "source_url": "https://clinicaltrials.gov/study/" + nct,
                        "retrieved_date": TODAY, "limitation": LIMIT,
                    })
                    got += 1
                    # 이 시험의 intervention 에 우리 물질이 또 있는지 본다.
                    hit = set()
                    for key, canon in allnames.items():
                        if re.search(r"\b" + re.escape(key) + r"\b", low):
                            hit.add(canon)
                    if nct:
                        seen_trial_subs.setdefault(nct, set()).update(hit)
                token = res.get("nextPageToken")
                if not token:
                    break
                time.sleep(0.3)
            time.sleep(0.3)
        if got == 0:
            gaps.append({"substance": sub, "queried_name": "|".join(names_for(sub)),
                         "reason": "no_trial_with_this_intervention", "detail": ""})
        print("  %2d/%d %-28s %d행" % (i, len(subs), sub, got))

    cols = ["substance", "grid_class", "queried_name", "nct_id", "brief_title",
            "overall_status", "phases", "study_type", "enrollment", "conditions",
            "interventions", "source_db", "source_url", "retrieved_date", "limitation"]
    p = os.path.join(DATA, "16_clinicaltrials.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    # 조합 시험: 한 시험 안에 우리 물질이 둘 이상
    combo = {k: sorted(v) for k, v in seen_trial_subs.items() if len(v) > 1}
    title = {r["nct_id"]: r["brief_title"] for r in rows}
    ivs = {r["nct_id"]: r["interventions"] for r in rows}
    conds = {r["nct_id"]: r["conditions"] for r in rows}
    klassof = dict(subs)
    crows = []
    for nct, ss in sorted(combo.items()):
        pair_classes = sorted({klassof.get(x, "") for x in ss})
        crows.append({
            "nct_id": nct, "n_substances": len(ss), "substances": "; ".join(ss),
            "classes": "; ".join(pair_classes),
            "cross_class": len(pair_classes) > 1,
            "brief_title": title.get(nct, ""), "conditions": conds.get(nct, ""),
            "interventions": ivs.get(nct, ""),
            "source_db": "ClinicalTrials.gov API v2",
            "source_url": "https://clinicaltrials.gov/study/" + nct,
            "retrieved_date": TODAY,
            "limitation": ("같은 시험에 등재되었다는 것이지 같이 투여되었다는 보장은 아니다. "
                           "서로 다른 arm 일 수 있다. arm 배정까지는 확인하지 않았다."),
        })
    pc = os.path.join(DATA, "16_clinicaltrials_combination.csv")
    with open(pc, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(crows[0].keys()) if crows else
                           ["nct_id", "n_substances", "substances", "classes",
                            "cross_class", "brief_title", "conditions",
                            "interventions", "source_db", "source_url",
                            "retrieved_date", "limitation"])
        w.writeheader()
        w.writerows(crows)

    pg = os.path.join(DATA, "16_clinicaltrials_gaps.csv")
    with open(pg, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["substance", "queried_name", "reason", "detail"])
        w.writeheader()
        w.writerows(gaps)

    print("\n시험-물질 행 %d, 서로 다른 시험 %d" % (len(rows), len({r['nct_id'] for r in rows})))
    print("우리 물질이 둘 이상 등재된 시험 %d개 (계열이 서로 다른 것 %d개)"
          % (len(crows), sum(1 for c in crows if c["cross_class"])))
    for c in crows[:15]:
        print("   %s  %-40s  %s" % (c["nct_id"], c["substances"][:40], c["classes"]))
    print("저장: %s / %s / %s" % (p, pc, pg))


if __name__ == "__main__":
    main()
