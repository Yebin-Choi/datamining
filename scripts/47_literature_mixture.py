# -*- coding: utf-8 -*-
"""
S4c, 혼합 노출 신경독성에 대한 **구조화된 문헌 데이터셋**.

왜 필요한가  (강의자료 필수 내용 4: "DB 밖 논문,공신력 기관 자료. 출처 필수.
출처 불명 자료,블로그는 데이터 퀄리티를 훼손하는 정보로 간주")
  14_pubmed_literature.csv(19행)와 27_europepmc_literature.csv 는 둘 다
  "오피오이드 x 벤조디아제핀" 한 축만 본다. 이 프로젝트는 그 사이에
  살충제 성분 15종(피레스로이드 + 공력제 piperonyl butoxide)을 두 번째
  노출군으로 넣었으므로, 두 노출군을 **잇는** 문헌이 따로 필요하다.
  참고문헌 목록이 아니라, 축별로 분리해서 셀 수 있는 표로 만든다.

질의 묶음 네 개를 왜 물었는가
  1. pyrethroid_pbo_synergy
     이 프로젝트 전체에서 기전적으로 가장 강한 사례다. PBO 는 그 자체로
     살충 활성이 없고, 짝 물질의 산화 대사(CYP)를 막아서 작용하도록
     **설계된** 공력제다. 즉 "혼합 독성"이 우연이 아니라 제품 배합의 목적인
     경우이며, 측정된 synergy ratio 가 문헌에 숫자로 존재한다.
  2. cyp_mediated_interaction
     두 노출군을 잇는 대사 경로. 비(非)의약품 화학물질이 CYP3A4/2B6/2D6/2C19
     를 막으면 같은 효소로 대사되는 CNS 억제제의 체내 농도가 올라갈 수 있다
     (반대 방향도 성립). 이 축이 비어 있으면 교차 혼합 독성 주장은 기전이 없다.
  3. shared_neuro_target
     표적 수준의 수렴. 피레스로이드는 전압개폐 나트륨통로(SCN), 벤조디아제핀은
     GABA-A 수용체 소단위(GABR)에 붙는다. 서로 다른 표적이므로 "같은 수용체
     경쟁"은 성립하지 않는다 - 대신 두 계통 사이에 보고된 상호작용이 있는지를
     물어야 한다. 없다는 답도 결과다.
  4. cumulative_risk_assessment
     공신력 기관이 신경계 영향에 대해 **이미 만들어 둔** 누적/혼합 위해평가
     틀(EFSA 신경계 cumulative assessment group, US EPA 피레스로이드/
     유기인계 누적위해평가, WHO/IPCS 혼합물 평가 framework). 우리 분석이
     기존 규제 틀의 어디에 들어가는지를 보고서가 말할 수 있어야 한다.

방법
  Europe PMC REST 를 1차로 쓴다(키 불필요, 인용수와 공개전문 여부를 함께 줌).
  NCBI E-utilities(PubMed)를 2차로 돌려, **두 곳 모두가 돌려준 PMID** 를
  found_in_both_sources = True 로 표시한다. 교차 확인된 행이 더 단단하다.

규칙
  API 가 돌려준 것만 적는다. 기억에서 인용을 쓰지 않고 DOI/PMID/제목을
  만들어내지 않는다. 있을 법한 기관 문서라도 API 가 주지 않았으면 그것은
  data 행이 아니라 gap 행이다.

출력 data/47_literature_mixture.csv     (축 x 질의 x 문헌)
     data/47_literature_counts.csv      (질의별 검색 건수 = 선별 폭)
     data/47_authority_documents.csv    (기관 발행 문서만)
     data/47_literature_gaps.csv        (0건이거나 실패한 질의)
캐시 data/_cache_layer47.json
"""
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
CACHE = os.path.join(DATA, "_cache_layer47.json")
RETRIEVED = time.strftime("%Y-%m-%d")

EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
TOOL = "dswu-datamining-final"
UA = "datamining-coursework/1.0 (python-urllib)"
PAUSE_NCBI = 0.40          # NCBI 무키 한도 초당 3건 아래로
PAUSE_EPMC = 0.50
PER_QUERY = 25

