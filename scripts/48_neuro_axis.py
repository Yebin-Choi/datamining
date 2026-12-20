# -*- coding: utf-8 -*-
"""
층48, 신경·정신 축의 **기준 유전자 집합**을 데이터베이스에서 만든다.

왜 이 파일이 필요한가
  이 프로젝트의 보고서 축은 "신경독성 관련 유전자/단백질/경로를 공유하는가"로
  혼합 독성 가능성을 보는 것이다. 노출 축은 둘이다.
    (1) 국제 통제 중추신경억제 의약품 32종   (01_incb_targets / 01d_identity_all32)
    (2) 가정용 살충제 성분 15종              (44_insecticide_identity)
  두 축이 **같은 유전자에서 만나는가**를 물으려면, 먼저 "무엇이 신경독성/신경질환/
  정신질환 유전자인가"를 분석자가 주장하는 대신 데이터베이스에서 받아와야 한다.
  그 기준 집합이 이 스크립트의 산출물이고, 이후 모든 교차 분석이 여기에 조인한다.
  그래서 출처(provenance)가 행 단위로 끝까지 붙어 있어야 한다.

네 블록, axis 열로 분리해 둔다 (절대 합치지 않는다)
  neurotoxicity : AOP-Wiki 의 신경계 유해결과경로. 핵심사건(KE)과 분자개시사건(MIE),
                  그리고 MIE 가 지목한 단백질(Protein Ontology 객체).
                  → "독성 기전"으로서의 신경 유전자. 경로 지식 기반.
  neuro_disease : CTD 화학물질-질병(신경계) + Open Targets 신경계 질환 연관 표적.
                  → "질병과 연관된" 신경 유전자. 문헌/유전학 기반.
  psychiatric   : CTD 화학물질-질병(정신질환) + Open Targets 정신질환 연관 표적.
                  → 과제 가산점 항목(정신질환과의 연관성)의 입력.
  pathway       : 위에서 모인 유전자 집합의 KEGG/Reactome 경로 멤버십.
                  → 서로 다른 DB 의 유전자를 "같은 경로에서 만난다"로 잇는 접착제.

연결 키
  gene_id 는 가능한 한 **Entrez GeneID** 로 맞춘다. DB 마다 기호가 다르고
  (HGNC 기호, UniProt 유전자명, CTD InferenceGeneSymbol, Open Targets
  approvedSymbol) 기호만으로 조인하면 별칭 때문에 조용히 어긋난다.
  기호→Entrez 변환은 KEGG 의 사람 유전자 목록(rest.kegg.jp/list/hsa)을 사전으로
  쓴다. 1차 기호가 안 맞으면 별칭까지 본다. 끝내 못 맞춘 기호는 gene_id 를 비워
  두고 기호만 남기며 gaps 에 적는다 (버리지 않는다).

가장 틀리기 쉬운 지점 (limitation 문장에 그대로 넣는다)
  * 어떤 유전자가 신경질환에 **주석**되어 있다는 것은, 그 유전자에 닿는 화학물질이
    그 질환을 **일으킨다**는 뜻이 아니다. 주석은 질병 쪽 지식이고, 화학물질 쪽
    인과는 별개로 보여야 한다.
  * CTD 의 추론 연관(InferenceGeneSymbol 이 있고 DirectEvidence 가 빈 행)은
    공유 유전자 수로 문헌에서 **유도된** 연관이지 측정이 아니다. 직접 증거
    (marker/mechanism, therapeutic)와 절대 섞지 않는다. ctd_evidence_class 열로
    끝까지 구분해 둔다.
  * Open Targets 연관 점수는 여러 증거형의 합성값이고, 상위 N개만 받았으므로
    "연관 없음"이 아니라 "이 절단선 아래"일 수 있다.

재현성
  HTTP 응답은 data/_cache_layer48.json 에 캐시한다. 다시 돌리면 네트워크를 거의
  쓰지 않고 같은 결과가 나온다. 막힌 호스트는 우회하지 않고 access_blocked 로
  gap 에 적고 넘어간다.
"""
import csv
import gzip
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
CACHE_PATH = os.path.join(DATA, "_cache_layer48.json")
AOP_SRC = os.path.join(DATA, "_parts", "aopwiki", "aop-wiki-xml.gz")
CTD_SRC = os.path.join(DATA, "_parts", "ctd", "CTD_chemicals_diseases.csv.gz")
TODAY = time.strftime("%Y-%m-%d")
NS = "{http://www.aopkb.org/aop-xml}"
UA = "datamining-coursework/1.0 (python-urllib)"
GQL = "https://api.platform.opentargets.org/api/v4/graphql"

# 전 블록 공통 한계 문장. 이 축에서 제일 틀리기 쉬운 두 가지를 못 박는다.
LIMIT = (
    "A gene being annotated to a neurological or psychiatric disease does NOT mean "
    "that a chemical reaching that gene causes the disease; disease annotation is "
    "knowledge about the disease, not evidence of chemical causation. CTD inferred "
    "associations (inference_gene set, no direct_evidence) are literature-derived "
    "inferences computed from shared genes, not measurements, and are kept in a "
    "separate ctd_evidence_class value so they are never pooled with direct evidence. "
    "Open Targets association scores are composite over evidence types and only the "
    "top-ranked targets per disease were retrieved, so absence here means below the "
    "retrieval cut-off, not absence of association."
)

cache = json.load(open(CACHE_PATH, encoding="utf-8")) if os.path.exists(CACHE_PATH) else {}
NREQ = [0]
gaps = []


# gap 행에도 어느 출처를 두드렸는지 남긴다. 나중에 "왜 비었나"를 묻는 사람이
# 파일만 보고 재시도할 수 있어야 하기 때문이다.
STEP_SRC = {
    "aopwiki_parse": ("AOP-Wiki XML distribution", "https://aopwiki.org/downloads"),
    "aopwiki_nervous_system": ("AOP-Wiki XML distribution", "https://aopwiki.org/downloads"),
    "uniprot_pr_resolve": ("UniProtKB REST (reviewed, Homo sapiens)",
                           "https://rest.uniprot.org/uniprotkb/search"),
    "read_arms": ("project identity files", "data/01_incb_targets.csv; data/44_insecticide_identity.csv"),
    "ctd_stream": ("CTD chemicals-diseases (official bulk distribution)",
                   "https://ctdbase.org/downloads/"),
    "ctd_chemical_match": ("CTD chemicals-diseases (official bulk distribution)",
                           "https://ctdbase.org/downloads/"),
    "opentargets_search": ("Open Targets Platform (GraphQL v4)", GQL),
    "opentargets": ("Open Targets Platform (GraphQL v4)", GQL),
    "opentargets_associated_targets": ("Open Targets Platform (GraphQL v4)", GQL),
    "kegg_symbol_index": ("KEGG REST", "https://rest.kegg.jp/list/hsa"),
    "kegg_pathway_names": ("KEGG REST", "https://rest.kegg.jp/list/pathway/hsa"),
    "kegg_link": ("KEGG REST", "https://rest.kegg.jp/link/pathway/"),
    "reactome": ("Reactome AnalysisService",
                 "https://reactome.org/AnalysisService/identifiers/projection"),
    "symbol_to_entrez": ("KEGG REST", "https://rest.kegg.jp/list/hsa"),
}
GAP_LIMIT = ("A gap row says this source returned nothing or failed at this step; it is "
             "not evidence of absence. " + LIMIT)


