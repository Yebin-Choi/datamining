# -*- coding: utf-8 -*-
"""S6. PBO·피레트로이드가 **의약품의 체내 동태**를 바꾼 포유류 측정.

왜 이 레이어가 따로 필요한가
----------------------------
53 레이어는 상호작용을 24 개 질의로 찾는데, 그 질의가 전부 **상호작용 지표
용어**("synergism ratio", "combination index", "isobologram", "interaction
index", "model deviation ratio")나 CYP isoform 이름을 요구한다. 그래서 이런
논문이 **설계상** 걸리지 않는다:

    PBO 전처리로 펜벤다졸의 상대생체이용률이 3 배 이상 올랐다 (양·염소).
    PBO 전처리로 부메타니드 반감기가 47 -> 70 분, 뇌 농도가 현저히 올랐다 (쥐).

약물동태 논문은 AUC·반감기·생체이용률을 평범한 산문으로 적고 isoform 이름을
쓰지 않는다. 지표 용어를 요구하는 질의로는 영원히 안 걸린다. 53 의 부재는
"그런 연구가 없다" 가 아니라 "그 어휘로는 안 찾았다" 였다.

이 구별이 중요한 이유
---------------------
이 프로젝트에는 **두 종류의 공백**이 있고 섞으면 안 된다.

  (가) 격자 약물 32종 × 살충제 15종을 포유류에서 네 팔로 잰 측정
       -> 53 이 1006·261·279 건을 훑고 0 건을 남겼다. **진짜 없다.**
          Discussion 에 적을 근본적 공백이다.

  (나) PBO 가 **어떤** 의약품이든 포유류에서 동태를 바꾸는가
       -> 물어본 적이 없다. 이 레이어가 그것을 묻는다.

(나)가 있으면 "PBO 의 CYP 억제는 곤충 얘기" 라는 반론이 막힌다. (가)를
메우지는 못한다 - 격자 약물이 아니기 때문이다. **그 한계를 행마다 적는다.**

#197 의 교훈을 설계에 넣는다
---------------------------
53 의 키스톤 인용(PMID 2826762)이 틀린 이유는 추출기가 방향 단어를 찾을 때
그 단어가 **가설**에 있는지 **결과**에 있는지 구별하지 않았기 때문이다.
초록의 "were used to test for dose-addition" 을 결과로 읽었다.

그래서 이 레이어는 방향을 뽑을 때마다 다음을 **행에 같이 적는다**:
  - `direction_source_sentence` : 그 방향을 읽은 문장 그대로
  - `sentence_role`             : result | design_or_background | ambiguous
  - `regex_role_is_result`      : sentence_role == "result" 일 때만 True.
    **이것은 정규식 판정일 뿐 인용 허가가 아니다.** 처음에는 이 열을
    `usable_for_direction` 이라 불렀는데, 그 이름은 이 열에 없는 권위를
    주장했고 실제로 가장 좋은 증거(24251546 의 뇌 농도 행)를 False 로
    표시했다. 인용 허가는 68b 의 `audit_verdict` 에만 있다 (#208).

design_or_background 행은 지우지 않는다. 남기되 쓸 수 없다고 표시한다.
"""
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
CACHE = os.path.join(DATA, "_cache_layer68.json")

EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest"
UA = "datamining-coursework/1.0 (python-urllib)"
PAUSE = 2.0
PER_QUERY = 40
TODAY = "2026-12-19"

cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
NREQ = [0]
BLOCKED = []


# =========================================================== 네트워크
def flush():
    json.dump(cache, open(CACHE, "w", encoding="utf-8"))


def get(url, key, tries=3):
    if key in cache:
        v = cache[key]
        return (None, v["err"]) if isinstance(v, dict) else (v, "cache")
    for i in range(tries):
        NREQ[0] += 1
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                txt = r.read().decode("utf-8", "replace")
            cache[key] = txt
            flush()
            time.sleep(PAUSE)
            return txt, "network"
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and i < tries - 1:
                time.sleep(5 * (i + 1))      # 한도를 기다린다. 우회하지 않는다
                continue
            if e.code in (403, 429):
                BLOCKED.append((url, "http_%d" % e.code))
            cache[key] = {"err": "http_%d" % e.code}
            flush()
            return None, "http_%d" % e.code
        except Exception as e:
            if i < tries - 1:
                time.sleep(3 * (i + 1))
                continue
            return None, str(e)[:200]
    return None, "unreachable"