LIMIT = ("Hit count is a measure of literature volume, not of effect size and not "
         "of agreement between studies; the search terms chosen shape it. "
         "Bibliographic metadata only: abstracts and full text were not retrieved, "
         "so a row records that an indexed article exists and what it is indexed as, "
         "not what it concluded.")

cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
NREQ = [0]

# 기관 문서를 가려내는 토큰. 학술지명/저자문자열에 이 말이 들어간 레코드만
# authority 행으로 승격한다. (우리가 기관 이름을 붙이는 것이 아니라,
#  API 가 돌려준 메타데이터에 그 이름이 있어야 한다.)
AUTHORITY_TOKENS = [
    ("EFSA", ["efsa"]),
    ("US EPA", ["environmental protection agency", "u.s. epa", "us epa", " epa "]),
    ("WHO / IPCS", ["world health organization", "who/ipcs", "ipcs",
                    "international programme on chemical safety"]),
]

# ---------------------------------------------------------------- 질의 정의
# (axis, label, Europe PMC query, PubMed term)
QUERIES = [
    # 1. 설계된 공력작용: PBO 는 살충 활성이 없고 짝 물질의 CYP 대사를 막는다.
    ("pyrethroid_pbo_synergy", "pbo_synergist_mechanism",
     '("piperonyl butoxide") AND ("synergist" OR "synergism" OR "synergistic") '
     'AND ("pyrethroid" OR "pyrethroids" OR "permethrin" OR "cypermethrin" '
     'OR "deltamethrin" OR "bifenthrin")',
     '("piperonyl butoxide"[tiab]) AND (synergist[tiab] OR synergism[tiab] '
     'OR synergistic[tiab]) AND (pyrethroid[tiab] OR pyrethroids[tiab])'),
    ("pyrethroid_pbo_synergy", "pbo_synergy_ratio_measured",
     '("piperonyl butoxide") AND ("synergism ratio" OR "synergy ratio" '
     'OR "synergistic ratio" OR "co-toxicity factor" OR "combination index")',
     '("piperonyl butoxide"[tiab]) AND ("synergism ratio"[tiab] '
     'OR "synergy ratio"[tiab] OR "combination index"[tiab])'),
    ("pyrethroid_pbo_synergy", "pbo_oxidative_metabolism_block",
     '("piperonyl butoxide") AND ("cytochrome P450" OR "CYP" OR '
     '"monooxygenase" OR "oxidative metabolism") AND ("inhibition" OR "inhibitor")',
     '("piperonyl butoxide"[tiab]) AND ("Cytochrome P-450 Enzyme System"[Mesh] '
     'OR "Cytochrome P-450 Enzyme Inhibitors"[Mesh])'),
    ("pyrethroid_pbo_synergy", "pbo_mammalian_neurotoxicity",
     '("piperonyl butoxide") AND ("neurotoxicity" OR "neurodevelopmental" '
     'OR "neurobehavioral" OR "nervous system")',
     '("piperonyl butoxide"[tiab]) AND (neurotoxicity[tiab] '
     'OR neurodevelopmental[tiab] OR neurobehavioral[tiab])'),

    # 2. 두 노출군을 잇는 대사 경로. 비의약품이 CNS 억제제의 내부 용량을 올리는 길.
    ("cyp_mediated_interaction", "pesticide_cyp_inhibition",
     '("pyrethroid" OR "pyrethroids" OR "pesticide" OR "insecticide") AND '
     '("CYP3A4" OR "CYP2B6" OR "CYP2D6" OR "CYP2C19") AND '
     '("inhibition" OR "inhibitor" OR "induction")',
     '(pyrethroid[tiab] OR insecticide[tiab] OR pesticide[tiab]) AND '
     '(CYP3A4[tiab] OR CYP2B6[tiab] OR CYP2D6[tiab] OR CYP2C19[tiab])'),
    ("cyp_mediated_interaction", "pesticide_drug_metabolic_interaction",
     '("pesticide" OR "insecticide" OR "environmental chemical") AND '
     '("drug interaction" OR "drug-drug interaction" OR "pharmacokinetic '
     'interaction") AND ("cytochrome P450" OR "CYP")',
     '(pesticide[tiab] OR insecticide[tiab]) AND "Drug Interactions"[Mesh] AND '
     '("Cytochrome P-450 Enzyme System"[Mesh])'),
    ("cyp_mediated_interaction", "cns_depressant_cyp_substrate",
     '("benzodiazepine" OR "benzodiazepines" OR "opioid" OR "zolpidem" '
     'OR "midazolam" OR "alprazolam") AND ("CYP3A4" OR "CYP2B6" OR "CYP2D6" '
     'OR "CYP2C19") AND ("substrate" OR "metabolism" OR "clearance")',
     '("Benzodiazepines"[Mesh] OR "Analgesics, Opioid"[Mesh]) AND '
     '(CYP3A4[tiab] OR CYP2B6[tiab] OR CYP2D6[tiab] OR CYP2C19[tiab]) AND '
     '("Drug Interactions"[Mesh])'),
    ("cyp_mediated_interaction", "cyp_inhibition_raises_internal_dose",
     '("CYP3A4 inhibition" OR "CYP inhibition") AND ("plasma concentration" '
     'OR "AUC" OR "exposure") AND ("sedation" OR "respiratory depression" '
     'OR "central nervous system depression")',
     '("Cytochrome P-450 CYP3A4 Inhibitors"[Mesh]) AND '
     '("Area Under Curve"[Mesh] OR "plasma concentration"[tiab]) AND '
     '(sedation[tiab] OR "respiratory depression"[tiab])'),

    # 3. 표적 수준의 수렴. 같은 수용체가 아니므로 "계통 간 상호작용"을 물어야 한다.
    ("shared_neuro_target", "pyrethroid_sodium_channel",
     '("pyrethroid" OR "pyrethroids" OR "permethrin" OR "deltamethrin") AND '
     '("voltage-gated sodium channel" OR "sodium channel" OR "SCN1A" OR '
     '"SCN2A" OR "SCN8A" OR "Nav1")',
     '(pyrethroid[tiab] OR pyrethroids[tiab]) AND '
     '("Voltage-Gated Sodium Channels"[Mesh] OR "sodium channel"[tiab])'),
    ("shared_neuro_target", "benzodiazepine_gabaa_subunit",
     '("benzodiazepine" OR "benzodiazepines") AND ("GABA-A receptor" OR '
     '"GABAA receptor" OR "GABRA1" OR "GABRA2" OR "GABRB2" OR "GABRG2") AND '
     '("subunit" OR "binding" OR "modulation")',
     '("Benzodiazepines"[Mesh]) AND ("Receptors, GABA-A"[Mesh]) AND '
     '(subunit[tiab] OR binding[tiab])'),
    ("shared_neuro_target", "sodium_channel_gabaergic_crosstalk",
     '("sodium channel" OR "voltage-gated sodium channel") AND '
     '("GABA-A receptor" OR "GABAergic" OR "GABAA") AND ("interaction" OR '
     '"crosstalk" OR "cross-talk" OR "excitability")',
     '("Voltage-Gated Sodium Channels"[Mesh]) AND ("Receptors, GABA-A"[Mesh] '
     'OR "gamma-Aminobutyric Acid"[Mesh]) AND (interaction[tiab] '
     'OR excitability[tiab])'),
    ("shared_neuro_target", "pyrethroid_gabaergic_effect",
     '("pyrethroid" OR "pyrethroids" OR "deltamethrin" OR "cypermethrin") AND '
     '("GABA" OR "GABAergic" OR "GABA-A receptor" OR "chloride channel")',
     '(pyrethroid[tiab] OR deltamethrin[tiab] OR cypermethrin[tiab]) AND '
     '("gamma-Aminobutyric Acid"[Mesh] OR GABAergic[tiab])'),
    ("shared_neuro_target", "pesticide_cns_depressant_coexposure",
     '("pesticide" OR "insecticide" OR "pyrethroid") AND ("benzodiazepine" '
     'OR "opioid" OR "sedative") AND ("co-exposure" OR "coexposure" OR '
     '"combined exposure" OR "mixture" OR "interaction")',
     '(pesticide[tiab] OR insecticide[tiab] OR pyrethroid[tiab]) AND '
     '(benzodiazepine[tiab] OR opioid[tiab] OR sedative[tiab]) AND '
     '("combined exposure"[tiab] OR coexposure[tiab] OR mixture[tiab])'),

    # 4. 기관이 이미 만들어 둔 누적/혼합 위해평가 틀.
    ("cumulative_risk_assessment", "efsa_cag_nervous_system",
     '("EFSA" OR "European Food Safety Authority") AND ("cumulative assessment '
     'group" OR "cumulative risk assessment" OR "cumulative dietary risk") AND '
     '("nervous system" OR "neurotoxicity")',
     '(EFSA[tiab] OR "European Food Safety Authority"[tiab]) AND '
     '("cumulative risk assessment"[tiab] OR "cumulative assessment group"[tiab])'),
    ("cumulative_risk_assessment", "epa_cumulative_pyrethroid",
     '("Environmental Protection Agency" OR "US EPA") AND ("cumulative risk '
     'assessment" OR "common mechanism of toxicity") AND ("pyrethroid" OR '
     '"pyrethroids" OR "organophosphate" OR "organophosphorus")',
     '("Environmental Protection Agency"[tiab] OR "US EPA"[tiab]) AND '
     '("cumulative risk assessment"[tiab] OR "common mechanism"[tiab]) AND '
     '(pyrethroid[tiab] OR organophosphate[tiab])'),
    ("cumulative_risk_assessment", "who_ipcs_mixture_framework",
     '("WHO" OR "World Health Organization" OR "IPCS" OR "International '
     'Programme on Chemical Safety") AND ("chemical mixtures" OR "combined '
     'exposure to multiple chemicals") AND ("risk assessment" OR "framework")',
     '("World Health Organization"[tiab] OR IPCS[tiab]) AND '
     '("chemical mixtures"[tiab] OR "combined exposure"[tiab]) AND '
     '("risk assessment"[tiab] OR framework[tiab])'),
    ("cumulative_risk_assessment", "mixture_risk_nervous_system_general",
     '("mixture risk assessment" OR "cumulative risk assessment" OR '
     '"combined exposure to multiple chemicals") AND ("nervous system" OR '
     '"neurotoxicity" OR "developmental neurotoxicity")',
     '("cumulative risk assessment"[tiab] OR "mixture risk assessment"[tiab]) '
     'AND (neurotoxicity[tiab] OR "nervous system"[tiab])'),
    ("cumulative_risk_assessment", "mixture_methodology_dose_addition",
     '("dose addition" OR "concentration addition" OR "independent action" '
     'OR "relative potency factor") AND ("mixture" OR "mixtures") AND '
     '("neurotoxicity" OR "nervous system" OR "cholinesterase")',
     '("dose addition"[tiab] OR "concentration addition"[tiab] OR '
     '"relative potency factor"[tiab]) AND (mixture[tiab] OR mixtures[tiab]) '
     'AND (neurotoxic*[tiab] OR "nervous system"[tiab])'),
]

