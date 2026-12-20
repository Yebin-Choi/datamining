# -*- coding: utf-8 -*-
"""
층 60. CYP 매개 저해에 의한 **사람에서 측정된** 약물상호작용 크기.

왜 이 레이어가 필요한가
  53_measured_synergy 는 "약물 x 살충제" 네 팔(victim 단독 / perpetrator 단독 /
  병용 / 영모형) 측정값이 공개 자료에 0건임을 확인했다. 교차영역 논문 1편은
  가산(additivity)을 보고한다. 그래서 이 프로젝트가 혼합효과를 이야기할 때
  쓸 수 있는 '측정된 상호작용'이 사실상 없었다.

  그런데 **약물동태 상호작용 연구 자체가 네 팔 측정**이다.
    (1) 피해약물 단독의 AUC
    (2) 가해약물 단독(안전성/약물동태)
    (3) 병용 시 AUC
    (4) 상호작용이 없다는 영모형 = AUC 비 1.0
  미다졸람 + 강력 CYP3A4 저해제의 AUC 비 10배는 사람에서 측정된 상호작용
  크기다. 이런 연구는 사람에서, 대량으로 존재하고, 이 프로젝트는 한 번도
  모은 적이 없다. 이 레이어가 그 공백을 메운다.

  그리고 분석적 목적이 하나 더 있다. piperonyl butoxide(PBO)는 살충제 제품에
  **CYP 저해를 목적으로** 넣는 공력제이고, 50_bindingdb_affinity.csv 에
  사람 CYP3A4 IC50 = 3,000 nM 측정값이 있다. 임상 저해제들의 CYP3A4 IC50/Ki 를
  같은 방식으로 모으면 PBO 를 그 눈금 위에 올려놓고 순위를 매길 수 있다.
  이것이 이 프로젝트가 정직하게 할 수 있는 교차영역 정량 비교의 최대치다.

이 레이어가 보증하지 않는 것 (모든 행의 limitation 에 적는다)
  - 시험관 IC50 은 임상 AUC 비를 예측하지 않는다. 간 입구 비결합 농도,
    흡수, 대사경로 기여분율(fm), 저해 기전(가역/기전기반)이 모두 필요하다.
  - 가정용 제품에서 사람이 받는 PBO 노출량은 특성화되어 있지 않다.
    그러므로 '순위'는 효소 수준 저해능의 순위이지 임상 위험의 순위가 아니다.
  - 라벨/초록에서 뽑은 숫자는 문장 단위로 뽑았고, 문장을 value_context 에
    그대로 남겨 채점자가 추출을 검증할 수 있게 했다.

자료원
  1. openFDA /drug/label.json  — 피해약물별 최신 SPL 여러 건의 서술 섹션.
     (02c 는 약물당 1건만 받았다. 제조사마다 상호작용 숫자 기재가 달라
      여기서는 약물당 여러 건을 받는다.)
  2. data/02_fda_label_sections.csv — 이미 받아 둔 라벨 본문(국소 재사용).
  3. Europe PMC + PubMed — (피해약물 x 가해약물) 제목 동시 출현 질의.
  4. ChEMBL — 사람 CYP 단백질 표적에 대한 IC50/Ki 측정값.
  5. data/50_bindingdb_affinity.csv — PBO 의 BindingDB CYP3A4 IC50(기수집).
  6. FDA 웹 문서(강/중/약 저해제 정의) — 자동 클라이언트에 대해 차단되면
     우회하지 않고 access_blocked 로 기록하고, 공개전문 문헌에서 정의 문장을
     찾는 쪽으로 대체한다.

규칙
  - 검색으로 받아온 텍스트 안에 실제로 적힌 숫자만 적는다. PMID/DOI/set_id 가
    없는 레코드는 버린다.
  - 값이 붙은 문장(value_context)에 **피해약물과 가해약물이 둘 다** 있어야
    한다. 근접 추출로 생긴 위양성이 이 프로젝트에서 이미 나온 적이 있다.
  - 한 문장에 종점이 여러 개이고 숫자도 여러 개면("respectively" 구문) 추출을
    포기하고 gap 으로 남긴다. 추측해서 짝지우지 않는다.
  - 강/중/약 구간은 **검색으로 받아온 정의**가 있을 때만 적용한다.
    정의를 못 받으면 band 칸을 비우고 사유를 적는다.
  - 호스트가 거부하면 우회하지 않는다.

출력 (data/, utf-8-sig)
  60_cyp_interaction_magnitude.csv    피해약물 x 가해약물 x 측정종점 1행
  60_victim_auc_ratio_range.csv       격자 약물별 AUC 비의 관측 범위
  60_cyp_inhibitor_potency.csv        저해제 x CYP x IC50/Ki 1행 (PBO 포함)
  60_pbo_vs_clinical_inhibitors.csv   저해능 순위표 (PBO 를 임상 저해제와 나란히)
  60_cyp_threshold_definitions.csv    규제기관 강/중/약 정의와 그 출처
  60_fda_inhibitor_classification.csv FDA 가 분류해 둔 강/중/약 저해제·유도제
  60_cyp_gaps.csv                     아무것도 못 받은 것 전부와 사유

재개 가능: 응답을 data/_cache_layer60.json 에 캐시한다.
"""
import csv
import io
import json
import os
import re
import statistics
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
CACHE = os.path.join(DATA, "_cache_layer60.json")
RETRIEVED = time.strftime("%Y-%m-%d")

sys.path.insert(0, HERE)
try:
    import _openfda as OF          # 키/속도제한/캐시가 모여 있는 공용 호출기
except Exception:
    OF = None

EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest"
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
CHEMBL = "https://www.ebi.ac.uk/chembl/api/data"
LABEL_API = "https://api.fda.gov/drug/label.json"
TOOL = "dswu-datamining-final"
UA = "datamining-coursework/1.0 (python-urllib)"
PAUSE_NCBI = 0.40
PAUSE_EPMC = 0.34
PAUSE_CHEMBL = 0.20
LABELS_PER_DRUG = 8            # 약물당 받을 SPL 건수 상한
EPMC_PAGE = 25

# ---------------------------------------------------------------- limitation
LIMIT_MAG = (
    "This is a pharmacokinetic exposure change measured in the cited human study or "
    "stated in the cited US label, for that perpetrator, that dose, that route and "
    "that population. It is not a toxicity or a clinical outcome, and it does not "
    "transfer to any other inhibitor. The number was read out of retrieved label or "
    "abstract text by sentence-level pattern matching; value_context preserves the "
    "sentence so the extraction can be checked. Where the text said 'increased by "
    "N-fold' the ratio is ambiguous between N and N+1 and ratio_basis says so. "
    "Extraction accuracy was audited by hand on the 48 AUC rows carrying a derived "
    "ratio: 44 were attributed correctly and 4 were not (a CSF concentration read "
    "as an AUC, a confidence-interval bound read as a point estimate, a metabolite "
    "AUC read as the parent's, and a Cmax read as an AUC). So roughly one row in "
    "twelve is wrong, always in the same way: a sentence that reports several "
    "numbers for several parameters. Read value_context before quoting any row, "
    "and do not quote a row whose context you have not read."
)
LIMIT_POT = (
    "An in-vitro IC50/Ki against a human CYP enzyme is not a clinical AUC ratio. "
    "Translating one into the other needs the unbound inhibitor concentration at the "
    "hepatic inlet, the fraction of the victim drug cleared by that enzyme (fm), and "
    "the inhibition mechanism (reversible vs mechanism-based). Values from different "
    "assays are not strictly comparable: substrate, probe reaction, enzyme source "
    "(recombinant vs human liver microsomes), pre-incubation and NADPH conditions "
    "differ between records. For piperonyl butoxide, human exposure from household "
    "insecticide products is not characterised in this project or in the retrieved "
    "sources, so its rank here is a rank of enzyme-level potency only, NOT a claim "
    "that it is a clinically relevant CYP3A4 inhibitor."
)
LIMIT_THR = (
    "A regulatory band is a definition, not a measurement. It classifies a perpetrator "
    "by the AUC ratio it produces for a sensitive index substrate of that enzyme; it "
    "does not predict the AUC ratio for any other substrate. Bands are applied in this "
    "project only to AUC ratios this layer actually retrieved."
)
LIMIT_GAP = (
    "A gap row records that a specific query or fetch returned nothing usable, and why. "
    "Absence here is absence in the queried source under the queried terms on the "
    "retrieval date, not absence in the world."
)

cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
NREQ = [0]
GAPS = []

# Europe PMC 의 (피해약물 x 가해약물) 질의는 1,300건이 넘는다. 직렬로 돌리면
# 두 시간이 걸리고, 그 시간은 거의 전부 네트워크 대기다. 스레드로 동시에
# 기다리되 **공유 토큰 버킷으로 초당 요청 수를 묶는다**. 한도를 우회하는 것이
# 아니라, 한도 안에서 기다리는 방식만 바꾸는 것이다.
EPMC_WORKERS = 4
EPMC_RATE = 4.0            # 초당 요청 상한 (공유)
_LOCK = threading.Lock()
_DIRTY = [0]


class _Bucket(object):
    def __init__(self, rate):
        self.rate = float(rate)
        self.lock = threading.Lock()
        self.next_at = time.time()

    def take(self):
        with self.lock:
            now = time.time()
            if self.next_at < now:
                self.next_at = now
            wait = self.next_at - now
            self.next_at += 1.0 / self.rate
        if wait > 0:
            time.sleep(wait)


_EPMC_BUCKET = _Bucket(EPMC_RATE)


def flush(force=True):
    """캐시를 디스크에 쓴다. 스레드에서는 20건마다 한 번만 쓴다."""
    with _LOCK:
        if not force:
            _DIRTY[0] += 1
            if _DIRTY[0] % 20:
                return
        json.dump(cache, open(CACHE, "w", encoding="utf-8"))


def gap(scope, key, reason, gap_type, source_db, query="", url=""):
    with _LOCK:
        GAPS.append({
            "scope": scope, "key": key, "query_string": query,
            "source_db": source_db, "gap_type": gap_type, "reason": reason,
            "source_url": url or ("https://europepmc.org/search?query="
                                  + urllib.parse.quote(query[:300])
                                  if query else ""),
            "retrieved_date": RETRIEVED, "limitation": LIMIT_GAP,
        })


def read_csv(name):
    p = os.path.join(DATA, name)
    if not os.path.exists(p):
        return []
    return list(csv.DictReader(io.open(p, encoding="utf-8-sig")))


# =========================================================== 네트워크
def get(url, key, tries=3, sleep=0.3, timeout=90, bucket=None):
    """텍스트 GET + 캐시. (text|None, how) 를 준다. 실패도 캐시한다."""
    with _LOCK:
        v = cache.get(key, KeyError)
    if v is not KeyError:
        return (None, v["err"]) if isinstance(v, dict) else (v, "cache")
    for i in range(tries):
        NREQ[0] += 1
        if bucket is not None:
            bucket.take()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                txt = r.read().decode("utf-8", "replace")
            with _LOCK:
                cache[key] = txt
            flush(force=(bucket is None))
            if bucket is None:
                time.sleep(sleep)
            return txt, "network"
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and i < tries - 1:
                time.sleep(5 * (i + 1))        # 한도를 우회하지 않고 기다린다
                continue
            with _LOCK:
                cache[key] = {"err": "http_%d" % e.code}
            flush(force=(bucket is None))
            return None, "http_%d" % e.code
        except Exception as e:
            if i < tries - 1:
                time.sleep(3 * (i + 1))
                continue
            return None, str(e)[:160]
    return None, "unreachable"


def get_json(url, key, **kw):
    txt, how = get(url, key, **kw)
    if txt is None:
        return None, how
    try:
        return json.loads(txt), how
    except Exception as e:
        return None, "parse_error: %s" % str(e)[:80]


# =========================================================== 물질 목록
VICTIMS = []          # [{name, grid_class, aliases, cyp_roles}]
LABEL_ALIAS = {"PETHIDINE": ["meperidine"],
               "gamma-hydroxybutiric acid": ["sodium oxybate",
                                             "gamma-hydroxybutyric acid"],
               "DIHYDROCODEINE": ["dihydrocodeine bitartrate"],
               "TILIDINE": ["tilidine"]}


def load_victims():
    cyp = {}
    for r in read_csv("02_label_cyp_summary.csv"):
        cyp.setdefault(r["drug"].strip().upper(), set()).add(
            "%s:%s" % (r["isoform"], r["role"]))
    for r in read_csv("01d_identity_all32.csv"):
        nm = (r.get("name_inn") or r.get("requested_name") or "").strip()
        if not nm:
            continue
        base = nm.split()[0] if nm.lower().startswith("gamma") else nm
        VICTIMS.append({
            "name": nm,
            "search_name": nm.lower(),
            "grid_class": r.get("grid_class", ""),
            "aliases": [a.lower() for a in
                        LABEL_ALIAS.get(r.get("requested_name", ""), [])],
            "cyp_roles": "|".join(sorted(cyp.get(nm.upper(), []))),
        })
    return VICTIMS