def epmc_search(query):
    url = "%s/search?%s" % (EPMC, urllib.parse.urlencode(
        # sort=CITED desc 를 긴 OR 질의에 걸면 Europe PMC 응답이 분 단위로
        # 느려졌다. 기본(관련도) 정렬을 쓴다.
        {"query": query, "format": "json", "pageSize": str(PER_QUERY),
         "resultType": "core"}))
    txt, how = get(url, "q::" + query)
    if txt is None:
        return url, 0, [], how
    try:
        js = json.loads(txt)
    except Exception as e:
        return url, 0, [], "parse_error: %s" % e
    return (url, int(js.get("hitCount", 0) or 0),
            ((js.get("resultList") or {}).get("result") or []), how)


# =========================================================== 질의
# 어느 질의에도 상호작용 지표 용어를 넣지 않는다. 그게 53 이 놓친 이유다.
PK = '("half-life" OR AUC OR bioavailability OR Cmax OR clearance OR ' \
     '"plasma concentration" OR "brain concentration")'
COADMIN = '(pretreatment OR pretreated OR coadministration OR ' \
          '"co-administration" OR "in combination with")'
MAMMAL = '(rat OR rats OR mice OR mouse OR sheep OR goat OR dog OR human OR ' \
         'rabbit OR bovine)'

QUERIES = [
    ("pbo_pk_coadmin",
     '"piperonyl butoxide" AND %s AND %s' % (PK, COADMIN),
     "PBO 가 어떤 약물의 동태를 바꿨는지. 53 이 설계상 못 찾던 축이다."),
    ("pbo_pk_mammal",
     '"piperonyl butoxide" AND %s AND %s' % (PK, MAMMAL),
     "포유류 한정. 곤충 상승비가 아니라 포유류 동태."),
    ("pbo_cyp_inhibition_invivo",
     '"piperonyl butoxide" AND ("cytochrome P450" OR "P-450" OR '
     '"mixed function oxidase" OR "monooxygenase") AND %s' % MAMMAL,
     "PBO 의 CYP 억제가 포유류 생체 내에서 측정된 기록."),
    ("pbo_anthelmintic_boost",
     '"piperonyl butoxide" AND (fenbendazole OR albendazole OR oxfendazole OR '
     'ivermectin OR anthelmintic OR benzimidazole)',
     "PBO 를 대사 차단제로 써서 구충제 노출을 올린 수의약 문헌. "
     "교차 도메인의 가장 가까운 유사 사례다."),
    ("pbo_cns_drug",
     '"piperonyl butoxide" AND (bumetanide OR barbiturate OR hexobarbital OR '
     'pentobarbital OR phenobarbital OR diazepam OR midazolam OR morphine OR '
     '"brain penetration" OR "blood-brain barrier")',
     "중추 작용 약물 쪽. 이 프로젝트의 격자에 가장 가깝다."),
    ("pyrethroid_drug_pk",
     '(deltamethrin OR permethrin OR cypermethrin OR "lambda-cyhalothrin" OR '
     'bifenthrin OR pyrethroid) AND %s AND %s AND %s' % (PK, COADMIN, MAMMAL),
     "피레트로이드 쪽도 같은 어휘로 묻는다. PBO 만 묻고 끝내면 "
     "살충제 팔의 나머지 14 종에 대해 아무 말도 못 한다."),
]

# 우리 격자 약물. 상대가 격자 안인지 밖인지가 이 레이어의 핵심 구분이다.
GRID_DRUGS = None


def load_grid():
    global GRID_DRUGS
    p = os.path.join(DATA, "01d_identity_all32.csv")
    GRID_DRUGS = set()
    if os.path.exists(p):
        for n in pd.read_csv(p, encoding="utf-8-sig").requested_name:
            GRID_DRUGS.add(str(n).strip().lower())