AXIS_WHY = {
    "pyrethroid_pbo_synergy":
        "PBO has no insecticidal activity of its own and is formulated to block "
        "oxidative (CYP) metabolism of its partner compound, so here mixture "
        "toxicity is the design intent, not an accident.",
    "cyp_mediated_interaction":
        "The metabolic route by which a non-drug chemical could raise a CNS "
        "depressant's internal dose, or the reverse.",
    "shared_neuro_target":
        "Target-level convergence: pyrethroids act at voltage-gated sodium "
        "channels (SCN), benzodiazepines at GABA-A subunits (GABR); the question "
        "is whether any interaction between these systems is reported.",
    "cumulative_risk_assessment":
        "Formal cumulative/mixture risk assessment of nervous-system effects "
        "already published by named authorities (EFSA, US EPA, WHO/IPCS).",
}


# ------------------------------------------------------------------ 네트워크
def flush():
    json.dump(cache, open(CACHE, "w", encoding="utf-8"))


def get(url, key, tries=3, sleep=0.3):
    """캐시 우선. 키가 있으면 네트워크를 치지 않는다 → 재실행이 멱등."""
    if key in cache:
        return cache[key], "cache"
    for i in range(tries):
        NREQ[0] += 1
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                txt = r.read().decode("utf-8", "replace")
            cache[key] = txt
            flush()
            time.sleep(sleep)
            return txt, "network"
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and i < tries - 1:
                time.sleep(5 * (i + 1))      # 한도를 우회하지 않고 기다린다
                continue
            return None, "http_%d" % e.code
        except Exception as e:
            if i < tries - 1:
                time.sleep(3 * (i + 1))
                continue
            return None, str(e)[:200]
    return None, "unreachable"


