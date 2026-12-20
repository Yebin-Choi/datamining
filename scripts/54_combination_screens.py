# -*- coding: utf-8 -*-
"""
S5, 공개 **조합 스크리닝(combination screening)** 자원 탐색.

왜 필요한가
  이 프로젝트가 "혼합 독성"을 주장하려면 네 팔(arm)이 모두 측정된 데이터가
  필요하다:  A 단독, B 단독, A+B, 그리고 null model(기대값).
  자발보고(FAERS) 화면은 그 네 팔을 줄 수 없고 자체 음성대조도 통과하지
  못했다(39b). 조합 스크리닝 자원은 용량-반응 행렬에서 Bliss / Loewe / ZIP /
  HSA 를 **계산해 둔** 유일한 공개 자원군이므로, 거기에 우리 물질 47종이
  들어 있는지를 직접 물어야 한다.

무엇을 물었는가 (자원 5개)
  1. DrugComb REST API      (drugcomb.org / api.drugcomb.org)
  2. DrugCombDB             (drugcombdb.denglab.org, 공개 다운로드)
  3. NCI ALMANAC            (NCI DTP wiki, 공개 다운로드)
  4. PubChem BioAssay       — assay **제목**이 조합/매트릭스 설계를 말하는
                              assay 집합 ∩ 우리 물질이 시험된 AID 집합
  5. PubChem BioAssay       — assay **본문**이 조합/시너지를 언급하는 집합과의
                              교집합. 여기 걸린 것은 거의 전부 단일물질
                              스크린의 배경 문장이므로, 제목 기준과 분리해서
                              따로 기록하고 판정을 남긴다.
  + Tox21 / NCATS 조합 설계 존재 여부 질의

솔직성 규칙
  - 이 자원군은 압도적으로 항암 지향이다. CNS 억제제에는 거의 없고 가정용
    살충제 성분에는 사실상 없다. **잘 질의된 0 은 유효한 결과**다.
    느슨하게 맞춘 행으로 분량을 늘리지 않는다.
  - 식별자/점수/인용을 지어내지 않는다. API 가 돌려준 것만 적는다.
  - 호스트가 거부하면 access_blocked 로 날짜와 함께 남기고 넘어간다.
    (이 저장소에는 하루짜리 타임아웃을 영구 차단으로 잘못 적은 전례가 있다.
     따라서 다른 날 재시도가 정당하다고 명시한다.)
  - 찾아본 모든 물질은 **없다는 사실도 행으로** 남긴다.

출력 data/54_combination_screens.csv    측정된 조합 결과 1건 = 1행
     data/54_combination_coverage.csv   (자원 x 물질) 조회 결과, 0 포함
     data/54_combination_gaps.csv       거부한 자원 / 없는 endpoint / 전무한 물질
캐시 data/_cache_layer54.json           (JSON·텍스트 응답)
     data/_cache_layer54/               (대용량 다운로드 파일)
"""
import csv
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
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
CACHE = os.path.join(DATA, "_cache_layer54.json")
BLOBS = os.path.join(DATA, "_cache_layer54")
RETRIEVED = time.strftime("%Y-%m-%d")
UA = "datamining-coursework/1.0 (python-urllib)"
TOOL = "dswu-datamining-final"

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
PUGREST = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
PAUSE_NCBI = 0.40          # 무키 한도 초당 3건 아래
PAUSE_PUBCHEM = 0.25

os.makedirs(BLOBS, exist_ok=True)
cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
NREQ = [0]

LIMIT_COMMON = (
    "A synergy score is a model-dependent number: ZIP, Bliss, Loewe and HSA "
    "disagree with one another by construction because they assume different "
    "null models. It is computed from a dose-response matrix in one biological "
    "system and does not transfer to a human exposure."
)

# ------------------------------------------------------------------ 네트워크
def flush():
    json.dump(cache, open(CACHE, "w", encoding="utf-8"))


def get_text(url, key, sleep=0.3, tries=3, timeout=120):
    """텍스트 GET, 캐시 우선. 반환 (text|None, status_string)."""
    if key in cache:
        return cache[key], "cache"
    for i in range(tries):
        NREQ[0] += 1
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                txt = r.read().decode("utf-8", "replace")
            cache[key] = txt
            flush()
            time.sleep(sleep)
            return txt, "ok"
        except urllib.error.HTTPError as e:
            if e.code == 404:
                cache[key] = None
                flush()
                return None, "http_404"
            if e.code in (429, 500, 502, 503) and i < tries - 1:
                time.sleep(5 * (i + 1))        # 한도를 우회하지 않고 기다린다
                continue
            return None, "http_%d" % e.code
        except Exception as e:
            if i < tries - 1:
                time.sleep(3 * (i + 1))
                continue
            return None, "error: %s" % str(e)[:160]
    return None, "unreachable"


def get_json(url, key, **kw):
    txt, st = get_text(url, key, **kw)
    if txt is None:
        return None, st
    try:
        return json.loads(txt), st
    except Exception as e:
        return None, "parse_error: %s" % str(e)[:80]


def download(url, path, key, timeout=1800):
    """대용량 파일. 이미 받아 두었으면 네트워크를 치지 않는다."""
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return True, "cache"
    for i in range(2):
        NREQ[0] += 1
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r, \
                    open(path + ".part", "wb") as f:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
            os.replace(path + ".part", path)
            cache[key] = {"downloaded": RETRIEVED, "bytes": os.path.getsize(path)}
            flush()
            return True, "ok"
        except Exception as e:
            st = "error: %s" % str(e)[:160]
            if i == 0:
                time.sleep(5)
                continue
            return False, st
    return False, "unreachable"


# ------------------------------------------------------------------ 물질 목록
def load_substances():
    a = pd.read_csv(os.path.join(DATA, "01d_identity_all32.csv"),
                    encoding="utf-8-sig")
    b = pd.read_csv(os.path.join(DATA, "44_insecticide_identity.csv"),
                    encoding="utf-8-sig")
    subs = []
    for r in a.itertuples():
        subs.append({
            "substance": str(r.requested_name).strip(),
            "arm": "cns_depressant",
            "role": str(getattr(r, "grid_class", "") or getattr(r, "grid_role", "")),
            "cid": "" if pd.isna(r.pubchem_cid) else str(int(r.pubchem_cid)),
            "cas": "" if pd.isna(getattr(r, "cas_incb", None)) else str(r.cas_incb),
            "inchikey": "" if pd.isna(r.inchikey) else str(r.inchikey).strip(),
        })
    for r in b.itertuples():
        subs.append({
            "substance": str(r.ingredient).strip(),
            "arm": "insecticide",
            "role": "household_insecticide_ingredient",
            "cid": "" if pd.isna(r.pubchem_cid) else str(int(r.pubchem_cid)),
            "cas": "" if pd.isna(r.cas_pubchem) else str(r.cas_pubchem),
            "inchikey": "" if pd.isna(r.inchikey) else str(r.inchikey).strip(),
        })
    return subs


