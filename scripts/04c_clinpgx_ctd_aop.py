# -*- coding: utf-8 -*-
"""
층4-c, ClinPGx(구 PharmGKB) , CTD , AOP-Wiki.

과제 내용 2번("신경 독성, 신경 질환, 신경계 부작용, 정신 질환 등을 기준으로 연관있는
유전자, 단백질, pathway 등을 수집")에 대응하는 부분이다.

설계서에 ❌ 로 기록돼 있던 세 소스를 다시 시도한다:
  ClinPGx  `_size` 가 유효한 파라미터가 아니었다 -> `view=max` 로 전체 레코드를 받는다.
  AOP-Wiki 검색 필터가 모든 키워드에 같은 25개를 돌려줬다 -> `aops.json` 전체 목록을
           받아 **로컬에서** 제목,요약을 거른다. 서버 검색을 믿지 않는다.
  CTD      `batchQuery.go` 가 HTTP 302 + HTML 을 돌려준다(확인함). 벌크 파일로 전환하되,
           파일이 매우 크므로 내려받기 전에 크기를 확인하고, 스트리밍으로 필요한 행만
           걸러낸다. 실패하면 gap 으로 기록하고 넘어간다, 은폐하지 않는다.

출력
  ../data/04_clinpgx_annotations.csv  약물 x 유전자 x 임상주석
  ../data/04_aop_candidates.csv       호흡 억제,진정과 관련될 수 있는 AOP 후보
  ../data/04_ctd_chem_gene.csv        CTD 화학물질-유전자 (성공 시)
  ../data/04_layer4c_gaps.csv         뚫리지 않은 것과 그 이유
"""
import gzip
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
CACHE = os.path.join(DATA, "_cache_layer4c.json")
UA = "datamining-coursework/1.0 (python-urllib)"
RETRIEVED = time.strftime("%Y-%m-%d")

cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
gaps = []
NREQ = [0]

# AOP 후보를 거를 키워드. 호흡 억제가 이 프로젝트의 AO 다.
AOP_KEYWORDS = [
    "respiratory", "respiration", "breathing", "apnoea", "apnea", "hypoventilation",
    "ventilat", "sedation", "sedative", "central nervous system depress", "cns depress",
    "gaba", "opioid", "benzodiazep", "narcosis", "anaesthe", "anesthe",
]


def flush():
    json.dump(cache, open(CACHE, "w", encoding="utf-8"))


def get(url, key, tries=3, sleep=0.3):
    if key in cache:
        return cache[key], 200
    for i in range(tries):
        NREQ[0] += 1
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                txt = r.read().decode("utf-8", "replace")
            cache[key] = txt
            time.sleep(sleep)
            return txt, 200
        except urllib.error.HTTPError as e:
            if e.code == 404:
                cache[key] = ""
                return "", 404
            if e.code in (429, 500, 502, 503) and i < tries - 1:
                time.sleep(4 * (i + 1))
                continue
            return None, e.code
        except Exception:
            if i == tries - 1:
                return None, -1
            time.sleep(3 * (i + 1))
    return None, -1


# ------------------------------------------------------------- ClinPGx
# ClinPGx 의 주석은 chemical 레코드 안에 들어 있지 않고 별도 엔드포인트에 있다.
# v1 의 chemical?name= 은 물질 메타데이터만 돌려준다(그래서 첫 시도가 0행이었다).
CLINPGX_ANN = ["clinicalAnnotation", "variantAnnotation",
               "guidelineAnnotation", "label"]


def _genes_of(a):
    """주석 레코드에서 유전자 심볼을 긁어낸다. 엔드포인트마다 자리가 다르다."""
    out = set()
    loc = a.get("location") or {}
    for g in (loc.get("genes") or []):
        if isinstance(g, dict) and g.get("symbol"):
            out.add(g["symbol"])
    for key in ("prescribingGenes", "relatedGenes", "genes"):
        for g in (a.get(key) or []):
            if isinstance(g, dict) and (g.get("symbol") or g.get("name")):
                out.add(g.get("symbol") or g.get("name"))
    return out