def epmc_search(query):
    url = "%s?%s" % (EPMC, urllib.parse.urlencode(
        {"query": query, "format": "json", "pageSize": str(PER_QUERY),
         "resultType": "core", "sort": "CITED desc"}))
    txt, how = get(url, "epmc::" + query, sleep=PAUSE_EPMC)
    if txt is None:
        return None, 0, [], how
    try:
        js = json.loads(txt)
    except Exception as e:
        return None, 0, [], "parse_error: %s" % e
    return (url, int(js.get("hitCount", 0) or 0),
            ((js.get("resultList") or {}).get("result") or []), how)


def pubmed_search(term):
    q = urllib.parse.urlencode({"db": "pubmed", "term": term,
                                "retmax": str(PER_QUERY), "retmode": "json",
                                "sort": "relevance", "tool": TOOL})
    url = "%s/esearch.fcgi?%s" % (EUTILS, q)
    txt, how = get(url, "pm_search::" + term, sleep=PAUSE_NCBI)
    if txt is None:
        return None, 0, [], how
    try:
        res = json.loads(txt).get("esearchresult", {})
    except Exception as e:
        return None, 0, [], "parse_error: %s" % e
    return url, int(res.get("count", 0) or 0), res.get("idlist", []) or [], how


def pubmed_summary(pmids):
    if not pmids:
        return {}
    ids = ",".join(pmids)
    q = urllib.parse.urlencode({"db": "pubmed", "id": ids, "retmode": "json",
                                "tool": TOOL})
    txt, how = get("%s/esummary.fcgi?%s" % (EUTILS, q), "pm_sum::" + ids,
                   sleep=PAUSE_NCBI)
    if txt is None:
        return {}
    try:
        return json.loads(txt).get("result", {}) or {}
    except Exception:
        return {}