def gap(axis, step, reason, detail=""):
    db, url = STEP_SRC.get(step, ("", ""))
    gaps.append({"axis": axis, "step": step, "reason": reason,
                 "detail": str(detail)[:300], "source_db": db, "source_url": url,
                 "retrieved_date": TODAY, "limitation": GAP_LIMIT})


def flush():
    tmp = CACHE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f)
    os.replace(tmp, CACHE_PATH)


def fetch(url, key, data=None, ctype=None, tries=3, sleep=0.34):
    """(text, status). 성공만 캐시한다. 403/429 가 반복되면 우회하지 않고 포기한다."""
    if key in cache:
        return cache[key], 200
    for i in range(tries):
        NREQ[0] += 1
        try:
            body = data.encode("utf-8") if isinstance(data, str) else data
            hdr = {"User-Agent": UA}
            if ctype:
                hdr["Content-Type"] = ctype
            req = urllib.request.Request(url, data=body, headers=hdr)
            with urllib.request.urlopen(req, timeout=180) as r:
                txt = r.read().decode("utf-8", "replace")
            cache[key] = txt
            flush()
            time.sleep(sleep)
            return txt, 200
        except urllib.error.HTTPError as e:
            if e.code == 404:
                cache[key] = ""
                return "", 404
            if e.code in (403, 429) and i == tries - 1:
                return None, e.code
            if e.code in (429, 500, 502, 503) and i < tries - 1:
                time.sleep(4 * (i + 1))
                continue
            return None, e.code
        except Exception:
            if i == tries - 1:
                return None, -1
            time.sleep(3 * (i + 1))
    return None, -1


def gql(query, key, tries=4):
    if key in cache:
        try:
            return json.loads(cache[key])
        except Exception:
            del cache[key]
    payload = json.dumps({"query": query})
    for i in range(tries):
        NREQ[0] += 1
        try:
            req = urllib.request.Request(
                GQL, data=payload.encode("utf-8"),
                headers={"Content-Type": "application/json", "User-Agent": UA})
            with urllib.request.urlopen(req, timeout=180) as r:
                txt = r.read().decode("utf-8", "replace")
            cache[key] = txt
            flush()
            time.sleep(0.34)
            return json.loads(txt)
        except urllib.error.HTTPError as e:
            if e.code in (403, 429) and i == tries - 1:
                return {"__error__": "access_blocked HTTP %s" % e.code}
            time.sleep(3 * (i + 1))
        except Exception as e:
            if i == tries - 1:
                return {"__error__": str(e)}
            time.sleep(3 * (i + 1))
    return {"__error__": "unreachable"}


def chunks(seq, n):
    seq = list(seq)
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def dump(name, rows, cols=None):
    p = os.path.join(DATA, name)
    c = cols or (list(rows[0].keys()) if rows else [])
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=c, restval="")
        w.writeheader()
        w.writerows(rows)
    return p, len(rows)


# --------------------------------------------------------------------------
# 0) 기호 -> Entrez GeneID 사전
# --------------------------------------------------------------------------
def build_symbol_index():
    """KEGG 사람 유전자 목록을 기호(1차+별칭) -> Entrez GeneID 사전으로 바꾼다.

    사람에서 KEGG 의 hsa:NNNN 는 Entrez GeneID 와 같은 번호다. 한 번의 요청으로
    2만여 행을 받아 사전을 만든다. 1차 기호가 우선이고 별칭은 비어 있을 때만 쓴다
    (별칭은 서로 충돌하기 때문에 1차를 덮어쓰면 안 된다).
    """
    txt, st = fetch("https://rest.kegg.jp/list/hsa", "kegg:list:hsa", sleep=0.5)
    primary, alias = {}, {}
    if not txt:
        gap("pathway", "kegg_symbol_index", "request_failed", "HTTP %s" % st)
        return primary, alias
    for line in txt.strip().splitlines():
        a = line.split("\t")
        if len(a) < 4:
            continue
        gid = a[0].split(":")[-1]
        names = a[3].split(";")[0]
        syms = [s.strip().upper() for s in names.split(",") if s.strip()]
        if not syms:
            continue
        primary.setdefault(syms[0], gid)
        for s in syms[1:]:
            alias.setdefault(s, gid)
    print("기호 사전: 1차 %d개, 별칭 %d개 (KEGG rest/list/hsa)" % (len(primary), len(alias)))
    return primary, alias


def to_entrez(symbol, primary, alias):
    s = (symbol or "").strip().upper()
    if not s:
        return ""
    return primary.get(s) or alias.get(s) or ""


# --------------------------------------------------------------------------
# 1) AOP-Wiki : 신경계 AOP 의 핵심사건 / MIE / MIE 가 지목한 단백질
# --------------------------------------------------------------------------
# 29_aopwiki_neuro.py 와 같은 정규식을 쓴다. 신경계 판정 기준이 두 파일에서
# 달라지면 두 산출물을 같이 읽을 수 없게 되므로 의도적으로 복제한다.
NEURO_RE = re.compile(
    r"neuro\w*|neural|neuron\w*|synap\w*|axon\w*|dendrit\w*|glia\w*|astrocyt\w*|"
    r"myelin\w*|\bnerve\b|\bbrain\b|cerebr\w*|cognit\w*|learning|memory|"
    r"seizure|convulsi\w*|gaba\w*|nmda|acetylcholinesterase|dopamin\w*|"
    r"serotoni\w*|ion channel|sodium channel|calcium channel|potassium channel",
    re.I)

AOP_LIMIT = (
    "AOP-Wiki AOPs differ in development stage and the XML distribution does not carry "
    "the OECD endorsement stage as a scalar, so endorsed and draft AOPs cannot be told "
    "apart here. A key event is a proposed mechanistic step, not a measurement. "
    + LIMIT)