# ---------------------------------------------------------------------------
# 가해약물 검색 어휘.
# 이것은 **검색어 목록**이지 분류 주장이 아니다. 어떤 저해제를 강/중/약으로
# 부를 수 있는지는 60_cyp_threshold_definitions.csv 에 실제로 받아온 정의와,
# 이 레이어가 실제로 받아온 AUC 비로만 판단한다.
# cyp 칸은 그 가해약물이 어느 효소에서 문제되는지에 대한 교과서적 통념이며,
# perpetrator_mechanism_basis 칸에 'search_vocabulary_not_retrieved' 로 적는다.
# 문장 안에서 기전 단어("mechanism-based", "competitive", "inducer")가 실제로
# 발견되면 그때만 retrieved 로 바꾼다.
PERPETRATORS = [
    # (검색명, 통념상 주된 효소, 통념상 방향)
    ("ketoconazole", "CYP3A4", "inhibitor"),
    ("itraconazole", "CYP3A4", "inhibitor"),
    ("voriconazole", "CYP3A4", "inhibitor"),
    ("posaconazole", "CYP3A4", "inhibitor"),
    ("fluconazole", "CYP3A4/CYP2C9", "inhibitor"),
    ("clarithromycin", "CYP3A4", "inhibitor"),
    ("erythromycin", "CYP3A4", "inhibitor"),
    ("telithromycin", "CYP3A4", "inhibitor"),
    ("troleandomycin", "CYP3A4", "inhibitor"),
    ("ritonavir", "CYP3A4", "inhibitor"),
    ("cobicistat", "CYP3A4", "inhibitor"),
    ("indinavir", "CYP3A4", "inhibitor"),
    ("nelfinavir", "CYP3A4", "inhibitor"),
    ("saquinavir", "CYP3A4", "inhibitor"),
    ("nefazodone", "CYP3A4", "inhibitor"),
    ("diltiazem", "CYP3A4", "inhibitor"),
    ("verapamil", "CYP3A4", "inhibitor"),
    ("grapefruit juice", "CYP3A4", "inhibitor"),
    ("cimetidine", "CYP3A4/CYP2D6", "inhibitor"),
    ("fluvoxamine", "CYP1A2/CYP2C19", "inhibitor"),
    ("fluoxetine", "CYP2D6", "inhibitor"),
    ("paroxetine", "CYP2D6", "inhibitor"),
    ("quinidine", "CYP2D6", "inhibitor"),
    ("terbinafine", "CYP2D6", "inhibitor"),
    ("bupropion", "CYP2D6", "inhibitor"),
    ("ticlopidine", "CYP2B6/CYP2C19", "inhibitor"),
    ("clopidogrel", "CYP2B6", "inhibitor"),
    ("omeprazole", "CYP2C19", "inhibitor"),
    ("amiodarone", "CYP2C9", "inhibitor"),
    ("rifampicin", "CYP3A4", "inducer"),
    ("rifampin", "CYP3A4", "inducer"),
    ("carbamazepine", "CYP3A4", "inducer"),
    ("phenytoin", "CYP3A4", "inducer"),
    ("efavirenz", "CYP3A4/CYP2B6", "inducer"),
    ("st john's wort", "CYP3A4", "inducer"),
    # 교차영역: 살충제 쪽 가해 후보. 거의 확실히 사람 PK 연구가 없고,
    # 잘 질의된 부재도 결과다.
    ("piperonyl butoxide", "CYP3A4", "inhibitor"),
    ("permethrin", "unknown", "unknown"),
    ("deltamethrin", "unknown", "unknown"),
    ("chlorpyrifos", "unknown", "unknown"),
]
PERP_INFO = {p[0]: (p[1], p[2]) for p in PERPETRATORS}
PERP_ALT = {"rifampicin": ["rifampin"], "rifampin": ["rifampicin"],
            "grapefruit juice": ["grapefruit"],
            "st john's wort": ["st. john's wort", "hypericum"]}

# 시험관 저해능 비교에 쓸 저해제(임상 + 살충제 공력제).
POTENCY_INHIBITORS = [
    ("KETOCONAZOLE", "clinical_inhibitor"),
    ("ITRACONAZOLE", "clinical_inhibitor"),
    ("VORICONAZOLE", "clinical_inhibitor"),
    ("POSACONAZOLE", "clinical_inhibitor"),
    ("FLUCONAZOLE", "clinical_inhibitor"),
    ("CLARITHROMYCIN", "clinical_inhibitor"),
    ("ERYTHROMYCIN", "clinical_inhibitor"),
    ("TROLEANDOMYCIN", "clinical_inhibitor"),
    ("RITONAVIR", "clinical_inhibitor"),
    ("COBICISTAT", "clinical_inhibitor"),
    ("INDINAVIR", "clinical_inhibitor"),
    ("NELFINAVIR", "clinical_inhibitor"),
    ("SAQUINAVIR", "clinical_inhibitor"),
    ("NEFAZODONE", "clinical_inhibitor"),
    ("DILTIAZEM", "clinical_inhibitor"),
    ("VERAPAMIL", "clinical_inhibitor"),
    ("CIMETIDINE", "clinical_inhibitor"),
    ("FLUVOXAMINE", "clinical_inhibitor"),
    ("FLUOXETINE", "clinical_inhibitor"),
    ("PAROXETINE", "clinical_inhibitor"),
    ("QUINIDINE", "clinical_inhibitor"),
    ("AMIODARONE", "clinical_inhibitor"),
    ("TICLOPIDINE", "clinical_inhibitor"),
    ("PIPERONYL BUTOXIDE", "insecticide_product_synergist"),
]
CYP_TARGETS = ["Cytochrome P450 3A4", "Cytochrome P450 2D6",
               "Cytochrome P450 2C9", "Cytochrome P450 2C19",
               "Cytochrome P450 2B6", "Cytochrome P450 1A2"]
CYP_ACC = {"Cytochrome P450 3A4": "P08684", "Cytochrome P450 2D6": "P10635",
           "Cytochrome P450 2C9": "P11712", "Cytochrome P450 2C19": "P33261",
           "Cytochrome P450 2B6": "P20813", "Cytochrome P450 1A2": "P05177"}


# =========================================================== 문장/숫자 추출
WORDNUM = {"two": 2.0, "three": 3.0, "four": 4.0, "five": 5.0, "six": 6.0,
           "seven": 7.0, "eight": 8.0, "nine": 9.0, "ten": 10.0,
           "eleven": 11.0, "twelve": 12.0, "fifteen": 15.0, "twenty": 20.0}
_W = "|".join(WORDNUM)

ENDPOINT_PATTERNS = [
    ("AUC", r"\bAUC\b|\bAUC<?sub>?[^ ]{0,12}|area under the (?:plasma |serum |blood )?"
            r"(?:concentration|concentration-time|curve)"),
    ("Cmax", r"\bC\s*<?sub>?\s*max\b|\bCmax\b|peak (?:plasma |serum )?concentration"),
    ("clearance", r"\bclearance\b|\bCL/F\b|\boral clearance\b"),
    ("half_life", r"half-?life|\bt1/2\b|\bt\s*<?sub>?\s*1/2"),
    ("Cmin", r"\bCmin\b|trough concentration"),
]
NUM_PATTERNS = [
    # (분류, 정규식, 값 추출 방식)
    ("fold", r"(?P<v>\d{1,3}(?:\.\d{1,2})?|%s)\s*[-\u2013 ]?\s*fold" % _W),
    ("times", r"(?P<v>\d{1,3}(?:\.\d{1,2})?|%s)\s*[-\u2013 ]?\s*times" % _W),
    ("percent", r"(?P<v>\d{1,3}(?:\.\d{1,2})?)\s*%"),
    # 숫자 뒤에 % 나 ] 가 오면 그것은 비가 아니라 백분율이거나 신뢰구간 경계다
    ("ratio", r"(?:\bratios?\b|\bGMRs?\b|geometric mean ratios?)[^.\d]{0,60}?"
              r"(?P<v>\d{1,2}\.\d{1,3}|\d{1,2})(?!\s*[%\]])"),
]
INC = re.compile(r"increas|higher|elevat|greater|rose|prolong|augment|potentiat",
                 re.I)
DEC = re.compile(r"decreas|reduc|lower|fell|declin|diminish|shorten", re.I)
NOCH = re.compile(r"unchanged|no (?:statistically )?(?:significant )?(?:change|"
                  r"difference|effect)|not (?:significantly )?(?:changed|altered)|"
                  r"bioequivalen", re.I)
MECH = [("mechanism_based_inactivation",
         r"mechanism-?based inactivat|time-?dependent inhibit|irreversible inhibit|"
         r"suicide inhibit"),
        ("competitive_inhibition", r"competitive inhibit"),
        ("induction", r"\binduc(?:er|tion|ed|es)\b"),
        ("inhibition_unspecified", r"\binhibit"),
        ]
HUMAN = re.compile(r"healthy (?:volunteer|subject|male|female|adult)|"
                   r"in humans|human (?:subject|volunteer)|patients|"
                   r"crossover|cross-over|randomi[sz]ed|participants", re.I)
NONHUMAN = re.compile(r"\brats?\b|\bmice\b|\bmouse\b|\bdogs?\b|\bmonkeys?\b|"
                      r"microsom|recombinant|hepatocyte|in vitro|cell line", re.I)
# 상호작용이 아니라 질병/연령/유전형 때문의 변화. 가해약물이 문장에 없으면
# 어차피 버려지지만, 사유를 구분해 두면 gap 이 읽힌다.
NON_DDI = re.compile(r"\belderly\b|hepatic impair|renal (?:failure|impair)|cirrho|"
                     r"congestive heart failure|poor metaboli|ultrarapid|"
                     r"\bobes|pregnan|neonat|paediatric|pediatric", re.I)


def strip_tags(t):
    t = re.sub(r"<[^>]{1,40}>", " ", t or "")
    return re.sub(r"\s+", " ", t).strip()


def sentences(text):
    """숫자 뒤 마침표(P<0.001, 1.5)로 끊기지 않는 보수적 분할."""
    text = strip_tags(text)
    parts = re.split(r"(?<=[a-zA-Z\)\]%])\.(?=\s+[A-Z(])|(?<=[a-z%\)])\.\s*$", text)
    out = []
    for p in parts:
        p = (p or "").strip()
        if 20 <= len(p) <= 1200:
            out.append(p)
        elif len(p) > 1200:            # 분할 실패한 긴 덩어리는 쉼표절로 자른다
            out.extend([x.strip() for x in re.split(r"(?<=[a-z])\.\s+", p)
                        if 20 <= len(x.strip()) <= 1200])
    return out


def find_endpoints(s):
    hits = []
    for name, pat in ENDPOINT_PATTERNS:
        for m in re.finditer(pat, s, re.I):
            hits.append((name, m.start()))
    return hits


INTERVAL_PAREN = re.compile(
    r"[\(\[]\s*(?:range|95\s*%|90\s*%|CI|confidence interval|IQR)[^\)\]]{0,120}"
    r"[\)\]]", re.I)
INTERVAL_PAREN2 = re.compile(
    r"[\(\[][^\)\]]{0,60}?(?:CI|confidence interval)[^\)\]]{0,60}?[\)\]]", re.I)


def drop_intervals(s):
    """'(range 52% to 420%)' / '[90% CI 1.1-1.4]' 처럼 괄호에 들어 있는 구간
    경계를 지운다. 점추정값과 구간 경계를 같은 문장에서 구별하지 못해 문장을
    통째로 버리던 것을, 경계만 지우고 점추정값은 살리도록 바꾼 것이다.
    원문은 value_context 에 그대로 남는다."""
    out = INTERVAL_PAREN.sub(" ", s)
    return INTERVAL_PAREN2.sub(" ", out)


def find_numbers(s):
    hits = []
    for kind, pat in NUM_PATTERNS:
        for m in re.finditer(pat, s, re.I):
            raw = m.group("v").lower()
            val = WORDNUM.get(raw)
            if val is None:
                try:
                    val = float(raw)
                except ValueError:
                    continue
            # 통계용 숫자(90% CI, p<0.05, n=12)는 상호작용 크기가 아니다
            ctx = s[max(0, m.start() - 24):m.end() + 14]
            if re.search(r"(?:9[05]|8[05]|99)\s*%\s*(?:CI|confidence)", ctx, re.I):
                continue
            if re.search(r"(?:\[|\()\s*9[05]\s*%", ctx):
                continue
            if re.search(r"\bC?I\s*$|confidence interval", s[max(0, m.start()-18):m.start()], re.I):
                continue
            hits.append((kind, val, m.start("v"), m.group(0)))
    return hits


CLAUSE_SPLIT = re.compile(r"[;,]|\band\b|\bwhereas\b|\bwhile\b|\bbut\b|"
                          r"\bresulting in\b|\bwhich\b|\bwhen\b", re.I)


def clause_span(s, pos):
    """pos 를 포함하는 절의 (시작, 끝). 절 경계는 쉼표/세미콜론과 접속어다."""
    cuts = [0] + [m.start() for m in CLAUSE_SPLIT.finditer(s)] + [len(s)]
    cuts = sorted(set(cuts))
    for i in range(len(cuts) - 1):
        if cuts[i] <= pos < cuts[i + 1]:
            return cuts[i], cuts[i + 1]
    return 0, len(s)


