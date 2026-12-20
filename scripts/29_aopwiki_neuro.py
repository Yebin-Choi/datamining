# -*- coding: utf-8 -*-
"""
AOP-Wiki 전체 XML 에서 신경/호흡 유해결과경로를 뽑는다 (강의 w4-1).

왜 필요한가
  04c 에서 AOP-Wiki 를 썼지만 후보 몇 개를 화면에서 긁은 수준이었다.
  AOP-Wiki 는 전체를 XML 로 배포한다. 그걸 받으면 (1) 우리 물질이 어떤 AOP 의
  스트레서로 등록되어 있는지, (2) 신경계와 호흡계 유해결과를 가진 AOP 가
  무엇이고 그 경로의 분자개시사건(MIE)이 무엇인지를 전수로 셀 수 있다.

  이것이 기전 축에서 우리가 가진 유일한 **경로** 자료다. 지금까지의 기전 근거는
  표적 하나하나(수용체 결합값)였지, 표적에서 결과까지 이어지는 사슬이 아니었다.
  w14 가 요구하는 연결 지도에 쓸 수 있는 것도 이쪽이다.

방법
  스트레서는 CASRN 으로 맞춘다. 이름이 아니라 번호로 맞춰야 철자 문제를 피한다
  (GHB 에서 이미 겪었다). 신경/호흡 AOP 는 유해결과와 핵심사건 제목으로 거른다.

한계
  AOP-Wiki 의 AOP 는 개발 단계가 제각각이다 (초안, 검토중, OECD 승인).
  승인되지 않은 AOP 를 승인된 것과 같이 세면 안 되므로 상태를 행에 남긴다.
  스트레서 등록은 그 물질이 그 경로를 일으킨다는 확정이 아니라, 그 경로를
  제안한 사람이 근거로 든 물질이라는 뜻이다. 경로의 존재는 가설의 정리이지
  측정이 아니다.
"""
import csv
import gzip
import os
import re
import sys
import time
import xml.etree.ElementTree as ET

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
SRC = os.path.join(DATA, "_parts", "aopwiki", "aop-wiki-xml.gz")
TODAY = time.strftime("%Y-%m-%d")
NS = "{http://www.aopkb.org/aop-xml}"

NEURO = re.compile(
    r"neuro\w*|neural|neuron\w*|synap\w*|axon\w*|dendrit\w*|glia\w*|astrocyt\w*|"
    r"myelin\w*|\bnerve\b|\bbrain\b|cerebr\w*|cognit\w*|learning|memory|"
    r"seizure|convulsi\w*|gaba\w*|nmda|acetylcholinesterase|dopamin\w*|"
    r"serotoni\w*|ion channel|sodium channel|calcium channel|potassium channel",
    re.I)
RESP = re.compile(
    r"respirat\w*|apnea|apnoea|hypoventilat\w*|\blung\b|pulmonary|breath\w*|"
    r"hypoxia|asphyx\w*", re.I)

LIMIT = ("AOP 는 개발 단계가 제각각이라 상태(status)를 같이 읽어야 한다. "
         "스트레서 등록은 그 물질이 그 경로를 일으킨다는 확정이 아니라 제안자가 "
         "근거로 든 물질이라는 뜻이다. 경로는 가설의 정리이지 측정이 아니다. "
         "OECD 승인 단계는 이 XML 배포본에 스칼라로 들어 있지 않아 추출하지 못했다 "
         "(status 요소는 라이선스 컨테이너다). 따라서 승인 여부로 가를 수 없다.")


def txt(el, tag):
    x = el.find(NS + tag)
    return (x.text or "").strip() if x is not None and x.text else ""