def clinpgx(names):
    rows = []
    for name in names:
        txt, st = get("https://api.clinpgx.org/v1/data/chemical?name=%s"
                      % urllib.parse.quote(name), "cpid:%s" % name)
        if not txt:
            gaps.append({"source": "ClinPGx", "item": name,
                         "reason": "chemical lookup HTTP %s" % st})
            continue
        try:
            data = json.loads(txt).get("data", [])
        except Exception:
            gaps.append({"source": "ClinPGx", "item": name, "reason": "non-JSON"})
            continue
        if not data:
            gaps.append({"source": "ClinPGx", "item": name,
                         "reason": "no ClinPGx chemical record under this name"})
            continue
        cid = data[0].get("id")

        n0 = len(rows)
        for ep in CLINPGX_ANN:
            txt, st = get("https://api.clinpgx.org/v1/data/%s"
                          "?relatedChemicals.accessionId=%s&view=max" % (ep, cid),
                          "cpa:%s:%s" % (ep, cid))
            if not txt:
                continue
            try:
                anns = json.loads(txt).get("data", [])
            except Exception:
                continue
            for a in anns:
                genes = _genes_of(a) or {None}
                loe = a.get("levelOfEvidence")
                loe = loe.get("term") if isinstance(loe, dict) else loe
                for g in genes:
                    rows.append({
                        "drug": name.upper(), "clinpgx_chemical_id": cid,
                        "annotation_type": ep, "gene_symbol": g,
                        "level_of_evidence": loe,
                        "annotation_id": a.get("accessionId") or a.get("id"),
                        "summary": str(a.get("name") or a.get("description") or "")[:300],
                    })
        flush()
        print("  ClinPGx %-18s %4d rows (%s)" % (name, len(rows) - n0, cid))
    return pd.DataFrame(rows)


# ------------------------------------------------------------- AOP-Wiki
def aop_wiki():
    """
    설계서에 '검색 필터가 모든 키워드에 같은 25개를 돌려준다'고 적혀 있던 문제의 정체는
    **페이징**이었다. aops.json 은 기본 25건만 준다. per_page=100 + page=N 으로 전부 받은
    뒤 로컬에서 거른다. 서버 검색을 믿지 않는다.
    """
    aops, page, seen = [], 1, set()
    while page <= 40:
        txt, st = get("https://aopwiki.org/aops.json?per_page=100&page=%d" % page,
                      "aop:p%d" % page, sleep=0.8)
        if not txt:
            if page == 1:
                gaps.append({"source": "AOP-Wiki", "item": "aops.json",
                             "reason": "HTTP %s" % st})
            break
        try:
            js = json.loads(txt)
        except Exception:
            gaps.append({"source": "AOP-Wiki", "item": "page %d" % page,
                         "reason": "non-JSON"})
            break
        batch = js.get("aops", js if isinstance(js, list) else [])
        new = [a for a in batch if a.get("id") not in seen]
        if not new:
            break
        seen |= {a.get("id") for a in new}
        aops.extend(new)
        if len(batch) < 100:
            break
        page += 1
    print("  AOP-Wiki 전체 %d건(%d페이지)을 받아 로컬에서 거른다" % (len(aops), page))
    rows = []
    for a in aops:
        blob = " ".join(str(a.get(k, "")) for k in
                        ("title", "short_name", "abstract", "summary")).lower()
        hits = sorted({k for k in AOP_KEYWORDS if k in blob})
        if not hits:
            continue
        rows.append({"aop_id": a.get("id"), "title": a.get("title"),
                     "short_name": a.get("short_name"),
                     "matched_keywords": ";".join(hits),
                     "n_keywords": len(hits),
                     "source_url": "https://aopwiki.org/aops/%s" % a.get("id")})
    df = pd.DataFrame(rows).sort_values("n_keywords", ascending=False)
    return df


# ------------------------------------------------------------- CTD
CTD_URL = "https://ctdbase.org/reports/CTD_chem_gene_ixns.tsv.gz"