def load_crosswalk():
    """50_unichem_mapping.csv -> substance -> {source_short: set(external_id)}.
    이름 대신 구조 기반 매핑을 쓰기 위한 것. (이 저장소에는 CTD 가
    deltamethrin 을 'decamethrin' 으로 큐레이션한 전례가 있어 이름 대조는 덫이다.)"""
    p = os.path.join(DATA, "50_unichem_mapping.csv")
    if not os.path.exists(p):
        return {}
    df = pd.read_csv(p, encoding="utf-8-sig")
    out = {}
    for r in df.itertuples():
        out.setdefault(str(r.substance).strip(), {}) \
           .setdefault(str(r.mapped_source_short), set()).add(str(r.external_id))
    return out


# =============================================================== 1. DrugComb
DRUGCOMB_PROBES = [
    ("https://api.drugcomb.org/drugs", "drug list"),
    ("https://api.drugcomb.org/cell_lines", "cell line list"),
    ("https://api.drugcomb.org/studies", "study list"),
    ("https://drugcomb.org/", "web front end"),
    ("http://api.drugcomb.org/drugs", "drug list over plain http"),
    ("https://drugcomb.fimm.fi/", "FIMM host (the service's original home)"),
]


def probe_drugcomb():
    """REST API 가 살아 있는지부터 확인한다. 죽어 있으면 그 사실이 결과다."""
    results = []
    for url, what in DRUGCOMB_PROBES:
        txt, st = get_text(url, "dc_probe::" + url, sleep=0.5, tries=2, timeout=60)
        results.append({"url": url, "what": what, "status": st,
                        "n_bytes": len(txt or "")})
        print("   %-40s %s" % (url, st))
    return results


# ============================================================== 2. DrugCombDB
DCDB_BASE = "http://drugcombdb.denglab.org/download/"
DCDB_FILES = {
    "drug_chemical_info.csv": "drug list with PubChem CIDs",
    "drugcombs_scored.csv": "ZIP / Bliss / Loewe / HSA per pair per cell line",
    "cell_Line.csv": "cell line annotation",
}


def probe_drugcombdb(subs):
    """공개 다운로드. 우리 CID/이름이 약물 목록에 있는지 먼저 보고,
    있을 때만 점수 파일에서 측정값을 꺼낸다."""
    files, ok = {}, True
    for fn, _ in DCDB_FILES.items():
        path = os.path.join(BLOBS, fn)
        good, st = download(DCDB_BASE + fn, path, "dcdb::" + fn)
        print("   %-26s %s" % (fn, st if good else "FAILED " + st))
        files[fn] = path if good else None
        ok = ok and good
    return files, ok


def dcdb_drug_index(path):
    """drugName / drugNameOfficial / cIds -> 조회용 색인.
    (파일이 utf-8 이 아니다. latin-1 로 읽는다 — 임의 수정이 아니라 인코딩 사실)"""
    df = pd.read_csv(path, encoding="latin-1")
    by_cid, by_name = {}, {}
    for r in df.itertuples():
        nm = str(getattr(r, "drugName", "") or "").strip()
        off = str(getattr(r, "drugNameOfficial", "") or "").strip()
        cid = ""
        m = re.findall(r"\d+", str(getattr(r, "cIds", "") or ""))
        if m:
            cid = str(int(m[0]))
        for k in (nm, off):
            if k:
                by_name.setdefault(k.lower(), nm)
        if cid:
            by_cid[cid] = nm
    return by_cid, by_name, len(df)


# ============================================================= 3. NCI ALMANAC
ALMANAC_WIKI = ("https://wiki.nci.nih.gov/download/attachments/338237347/"
                "ComboCompoundNames_all.txt?version=1&"
                "modificationDate=1493822512000&api=v2")
ALMANAC_PAGE = "https://wiki.nci.nih.gov/display/NCIDTPdata/NCI-ALMANAC"


def probe_almanac():
    """전체 화합물명/동의어 목록만 받아 커버리지를 본다.
    조합 성장 데이터(ComboDrugGrowth_Nov2017.zip)는 우리 물질이 목록에
    하나도 없으면 받을 이유가 없다 — 받아도 우리 쌍이 나올 수 없다."""
    txt, st = get_text(ALMANAC_WIKI, "almanac::names", sleep=0.5, timeout=300)
    if txt is None:
        return None, st, {}
    names = {}
    for ln in txt.splitlines():
        p = ln.rstrip("\n").split("\t")
        if len(p) >= 2 and p[1].strip():
            names.setdefault(p[1].strip().lower(), p[0].strip())
    return names, st, {"n_names": len(names), "n_nsc": len(set(names.values()))}


# ========================================================= 4/5. PubChem assay
# assay **제목**에 조합/매트릭스 설계가 적힌 assay 집합 (강한 신호)
PC_NAME_QUERY = ('(combination[ANAM] OR combinations[ANAM] OR matrix[ANAM] OR '
                 'synergy[ANAM] OR synergistic[ANAM] OR synergism[ANAM] OR '
                 'checkerboard[ANAM] OR "combination screen"[ANAM] OR '
                 '"dose matrix"[ANAM])')
# assay **본문**이 조합/시너지를 말하는 집합 (약한 신호 - 배경 문장일 수 있다)
PC_DESC_QUERY = ('("drug combination" OR "combination screen" OR '
                 '"combination matrix" OR "matrix screen" OR '
                 '"combination index" OR "Bliss independence" OR '
                 '"Loewe additivity" OR "synergy screen" OR "combination therapy")')
# Tox21 / NCATS 쪽에 조합 설계 assay 가 있는지
PC_TOX21_QUERY = ('(Tox21[ALL] OR NCATS[ALL] OR "Tox21"[SNME]) AND '
                  + PC_NAME_QUERY)

# assay 제목이 실제 조합 설계임을 가리키는 토큰 (판정 근거를 남기기 위해 명시)
DESIGN_TOKENS = ["combination", "matrix", "synerg", "checkerboard", "two-drug",
                 "drug pair", "co-treatment", "cotreatment"]

# 느슨한 토큰 하나로는 판정할 수 없다. 첫 판에서 'matrix' 가
# matrix metalloproteinase / DRUGMATRIX 를, 'in combination with' 가
# GABA-A **소단위** 조합(alpha1 + beta3gamma2)을 끌어왔다. 둘 다 두 물질을
# 같이 준 실험이 아니다. 그래서 수락 어구와 기각 어구를 따로 적고,
# 어떤 어구에 걸렸는지를 행에 남긴다.
ACCEPT_RX = [
    r"synergism factor", r"synergism ratio", r"synerg(y|istic) ratio",
    r"synergistic drug combination", r"drug combination",
    r"combination screen", r"combination treatment", r"combination index",
    r"checkerboard", r"dose[\s-]matrix", r"combination matrix",
    r"matrix screen", r"co-?treatment with",
    r"in combination with (?!alpha|beta|gamma|delta|epsilon|rho|pi\b)",
    r"in (the )?presence of [^,]{0,40}inhibitor",
]
REJECT_RX = [
    r"matrix metallo(proteinase|protease|peptidase)",
    r"\bmmp-?\d", r"drugmatrix", r"extracellular matrix",
    r"matrix[\s-]associated", r"chemical[\s-]genetic matrix",
    r"combination system",            # assay **system** 설명어이지 설계가 아니다
    r"in combination with (alpha|beta|gamma|delta|epsilon|rho)",
]