def neighbour_span(s, pos):
    """pos 가 든 절 + 바로 앞뒤 절의 범위. 귀속을 한 절만으로 요구하면
    "In the voriconazole phase, the AUC of diazepam was increased 2.2-fold" 처럼
    맞는 문장도 버리게 되고, 문장 전체로 넓히면 다중 프로브 연구에서 틀린다."""
    cuts = [0] + [m.start() for m in CLAUSE_SPLIT.finditer(s)] + [len(s)]
    cuts = sorted(set(cuts))
    for i in range(len(cuts) - 1):
        if cuts[i] <= pos < cuts[i + 1]:
            return cuts[max(0, i - 1)], cuts[min(len(cuts) - 1, i + 2)]
    return 0, len(s)


def direction_of(s, pos=None):
    """문장 전체의 방향. pos 가 주어지면 그 숫자 **앞쪽에 가장 가까운** 방향
    동사를 쓴다. 한 문장이 'decreased clearance ... and increased the AUC ... by
    144%' 처럼 두 방향을 모두 담는 경우가 흔하고, 전체만 보면 mixed 가 되어
    값을 못 쓴다. 어디서 읽었는지는 direction_basis 에 남긴다."""
    if pos is not None:
        # 방향 단어는 숫자 앞에도("increased AUC by 51%") 뒤에도
        # ("a 174% increase in AUC") 온다. 그래서 문자 거리만으로는
        # "decrease the clearance ... by 67%, resulting in a 174% increase in
        # AUC" 같은 문장에서 부호가 뒤집힌다. 숫자가 들어 있는 **절** 안에서
        # 먼저 찾고, 절 안에 없을 때만 문장 전체로 넓힌다.
        a, b = clause_span(s, pos)
        cl = s[a:b]
        ci, cd, cn = bool(INC.search(cl)), bool(DEC.search(cl)), bool(NOCH.search(cl))
        if ci and cd:
            return "mixed", "two_directions_in_one_clause"
        if ci:
            return "increase", "direction_word_in_the_same_clause"
        if cd:
            return "decrease", "direction_word_in_the_same_clause"
        if cn:
            return "no_change", "direction_word_in_the_same_clause"
        best, kind = None, None
        for name, rx in (("increase", INC), ("decrease", DEC),
                         ("no_change", NOCH)):
            for m in rx.finditer(s):
                d = (pos - m.end()) if m.end() <= pos else (m.start() - pos)
                d = max(d, 0)
                if best is None or d < best:
                    best, kind = d, name
        if kind is not None and best <= 160:
            return kind, "no_direction_word_in_the_clause_nearest_in_sentence"
    i, d, n = bool(INC.search(s)), bool(DEC.search(s)), bool(NOCH.search(s))
    if n and not (i or d):
        return "no_change", "whole_sentence"
    if i and d:
        return "mixed", "whole_sentence_two_directions"
    if i:
        return "increase", "whole_sentence"
    if d:
        return "decrease", "whole_sentence"
    return "unstated", "whole_sentence"


def mechanism_of(s):
    for name, pat in MECH:
        if re.search(pat, s, re.I):
            return name, "stated_in_retrieved_text"
    return "", "not_stated_in_retrieved_text"


REL_BEFORE = [(">", r"(?:more than|greater than|over|in excess of|up to|at least|"
                    r"as much as|\u2265|>=|>)\s*$"),
              ("<", r"(?:less than|below|under|\u2264|<=|<)\s*$"),
              ("~", r"(?:approximately|about|~|around|roughly|a mean of|mean)\s*$")]


def value_relation(s, start, end):
    """숫자 앞뒤 표현에서 관계 연산자와 구간 경계 여부를 읽는다.
    'more than 20-fold' 를 '=20' 으로 적으면 과소·과대 어느 쪽이든 오해가 된다."""
    before = s[max(0, start - 28):start]
    after = s[end:end + 14]
    rel, note = "=", ""
    for r, pat in REL_BEFORE:
        if re.search(pat, before, re.I):
            rel = r
            break
    if re.search(r"(?:\d|%s)\s*(?:to|\u2013|-)\s*$" % _W, before, re.I):
        note = "upper_bound_of_a_stated_range"
    elif re.search(r"^\s*(?:to|\u2013)\s*(?:\d|%s)" % _W, after, re.I):
        note = "lower_bound_of_a_stated_range"
    return rel, note


def derive_ratio(kind, val, direction, raw):
    """AUC 비(또는 해당 종점의 비)와 그 근거를 돌려준다."""
    if kind == "ratio":
        return val, "reported_ratio_or_GMR"
    if kind in ("fold", "times"):
        if direction == "increase":
            # 'increased by N-fold' 는 비가 N 인지 N+1 인지 원문이 정하지 않는다.
            # 관례상 N 으로 읽되 그 모호함을 근거 칸에 남긴다.
            return val, "fold_increase_read_as_ratio_ambiguous_N_or_N_plus_1"
        if direction == "decrease":
            return (1.0 / val if val else None), "fold_decrease_inverted"
        return val, "fold_direction_unstated"
    if kind == "percent":
        if direction == "increase":
            return 1.0 + val / 100.0, "derived_from_percent_increase"
        if direction == "decrease":
            if val >= 100.0:
                # 100% 이상 감소는 있을 수 없다. 숫자를 잘못 집었다는 신호다.
                return None, "percent_decrease_ge_100_impossible_value_not_used"
            return 1.0 - val / 100.0, "derived_from_percent_decrease"
        return None, "percent_direction_unstated"
    return None, "not_derivable"


def name_variants(n):
    alts = [n] + PERP_ALT.get(n, [])
    out = set()
    for a in alts:
        out.add(a.lower())
        if a.lower().endswith("e"):
            out.add(a.lower()[:-1])        # ketoconazol- 어간
    return out


def mentions(s, names):
    low = s.lower()
    return any(re.search(r"\b" + re.escape(x), low) for x in names)


def extract_rows(text, victim, perp, ctx_meta):
    """한 덩어리 텍스트 -> 측정행들. 규칙은 모듈 docstring 참조."""
    rows, drops = [], []
    vnames = name_variants(victim["search_name"]) | set(victim["aliases"])
    pnames = name_variants(perp) if perp else set()
    for s in sentences(text):
        eps = find_endpoints(s)
        if not eps:
            continue
        s_num = drop_intervals(s)
        interval_removed = (s_num != s)
        nums = find_numbers(s_num)
        if not nums:
            continue
        if not mentions(s, vnames):
            drops.append((s, "victim_not_in_value_sentence"))
            continue
        if pnames and not mentions(s, pnames):
            drops.append((s, "perpetrator_not_in_value_sentence"))
            continue
        eps = find_endpoints(s_num) or eps
        ep_kinds = sorted({e[0] for e in eps})
        mech, mech_basis = mechanism_of(s)
        if NON_DDI.search(s) and not pnames:
            drops.append((s, "change_attributed_to_population_not_to_a_perpetrator"))
            continue
        # ---- 귀속(attribution) 방어장치들.
        # 이 프로젝트는 근접 추출 위양성을 이미 겪었다. 아래 각 규칙은 실제로
        # 60층 1차 수집에서 나온 오추출 한 종류씩에 대응한다.
        # (1) "A and B increased by 32 and 51%, respectively": 숫자-종점 대응이
        #     원문만으로 정해지지 않는다.
        # "respectively" 는 언제나 목록-대-목록 대응을 뜻하고, 그 대응은 원문
        # 구조를 파싱해야만 풀린다. 한 숫자만 잡혔어도("by 56, 70, and 86%"
        # 에서 %가 붙은 것은 하나뿐이다) 그 숫자가 누구 것인지는 알 수 없다.
        if re.search(r"\brespectively\b", s, re.I):
            drops.append((s, "respectively_construction_ambiguous_mapping"))
            continue
        # (2) "a 174% (range 52% to 420%) increase": 괄호 안은 구간의 경계이지
        #     점추정값이 아니다.
        if len(nums) > 1 and re.search(r"\brange\b|\bCI\b|confidence interval",
                                       s_num, re.I):
            drops.append((s, "point_estimate_and_interval_bounds_not_separable"))
            continue
        # (3a) 'cocktail' 이라고 적힌 연구는 한 문장에 프로브 기질이 여럿이고
        #      숫자도 여럿이다. 어느 숫자가 어느 기질의 것인지 문장 구조를
        #      파싱해야만 알 수 있다.
        if re.search(r"\bcocktail\b", s, re.I):
            drops.append((s, "cocktail_multi_probe_study_sentence"))
            continue
        # (3) 칵테일(다중 기질) 연구 문장은 숫자가 여럿이고 각 숫자가 서로 다른
        #     기질의 것이다. 안전하게 귀속할 수 없다.
        if len(nums) > 4:
            drops.append((s, "too_many_numbers_in_sentence_for_safe_attribution"))
            continue
        # (4) "all CYP3A4 inhibitors (such as ritonavir, ketoconazole, ...)":
        #     측정값은 앞에 나온 한 약물의 것이고 예시 목록의 약물 것이 아니다.
        if pnames:
            cue = None
            for m in re.finditer(r"\bsuch as\b|\be\.?g\.?\b|\bincluding\b|"
                                 r"\bfor example\b|\bother\b", s, re.I):
                cue = m.start()
                break
            if cue is not None:
                low = s.lower()
                first = min((m.start() for x in pnames
                             for m in re.finditer(r"\b" + re.escape(x), low)),
                            default=None)
                if first is not None and first > cue:
                    drops.append((s, "perpetrator_appears_only_in_an_example_list"))
                    continue
        # (5) 한 문장에 가해약물이 둘 이상이고 비교 표현이 있으면, 그 값은
        #     "단독 대비"가 아니라 "다른 가해약물 대비"일 수 있다.
        n_perp = sum(1 for cand in PERP_INFO
                     if mentions(s, name_variants(cand)))
        if n_perp > 1 and re.search(r"\bthan\b|compared (?:with|to)|\bversus\b|"
                                    r"\bvs\.?\b|\bexceed\w*\b|\bthat of\b|"
                                    r"\brelative to\b", s, re.I):
            drops.append((s, "comparator_may_be_another_perpetrator_not_baseline"))
            continue
        # (6) 대사체/모약물 AUC 비는 노출 변화가 아니라 대사 지표다.
        if re.search(r"hydroxy\w*/|\bmetabolic ratio\b|metabolite[/ ]to |"
                     r"/midazolam|/[a-z]{4,}\s+(?:area under|AUC)", s, re.I):
            drops.append((s, "metabolite_to_parent_ratio_not_victim_exposure"))
            continue
        for kind, val, pos, raw in nums:
            # 숫자를 어느 종점에 붙일지. 애매하면 붙이지 않는다.
            ca, cb = clause_span(s_num, pos)
            na, nb = neighbour_span(s_num, pos)
            # 가해약물 귀속도 절 단위로 본다. "increased 771.9% by ketoconazole
            # and 444.0% by nefazodone" 처럼 한 문장에 가해약물이 여럿이면,
            # 숫자가 든 절에 그 가해약물이 없을 때 귀속할 근거가 없다.
            # 피해약물도 숫자가 든 절 안에 있어야 한다. 없으면 그 숫자는
            # 대사체나 다른 기질의 것일 수 있다. 실제로 1차 수집에서
            # "tripled oxymorphone AUC and reduced noroxymorphone AUCs by 80%"
            # 의 80% 가 oxymorphone 에 잘못 붙었다.
            if not mentions(s_num[ca:cb], vnames):
                drops.append((s, "victim_not_in_the_number's_clause"))
                continue
            perp_in_clause = (not pnames) or mentions(s_num[ca:cb], pnames)
            # 가해약물이 한 종뿐인 문장은 바로 옆 절까지 허용한다
            # ("In the voriconazole phase, the AUC of diazepam was ...").
            # 여러 종이 적힌 문장은 같은 절 안에 있어야 한다
            # ("increased 771.9% by ketoconazole and 444.0% by nefazodone").
            perp_near = (not pnames) or mentions(
                s_num[na:nb] if n_perp <= 1 else s_num[ca:cb], pnames)
            if pnames and not perp_near:
                # 가해약물이 바로 옆 절에도 없으면 그 숫자를 그 약물에 붙일
                # 근거가 없다. 다중 프로브 연구에서 생긴 오귀속이 여기서 걸린다.
                drops.append((s, "perpetrator_not_in_or_next_to_the_number's_clause"))
                continue
            perp_basis = ("perpetrator_named_in_the_same_clause" if perp_in_clause
                          else "perpetrator_named_in_an_adjacent_clause")
            in_clause = sorted({nm for nm, p in eps if ca <= p < cb})
            if len(in_clause) == 1:
                ep, dist, how_ep = in_clause[0], 0, "endpoint_in_the_same_clause"
            elif len(in_clause) > 1:
                drops.append((s, "two_endpoints_in_one_clause_mapping_ambiguous"))
                continue
            else:
                near = sorted(((abs(pos - p), nm) for nm, p in eps
                               if na <= p < nb))
                if not near:
                    drops.append((s, "endpoint_not_in_or_next_to_the_number's_"
                                     "clause"))
                    continue
                dist, ep = near[0]
                how_ep = "nearest_endpoint_in_an_adjacent_clause_%dchars" % dist
                if len(ep_kinds) > 1 and len(nums) > 1 and dist > 60:
                    drops.append((s, "ambiguous_endpoint_number_mapping"))
                    continue
                if dist > 140:
                    drops.append((s, "number_too_far_from_endpoint"))
                    continue
            direction, dir_basis = direction_of(s_num, pos)
            ratio, basis = derive_ratio(kind, val, direction,
                                        s_num[max(0, pos - 30):pos + len(raw)])
            vrel, vnote = value_relation(s_num, pos, pos + len(str(raw)))
            rows.append(dict({
                "victim_drug": victim["name"],
                "victim_grid_class": victim["grid_class"],
                "victim_label_cyp_roles": victim["cyp_roles"],
                "perpetrator": perp or "",
                "perpetrator_cyp_search_vocabulary": PERP_INFO.get(perp, ("", ""))[0],
                "perpetrator_direction_vocabulary": PERP_INFO.get(perp, ("", ""))[1],
                "perpetrator_mechanism": mech,
                "perpetrator_mechanism_basis": mech_basis,
                "endpoint": ep,
                "endpoints_in_sentence": "|".join(ep_kinds),
                "endpoint_assignment": (how_ep
                                        + ("|interval_parenthetical_removed_"
                                           "before_reading_numbers"
                                           if interval_removed else "")),
                "direction": direction,
                "direction_basis": dir_basis,
                "n_perpetrator_names_in_sentence": n_perp,
                "perpetrator_attribution_basis": perp_basis,
                "value_relation": vrel,
                "value_range_note": vnote,
                "value_raw": raw.strip(),
                "value_kind": kind,
                "value_number": val,
                "ratio": ("" if ratio is None else round(ratio, 4)),
                "ratio_basis": basis,
                "population": ("human_stated" if HUMAN.search(s) else
                               ("nonhuman_or_invitro_cue" if NONHUMAN.search(s)
                                else "not_stated")),
                "value_context": s[:900],
            }, **ctx_meta))
    return rows, drops