def parse_aopwiki():
    if not os.path.exists(AOP_SRC):
        gap("neurotoxicity", "aopwiki_parse", "source_missing", AOP_SRC)
        return [], []

    kes, aops, objects = {}, [], {}
    # biological-event 는 key-event 안에 중첩되어 있으므로, key-event 를 clear()
    # 하기 전에 그 안의 object-id 를 먼저 거둬야 한다.
    with gzip.open(AOP_SRC, "rt", encoding="utf-8", errors="replace") as f:
        for ev, el in ET.iterparse(f, events=("end",)):
            t = el.tag
            if t == NS + "biological-object":
                objects[el.get("id")] = {
                    "source": (el.findtext(NS + "source") or "").strip(),
                    "source_id": (el.findtext(NS + "source-id") or "").strip(),
                    "name": (el.findtext(NS + "name") or "").strip(),
                }
                el.clear()
            elif t == NS + "key-event":
                kid = el.get("id")
                if kid:  # 최상위 정의만. AOP 안의 참조는 key-event-id 속성을 쓴다.
                    objs = [b.get("object-id") for b
                            in el.findall(NS + "biological-events/" + NS + "biological-event")]
                    kes[kid] = {
                        "title": (el.findtext(NS + "title") or "").strip(),
                        "bio_level": (el.findtext(NS + "biological-organization-level") or "").strip(),
                        "objects": [o for o in objs if o],
                    }
                    el.clear()
            elif t == NS + "aop":
                mie = [m.get("key-event-id") for m
                       in el.findall(NS + "molecular-initiating-event")]
                ao = [a.get("key-event-id") for a in el.findall(NS + "adverse-outcome")]
                kelist = [k.get("key-event-id") for k
                          in el.findall(NS + "key-events/" + NS + "key-event")]
                aops.append({
                    "id": el.get("id"),
                    "title": (el.findtext(NS + "title") or "").strip(),
                    "short_name": (el.findtext(NS + "short-name") or "").strip(),
                    "status": (el.findtext(NS + "oecd-project") or "").strip() or "not_in_xml",
                    "mie": [m for m in mie if m],
                    "ao": [a for a in ao if a],
                    "kes": [k for k in kelist if k],
                })
                el.clear()
    print("AOP-Wiki: AOP %d개, 핵심사건 정의 %d개, 생물객체 %d개"
          % (len(aops), len(kes), len(objects)))
    return aops, (kes, objects)


def aopwiki_block():
    aops, pair = parse_aopwiki()
    if not aops:
        return [], []
    kes, objects = pair

    rows = []
    n_neuro_aop = 0
    for a in aops:
        ao_t = " ; ".join(kes.get(k, {}).get("title", "") for k in a["ao"])
        mie_t = " ; ".join(kes.get(k, {}).get("title", "") for k in a["mie"])
        all_t = " ; ".join(kes.get(k, {}).get("title", "") for k in a["kes"])
        # 29_ 와 같은 판정: AOP 제목 + 유해결과 + MIE + 전체 핵심사건 제목을 본다.
        if not NEURO_RE.search(" ".join([a["title"], ao_t, mie_t, all_t])):
            continue
        n_neuro_aop += 1
        for k in a["kes"] or a["mie"]:
            info = kes.get(k, {})
            # 그 핵심사건이 지목한 객체 중 Protein Ontology(PR) 항목만 유전자/단백질로 본다.
            # CHEBI/GO/UBERON/CL 은 분자가 아니라 화학종·과정·조직이므로 제외한다.
            objs = [objects.get(o, {}) for o in info.get("objects", [])]
            prot = [o for o in objs if o.get("source") == "PR" and o.get("name")]
            other = [o for o in objs if o.get("source") != "PR" and o.get("name")]
            if not prot:
                prot = [{}]
            for o in prot:
                rows.append({
                    "aop_id": a["id"], "aop_title": a["title"][:220],
                    "aop_short_name": a["short_name"][:120],
                    "aop_status": a["status"],
                    "aop_adverse_outcomes": ao_t[:220],
                    "key_event_id": k,
                    "key_event_title": info.get("title", "")[:220],
                    "biological_organization_level": info.get("bio_level", ""),
                    "is_mie": k in a["mie"],
                    "is_adverse_outcome": k in a["ao"],
                    "is_nervous_system": bool(NEURO_RE.search(info.get("title", ""))),
                    "object_source": o.get("source", ""),
                    "object_source_id": o.get("source_id", ""),
                    "named_gene_or_protein": o.get("name", ""),
                    "non_protein_objects": "; ".join(
                        "%s:%s" % (x.get("source", ""), x.get("name", "")) for x in other)[:200],
                    "source_db": "AOP-Wiki XML distribution",
                    "source_url": "https://aopwiki.org/events/" + str(k),
                    "retrieved_date": TODAY, "limitation": AOP_LIMIT,
                })
    print("신경계 AOP %d개 -> 핵심사건 행 %d개, 단백질이 이름 붙은 행 %d개"
          % (n_neuro_aop, len(rows),
             sum(1 for r in rows if r["named_gene_or_protein"])))
    if not rows:
        gap("neurotoxicity", "aopwiki_nervous_system", "no_rows",
            "NEURO_RE matched no AOP")
    return rows, []


