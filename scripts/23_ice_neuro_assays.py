# -*- coding: utf-8 -*-
"""
EPA/NICEATM ICE 로 invitroDB(ToxCast+Tox21) 신경독성 시험값을 받는다.

왜 필요한가
  04d 에서 쓴 PubChem BioAssay 는 문헌 유래 결합 실험이 뒤섞인 창고라
  정규화가 거칠었다. 그리고 Tox21 핵심 패널에는 신경 종점이 거의 없다.
  ICE(Integrated Chemical Environment)는 EPA invitroDB v4.2 를 정돈해서
  내보내는데, 여기에는 ToxCast 의 CCTE Mundy 연구실 신경발생 종점이 들어 있다.
  사람 신경세포(hN2) 개수, 신경돌기 성장, 시냅스 형성 같은 것들이다.

  예비 확인에서 디아제팜은 CCTE_Mundy_HCI_hN2_NOG_NeuronCount 에 값이 있었다.
  이건 사람 신경세포를 직접 센 종점이라 '신경독성' 이라는 결과축에
  PubChem 의 수용체 결합값보다 한참 가깝다.

방법
  물질 -> CASRN 으로 질의한다. CAS 는 01_incb_targets.csv 에 이미 확정된 것을
  쓰고, 없는 물질만 PubChem 으로 CID -> CAS 동의어를 풀어 쓰되 어느 경로로
  풀었는지 행에 적는다. 받은 종점에서 신경 관련 시험만 걸러 따로 저장하고,
  거른 기준과 탈락한 시험 목록도 남긴다(04d 에서 배운 것).

한계
  시험관 자료다. 세포에서 신경돌기가 줄었다는 것이 사람에게 신경독성이
  나타난다는 뜻이 아니다. 활성 판정은 세포독성과 분리해서 읽어야 하며,
  ICE 는 그 세포독성 기준값을 같이 준다. 서로 다른 시험의 값을 겨루어
  순위를 매기지 않는다(w2-2).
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

ICE = "https://ice.ntp.niehs.nih.gov/api/v1/search"
PUG = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
CAS_RE = re.compile(r"^\d{2,7}-\d{2}-\d$")

NEURO = re.compile(
    r"\bneuro\w*|\bneurit\w*|\bneuron\w*|\bsynap\w*|\baxon\w*|\bdendrit\w*|"
    r"\bglia\w*|\bastrocyt\w*|\bmyelin\w*|\bnerve\b|\bbrain\b|\bhN2\b|"
    r"\bNOG\b|\bNFA\b|\bMEA\b|\bgaba\w*|\bopioid\b|\bopr[mkd]1\b|\bchrn\w*|"
    r"\bdrd\d\b|\bhtr\d\w*|\bslc6a\d\b|\bacetylcholinesterase\b|\b\w{0,2}ache\b",
    re.I)
NOT_NEURO = re.compile(r"neuropilin|nerve growth factor|\bngf\b|botulinum", re.I)

LIMIT = ("시험관 자료다. 세포에서의 변화가 사람 신경독성을 뜻하지 않는다. "
         "활성은 세포독성과 분리해 읽어야 한다. 서로 다른 시험의 값을 겨루어 "
         "순위를 매기지 않는다.")


def get(url, tries=4, post=None):
    for i in range(tries):
        try:
            if post is None:
                req = urllib.request.Request(url)
            else:
                req = urllib.request.Request(
                    url, data=json.dumps(post).encode("utf-8"),
                    headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:
            msg = str(e)
            if "404" in msg:
                return {"__notfound__": True}
            if i == tries - 1:
                return {"__error__": msg}
            time.sleep(2.0 * (i + 1))
    return {"__error__": "unreachable"}


def cas_from_pubchem(name):
    u = "%s/compound/name/%s/synonyms/JSON" % (PUG, urllib.parse.quote(name))
    res = get(u)
    if not isinstance(res, dict) or "__error__" in res or res.get("__notfound__"):
        return None
    try:
        syns = res["InformationList"]["Information"][0]["Synonym"]
    except Exception:
        return None
    for s in syns:
        if CAS_RE.match(s.strip()):
            return s.strip()
    return None


def main():
    subs = []
    with open(os.path.join(DATA, "03d_class_singles.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            subs.append((r["substance"].strip(), r.get("grid_class", "").strip()))

    cas_map, how = {}, {}
    with open(os.path.join(DATA, "01_incb_targets.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            nm = (r.get("requested_name") or "").strip().lower()
            c = (r.get("cas_incb") or "").strip()
            if nm and CAS_RE.match(c):
                cas_map[nm] = c
                how[nm] = "incb_list"

    for sub, _ in subs:
        k = sub.lower()
        if k in cas_map:
            continue
        c = cas_from_pubchem(sub)
        if c:
            cas_map[k] = c
            how[k] = "pubchem_synonym"
        time.sleep(0.3)

    missing = [s for s, _ in subs if s.lower() not in cas_map]
    print("CASRN 확정 %d / %d" % (len(subs) - len(missing), len(subs)))
    if missing:
        print("  CAS 미확정: %s" % ", ".join(missing))

    rows, neuro_rows, gaps = [], [], []
    excluded = {}
    for i, (sub, klass) in enumerate(subs, 1):
        cas = cas_map.get(sub.lower())
        if not cas:
            gaps.append({"substance": sub, "casrn": "", "reason": "no_casrn",
                         "detail": ""})
            continue
        res = get(ICE + "?" + urllib.parse.urlencode({"chemid": cas}))
        if isinstance(res, dict) and "__error__" in res:
            gaps.append({"substance": sub, "casrn": cas,
                         "reason": "request_failed", "detail": res["__error__"][:200]})
            continue
        eps = (res or {}).get("endPoints") or []
        if not eps:
            gaps.append({"substance": sub, "casrn": cas,
                         "reason": "no_ice_endpoint", "detail": ""})
            print("  %2d/%d %-28s %-12s 종점 없음" % (i, len(subs), sub, cas))
            continue

        nneuro = 0
        for e in eps:
            assay = (e.get("assay") or "")
            rec = {
                "substance": sub, "grid_class": klass, "casrn": cas,
                "casrn_source": how.get(sub.lower(), ""),
                "dtxsid": e.get("dtxsid", ""),
                "substance_name_ice": e.get("substanceName", ""),
                "assay": assay, "endpoint": e.get("endpoint", ""),
                "value": e.get("value", ""), "unit": e.get("unit", ""),
                "species": e.get("species", ""),
                "receptor_species": e.get("receptorSpecies", ""),
                "tissue": e.get("tissue", ""),
                "assay_source": e.get("assaySource", ""),
                "in_vitro_format": e.get("inVitroAssayFormat", ""),
                "reference": e.get("reference", ""),
                "pubmed_id": e.get("pubMedId", ""),
                "source_db": "NICEATM ICE (EPA invitroDB)",
                "source_url": "https://ice.ntp.niehs.nih.gov/",
                "retrieved_date": TODAY, "limitation": LIMIT,
            }
            rows.append(rec)
            # ICE 시험명은 밑줄로 이어 붙인다. 정규식에서 밑줄은 단어문자라
            # \bNeuron 이 "_NeuronCount" 에 걸리지 않는다. 밑줄을 공백으로 바꿔 둔다.
            hay = re.sub(r"[_\-]", " ", assay + " " + (e.get("endpoint") or "")
                         + " " + (e.get("tissue") or ""))
            if NEURO.search(hay) and not NOT_NEURO.search(hay):
                rec2 = dict(rec)
                rec2["matched_term"] = (NEURO.search(hay).group(0))
                neuro_rows.append(rec2)
                nneuro += 1
            elif NOT_NEURO.search(hay):
                excluded[assay] = "vetoed_by_NOT_NEURO"
            else:
                excluded.setdefault(assay, "no_neuro_term")
        print("  %2d/%d %-28s %-12s 종점 %-5d 신경 %d"
              % (i, len(subs), sub, cas, len(eps), nneuro))
        time.sleep(0.4)

    def dump(name, data, cols=None):
        p = os.path.join(DATA, name)
        c = cols or (list(data[0].keys()) if data else [])
        with open(p, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=c, restval="")
            w.writeheader()
            w.writerows(data)
        return p

    p1 = dump("23_ice_all_endpoints.csv", rows)
    p2 = dump("23_ice_neuro_endpoints.csv", neuro_rows)
    p3 = dump("23_ice_excluded_assays.csv",
              [{"assay": k, "excluded_by": v} for k, v in sorted(excluded.items())],
              ["assay", "excluded_by"])
    p4 = dump("23_ice_gaps.csv", gaps, ["substance", "casrn", "reason", "detail"])

    print("\n전체 종점 %d행, 신경 관련 %d행, 물질 %d개"
          % (len(rows), len(neuro_rows), len({r["substance"] for r in neuro_rows})))
    byassay = {}
    for r in neuro_rows:
        byassay.setdefault(r["assay"], set()).add(r["substance"])
    print("\n신경 시험별 물질 수 (상위 20)")
    for a, s in sorted(byassay.items(), key=lambda x: -len(x[1]))[:20]:
        print("   %-52s %d" % (a[:52], len(s)))
    byclass = {}
    for r in neuro_rows:
        byclass.setdefault(r["grid_class"], set()).add(r["substance"])
    print("\n계열별 신경 종점이 있는 물질 수")
    for k in sorted(byclass):
        print("   %-18s %d" % (k, len(byclass[k])))
    print("\n저장: %s / %s / %s / %s" % (p1, p2, p3, p4))


if __name__ == "__main__":
    main()