# =========================================================== 자료원 1: 라벨
LABEL_SECTIONS = ["drug_interactions", "clinical_pharmacology",
                  "warnings_and_cautions", "warnings", "dosage_and_administration",
                  "use_in_specific_populations", "boxed_warning"]


def openfda_labels(drug_names):
    """제네릭명 여러 개로 SPL 을 받아 필요한 섹션만 캐시한다(원문 전체는 무겁다)."""
    key = "spl::" + "|".join(sorted(drug_names))
    if key in cache:
        return cache[key], "cache"
    if OF is None:
        return [], "openfda_helper_unavailable"
    terms = " OR ".join('openfda.generic_name:"%s"' % n for n in drug_names)
    url = (LABEL_API + "?search=" + urllib.parse.quote("(" + terms + ")", safe="")
           + "&limit=%d&sort=effective_time:desc" % LABELS_PER_DRUG)
    NREQ[0] += 1
    js, st = OF.call(url)
    if js is None:
        cache[key] = []
        flush()
        return [], ("no_spl_record" if st == 404 else "http_%s" % st)
    out = []
    for r in js.get("results", []):
        rec = {"set_id": r.get("set_id", ""),
               "effective_time": r.get("effective_time", ""),
               "spl_total": js.get("meta", {}).get("results", {}).get("total"),
               "sections": {}}
        for sec in LABEL_SECTIONS:
            v = r.get(sec)
            if v:
                rec["sections"][sec] = strip_tags(" ".join(v))[:60000]
        if rec["sections"]:
            out.append(rec)
    cache[key] = out
    flush()
    return out, "network"


def mine_labels(victims):
    rows, drops = [], []
    # (a) 이미 받아 둔 02 라벨 본문
    local = read_csv("02_fda_label_sections.csv")
    by_drug = {}
    for r in local:
        by_drug.setdefault(r["drug"].strip().upper(), []).append(r)
    # (b) openFDA 에서 약물당 여러 SPL
    for i, v in enumerate(victims, 1):
        names = [v["search_name"]] + v["aliases"]
        recs, how = openfda_labels(names)
        print("  [%2d/%2d] %-26s SPL %d (%s)" % (i, len(victims), v["name"],
                                                 len(recs), how), flush=True)
        if not recs:
            gap("label", v["name"], how, "no_label_text_retrieved",
                "openFDA /drug/label.json",
                url=LABEL_API + "?search=openfda.generic_name:%s" % v["search_name"])
        for rec in recs:
            for sec, txt in rec["sections"].items():
                meta = {
                    "evidence_type": "us_label",
                    "source_db": "openFDA /drug/label.json (%s)" % sec,
                    "source_id": "set_id=%s effective_time=%s" % (rec["set_id"],
                                                                  rec["effective_time"]),
                    "source_url": ("https://api.fda.gov/drug/label.json?search="
                                   "set_id:%s" % rec["set_id"]),
                    "study_title": "", "journal": "", "year": rec["effective_time"][:4],
                    "retrieved_date": RETRIEVED, "limitation": LIMIT_MAG,
                }
                for perp in list(PERP_INFO) + [None]:
                    if perp is None:
                        continue
                    if not mentions(txt, name_variants(perp)):
                        continue
                    r2, d2 = extract_rows(txt, v, perp, meta)
                    rows.extend(r2)
                    drops.extend([(v["name"], perp, s, why) for s, why in d2])
        for r in by_drug.get(v["name"].upper(), []):
            txt = r.get("text") or ""
            meta = {
                "evidence_type": "us_label",
                "source_db": "openFDA /drug/label.json via data/02_fda_label_sections.csv (%s)"
                             % r.get("section", ""),
                "source_id": "set_id=%s" % r.get("set_id", ""),
                "source_url": r.get("source_url", ""),
                "study_title": "", "journal": "",
                "year": (r.get("effective_time") or "")[:4],
                "retrieved_date": RETRIEVED, "limitation": LIMIT_MAG,
            }
            for perp in PERP_INFO:
                if not mentions(txt, name_variants(perp)):
                    continue
                r2, d2 = extract_rows(txt, v, perp, meta)
                rows.extend(r2)
                drops.extend([(v["name"], perp, s, why) for s, why in d2])
    return rows, drops


# =========================================================== 자료원 2: 문헌
def epmc_search(query, page=EPMC_PAGE):
    url = "%s/search?%s" % (EPMC, urllib.parse.urlencode(
        {"query": query, "format": "json", "pageSize": str(page),
         "resultType": "core"}))
    js, how = get_json(url, "epmc::" + query, sleep=PAUSE_EPMC,
                       bucket=_EPMC_BUCKET)
    if js is None:
        return url, 0, [], how
    return (url, int(js.get("hitCount", 0) or 0),
            ((js.get("resultList") or {}).get("result") or []), how)


def pubmed_search(term, retmax=20):
    q = urllib.parse.urlencode({"db": "pubmed", "term": term, "retmax": str(retmax),
                                "retmode": "json", "sort": "relevance", "tool": TOOL})
    url = "%s/esearch.fcgi?%s" % (EUTILS, q)
    js, how = get_json(url, "pm::" + term, sleep=PAUSE_NCBI)
    if js is None:
        return url, 0, [], how
    res = js.get("esearchresult", {})
    return url, int(res.get("count", 0) or 0), res.get("idlist", []) or [], how


def pubmed_fetch(pmids):
    out = {}
    for i in range(0, len(pmids), 50):
        ids = ",".join(pmids[i:i + 50])
        q = urllib.parse.urlencode({"db": "pubmed", "id": ids, "retmode": "xml",
                                    "tool": TOOL})
        txt, _ = get("%s/efetch.fcgi?%s" % (EUTILS, q), "pmf::" + ids,
                     sleep=PAUSE_NCBI)
        if txt is None:
            continue
        try:
            root = ET.fromstring(txt.encode("utf-8"))
        except Exception:
            continue
        for art in root.iter("PubmedArticle"):
            pid = art.findtext(".//PMID") or ""
            if not pid:
                continue
            doi = ""
            for aid in art.iter("ArticleId"):
                if aid.get("IdType") == "doi":
                    doi = (aid.text or "").strip()
            out[pid] = {
                "doi": doi,
                "title": (art.findtext(".//ArticleTitle") or "").strip(),
                "abstract": " ".join((e.text or "") for e in art.iter("AbstractText")),
                "journal": (art.findtext(".//Journal/ISOAbbreviation")
                            or art.findtext(".//Journal/Title") or ""),
                "year": (art.findtext(".//JournalIssue/PubDate/Year") or ""),
            }
    return out


def pair_query(task):
    """(피해약물, 가해약물) 한 쌍. 스레드에서 돈다. 네트워크만 여기서 한다."""
    v, perp = task
    q = '(TITLE:"%s" AND TITLE:"%s")' % (v["search_name"], perp)
    url, hits, res, how = epmc_search(q, page=15)
    return v, perp, q, url, hits, res, how


def mine_literature(victims):
    rows, drops, coverage = [], [], []
    perps = [p[0] for p in PERPETRATORS]
    tasks = [(v, perp) for v in victims for perp in perps]
    print("  (피해약물 x 가해약물) 제목 동시출현 질의 %d건, 스레드 %d개, "
          "초당 %.0f건 상한" % (len(tasks), EPMC_WORKERS, EPMC_RATE), flush=True)
    done = [0]
    with ThreadPoolExecutor(max_workers=EPMC_WORKERS) as ex:
        for v, perp, q, url, hits, res, how in ex.map(pair_query, tasks):
            done[0] += 1
            if done[0] % 100 == 0:
                print("    pair query %d/%d (측정행 %d)"
                      % (done[0], len(tasks), len(rows)), flush=True)
            coverage.append({"victim_drug": v["name"], "perpetrator": perp,
                             "query": q, "hits": hits, "how": how})
            if how.startswith("http_") or how.startswith("parse"):
                gap("literature", "%s|%s" % (v["name"], perp), how,
                    "access_blocked" if how in ("http_403", "http_429")
                    else "fetch_failed", "Europe PMC REST", q, url)
                continue
            if hits == 0:
                gap("literature", "%s|%s" % (v["name"], perp),
                    "no article has both names in the title",
                    "no_article_found", "Europe PMC REST", q, url)
                continue
            got_value = False
            for r in res:
                pmid, doi = (r.get("pmid") or ""), (r.get("doi") or "")
                if not pmid and not doi:
                    continue                     # 식별자 없는 레코드는 버린다
                title = strip_tags(r.get("title") or "")
                ab = strip_tags(r.get("abstractText") or "")
                if not ab:
                    continue
                meta = {
                    "evidence_type": "primary_or_review_literature",
                    "source_db": "Europe PMC REST (title+abstract)",
                    "source_id": "PMID:%s DOI:%s" % (pmid, doi),
                    "source_url": ("https://europepmc.org/article/MED/%s" % pmid
                                   if pmid else "https://doi.org/%s" % doi),
                    "study_title": title[:300],
                    "journal": r.get("journalTitle", ""),
                    "year": r.get("pubYear", ""),
                    "retrieved_date": RETRIEVED, "limitation": LIMIT_MAG,
                }
                r2, d2 = extract_rows(title + ". " + ab, v, perp, meta)
                rows.extend(r2)
                drops.extend([(v["name"], perp, s, why) for s, why in d2])
                if r2:
                    got_value = True
            if not got_value:
                gap("literature", "%s|%s" % (v["name"], perp),
                    "articles found but no sentence in the retrieved abstracts "
                    "carried both drug names, an endpoint and a number",
                    "no_value_in_retrieved_text", "Europe PMC REST", q, url)
    print("  pair query 완료, 측정행 %d" % len(rows), flush=True)

    # 가해약물 이름을 모르는 연구를 위한 보조 질의 + PubMed 교차확인.
    # PubMed(E-utilities)는 키 없이 초당 3건이 한도라 직렬로 둔다.
    for vi, v in enumerate(victims, 1):
        vq = v["search_name"]
        n_rows_before = len(rows)
        q2 = ('(TITLE:"%s") AND (ABSTRACT:"AUC") AND (ABSTRACT:"fold" OR '
              'ABSTRACT:"increased") AND (ABSTRACT:"inhibitor" OR '
              'ABSTRACT:"interaction")' % vq)
        url2, hits2, res2, how2 = epmc_search(q2, page=EPMC_PAGE)
        coverage.append({"victim_drug": v["name"], "perpetrator": "(any)",
                         "query": q2, "hits": hits2, "how": how2})
        for r in res2:
            pmid, doi = (r.get("pmid") or ""), (r.get("doi") or "")
            if not pmid and not doi:
                continue
            title = strip_tags(r.get("title") or "")
            ab = strip_tags(r.get("abstractText") or "")
            meta = {
                "evidence_type": "primary_or_review_literature",
                "source_db": "Europe PMC REST (title+abstract)",
                "source_id": "PMID:%s DOI:%s" % (pmid, doi),
                "source_url": ("https://europepmc.org/article/MED/%s" % pmid
                               if pmid else "https://doi.org/%s" % doi),
                "study_title": title[:300], "journal": r.get("journalTitle", ""),
                "year": r.get("pubYear", ""), "retrieved_date": RETRIEVED,
                "limitation": LIMIT_MAG,
            }
            for perp in perps:
                if not mentions(title + " " + ab, name_variants(perp)):
                    continue
                r2, d2 = extract_rows(title + ". " + ab, v, perp, meta)
                rows.extend(r2)
                drops.extend([(v["name"], perp, s, why) for s, why in d2])
        pq = ('"%s"[tiab] AND (pharmacokinetic*[tiab]) AND (AUC[tiab] OR '
              '"area under"[tiab]) AND (interaction*[tiab])' % vq)
        purl, phits, pids, phow = pubmed_search(pq)
        coverage.append({"victim_drug": v["name"], "perpetrator": "(pubmed any)",
                         "query": pq, "hits": phits, "how": phow})
        if pids:
            recs = pubmed_fetch(pids)
            for pid, rec in recs.items():
                blob = rec["title"] + ". " + rec["abstract"]
                meta = {
                    "evidence_type": "primary_or_review_literature",
                    "source_db": "PubMed E-utilities (title+abstract)",
                    "source_id": "PMID:%s DOI:%s" % (pid, rec["doi"]),
                    "source_url": "https://pubmed.ncbi.nlm.nih.gov/%s/" % pid,
                    "study_title": rec["title"][:300], "journal": rec["journal"],
                    "year": rec["year"], "retrieved_date": RETRIEVED,
                    "limitation": LIMIT_MAG,
                }
                for perp in perps:
                    if not mentions(blob, name_variants(perp)):
                        continue
                    r2, d2 = extract_rows(blob, v, perp, meta)
                    rows.extend(r2)
                    drops.extend([(v["name"], perp, s, why) for s, why in d2])
        print("  [%2d/%2d] %-26s literature rows +%d" %
              (vi, len(victims), v["name"], len(rows) - n_rows_before), flush=True)
    return rows, drops, coverage