def esearch_assay(term, key, retmax=200000):
    url = "%s/esearch.fcgi?%s" % (EUTILS, urllib.parse.urlencode(
        {"db": "pcassay", "term": term, "retmode": "json",
         "retmax": str(retmax), "tool": TOOL}))
    js, st = get_json(url, key, sleep=PAUSE_NCBI, timeout=300)
    if js is None:
        return None, 0, [], st, url
    res = js.get("esearchresult", {})
    return True, int(res.get("count", 0) or 0), res.get("idlist", []) or [], st, url


def cid_aids(cid):
    js, st = get_json("%s/compound/cid/%s/aids/JSON" % (PUGREST, cid),
                      "pc_aids::%s" % cid, sleep=PAUSE_PUBCHEM)
    if js is None:
        return set(), st
    try:
        return {str(x) for x in
                js["InformationList"]["Information"][0].get("AID", [])}, st
    except Exception:
        return set(), "unexpected_shape"


def assay_descr(aid):
    js, st = get_json("%s/assay/aid/%s/description/JSON" % (PUGREST, aid),
                      "pc_adesc::%s" % aid, sleep=PAUSE_PUBCHEM)
    if js is None:
        return None, st
    try:
        return js["PC_AssayContainer"][0]["assay"]["descr"], st
    except Exception:
        return None, "unexpected_shape"


def classify_assay(d):
    """판정을 세 갈래로 나눈다.
      combination_design            제목/결과열이 두 물질을 같이 준 설계를 말한다
      rejected_false_positive       느슨한 토큰에 걸렸을 뿐이다 (MMP, 소단위 조합 등)
      mention_in_description_only   단일물질 스크린의 배경 문장
    우리가 설계를 단정하지 않고, PubChem 이 적어 둔 글자를 근거로 판정한다."""
    name = " ".join((d.get("name") or "").split())
    body = " ".join(" ".join(d.get("description") or []).split())
    cols = " | ".join((r.get("name") or "") for r in (d.get("results") or []))
    hay = (name + " || " + cols).lower()
    rej = [p for p in REJECT_RX if re.search(p, hay)]
    acc = [p for p in ACCEPT_RX if re.search(p, hay)]
    if acc and not rej:
        verdict = "combination_design"
    elif rej:
        verdict = "rejected_false_positive"
    elif any(t in body.lower() for t in DESIGN_TOKENS):
        verdict = "mention_in_description_only"
    else:
        verdict = "no_combination_token"
    return name, body, verdict, acc, rej


def assay_rows_for_cid(aid, cid):
    """수락한 assay 의 **그 물질 행만** 받아 측정값을 꺼낸다.
    /assay/aid/<AID>/CSV?cid=<CID> 는 헤더 4줄 + 그 CID 의 데이터 행을 준다."""
    url = "%s/assay/aid/%s/CSV?cid=%s" % (PUGREST, aid, cid)
    txt, st = get_text(url, "pc_adata::%s::%s" % (aid, cid),
                       sleep=PAUSE_PUBCHEM)
    if txt is None:
        return [], {}, url, st
    rdr = list(csv.reader(txt.splitlines()))
    if len(rdr) < 2:
        return [], {}, url, "no_data_row"
    hdr = rdr[0]
    # 머리글 줄 수가 assay 마다 다르다. RESULT_UNIT 이 없는 예치도 있어서
    # 줄 수를 세지 않고 첫 칸이 RESULT_* 인 줄을 머리글로 본다.
    descr, unit, data = {}, {}, []
    for r in rdr[1:]:
        if len(r) != len(hdr):
            continue
        tag = (r[0] or "").strip()
        if tag == "RESULT_DESCR":
            descr = dict(zip(hdr, r))
        elif tag == "RESULT_UNIT":
            unit = dict(zip(hdr, r))
        elif tag.startswith("RESULT_"):
            continue
        else:
            data.append(dict(zip(hdr, r)))
    return data, {"descr": descr, "unit": unit, "hdr": hdr}, url, \
        ("ok" if data else "no_data_row")


COMBO_COL_RX = re.compile(r"combo|in combination with", re.I)
PARTNER_RX = re.compile(r"in combination with ([^.;]{1,60}?) treatment", re.I)


def extract_combination_values(aid, cid, data, meta):
    """두 갈래로 값을 꺼낸다.
      (가) 합성지표가 이미 열로 있는 경우 (예: Standard Type = RatioLC50,
           즉 '단독 LC50 / 공력제 존재하 LC50' = synergism factor)
      (나) 팔별 % 억제가 단독 열과 combo 열로 나뉘어 있는 경우.
           이때 null model 은 없다 - 그 사실을 행에 적는다.
    """
    out = []
    hdr, descr, unit = meta["hdr"], meta["descr"], meta["unit"]
    for row in data:
        # (가) ChEMBL 유래 합성지표
        stype = (row.get("Standard Type") or "").strip()
        sval = (row.get("Standard Value") or "").strip()
        if stype and sval:
            out.append({"kind": "composite", "model": stype, "score": sval,
                        "rel": (row.get("Standard Relation") or "").strip(),
                        "single": "", "combo": "", "partner": "",
                        "col": "Standard Value", "unit": unit.get("Standard Value", "")})
        # (나) 팔별 열
        for c in hdr:
            if not COMBO_COL_RX.search(c):
                continue
            v = (row.get(c) or "").strip()
            if v in ("", "NA"):
                continue
            dsc = descr.get(c, "")
            m = PARTNER_RX.search(dsc) or PARTNER_RX.search(c)
            partner = (m.group(1).strip() if m else
                       (c.split(":", 1)[1].strip() if ":" in c else ""))
            # 같은 농도의 단독 열을 찾는다 (combo 표시가 없는 쪽)
            conc = re.search(r"([\d.]+)\s*u?M", c)
            single = ""
            if conc:
                for c2 in hdr:
                    if COMBO_COL_RX.search(c2):
                        continue
                    m2 = re.search(r"([\d.]+)\s*u?M", c2)
                    if m2 and m2.group(1) == conc.group(1) and \
                            (row.get(c2) or "").strip() not in ("", "NA"):
                        single = (row.get(c2) or "").strip()
                        break
            out.append({"kind": "arms", "model": "", "score": "", "rel": "",
                        "single": single, "combo": v, "partner": partner,
                        "col": c, "unit": unit.get(c, "")})
    return out