# =========================================================== 문장 판정
PK_TERM = re.compile(
    r'\b(AUC|area under the (plasma )?(concentration[- ]time )?curve|'
    r'half[- ]?life|bioavailability|C ?max|clearance|'
    r'plasma concentration|brain concentration|brain level|plasma level|'
    r'elimination|MRT|mean residence time)\b', re.I)
CHANGE = re.compile(
    r'\b(increase\w*|decrease\w*|reduc\w+|elevat\w+|prolong\w+|'
    r'shorten\w+|enhanc\w+|potentiat\w+|higher|lower|greater|'
    r'\d+(\.\d+)?[- ]?fold|%)\b', re.I)
DESIGN = re.compile(
    r'\b(was|were) (used|designed|performed|conducted|undertaken) to\b|'
    r'\bto (test|assess|determine|evaluate|investigate|examine) (whether|if|the)\b|'
    r'\bthe (aim|purpose|objective)s? (of|was|were|is)\b|'
    r'\bthis study (was|aimed|sought)\b|\bwe (aimed|sought)\b|'
    r'\bin order to\b|\bpreviously\b|\bprevious (study|studies|work|'
    r'isobolographic analysis)\b|\bit (is|has been) (known|reported|shown)\b|'
    r'\bhas been (reported|shown|demonstrated)\b', re.I)
RESULT = re.compile(
    r'\bresults?\b|\bwe (found|observed|showed|report)\b|'
    r'\b(was|were) (observed|found|seen|significantly|markedly)\b|'
    r'\b(increased|decreased|reduced|elevated|prolonged|rose|fell)\b|'
    r'\bshow(ed|s)?\b|\bdemonstrat\w+\b|\bindicat\w+\b|'
    # 전수 대조에서 드러난 구멍: 변화가 **명사형**으로 쓰인 결과 문장을
    # 놓쳤다. "caused a greater than three-fold increase in the relative
    # bioavailability" (PMID 8866343) 가 그래서 ambiguous 로 빠졌다.
    r'\b(caused|produced|resulted in|led to|gave rise to)\b[^.]{0,60}'
    r'\b(increase|decrease|reduction|elevation|rise|fall|prolongation)\b|'
    r'\bsignificantly\b|\bmarkedly\b|\bP ?[<>=]', re.I)
# 고찰·함의 문장. 결과처럼 읽히지만 이 연구가 잰 것이 아니다.
IMPLICATION = re.compile(
    r'\b(has|have) important implications\b|\bimplications for\b|'
    r'\bsuggests? that\b|\bmay (be|have|offer|provide)\b|'
    r'\bcould (be|have|offer|provide)\b', re.I)


def split_sentences(text):
    t = re.sub(r'<[^>]+>', ' ', text or "")
    t = re.sub(r'\s+', ' ', t)
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+', t) if s.strip()]


def classify(sentence):
    """이 문장이 결과인가 설계·배경인가. #197 이 요구한 구분이다.

    전수 손 대조(68b)에서 처음 판정의 구멍이 둘 드러나 고쳤다.
      - 변화가 명사형인 결과 문장을 놓쳤다 -> RESULT 에 인과동사 + 명사형 추가
      - **표지가 하나도 없는 문장**과 **표지가 충돌하는 문장**을 똑같이
        `ambiguous` 로 뭉갰다. 둘은 다른 상태다. 앞의 것은 판정할 근거가
        없는 것이고 뒤의 것은 근거가 서로 어긋나는 것이다. 이제 나눈다.
    그래도 이 함수가 인용 가부를 정하지는 않는다. 68b 의 손 판정이 정한다.
    """
    d, r = bool(DESIGN.search(sentence)), bool(RESULT.search(sentence))
    if IMPLICATION.search(sentence) and not r:
        return "implication"
    if d and not r:
        return "design_or_background"
    if r and not d:
        return "result"
    if d and r:
        return "conflicting_markers"
    return "no_marker"