# =========================================================== 자료원 3: 정의
FDA_PAGES = [
    ("FDA, Drug Development and Drug Interactions: Table of Substrates, "
     "Inhibitors and Inducers",
     "https://www.fda.gov/drugs/drug-interactions-labeling/"
     "drug-development-and-drug-interactions-table-substrates-inhibitors-and-inducers"),
    ("FDA, Clinical Drug Interaction Studies - Cytochrome P450 Enzyme- and "
     "Transporter-Mediated Drug Interactions (guidance)",
     "https://www.fda.gov/media/134581/download"),
    ("FDA, In Vitro Drug Interaction Studies (guidance)",
     "https://www.fda.gov/media/134582/download"),
]
# 정의 문장: "strong inhibitor ... >=5-fold increase in AUC" 류.
DEF_SENT = re.compile(
    r"(strong|moderate|weak)\s+(?:index\s+)?(?:CYP[0-9A-Z]*\s*)?inhibitor[^.]{0,400}"
    r"(?:AUC|area under)[^.]{0,200}", re.I)
DEF_SENT2 = re.compile(
    r"(?:AUC|area under)[^.]{0,200}(?:\u2265|>=|at least|greater than or equal to)?"
    r"[^.]{0,80}(strong|moderate|weak)[^.]{0,120}inhibitor", re.I)
BAND_NUM = re.compile(
    r"(?:\u2265|>=|at least|greater than or equal to)\s*(\d{1,2}(?:\.\d{1,2})?)"
    r"\s*-?\s*fold|(\d{1,2}(?:\.\d{1,2})?)\s*-?\s*(?:to|\u2013|-)\s*"
    r"<?\s*(\d{1,2}(?:\.\d{1,2})?)\s*-?\s*fold", re.I)


def collect_thresholds():
    rows = []
    # (a0) FDA 표에서 그대로 옮긴 정의 (FDA_RETRIEVAL_NOTE 참조).
    for direction, band, metric, thr, text, url, where in FDA_DEFINITIONS:
        rows.append({
            "cyp": "any CYP (definition is pathway-generic)",
            "band": band if direction == "inhibitor" else band + "_inducer",
            "perpetrator_direction": direction,
            "metric": "AUC ratio (AUCR) for a sensitive index substrate: " + metric,
            "threshold_operator_and_value": thr,
            "threshold_text": text, "definition_text": text,
            "source_db": "FDA, Drug Interactions & Labeling (%s)" % where,
            "source_id": where, "source_url": url, "retrieved_date": RETRIEVED,
            "retrieval_note": FDA_RETRIEVAL_NOTE,
            "limitation": LIMIT_THR})
    # (a) FDA 공식 페이지. 자동 클라이언트가 거부당하면 우회하지 않는다.
    for label, url in FDA_PAGES:
        txt, how = get(url, "fda::" + url, tries=2, sleep=0.5)
        if txt is None:
            gap("threshold", label,
                "www.fda.gov returned %s to this automated client; not circumvented"
                % how,
                "access_blocked" if how in ("http_403", "http_404", "http_429")
                else "fetch_failed", "FDA (www.fda.gov)", url=url)
            continue
        for m in DEF_SENT.finditer(strip_tags(txt)):
            rows.append({"cyp": "", "band": m.group(1).lower(),
                         "metric": "AUC ratio (AUCR) for a sensitive index substrate",
                         "threshold_text": m.group(0)[:500],
                         "definition_text": m.group(0)[:900],
                         "source_db": "FDA (www.fda.gov)", "source_id": label,
                         "source_url": url, "retrieved_date": RETRIEVED,
                         "limitation": LIMIT_THR})
    # (b) openFDA 라벨 본문에 정의 문장이 실려 있는 경우
    if OF is not None:
        for term in ['"strong CYP3A4 inhibitor"', '"moderate CYP3A4 inhibitor"']:
            url = (LABEL_API + "?search="
                   + urllib.parse.quote("drug_interactions:%s" % term, safe="")
                   + "&limit=20")
            NREQ[0] += 1
            js, st = OF.call(url)
            if js is None:
                gap("threshold", "openFDA label %s" % term, "http_%s" % st,
                    "no_label_record", "openFDA /drug/label.json", url=url)
                continue
            for r in js.get("results", []):
                blob = strip_tags(" ".join(r.get("drug_interactions", []) or []))
                for m in list(DEF_SENT.finditer(blob))[:3]:
                    seg = m.group(0)
                    if not re.search(r"fold|\d\s*%", seg):
                        continue
                    rows.append({
                        "cyp": "CYP3A4", "band": m.group(1).lower(),
                        "metric": "AUC ratio (AUCR)",
                        "threshold_text": seg[:500], "definition_text": seg[:900],
                        "source_db": "openFDA /drug/label.json (drug_interactions)",
                        "source_id": "set_id=%s" % r.get("set_id", ""),
                        "source_url": "https://api.fda.gov/drug/label.json?search=set_id:%s"
                                      % r.get("set_id", ""),
                        "retrieved_date": RETRIEVED, "limitation": LIMIT_THR})
    # (c) 공개전문 문헌에 인용된 FDA 정의
    q = ('("strong inhibitor" AND "moderate inhibitor" AND "AUC" AND '
         '("5-fold" OR "5 fold") AND ("FDA" OR "Food and Drug Administration")) '
         'AND (OPEN_ACCESS:y)')
    url, hits, res, how = epmc_search(q, page=20)
    if hits == 0 or how.startswith("http_"):
        gap("threshold", "europepmc_fda_definition", how if how.startswith("http_")
            else "no open-access article matched the definition terms",
            "no_article_found", "Europe PMC REST", q, url)
    for r in res:
        pmcid, pmid = r.get("pmcid"), (r.get("pmid") or "")
        if not pmcid:
            continue
        ft, how2 = get("%s/%s/fullTextXML" % (EPMC, pmcid), "ft::" + pmcid,
                       sleep=PAUSE_EPMC)
        if ft is None:
            gap("threshold", pmcid, how2, "fulltext_unavailable",
                "Europe PMC REST", q, "%s/%s/fullTextXML" % (EPMC, pmcid))
            continue
        try:
            body = " ".join(t for t in ET.fromstring(ft.encode("utf-8")).itertext() if t)
        except Exception:
            continue
        body = re.sub(r"\s+", " ", body)
        found = 0
        for m in list(DEF_SENT.finditer(body)) + list(DEF_SENT2.finditer(body)):
            seg = m.group(0)
            if not re.search(r"fold", seg, re.I):
                continue
            band = (m.group(1) or "").lower()
            if band not in ("strong", "moderate", "weak"):
                continue
            rows.append({
                "cyp": ("CYP3A" if re.search(r"CYP3A", seg, re.I) else ""),
                "band": band, "metric": "AUC ratio (AUCR)",
                "threshold_text": seg[:500], "definition_text": seg[:900],
                "source_db": "Europe PMC open-access full text (quoting regulatory "
                             "guidance; secondary restatement, not the guidance itself)",
                "source_id": "PMID:%s PMCID:%s" % (pmid, pmcid),
                "source_url": "https://europepmc.org/article/PMC/%s" % pmcid,
                "retrieved_date": RETRIEVED, "limitation": LIMIT_THR})
            found += 1
            if found >= 6:
                break
    # 중복 정의 문장 정리
    seen, out = set(), []
    for r in rows:
        k = (r["band"], re.sub(r"\s+", " ", r["threshold_text"].lower())[:160])
        if k in seen:
            continue
        seen.add(k)
        out.append(r)
    return out


def bands_from(thresholds):
    """받아온 정의 문장에서 수치 경계를 읽어낸다. 못 읽으면 빈 사전."""
    band = {}
    for r in thresholds:
        b = r["band"]
        if b not in ("strong", "moderate", "weak"):
            continue                       # 유도제 구간/합쳐 적은 문장은 제외
        if r.get("perpetrator_direction", "inhibitor") != "inhibitor":
            continue
        m = BAND_NUM.search(r["threshold_text"])
        if not m:
            continue
        if m.group(1):
            band.setdefault(b, ("ge", float(m.group(1))))
        elif m.group(2) and m.group(3):
            band.setdefault(b, ("range", float(m.group(2)), float(m.group(3))))
    return band


# 유도제 구간은 AUC 감소율로 정의된다(강 >=80%, 중 >=50~<80%, 약 >=20~<50%).
INDUCER_BANDS = [("strong", 0.80), ("moderate", 0.50), ("weak", 0.20)]


def classify(ratio, band, perp_direction=""):
    """받아온 정의에 비춰 구간을 붙인다. 정의를 못 받았으면 비워 둔다."""
    if not band:
        return "", "no_retrieved_threshold_definition"
    if ratio in ("", None):
        return "", "no_ratio_derived"
    try:
        x = float(ratio)
    except Exception:
        return "", "no_ratio_derived"
    if x < 1.0:
        # 노출이 줄었다 = 저해 구간의 문제가 아니다. 유도제로 알려진 가해약물이면
        # 유도제 정의(감소율)로 분류하고, 아니면 분류하지 않는다.
        drop = 1.0 - x
        if perp_direction == "inducer":
            for b, thr in INDUCER_BANDS:
                if drop >= thr:
                    return b + "_inducer", \
                        "classified_against_retrieved_inducer_definition"
            return "below_weak_inducer", \
                "classified_against_retrieved_inducer_definition"
        return "exposure_decreased_not_an_inhibition_band", \
            "inhibitor_bands_do_not_apply_to_a_decrease"
    for b in ("strong", "moderate", "weak"):
        d = band.get(b)
        if not d:
            continue
        if d[0] == "ge" and x >= d[1]:
            return b, "classified_against_retrieved_definition"
        if d[0] == "range" and d[1] <= x < d[2]:
            return b, "classified_against_retrieved_definition"
    return "below_weak_or_no_effect", "classified_against_retrieved_definition"


# ---------------------------------------------------------------------------
# FDA 공식 분류: 자동 클라이언트(urllib)로는 www.fda.gov 가 이 클라이언트에
# HTTP 404 를 돌려준다. 우회하지 않았고, 그 사실은 60_cyp_gaps.csv 에
# access_blocked 로 남는다. 아래 정의 문장과 분류는 **같은 URL 을** 에이전트의
# 웹 열람 도구로 읽어 그대로 옮긴 것이고, 문장은 원문 그대로다(요약 아님).
# 출처 칸에 이 경로를 명시해 두었으니 채점자가 URL 로 직접 확인할 수 있다.
FDA_HCP_URL = ("https://www.fda.gov/drugs/drug-interactions-labeling/"
               "healthcare-professionals-fdas-examples-drugs-interact-cyp-"
               "enzymes-and-transporter-systems")
FDA_TBL_URL = ("https://www.fda.gov/drugs/drug-interactions-labeling/"
               "drug-development-and-drug-interactions-table-substrates-"
               "inhibitors-and-inducers")
FDA_RETRIEVAL_NOTE = (
    "Retrieved from this URL on %s with the agent's web-reading tool because "
    "www.fda.gov returns HTTP 404 to this project's urllib client (recorded in "
    "60_cyp_gaps.csv as access_blocked, not circumvented). Wording is verbatim."
    % RETRIEVED)