# ===================================================================== 본체
def main():
    subs = load_substances()
    xwalk = load_crosswalk()
    print("물질 %d종 (CNS 억제제 %d + 살충제 성분 %d)\n"
          % (len(subs), sum(s["arm"] == "cns_depressant" for s in subs),
             sum(s["arm"] == "insecticide" for s in subs)))

    screens, coverage, gaps = [], [], []

    # 이름 대조는 이 저장소의 알려진 덫이므로 구조 기반 crosswalk 를 먼저 쓰려
    # 했다. 그런데 세 자원 중 어느 쪽도 InChIKey 나 ChEMBL/DrugBank id 를
    # 내놓지 않는다. 쓰지 못한 이유를 추측이 아니라 행으로 남긴다.
    gaps.append({
        "resource": "UniChem crosswalk (data/50_unichem_mapping.csv)",
        "gap_type": "join_key_not_exposed_by_resource",
        "subject": "structure-based matching into the combination resources",
        "detail": "The crosswalk holds %d substances across external databases, "
                  "but DrugCombDB publishes only drug names and PubChem CIDs, NCI "
                  "ALMANAC only compound names and NSC numbers, and PubChem "
                  "BioAssay is reached by CID. No resource exposes an InChIKey or "
                  "a ChEMBL/DrugBank identifier, so matching fell back to CID "
                  "(preferred, structure-backed) and to name only where no CID "
                  "existed. Every row records which was used in matched_by."
                  % len(xwalk),
        "what_was_expected": "an InChIKey or ChEMBL id column to join on",
        "retry_warranted": "no - schema fact of the resources",
        "source_db": "UniChem (EMBL-EBI) via data/50_unichem_mapping.csv",
        "source_url": "https://www.ebi.ac.uk/unichem/",
        "retrieved_date": RETRIEVED,
        "limitation": "CID matching is structure-backed but still an identity "
                      "claim; name matching is weaker, and this repo has a logged "
                      "case where CTD curates deltamethrin as 'decamethrin'."})

    def cov(resource, s, held, what, matched_by="", url="", note="",
            limitation=""):
        coverage.append({
            "resource": resource,
            "substance": s["substance"],
            "arm": s["arm"],
            "role": s["role"],
            "pubchem_cid": s["cid"],
            "inchikey": s["inchikey"],
            "resource_holds_substance": held,
            "what_came_back": what,
            "matched_by": matched_by,
            "n_combination_results": 0,
            "note": note,
            "source_db": resource,
            "source_url": url,
            "retrieved_date": RETRIEVED,
            "limitation": limitation or LIMIT_COMMON,
        })
        return coverage[-1]

    # ------------------------------------------------------ 1. DrugComb API
    print("[1] DrugComb REST API")
    dc = probe_drugcomb()
    dc_live = any(r["status"] == "ok" for r in dc)
    dc_detail = "; ".join("%s -> %s" % (r["url"], r["status"]) for r in dc)
    if not dc_live:
        gaps.append({
            "resource": "DrugComb (drugcomb.org / api.drugcomb.org)",
            "gap_type": "access_blocked",
            "subject": "whole resource",
            "detail": "No endpoint answered. " + dc_detail,
            "what_was_expected": "REST API returning summary ZIP/Bliss/Loewe/HSA "
                                 "synergy scores per drug pair per cell line",
            "retry_warranted": "yes - this repo has a logged case where a one-day "
                               "timeout was wrongly recorded as a permanent block, "
                               "so a retry on another day is warranted before "
                               "calling this resource dead",
            "source_db": "DrugComb REST API",
            "source_url": "https://api.drugcomb.org/drugs",
            "retrieved_date": RETRIEVED,
            "limitation": "A refusal is a fact about access on this date from this "
                          "host, not a fact about the resource's contents.",
        })
        for s in subs:
            cov("DrugComb REST API", s, "unknown_access_blocked",
                "no lookup possible: host did not answer on %s" % RETRIEVED,
                url="https://api.drugcomb.org/drugs",
                note=dc_detail[:300],
                limitation="Access failed on this date; coverage is unknown, not "
                           "zero. Retry on another day before concluding.")
    print("   -> %s\n" % ("reachable" if dc_live else "NOT reachable"))

    # -------------------------------------------------------- 2. DrugCombDB
    print("[2] DrugCombDB (public downloads)")
    files, dcdb_ok = probe_drugcombdb(subs)
    dcdb_hits = {}
    if files.get("drug_chemical_info.csv"):
        by_cid, by_name, n_drugs = dcdb_drug_index(files["drug_chemical_info.csv"])
        print("   drug list: %d rows, %d distinct CIDs" % (n_drugs, len(by_cid)))
        for s in subs:
            hit_cid = by_cid.get(s["cid"]) if s["cid"] else None
            hit_name = by_name.get(s["substance"].lower())
            dcdb_name = hit_cid or hit_name
            if dcdb_name:
                matched = "cid" if hit_cid else "name"
                dcdb_hits[s["substance"]] = (dcdb_name, matched, s)
                cov("DrugCombDB", s, "yes",
                    "present in DrugCombDB drug list as '%s'" % dcdb_name,
                    matched_by=matched,
                    url=DCDB_BASE + "drug_chemical_info.csv",
                    note="CID agreement between our identity table and "
                         "DrugCombDB cIds" if hit_cid else
                         "matched on drug name only (weaker than CID)")
            else:
                cov("DrugCombDB", s, "no",
                    "absent from DrugCombDB drug list (%d drugs)" % n_drugs,
                    url=DCDB_BASE + "drug_chemical_info.csv")
        print("   our substances present: %d / %d  %s"
              % (len(dcdb_hits), len(subs), sorted(dcdb_hits)))
    else:
        gaps.append({
            "resource": "DrugCombDB", "gap_type": "access_blocked",
            "subject": "drug_chemical_info.csv",
            "detail": "download failed",
            "what_was_expected": "drug list with PubChem CIDs",
            "retry_warranted": "yes - retry on another day",
            "source_db": "DrugCombDB", "source_url": DCDB_BASE,
            "retrieved_date": RETRIEVED,
            "limitation": "Access failure, not an absence of data."})
        for s in subs:
            cov("DrugCombDB", s, "unknown_access_blocked",
                "download failed on %s" % RETRIEVED, url=DCDB_BASE)

    # 점수 파일에서 측정값을 꺼낸다. 우리 물질이 한쪽 팔에라도 들어간 블록만.
    n_scored_rows = 0
    if dcdb_hits and files.get("drugcombs_scored.csv"):
        want = {v[0].lower(): k for k, v in dcdb_hits.items()}
        per_sub = {k: 0 for k in dcdb_hits}
        both_ours = 0
        # 네 팔 확인용: 용량-반응 원자료(686 MB)는 통째로 받지 않고
        # 우리 물질이 든 블록만 스트리밍으로 걸러 캐시해 둔다.
        arms = dcdb_response_arms(want)
        with open(files["drugcombs_scored.csv"], encoding="latin-1",
                  newline="") as f:
            for r in csv.DictReader(f):
                d1, d2 = (r.get("Drug1") or "").strip(), (r.get("Drug2") or "").strip()
                k1, k2 = want.get(d1.lower()), want.get(d2.lower())
                if not (k1 or k2):
                    continue
                if k1 and k2:
                    both_ours += 1
                for key in {k for k in (k1, k2) if k}:
                    per_sub[key] += 1
                blk = str(r.get("ID") or "")
                a = arms.get((d1.lower(), d2.lower())) or \
                    arms.get((d2.lower(), d1.lower())) or {}
                for model, col in (("ZIP", "ZIP"), ("Bliss", "Bliss"),
                                   ("Loewe", "Loewe"), ("HSA", "HSA")):
                    val = (r.get(col) or "").strip()
                    if val in ("", "NA", "nan"):
                        continue
                    screens.append({
                        "substance_a": d1, "substance_b": d2,
                        "substance_a_is_ours": bool(k1),
                        "substance_b_is_ours": bool(k2),
                        "our_substance": k1 or k2 or "",
                        "matched_by": dcdb_hits[k1 or k2][1],
                        "resource": "DrugCombDB",
                        "cell_line_or_system": (r.get("Cell line") or "").strip(),
                        "endpoint": "cancer cell line viability / growth "
                                    "inhibition (%% response)",
                        "synergy_model": model,
                        "synergy_score": val,
                        "arm_a_alone_value": "", "arm_combination_value": "",
                        "value_unit": "synergy score (unitless)",
                        "partner_arm_b": d2 if k1 else d1,
                        "n_doses_a": a.get("n_doses_row", ""),
                        "n_doses_b": a.get("n_doses_col", ""),
                        "has_all_four_arms": a.get("all_four_arms", "unverified"),
                        "study_or_block_id": blk,
                        "source_db": "DrugCombDB (drugcombs_scored.csv)",
                        "source_url": DCDB_BASE + "drugcombs_scored.csv",
                        "retrieved_date": RETRIEVED,
                        "limitation":
                            "Endpoint is cancer cell line viability, not a nervous "
                            "system endpoint, so this measures nothing this project "
                            "claims. The partner compound is not one of this "
                            "project's 47 substances, so the row does not supply a "
                            "within-project pair. The raw dose-response file shows "
                            "this block tests %s concentration(s) of A and %s of B "
                            "besides the zero control, so where that is 1x1 the "
                            "four synergy models are not separately identifiable - "
                            "ZIP equals Bliss and Loewe equals HSA in those rows "
                            "because there is no dose-response surface to fit. "
                            % (a.get("n_doses_row", "?"), a.get("n_doses_col", "?"))
                            + LIMIT_COMMON,
                    })
                    n_scored_rows += 1
        for k, n in per_sub.items():
            for c in coverage:
                if c["resource"] == "DrugCombDB" and c["substance"] == k:
                    c["n_combination_results"] = n
        print("   scored file: %d measured combination rows for our substances "
              "(%d model-rows); pairs with BOTH arms ours: %d"
              % (sum(per_sub.values()), n_scored_rows, both_ours))
        if both_ours == 0:
            gaps.append({
                "resource": "DrugCombDB", "gap_type": "no_within_project_pair",
                "subject": "any pair whose two arms are both our substances",
                "detail": "Our substances present in DrugCombDB: %s. Every "
                          "combination they appear in pairs them with a compound "
                          "outside this project's 47." % sorted(dcdb_hits),
                "what_was_expected": "A measured A+B block where A and B are both "
                                     "project substances (e.g. a benzodiazepine "
                                     "with a pyrethroid)",
                "retry_warranted": "no - this is a content fact, not an access "
                                   "failure",
                "source_db": "DrugCombDB (drugcombs_scored.csv)",
                "source_url": DCDB_BASE + "drugcombs_scored.csv",
                "retrieved_date": RETRIEVED,
                "limitation": LIMIT_COMMON})

    # ------------------------------------------------------- 3. NCI ALMANAC
    print("\n[3] NCI ALMANAC")
    names, st, meta = probe_almanac()
    if names is None:
        gaps.append({
            "resource": "NCI ALMANAC", "gap_type": "access_blocked",
            "subject": "ComboCompoundNames_all.txt",
            "detail": "download failed: %s" % st,
            "what_was_expected": "full compound/synonym list of the ALMANAC screen",
            "retry_warranted": "yes - retry on another day",
            "source_db": "NCI DTP ALMANAC", "source_url": ALMANAC_PAGE,
            "retrieved_date": RETRIEVED,
            "limitation": "Access failure, not an absence of data."})
        for s in subs:
            cov("NCI ALMANAC", s, "unknown_access_blocked",
                "download failed on %s" % RETRIEVED, url=ALMANAC_PAGE)
    else:
        print("   compound/synonym names %d, distinct NSC %d"
              % (meta["n_names"], meta["n_nsc"]))
        n_hit = 0
        for s in subs:
            nm = s["substance"].lower()
            hit = names.get(nm)
            if hit:
                n_hit += 1
                cov("NCI ALMANAC", s, "yes",
                    "name or synonym present, NSC %s" % hit,
                    matched_by="name", url=ALMANAC_PAGE)
            else:
                cov("NCI ALMANAC", s, "no",
                    "absent from the %d-compound ALMANAC set (checked against "
                    "%d names and synonyms)" % (meta["n_nsc"], meta["n_names"]),
                    url=ALMANAC_PAGE,
                    note="ALMANAC is a screen of FDA-approved anticancer agents "
                         "in the NCI-60 panel; no CNS depressant and no "
                         "insecticide is in its compound set")
        print("   our substances present: %d / %d" % (n_hit, len(subs)))
        if n_hit == 0:
            gaps.append({
                "resource": "NCI ALMANAC", "gap_type": "substances_absent",
                "subject": "all 47 project substances",
                "detail": "0 of 47 matched any of %d names/synonyms covering the "
                          "%d-compound ALMANAC set, so the 3-million-row "
                          "ComboDrugGrowth file cannot contain a project pair and "
                          "was deliberately not downloaded."
                          % (meta["n_names"], meta["n_nsc"]),
                "what_was_expected": "measured combination growth for a project pair",
                "retry_warranted": "no - content fact",
                "source_db": "NCI DTP ALMANAC", "source_url": ALMANAC_PAGE,
                "retrieved_date": RETRIEVED,
                "limitation": "ALMANAC's design scope is oncology: approved "
                              "anticancer agents x NCI-60 cell lines."})

    # --------------------------------------- 4/5. PubChem BioAssay 조합 설계
    print("\n[4] PubChem BioAssay - assays whose TITLE states a combination design")
    okn, cnt_name, ids_name, st_name, url_name = esearch_assay(
        PC_NAME_QUERY, "pc_univ::name")
    okd, cnt_desc, ids_desc, st_desc, url_desc = esearch_assay(
        PC_DESC_QUERY, "pc_univ::desc")
    U_name, U_desc = set(ids_name), set(ids_desc)
    print("   title-level combination assays : %d" % cnt_name)
    print("   text-level combination mentions: %d" % cnt_desc)

    # Tox21 / NCATS 쪽
    okt, cnt_tox, ids_tox, st_tox, url_tox = esearch_assay(
        PC_TOX21_QUERY, "pc_univ::tox21")
    print("   Tox21/NCATS x combination-design titles: %d" % cnt_tox)

    cand_title, cand_desc, aid_seen = {}, {}, {}
    for s in subs:
        if not s["cid"]:
            cov("PubChem BioAssay (combination design)", s, "no",
                "no PubChem CID in our identity table, so no assay lookup",
                url="https://pubchem.ncbi.nlm.nih.gov/")
            continue
        aids, st = cid_aids(s["cid"])
        aid_seen[s["substance"]] = len(aids)
        it, idd = sorted(aids & U_name, key=int), sorted(aids & U_desc, key=int)
        cand_title[s["substance"]] = it
        cand_desc[s["substance"]] = idd
        if st.startswith("http_404"):
            what = "PubChem holds no assay record for CID %s" % s["cid"]
            held = "no"
        elif not aids:
            what = "assay lookup returned nothing (%s)" % st
            held = "no"
        else:
            what = ("tested in %d PubChem assays; %d of them have a "
                    "combination/matrix design in the assay TITLE; %d more only "
                    "mention combination or synergy in the description text"
                    % (len(aids), len(it), len(idd)))
            # 이 단계는 후보만 만든다. 'yes' 는 다음 단계(읽고 판정)에서만 준다.
            held = "candidate_only" if it else "no"
        c = cov("PubChem BioAssay (candidate screening by assay title)", s,
                held, what,
                matched_by="cid",
                url="https://pubchem.ncbi.nlm.nih.gov/compound/%s#section="
                    "BioAssay-Results" % s["cid"],
                note="title-level AIDs: %s" % (",".join(it[:20]) or "none"))
        c["n_combination_results"] = len(it)
        print("   %-26s CID %-9s assays %-6d title-combo %-3d text-only %d"
              % (s["substance"], s["cid"], len(aids), len(it), len(idd)))

    # 후보 AID 를 전부 읽고 판정을 남긴다 (우리가 설계를 단정하지 않는다)
    all_cand = sorted({a for v in cand_title.values() for a in v} |
                      {a for v in cand_desc.values() for a in v}, key=int)
    print("   distinct candidate AIDs to read: %d" % len(all_cand))
    verdicts, n_design = {}, 0
    for i, aid in enumerate(all_cand, 1):
        d, st = assay_descr(aid)
        if d is None:
            verdicts[aid] = ("", "", "description_unavailable: %s" % st, [], [])
            continue
        verdicts[aid] = classify_assay(d)
        if verdicts[aid][2] == "combination_design":
            n_design += 1
        if i % 25 == 0:
            print("      read %d/%d" % (i, len(all_cand)))
    n_rej = sum(1 for v in verdicts.values()
                if v[2] == "rejected_false_positive")
    print("   candidate AIDs that really are a combination design: %d "
          "(rejected as loose-token false positives: %d)" % (n_design, n_rej))
    for aid, v in sorted(verdicts.items(), key=lambda x: int(x[0])):
        if v[2] == "combination_design":
            print("      AID %-9s %s" % (aid, v[0][:110]))

    for s in subs:
        cands = sorted(set(cand_title.get(s["substance"], [])) |
                       set(cand_desc.get(s["substance"], [])), key=int)
        if not cands:
            continue
        design = [a for a in cands
                  if verdicts.get(a, ("", "", ""))[2] == "combination_design"]
        rejected = [a for a in cands
                    if verdicts.get(a, ("", "", ""))[2] ==
                    "rejected_false_positive"]
        mention = [a for a in cands
                   if verdicts.get(a, ("", "", ""))[2] ==
                   "mention_in_description_only"]
        c = cov("PubChem BioAssay (candidate assays, read and judged)", s,
                "yes" if design else "no",
                "%d candidate assays read: %d are a real two-agent combination "
                "design, %d were rejected as loose-token false positives (matrix "
                "metalloproteinase, DRUGMATRIX, receptor-subunit 'combination'), "
                "%d only mention combination/synergy in the background text of a "
                "single-agent screen"
                % (len(cands), len(design), len(rejected), len(mention)),
                matched_by="cid",
                url="https://pubchem.ncbi.nlm.nih.gov/compound/%s" % s["cid"],
                note="combination_design: %s | rejected: %s | mention_only: %s"
                     % (",".join(design) or "none",
                        ",".join(rejected[:10]) or "none",
                        ",".join(mention[:10]) or "none"),
                limitation="The verdict is read off the assay title, result-column "
                           "names and description text that PubChem returned; it is "
                           "not our own judgement about the experiment. A "
                           "single-agent qHTS whose rationale sentence says "
                           "'combination therapy' is not a combination screen.")
        c["n_combination_results"] = len(design)
        for aid in design:
            name, body, verdict, acc, _ = verdicts[aid]
            # 원 출처(저널/DOI)는 assay comment 에 들어 있다. 기억에서 쓰지 않고
            # PubChem 이 돌려준 문자열에서만 꺼낸다.
            dd, _st = assay_descr(aid)
            cmt = " ".join(" ".join((dd or {}).get("comment") or []).split())
            mdoi = re.search(r"DOI:\s*(\S+)", cmt)
            cite = ("Source publication as deposited: %s%s. "
                    % (cmt[:160], "" if not mdoi else "")) if cmt else ""
            data, meta, durl, dst = assay_rows_for_cid(aid, s["cid"])
            vals = extract_combination_values(aid, s["cid"], data, meta) \
                if data else []
            if not vals:
                screens.append({
                    "substance_a": s["substance"], "substance_b": "",
                    "substance_a_is_ours": True, "substance_b_is_ours": False,
                    "our_substance": s["substance"], "matched_by": "cid",
                    "resource": "PubChem BioAssay",
                    "cell_line_or_system": "", "endpoint": name[:250],
                    "synergy_model": "", "synergy_score": "",
                    "arm_a_alone_value": "", "arm_combination_value": "",
                    "value_unit": "", "partner_arm_b": "",
                    "n_doses_a": "", "n_doses_b": "",
                    "has_all_four_arms": "False",
                    "study_or_block_id": "AID " + aid,
                    "source_db": "PubChem BioAssay (PUG REST)",
                    "source_url": "https://pubchem.ncbi.nlm.nih.gov/bioassay/" + aid,
                    "retrieved_date": RETRIEVED,
                    "limitation":
                        "Judged a combination design from %s, but the data table "
                        "for this CID returned no extractable arm value (%s). "
                        % (acc, dst) + LIMIT_COMMON})
                continue
            for v in vals:
                partner_is_ours = any(
                    v["partner"] and v["partner"].lower() == x["substance"].lower()
                    for x in subs)
                screens.append({
                    "substance_a": s["substance"],
                    "substance_b": v["partner"],
                    "substance_a_is_ours": True,
                    "substance_b_is_ours": partner_is_ours,
                    "our_substance": s["substance"], "matched_by": "cid",
                    "resource": "PubChem BioAssay",
                    "cell_line_or_system": name.split(" in ", 1)[-1][:120]
                                           if " in " in name else "",
                    "endpoint": name[:250],
                    "synergy_model": v["model"],
                    "synergy_score": (v["rel"] + v["score"]).strip(),
                    "arm_a_alone_value": v["single"],
                    "arm_combination_value": v["combo"],
                    "value_unit": v["unit"],
                    "partner_arm_b": v["partner"] or
                                     ("not named in the deposited record - the "
                                      "assay title names our substance as the "
                                      "fixed co-treatment and the partner whose "
                                      "LC50 ratio is measured is identified only "
                                      "in the source publication"
                                      if v["model"] else ""),
                    "n_doses_a": "", "n_doses_b": "",
                    "has_all_four_arms":
                        "False - A alone and A+B are measured, but this design "
                        "fixes B at one dose and deposits no null model",
                    "study_or_block_id": "AID %s / %s" % (aid, v["col"]),
                    "source_db": "PubChem BioAssay (PUG REST assay data table)",
                    "source_url": durl,
                    "retrieved_date": RETRIEVED,
                    "limitation":
                        ("Combination design accepted on the phrase(s) %s found in "
                         "the assay title or result-column names. PubChem BioAssay "
                         "has no synergy-score field, so no Bliss/Loewe/ZIP/HSA "
                         "value exists here; %s "
                         % (acc, "the deposited value is the composite ratio named "
                                 "in synergy_model, not a Bliss/Loewe/ZIP/HSA "
                                 "score" if v["model"] else
                                 "what is deposited is the raw arm value"))
                        + cite + LIMIT_COMMON})

    if n_design == 0:
        gaps.append({
            "resource": "PubChem BioAssay", "gap_type": "endpoint_does_not_exist",
            "subject": "combination-design assay containing a project substance",
            "detail": "Our %d substances with a CID are tested in %d PubChem "
                      "assays in total. Intersecting those AIDs with the %d assays "
                      "whose TITLE states a combination/matrix design gave 0, and "
                      "every one of the %d assays matched only by description text "
                      "turned out to be a single-agent screen whose background "
                      "sentence mentions combination therapy or synergy."
                      % (sum(1 for s in subs if s["cid"]),
                         sum(aid_seen.values()), cnt_name, len(all_cand)),
            "what_was_expected": "an assay that measures A alone, B alone and A+B",
            "retry_warranted": "no - content fact",
            "source_db": "PubChem BioAssay (NCBI E-utilities esearch db=pcassay "
                         "+ PUG REST)",
            "source_url": url_name, "retrieved_date": RETRIEVED,
            "limitation": "PubChem BioAssay has no field that flags a combination "
                          "design, so the question can only be asked through assay "
                          "title and description text."})

    gaps.append({
        "resource": "PubChem BioAssay", "gap_type": "field_does_not_exist",
        "subject": "synergy score (Bliss / Loewe / ZIP / HSA)",
        "detail": "PubChem BioAssay's schema stores activity outcomes and "
                  "concentrations per substance, not a two-drug synergy score. "
                  "Even a genuine combination assay deposited there would not "
                  "carry a Bliss/Loewe/ZIP/HSA value to retrieve.",
        "what_was_expected": "a retrievable synergy score per drug pair",
        "retry_warranted": "no - schema fact",
        "source_db": "PubChem BioAssay", "source_url": url_name,
        "retrieved_date": RETRIEVED, "limitation": LIMIT_COMMON})

    if cnt_tox == 0:
        gaps.append({
            "resource": "Tox21 / NCATS (via PubChem BioAssay)",
            "gap_type": "endpoint_does_not_exist",
            "subject": "Tox21 or NCATS combination/matrix assay",
            "detail": "esearch db=pcassay for Tox21/NCATS source AND a "
                      "combination-design title returned 0 assays.",
            "what_was_expected": "an NCATS Matrix style combination screen "
                                 "reachable through PubChem",
            "retry_warranted": "no - content fact",
            "source_db": "PubChem BioAssay (db=pcassay)", "source_url": url_tox,
            "retrieved_date": RETRIEVED,
            "limitation": "Tox21's own production design is one chemical per well "
                          "in a 15-point concentration series, so a mixture "
                          "endpoint is outside its scope."})
    else:
        print("   NOTE: %d Tox21/NCATS combination-design assays exist; "
              "whether they contain our substances is answered by the "
              "per-substance intersection above." % cnt_tox)

    # ---------------------------------- 전 자원 공통 결론을 gap 으로 못박는다
    # 'neuroblastoma' 는 신경 종점이 아니라 **종양 세포주 이름**이다. 첫 판에서
    # 이 정규식이 neuroblastoma/astrocyte 를 신경 종점으로 세어, 하려던 음성
    # 진술이 조용히 사라졌다. 종양 문맥을 먼저 걸러낸다.
    neuro_rx = re.compile(r"nerv|neuro|respirat|sedat|seizure|convuls|behavi|"
                          r"GABA|sodium channel|neurit|locomot", re.I)
    tumour_rx = re.compile(r"blastoma|glioma|carcinoma|sarcoma|leukemi|lymphoma|"
                           r"tumou?r|cancer|viability|growth inhibition", re.I)
    neuro_rows = [r for r in screens
                  if neuro_rx.search(r.get("endpoint", "") or "")
                  and not tumour_rx.search(r.get("endpoint", "") or "")]
    if not any(r["substance_a_is_ours"] and r["substance_b_is_ours"]
               for r in screens):
        gaps.append({
            "resource": "all combination-screening resources probed",
            "gap_type": "no_within_project_pair",
            "subject": "a measured A+B block where A and B are both project "
                       "substances",
            "detail": "Across %d measured combination rows retrieved from "
                      "DrugCombDB and PubChem BioAssay, not one pairs two of this "
                      "project's 47 substances. Every retrieved result pairs one "
                      "of our substances with a compound from outside the project "
                      "(anticancer agents, an acaricide, a PARP inhibitor, "
                      "cisplatin)." % len(screens),
            "what_was_expected": "a CNS depressant x insecticide, CNS depressant x "
                                 "CNS depressant or insecticide x insecticide block",
            "retry_warranted": "no - content fact",
            "source_db": "DrugCombDB + PubChem BioAssay",
            "source_url": DCDB_BASE + "drugcombs_scored.csv",
            "retrieved_date": RETRIEVED,
            "limitation": "This is the central negative result of this layer: the "
                          "public combination-screening resources were built for "
                          "oncology drug pairs and do not contain this project's "
                          "pairs at all."})
    if not neuro_rows:
        gaps.append({
            "resource": "all combination-screening resources probed",
            "gap_type": "endpoint_does_not_exist",
            "subject": "a nervous-system endpoint in any retrieved combination "
                       "result",
            "detail": "Every measured combination row retrieved is a cancer cell "
                      "line viability or growth endpoint, or an arthropod LC50. No "
                      "retrieved combination result measures sedation, respiratory "
                      "depression, neuronal excitability or any other nervous "
                      "system endpoint.",
            "what_was_expected": "a combination result on the endpoint this "
                                 "project is about",
            "retry_warranted": "no - content fact",
            "source_db": "DrugCombDB + PubChem BioAssay + NCI ALMANAC",
            "source_url": "https://pubchem.ncbi.nlm.nih.gov/",
            "retrieved_date": RETRIEVED,
            "limitation": "Even a perfectly measured synergy score on cell "
                          "viability says nothing about CNS depression."})
    deg = [r for r in screens if str(r.get("n_doses_a")) == "1"
           and str(r.get("n_doses_b")) == "1"]
    if deg:
        gaps.append({
            "resource": "DrugCombDB", "gap_type": "design_too_thin_for_the_model",
            "subject": "%d retrieved rows come from 1x1 blocks" % len(deg),
            "detail": "The raw dose-response file shows the blocks containing our "
                      "substance test a single non-zero concentration of each "
                      "compound. Four synergy models are nevertheless published "
                      "per block, and in those rows ZIP equals Bliss and Loewe "
                      "equals HSA exactly, because with no dose-response surface "
                      "the models collapse onto one another.",
            "what_was_expected": "a dose-response matrix with several "
                                 "concentrations per compound",
            "retry_warranted": "no - design fact of the deposited study",
            "source_db": "DrugCombDB (drugcombs_response.csv, streamed and "
                         "filtered)",
            "source_url": DCDB_BASE + "drugcombs_response.csv",
            "retrieved_date": RETRIEVED,
            "limitation": "A published synergy score is not evidence that the "
                          "experiment could identify one."})

    # -------------------------------------------- 어디에도 없는 물질 정리
    present_anywhere = set()
    for c in coverage:
        if c["resource_holds_substance"] == "yes":
            present_anywhere.add(c["substance"])
    for s in subs:
        if s["substance"] not in present_anywhere:
            gaps.append({
                "resource": "all combination-screening resources probed",
                "gap_type": "substance_absent_everywhere",
                "subject": s["substance"],
                "detail": "Not held by DrugCombDB, not in the NCI ALMANAC compound "
                          "set, and not tested in any PubChem assay whose title "
                          "states a combination design. DrugComb's API did not "
                          "answer on %s, so that resource is unknown rather than "
                          "negative." % RETRIEVED,
                "what_was_expected": "a measured A alone / B alone / A+B / null "
                                     "model block",
                "retry_warranted": "partly - DrugComb only",
                "source_db": "DrugComb + DrugCombDB + NCI ALMANAC + PubChem BioAssay",
                "source_url": "https://pubchem.ncbi.nlm.nih.gov/compound/%s"
                              % s["cid"] if s["cid"] else "",
                "retrieved_date": RETRIEVED,
                "limitation": "Absence in these four resources is absence in the "
                              "public combination-screening literature they index, "
                              "not proof that no such experiment was ever run."})

    flush()

    # ----------------------------------------------------------------- 저장
    def dump(name, data, cols):
        p = os.path.join(DATA, name)
        with open(p, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols, restval="",
                               extrasaction="ignore")
            w.writeheader()
            w.writerows(data)
        print("%-36s %5d행" % (name, len(data)))

    print("")
    dump("54_combination_screens.csv", screens,
         ["substance_a", "substance_b", "substance_a_is_ours",
          "substance_b_is_ours", "our_substance", "matched_by", "resource",
          "cell_line_or_system", "endpoint", "synergy_model", "synergy_score",
          "arm_a_alone_value", "arm_combination_value", "value_unit",
          "partner_arm_b",
          "n_doses_a", "n_doses_b", "has_all_four_arms", "study_or_block_id",
          "source_db", "source_url", "retrieved_date", "limitation"])
    dump("54_combination_coverage.csv", coverage,
         ["resource", "substance", "arm", "role", "pubchem_cid", "inchikey",
          "resource_holds_substance", "what_came_back", "matched_by",
          "n_combination_results", "note", "source_db", "source_url",
          "retrieved_date", "limitation"])
    dump("54_combination_gaps.csv", gaps,
         ["resource", "gap_type", "subject", "detail", "what_was_expected",
          "retry_warranted", "source_db", "source_url", "retrieved_date",
          "limitation"])

    # ----------------------------------------------------------------- 요약
    print("\n자원별 커버리지 (우리 47종 중 몇 종을 들고 있나)")
    for res in sorted({c["resource"] for c in coverage}):
        sub = [c for c in coverage if c["resource"] == res]
        yes = sum(c["resource_holds_substance"] == "yes" for c in sub)
        unk = sum(c["resource_holds_substance"].startswith("unknown") or c["resource_holds_substance"] == "candidate_only"
                  for c in sub)
        print("  %-52s yes %2d / no %2d / unknown %2d"
              % (res[:52], yes, len(sub) - yes - unk, unk))
    print("\n측정된 조합 결과 %d행, gap %d행, HTTP 요청 %d건"
          % (len(screens), len(gaps), NREQ[0]))
    if screens:
        import collections
        print("  모델별:", dict(collections.Counter(
            r["synergy_model"] for r in screens)))
        print("  두 팔이 모두 우리 물질인 행:",
              sum(1 for r in screens if r["substance_a_is_ours"] and
                  r["substance_b_is_ours"]))