def ctd(drug_names, max_mb=400):
    """벌크 파일을 스트리밍하며 격자 약물 행만 추린다. 크기를 먼저 확인한다."""
    try:
        req = urllib.request.Request(CTD_URL, headers={"User-Agent": UA}, method="HEAD")
        with urllib.request.urlopen(req, timeout=60) as r:
            size = int(r.headers.get("Content-Length", "0"))
    except Exception as ex:
        gaps.append({"source": "CTD", "item": "chem_gene_ixns",
                     "reason": "HEAD failed: %r" % ex})
        return pd.DataFrame()
    mb = size / 1e6
    print("  CTD 벌크 파일 %.0f MB" % mb)
    if mb > max_mb:
        gaps.append({"source": "CTD", "item": "chem_gene_ixns",
                     "reason": "bulk file is %.0f MB, above the %d MB guard; "
                               "batchQuery.go returns HTTP 302 + HTML so there is no "
                               "lighter path" % (mb, max_mb)})
        return pd.DataFrame()

    want = {n.lower() for n in drug_names}
    rows, header = [], None
    try:
        req = urllib.request.Request(CTD_URL, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=900) as r:
            with gzip.GzipFile(fileobj=io.BufferedReader(r)) as gz:
                for raw in io.TextIOWrapper(gz, encoding="utf-8", errors="replace"):
                    if raw.startswith("#"):
                        if "ChemicalName" in raw:
                            header = raw.lstrip("#").strip().split("\t")
                        continue
                    a = raw.rstrip("\n").split("\t")
                    if not a or a[0].lower() not in want:
                        continue
                    rows.append(a)
    except Exception as ex:
        gaps.append({"source": "CTD", "item": "chem_gene_ixns",
                     "reason": "stream failed after %d rows: %r" % (len(rows), ex)})
    if not rows or not header:
        return pd.DataFrame()
    df = pd.DataFrame(rows, columns=header[:len(rows[0])])
    return df


def main():
    tg = pd.read_csv(os.path.join(DATA, "01_incb_targets.csv"),
                     encoding="utf-8-sig").drop_duplicates("name_inn")
    names = sorted(tg.name_inn.str.lower())
    print("격자 물질 %d종" % len(names))

    print("\n[1/3] ClinPGx")
    cp = clinpgx(names)
    if not cp.empty:
        cp["source_db"] = "ClinPGx API v1 (formerly PharmGKB)"
        cp["retrieved_date"] = RETRIEVED
        cp["key_limitation"] = ("Annotation level of evidence is ClinPGx's own grading of "
                                "the literature, not a regulatory determination.")
    cp.to_csv(os.path.join(DATA, "04_clinpgx_annotations.csv"),
              index=False, encoding="utf-8-sig")
    print("  -> %d rows | 약물 %d종 | 유전자 %d개"
          % (len(cp), cp.drug.nunique() if not cp.empty else 0,
             cp.gene_symbol.nunique() if not cp.empty else 0))

    print("\n[2/3] AOP-Wiki")
    ao = aop_wiki()
    if not ao.empty:
        ao["source_db"] = "AOP-Wiki aops.json (filtered locally)"
        ao["retrieved_date"] = RETRIEVED
        ao["key_limitation"] = ("Keyword match on title/short name only. Presence here is "
                                "a candidate for reading, not evidence that the AOP "
                                "describes this project's adverse outcome.")
    ao.to_csv(os.path.join(DATA, "04_aop_candidates.csv"),
              index=False, encoding="utf-8-sig")
    print("  -> 후보 %d건" % len(ao))
    if not ao.empty:
        print(ao.head(10)[["aop_id", "title", "matched_keywords"]].to_string(index=False))

    print("\n[3/3] CTD")
    ct = ctd(names)
    if not ct.empty:
        ct["source_db"] = "CTD bulk CTD_chem_gene_ixns.tsv.gz"
        ct["retrieved_date"] = RETRIEVED
    ct.to_csv(os.path.join(DATA, "04_ctd_chem_gene.csv"),
              index=False, encoding="utf-8-sig")
    print("  -> %d rows" % len(ct))

    g = pd.DataFrame(gaps, columns=['source', 'item', 'reason', 'retrieved_date']) if not gaps else pd.DataFrame(gaps)
    if not g.empty:
        g["retrieved_date"] = RETRIEVED
    g.to_csv(os.path.join(DATA, "04_layer4c_gaps.csv"), index=False, encoding="utf-8-sig")
    flush()
    print("\n요청 %d회 | gap %d건" % (NREQ[0], len(g)))
    if not g.empty:
        print(g.to_string(index=False))


if __name__ == "__main__":
    main()