# -------------------------------------------------------------------- 레코드
def epmc_url(r):
    pid, pmcid = r.get("pmid") or "", r.get("pmcid") or ""
    if pid:
        return "https://europepmc.org/article/MED/" + pid
    if pmcid:
        return "https://europepmc.org/article/PMC/" + pmcid
    return "https://europepmc.org/article/%s/%s" % (r.get("source") or "PPR",
                                                    r.get("id") or "")


def row_from_epmc(axis, label, query, hits, r):
    return {
        "evidence_axis": axis,
        "query_label": label,
        "query_string": query,
        "pmid": r.get("pmid") or "",
        "pmcid": r.get("pmcid") or "",
        "doi": r.get("doi") or "",
        "title": (r.get("title") or "").rstrip(".")[:300],
        "journal": ((r.get("journalInfo") or {}).get("journal") or {})
                   .get("title", ""),
        "pub_year": r.get("pubYear", ""),
        "pub_type": "; ".join((r.get("pubTypeList") or {}).get("pubType", []))[:120],
        "cited_by_count": r.get("citedByCount", ""),
        "is_open_access": r.get("isOpenAccess", ""),
        "author_string": (r.get("authorString") or "")[:200],
        "hit_count_for_query": hits,
        "found_in_both_sources": "",             # 아래에서 채운다
        "retrieval_source": "Europe PMC",
        "source_db": "Europe PMC REST (search, resultType=core, sort=CITED desc)",
        "source_url": epmc_url(r),
        "retrieved_date": RETRIEVED,
        "limitation": LIMIT,
    }