def resolve_pr_proteins(names):
    """AOP-Wiki 가 이름으로 적은 단백질을 UniProt 로 사람 유전자 기호+GeneID 로 바꾼다.

    AOP-Wiki 의 PR 식별자는 대부분 PRO 내부 번호(PR:000003626)라 그대로는 유전자로
    못 쓴다. 그래서 이름(예: acetylcholinesterase)을 UniProt 의 사람 reviewed
    항목에 맞춘다. 문제는 UniProt 전문검색이 이름을 **포함**만 해도 걸린다는 것이다.
    "acetylcholinesterase" 에 ACHE 뿐 아니라 COLQ(아세틸콜린에스터라제 **집합**
    서브유닛)와 CUTA 까지 딸려 온다. 검색 적중을 그대로 쓰면 틀린 유전자가 기준집합에
    들어가고, 반대로 한 건으로 좁혀질 때만 받으면 ACHE 조차 버려진다 (첫 실행에서
    실제로 그래서 신경독성 축이 9개로 쪼그라들었다).

    그래서 **UniProt 가 적은 추천 단백질명(recommended name)** 으로 두 단계를 밟는다.
      exact  : 추천명이 질의 이름과 정확히 같다              -> 그 유전자 하나
      family : 추천명이 질의 이름을 부분문자열로 포함한다     -> 포함하는 것 전부
    AOP-Wiki 가 "muscarinic acetylcholine receptor" 처럼 **과(family)** 수준으로
    적어 둔 MIE 가 많기 때문에 family 확장은 자료를 왜곡하는 것이 아니라 자료가
    말하는 그대로다. 다만 과 수준은 어느 구성원인지 지목하지 못하므로 등급을 한 단계
    낮추고 name_resolution 열에 남겨 나중에 걸러낼 수 있게 한다.
    추천명 어디에도 질의 이름이 없으면(ESR 질의에 딸려온 NCOA7 등) 버린다.
    종이 명시된 이름((fruit fly) 등)은 사람 축이 아니므로 애초에 제외한다.
    """
    out = {}
    for nm in sorted(names):
        if "(" in nm and re.search(r"\((fruit fly|zebrafish|mouse|rat|nematode|frog|"
                                   r"chicken|yeast|fish|xenopus|bird|insect)\)", nm, re.I):
            gap("neurotoxicity", "uniprot_pr_resolve", "non_human_object", nm)
            continue
        q = urllib.parse.quote(
            '(protein_name:"%s") AND (organism_id:9606) AND (reviewed:true)'
            % nm.replace('"', " "))
        url = ("https://rest.uniprot.org/uniprotkb/search?query=%s"
               "&fields=accession,gene_primary,protein_name,xref_geneid"
               "&format=json&size=25" % q)
        txt, st = fetch(url, "up2:%s" % nm.lower(), sleep=0.4)
        if txt is None:
            gap("neurotoxicity", "uniprot_pr_resolve",
                "access_blocked" if st in (403, 429) else "request_failed",
                "%s HTTP %s" % (nm, st))
            continue
        try:
            js = json.loads(txt)
        except Exception:
            gap("neurotoxicity", "uniprot_pr_resolve", "non_json", nm)
            continue
        res = js.get("results") or []
        if not res:
            gap("neurotoxicity", "uniprot_pr_resolve", "no_human_reviewed_hit", nm)
            continue

        low = nm.strip().lower()
        cands = []     # (symbol, accession, geneid, recommended_name)
        for r in res:
            rec = (((r.get("proteinDescription") or {}).get("recommendedName") or {})
                   .get("fullName") or {}).get("value") or ""
            sym = ""
            for g in r.get("genes") or []:
                sym = ((g.get("geneName") or {}).get("value") or "").strip().upper()
                if sym:
                    break
            if not sym:
                continue
            gid = next((x.get("id", "") for x in r.get("uniProtKBCrossReferences") or []
                        if x.get("database") == "GeneID"), "")
            cands.append((sym, r.get("primaryAccession", ""), gid, rec))

        exact = [c for c in cands if c[3].strip().lower() == low]
        family = [c for c in cands if low in c[3].strip().lower()]
        if exact:
            out[nm] = ("exact", [exact[0]])
        elif family:
            out[nm] = ("family", sorted({c[0]: c for c in family}.values()))
            gap("neurotoxicity", "uniprot_pr_resolve", "family_level_name",
                "%s -> %s (AOP names the family, not one member)"
                % (nm, ",".join(sorted({c[0] for c in family}))[:140]))
        else:
            gap("neurotoxicity", "uniprot_pr_resolve", "no_recommended_name_match",
                "%s -> search hits %s but none of their UniProt recommended names "
                "contain the queried name"
                % (nm, ",".join(sorted({c[0] for c in cands})[:6]) or "none"))
    n_exact = sum(1 for v in out.values() if v[0] == "exact")
    print("AOP-Wiki 단백질 이름 %d개 중 %d개 해석 (정확 %d, 과 수준 %d -> 유전자 %d개)"
          % (len(names), len(out), n_exact, len(out) - n_exact,
             len({c[0] for v in out.values() for c in v[1]})))
    return out


# --------------------------------------------------------------------------
# 2) CTD 화학물질-질병 : 두 노출 축 모두, 신경/정신질환
# --------------------------------------------------------------------------
# 24_ctd_diseases.py 의 신경 정규식을 바탕으로 하되, 정신질환을 별도 축으로 떼어낸다.
# 합쳐 두면 "정신질환과의 연관성"을 따로 셀 수 없기 때문이다.
NEURO_DIS = re.compile(
    r"nerv\w*|neuro\w*|neural|brain|cerebr\w*|encephal\w*|seizure|epilep\w*|"
    r"coma\b|consciousness|cognit\w*|dementia|alzheimer|parkinson|huntington|"
    r"amnesia|ataxia|tremor|myoclon\w*|dyskines\w*|neuropath\w*|demyelinat\w*|"
    r"sedation|somnolence|hypnot\w*|delirium|psychomotor|dysarthria|"
    r"motor neuron|multiple sclerosis|sclerosis, amyotrophic", re.I)
PSYCH_DIS = re.compile(
    r"psychiatr\w*|mental disorder\w*|psychos\w*|psychotic|schizophreni\w*|"
    r"depress\w*|bipolar|mania\b|manic|anxiety|panic disorder|phobi\w*|"
    r"obsessive|attention deficit|autis\w*|substance.related|drug depend\w*|"
    r"addict\w*|alcoholis\w*|withdrawal|abuse\b|suicid\w*|mood disorder\w*|"
    r"stress disorders|personality disorder\w*|sleep (initiation|wake|disorder)",
    re.I)

CTD_LIMIT = (
    "CTD DirectEvidence has three distinct meanings (marker/mechanism, therapeutic, and "
    "empty = inferred via a shared gene). Pooling them makes a therapeutic indication look "
    "like a toxicity finding. " + LIMIT)

# CTD 의 화학물질명 표기가 우리 쪽과 다른 경우만 손으로 둔다. 가능하면 CASRN 으로 맞춘다.
DRUG_ALIAS = {
    "gamma-hydroxybutiric acid": ["sodium oxybate", "gamma-hydroxybutyric acid",
                                  "oxybate sodium", "hydroxybutyrate"],
    "pethidine": ["meperidine"],
    "methylphenobarbital": ["mephobarbital"],
    "dextropropoxyphene": ["propoxyphene"],
}
INSECT_ALIAS = {
    "piperonyl butoxide (pbo)": ["piperonyl butoxide"],
    "α-cypermethrin": ["alpha-cypermethrin", "cypermethrin"],
    "zeta-cypermethrin": ["cypermethrin"],
    "lambda-cyhalothrin": ["cyhalothrin", "lambda-cyhalothrin"],
    "d-phenothrin": ["phenothrin"],
    "pyrethrins": ["pyrethrins", "pyrethrum"],
}