def grid_drugs_in(sentence):
    """격자 32종을 **이름으로 직접** 찾는다.

    처음에는 접미사 패턴(`[a-z]{4,}(azepam|codone|...)`)으로 약물 이름을
    잡으려 했는데, 자체 점검에서 **32 종 중 22 종을 놓쳤다**. diazepam 은
    접미사 앞 어간이 "di" 두 글자라 `{4,}` 에 걸리지 않고, morphine·codeine·
    fentanyl 도 같은 이유로 빠졌다. 격자는 32 개짜리 닫힌 목록이므로
    패턴을 쓸 이유가 없다. 목록을 직접 대조한다.
    """
    s = sentence.lower()
    out = []
    for d in sorted(GRID_DRUGS or ()):
        if re.search(r'(?<![a-z])%s(?![a-z])' % re.escape(d), s):
            out.append(d)
    return out


# PBO 문헌은 말라리아 매개체 방제(살충처리 모기장)가 압도적이라, 약동학
# 어휘만으로 거르면 "모기장의 화학물질 생체이용률" 같은 문장이 그대로 들어온다.
# 첫 수집 13 행 중 9 행이 그것이었다. 그래서 **문장이 의약품 이름을 갖고
# 있을 것**을 요구한다. 격자 밖 이름은 이 목록으로 받는다.
NON_GRID_PARTNERS = [
    "bumetanide", "fenbendazole", "albendazole", "oxfendazole", "mebendazole",
    "ivermectin", "moxidectin", "praziquantel", "hexobarbital", "hexobarbitone",
    "zoxazolamine", "warfarin", "caffeine", "theophylline", "antipyrine",
    "cyclophosphamide", "acetaminophen", "paracetamol", "midazolam",
    "nifedipine", "testosterone", "ethanol", "carbaryl", "atrazine",
    "deltamethrin", "permethrin", "cypermethrin", "aldicarb", "parathion",
    "chlorpyrifos", "malathion", "naphthalene", "amphetamine", "cocaine",
    "nicotine", "imipramine", "diphenhydramine", "chlorpromazine",
]


def named_partners(sentence):
    """문장에 이름이 나오는 의약품·화학물질. 목록 대조이므로 확정이다."""
    s = sentence.lower()
    out = []
    for d in NON_GRID_PARTNERS:
        if re.search(r'(?<![a-z])%s(?![a-z])' % re.escape(d), s):
            out.append(d)
    return out


def partner_terms(sentence):
    """격자 밖 의약품 **후보**. 패턴이므로 후보일 뿐이고 확정이 아니다."""
    names = set()
    for m in re.finditer(
            r'\b([a-z]{2,}(?:azole|azepam|azolam|barbital|barbitone|'
            r'fentanil|fentanyl|codone|codeine|morphone|morphine|mectin|'
            r'endazole|oxacin|statin|tanide|caine|olol|pine|dine|zine|'
            r'mide|propol|flurane))\b', sentence, re.I):
        names.add(m.group(1).lower())
    return sorted(names)


# 이미 알고 있는 논문. 관련도 상위 40 편 안에 들어오지 않을 수 있으므로
# PMID 로 직접 받는다. **질의가 찾은 것처럼 보이면 안 되므로** 경로를
# `targeted_by_pmid` 로 따로 적는다. 출처는 critic 검토 과정에서 나왔다.
TARGETED = {
    "8866343": "PBO x fenbendazole, 양·염소. 약동학과 약력학이 둘 다 움직인 "
               "드문 사례",
    "24251546": "PBO x bumetanide, 쥐·마우스. 뇌 농도까지 올라간 사례",
    "38823029": "bumetanide 뇌 분포 연구에서 PBO 를 대사 차단 도구로 사용",
    "26566193": "PBO x albendazole 약동학 상호작용 (초록 미확인 단서)",
    "11874521": "oxfendazole 정맥 투여 + PBO (초록 미확인 단서)",
    "12386129": "말에서 fenbendazole 약동학과 증강 (초록 미확인 단서)",
}