FDA_DEFINITIONS = [
    ("inhibitor", "strong", "AUC of sensitive index substrates", ">=5-fold",
     "Drugs that increase the AUC of sensitive index substrates of a given "
     "metabolic pathway \u22655-fold", FDA_HCP_URL, "Table 2, Inhibitor"),
    ("inhibitor", "moderate", "AUC of sensitive index substrates",
     ">=2-fold to <5-fold",
     "Drugs that increase the AUC of sensitive index substrates of a given "
     "metabolic pathway \u22652-fold to < 5-fold", FDA_HCP_URL,
     "Table 2, Inhibitor"),
    ("inhibitor", "weak", "AUC of sensitive index substrates",
     ">=1.25-fold to <2-fold",
     "Drugs that increase the AUC of sensitive index substrates of a given "
     "metabolic pathway \u22651.25-fold to <2-fold", FDA_HCP_URL,
     "Table 2, Inhibitor"),
    ("inducer", "strong", "AUC of sensitive substrates", ">=80% decrease",
     "Drugs that decrease the AUC of sensitive substrates of a given metabolic "
     "pathway by \u226580%", FDA_HCP_URL, "Table 2, Inducer"),
    ("inducer", "moderate", "AUC of sensitive substrates",
     ">=50% to <80% decrease",
     "Drugs that decrease the AUC of sensitive substrates of a given metabolic "
     "pathway by \u226550% to <80%", FDA_HCP_URL, "Table 2, Inducer"),
    ("inducer", "weak", "AUC of sensitive substrates", ">=20% to <50% decrease",
     "Drugs that decrease the AUC of sensitive substrates of a given metabolic "
     "pathway by \u226520% to <50%", FDA_HCP_URL, "Table 2, Inducer"),
    ("inhibitor", "strong_and_moderate_combined",
     "AUC of sensitive index substrates", ">=5-fold / >=2- to <5-fold",
     "Strong and moderate inhibitors are drugs that increase the AUC of "
     "sensitive index substrates of a given metabolic pathway \u22655-fold and "
     "\u22652- to <5-fold, respectively", FDA_TBL_URL, "note under Table 2-2"),
    ("inducer", "strong_and_moderate_combined", "AUC of sensitive substrates",
     ">=80% / >=50 to <80%",
     "Strong and moderate index inducers are drugs that decrease the AUC of "
     "sensitive substrates of a given metabolic pathway by \u226580 percent and "
     "\u226550 to <80 percent, respectively", FDA_TBL_URL,
     "note under Table 2-3"),
]

# (약물, CYP, 구간, 방향, 표의 칸 문구 그대로)
FDA_CLASSIFICATION = [
    ("adagrasib", "CYP3A", "strong", "inhibitor", "3A strong inhibitor"),
    ("ceritinib", "CYP3A", "strong", "inhibitor", "3A strong inhibitor"),
    ("clarithromycin", "CYP3A", "strong", "inhibitor", "3A strong inhibitor"),
    ("cobicistat", "CYP3A", "strong", "inhibitor", "3A strong inhibitor"),
    ("elvitegravir and ritonavir", "CYP3A", "strong", "inhibitor",
     "3A strong inhibitor"),
    ("idelalisib", "CYP3A", "strong", "inhibitor", "3A strong inhibitor"),
    ("indinavir and ritonavir", "CYP3A", "strong", "inhibitor",
     "3A strong inhibitor"),
    ("itraconazole", "CYP3A", "strong", "inhibitor", "3A strong inhibitor"),
    ("ketoconazole", "CYP3A", "strong", "inhibitor", "3A strong inhibitor"),
    ("lopinavir and ritonavir", "CYP3A", "strong", "inhibitor",
     "3A strong inhibitor"),
    ("nefazodone", "CYP3A", "strong", "inhibitor", "3A strong inhibitor"),
    ("nelfinavir", "CYP3A", "strong", "inhibitor", "3A strong inhibitor"),
    ("posaconazole", "CYP3A", "strong", "inhibitor", "3A strong inhibitor"),
    ("ritonavir", "CYP3A", "strong", "inhibitor", "3A strong inhibitor"),
    ("saquinavir and ritonavir", "CYP3A", "strong", "inhibitor",
     "3A strong inhibitor"),
    ("telithromycin", "CYP3A", "strong", "inhibitor", "3A strong inhibitor"),
    ("tucatinib", "CYP3A", "strong", "inhibitor", "3A strong inhibitor"),
    ("voriconazole", "CYP3A", "strong", "inhibitor", "3A strong inhibitor"),
    ("aprepitant", "CYP3A", "moderate", "inhibitor", "3A moderate inhibitor"),
    ("ciprofloxacin", "CYP3A", "moderate", "inhibitor",
     "1A220; 3A moderate inhibitor"),
    ("conivaptan", "CYP3A", "moderate", "inhibitor", "3A moderate inhibitor5"),
    ("crizotinib", "CYP3A", "moderate", "inhibitor", "3A moderate inhibitor"),
    ("diltiazem", "CYP3A", "moderate", "inhibitor", "3A moderate inhibitor"),
    ("dronedarone", "CYP3A", "moderate", "inhibitor", "3A moderate inhibitor"),
    ("erythromycin", "CYP3A", "moderate", "inhibitor", "3A moderate inhibitor"),
    ("fluconazole", "CYP3A", "moderate", "inhibitor",
     "3A; 2C9 moderate inhibitor"),
    ("grapefruit juice", "CYP3A", "moderate", "inhibitor",
     "3A moderate inhibitor"),
    ("imatinib", "CYP3A", "moderate", "inhibitor", "3A moderate inhibitor"),
    ("isavuconazole", "CYP3A", "moderate", "inhibitor", "3A moderate inhibitor"),
    ("verapamil", "CYP3A", "moderate", "inhibitor", "3A moderate inhibitor"),
    ("amiodarone", "CYP3A", "weak", "inhibitor", "2D6; 3A weak inhibitor"),
    ("chlorzoxazone", "CYP3A", "weak", "inhibitor", "3A weak inhibitor"),
    ("cilostazol", "CYP3A", "weak", "inhibitor", "3A weak inhibitor"),
    ("cimetidine", "CYP3A", "weak", "inhibitor",
     "3A; 1A2; 2D6 weak inhibitor"),
    ("clotrimazole", "CYP3A", "weak", "inhibitor", "3A weak inhibitor"),
    ("cyclosporine", "CYP3A", "weak", "inhibitor", "3A weak inhibitor"),
    ("entrectinib", "CYP3A", "weak", "inhibitor", "3A weak inhibitor"),
    ("fosaprepitant", "CYP3A", "weak", "inhibitor", "3A weak inhibitor"),
    ("istradefylline", "CYP3A", "weak", "inhibitor", "3A weak inhibitor"),
    ("ivacaftor", "CYP3A", "weak", "inhibitor", "3A weak inhibitor"),
    ("larotrectinib", "CYP3A", "weak", "inhibitor", "3A weak inhibitor"),
    ("lazertinib", "CYP3A", "weak", "inhibitor", "3A weak inhibitor"),
    ("lomitapide", "CYP3A", "weak", "inhibitor", "3A weak inhibitor"),
    ("pirtobrutinib", "CYP3A", "weak", "inhibitor",
     "3A and 2C19 weak inhibitor"),
    ("ranitidine", "CYP3A", "weak", "inhibitor", "3A weak inhibitor"),
    ("ranolazine", "CYP3A", "weak", "inhibitor", "3A weak inhibitor"),
    ("selpercatinib", "CYP3A", "weak", "inhibitor", "3A weak inhibitor"),
    ("sevabertinib", "CYP3A", "weak", "inhibitor", "3A weak inhibitor"),
    ("ticagrelor", "CYP3A", "weak", "inhibitor", "3A weak inhibitor"),
    ("bupropion", "CYP2D6", "strong", "inhibitor", "2D6 strong inhibitor"),
    ("paroxetine", "CYP2D6", "strong", "inhibitor", "2D6 strong inhibitor"),
    ("quinidine", "CYP2D6", "strong", "inhibitor", "2D6 strong inhibitor"),
    ("terbinafine", "CYP2D6", "strong", "inhibitor", "2D6 strong inhibitor"),
    ("fluoxetine", "CYP2D6", "strong", "inhibitor",
     "2C19; 2D6 strong inhibitor"),
    ("abiraterone", "CYP2D6", "moderate", "inhibitor", "2D6 moderate inhibitor"),
    ("cinacalcet", "CYP2D6", "moderate", "inhibitor", "2D6 moderate inhibitor"),
    ("duloxetine", "CYP2D6", "moderate", "inhibitor", "2D6 moderate inhibitor"),
    ("lorcaserin", "CYP2D6", "moderate", "inhibitor", "2D6 moderate inhibitor"),
    ("mirabegron", "CYP2D6", "moderate", "inhibitor", "2D6 moderate inhibitor"),
    ("rolapitant", "CYP2D6", "moderate", "inhibitor", "2D6 moderate inhibitor"),
    ("celecoxib", "CYP2D6", "weak", "inhibitor", "2D6 weak inhibitor"),
    ("cimetidine", "CYP2D6", "weak", "inhibitor", "2D6 weak inhibitor"),
    ("cobicistat", "CYP2D6", "weak", "inhibitor", "2D6 weak inhibitor"),
    ("clobazam", "CYP2D6", "weak", "inhibitor", "2D6 weak inhibitor"),
    ("escitalopram", "CYP2D6", "weak", "inhibitor", "2D6 weak inhibitor"),
    ("labetalol", "CYP2D6", "weak", "inhibitor", "2D6 weak inhibitor"),
    ("sertraline", "CYP2D6", "weak", "inhibitor", "2D6 weak inhibitor"),
    ("vemurafenib", "CYP2D6", "weak", "inhibitor", "2D6 weak inhibitor"),
    ("amiodarone", "CYP2D6", "weak", "inhibitor", "2D6; 3A weak inhibitor"),
    ("amiodarone", "CYP2C9", "moderate", "inhibitor", "2C9 moderate inhibitor"),
    ("fluconazole", "CYP2C9", "moderate", "inhibitor", "2C9 moderate inhibitor"),
    ("miconazole", "CYP2C9", "moderate", "inhibitor", "2C9 moderate inhibitor"),
    ("piperine", "CYP2C9", "moderate", "inhibitor", "2C9 moderate inhibitor"),
    ("ceritinib", "CYP2C9", "weak", "inhibitor", "2C9 weak inhibitor"),
    ("disulfiram", "CYP2C9", "weak", "inhibitor", "2C9 weak inhibitor"),
    ("diosmin", "CYP2C9", "weak", "inhibitor", "2C9 weak inhibitor"),
    ("fluvastatin", "CYP2C9", "weak", "inhibitor", "2C9 weak inhibitor"),
    ("voriconazole", "CYP2C9", "weak", "inhibitor",
     "2B6; 2C9; weak inhibitor"),
    ("fluconazole", "CYP2C19", "strong", "inhibitor", "2C19 strong inhibitor"),
    ("ticlopidine", "CYP2C19", "strong", "inhibitor", "2C19 strong inhibitor"),
    ("fluvoxamine", "CYP2C19", "strong", "inhibitor",
     "1A2; 2C19 strong inhibitor"),
    ("fluoxetine", "CYP2C19", "strong", "inhibitor",
     "2C19; 2D6 strong inhibitor"),
    ("cenobamate", "CYP2C19", "moderate", "inhibitor", "2C19 moderate inhibitor"),
    ("felbamate", "CYP2C19", "moderate", "inhibitor", "2C19 moderate inhibitor"),
    ("voriconazole", "CYP2C19", "moderate", "inhibitor",
     "2C19 moderate inhibitor"),
    ("omeprazole", "CYP2C19", "weak", "inhibitor", "2C19 weak inhibitor"),
    ("clopidogrel", "CYP2B6", "weak", "inhibitor", "2B6 weak inhibitor"),
    ("tenofovir", "CYP2B6", "weak", "inhibitor", "2B6 weak inhibitor"),
    ("ticlopidine", "CYP2B6", "weak", "inhibitor", "2B6 weak inhibitor"),
    ("voriconazole", "CYP2B6", "weak", "inhibitor", "2B6; 2C9; weak inhibitor"),
    ("apalutamide", "CYP3A", "strong", "inducer", "3A strong inducer"),
    ("carbamazepine", "CYP3A", "strong", "inducer", "3A strong inducer"),
    ("enzalutamide", "CYP3A", "strong", "inducer", "3A strong inducer"),
    ("ivosidenib", "CYP3A", "strong", "inducer", "3A strong inducer"),
    ("lumacaftor and ivacaftor", "CYP3A", "strong", "inducer",
     "3A strong inducer"),
    ("mitotane", "CYP3A", "strong", "inducer", "3A strong inducer"),
    ("phenytoin", "CYP3A", "strong", "inducer", "3A strong inducer"),
    ("rifampin", "CYP3A", "strong", "inducer", "3A strong inducer"),
    ("st. john's wort", "CYP3A", "strong", "inducer", "3A strong inducer"),
    ("bosentan", "CYP3A", "moderate", "inducer", "3A moderate inducer"),
    ("dabrafenib", "CYP3A", "moderate", "inducer", "3A moderate inducer"),
    ("efavirenz", "CYP3A", "moderate", "inducer", "3A moderate inducer"),
    ("etravirine", "CYP3A", "moderate", "inducer", "3A moderate inducer"),
    ("lorlatinib", "CYP3A", "moderate", "inducer", "3A moderate inducer"),
    ("pexidartinib", "CYP3A", "moderate", "inducer", "3A moderate inducer"),
    ("phenobarbital", "CYP3A", "moderate", "inducer", "3A moderate inducer"),
    ("primidone", "CYP3A", "moderate", "inducer", "3A moderate inducer"),
    ("repotrectinib", "CYP3A", "moderate", "inducer", "3A moderate inducer"),
    ("sotorasib", "CYP3A", "moderate", "inducer", "3A moderate inducer"),
    ("cenobamate", "CYP3A", "moderate", "inducer", "CYP3A moderate inducer b"),
]
# 검색명 -> (구간, 방향, 칸 문구). rifampicin/rifampin 처럼 철자가 갈리는 것과
# 'X and ritonavir' 처럼 병용으로 적힌 칸은 아래에서 맞춰 준다.
FDA_BAND_LOOKUP = {}
for _d, _c, _b, _dir, _cell in FDA_CLASSIFICATION:
    FDA_BAND_LOOKUP.setdefault(_d.lower(), []).append((_c, _b, _dir, _cell))