def read_arms():
    """두 노출 축의 (이름, CASRN) 목록. 이름은 소문자, CAS 는 문자열 그대로."""
    name2arm, cas2arm = {}, {}

    def add(nm, cas, arm, label):
        nm = (nm or "").strip().lower()
        if nm:
            name2arm[nm] = (arm, label)
        c = (cas or "").strip()
        if c:
            cas2arm[c] = (arm, label)

    drugs = set()
    for fn, ncol, ccol in (("01_incb_targets.csv", "requested_name", "cas_incb"),
                           ("01d_identity_all32.csv", "requested_name", "cas_incb")):
        p = os.path.join(DATA, fn)
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                nm = (r.get(ncol) or "").strip().lower()
                if not nm:
                    continue
                drugs.add(nm)
                add(nm, r.get(ccol), "drug", nm)
                for a in DRUG_ALIAS.get(nm, []):
                    add(a, "", "drug", nm)

    ins = set()
    p = os.path.join(DATA, "44_insecticide_identity.csv")
    if os.path.exists(p):
        with open(p, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                nm = (r.get("ingredient") or "").strip()
                low = nm.lower()
                if not low:
                    continue
                ins.add(low)
                add(low, r.get("cas_pubchem") or r.get("cas_in_workbook"),
                    "insecticide", low)
                for a in INSECT_ALIAS.get(low, []):
                    add(a, "", "insecticide", low)
    else:
        gap("neuro_disease", "read_arms", "source_missing", p)
    print("노출 축: 의약품 %d종, 살충제 성분 %d종 (이름키 %d, CAS키 %d)"
          % (len(drugs), len(ins), len(name2arm), len(cas2arm)))
    return name2arm, cas2arm, drugs, ins


def ctd_block():
    if not os.path.exists(CTD_SRC):
        gap("neuro_disease", "ctd_stream", "source_missing", CTD_SRC)
        return [], set(), set()
    name2arm, cas2arm, drugs, ins = read_arms()

    rows, seen = [], set()
    n_read = 0
    # 165MB gz 는 통째로 올리지 않는다. 한 줄씩 흘리며 우리 물질만 거른다.
    with gzip.open(CTD_SRC, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("#"):
                continue
            n_read += 1
            try:
                p_ = next(csv.reader([line.rstrip("\n")]))
            except Exception:
                continue
            if len(p_) < 11:
                continue
            (cname, cid, cas, dname, did, direct, orgs, gene, score,
             omim, pmids) = p_[:11]
            hit = name2arm.get(cname.strip().lower()) or cas2arm.get(cas.strip())
            if not hit:
                continue
            is_n = bool(NEURO_DIS.search(dname))
            is_p = bool(PSYCH_DIS.search(dname))
            if not (is_n or is_p):
                continue
            arm, label = hit
            seen.add((arm, label))
            d = direct.strip()
            cls = ("direct_" + d.replace("/", "_")) if d else "inferred_via_gene"
            rows.append({
                "arm": arm, "substance": label,
                "ctd_chemical_name": cname, "ctd_chemical_id": cid, "casrn": cas,
                "disease_name": dname, "disease_id": did,
                "axis": "psychiatric" if is_p else "neuro_disease",
                "is_nervous_system_disease": is_n,
                "is_psychiatric_disease": is_p,
                "direct_evidence": d,
                "ctd_evidence_class": cls,
                "organism_terms": orgs[:120],
                "inference_gene": gene.strip().upper(),
                "inference_score": score,
                "n_pubmed": len([x for x in pmids.split("|") if x.strip()]),
                "pubmed_ids": pmids[:200],
                "source_db": "CTD chemicals-diseases (official bulk distribution)",
                "source_url": "https://ctdbase.org/detail.go?type=chem&acc=" + cid,
                "retrieved_date": TODAY, "limitation": CTD_LIMIT,
            })
            if n_read % 20000000 == 0:
                print("  CTD %d만 행 통과, 적중 %d행" % (n_read // 10000, len(rows)))

    print("CTD 배포 파일 %d행을 흘려 읽어 신경/정신 적중 %d행" % (n_read, len(rows)))
    miss_d = sorted(drugs - {l for a, l in seen if a == "drug"})
    miss_i = sorted(ins - {l for a, l in seen if a == "insecticide"})
    for m in miss_d:
        gap("neuro_disease", "ctd_chemical_match", "no_neuro_psych_row_for_substance",
            "drug: " + m)
    for m in miss_i:
        gap("neuro_disease", "ctd_chemical_match", "no_neuro_psych_row_for_substance",
            "insecticide: " + m)
    if not rows:
        gap("neuro_disease", "ctd_stream", "no_rows", "no chemical matched")
    return rows, miss_d, miss_i


# --------------------------------------------------------------------------
# 3) Open Targets : 신경계/정신질환 치료영역의 연관 표적
# --------------------------------------------------------------------------
# 15_opentargets_endpoint.py 는 FAERS 결과어 20개를 이름 일치로 맞췄고 그 중 7개가
# 실패해 신경 축이 얇았다(15_opentargets_gaps.csv: APNOEA, ATAXIA, SOMNOLENCE 등).
# 여기서는 결과어가 아니라 **질환 영역**에서 출발한다. 영역 식별자는 Open Targets
# 자체 검색으로 확인한 것을 쓴다(MONDO_0005071 nervous system disorder,
# MONDO_0002025 psychiatric disorder).
OT_AREAS = [
    ("MONDO_0005071", "nervous system disorder", "neuro_disease"),
    ("MONDO_0002025", "psychiatric disorder", "psychiatric"),
]
# 영역만 받으면 2만 개 표적이 한 덩어리로 들어와 축이 뭉개진다. 보고서가 실제로
# 다루는 결과(진정·호흡억제·경련·의존·정신질환)에 대응하는 질환을 따로 받아
# 어느 질환에서 온 유전자인지 추적할 수 있게 한다.
OT_DISEASES = [
    ("epilepsy", "neuro_disease"),
    ("seizure", "neuro_disease"),
    ("cognitive disorder", "neuro_disease"),
    ("neurodegenerative disease", "neuro_disease"),
    ("peripheral neuropathy", "neuro_disease"),
    ("Parkinson disease", "neuro_disease"),
    ("Alzheimer disease", "neuro_disease"),
    ("sleep disorder", "neuro_disease"),
    ("substance-related disorder", "psychiatric"),
    ("substance dependence", "psychiatric"),
    ("major depressive disorder", "psychiatric"),
    ("schizophrenia", "psychiatric"),
    ("bipolar disorder", "psychiatric"),
    ("anxiety disorder", "psychiatric"),
    ("attention deficit hyperactivity disorder", "psychiatric"),
]
OT_TOP_N = 500          # 질환당 상위 N개. 절단선은 limitation 에 밝힌다.
OT_LIMIT = (
    "Open Targets association scores are composite over evidence types (genetic, "
    "literature, animal model, known drug) and are not causal. Only the top %d targets "
    "per disease by overall score were retrieved. " % OT_TOP_N) + LIMIT


def ot_grade(dts):
    """증거형 구성으로 등급을 매긴다. 문헌만으로 올라온 표적을 유전학 근거와 같이
    세면 안 되므로 A/B/C 로 나눈다."""
    ids = {d.get("id"): d.get("score") or 0 for d in dts or []}
    if ids.get("genetic_association", 0) >= 0.5 or "known_drug" in ids:
        return "A"
    if any(k in ids for k in ("affected_pathway", "animal_model", "somatic_mutation",
                              "genetic_association", "genetic_literature")):
        return "B"
    return "C"


def opentargets_block():
    targets = []          # (axis, disease_id, disease_name, symbol, ensembl, score, grade)
    resolved = list(OT_AREAS)

    for nm, axis in OT_DISEASES:
        q = ('{search(queryString:"%s",entityNames:["disease"],page:{index:0,size:10})'
             '{hits{id name}}}') % nm.replace('"', " ")
        res = gql(q, "ot:search:%s" % nm.lower())
        if "__error__" in res:
            gap(axis, "opentargets_search",
                "access_blocked" if "access_blocked" in res["__error__"] else "request_failed",
                "%s %s" % (nm, res["__error__"]))
            continue
        hits = (((res.get("data") or {}).get("search") or {}).get("hits") or [])
        exact = [h for h in hits if (h.get("name") or "").strip().lower() == nm.strip().lower()]
        if not exact:
            gap(axis, "opentargets_search", "no_exact_name_match",
                "%s -> %s" % (nm, "; ".join((h.get("name") or "") for h in hits[:5])))
            continue
        resolved.append((exact[0]["id"], exact[0]["name"], axis))

    print("Open Targets 질환 식별자 %d개 확정" % len(resolved))
    for did, dname, axis in resolved:
        q = ('{disease(efoId:"%s"){id name associatedTargets(page:{index:0,size:%d})'
             '{count rows{score datatypeScores{id score} '
             'target{id approvedSymbol biotype}}}}}') % (did, OT_TOP_N)
        res = gql(q, "ot:assoc:%s:%d" % (did, OT_TOP_N))
        if "__error__" in res:
            gap(axis, "opentargets_associated_targets",
                "access_blocked" if "access_blocked" in res["__error__"] else "request_failed",
                "%s %s" % (did, res["__error__"]))
            continue
        d = (res.get("data") or {}).get("disease")
        if not d:
            gap(axis, "opentargets_associated_targets", "disease_not_found", did)
            continue
        at = d.get("associatedTargets") or {}
        rws = at.get("rows") or []
        if not rws:
            gap(axis, "opentargets_associated_targets", "no_rows", did)
            continue
        for r in rws:
            tg = r.get("target") or {}
            sym = (tg.get("approvedSymbol") or "").strip().upper()
            if not sym:
                continue
            targets.append({
                "axis": axis, "disease_id": did, "disease_name": d.get("name", dname),
                "symbol": sym, "ensembl": tg.get("id", ""),
                "biotype": tg.get("biotype", ""),
                "score": r.get("score", ""),
                "grade": ot_grade(r.get("datatypeScores")),
                "n_targets_for_disease": at.get("count", ""),
                "datatypes": ";".join(sorted(x.get("id", "") for x in r.get("datatypeScores") or [])),
            })
        print("   %-46s %s  표적 %d개 (전체 %s)"
              % (d.get("name", dname)[:46], did, len(rws), at.get("count")))
    if not targets:
        gap("neuro_disease", "opentargets", "no_rows", "no target returned at all")
    return targets


# --------------------------------------------------------------------------
# 4) 경로 멤버십 : KEGG + Reactome
# --------------------------------------------------------------------------
# 서로 다른 DB 에서 온 유전자를 "같은 경로에서 만난다"로 잇는 접착제다.
# 혼합 독성 가설에서 특히 중요한 경로 두 종류를 이름으로 표시해 둔다.
#   (1) 신경전달 경로  - 두 노출 축이 같은 시냅스 기전을 건드리는가 (약력학적 상승)
#   (2) 약물대사 P450  - 한쪽이 다른 쪽의 제거를 막는가 (약동학적 상승)
KEGG_NEURO_RE = re.compile(
    r"gabaergic|glutamatergic|dopaminergic|serotonergic|cholinergic|"
    r"neuroactive ligand|synap\w*|neurotroph\w*|axon guidance|"
    r"nicotine addiction|morphine addiction|alcoholism|amphetamine addiction|"
    r"cocaine addiction|retrograde endocannabinoid|long-term potentiation|"
    r"long-term depression|calcium signaling|neurodegeneration|"
    r"alzheimer|parkinson|huntington|amyotrophic|prion", re.I)
KEGG_METAB_RE = re.compile(
    r"cytochrome p450|drug metabolism|xenobiotic", re.I)

PATH_LIMIT = (
    "Pathway membership is an annotation that a gene participates in a pathway; it is not "
    "evidence that a chemical perturbs that pathway, and two chemicals annotated to one "
    "pathway are not thereby shown to interact. Reactome rows are an over-representation "
    "analysis of the submitted gene list, so p-values depend on that list, not on exposure. "
    + LIMIT)


def kegg_pathways(gene_ids):
    rows = []
    names = {}
    txt, st = fetch("https://rest.kegg.jp/list/pathway/hsa", "kegg:pathway:hsa", sleep=0.4)
    if not txt:
        gap("pathway", "kegg_pathway_names", "request_failed", "HTTP %s" % st)
    for line in (txt or "").strip().splitlines():
        a = line.split("\t")
        if len(a) >= 2:
            names[a[0].replace("path:", "")] = a[1]
    nfail = 0
    for grp in chunks(sorted(gene_ids), 10):
        q = "+".join("hsa:%s" % g for g in grp)
        txt, st = fetch("https://rest.kegg.jp/link/pathway/%s" % q, "kegg:link:%s" % q)
        if txt is None:
            nfail += 1
            if nfail <= 5:
                gap("pathway", "kegg_link",
                    "access_blocked" if st in (403, 429) else "request_failed",
                    "HTTP %s for %s" % (st, grp[0]))
            continue
        for line in txt.strip().splitlines():
            a = line.split("\t")
            if len(a) < 2:
                continue
            gid = a[0].split(":")[-1]
            pid = a[1].replace("path:", "")
            pname = names.get(pid, "")
            rows.append({
                "gene_id": gid, "gene_symbol": "",
                "pathway_db": "KEGG", "pathway_id": pid, "pathway_name": pname,
                "is_neuro_pathway": bool(KEGG_NEURO_RE.search(pname)),
                "is_drug_metabolism_pathway": bool(KEGG_METAB_RE.search(pname)),
                "n_genes_found": "", "n_genes_total": "", "p_value": "", "fdr": "",
                "source_db": "KEGG REST",
                "source_url": "https://www.kegg.jp/entry/" + pid,
                "retrieved_date": TODAY, "limitation": PATH_LIMIT,
            })
    if nfail:
        print("   KEGG link 실패 묶음 %d개" % nfail)
    return rows


def reactome_pathways(symbols):
    rows = []
    for grp in chunks(sorted(symbols), 400):
        body = "\n".join(grp)
        txt, st = fetch(
            "https://reactome.org/AnalysisService/identifiers/projection"
            "?pageSize=200&page=1&species=Homo%20sapiens",
            "rx48:%d:%s" % (len(grp), grp[0]), data=body, ctype="text/plain", sleep=1.0)
        if txt is None:
            gap("pathway", "reactome",
                "access_blocked" if st in (403, 429) else "request_failed",
                "HTTP %s" % st)
            continue
        try:
            js = json.loads(txt)
        except Exception:
            gap("pathway", "reactome", "non_json_response", txt[:120])
            continue
        for p in js.get("pathways", []):
            ent = p.get("entities", {}) or {}
            nm = p.get("name", "")
            rows.append({
                "gene_id": "", "gene_symbol": "",
                "pathway_db": "Reactome", "pathway_id": p.get("stId", ""),
                "pathway_name": nm,
                "is_neuro_pathway": bool(re.search(
                    r"neuro\w*|synap\w*|neurotransmit\w*|GABA|glutamate|dopamine|"
                    r"serotonin|acetylcholine|axon|ion channel|potassium channel|"
                    r"sodium channel|calcium channel|nervous", nm, re.I)),
                "is_drug_metabolism_pathway": bool(re.search(
                    r"cytochrome p450|drug|xenobiotic|biological oxidation|phase i|phase ii",
                    nm, re.I)),
                "n_genes_found": ent.get("found", ""), "n_genes_total": ent.get("total", ""),
                "p_value": ent.get("pValue", ""), "fdr": ent.get("fdr", ""),
                "source_db": "Reactome AnalysisService",
                "source_url": "https://reactome.org/content/detail/" + str(p.get("stId", "")),
                "retrieved_date": TODAY, "limitation": PATH_LIMIT,
            })
        if not rows:
            gap("pathway", "reactome", "no_pathways_returned", "chunk starting %s" % grp[0])
    return rows


# --------------------------------------------------------------------------
def main():
    t0 = time.time()
    primary, alias = build_symbol_index()
    if not primary:
        print("경고: 기호->Entrez 사전이 비었다. gene_id 가 대부분 비게 된다.")

    ref = []            # 48_neuro_gene_reference.csv

    def addref(gid, sym, axis, db, rid, grade, detail="", ctd_class="", url="",
               name_res=""):
        ref.append({
            "gene_id": gid or "", "gene_symbol": (sym or "").upper(),
            "axis": axis, "source_db": db, "source_record_id": rid,
            "evidence_grade": grade,
            "ctd_evidence_class": ctd_class,
            "name_resolution": name_res,
            "evidence_detail": str(detail)[:200],
            "gene_id_resolved": bool(gid),
            "source_url": url, "retrieved_date": TODAY, "limitation": LIMIT,
        })

    # ---- 1) AOP-Wiki -----------------------------------------------------
    print("\n[1/4] AOP-Wiki 신경계 유해결과경로")
    aop_rows, _ = aopwiki_block()
    p_aop, n_aop = dump("48_aopwiki_neuro_events.csv", aop_rows)

    prot_names = {r["named_gene_or_protein"] for r in aop_rows
                  if r["named_gene_or_protein"]}
    pr_map = resolve_pr_proteins(prot_names) if prot_names else {}
    for r in aop_rows:
        nm = r["named_gene_or_protein"]
        if not nm:
            continue
        got = pr_map.get(nm)
        if not got:
            continue
        how, cands = got
        for sym, acc, gid, rec in cands:
            if not gid:
                gid = to_entrez(sym, primary, alias)
            # MIE 가 지목한 단백질은 기전 사슬의 시작점이므로 A, 하류 핵심사건은 B.
            # 과(family) 수준으로만 이름이 적힌 것은 어느 구성원인지 지목하지 못하므로
            # 한 단계 낮춘다 (A->B, B->C).
            g = "A" if r["is_mie"] else "B"
            if how == "family":
                g = {"A": "B", "B": "C"}[g]
            addref(gid, sym, "neurotoxicity", "AOP-Wiki XML distribution",
                   "AOP:%s/KE:%s" % (r["aop_id"], r["key_event_id"]), g,
                   "%s | %s | UniProt %s %s" % (r["key_event_title"], nm, acc, rec),
                   url="https://aopwiki.org/events/%s" % r["key_event_id"],
                   name_res=how)
    n_aop_ref = len(ref)
    print("   AOP-Wiki 기준집합 기여 %d행" % n_aop_ref)

    # ---- 2) CTD ----------------------------------------------------------
    print("\n[2/4] CTD 화학물질-질병 (신경/정신), 두 노출 축")
    ctd_rows, miss_d, miss_i = ctd_block()
    p_ctd, n_ctd = dump("48_ctd_neuro_disease.csv", ctd_rows)
    for r in ctd_rows:
        g = r["inference_gene"]
        if not g:
            continue     # 직접 증거 행에는 유전자가 없다. 행은 남기되 기준집합에는 못 들어간다.
        gid = to_entrez(g, primary, alias)
        # 추론 연관은 문헌에서 유도된 것이라 C. 직접 증거 행은 애초에 유전자가 없다.
        addref(gid, g, r["axis"], "CTD chemicals-diseases (bulk)",
               "%s|%s" % (r["ctd_chemical_id"], r["disease_id"]),
               "C" if r["ctd_evidence_class"] == "inferred_via_gene" else "B",
               "%s / %s / %s" % (r["arm"], r["substance"], r["disease_name"]),
               ctd_class=r["ctd_evidence_class"], url=r["source_url"])
    print("   CTD 기준집합 기여 %d행" % (len(ref) - n_aop_ref))

    # ---- 3) Open Targets -------------------------------------------------
    print("\n[3/4] Open Targets 신경계/정신질환 연관 표적")
    n_before = len(ref)
    ot = opentargets_block()
    for t in ot:
        gid = to_entrez(t["symbol"], primary, alias)
        addref(gid, t["symbol"], t["axis"], "Open Targets Platform (GraphQL v4)",
               "%s|%s" % (t["disease_id"], t["ensembl"]), t["grade"],
               "score=%s; %s; %s" % (t["score"], t["disease_name"], t["datatypes"]),
               url="https://platform.opentargets.org/disease/%s/associations" % t["disease_id"])
    print("   Open Targets 기준집합 기여 %d행" % (len(ref) - n_before))

    # ---- 4) 경로 ---------------------------------------------------------
    print("\n[4/4] 경로 멤버십 (KEGG, Reactome)")
    gene_ids = sorted({r["gene_id"] for r in ref if r["gene_id"]})
    symbols = sorted({r["gene_symbol"] for r in ref if r["gene_symbol"]})
    print("   기준집합 유전자: Entrez %d개, 기호 %d개" % (len(gene_ids), len(symbols)))
    # KEGG link 는 유전자당 1회가 아니라 10개 묶음이라도 요청 수가 크다.
    # 기준집합이 수천 개면 몇 시간이 걸리므로, 두 축 모두에서 지지되거나
    # 등급이 높은 유전자를 우선한다. 잘라낸 사실은 gap 으로 남긴다.
    by_gene = {}
    for r in ref:
        if not r["gene_id"]:
            continue
        d = by_gene.setdefault(r["gene_id"], {"dbs": set(), "grades": set(), "axes": set()})
        d["dbs"].add(r["source_db"])
        d["grades"].add(r["evidence_grade"])
        d["axes"].add(r["axis"])
    ranked = sorted(by_gene.items(),
                    key=lambda kv: (-len(kv[1]["dbs"]), -len(kv[1]["axes"]),
                                    min(kv[1]["grades"])))
    KEGG_CAP = 1500
    kegg_ids = [g for g, _ in ranked[:KEGG_CAP]]
    if len(ranked) > KEGG_CAP:
        gap("pathway", "kegg_link", "gene_set_capped",
            "KEGG queried for the top %d of %d genes, ranked by number of supporting "
            "databases then axes then best grade" % (KEGG_CAP, len(ranked)))
    print("   KEGG 조회 대상 %d개 (전체 %d개 중)" % (len(kegg_ids), len(ranked)))

    kg = kegg_pathways(kegg_ids)
    id2sym = {}
    for r in ref:
        if r["gene_id"] and r["gene_symbol"]:
            id2sym.setdefault(r["gene_id"], r["gene_symbol"])
    for r in kg:
        r["gene_symbol"] = id2sym.get(r["gene_id"], "")
    print("   KEGG %d행, 경로 %d개" % (len(kg), len({r["pathway_id"] for r in kg})))

    rx = reactome_pathways(symbols)
    print("   Reactome %d행" % len(rx))
    path_rows = kg + rx
    p_path, n_path = dump("48_neuro_pathways.csv", path_rows)

    # 경로 축: 신경 관련 경로나 약물대사 경로에 속한 유전자를 axis=pathway 로 등록한다.
    # (경로 자체가 기준집합의 네 번째 축이고, 교차 분석의 조인 키가 된다.)
    n_before = len(ref)
    for r in kg:
        if not (r["is_neuro_pathway"] or r["is_drug_metabolism_pathway"]):
            continue
        addref(r["gene_id"], r["gene_symbol"], "pathway", "KEGG REST",
               r["pathway_id"],
               "A" if r["is_neuro_pathway"] else "B",
               r["pathway_name"], url=r["source_url"])
    print("   경로 축 기준집합 기여 %d행" % (len(ref) - n_before))

    # ---- 저장 ------------------------------------------------------------
    refcols = ["gene_id", "gene_symbol", "axis", "source_db", "source_record_id",
               "evidence_grade", "ctd_evidence_class", "name_resolution",
               "evidence_detail", "gene_id_resolved", "source_url",
               "retrieved_date", "limitation"]
    # 같은 (유전자, 축, DB, 레코드, 등급) 조합이 여러 번 나오면 한 번만 둔다.
    seen, uniq = set(), []
    for r in ref:
        k = (r["gene_id"], r["gene_symbol"], r["axis"], r["source_db"],
             r["source_record_id"], r["evidence_grade"], r["ctd_evidence_class"])
        if k in seen:
            continue
        seen.add(k)
        uniq.append(r)
    p_ref, n_ref = dump("48_neuro_gene_reference.csv", uniq, refcols)

    unresolved = sorted({r["gene_symbol"] for r in uniq if not r["gene_id"]})
    if unresolved:
        # 남는 기호는 대개 두 종류다: (a) CTD InferenceGeneSymbol 이 사람이 아닌
        # 오소로그(Abcb1a, Cyp2d4, Ins1 등 설치류 기호)인 경우, (b) Open Targets
        # approvedSymbol 이 아직 기호가 없는 유전자라 ENSG 번호 그대로인 경우.
        # 둘 다 버리지 않고 gene_id 를 비운 채 기호만 남긴다.
        gap("pathway", "symbol_to_entrez", "no_entrez_for_symbol",
            "%d symbols have no human Entrez GeneID in the KEGG human gene list "
            "(mostly non-human CTD ortholog symbols and Open Targets ENSG "
            "placeholders); rows kept with gene_id empty: %s"
            % (len(unresolved), ", ".join(unresolved[:20])))

    p_gap, n_gap = dump("48_neuro_axis_gaps.csv", gaps,
                        ["axis", "step", "reason", "detail", "source_db",
                         "source_url", "retrieved_date", "limitation"])
    flush()

    # ---- 보고 ------------------------------------------------------------
    print("\n" + "=" * 72)
    print("저장")
    for p, n in ((p_ref, n_ref), (p_aop, n_aop), (p_ctd, n_ctd),
                 (p_path, n_path), (p_gap, n_gap)):
        print("   %-44s %6d행" % (os.path.basename(p), n))

    def tally(rows, key):
        d = {}
        for r in rows:
            d[r[key]] = d.get(r[key], 0) + 1
        return d

    print("\n기준집합 축별 (고유 유전자 수 / 행 수)")
    for ax in ("neurotoxicity", "neuro_disease", "psychiatric", "pathway"):
        sub = [r for r in uniq if r["axis"] == ax]
        genes = {r["gene_id"] or ("SYM:" + r["gene_symbol"]) for r in sub}
        print("   %-16s 유전자 %5d / 행 %6d" % (ax, len(genes), len(sub)))
    allg = {r["gene_id"] or ("SYM:" + r["gene_symbol"]) for r in uniq}
    print("   %-16s 유전자 %5d / 행 %6d" % ("ALL(dedup)", len(allg), len(uniq)))

    print("\n출처 DB 별 행 수")
    for k, v in sorted(tally(uniq, "source_db").items(), key=lambda x: -x[1]):
        print("   %-48s %6d" % (k[:48], v))
    print("\n증거 등급별 행 수")
    for k, v in sorted(tally(uniq, "evidence_grade").items()):
        print("   %-6s %6d" % (k, v))

    ctd_ref = [r for r in uniq if r["source_db"].startswith("CTD")]
    inf = {r["gene_symbol"] for r in ctd_ref if r["ctd_evidence_class"] == "inferred_via_gene"}
    dirg = {r["gene_symbol"] for r in ctd_ref if r["ctd_evidence_class"] != "inferred_via_gene"}
    print("\nCTD 추론 vs 직접 (절대 합치지 않는다)")
    print("   추론(inferred_via_gene) 유전자 %d개 / 행 %d"
          % (len(inf), sum(1 for r in ctd_ref if r["ctd_evidence_class"] == "inferred_via_gene")))
    print("   직접 증거로 유전자가 달린 것   %d개 / 행 %d" % (len(dirg), len(ctd_ref) - sum(
        1 for r in ctd_ref if r["ctd_evidence_class"] == "inferred_via_gene")))
    print("   CTD 원본 행의 증거 구분")
    for k, v in sorted(tally(ctd_rows, "ctd_evidence_class").items(), key=lambda x: -x[1]):
        print("      %-28s %6d" % (k, v))
    print("   CTD 노출 축별 행")
    for k, v in sorted(tally(ctd_rows, "arm").items(), key=lambda x: -x[1]):
        print("      %-28s %6d" % (k, v))

    print("\nEntrez GeneID 를 못 맞춘 기호 %d개" % len(unresolved))
    print("\ngap 사유별")
    for k, v in sorted(tally(gaps, "reason").items(), key=lambda x: -x[1]):
        print("   %-40s %4d" % (k, v))
    print("\nHTTP 요청 %d회, %d초" % (NREQ[0], int(time.time() - t0)))


if __name__ == "__main__":
    main()