def row_from_pubmed(axis, label, query, hits, pmid, s):
    doi = ""
    for aid in s.get("articleids", []) or []:
        if aid.get("idtype") == "doi":
            doi = aid.get("value", "")
    au = s.get("authors") or []
    return {
        "evidence_axis": axis,
        "query_label": label,
        "query_string": query,
        "pmid": pmid,
        "pmcid": "",
        "doi": doi,
        "title": (s.get("title") or "").rstrip(".")[:300],
        "journal": s.get("source", ""),
        "pub_year": (s.get("pubdate") or "")[:4],
        "pub_type": "; ".join(s.get("pubtype") or [])[:120],
        "cited_by_count": "",
        "is_open_access": "",
        "author_string": "; ".join(a.get("name", "") for a in au)[:200],
        "hit_count_for_query": hits,
        "found_in_both_sources": "",
        "retrieval_source": "PubMed",
        "source_db": "PubMed (NCBI E-utilities esearch+esummary)",
        "source_url": "https://pubmed.ncbi.nlm.nih.gov/%s/" % pmid,
        "retrieved_date": RETRIEVED,
        "limitation": LIMIT,
    }


def authority_body(row):
    """학술지명/저자문자열에 기관명이 실제로 들어있는 레코드만 승격한다."""
    hay = (" %s | %s " % (row.get("journal", ""), row.get("author_string", ""))).lower()
    for body, toks in AUTHORITY_TOKENS:
        for t in toks:
            if t in hay:
                return body
    return ""