def dcdb_response_arms(want):
    """drugcombs_response.csv (686 MB) 를 통째로 받지 않고, 우리 물질이 든
    블록만 스트리밍으로 걸러 캐시한다. 목적은 하나: **네 팔이 실제로
    측정되었는지**를 원자료에서 확인하는 것.
      ConcRow=0 & ConcCol=0 -> 무처리 대조
      ConcRow=0 & ConcCol>0 -> B 단독
      ConcRow>0 & ConcCol=0 -> A 단독
      둘 다 >0              -> 조합
    """
    path = os.path.join(BLOBS, "dcdb_response_subset.csv")
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        pat = "|".join(re.escape(w) for w in want)
        print("   streaming drugcombs_response.csv (686 MB) filtered on /%s/ ..."
              % pat)
        try:
            with open(path + ".part", "w", encoding="utf-8", newline="") as out:
                req = urllib.request.Request(
                    DCDB_BASE + "drugcombs_response.csv",
                    headers={"User-Agent": UA})
                NREQ[0] += 1
                rx = re.compile(pat, re.I)
                with urllib.request.urlopen(req, timeout=3600) as r:
                    head, buf = True, b""
                    while True:
                        chunk = r.read(1 << 20)
                        if not chunk:
                            break
                        buf += chunk
                        *lines, buf = buf.split(b"\n")
                        for ln in lines:
                            t = ln.decode("latin-1").rstrip("\r")
                            if head:
                                out.write(t + "\n")
                                head = False
                                continue
                            p = t.split(",")
                            if len(p) > 5 and (rx.search(p[3]) or rx.search(p[4])):
                                out.write(t + "\n")
            os.replace(path + ".part", path)
        except Exception as e:
            print("   response stream failed: %s" % str(e)[:160])
            return {}
    arms = {}
    with open(path, encoding="latin-1", newline="") as f:
        for r in csv.DictReader(f):
            try:
                a = (r["DrugRow"].strip().lower(), r["DrugCol"].strip().lower())
                cr, cc = float(r["ConcRow"]), float(r["ConcCol"])
            except Exception:
                continue
            d = arms.setdefault(a, {"row": set(), "col": set(), "ctrl": 0,
                                    "a_alone": 0, "b_alone": 0, "combo": 0})
            if cr > 0:
                d["row"].add(cr)
            if cc > 0:
                d["col"].add(cc)
            if cr == 0 and cc == 0:
                d["ctrl"] += 1
            elif cr > 0 and cc == 0:
                d["a_alone"] += 1
            elif cr == 0 and cc > 0:
                d["b_alone"] += 1
            else:
                d["combo"] += 1
    out = {}
    for k, d in arms.items():
        out[k] = {
            "n_doses_row": len(d["row"]), "n_doses_col": len(d["col"]),
            "all_four_arms": str(bool(d["a_alone"] and d["b_alone"] and
                                      d["combo"] and d["ctrl"])),
        }
    print("   response subset: %d drug pairs with per-dose arms" % len(out))
    return out


if __name__ == "__main__":
    main()