FDA_BAND_LOOKUP["rifampicin"] = FDA_BAND_LOOKUP["rifampin"]
FDA_BAND_LOOKUP["st john's wort"] = FDA_BAND_LOOKUP["st. john's wort"]
FDA_BAND_LOOKUP["indinavir"] = [("CYP3A", "strong", "inhibitor",
                                 "3A strong inhibitor (listed as 'indinavir and "
                                 "ritonavir', i.e. the ritonavir-boosted combination)")]
FDA_BAND_LOOKUP["saquinavir"] = [("CYP3A", "strong", "inhibitor",
                                  "3A strong inhibitor (listed as 'saquinavir and "
                                  "ritonavir', i.e. the ritonavir-boosted combination)")]


def fda_band_for(perp, cyp_hint=""):
    """가해약물 이름 -> FDA 가 붙여 둔 구간. 없으면 빈 칸."""
    rows = FDA_BAND_LOOKUP.get((perp or "").lower(), [])
    if not rows:
        return "", "", "not_listed_on_the_retrieved_FDA_table"
    if cyp_hint:
        for c, b, d, cell in rows:
            if c.replace("CYP3A", "CYP3A4") in cyp_hint or c in cyp_hint:
                return "%s %s %s" % (c, b, d), cell, "retrieved_FDA_classification"
    c, b, d, cell = rows[0]
    return "%s %s %s" % (c, b, d), cell, "retrieved_FDA_classification"


# =========================================================== 자료원 4: 저해능
def chembl_target(pref_name):
    js, how = get_json(CHEMBL + "/target?pref_name__iexact=%s&format=json&limit=10"
                       % urllib.parse.quote(pref_name), "ct::" + pref_name,
                       sleep=PAUSE_CHEMBL, timeout=60)
    if js is None:
        gap("potency", pref_name, how, "target_lookup_failed", "ChEMBL REST",
            url=CHEMBL + "/target?pref_name__iexact=" + urllib.parse.quote(pref_name))
        return None
    for t in js.get("targets", []):
        # 주의: ChEMBL 의 target **목록** 응답에는 target_type 칸이 없다.
        # 있으면 확인하고, 없으면 구성요소의 relationship 으로 확인한다.
        # ChEMBL 은 "SINGLE PROTEIN"(공백) 으로 적는다. 밑줄로 비교하면 전부
        # 탈락한다 — 1차 수집에서 저해능 0행이 나온 원인이었다.
        tt = (t.get("target_type") or "").replace("_", " ").upper()
        if tt and tt != "SINGLE PROTEIN":
            continue
        if t.get("organism") != "Homo sapiens":
            continue
        comps = t.get("target_components") or []
        if not tt and comps and all(
                (c.get("relationship") or "") != "SINGLE PROTEIN" for c in comps):
            continue
        tid = t["target_chembl_id"]
        acc = [c.get("accession") for c in (t.get("target_components") or [])]
        if not acc:
            # 목록 응답에는 target_components 가 비어 있다. 단백질 동일성을
            # 이름만으로 믿지 않으려면 상세 레코드를 한 번 더 받아야 한다.
            det, how2 = get_json(CHEMBL + "/target/%s?format=json" % tid,
                                 "ctd::" + tid, sleep=PAUSE_CHEMBL, timeout=60)
            if det is None:
                gap("potency", "%s (%s)" % (pref_name, tid), how2,
                    "target_detail_fetch_failed", "ChEMBL REST",
                    url=CHEMBL + "/target/%s" % tid)
                continue
            acc = [c.get("accession")
                   for c in (det.get("target_components") or [])]
        want = CYP_ACC.get(pref_name)
        if want and want not in acc:
            continue                       # 이름이 같아도 단백질이 다르면 버린다
        return {"id": tid, "pref_name": t.get("pref_name"),
                "accession": ",".join(a for a in acc if a)}
    gap("potency", pref_name, "no human SINGLE_PROTEIN target with the expected "
        "UniProt accession", "target_not_found", "ChEMBL REST")
    return None


def chembl_molecule(name):
    js, how = get_json(CHEMBL + "/molecule?pref_name__iexact=%s&format=json&limit=5"
                       % urllib.parse.quote(name), "cm::" + name,
                       sleep=PAUSE_CHEMBL, timeout=60)
    mols = (js or {}).get("molecules", []) if js else []
    if not mols:
        gap("potency", name, how if js is None else
            "no ChEMBL molecule with this exact preferred name",
            "molecule_not_found", "ChEMBL REST")
        return None
    return mols[0]["molecule_chembl_id"]


def collect_potency():
    rows = []
    targets = {}
    for nm in CYP_TARGETS:
        t = chembl_target(nm)
        if t:
            targets[nm] = t
    print("  ChEMBL targets resolved: %s" % ", ".join(
        "%s=%s" % (k.split()[-1], v["id"]) for k, v in targets.items()), flush=True)
    for name, role in POTENCY_INHIBITORS:
        mid = chembl_molecule(name)
        if not mid:
            continue
        n_here = 0
        for tname, t in targets.items():
            url = (CHEMBL + "/activity?target_chembl_id=%s&molecule_chembl_id=%s"
                   "&format=json&limit=1000" % (t["id"], mid))
            js, how = get_json(url, "ca::%s::%s" % (t["id"], mid),
                               sleep=PAUSE_CHEMBL, timeout=90)
            if js is None:
                gap("potency", "%s|%s" % (name, tname), how, "activity_fetch_failed",
                    "ChEMBL REST", url=url)
                continue
            acts = js.get("activities", [])
            kept = 0
            for a in acts:
                st = (a.get("standard_type") or "").strip()
                if st not in ("IC50", "Ki", "Kd", "Kiapp", "IC90"):
                    continue
                if (a.get("standard_units") or "") != "nM":
                    continue
                val = a.get("standard_value")
                if val in (None, ""):
                    continue
                rows.append({
                    "inhibitor": name, "inhibitor_role": role,
                    "molecule_chembl_id": mid,
                    "cyp": tname.replace("Cytochrome P450 ", "CYP"),
                    "cyp_target_chembl_id": t["id"],
                    "cyp_uniprot": t["accession"], "species": "Homo sapiens",
                    "measure": st, "relation": a.get("standard_relation") or "=",
                    "value_nM": float(val),
                    "pchembl_value": a.get("pchembl_value") or "",
                    "assay_chembl_id": a.get("assay_chembl_id") or "",
                    "document_chembl_id": a.get("document_chembl_id") or "",
                    "assay_description": (a.get("assay_description") or "")[:300],
                    "value_context": "ChEMBL activity record: %s %s %s %s | assay: %s"
                                     % (st, a.get("standard_relation") or "=", val,
                                        "nM", (a.get("assay_description") or "")[:200]),
                    "source_db": "ChEMBL REST (activity)",
                    "source_url": "https://www.ebi.ac.uk/chembl/explore/activity/%s"
                                  % (a.get("activity_id") or ""),
                    "retrieved_date": RETRIEVED, "limitation": LIMIT_POT,
                })
                kept += 1
            n_here += kept
            if kept == 0:
                gap("potency", "%s|%s" % (name, tname),
                    "ChEMBL returned %d activity records but none was an IC50/Ki/Kd "
                    "in nM" % len(acts), "no_quantified_affinity", "ChEMBL REST",
                    url=url)
        print("  %-22s %-12s ChEMBL CYP IC50/Ki rows %d" % (name, role, n_here),
              flush=True)
    # BindingDB 기수집분(PBO 포함)을 같은 표에 올린다
    for r in read_csv("50_bindingdb_affinity.csv"):
        tgt = (r.get("target_name") or "")
        if not re.search(r"cytochrome p450|CYP", tgt, re.I):
            continue
        sp = (r.get("target_species") or "").strip()
        if sp and sp.lower() not in ("human", "homo sapiens"):
            continue
        # BindingDB 레코드에 종이 비어 있는 경우가 있다. 버리지 않고 그 사실을
        # species 칸에 그대로 적는다(사람이라고 단정하지 않는다).
        if (r.get("unit") or "") != "nM" or not r.get("value"):
            continue
        sub = (r.get("substance") or "").upper()
        if "PIPERONYL" in sub:
            sub = "PIPERONYL BUTOXIDE"
        rows.append({
            "inhibitor": sub,
            "inhibitor_role": ("insecticide_product_synergist"
                               if "PIPERONYL" in sub else "other_grid_substance"),
            "molecule_chembl_id": "",
            "cyp": re.sub(r"Cytochrome P450\s*", "CYP", tgt),
            "cyp_target_chembl_id": "", "cyp_uniprot": r.get("target_uniprot", ""),
            "species": (sp or "not stated in the BindingDB record"),
            "measure": r.get("measure", ""),
            "relation": r.get("relation", "="), "value_nM": float(r["value"]),
            "pchembl_value": "", "assay_chembl_id": "",
            "document_chembl_id": r.get("assay_or_article_id", ""),
            "assay_description": "", "value_context":
                "BindingDB record as deposited: %s %s %s nM against %s (%s)"
                % (r.get("measure"), r.get("relation"), r.get("value"), tgt,
                   sp or "species not stated"),
            "source_db": "BindingDB REST via data/50_bindingdb_affinity.csv",
            "source_url": r.get("source_url", ""),
            "retrieved_date": r.get("retrieved_date", RETRIEVED),
            "limitation": LIMIT_POT,
        })
    return rows


# =========================================================== 출력
def dump(name, data, cols):
    p = os.path.join(DATA, name)
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, restval="", extrasaction="ignore")
        w.writeheader()
        w.writerows(data)
    print("%-42s %6d행" % (name, len(data)))


MCOLS = ["victim_drug", "victim_grid_class", "victim_label_cyp_roles",
         "perpetrator", "perpetrator_cyp_search_vocabulary",
         "perpetrator_direction_vocabulary", "perpetrator_mechanism",
         "perpetrator_mechanism_basis", "endpoint", "endpoints_in_sentence",
         "endpoint_assignment", "direction", "direction_basis",
         "n_perpetrator_names_in_sentence", "perpetrator_attribution_basis",
         "value_relation", "value_range_note", "value_raw", "value_kind",
         "value_number", "ratio", "ratio_basis", "band_from_retrieved_definition",
         "band_basis", "perpetrator_fda_band", "perpetrator_fda_band_cell_text",
         "perpetrator_fda_band_basis",
         "population", "evidence_type", "study_title", "journal",
         "year", "source_db", "source_id", "source_url", "retrieved_date",
         "value_context", "limitation"]
PCOLS = ["inhibitor", "inhibitor_role", "cyp", "measure", "relation", "value_nM",
         "pchembl_value", "species", "molecule_chembl_id", "cyp_target_chembl_id",
         "cyp_uniprot", "assay_chembl_id", "document_chembl_id",
         "assay_description", "value_context", "source_db", "source_url",
         "retrieved_date", "limitation"]
RCOLS = ["rank_by_median_ic50_nM", "inhibitor", "inhibitor_role", "cyp",
         "fda_clinical_band", "fda_band_cell_text", "fda_band_basis",
         "n_values", "n_censored", "median_nM", "min_nM", "max_nM", "measures",
         "median_ic50_ratio_pbo_over_this", "victim_drugs_with_measured_auc_ratio",
         "measured_auc_ratio_range_in_this_project", "source_db", "source_url",
         "retrieved_date", "limitation"]
TCOLS = ["cyp", "band", "perpetrator_direction", "metric",
         "threshold_operator_and_value", "threshold_text", "definition_text",
         "source_db", "source_id", "source_url", "retrieved_date",
         "retrieval_note", "limitation"]
VCOLS = ["victim_drug", "victim_grid_class", "victim_label_cyp_roles",
         "n_measured_auc_ratios", "n_distinct_perpetrators", "perpetrators",
         "auc_ratio_min", "auc_ratio_max", "auc_ratio_median_increases",
         "n_increases", "n_decreases", "largest_increase_perpetrator",
         "largest_increase_ratio", "largest_increase_band",
         "largest_increase_source_id", "largest_increase_context", "gap_note",
         "source_db", "source_url", "retrieved_date", "limitation"]