# ----------------------------------------------------------------------- 본체
def main():
    rows, counts, gaps = [], [], []

    for axis, label, epmc_q, pm_q in QUERIES:
        print("[%s] %s" % (axis, label))
        e_url, e_hits, e_res, e_how = epmc_search(epmc_q)
        if e_url is None:
            gaps.append({"evidence_axis": axis, "query_label": label,
                         "query_string": epmc_q, "source_db": "Europe PMC REST",
                         "reason": "request_failed: %s" % e_how,
                         "retrieved_date": RETRIEVED, "limitation": LIMIT})
            e_hits, e_res = 0, []
            print("   Europe PMC 실패: %s" % e_how)
        elif not e_res:
            gaps.append({"evidence_axis": axis, "query_label": label,
                         "query_string": epmc_q, "source_db": "Europe PMC REST",
                         "reason": "no_results (hitCount=%d)" % e_hits,
                         "retrieved_date": RETRIEVED, "limitation": LIMIT})

        p_url, p_hits, p_ids, p_how = pubmed_search(pm_q)
        p_summ = {}
        if p_url is None:
            gaps.append({"evidence_axis": axis, "query_label": label,
                         "query_string": pm_q, "source_db": "PubMed (E-utilities)",
                         "reason": "request_failed: %s" % p_how,
                         "retrieved_date": RETRIEVED, "limitation": LIMIT})
            p_hits, p_ids = 0, []
        elif not p_ids:
            gaps.append({"evidence_axis": axis, "query_label": label,
                         "query_string": pm_q, "source_db": "PubMed (E-utilities)",
                         "reason": "no_results (count=%d)" % p_hits,
                         "retrieved_date": RETRIEVED, "limitation": LIMIT})
        else:
            p_summ = pubmed_summary(p_ids)

        # 이 질의 안에서의 교차 확인. 같은 PMID 를 두 API 가 모두 돌려주었는가.
        epmc_pmids = {r.get("pmid") for r in e_res if r.get("pmid")}
        pm_pmids = set(p_ids)
        both = epmc_pmids & pm_pmids

        q_rows = []
        for r in e_res:
            q_rows.append(row_from_epmc(axis, label, epmc_q, e_hits, r))
        # PubMed 에만 있는 PMID 만 추가한다(중복 행을 만들지 않는다).
        for pmid in p_ids:
            if pmid in epmc_pmids:
                continue
            s = p_summ.get(pmid) or {}
            if not s:
                continue
            q_rows.append(row_from_pubmed(axis, label, pm_q, p_hits, pmid, s))
        for row in q_rows:
            row["found_in_both_sources"] = str(bool(row["pmid"] and
                                                    row["pmid"] in both))
        rows.extend(q_rows)

        counts.append({
            "evidence_axis": axis,
            "why_this_axis_was_asked": AXIS_WHY[axis],
            "query_label": label,
            "query_string_europepmc": epmc_q,
            "query_string_pubmed": pm_q,
            "europepmc_hit_count": e_hits,
            "pubmed_hit_count": p_hits,
            "n_retrieved_europepmc": len(e_res),
            "n_retrieved_pubmed": len(p_ids),
            "n_pmids_in_both_sources": len(both),
            "source_db": "Europe PMC REST + PubMed (NCBI E-utilities)",
            "source_url": "https://europepmc.org/search?query="
                          + urllib.parse.quote(epmc_q),
            "retrieved_date": RETRIEVED,
            "limitation": LIMIT,
        })
        print("   EPMC %d건중 %d 받음 / PubMed %d건중 %d 받음 / 양쪽 %d"
              % (e_hits, len(e_res), p_hits, len(p_ids), len(both)))

    # ------------------------------------------------- 기관 문서만 따로 뽑는다
    auth, seen_auth = [], set()
    for row in rows:
        body = authority_body(row)
        if not body:
            continue
        key = (row["pmid"], row["doi"], row["title"][:80])
        if key in seen_auth:
            continue
        seen_auth.add(key)
        url = row["source_url"]
        if not row["pmid"] and not row["pmcid"] and row["doi"]:
            url = "https://doi.org/" + row["doi"]
        auth.append({
            "issuing_body": body,
            "document_title": row["title"],
            "year": row["pub_year"],
            "journal_or_series": row["journal"],
            "author_string": row["author_string"],
            "pmid": row["pmid"], "doi": row["doi"],
            "resolvable_url": url,
            "evidence_axis": row["evidence_axis"],
            "query_label": row["query_label"],
            "found_in_both_sources": row["found_in_both_sources"],
            "source_db": row["source_db"],
            "source_url": row["source_url"],
            "retrieved_date": RETRIEVED,
            "limitation": ("Promoted to an authority row only because the issuing "
                           "body's name appears in the journal title or author "
                           "string returned by the API. " + LIMIT),
        })
    for body, _ in AUTHORITY_TOKENS:
        if not any(a["issuing_body"] == body for a in auth):
            gaps.append({
                "evidence_axis": "cumulative_risk_assessment",
                "query_label": "authority_document_%s" % body.replace(" ", "_"),
                "query_string": "(filter on journal/author containing %s)" % body,
                "source_db": "Europe PMC REST + PubMed (NCBI E-utilities)",
                "reason": "no_authority_document_returned_by_api "
                          "(not written from memory)",
                "retrieved_date": RETRIEVED, "limitation": LIMIT})

    flush()

    # ------------------------------------------------------------------ 저장
    def dump(name, data, cols=None):
        p = os.path.join(DATA, name)
        hdr = cols or (list(data[0].keys()) if data else ["note"])
        with open(p, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=hdr, restval="")
            w.writeheader()
            w.writerows(data)
        print("%-34s %4d행" % (name, len(data)))
        return p

    print("")
    dump("47_literature_mixture.csv", rows)
    dump("47_literature_counts.csv", counts)
    dump("47_authority_documents.csv", auth,
         ["issuing_body", "document_title", "year", "journal_or_series",
          "author_string", "pmid", "doi", "resolvable_url", "evidence_axis",
          "query_label", "found_in_both_sources", "source_db", "source_url",
          "retrieved_date", "limitation"])
    dump("47_literature_gaps.csv", gaps,
         ["evidence_axis", "query_label", "query_string", "source_db",
          "reason", "retrieved_date", "limitation"])

    # ------------------------------------------------------------------ 요약
    print("\n축별 문헌 수 (서로 다른 PMID/DOI 기준)")
    for axis in AXIS_WHY:
        sub = [r for r in rows if r["evidence_axis"] == axis]
        uniq = {(r["pmid"], r["doi"], r["title"][:80]) for r in sub}
        both = {r["pmid"] for r in sub if r["found_in_both_sources"] == "True"}
        print("  %-28s 행 %4d  고유 %4d  양쪽확인 %3d"
              % (axis, len(sub), len(uniq), len(both)))
    allboth = {r["pmid"] for r in rows if r["found_in_both_sources"] == "True"}
    print("두 출처가 모두 돌려준 PMID 총 %d개" % len(allboth))
    print("기관 문서 %d건: %s" % (len(auth), sorted({a["issuing_body"] for a in auth})))
    print("gap 행 %d개 / HTTP 요청 %d건" % (len(gaps), NREQ[0]))


if __name__ == "__main__":
    main()