def epmc_by_pmid(pmid):
    url = "%s/search?%s" % (EPMC, urllib.parse.urlencode(
        {"query": "EXT_ID:%s" % pmid, "format": "json", "resultType": "core"}))
    txt, how = get(url, "pmid::" + pmid)
    if txt is None:
        return url, None, how
    try:
        res = (json.loads(txt).get("resultList") or {}).get("result") or []
    except Exception as e:
        return url, None, "parse_error: %s" % e
    if not res:
        return url, None, "no_record"
    d = res[0]
    # 675694 가 엉뚱한 기록을 돌려준 적이 있다. 돌려준 pmid 를 반드시 대조한다.
    if str(d.get("pmid") or "") != pmid:
        return url, None, "pmid_mismatch_returned_%s" % d.get("pmid")
    return url, d, how


def harvest(d, label, route, rows, screened):
    """레코드 한 건에서 약동학 문장을 뽑는다. 두 수집 경로가 공유한다."""
    pmid = str(d.get("pmid") or "").strip()
    title = str(d.get("title") or "")
    ab = str(d.get("abstractText") or "")
    if not ab:
        screened.append({
            "pmid": pmid, "title": title[:300], "query_label": label,
            "decision": "dropped",
            "reason": "no abstract in the search response, so no sentence "
                      "could be read",
            "retrieved_date": TODAY})
        return False

    kept_any = False
    for s in split_sentences(title + ". " + ab):
        if not (PK_TERM.search(s) and CHANGE.search(s)):
            continue
        in_grid = grid_drugs_in(s)
        partners = sorted(set(partner_terms(s))
                          | set(named_partners(s)) | set(in_grid))
        if not partners:
            # 약물 이름이 없는 문장은 상호작용 문장이 아니다. 버리지 않고
            # 사유와 함께 남긴다. 첫 수집에서 13 행 중 9 행이 이것이었다.
            screened.append({
                "pmid": pmid, "title": title[:300], "query_label": label,
                "decision": "screened_out",
                "reason": "the sentence carries a pharmacokinetic parameter "
                          "and a word of change but names no drug, so it is "
                          "not a statement about a substance pair; most such "
                          "sentences come from malaria bed-net literature, "
                          "where PBO is a net treatment",
                "retrieved_date": TODAY})
            continue
        role = classify(s)
        rows.append({
            "pmid": pmid,
            "doi": str(d.get("doi") or ""),
            "title": title[:400],
            "journal": (d.get("journalInfo") or {}).get(
                "journal", {}).get("title", ""),
            "year": d.get("pubYear"),
            "author_string": str(d.get("authorString") or "")[:300],
            "query_label": label,
            "retrieval_route": route,
            "perpetrator_searched": "piperonyl butoxide"
                if label.startswith("pbo") or route == "targeted_by_pmid"
                else "pyrethroid",
            "partner_candidates_in_sentence": "; ".join(partners),
            "partner_in_project_grid": "; ".join(in_grid),
            "is_grid_drug": bool(in_grid),
            "pk_sentence": s[:700],
            "direction_source_sentence": s[:700],
            "sentence_role": role,
            "regex_role_is_result": role == "result",
            "source_db": "Europe PMC REST (search, resultType=core)",
            "source_url": "https://europepmc.org/article/MED/%s" % pmid
                          if pmid else "",
            "retrieved_date": TODAY,
            "limitation":
                "MEASURED BY OTHERS, NOT BY THIS PROJECT. The sentence is "
                "quoted from the abstract; no number was re-derived. "
                "`regex_role_is_result` is a REGEX HINT ONLY and does not "
                "grant permission to cite: it was renamed from "
                "`usable_for_direction` because that name claimed an "
                "authority it does not have, and the regex marked the one "
                "sentence that reaches brain exposure as not-a-result when "
                "it is one. **Citation permission lives in "
                "68b_pk_direction_audit.csv `audit_verdict`, nowhere else.** "
                "The distinction matters because "
                "layer 53's keystone citation was wrong precisely because "
                "that distinction was not recorded (attempts_log #197). "
                "`retrieval_route` says how the paper was found: `query` "
                "means a query in 68_pk_query_coverage.csv returned it, "
                "`targeted_by_pmid` means it was fetched by identifier "
                "because it was already known - a targeted row is NOT "
                "evidence that the queries can find such papers. Above all: "
                "unless `is_grid_drug` is True, the partner is NOT one of "
                "this project's 32 scheduled CNS depressants, so this row "
                "does not close the cross-domain gap; it only shows the "
                "mechanism operates in mammals.",
        })
        kept_any = True
    return kept_any