def main():
    if not os.path.exists(SRC):
        raise SystemExit("AOP-Wiki XML 이 없다: " + SRC)

    # CASRN 은 01_incb_targets(27종)에만 있고 제3계열 5종에는 없다. 그래서
    # 23_ice 가 PubChem 으로 마저 풀어 둔 CASRN 을 함께 읽는다. 이걸 빼먹어서
    # 페노바르비탈(50-06-6)이 AOP-Wiki 에 있는데도 0건으로 나왔었다.
    cas_want = {}
    with open(os.path.join(DATA, "01_incb_targets.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            c = (r.get("cas_incb") or "").strip()
            n = (r.get("requested_name") or "").strip().lower()
            if c:
                cas_want[c] = n
    p23 = os.path.join(DATA, "23_ice_all_endpoints.csv")
    if os.path.exists(p23):
        with open(p23, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                c = (r.get("casrn") or "").strip()
                n = (r.get("substance") or "").strip().lower()
                if c and n and c not in cas_want:
                    cas_want[c] = n
    print("맞출 CASRN %d개 (물질 %d종)"
          % (len(cas_want), len(set(cas_want.values()))))

    chemicals, stressors, kes, kers, aops = {}, {}, {}, [], []
    with gzip.open(SRC, "rt", encoding="utf-8", errors="replace") as f:
        for ev, el in ET.iterparse(f, events=("end",)):
            t = el.tag
            if t == NS + "chemical":
                chemicals[el.get("id")] = {
                    "casrn": txt(el, "casrn"),
                    "name": txt(el, "preferred-name"),
                }
                el.clear()
            elif t == NS + "stressor":
                refs = [c.get("chemical-id") for c
                        in el.findall(NS + "chemicals/" + NS + "chemical-initiator")]
                refs = [r for r in refs if r]
                stressors[el.get("id")] = {"name": txt(el, "name"),
                                           "chemical_ids": refs}
                el.clear()
            elif t == NS + "key-event":
                # 주의: 최상위 <key-event id="..."> 는 정의이고, AOP 안의
                # <key-event key-event-id="..."> 는 참조다. 태그 이름이 같아서
                # 참조까지 clear() 하면 AOP 의 핵심사건 목록이 통째로 비어 버린다.
                kid = el.get("id")
                if kid:
                    kes[kid] = {
                        "title": txt(el, "title"),
                        "short_name": txt(el, "short-name"),
                        "bio_level": txt(el, "biological-organization-level"),
                    }
                    el.clear()
            elif t == NS + "key-event-relationship":
                up = el.find(NS + "title/" + NS + "upstream-id")
                dn = el.find(NS + "title/" + NS + "downstream-id")
                kers.append({"id": el.get("id"),
                             "upstream": (up.text or "").strip() if up is not None else "",
                             "downstream": (dn.text or "").strip() if dn is not None else ""})
                el.clear()
            elif t == NS + "aop":
                mie = [m.get("key-event-id") for m
                       in el.findall(NS + "molecular-initiating-event")]
                ao = [a.get("key-event-id") for a
                      in el.findall(NS + "adverse-outcome")]
                kelist = [k.get("key-event-id") for k
                          in el.findall(NS + "key-events/" + NS + "key-event")]
                strs = [s.get("stressor-id") for s
                        in el.findall(NS + "aop-stressors/" + NS + "aop-stressor")]
                aops.append({
                    "id": el.get("id"), "title": txt(el, "title"),
                    "short_name": txt(el, "short-name"),
                    # AOP-Wiki XML 의 <status> 는 승인 상태가 아니라 라이선스
                    # 정보를 담은 컨테이너다. OECD 승인 단계는 이 배포 파일에
                    # 스칼라로 들어 있지 않으므로, 있는 것만 적고 없다고 밝힌다.
                    "status": txt(el, "oecd-project") or "not_in_xml",
                    "mie": [m for m in mie if m], "ao": [a for a in ao if a],
                    "kes": [k for k in kelist if k],
                    "stressors": [s for s in strs if s],
                })
                el.clear()

    print("AOP %d개, 핵심사건 %d개, 관계 %d개, 스트레서 %d개, 화학물질 %d개"
          % (len(aops), len(kes), len(kers), len(stressors), len(chemicals)))

    chem_by_cas = {}
    for cid, c in chemicals.items():
        if c["casrn"] in cas_want:
            chem_by_cas.setdefault(c["casrn"], []).append(cid)
    our_chem_ids = {cid for ids in chem_by_cas.values() for cid in ids}
    print("우리 물질과 CASRN 이 맞는 AOP-Wiki 화학물질 %d개 (물질 %d종)"
          % (len(our_chem_ids), len(chem_by_cas)))

    our_stressor_ids = {sid for sid, s in stressors.items()
                        if set(s["chemical_ids"]) & our_chem_ids}

    arows, krows, srows = [], [], []
    for a in aops:
        ao_titles = " ; ".join(kes.get(k, {}).get("title", "") for k in a["ao"])
        mie_titles = " ; ".join(kes.get(k, {}).get("title", "") for k in a["mie"])
        all_titles = " ; ".join(kes.get(k, {}).get("title", "") for k in a["kes"])
        hay = " ".join([a["title"], ao_titles, mie_titles, all_titles])
        is_neuro = bool(NEURO.search(hay))
        is_resp = bool(RESP.search(hay))
        hit = sorted(set(a["stressors"]) & our_stressor_ids)
        if not (is_neuro or is_resp or hit):
            continue
        arows.append({
            "aop_id": a["id"], "title": a["title"][:250],
            "short_name": a["short_name"][:120], "status": a["status"],
            "n_key_events": len(a["kes"]),
            "molecular_initiating_events": mie_titles[:250],
            "adverse_outcomes": ao_titles[:250],
            "is_nervous_system": is_neuro, "is_respiratory": is_resp,
            "n_stressors": len(a["stressors"]),
            "our_substances_as_stressor": "; ".join(
                sorted({stressors[s]["name"] for s in hit})),
            "n_our_substances_as_stressor": len(hit),
            "source_db": "AOP-Wiki XML distribution (2026-10-01)",
            "source_url": "https://aopwiki.org/aops/" + str(a["id"]),
            "retrieved_date": TODAY, "limitation": LIMIT,
        })
        for k in a["kes"]:
            info = kes.get(k, {})
            krows.append({
                "aop_id": a["id"], "key_event_id": k,
                "key_event_title": info.get("title", "")[:220],
                "biological_organization_level": info.get("bio_level", ""),
                "is_mie": k in a["mie"], "is_adverse_outcome": k in a["ao"],
                "is_nervous_system": bool(NEURO.search(info.get("title", ""))),
                "is_respiratory": bool(RESP.search(info.get("title", ""))),
                "source_db": "AOP-Wiki XML distribution (2026-10-01)",
                "source_url": "https://aopwiki.org/events/" + str(k),
                "retrieved_date": TODAY, "limitation": LIMIT,
            })

    for cas, ids in sorted(chem_by_cas.items()):
        names = sorted({chemicals[i]["name"] for i in ids})
        sids = sorted({sid for sid, s in stressors.items()
                       if set(s["chemical_ids"]) & set(ids)})
        in_aops = sorted({a["id"] for a in aops if set(a["stressors"]) & set(sids)})
        srows.append({
            "casrn": cas, "our_substance": cas_want[cas],
            "aopwiki_chemical_names": "; ".join(names)[:200],
            "n_stressor_records": len(sids),
            "n_aops_using_it_as_stressor": len(in_aops),
            "aop_ids": "; ".join(str(x) for x in in_aops[:20]),
            "source_db": "AOP-Wiki XML distribution (2026-10-01)",
            "source_url": "https://aopwiki.org/", "retrieved_date": TODAY,
            "limitation": LIMIT,
        })

    def dump(name, data, cols=None):
        p = os.path.join(DATA, name)
        c = cols or (list(data[0].keys()) if data else [])
        with open(p, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=c, restval="")
            w.writeheader()
            w.writerows(data)
        return p

    p1 = dump("29_aopwiki_aops.csv", arows)
    p2 = dump("29_aopwiki_key_events.csv", krows)
    p3 = dump("29_aopwiki_our_stressors.csv", srows,
              ["casrn", "our_substance", "aopwiki_chemical_names",
               "n_stressor_records", "n_aops_using_it_as_stressor", "aop_ids",
               "source_db", "source_url", "retrieved_date", "limitation"])

    print("\n걸러진 AOP %d개 (신경 %d, 호흡 %d)"
          % (len(arows), sum(1 for r in arows if r["is_nervous_system"]),
             sum(1 for r in arows if r["is_respiratory"])))
    withus = [r for r in arows if r["n_our_substances_as_stressor"] > 0]
    print("우리 물질이 스트레서로 등록된 AOP %d개" % len(withus))
    for r in withus[:20]:
        print("   AOP %-5s [%-18s] %s"
              % (r["aop_id"], (r["status"] or "")[:18], r["title"][:70]))
        print("        결과: %s" % r["adverse_outcomes"][:90])
        print("        물질: %s" % r["our_substances_as_stressor"][:90])
    print("\n상태 열 값별 AOP 수 (이 XML 에는 OECD 승인 단계가 없다)")
    bys = {}
    for r in arows:
        bys[r["status"] or "(미기재)"] = bys.get(r["status"] or "(미기재)", 0) + 1
    for s, n in sorted(bys.items(), key=lambda x: -x[1])[:10]:
        print("   %-44s %d" % (s[:44], n))
    print("\n저장: %s / %s / %s" % (p1, p2, p3))


if __name__ == "__main__":
    main()