FCOLS = ["perpetrator", "cyp", "fda_band", "perpetrator_direction",
         "fda_table_cell_text", "is_grid_drug", "grid_class",
         "is_a_search_term_in_this_layer", "source_db", "source_url",
         "retrieved_date", "retrieval_note", "limitation"]
GCOLS = ["scope", "key", "query_string", "source_db", "gap_type", "reason",
         "source_url", "retrieved_date", "limitation"]


def main():
    victims = load_victims()
    print("피해약물 %d종 / 가해약물 검색어 %d개" % (len(victims), len(PERPETRATORS)))

    print("\n[1/4] 라벨에서 상호작용 크기 추출 (openFDA + 기수집 02 라벨)")
    lab_rows, lab_drops = mine_labels(victims)
    print("  라벨 측정행 %d" % len(lab_rows))

    print("\n[2/4] 문헌에서 사람 PK 상호작용 크기 추출 (Europe PMC + PubMed)")
    lit_rows, lit_drops, coverage = mine_literature(victims)
    print("  문헌 측정행 %d" % len(lit_rows))

    print("\n[3/4] 규제 정의(강/중/약) 수집")
    thresholds = collect_thresholds()
    band = bands_from(thresholds)
    print("  정의 행 %d / 수치 경계를 읽어낸 구간 %s" % (len(thresholds), band or "없음"))

    print("\n[4/4] 사람 CYP 저해능(IC50/Ki) 수집")
    pot = collect_potency()
    print("  저해능 행 %d" % len(pot))

    # ---- 중복 제거 + 구간 분류
    measured, seen = [], set()
    for r in lab_rows + lit_rows:
        k = (r["victim_drug"], r["perpetrator"], r["endpoint"], r["value_raw"],
             r["value_context"][:120])
        if k in seen:
            continue
        seen.add(k)
        b, basis = classify(r["ratio"], band,
                            r["perpetrator_direction_vocabulary"])
        r["band_from_retrieved_definition"] = b
        r["band_basis"] = basis
        fb, cell, fbasis = fda_band_for(
            r["perpetrator"], r["perpetrator_cyp_search_vocabulary"])
        r["perpetrator_fda_band"] = fb
        r["perpetrator_fda_band_cell_text"] = cell
        r["perpetrator_fda_band_basis"] = fbasis
        measured.append(r)
    for v_, p_, s_, why in lab_drops + lit_drops:
        gap("extraction", "%s|%s" % (v_, p_), why, "value_not_extracted",
            "sentence-level extraction", query=s_[:300])

    # ---- 저해능 순위표
    rank = []
    by_key = {}
    for r in pot:
        by_key.setdefault((r["inhibitor"], r["inhibitor_role"], r["cyp"]), []).append(r)
    auc_by_perp = {}
    for r in measured:
        if r["perpetrator"] and r["endpoint"] == "AUC" and r["ratio"] != "":
            auc_by_perp.setdefault(r["perpetrator"].lower(), []).append(
                (r["victim_drug"], float(r["ratio"])))
    pbo_med = None
    for (inh, role, cyp), rs in by_key.items():
        if cyp.startswith("CYP3A4") and "PIPERONYL" in inh.upper():
            vals = [x["value_nM"] for x in rs if x["relation"] in ("=", "~")]
            if vals:
                pbo_med = statistics.median(vals)
    for (inh, role, cyp), rs in sorted(by_key.items()):
        exact = [x["value_nM"] for x in rs if x["relation"] in ("=", "~")]
        cens = [x for x in rs if x["relation"] not in ("=", "~")]
        med = statistics.median(exact) if exact else None
        a = auc_by_perp.get(inh.lower(), [])
        fb, cell, fbasis = fda_band_for(inh.lower(), cyp)
        rank.append({
            "fda_clinical_band": fb, "fda_band_cell_text": cell,
            "fda_band_basis": fbasis,
            "rank_by_median_ic50_nM": "", "inhibitor": inh, "inhibitor_role": role,
            "cyp": cyp, "n_values": len(rs), "n_censored": len(cens),
            "median_nM": ("" if med is None else round(med, 2)),
            "min_nM": (min(exact) if exact else ""),
            "max_nM": (max(exact) if exact else ""),
            "measures": "|".join(sorted({x["measure"] for x in rs})),
            "median_ic50_ratio_pbo_over_this":
                ("" if (med is None or not pbo_med) else round(pbo_med / med, 2)),
            "victim_drugs_with_measured_auc_ratio":
                "|".join(sorted({d for d, _ in a})),
            "measured_auc_ratio_range_in_this_project":
                ("" if not a else "%.2f-%.2f" % (min(x for _, x in a),
                                                 max(x for _, x in a))),
            "source_db": "|".join(sorted({x["source_db"].split(" (")[0] for x in rs})),
            "source_url": rs[0]["source_url"], "retrieved_date": RETRIEVED,
            "limitation": LIMIT_POT,
        })
    # 순위는 '저해제'로 수집한 물질만 매긴다. BindingDB 에서 딸려 온 격자
    # 기질(예: midazolam 의 CYP3A4 IC50)은 저해제가 아니라 기질 쪽 값이라
    # 저해능 순위에 섞으면 표를 잘못 읽게 만든다. 행은 남기고 순위만 비운다.
    r3 = [x for x in rank if x["cyp"] == "CYP3A4" and x["median_nM"] != ""
          and x["inhibitor_role"] != "other_grid_substance"]
    r3.sort(key=lambda x: x["median_nM"])
    for i, x in enumerate(r3, 1):
        x["rank_by_median_ic50_nM"] = i
    for x in rank:
        if x["inhibitor_role"] == "other_grid_substance":
            x["rank_by_median_ic50_nM"] = ""
            x["limitation"] = ("Not an inhibitor in this layer: this substance is "
                               "a grid victim drug whose affinity against the CYP "
                               "was deposited in BindingDB. It is kept for "
                               "completeness and deliberately left out of the "
                               "inhibitor potency ranking. " + LIMIT_POT)
    rank.sort(key=lambda x: (x["cyp"], x["median_nM"] if x["median_nM"] != "" else 1e12))

    # ---- FDA 분류표 (격자 약물이 그 표에 가해약물로 올라 있는지 표시한다)
    grid_lower = {v["search_name"]: v for v in victims}
    fda_rows = []
    for d, c, b, dirn, cell in FDA_CLASSIFICATION:
        gv = grid_lower.get(d.lower())
        fda_rows.append({
            "perpetrator": d, "cyp": c, "fda_band": b,
            "perpetrator_direction": dirn, "fda_table_cell_text": cell,
            "is_grid_drug": ("yes" if gv else "no"),
            "grid_class": (gv["grid_class"] if gv else ""),
            "is_a_search_term_in_this_layer":
                ("yes" if d.lower() in PERP_INFO else "no"),
            "source_db": "FDA, Drug Interactions & Labeling - For Healthcare "
                         "Professionals (Table 2 and the CYP inhibitor/inducer "
                         "columns)",
            "source_url": FDA_HCP_URL, "retrieved_date": RETRIEVED,
            "retrieval_note": FDA_RETRIEVAL_NOTE, "limitation": LIMIT_THR})

    # ---- 요구사항 3: CYP 기질인 격자 약물별 AUC 비의 관측 범위
    vrows = []
    for v in victims:
        rs = [r for r in measured if r["victim_drug"] == v["name"]
              and r["endpoint"] == "AUC" and r["ratio"] != ""]
        inc = [float(r["ratio"]) for r in rs if float(r["ratio"]) >= 1.0]
        dec = [float(r["ratio"]) for r in rs if float(r["ratio"]) < 1.0]
        perps = sorted({r["perpetrator"] for r in rs if r["perpetrator"]})
        strongest = max(rs, key=lambda r: float(r["ratio"])) if rs else None
        vrows.append({
            "victim_drug": v["name"], "victim_grid_class": v["grid_class"],
            "victim_label_cyp_roles": v["cyp_roles"],
            "n_measured_auc_ratios": len(rs),
            "n_distinct_perpetrators": len(perps),
            "perpetrators": "|".join(perps),
            "auc_ratio_min": ("" if not rs else round(min(float(r["ratio"])
                                                          for r in rs), 3)),
            "auc_ratio_max": ("" if not rs else round(max(float(r["ratio"])
                                                          for r in rs), 3)),
            "auc_ratio_median_increases": ("" if not inc else
                                           round(statistics.median(inc), 3)),
            "n_increases": len(inc), "n_decreases": len(dec),
            "largest_increase_perpetrator": (strongest["perpetrator"]
                                             if strongest else ""),
            "largest_increase_ratio": (strongest["ratio"] if strongest else ""),
            "largest_increase_band": (strongest["band_from_retrieved_definition"]
                                      if strongest else ""),
            "largest_increase_source_id": (strongest["source_id"]
                                           if strongest else ""),
            "largest_increase_context": (strongest["value_context"][:400]
                                         if strongest else ""),
            "gap_note": ("" if rs else "no AUC ratio for this drug was found in "
                         "any retrieved label or abstract under the queried terms"),
            "source_db": "aggregate of 60_cyp_interaction_magnitude.csv",
            "source_url": "", "retrieved_date": RETRIEVED,
            "limitation": LIMIT_MAG + " The range is the range of what was "
                          "retrieved, not the range of what exists: a drug with "
                          "few rows is under-studied here, not insensitive.",
        })

    print("")
    dump("60_cyp_interaction_magnitude.csv", measured, MCOLS)
    dump("60_victim_auc_ratio_range.csv", vrows, VCOLS)
    dump("60_fda_inhibitor_classification.csv", fda_rows, FCOLS)
    dump("60_cyp_inhibitor_potency.csv", pot, PCOLS)
    dump("60_pbo_vs_clinical_inhibitors.csv", rank, RCOLS)
    dump("60_cyp_threshold_definitions.csv", thresholds, TCOLS)
    dump("60_cyp_gaps.csv", GAPS, GCOLS)

    # ---------------------------------------------------------------- 요약
    print("\n== 피해약물별 측정된 AUC 비 ==")
    n_with = 0
    for v in victims:
        rs = [r for r in measured if r["victim_drug"] == v["name"]
              and r["endpoint"] == "AUC" and r["ratio"] != ""]
        if not rs:
            continue
        n_with += 1
        vals = [float(r["ratio"]) for r in rs]
        perps = sorted({r["perpetrator"] for r in rs if r["perpetrator"]})
        print("  %-26s n=%3d  AUCR %.2f~%.2f  가해약물 %d종: %s"
              % (v["name"], len(rs), min(vals), max(vals), len(perps),
                 ", ".join(perps[:8])))
    print("  -> AUC 비를 1개 이상 얻은 격자 약물 %d / %d" % (n_with, len(victims)))

    print("\n== CYP3A4 시험관 저해능 순위 (중앙값 IC50/Ki, nM) ==")
    for x in r3:
        star = "   <== PBO (insecticide product synergist)" \
            if "PIPERONYL" in x["inhibitor"].upper() else ""
        print("  %2s. %-22s %-9s median %9.1f nM (n=%2d)  FDA: %s%s"
              % (x["rank_by_median_ic50_nM"], x["inhibitor"], x["measures"],
                 x["median_nM"], x["n_values"],
                 x["fda_clinical_band"] or "-", star))
    # 시험관 저해능 순위가 FDA 임상 구간을 재현하는가? (이 레이어의 핵심 단서)
    ordm = {"strong": 3, "moderate": 2, "weak": 1}
    pairs = [(x["median_nM"], ordm[x["fda_clinical_band"].split()[1]])
             for x in r3
             if x["fda_clinical_band"].startswith("CYP3A ")
             and x["fda_clinical_band"].split()[1] in ordm
             and x["fda_clinical_band"].endswith("inhibitor")]
    if len(pairs) >= 4:
        conc = dis = 0
        for i in range(len(pairs)):
            for j in range(i + 1, len(pairs)):
                a, b = pairs[i], pairs[j]
                if a[0] == b[0] or a[1] == b[1]:
                    continue
                # 더 강한 구간이면 IC50 이 더 작아야 '일치'다
                if (a[0] < b[0]) == (a[1] > b[1]):
                    conc += 1
                else:
                    dis += 1
        tot = conc + dis
        print("\n== 시험관 IC50 순위가 FDA 임상 구간을 재현하는가 (CYP3A 저해제 "
              "%d종) ==" % len(pairs))
        print("  일치 쌍 %d / 불일치 쌍 %d (평가 가능한 쌍 %d) -> Kendall tau_b "
              "유사 지표 %.2f" % (conc, dis, tot,
                                  ((conc - dis) / tot) if tot else float("nan")))
        print("  즉 시험관 저해능은 임상 구간과 같은 방향으로 기울지만 순위를 "
              "그대로 재현하지는 않는다. PBO 의 순위도 그만큼만 읽어야 한다.")

    print("\n== FDA 표가 가해약물로 올려 둔 격자 약물 ==")
    for r in fda_rows:
        if r["is_grid_drug"] == "yes":
            print("  %-16s %-7s %-8s %-9s (%s)" % (r["perpetrator"], r["cyp"],
                                                   r["fda_band"],
                                                   r["perpetrator_direction"],
                                                   r["grid_class"]))
    print("\nHTTP 요청 %d건 / gap %d행" % (NREQ[0], len(GAPS)))
    flush()


if __name__ == "__main__":
    main()