def main():
    load_grid()
    rows, screened, gaps, cover = [], [], [], []

    for label, query, why in QUERIES:
        url, hits, res, how = epmc_search(query)
        cover.append({"query_label": label, "query": query, "why_ko": why,
                      "hit_count": hits, "retrieved": len(res),
                      "retrieval_note": how, "source_url": url,
                      "retrieved_date": TODAY})
        print("%-28s hits=%-6d retrieved=%-3d (%s)" % (label, hits, len(res), how))
        if not res:
            gaps.append({"query_label": label, "gap_type": "no_results",
                         "detail": how, "retrieved_date": TODAY})
            continue

        for d in res:
            if not harvest(d, label, "query", rows, screened):
                pass

    # 이미 아는 논문을 PMID 로 직접 받는다. 질의가 못 찾은 것을 메우되,
    # 메웠다는 사실 자체를 retrieval_route 로 드러낸다.
    for pmid, why in TARGETED.items():
        url, d, how = epmc_by_pmid(pmid)
        cover.append({"query_label": "targeted:%s" % pmid,
                      "query": "EXT_ID:%s" % pmid, "why_ko": why,
                      "hit_count": 1 if d else 0, "retrieved": 1 if d else 0,
                      "retrieval_note": how, "source_url": url,
                      "retrieved_date": TODAY})
        if d is None:
            gaps.append({"query_label": "targeted:%s" % pmid,
                         "gap_type": "targeted_fetch_failed",
                         "detail": how, "retrieved_date": TODAY})
            print("targeted %-10s FAILED %s" % (pmid, how))
            continue
        got = harvest(d, "targeted", "targeted_by_pmid", rows, screened)
        print("targeted %-10s %s  %s" % (pmid, "kept" if got else "no sentence",
                                         str(d.get("title"))[:58]))

    out = pd.DataFrame(rows)
    if not out.empty:
        out = out.drop_duplicates(["pmid", "pk_sentence"])
    out.to_csv(os.path.join(DATA, "68_pbo_drug_pk_interaction.csv"),
               index=False, encoding="utf-8-sig")
    pd.DataFrame(screened).to_csv(
        os.path.join(DATA, "68_pk_literature_screened.csv"),
        index=False, encoding="utf-8-sig")
    pd.DataFrame(cover).to_csv(
        os.path.join(DATA, "68_pk_query_coverage.csv"),
        index=False, encoding="utf-8-sig")
    for u, e in BLOCKED:
        gaps.append({"query_label": "", "gap_type": "access_blocked",
                     "detail": "%s %s" % (e, u), "retrieved_date": TODAY})
    pd.DataFrame(gaps or [{"query_label": "", "gap_type": "none",
                           "detail": "", "retrieved_date": TODAY}]).to_csv(
        os.path.join(DATA, "68_pk_gaps.csv"), index=False, encoding="utf-8-sig")

    print("\n요청 %d회, 차단 %d건" % (NREQ[0], len(BLOCKED)))
    if len(out):
        print("수집 경로:")
        print(out.retrieval_route.value_counts().to_string())
    print("PK 문장 행 %d, 논문 %d편" % (len(out), out.pmid.nunique() if len(out) else 0))
    if len(out):
        print("\n문장 역할:")
        print(out.sentence_role.value_counts().to_string())
        print("\n격자 약물이 상대인 행: %d" % int(out.is_grid_drug.sum()))
        g = out[out.is_grid_drug]
        for _, r in g.head(10).iterrows():
            print("  PMID %-9s %-22s %s" % (r.pmid,
                  r.partner_in_project_grid[:21], r.pk_sentence[:90]))


if __name__ == "__main__":
    main()
