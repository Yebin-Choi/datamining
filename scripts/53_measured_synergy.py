# -*- coding: utf-8 -*-
"""
S5, 남이 **측정한** 화학물질 상호작용 값만 모은 데이터셋.

왜 이 레이어가 필요한가
  39_synergy_screen 계열은 FAERS 자발보고에서 "상승작용 후보"를 뽑으려 했고,
  자기 대조군에서 실패했다. 자발보고에는 (1) 노출 분모가 없고 (2) A단독 /
  B단독 / A+B / 영모형(null model) 네 팔이 없다. 즉 희귀도를 상호작용으로
  잘못 읽는다. 39d_dedup_screen 이 보여준 대로 최상위 후보는 제조사가 중복
  제출한 11세 환자 증례 1건이었다.
  따라서 이 프로젝트가 **방어 가능하게** 인용할 수 있는 상승작용 숫자는
  네 팔을 실제로 갖춘 연구에서 남이 측정해 둔 값뿐이다.
  47_literature_mixture.csv 는 "그런 논문이 색인되어 있다"까지만 말한다.
  이 레이어는 거기서 한 걸음 더 가서, 검색된 제목/초록/공개전문 안에
  **실제로 적혀 있는 숫자**를 뽑아 행으로 만든다.

무엇을 hit 로 치는가 (정량화된 상호작용 1개 이상)
  Loewe 가성(synergy ratio SR, synergism ratio, combination index CI,
  interaction index), isobologram/등용량선의 가성선 이탈 측정,
  반응표면 모형의 상호작용 항, Bliss 독립/independent action 의 측정된 이탈,
  toxic unit / concentration addition 혼합독성(관측 혼합 LC50 vs 예측),
  model deviation ratio(MDR) 류의 관측/예측 비.
  "상호작용할 수 있다"는 서술만 있고 숫자도 영모형도 없으면 hit 가 아니다.
  버리지 않고 screened_out 으로 사유와 함께 남긴다.

질의 축 네 개
  1. pyrethroid_pbo        : 피레스로이드 + piperonyl butoxide 공력작용.
                             저항성 연구에서 synergism ratio 는 표준 보고값이다.
  2. pyrethroid_mixture    : 피레스로이드끼리, 또는 피레스로이드 + 타 살충제.
                             특히 44_insecticide_combinations.csv 의 동시배합 짝.
  3. cns_depressant        : 오피오이드 + 벤조디아제핀/z-drug/기타 진정제의
                             호흡억제·진정 종점. attempts_log #138 이 "사람
                             등용량선 연구 0건"을 기록했다. 확인 또는 번복하고,
                             동물 연구까지 넓힌다.
  4. pesticide_pharma      : 농약 + 의약품(또는 CYP 기질 약물) 상호작용.
                             교차영역 질문. 거의 없을 것으로 예상하며,
                             잘 질의된 부재도 결과다.

규칙 (이 레이어에서 가장 중요)
  - 숫자는 **검색으로 받아온 텍스트 안에서 실제로 읽은 것만** 적는다.
    제목/초록/우리가 받아온 공개전문(Europe PMC fullTextXML)이 전부다.
    초록으로는 "SR 을 쟀다"까지만 알 수 있고 값은 모르면,
    metric_value 를 비우고 value_source = not_in_retrieved_text 로 둔다.
  - PMID 또는 DOI 가 없는 레코드는 버린다(강의 규칙: 출처 불명 자료 배제).
  - 호스트가 거부하면 우회하지 않는다. access_blocked 로 날짜와 함께 남기고
    넘어간다. 하루짜리 타임아웃은 영구 차단이 아니므로 재시도 권고를 적는다.

추출을 믿지 않기 위해 건 네 겹의 검사 (전부 첫 실행 검수에서 **실제로 걸린** 오류다)
  1. 약어 확인   "95% CI: 4.52" 를 combination index 로, multidrug resistance 의
                 MDR 을 model deviation ratio 로 읽던 것을 막는다. 약어 패턴은
                 그 글 안에 장문 표기가 있을 때만 쓴다.
  2. 숫자 경계   "LD 50 of lambda-cyhalothrin" 의 50 을 synergism ratio 50 으로
                 읽던 것을 막는다. 지표명과 숫자 사이에 다른 숫자가 끼면 버리고,
                 숫자 앞이 LC/LD/EC/ED/IC/KT/P4/CYP 면 버린다.
  3. 짝 검증     한 초록에 두 이름이 같이 나온다는 것은 함께 시험되었다는 뜻이
                 아니다. PMID 2993847 은 PBO 가 bicycloorthocarboxylate 경련제를
                 10배 증강한 연구인데 phenobarbital 이 다른 문장에 따로 언급되어
                 "PBO + phenobarbital SR 10" 이라는 없는 조합이 만들어졌었다.
                 조합을 말하는 문구/한 문장 안의 동시 등장/제목만 인정하고,
                 나머지는 53_synergy_pair_rejected.csv 로 사유와 함께 옮긴다.
                 공력작용 비율은 "어느 공력제로 쟀는가"가 값의 뜻이므로,
                 숫자에 가장 가까운 공력제를 짝의 한쪽으로 고정한다.
  4. 종 확인     "human" 한 단어는 "human health" 에도 나온다. 사람 연구를 뜻하는
                 표현만 사람으로 받고, 투여경로(복강/피하/국소)와 어긋나면
                 사람 라벨을 버린다. PMID 2993847 이 복강투여인데 human 으로
                 적혔던 것이 이 검사로 mouse 가 되었다.

출력 data/53_measured_synergy.csv              (측정값 1개 = 1행)
     data/53_synergy_literature_screened.csv   (질의가 돌려준 전부 + 채택/탈락 사유)
     data/53_synergy_coverage.csv              (질의별 검색폭과 전환율)
     data/53_measured_synergy_gaps.csv         (0건/거부/값추출 실패/짝 미검증)
     data/53_synergy_pair_rejected.csv         (값은 읽혔으나 짝이 검증 안 된 행)
캐시 data/_cache_layer53.json

남는 한계 (보고서가 반드시 같이 적어야 한다)
  한 논문이 여러 계통·여러 값을 보고할 때, 어느 값이 어느 짝의 것인지는
  문맥 근접으로 정한다. 근접은 정답이 아니다. 그래서 모든 행이
  metric_value_context 로 원문 문장을 달고 다닌다. 숫자를 인용하기 전에
  그 문장을 읽어야 한다.
"""
import csv
import io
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
CACHE = os.path.join(DATA, "_cache_layer53.json")
RETRIEVED = time.strftime("%Y-%m-%d")

EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest"
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
TOOL = "dswu-datamining-final"
UA = "datamining-coursework/1.0 (python-urllib)"
PAUSE_NCBI = 0.40
PAUSE_EPMC = 0.50
PER_QUERY = 50
MAX_FULLTEXT = 90          # 초록에 값이 없던 공개전문 후보 중 본문까지 받을 상한

LIMIT_ROW = (
    "The interaction value is as reported by the cited study, under that study's "
    "own design, species, route and ratio; it is not a value this project measured "
    "and does not transfer to human co-exposure. Values were read out of retrieved "
    "title/abstract/open-access full text by pattern matching, so the matched "
    "number may be one of several reported in the paper; metric_value_context "
    "preserves the surrounding sentence so a reader can check the extraction."
)
LIMIT_SCREEN = (
    "A screened row records only that a query returned this article and why it was "
    "kept or dropped. Keep/drop was decided from retrieved text, so a paper that "
    "measured an interaction but did not say so in its abstract is dropped as "
    "no_quantified_interaction_in_retrieved_text, which is a retrieval limit, "
    "not a statement about the paper."
)
LIMIT_COV = (
    "Hit count measures literature volume for the terms chosen, not effect size "
    "and not agreement between studies. n_measured_rows counts extracted values, "
    "and one paper can yield several rows."
)

cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
NREQ = [0]
BLOCKED = []


# =========================================================== 물질 사전
# 44_insecticide_identity.csv / 01d_identity_all32.csv 에서 읽는다.
# (이름을 코드에 박지 않고 파일에서 가져와야 레이어가 입력과 일치한다.)
def read_csv(name):
    p = os.path.join(DATA, name)
    if not os.path.exists(p):
        return []
    return list(csv.DictReader(io.open(p, encoding="utf-8-sig")))


def build_lexicon():
    lex = {}          # 소문자 검색어 -> 정규 물질명

    def add(term, canon):
        t = term.strip().lower()
        if len(t) >= 3:
            lex.setdefault(t, canon)

    for r in read_csv("44_insecticide_identity.csv"):
        ing = (r.get("ingredient") or "").strip()
        if not ing:
            continue
        canon = ing
        add(ing, canon)
        # "Piperonyl butoxide (PBO)" 같은 괄호 표기를 풀어 준다
        base = re.sub(r"\s*\(.*?\)", "", ing).strip()
        add(base, canon)
        m = re.search(r"\((.*?)\)", ing)
        if m:
            add(m.group(1), canon)
        # 접두 이성질체 표기를 뗀 꼴도 본문에서는 흔하다. 다만 "cypermethrin"
        # 같은 맨 이름을 "Zeta-Cypermethrin" 으로 단정하면 거짓 동정이 된다.
        # 이성질체가 명시되지 않은 형태는 중립 이름으로 둔다.
        bare = re.sub(r"^(alpha|beta|gamma|delta|zeta|lambda|theta|tau|d|cis|trans)[- ]",
                      "", base, flags=re.I)
        if bare and bare.lower() != base.lower():
            add(bare, "%s (isomer not specified in text)" % bare.capitalize())
    for r in read_csv("01d_identity_all32.csv"):
        nm = (r.get("requested_name") or "").strip()
        inn = (r.get("name_inn") or "").strip()
        if not nm:
            continue
        canon = (inn or nm).strip().title()
        add(nm, canon)
        if inn:
            add(inn, canon)
    # 질의에서 직접 물은, 파일 밖의 비교 대상(선행 기록 확인용)
    for extra in ["propofol", "sevoflurane", "isoflurane", "remifentanil",
                  "sufentanil", "alfentanil", "ketamine", "dexmedetomidine",
                  "xylazine", "ethanol", "gabapentin", "pregabalin",
                  "buprenorphine", "butorphanol", "tramadol", "oxycodone",
                  "zopiclone", "zaleplon", "eszopiclone", "thiopental",
                  "chlorpyrifos", "imidacloprid", "thiamethoxam", "fipronil",
                  "malathion", "diazinon", "dichlorvos", "abamectin",
                  "spinosad", "chlorfenapyr", "indoxacarb", "bendiocarb",
                  "propoxur", "carbaryl", "temephos", "s-methoprene",
                  "diethyl maleate", "triphenyl phosphate", "pyriproxyfen",
                  "essential oil", "thymol", "carvacrol", "eugenol",
                  "ddt", "dieldrin", "verapamil", "ketoconazole",
                  "clarithromycin", "cimetidine", "quinidine"]:
        add(extra, extra.title())
    # 저항성 문헌에서 공력제는 거의 항상 약어로 쓰인다. 약어를 못 읽으면
    # "synergism ratio 16.2" 의 상대가 TPP 인 것을 놓치고 옆 살충제를 짝으로
    # 잘못 붙이게 된다.
    for ab, canon in SYNERGIST_ALIASES.items():
        add(ab, canon)
    return lex


# 공력제(그 자체로는 거의 독성이 없고 상대의 해독대사를 막는 물질).
SYNERGIST_ALIASES = {
    "pbo": "Piperonyl butoxide (PBO)",
    "piperonyl butoxide": "Piperonyl butoxide (PBO)",
    "dem": "Diethyl maleate (DEM)",
    "diethyl maleate": "Diethyl maleate (DEM)",
    "def": "S,S,S-tributyl phosphorotrithioate (DEF)",
    "tpp": "Triphenyl phosphate (TPP)",
    "triphenyl phosphate": "Triphenyl phosphate (TPP)",
    "triphenylphosphate": "Triphenyl phosphate (TPP)",
    "sesamex": "Sesamex",
    "verbutin": "Verbutin",
}
SYNERGIST_CANON = set(SYNERGIST_ALIASES.values())
SYN_METRICS = {"synergism ratio", "SR", "potentiation ratio",
               "co-toxicity coefficient"}


LEX = build_lexicon()
LEX_TERMS = sorted(LEX, key=len, reverse=True)


def base_name(canon):
    """이성질체 접두/괄호 주석을 떼어 같은 화합물인지 본다.
    d-Phenothrin 과 'Phenothrin (isomer not specified in text)' 은 한 물질이다.
    이걸 구분하지 않으면 같은 물질이 자기 자신과 '짝'을 이룬다."""
    b = re.sub(r"\s*\(.*?\)", "", canon or "").strip().lower()
    b = re.sub(r"^(alpha|beta|gamma|delta|zeta|lambda|theta|tau|d|s|cis|trans)[- ]",
               "", b)
    return b


def is_synergist(canon):
    return base_name(canon) in {base_name(c) for c in SYNERGIST_CANON}


def detect_substances_pos(text):
    """물질명과 그 위치를 함께 돌려준다(가장 가까운 공력제를 고르기 위해)."""
    low = " " + re.sub(r"\s+", " ", text.lower()) + " "
    hits = []
    for t in LEX_TERMS:
        start = 0
        while True:
            pos = low.find(t, start)
            if pos < 0:
                break
            start = pos + 1
            if low[pos - 1].isalnum() or (pos + len(t) < len(low)
                                          and low[pos + len(t)].isalnum()):
                continue
            hits.append((pos, LEX[t]))
    return sorted(hits)


def detect_substances(text):
    """텍스트에 실제로 나오는 물질명을 등장 순서대로 돌려준다."""
    low = " " + re.sub(r"\s+", " ", text.lower()) + " "
    found = []
    for t in LEX_TERMS:
        pos = low.find(t)
        if pos < 0:
            continue
        # 단어 경계를 대충이라도 지킨다(permethrin 안의 methrin 같은 오인 방지)
        if low[pos - 1].isalnum() or (pos + len(t) < len(low)
                                      and low[pos + len(t)].isalnum()):
            continue
        canon = LEX[t]
        if all(base_name(canon) != base_name(c) for _, c in found):
            found.append((pos, canon))
    found.sort()
    # 같은 화합물의 이성질체 표기가 둘 다 잡혔다면 구체적인 쪽만 남긴다.
    out = []
    for pos, c in found:
        dup = [i for i, (_, o) in enumerate(out) if base_name(o) == base_name(c)]
        if dup:
            if "isomer not specified" in out[dup[0]][1] and "isomer not specified" not in c:
                out[dup[0]] = (pos, c)
            continue
        out.append((pos, c))
    return [c for _, c in out]


# =========================================================== 지표 추출
NUM = r"(?<![A-Za-z0-9.])(\d{1,4}(?:[.,]\d{1,4})?)"
# (metric_name, interaction_model, 정규식, requires)
#   requires = 그 약어가 이 글에서 정말 그 뜻인지 확인하는 장문 표기.
#   이 장치가 없으면 "95% CI: 4.52"(신뢰구간)가 combination index 로,
#   "MDR"(multidrug resistance)이 model deviation ratio 로 잘못 들어온다.
#   첫 실행 검수에서 CI 행 20개 중 13개가 신뢰구간이었다. 그래서 넣었다.
METRIC_PATTERNS = [
    ("synergism ratio", "Loewe additivity (synergism/synergy ratio)",
     r"(?:synergis[mt]\s*ratio|synergy\s*ratio|synergistic\s*ratio|ratio\s+of\s+synergism)"
     r"[^.;0-9]{0,28}?(?:was|were|of|=|:|reached|up\s+to|ranged\s+from)?\s*" + NUM, None),
    ("synergism ratio", "Loewe additivity (synergism/synergy ratio)",
     NUM + r"[-\s]?fold\s+(?:synergis\w+|potentiation)", None),
    ("SR", "Loewe additivity (synergism/synergy ratio)",
     r"\bSRs?\b\s*(?:=|of|was|were|:)\s*" + NUM, r"synergis\w+|synergy"),
    ("combination index", "Loewe additivity (combination index, Chou-Talalay)",
     r"combination\s+index(?:\s*\(CI\))?[^.;0-9]{0,28}?(?:was|were|of|=|:|values?)?\s*"
     + NUM, None),
    ("combination index", "Loewe additivity (combination index, Chou-Talalay)",
     r"\bCI\s*(?:value)?s?\s*(?:=|of|was|were|:)\s*" + NUM,
     r"combination\s+index|chou-?talalay"),
    ("interaction index", "Loewe additivity (interaction index)",
     r"interaction\s+index[^.;0-9]{0,28}?(?:was|were|of|=|:)?\s*" + NUM, None),
    ("co-toxicity coefficient", "Sun-Johnson co-toxicity coefficient",
     r"(?:co-?toxicity\s+(?:coefficient|factor|index))"
     r"[^.;0-9]{0,28}?(?:was|were|of|=|:)?\s*" + NUM, None),
    ("model deviation ratio", "observed vs predicted mixture toxicity (MDR)",
     r"model\s+deviation\s+ratio[^.;0-9]{0,28}?(?:was|were|of|=|:)?\s*" + NUM, None),
    ("model deviation ratio", "observed vs predicted mixture toxicity (MDR)",
     r"\bMDRs?\b[^.;0-9]{0,28}?(?:was|were|of|=|:|>|<)?\s*" + NUM,
     r"model\s+deviation\s+ratio"),
    ("toxic unit sum", "concentration addition / toxic units",
     r"(?:sum\s+of\s+toxic\s+units|toxic\s+unit\s+sum|\bTU\s*sum|\bsigma\s*TU)"
     r"[^.;0-9]{0,28}?(?:was|were|of|=|:)?\s*" + NUM, r"toxic\s+units?"),
    ("interaction coefficient", "isobolographic analysis",
     r"interaction\s+coefficient[^.;0-9]{0,28}?(?:was|were|of|=|:)?\s*" + NUM, None),
    ("potentiation ratio", "measured potentiation ratio",
     r"potentiation\s+ratio[^.;0-9]{0,28}?(?:was|were|of|=|:)?\s*" + NUM, None),
    ("synergy score", "measured synergy score",
     r"synergy\s+scores?[^.;0-9]{0,28}?(?:was|were|of|=|:)?\s*" + NUM, None),
]

# 숫자 바로 앞이 신뢰구간 표기이면 지표값이 아니다.
CI_NOISE = re.compile(r"(?:8[05]|9[05]|99)\s*%\s*(?:confidence|CI)?|confidence\s+interval",
                      re.I)

# 논문이 "정량 상호작용을 했다"고 말하는 표지. 숫자가 안 잡혀도 후보로 남긴다.
MODEL_MARKERS = [
    ("Loewe additivity (synergism/synergy ratio)",
     r"synergis[mt]\s*ratio|synergy\s*ratio|synergistic\s*ratio|\bSRs?\b"),
    ("Loewe additivity (combination index, Chou-Talalay)",
     r"combination\s+index|chou-?talalay|\bCI\s*values?\b"),
    ("isobolographic analysis",
     r"isobolograph\w*|isobologram\w*|isobolar|interaction\s+index"),
    ("response-surface model with interaction term",
     r"response[- ]surface\s+(?:model|method|analys|approach)|greco\s+model"),
    ("Bliss independence / independent action",
     r"bliss\s+independen\w+|independent\s+action|bliss\s+criterion"),
    ("concentration addition / toxic units",
     r"concentration\s+addition|dose\s+addition|toxic\s+units?\b|\bTU\b"),
    # "MDR" 하나만으로는 multidrug resistance 와 구분되지 않으므로 장문만 받는다.
    ("observed vs predicted mixture toxicity (MDR)",
     r"model\s+deviation\s+ratio|observed[^.;]{0,30}predicted\s+(?:LC|EC|LD|ED)"),
    ("Sun-Johnson co-toxicity coefficient",
     r"co-?toxicity\s+(?:coefficient|factor|index)"),
    ("measured potentiation ratio",
     r"potentiation\s+ratio|synergy\s+scores?"),
]

# 숫자도 영모형도 없이 "상호작용한다"고만 말하는 글. 탈락시키되 사유를 남긴다.
VAGUE = re.compile(r"may\s+(?:interact|potentiate|enhance)|interact\w*\s+with|"
                   r"potentiat\w+|enhanc\w+\s+toxicity|synergis\w+", re.I)

SYN = re.compile(r"synergis\w+|synergy|potentiat\w+|greater\s+than\s+additive|"
                 r"supra-?additiv\w+|more\s+than\s+additive", re.I)
ANT = re.compile(r"antagonis\w+|sub-?additiv\w+|less\s+than\s+additive|"
                 r"infra-?additiv\w+", re.I)
ADD = re.compile(r"\badditiv\w+|additivity|no\s+(?:significant\s+)?interaction|"
                 r"simple\s+addition", re.I)

# "PBO failed to synergize diazinon" 처럼 부정문이 섞이면, 글에 synergis- 라는
# 글자가 있다고 해서 그 짝이 상승작용이라고 적으면 안 된다.
NEG_SYN = re.compile(r"(?:fail\w*\s+to|did\s+not|does\s+not|was\s+not|were\s+not|"
                     r"no\s+significant|not\s+significantly|lack\w*\s+of|without|"
                     r"\bno\b)\s+\w{0,12}\s*(?:synergi\w*|potentiat\w*)", re.I)


# 저자가 "상승 경향(P > 0.05)" 이라고 쓴 것을 상승작용으로 적으면 안 된다.
# PMID 2375515 가 그렇다. 진정 작용은 상호작용계수 1.56 에 **P greater than
# 0.05** 이고 저자 자신이 "tendency for synergism" 이라고 썼다. 같은 논문의
# 수면 작용은 3.70 에 P less than 0.0001 로 "highly synergistic" 이다.
# 한 논문 안에서 한 종점은 유의하고 다른 종점은 아닌데, 둘 다 synergy 로
# 적으면 유의하지 않은 쪽이 근거처럼 읽힌다.
NONSIG = re.compile(
    r"(?:P|p)\s*(?:>|greater\s+than)\s*0?\.0?5"          # P > 0.05
    r"|tendency\s+(?:for|toward\w*)\s+(?:synergi|potentiat)", re.I)


def soften_if_nonsignificant(interp, basis, ctx):
    """맥락이 비유의를 말하면 방향을 낮춘다. 근거에 이유를 남긴다."""
    if interp in ("synergy", "antagonism") and NONSIG.search(ctx or ""):
        return ("trend_not_significant",
                (basis or "") + " | downgraded: the source sentence reports this "
                "as a non-significant trend (P > 0.05 or \"tendency\"), so it is "
                "not recorded as a demonstrated interaction")
    return interp, basis



def direction_from_text(t):
    """본문 단어만으로 방향을 정한다. 부정문이 끼면 정하지 않는다."""
    if NEG_SYN.search(t):
        return ("not_stated",
                "retrieved text both uses and negates synergism wording (e.g. "
                "\"failed to synergize\"), so a direction was not assigned; read "
                "metric_value_context before citing this row")
    if SYN.search(t) and not ANT.search(t):
        return "synergy", "stated_in_text (direction only, no number)"
    if ANT.search(t) and not SYN.search(t):
        return "antagonism", "stated_in_text (direction only, no number)"
    if ADD.search(t):
        return "additivity", "stated_in_text (direction only, no number)"
    return "not_stated", "no direction wording found in retrieved text"


RATIO = re.compile(r"\b(\d{1,3}(?:\.\d{1,3})?)\s*:\s*(\d{1,3}(?:\.\d{1,3})?)"
                   r"(?:\s*:\s*\d{1,3}(?:\.\d{1,3})?)?\b")

ENDPOINTS = [
    (r"respiratory\s+depress\w+|respiratory\s+rate|apnoea|apnea|"
     r"minute\s+ventilation|ventilatory\s+depress\w+|hypox\w+", "respiratory depression"),
    (r"antinocicept\w+|analgesi\w+|tail[- ]flick|hot[- ]plate|"
     r"paw\s+withdrawal|writhing", "antinociception / analgesia"),
    (r"sedation|sedative|loss\s+of\s+righting|hypnos\w+|"
     r"sleep\s+time|anaesthe\w+|anesthe\w+", "sedation / hypnosis"),
    (r"knockdown|\bKD?T\b|\bKT50\b|\bKT95\b", "knockdown"),
    (r"mortality|lethal\w*|\bLD\s?50\b|\bLC\s?50\b|\bLD50\b|\bLC50\b",
     "mortality (lethal dose/concentration)"),
    (r"cytotox\w+|cell\s+viabilit\w+|\bIC\s?50\b|\bEC\s?50\b",
     "in vitro cytotoxicity / viability"),
    (r"acetylcholinesterase|cholinesterase\s+inhibition", "cholinesterase inhibition"),
    (r"growth\s+inhibition|immobili[sz]ation|immobility|reproduct\w+",
     "growth / immobilisation"),
]

SPECIES = [
    # "human" 한 단어는 "human health", "human cell line" 처럼 연구 대상이 사람이
    # 아닌 글에도 흔하다. 사람 연구를 뜻하는 표현만 받는다.
    (r"\bpatients?\b|\bvolunteers?\b|healthy\s+subjects?|human\s+subjects?|"
     r"\bin\s+humans?\b|human\s+participants?", "human"),
    (r"\bmice\b|\bmouse\b|murine", "mouse"),
    (r"\brats?\b|\bwistar\b|sprague", "rat"),
    (r"house\s?fl(?:y|ies)|musca\s+domestica", "housefly (Musca domestica)"),
    (r"aedes|anopheles|culex|mosquito\w*", "mosquito"),
    (r"blattella|cockroach\w*|periplaneta", "cockroach"),
    (r"apis\s+mellifera|honey\s?bee|bumble\s?bee|bombus|osmia\b|\bbees\b",
     "bee (Apis/Bombus/Osmia)"),
    (r"plutella|spodoptera|helicoverpa|aphis|myzus|bemisia|tribolium|"
     r"drosophila|cimex|bed\s?bug", "other insect"),
    (r"daphnia|zebrafish|danio|fish\b|algae|aliivibrio|vibrio\s+fischeri",
     "aquatic test organism"),
    (r"\bdog\b|\bbeagle\b|\bswine\b|\bpig\b|\bmonkey\b|macaque", "other mammal"),
]

ROUTES = [
    (r"topical\s+(?:application|dose|treat)", "topical"),
    (r"intravenous|\bi\.?v\.?\b", "intravenous"),
    (r"intraperitoneal|\bi\.?p\.?\b", "intraperitoneal"),
    (r"subcutaneous|\bs\.?c\.?\b", "subcutaneous"),
    (r"\boral\b|gavage|\bp\.?o\.?\b|dietary|diet\b", "oral / dietary"),
    (r"inhalation|aerosol|vapou?r|fumigan\w+", "inhalation / vapour"),
    (r"intrathecal", "intrathecal"),
    (r"in\s+vitro|cell\s+culture|microsom\w+", "in vitro"),
    (r"residual\s+(?:film|contact)|contact\s+bioassay|immersion|leaf\s+dip",
     "contact bioassay"),
]


def first_match(table, text):
    for pat, lab in table:
        if re.search(pat, text, re.I):
            return lab
    return ""


def all_matches(table, text):
    return [lab for pat, lab in table if re.search(pat, text, re.I)]


# ---------------------------------------------------------- 짝 검증
# 왜 필요한가: 한 초록 안에 두 물질 이름이 같이 나온다는 것은 그 둘이 함께
# 시험되었다는 뜻이 아니다. 실제 사례 - PMID 2993847 은 PBO 가
# bicycloorthocarboxylate 경련제를 10배 증강한 연구인데, 초록에 다른 GABA-A
# 리간드로 phenobarbital 이 따로 언급된다. 단순 동시언급을 짝으로 읽으면
# "PBO + phenobarbital, synergism ratio 10" 이라는 없는 조합이 생긴다.
# 그래서 조합을 **말하는 문구** 안에서 두 이름이 붙어 있을 때만 짝으로 인정한다.
JOINER = (r"(?:\s*(?:\+|/|&)\s*|\s+(?:plus|with|and|or)\s+|\s*,\s*)")
COMBO_CUES = (r"(?:combination|combined|mixture|mixtures|co-?applied|co-?treat\w*|"
              r"co-?exposure|co-?administ\w*|pretreat\w*|synergi[sz]\w*|"
              r"together\s+with|in\s+combination\s+with|admixture|binary)")


def _name_alts(canon):
    """정규명 하나에 대해 본문에서 쓰일 법한 표기들(사전에 등록된 것만)."""
    alts = {t for t, c in LEX.items() if c == canon}
    return sorted(alts, key=len, reverse=True)


def pair_evidence(text, a, b, title=""):
    """두 물질이 '함께 시험된 조합'이라는 근거를 텍스트에서 찾는다."""
    if not a and not b:
        return "no_project_substance_detected", (
            "no substance from the project lexicon (44_insecticide_identity.csv, "
            "01d_identity_all32.csv and the named comparators) was found in the "
            "retrieved text, so the measured value cannot be attached to a pair")
    if not a or not b:
        return "single_substance_only", ("only one substance from the project "
                                         "lexicon was detected in retrieved text")
    if base_name(a) == base_name(b):
        return "single_substance_only", ("the two detected names are isomer "
                                         "spellings of one compound, not a pair")
    flat = re.sub(r"\s+", " ", text)
    A = "|".join(re.escape(t) for t in _name_alts(a)) or re.escape(a)
    B = "|".join(re.escape(t) for t in _name_alts(b)) or re.escape(b)
    # 1) "A + B", "A with B", "A and B" 가 조합 단서와 함께 가까이 있는 경우
    for x, y in ((A, B), (B, A)):
        if re.search(r"(?:%s)\s*\(?(?:%s)?\)?\s*(?:%s)(?:%s)" % (x, JOINER, JOINER, y),
                     flat, re.I):
            win = r"(?:%s)%s(?:%s)" % (x, JOINER, y)
            m = re.search(win, flat, re.I)
            if m:
                around = flat[max(0, m.start() - 120):m.end() + 120]
                if re.search(COMBO_CUES, around, re.I):
                    return ("joined_pair_with_combination_cue",
                            "the two names appear joined (\"%s\") inside a sentence "
                            "that names a combination/mixture/synergism"
                            % m.group(0)[:80])
    # 2) "A synergized B", "pretreatment with A ... B", "B synergism by A"
    for x, y in ((A, B), (B, A)):
        m = re.search(r"(?:%s)[^.;]{0,90}?%s[^.;]{0,40}?(?:%s)" % (x, COMBO_CUES, y),
                      flat, re.I)
        if m:
            return ("combination_verb_links_the_two",
                    "retrieved text links them with a combination verb: \"%s\""
                    % re.sub(r"\s+", " ", m.group(0))[:140])
    # 2.5) 한 문장 안에 두 이름이 같이 있고, 그 문장이 영모형/조합 용어를 쓴다면
    #      그 문장이 곧 시험된 조합의 서술이다. 문장 경계를 지키는 것이 핵심이다 -
    #      PMID 2993847 은 PBO 와 phenobarbital 이 서로 다른 문장에 있어 걸리지
    #      않고, PMID 2826762 는 "dose-addition of deltamethrin ... with
    #      chlordiazepoxide" 가 한 문장이라 걸린다.
    for sent in re.split(r"(?<=[.;])\s+", flat):
        if (re.search(A, sent, re.I) and re.search(B, sent, re.I)
                and re.search(COMBO_CUES + r"|dose[-\s]?addition|concentration[-\s]"
                              r"?addition|additivity|isobol\w+|independent\s+action",
                              sent, re.I)):
            return ("same_sentence_with_model_term",
                    "one sentence names both substances and the interaction model: "
                    "\"%s\"" % sent[:180])
    # 3) 제목에 둘 다 있으면 그 논문의 주제가 그 짝이다
    head = re.sub(r"\s+", " ", title) if title else flat[:220]
    if re.search(A, head, re.I) and re.search(B, head, re.I):
        return ("both_named_in_title",
                "both substances appear in the article title")
    # 4) 제목이 이 논문을 혼합물 연구라고 말하고, 글 전체에서 우리 사전의 물질이
    #    딱 둘만 잡혔다면 그 둘이 그 혼합물일 수밖에 없다. 근거 등급은 가장 낮다.
    #    (물질이 셋 이상 나오는 글에는 적용하지 않는다. PMID 2993847 처럼 PBO 가
    #     여러 화합물과 한 초록에 같이 있는 경우를 다시 들이지 않기 위해서다.)
    if (re.search(r"mixture|combination|co-?formulat\w+|synergis\w+", head, re.I)
            and len(detect_substances(flat)) == 2):
        return ("two_substances_in_a_mixture_study",
                "the title calls the study a mixture/combination/synergism study and "
                "exactly two substances from the project lexicon occur in the whole "
                "retrieved text, so they are that mixture; weakest accepted grade")
    return ("co_mention_only",
            "both names occur in the retrieved text but nothing links them as a "
            "tested combination; co-occurrence in an abstract is not a tested pair")


# 채택 가능한 짝 근거. single_substance_only 는 "우리 사전이 상대 물질을 모른다"는
# 뜻이지 "짝이 틀렸다"는 뜻이 아니므로 남기되 표시한다. 반대로 co_mention_only 는
# 없는 조합을 만들어 내는 쪽이므로 본 파일에서 빼고 사유와 함께 따로 보관한다.
PAIR_OK = {"joined_pair_with_combination_cue", "combination_verb_links_the_two",
           "same_sentence_with_model_term",
           "both_named_in_title", "two_substances_in_a_mixture_study",
           "single_substance_only"}

# 사람이라고 적기 어려운 투여경로/모형. species 와 충돌하면 사람 라벨을 버린다.
NONHUMAN_ROUTE = {"intraperitoneal", "subcutaneous", "intrathecal", "topical",
                  "contact bioassay", "inhalation / vapour"}


def resolve_species(text, route):
    """사람 용어 하나가 보였다고 사람 연구로 적지 않는다."""
    cands = all_matches(SPECIES, text)
    if not cands:
        return "", "no species term found in retrieved text"
    nonhuman = [c for c in cands if c != "human"]
    if "human" in cands and nonhuman:
        return (nonhuman[0],
                "retrieved text names human terms and %s; the non-human model was "
                "taken because an experimental organism is named "
                "(species_candidates keeps both)" % nonhuman[0])
    if cands == ["human"] and route in NONHUMAN_ROUTE:
        return ("not_stated (human wording contradicted by route)",
                "only human wording was found, but the route is %s, which is not a "
                "human study route; species left unresolved rather than guessed"
                % route)
    return cands[0], "single species term in retrieved text"


def interpret(ctx, metric, value, op="="):
    # 값이 경계값(">1.25", "up to 7.2")이면 그 숫자만으로 방향을 정할 수 없다.
    if op not in ("=", ""):
        if SYN.search(ctx) and not ANT.search(ctx):
            return "synergy", "stated_in_text"
        if ANT.search(ctx) and not SYN.search(ctx):
            return "antagonism", "stated_in_text"
        return "not_stated", ("metric_value is a reported bound (%s), so the "
                              "direction cannot be read off the number, and the "
                              "surrounding text does not state it" % op)
    return _interpret(ctx, metric, value)


def _interpret(ctx, metric, value):
    """해석은 본문 단어를 우선하고, 없을 때만 지표의 관례적 임계를 쓴다."""
    if NEG_SYN.search(ctx):
        return ("not_stated",
                "the metric's own context negates synergism wording, so no "
                "direction was assigned from the text")
    if SYN.search(ctx) and not ANT.search(ctx):
        return "synergy", "stated_in_text"
    if ANT.search(ctx) and not SYN.search(ctx):
        return "antagonism", "stated_in_text"
    if ADD.search(ctx) and not SYN.search(ctx) and not ANT.search(ctx):
        return "additivity", "stated_in_text"
    if value:
        try:
            v = float(str(value).replace(",", "."))
        except ValueError:
            return "not_stated", ""
        if metric in ("combination index", "interaction index", "toxic unit sum"):
            if v < 0.9:
                return "synergy", "threshold_on_metric (CI/II/TU < 0.9)"
            if v > 1.1:
                return "antagonism", "threshold_on_metric (CI/II/TU > 1.1)"
            return "additivity", "threshold_on_metric (0.9-1.1)"
        if metric in ("synergism ratio", "SR", "potentiation ratio",
                      "model deviation ratio", "synergy score"):
            if v > 1.1:
                return "synergy", "threshold_on_metric (ratio > 1.1)"
            if v < 0.9:
                return "antagonism", "threshold_on_metric (ratio < 0.9)"
            return "additivity", "threshold_on_metric (0.9-1.1)"
        if metric == "co-toxicity coefficient":
            if v > 120:
                return "synergy", "threshold_on_metric (CTC > 120)"
            if v < 80:
                return "antagonism", "threshold_on_metric (CTC < 80)"
            return "additivity", "threshold_on_metric (80-120)"
    return "not_stated", ""


FOURARM = re.compile(
    r"(alone|individual\w*|single\s+(?:compound|chemical|agent|drug|insecticide)|"
    r"each\s+(?:compound|insecticide|drug)|monotherapy)", re.I)
NULLMODEL = re.compile(
    r"(expected|predicted|additivity|additive\s+(?:model|line|prediction)|"
    r"concentration\s+addition|dose\s+addition|independent\s+action|"
    r"isobol\w+|loewe|bliss|harmonic\s+mean)", re.I)


def four_arms(text):
    a = bool(FOURARM.search(text))
    n = bool(NULLMODEL.search(text))
    if a and n:
        return "True", "both single-agent arms and a null model are named in retrieved text"
    if n:
        return "unknown", "a null model is named but single-agent arms are not visible in retrieved text"
    if a:
        return "unknown", "single-agent arms are named but no null model is visible in retrieved text"
    return "unknown", "neither single-agent arms nor a null model is visible in retrieved text"


def extract_values(text):
    """(metric_name, model, operator, value, context) 목록. 중복 제거."""
    out, seen = [], set()
    flat = re.sub(r"\s+", " ", text)
    for metric, model, pat, requires in METRIC_PATTERNS:
        if requires and not re.search(requires, flat, re.I):
            continue          # 약어가 이 글에서 그 뜻이라는 근거가 없다
        for m in re.finditer(pat, flat, re.I):
            if CI_NOISE.search(flat[max(0, m.start(1) - 22):m.start(1)]):
                continue      # "95% CI: 4.52" 같은 신뢰구간을 지표로 읽지 않는다
            # "LD 50", "LC 50", "P 450" 처럼 공백이 끼어도 그 숫자는 토큰의
            # 일부다. 바로 앞 글자들을 공백 빼고 보고 걸러낸다.
            if re.search(r"(?:LC|LD|EC|ED|IC|KT|KD|CYP|P4|Nav|GABA|CI)$",
                         re.sub(r"[\s(\[]", "", flat[max(0, m.start(1) - 12):
                                                     m.start(1)]), re.I):
                continue
            val = m.group(m.lastindex).replace(",", ".")
            try:
                fv = float(val)
            except ValueError:
                continue
            if fv == 0 or fv > 5000:
                continue
            s, e = max(0, m.start() - 160), min(len(flat), m.end() + 160)
            ctx = flat[s:e]
            # 연산자: "up to", ">", "ranged from" 등을 보존한다
            pre = flat[max(0, m.start()):m.start(1)]
            op = "="
            if re.search(r"up\s+to|as\s+high\s+as|maximum", pre, re.I):
                op = "<= (reported as upper end)"
            elif re.search(r"ranged\s+from|from\b", pre, re.I):
                op = "range_lower_bound"
            elif ">" in pre or re.search(r"greater\s+than|more\s+than|exceed\w*|"
                                         r"above|over\b", pre, re.I):
                op = ">"
            elif "<" in pre or re.search(r"less\s+than|below|under\b", pre, re.I):
                op = "<"
            key = (metric, val)
            if key in seen:
                continue
            seen.add(key)
            out.append((metric, model, op, val, ctx))
    return out


# =========================================================== 네트워크
def flush():
    json.dump(cache, open(CACHE, "w", encoding="utf-8"))


def get(url, key, tries=3, sleep=0.3):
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
            time.sleep(sleep)
            return txt, "network"
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and i < tries - 1:
                time.sleep(5 * (i + 1))      # 한도를 우회하지 않고 기다린다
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


def epmc_fulltext(pmcid):
    url = "%s/%s/fullTextXML" % (EPMC, pmcid)
    txt, how = get(url, "epmcft::" + pmcid, sleep=PAUSE_EPMC)
    if txt is None:
        return "", how
    try:
        root = ET.fromstring(txt.encode("utf-8"))
    except Exception as e:
        return "", "parse_error: %s" % e
    return " ".join(t for t in root.itertext() if t), how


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


def pubmed_fetch(pmids):
    """초록까지 받는다. esummary 에는 초록이 없어서 efetch 를 쓴다."""
    out = {}
    for i in range(0, len(pmids), 50):
        chunk = pmids[i:i + 50]
        ids = ",".join(chunk)
        q = urllib.parse.urlencode({"db": "pubmed", "id": ids,
                                    "retmode": "xml", "tool": TOOL})
        txt, how = get("%s/efetch.fcgi?%s" % (EUTILS, q), "pm_fetch::" + ids,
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
            abst = " ".join((e.text or "") for e in art.iter("AbstractText"))
            au = []
            for a in art.iter("Author"):
                ln, fo = a.findtext("LastName"), a.findtext("ForeName")
                if ln:
                    au.append("%s %s" % (ln, (fo or "")[:1]))
            out[pid] = {
                "doi": doi,
                "title": (art.findtext(".//ArticleTitle") or "").strip(),
                "abstract": abst.strip(),
                "journal": (art.findtext(".//Journal/ISOAbbreviation")
                            or art.findtext(".//Journal/Title") or ""),
                "year": (art.findtext(".//JournalIssue/PubDate/Year")
                         or (art.findtext(".//JournalIssue/PubDate/MedlineDate")
                             or "")[:4]),
                "authors": "; ".join(au)[:200],
            }
    return out


# =========================================================== 질의 정의
# (axis, label, Europe PMC query, PubMed term)
Q = []


def q(axis, label, epmc, pm):
    Q.append((axis, label, epmc, pm))


# --- 축 1: 피레스로이드 + PBO -------------------------------------------
q("pyrethroid_pbo", "pbo_synergism_ratio_quantified",
  '("piperonyl butoxide") AND ("synergism ratio" OR "synergy ratio" OR '
  '"synergistic ratio" OR "synergism ratios")',
  '("piperonyl butoxide"[tiab]) AND ("synergism ratio"[tiab] OR '
  '"synergy ratio"[tiab] OR "synergistic ratio"[tiab] OR "synergism ratios"[tiab])')
q("pyrethroid_pbo", "pbo_pyrethroid_resistance_ratio",
  '("piperonyl butoxide") AND ("pyrethroid" OR "permethrin" OR "deltamethrin" '
  'OR "cypermethrin" OR "lambda-cyhalothrin" OR "bifenthrin" OR "prallethrin") '
  'AND ("resistance ratio" OR "synergism ratio" OR "LC50" OR "LD50") '
  'AND ("synergis*")',
  '("piperonyl butoxide"[tiab]) AND (pyrethroid*[tiab] OR permethrin[tiab] OR '
  'deltamethrin[tiab] OR cypermethrin[tiab]) AND (synergis*[tiab]) AND '
  '("LC50"[tiab] OR "LD50"[tiab] OR "resistance ratio"[tiab])')
q("pyrethroid_pbo", "pbo_combination_index_cotoxicity",
  '("piperonyl butoxide") AND ("combination index" OR "co-toxicity coefficient" '
  'OR "cotoxicity coefficient" OR "co-toxicity factor" OR "interaction index" '
  'OR "isobologram" OR "isobolographic")',
  '("piperonyl butoxide"[tiab]) AND ("combination index"[tiab] OR '
  '"co-toxicity coefficient"[tiab] OR isobologram[tiab] OR '
  'isobolographic[tiab] OR "interaction index"[tiab])')
q("pyrethroid_pbo", "pbo_named_ingredients_synergy",
  '("piperonyl butoxide") AND ("prallethrin" OR "d-phenothrin" OR "phenothrin" '
  'OR "imiprothrin" OR "transfluthrin" OR "metofluthrin" OR "etofenprox" OR '
  '"cyphenothrin" OR "tetramethrin") AND ("synergis*")',
  '("piperonyl butoxide"[tiab]) AND (prallethrin[tiab] OR phenothrin[tiab] OR '
  'imiprothrin[tiab] OR transfluthrin[tiab] OR metofluthrin[tiab] OR '
  'etofenprox[tiab] OR cyphenothrin[tiab] OR tetramethrin[tiab])')
q("pyrethroid_pbo", "pbo_mammalian_synergy_measured",
  '("piperonyl butoxide") AND ("rat" OR "rats" OR "mouse" OR "mice" OR '
  '"mammalian") AND ("synergis*" OR "potentiation") AND ("LD50" OR "dose '
  'addition" OR "isobolographic" OR "interaction")',
  '("piperonyl butoxide"[tiab]) AND (rat*[tiab] OR mice[tiab] OR mouse[tiab]) '
  'AND (synergis*[tiab] OR potentiation[tiab]) AND ("LD50"[tiab] OR '
  'isobolographic[tiab] OR "dose addition"[tiab])')

# --- 축 2: 피레스로이드 + 피레스로이드 / 타 살충제 -----------------------
q("pyrethroid_mixture", "pyrethroid_pyrethroid_joint_toxicity",
  '("pyrethroid" OR "pyrethroids") AND ("mixture" OR "mixtures" OR '
  '"combination") AND ("synergism ratio" OR "combination index" OR '
  '"co-toxicity coefficient" OR "isobologram" OR "isobolographic" OR '
  '"joint toxicity" OR "dose addition")',
  '(pyrethroid*[tiab]) AND (mixture*[tiab] OR combination*[tiab]) AND '
  '("joint toxicity"[tiab] OR "combination index"[tiab] OR '
  '"co-toxicity coefficient"[tiab] OR isobologram[tiab] OR '
  '"dose addition"[tiab] OR "synergism ratio"[tiab])')
q("pyrethroid_mixture", "coformulated_pairs_named",
  '(("prallethrin" AND "phenothrin") OR ("imiprothrin" AND "cyphenothrin") OR '
  '("imiprothrin" AND "cypermethrin") OR ("prallethrin" AND "permethrin") OR '
  '("tetramethrin" AND "phenothrin")) AND ("synergis*" OR "joint" OR '
  '"mixture" OR "combination")',
  '((prallethrin[tiab] AND phenothrin[tiab]) OR (imiprothrin[tiab] AND '
  'cyphenothrin[tiab]) OR (tetramethrin[tiab] AND phenothrin[tiab]) OR '
  '(prallethrin[tiab] AND permethrin[tiab]))')
q("pyrethroid_mixture", "pyrethroid_other_insecticide_mixture",
  '("pyrethroid" OR "permethrin" OR "deltamethrin" OR "cypermethrin" OR '
  '"bifenthrin") AND ("neonicotinoid" OR "imidacloprid" OR "organophosphate" '
  'OR "chlorpyrifos" OR "fipronil" OR "carbamate") AND ("synergism ratio" OR '
  '"combination index" OR "co-toxicity coefficient" OR "joint toxicity" OR '
  '"isobolographic")',
  '(pyrethroid*[tiab] OR permethrin[tiab] OR deltamethrin[tiab] OR '
  'cypermethrin[tiab]) AND (imidacloprid[tiab] OR chlorpyrifos[tiab] OR '
  'fipronil[tiab] OR neonicotinoid*[tiab] OR organophosph*[tiab]) AND '
  '("joint toxicity"[tiab] OR "combination index"[tiab] OR '
  '"co-toxicity coefficient"[tiab] OR "synergism ratio"[tiab])')
q("pyrethroid_mixture", "pyrethroid_mammalian_mixture_doseaddition",
  '("pyrethroid" OR "pyrethroids") AND ("rat" OR "rats" OR "mouse" OR "mice") '
  'AND ("dose addition" OR "dose additivity" OR "concentration addition" OR '
  '"independent action" OR "cumulative") AND ("mixture" OR "mixtures")',
  '(pyrethroid*[tiab]) AND (rat*[tiab] OR mice[tiab] OR mouse[tiab]) AND '
  '("dose addition"[tiab] OR "dose additivity"[tiab] OR '
  '"concentration addition"[tiab] OR "independent action"[tiab])')
q("pyrethroid_mixture", "pyrethroid_mdr_observed_vs_predicted",
  '("pyrethroid" OR "insecticide" OR "pesticide") AND ("model deviation ratio" '
  'OR "observed versus predicted" OR "observed and predicted") AND ("mixture" '
  'OR "mixtures" OR "LC50" OR "EC50")',
  '(pyrethroid*[tiab] OR insecticide*[tiab] OR pesticide*[tiab]) AND '
  '("model deviation ratio"[tiab] OR "observed and predicted"[tiab] OR '
  '"predicted mixture toxicity"[tiab])')
q("pyrethroid_mixture", "essential_oil_pyrethroid_synergy",
  '("essential oil" OR "thymol" OR "eugenol" OR "carvacrol" OR "peppermint") '
  'AND ("pyrethroid" OR "pyrethrin" OR "pyrethrins" OR "permethrin" OR '
  '"prallethrin") AND ("synergism ratio" OR "synergis*" OR "co-toxicity")',
  '("essential oil*"[tiab] OR thymol[tiab] OR eugenol[tiab] OR '
  'carvacrol[tiab]) AND (pyrethroid*[tiab] OR pyrethrin*[tiab] OR '
  'permethrin[tiab]) AND (synergis*[tiab])')

# --- 축 3: CNS 억제제 짝 ------------------------------------------------
q("cns_depressant", "opioid_benzo_isobolographic",
  '("opioid" OR "morphine" OR "fentanyl" OR "oxycodone" OR "methadone" OR '
  '"remifentanil") AND ("benzodiazepine" OR "midazolam" OR "diazepam" OR '
  '"alprazolam" OR "lorazepam") AND ("isobolographic" OR "isobologram" OR '
  '"interaction index" OR "combination index" OR "response surface")',
  '("Analgesics, Opioid"[Mesh] OR morphine[tiab] OR fentanyl[tiab] OR '
  'oxycodone[tiab] OR methadone[tiab]) AND ("Benzodiazepines"[Mesh] OR '
  'midazolam[tiab] OR diazepam[tiab] OR alprazolam[tiab]) AND '
  '(isobolographic[tiab] OR isobologram[tiab] OR "response surface"[tiab] OR '
  '"interaction index"[tiab])')
q("cns_depressant", "opioid_benzo_respiratory_quantified",
  '("opioid" OR "morphine" OR "fentanyl" OR "remifentanil" OR "oxycodone") AND '
  '("benzodiazepine" OR "midazolam" OR "diazepam" OR "alprazolam") AND '
  '("respiratory depression" OR "minute ventilation" OR "apnoea" OR "apnea") '
  'AND ("synergis*" OR "additive" OR "additivity" OR "interaction")',
  '(morphine[tiab] OR fentanyl[tiab] OR remifentanil[tiab] OR opioid*[tiab]) '
  'AND (midazolam[tiab] OR diazepam[tiab] OR benzodiazepine*[tiab]) AND '
  '("Respiratory Insufficiency"[Mesh] OR "respiratory depression"[tiab] OR '
  '"minute ventilation"[tiab])')
q("cns_depressant", "opioid_benzo_human_respiratory_isobologram",
  '("human" OR "volunteers" OR "patients") AND ("opioid" OR "morphine" OR '
  '"remifentanil" OR "fentanyl") AND ("benzodiazepine" OR "midazolam" OR '
  '"diazepam") AND ("respiratory depression" OR "ventilatory depression") AND '
  '("isobologram" OR "isobolographic" OR "response surface" OR '
  '"interaction term" OR "synergy")',
  '(human[tiab] OR volunteers[tiab] OR patients[tiab]) AND (opioid*[tiab] OR '
  'remifentanil[tiab] OR fentanyl[tiab] OR morphine[tiab]) AND '
  '(midazolam[tiab] OR benzodiazepine*[tiab] OR diazepam[tiab]) AND '
  '("respiratory depression"[tiab] OR "ventilatory depression"[tiab]) AND '
  '(isobologram[tiab] OR isobolographic[tiab] OR "response surface"[tiab] OR '
  'synergy[tiab])')
q("cns_depressant", "opioid_zdrug_interaction_quantified",
  '("opioid" OR "oxycodone" OR "morphine" OR "fentanyl" OR "methadone") AND '
  '("zolpidem" OR "zopiclone" OR "zaleplon" OR "eszopiclone") AND '
  '("interaction" OR "synergis*" OR "additive" OR "respiratory depression" '
  'OR "sedation")',
  '(opioid*[tiab] OR oxycodone[tiab] OR morphine[tiab] OR fentanyl[tiab] OR '
  'methadone[tiab]) AND (zolpidem[tiab] OR zopiclone[tiab] OR zaleplon[tiab] '
  'OR eszopiclone[tiab])')
q("cns_depressant", "opioid_anesthetic_response_surface",
  '("response surface" OR "response-surface" OR "Greco model") AND ("opioid" '
  'OR "remifentanil" OR "fentanyl" OR "alfentanil") AND ("propofol" OR '
  '"sevoflurane" OR "midazolam" OR "isoflurane") AND ("interaction" OR '
  '"synergy" OR "synergis*")',
  '("response surface"[tiab] OR "Greco model"[tiab]) AND (remifentanil[tiab] '
  'OR fentanyl[tiab] OR alfentanil[tiab] OR opioid*[tiab]) AND '
  '(propofol[tiab] OR sevoflurane[tiab] OR midazolam[tiab])')
q("cns_depressant", "opioid_sedative_animal_isobolographic",
  '("mice" OR "mouse" OR "rats" OR "rat") AND ("morphine" OR "fentanyl" OR '
  '"oxycodone" OR "buprenorphine" OR "tramadol") AND ("midazolam" OR '
  '"diazepam" OR "flunitrazepam" OR "pentobarbital" OR "phenobarbital" OR '
  '"zolpidem") AND ("isobolographic" OR "isobologram" OR "interaction index" '
  'OR "ED50" OR "LD50")',
  '(mice[tiab] OR rats[tiab]) AND (morphine[tiab] OR fentanyl[tiab] OR '
  'buprenorphine[tiab] OR tramadol[tiab]) AND (midazolam[tiab] OR '
  'diazepam[tiab] OR pentobarbital[tiab] OR zolpidem[tiab]) AND '
  '(isobolographic[tiab] OR isobologram[tiab] OR "ED50"[tiab] OR "LD50"[tiab])')
q("cns_depressant", "benzodiazepine_opioid_lethality_measured",
  '("benzodiazepine" OR "midazolam" OR "diazepam" OR "flunitrazepam") AND '
  '("opioid" OR "morphine" OR "methadone" OR "buprenorphine" OR "fentanyl") '
  'AND ("lethality" OR "LD50" OR "lethal dose" OR "mortality") AND '
  '("synergis*" OR "potentiation" OR "additive")',
  '(benzodiazepine*[tiab] OR midazolam[tiab] OR diazepam[tiab] OR '
  'flunitrazepam[tiab]) AND (morphine[tiab] OR methadone[tiab] OR '
  'buprenorphine[tiab] OR fentanyl[tiab]) AND ("LD50"[tiab] OR '
  'lethality[tiab] OR "lethal dose"[tiab])')
q("cns_depressant", "opioid_gabaergic_antinociception_isobologram",
  '("isobolographic" OR "isobologram") AND ("morphine" OR "opioid" OR '
  '"fentanyl") AND ("GABA" OR "benzodiazepine" OR "midazolam" OR "muscimol" '
  'OR "diazepam") AND ("antinociception" OR "analgesia")',
  '(isobolographic[tiab] OR isobologram[tiab]) AND (morphine[tiab] OR '
  'opioid*[tiab] OR fentanyl[tiab]) AND (midazolam[tiab] OR diazepam[tiab] OR '
  'GABA[tiab] OR benzodiazepine*[tiab])')

# --- 축 4: 농약 + 의약품 ------------------------------------------------
q("pesticide_pharma", "pesticide_drug_combination_index",
  '("pesticide" OR "insecticide" OR "pyrethroid" OR "organophosphate") AND '
  '("drug" OR "pharmaceutical" OR "medicine") AND ("combination index" OR '
  '"isobologram" OR "isobolographic" OR "synergism ratio" OR "model '
  'deviation ratio" OR "interaction index")',
  '(pesticide*[tiab] OR insecticide*[tiab] OR pyrethroid*[tiab]) AND '
  '(drug*[tiab] OR pharmaceutical*[tiab]) AND ("combination index"[tiab] OR '
  'isobologram[tiab] OR isobolographic[tiab] OR "synergism ratio"[tiab] OR '
  '"model deviation ratio"[tiab])')
q("pesticide_pharma", "pesticide_pharmaceutical_mixture_toxicity",
  '("pesticide" OR "insecticide") AND ("pharmaceutical" OR "pharmaceuticals") '
  'AND ("mixture toxicity" OR "mixture" OR "combined exposure") AND '
  '("concentration addition" OR "independent action" OR "toxic unit" OR '
  '"predicted" OR "model deviation ratio")',
  '(pesticide*[tiab] OR insecticide*[tiab]) AND (pharmaceutical*[tiab]) AND '
  '("mixture toxicity"[tiab] OR "combined exposure"[tiab]) AND '
  '("concentration addition"[tiab] OR "independent action"[tiab] OR '
  '"toxic unit*"[tiab])')
q("pesticide_pharma", "pbo_drug_cyp_interaction_measured",
  '("piperonyl butoxide" OR "pyrethroid" OR "permethrin" OR "deltamethrin") '
  'AND ("CYP3A4" OR "CYP2B6" OR "CYP2D6" OR "CYP2C19" OR "cytochrome P450") '
  'AND ("midazolam" OR "benzodiazepine" OR "opioid" OR "fentanyl" OR '
  '"methadone" OR "drug metabolism") AND ("inhibition" OR "Ki" OR "IC50")',
  '("piperonyl butoxide"[tiab] OR pyrethroid*[tiab] OR permethrin[tiab] OR '
  'deltamethrin[tiab]) AND (CYP3A4[tiab] OR CYP2B6[tiab] OR CYP2D6[tiab]) AND '
  '(midazolam[tiab] OR benzodiazepine*[tiab] OR opioid*[tiab] OR '
  '"drug metabolism"[tiab])')
q("pesticide_pharma", "pesticide_cns_depressant_coexposure_measured",
  '("pesticide" OR "insecticide" OR "pyrethroid" OR "organophosphate") AND '
  '("benzodiazepine" OR "opioid" OR "sedative" OR "barbiturate" OR "diazepam" '
  'OR "pentobarbital") AND ("synergis*" OR "potentiation" OR "isobolographic" '
  'OR "interaction index" OR "sleeping time" OR "LD50")',
  '(pesticide*[tiab] OR insecticide*[tiab] OR pyrethroid*[tiab] OR '
  'organophosph*[tiab]) AND (benzodiazepine*[tiab] OR diazepam[tiab] OR '
  'pentobarbital[tiab] OR barbiturate*[tiab] OR opioid*[tiab]) AND '
  '(synergis*[tiab] OR potentiation[tiab] OR "sleeping time"[tiab] OR '
  'isobolographic[tiab])')
q("pesticide_pharma", "environmental_chemical_drug_interaction_quantified",
  '("environmental chemical" OR "environmental contaminant" OR "xenobiotic") '
  'AND ("drug interaction" OR "pharmacokinetic interaction") AND '
  '("combination index" OR "isobolographic" OR "synergis*" OR "fold change" '
  'OR "AUC ratio")',
  '("environmental chemical*"[tiab] OR xenobiotic*[tiab]) AND '
  '("Drug Interactions"[Mesh]) AND (isobolographic[tiab] OR '
  '"combination index"[tiab] OR synergis*[tiab])')

# 선행 기록 1건을 질의로 다시 집어 온다(기억이 아니라 API 로 확인하기 위해).
SEED_DOI = "10.1002/ps.70998"
q("pyrethroid_mixture", "seed_paper_yoon_tak_2026",
  'DOI:"%s"' % SEED_DOI,
  '"%s"[AID] OR "%s"[DOI]' % (SEED_DOI, SEED_DOI))

AXIS_WHY = {
    "pyrethroid_pbo":
        "PBO has no insecticidal activity of its own and is formulated to block the "
        "partner compound's oxidative (CYP) metabolism, so a measured synergism "
        "ratio is a routine reported quantity in this literature.",
    "pyrethroid_mixture":
        "Pyrethroid+pyrethroid and pyrethroid+other-insecticide mixtures, including "
        "the pairs actually co-formulated in the products this project indexed.",
    "cns_depressant":
        "Opioid + benzodiazepine / z-drug / other sedative for a respiratory or "
        "sedation endpoint. attempts_log #138 recorded zero human isobolographic "
        "studies; this axis tests that and widens to animal work.",
    "pesticide_pharma":
        "The cross-domain question: does any study measure an interaction between a "
        "pesticide and a pharmaceutical? A clean absence is itself the result.",
}


# =========================================================== 본체
def main():
    measured, screened, coverage, gaps, rejected = [], [], [], [], []
    seen_article = {}      # (pmid or doi) -> 대표 레코드 (중복 질의 합치기)

    for axis, label, epmc_q, pm_q in Q:
        print("[%s] %s" % (axis, label))
        e_url, e_hits, e_res, e_how = epmc_search(epmc_q)
        if e_url is None:
            reason = ("access_blocked (%s) on %s; a one-day timeout is not a "
                      "permanent block, retry warranted" % (e_how, RETRIEVED)) \
                if e_how.startswith("http_4") else "request_failed: %s" % e_how
            gaps.append({"evidence_axis": axis, "query_label": label,
                         "query_string": epmc_q, "source_db": "Europe PMC REST",
                         "gap_type": "query_failed", "reason": reason,
                         "retrieved_date": RETRIEVED, "limitation": LIMIT_COV})
            e_hits, e_res = 0, []

        p_url, p_hits, p_ids, p_how = pubmed_search(pm_q)
        if p_url is None:
            reason = ("access_blocked (%s) on %s; a one-day timeout is not a "
                      "permanent block, retry warranted" % (p_how, RETRIEVED)) \
                if p_how.startswith("http_4") else "request_failed: %s" % p_how
            gaps.append({"evidence_axis": axis, "query_label": label,
                         "query_string": pm_q,
                         "source_db": "PubMed (NCBI E-utilities)",
                         "gap_type": "query_failed", "reason": reason,
                         "retrieved_date": RETRIEVED, "limitation": LIMIT_COV})
            p_hits, p_ids = 0, []

        epmc_pmids = {r.get("pmid") for r in e_res if r.get("pmid")}
        pm_only = [i for i in p_ids if i not in epmc_pmids]
        pm_rec = pubmed_fetch(pm_only) if pm_only else {}

        if e_hits == 0 and p_hits == 0:
            gaps.append({
                "evidence_axis": axis, "query_label": label,
                "query_string": "EPMC: %s || PubMed: %s" % (epmc_q, pm_q),
                "source_db": "Europe PMC REST + PubMed (NCBI E-utilities)",
                "gap_type": "zero_hits",
                "reason": "both databases returned 0 records for this query on "
                          "%s; recorded as a queried absence, not an inference"
                          % RETRIEVED,
                "retrieved_date": RETRIEVED, "limitation": LIMIT_COV})

        # ------------------------------------------------ 레코드 정규화
        cands = []
        for r in e_res:
            cands.append({
                "pmid": r.get("pmid") or "", "pmcid": r.get("pmcid") or "",
                "doi": r.get("doi") or "",
                "title": (r.get("title") or "").strip().rstrip("."),
                "abstract": (r.get("abstractText") or ""),
                "journal": ((r.get("journalInfo") or {}).get("journal") or {})
                           .get("title", ""),
                "year": r.get("pubYear", ""),
                "authors": (r.get("authorString") or "")[:200],
                "is_oa": str(r.get("isOpenAccess", "")),
                "source_db": "Europe PMC REST (search, resultType=core)",
                "retrieval_source": "Europe PMC",
            })
        # Europe PMC 가 초록 없이 돌려준 레코드는 PubMed 에서 초록만 채운다.
        # (첫 실행에서 seed 논문이 바로 이 경우로 탈락했다. 제목만으로는
        #  "synergistic" 이라는 단어밖에 없어 지표를 읽을 수 없다.)
        need_abs = [c["pmid"] for c in cands if c["pmid"] and not c["abstract"]]
        if need_abs:
            back = pubmed_fetch(need_abs)
            for c in cands:
                b = back.get(c["pmid"])
                if b and b.get("abstract"):
                    c["abstract"] = b["abstract"]
                    c["source_db"] += " + PubMed efetch (abstract backfill)"
                    if not c["doi"]:
                        c["doi"] = b["doi"]

        for pid, s in pm_rec.items():
            cands.append({
                "pmid": pid, "pmcid": "", "doi": s["doi"],
                "title": s["title"].rstrip("."), "abstract": s["abstract"],
                "journal": s["journal"], "year": s["year"],
                "authors": s["authors"], "is_oa": "",
                "source_db": "PubMed (NCBI E-utilities esearch+efetch)",
                "retrieval_source": "PubMed",
            })

        n_rows_this_query = 0
        for c in cands:
            text = re.sub(r"<[^>]+>", " ", "%s. %s" % (c["title"], c["abstract"]))
            text = re.sub(r"\s+", " ", text)
            src_url = ("https://pubmed.ncbi.nlm.nih.gov/%s/" % c["pmid"]
                       if c["pmid"] else
                       ("https://doi.org/" + c["doi"] if c["doi"] else ""))

            scr = {
                "evidence_axis": axis, "query_label": label,
                "pmid": c["pmid"], "doi": c["doi"], "pmcid": c["pmcid"],
                "title": c["title"][:300], "journal": c["journal"],
                "year": c["year"], "author_string": c["authors"],
                "retrieval_source": c["retrieval_source"],
                "has_abstract": str(bool(c["abstract"])),
                "decision": "", "decision_reason": "",
                "n_measured_rows_from_this_record": 0,
                "source_db": c["source_db"], "source_url": src_url,
                "retrieved_date": RETRIEVED, "limitation": LIMIT_SCREEN,
            }

            # 강의 규칙: 출처가 해석 가능해야 한다.
            if not c["pmid"] and not c["doi"]:
                scr["decision"] = "dropped"
                scr["decision_reason"] = ("no_pmid_and_no_doi: record cannot be "
                                          "attributed, course rule excludes it")
                screened.append(scr)
                continue

            models = [m for m, pat in MODEL_MARKERS if re.search(pat, text, re.I)]
            vals = extract_values(text)
            value_source = "abstract_or_title"
            ft_how = ""

            # 초록에 영모형 표지는 있는데 숫자가 없다 → 공개전문을 받아 본다.
            if models and not vals and c["pmcid"] and FULLTEXT_BUDGET[0] > 0:
                FULLTEXT_BUDGET[0] -= 1
                ft, ft_how = epmc_fulltext(c["pmcid"])
                if ft:
                    ftv = extract_values(ft)
                    if ftv:
                        vals = ftv
                        text = re.sub(r"\s+", " ", ft)
                        value_source = "open_access_full_text (Europe PMC fullTextXML)"
                elif ft_how.startswith("http_4"):
                    gaps.append({
                        "evidence_axis": axis, "query_label": label,
                        "query_string": "fullTextXML %s" % c["pmcid"],
                        "source_db": "Europe PMC fullTextXML",
                        "gap_type": "access_blocked",
                        "reason": "%s on %s; a one-day timeout is not a permanent "
                                  "block, retry warranted" % (ft_how, RETRIEVED),
                        "retrieved_date": RETRIEVED, "limitation": LIMIT_COV})

            # 선행 기록 논문은 초록이 잘려 와서 지표어가 없다. 지우지 않고
            # 값 없는 행으로 남긴다(숫자는 절대 채우지 않는다).
            if label == "seed_paper_yoon_tak_2026" and not models:
                models = ["Loewe additivity (synergy ratio) — stated by the project's "
                          "prior record for this paper, NOT visible in retrieved text"]

            if not models and not vals:
                scr["decision"] = "dropped"
                scr["decision_reason"] = (
                    "no_quantified_interaction_in_retrieved_text: retrieved text "
                    "names no interaction model and no interaction metric"
                    + ("; it does use vague interaction language "
                       "('interact'/'potentiate') with no null model, which the "
                       "layer definition excludes" if VAGUE.search(text) else ""))
                screened.append(scr)
                continue

            subs_all = detect_substances(text)
            endpoint = first_match(ENDPOINTS, text)
            route = first_match(ROUTES, text)
            species, species_basis = resolve_species(text, route)
            rm = RATIO.search(text)
            ratio = rm.group(0) if rm else ""
            arms, arms_basis = four_arms(text)

            base = {
                "substances_detected": "; ".join(subs_all[:6]),
                "species_candidates": "; ".join(all_matches(SPECIES, text)),
                "mixture_ratio": ratio,
                "endpoint": endpoint, "species": species,
                "species_basis": species_basis, "route": route,
                "has_all_four_arms": arms,
                "four_arm_basis": arms_basis,
                "pmid": c["pmid"], "doi": c["doi"],
                "title": c["title"][:300], "journal": c["journal"],
                "year": c["year"], "author_string": c["authors"],
                "evidence_axis": axis, "query_label": label,
                "source_db": c["source_db"], "source_url": src_url,
                "retrieved_date": RETRIEVED, "limitation": LIMIT_ROW,
            }

            if vals:
                n_rej_here = 0
                for metric, model, op, val, ctx in vals:
                    interp, interp_basis = interpret(ctx, metric, val, op)
                    # 본문이 "synergism" 이라고 써도 이 행에 잡힌 숫자 자체는
                    # 가성 범위일 수 있다(논문이 여러 값을 보고하기 때문).
                    # 둘이 어긋나면 그 사실을 행에 적는다.
                    by_num, _b = interpret("", metric, val)
                    if (interp_basis == "stated_in_text" and by_num != "not_stated"
                            and by_num != interp):
                        interp_basis += ("; note: the number captured in THIS row "
                                         "(%s %s) sits in the %s range, so the "
                                         "paper's overall wording and this single "
                                         "value disagree" % (metric, val, by_num))
                    # 짝은 지표가 적힌 문장 주변에서 먼저 찾는다. 거기서 두 물질이
                    # 안 잡히면 글 전체 순서로 물러선다(그 경우 근거 등급이 낮다).
                    near = detect_substances(ctx)
                    subs = near if len(near) >= 2 else subs_all
                    sa = subs[0] if len(subs) > 0 else ""
                    sb = subs[1] if len(subs) > 1 else ""
                    pair_note = ""
                    # 공력작용 비율은 "어떤 공력제로 쟀는가"가 값의 뜻 자체다.
                    # 문맥에 공력제가 있으면 그 공력제를 짝의 한쪽으로 고정하고,
                    # 상대는 숫자에서 가장 가까운 비(非)공력제로 둔다.
                    # (PMID 18615705: "malathion resistance ... diminished by TPP
                    #  (synergism ratio: 16.2)" 에서 짝은 malathion+TPP 이지,
                    #  바로 옆에 적힌 chlorpyrifos 가 아니다.)
                    if metric in SYN_METRICS:
                        hits = detect_substances_pos(ctx)
                        syn = [h for h in hits if is_synergist(h[1])]
                        non = [h for h in hits if not is_synergist(h[1])]
                        if syn:
                            anchor = len(ctx) // 2
                            sb = min(syn, key=lambda h: abs(h[0] - anchor))[1]
                            if non:
                                sa = min(non, key=lambda h: abs(h[0] - anchor))[1]
                            elif subs_all:
                                sa = next((s for s in subs_all
                                           if not is_synergist(s)), sa)
                            if base_name(sa) == base_name(sb):
                                sa = ""      # 같은 물질을 자기 짝으로 적지 않는다
                            pair_note = ("; the synergist named nearest the number "
                                         "was taken as substance_b because a "
                                         "synergism ratio is defined by which "
                                         "synergist was used")
                    # 공개전문에서 뽑은 값은 글이 수천 단어라, 글 전체에서 조합
                    # 문구를 찾으면 거의 언제나 걸린다. 그래서 전문 추출 행은
                    # 지표가 적힌 문맥 안에서만 짝을 확인한다.
                    scope = (ctx if value_source.startswith("open_access")
                             else text)
                    pev, pev_why = pair_evidence(scope, sa, sb, c["title"])
                    if (value_source.startswith("open_access")
                            and pev not in PAIR_OK):
                        pev_why += ("; pair was checked inside the metric's own "
                                    "context only, because the value came from "
                                    "full text where whole-document co-occurrence "
                                    "proves nothing")
                    row = dict(base)
                    # 종점/종도 전문 추출 행은 문맥 우선으로 다시 본다.
                    if value_source.startswith("open_access"):
                        ep2 = first_match(ENDPOINTS, ctx)
                        rt2 = first_match(ROUTES, ctx)
                        sp2, sb2 = resolve_species(ctx, rt2 or row["route"])
                        if ep2:
                            row["endpoint"] = ep2
                        if rt2:
                            row["route"] = rt2
                        if sp2:
                            row["species"] = sp2
                            row["species_basis"] = sb2 + " (read from the metric's "
                            row["species_basis"] += "own context, not the whole text)"
                    # 저자가 비유의라고 적은 것을 상승작용으로 싣지 않는다.
                    _in2, _ib2 = soften_if_nonsignificant(interp, interp_basis, ctx)
                    row.update({
                        "substance_a": sa, "substance_b": sb,
                        "substance_pair_evidence": pev,
                        "substance_pair_basis": pev_why + pair_note,
                        "substance_detection_scope": ("metric_sentence"
                                                      if len(near) >= 2
                                                      else "whole_retrieved_text"),
                        "interaction_model": model,
                        "metric_name": metric,
                        "metric_value": val,
                        "metric_operator": op,
                        "interpretation": _in2,
                        "interpretation_basis": _ib2,
                        "metric_value_context": ctx[:400],
                        "value_source": value_source,
                    })
                    if pev in PAIR_OK:
                        measured.append(row)
                        n_rows_this_query += 1
                        scr["n_measured_rows_from_this_record"] += 1
                    else:
                        row["rejection_reason"] = (
                            "pair_not_validated (%s): %s" % (pev, pev_why))
                        rejected.append(row)
                        n_rej_here += 1
                scr["decision"] = ("kept_with_value"
                                   if scr["n_measured_rows_from_this_record"]
                                   else "dropped")
                scr["decision_reason"] = (
                    "quantified interaction read out of %s: %s"
                    % (value_source, "; ".join("%s=%s" % (m, v)
                                               for m, _, _, v, _ in vals)[:200]))
                if n_rej_here:
                    scr["decision_reason"] += (
                        " | %d extracted value(s) moved to "
                        "53_synergy_pair_rejected.csv because the two detected "
                        "substances are not linked as a tested combination"
                        % n_rej_here)
                    gaps.append({
                        "evidence_axis": axis, "query_label": label,
                        "query_string": "pair validation for PMID %s / DOI %s"
                                        % (c["pmid"], c["doi"]),
                        "source_db": c["source_db"],
                        "gap_type": "pair_not_validated",
                        "reason": "%d value(s) extracted but the two substances are "
                                  "only co-mentioned; kept with the reason in "
                                  "53_synergy_pair_rejected.csv" % n_rej_here,
                        "retrieved_date": RETRIEVED, "limitation": LIMIT_ROW})
            else:
                sa = subs_all[0] if len(subs_all) > 0 else ""
                sb = subs_all[1] if len(subs_all) > 1 else ""
                pev, pev_why = pair_evidence(text, sa, sb, c["title"])
                row = dict(base)
                row.update({
                    "substance_a": sa, "substance_b": sb,
                    "substance_pair_evidence": pev,
                    "substance_pair_basis": pev_why,
                    "substance_detection_scope": "whole_retrieved_text",
                    "interaction_model": "; ".join(models),
                    "metric_name": "; ".join(sorted({
                        mm for mm, _, pp, _rq in METRIC_PATTERNS
                        if re.search(pp.split("[^.;]")[0], text, re.I)})) or "",
                    "metric_value": "",
                    "metric_operator": "",
                    "interpretation": direction_from_text(text)[0],
                    "interpretation_basis": direction_from_text(text)[1],
                    "metric_value_context": text[:400],
                    "value_source": "not_in_retrieved_text",
                    # 숫자가 없다는 사실을 행 안에 명시한다. 나중에 누가 이
                    # 인용에 숫자를 붙이면 안 된다.
                    "limitation": (
                        "NO NUMERIC VALUE WAS EXTRACTED FOR THIS ROW. The retrieved "
                        "text names the interaction model but carries no number next "
                        "to a metric name%s, so only the direction is sourced. Do not "
                        "quote a numeric interaction value for this citation from "
                        "this dataset. " % (
                            "; the article is not open access, so only title and "
                            "abstract were retrievable" if not c["pmcid"]
                            else "; open-access full text was fetched and still "
                                 "carried no extractable number")
                        + LIMIT_ROW),
                })
                if pev not in PAIR_OK:
                    row["rejection_reason"] = (
                        "pair_not_validated (%s): %s" % (pev, pev_why))
                    rejected.append(row)
                    scr["decision"] = "dropped"
                    scr["decision_reason"] = (
                        "interaction model named but the two detected substances are "
                        "not linked as a tested combination (%s); moved to "
                        "53_synergy_pair_rejected.csv" % pev)
                    screened.append(scr)
                    continue
                measured.append(row)
                n_rows_this_query += 1
                scr["n_measured_rows_from_this_record"] = 1
                scr["decision"] = "kept_without_value"
                scr["decision_reason"] = (
                    "retrieved text names an interaction model (%s) but no number "
                    "was extractable%s" % ("; ".join(models),
                                           "; full text not open access"
                                           if not c["pmcid"] else
                                           "; full text fetched, still no number"
                                           if value_source != "abstract_or_title"
                                           or ft_how else ""))
                gaps.append({
                    "evidence_axis": axis, "query_label": label,
                    "query_string": "value extraction for PMID %s / DOI %s"
                                    % (c["pmid"], c["doi"]),
                    "source_db": c["source_db"],
                    "gap_type": "value_not_extractable",
                    "reason": "study names %s but the retrieved text carries no "
                              "number next to a metric name" % "; ".join(models),
                    "retrieved_date": RETRIEVED, "limitation": LIMIT_ROW})

            screened.append(scr)
            key = c["pmid"] or c["doi"]
            seen_article.setdefault(key, scr)

        coverage.append({
            "evidence_axis": axis,
            "why_this_axis_was_asked": AXIS_WHY[axis],
            "query_label": label,
            "query_string_europepmc": epmc_q,
            "query_string_pubmed": pm_q,
            "europepmc_hit_count": e_hits,
            "pubmed_hit_count": p_hits,
            "n_records_retrieved": len(cands),
            "n_screened_kept": sum(1 for s in screened
                                   if s["query_label"] == label
                                   and s["decision"].startswith("kept")),
            "n_measured_rows": n_rows_this_query,
            "source_db": "Europe PMC REST + PubMed (NCBI E-utilities)",
            "source_url": "https://europepmc.org/search?query="
                          + urllib.parse.quote(epmc_q),
            "retrieved_date": RETRIEVED,
            "limitation": LIMIT_COV,
        })
        print("   EPMC %d / PubMed %d → 받은 %d, 측정행 %d"
              % (e_hits, p_hits, len(cands), n_rows_this_query))

    flush()

    # 사람 벤조+오피오이드 호흡 등용량선이 정말로 있는지 명시적으로 기록한다.
    # 01d 그리드의 역할표로 "오피오이드 + 벤조/z-drug" 인지 실제로 확인한다.
    role = {}
    for r in read_csv("01d_identity_all32.csv"):
        nm = (r.get("name_inn") or r.get("requested_name") or "").strip().title()
        if nm:
            role[nm] = r.get("grid_role", "")
    human_resp = [
        r for r in measured
        if r["evidence_axis"] == "cns_depressant"
        and r["species"] == "human"
        and r["endpoint"] == "respiratory depression"
        and r["metric_value"]
        and {role.get(r["substance_a"], ""), role.get(r["substance_b"], "")}
        == {"opioid", "benzodiazepine_or_zdrug"}]
    if not human_resp:
        gaps.append({
            "evidence_axis": "cns_depressant",
            "query_label": "human_benzo_opioid_respiratory_isobologram",
            "query_string": "(three structured queries, see 53_synergy_coverage.csv)",
            "source_db": "Europe PMC REST + PubMed (NCBI E-utilities)",
            "gap_type": "no_measured_value_found",
            "reason": "no retrieved record reports a measured interaction value for "
                      "a benzodiazepine+opioid combination on a human respiratory "
                      "endpoint; confirms attempts_log #138 as of %s" % RETRIEVED,
            "retrieved_date": RETRIEVED, "limitation": LIMIT_ROW})

    # 축 4 의 핵심 질문: 농약 한쪽 + 의약품 한쪽인 측정값이 하나라도 있는가.
    pest = {base_name(r["ingredient"]) for r in read_csv("44_insecticide_identity.csv")
            if r.get("ingredient")}
    drug = {base_name(k) for k in role}
    cross = [r for r in measured
             if ({base_name(r["substance_a"]) in pest,
                  base_name(r["substance_b"]) in drug} == {True}
                 or {base_name(r["substance_a"]) in drug,
                     base_name(r["substance_b"]) in pest} == {True})]
    cross_valued = [r for r in cross if r["metric_value"]]
    if not cross_valued:
        gaps.append({
            "evidence_axis": "pesticide_pharma",
            "query_label": "pesticide_x_pharmaceutical_measured_interaction",
            "query_string": "(five structured queries, see 53_synergy_coverage.csv)",
            "source_db": "Europe PMC REST + PubMed (NCBI E-utilities)",
            "gap_type": "no_measured_value_found",
            "reason": "across %d retrieved records on this axis, not one row pairs a "
                      "substance from 44_insecticide_identity.csv with a substance "
                      "from 01d_identity_all32.csv and carries a measured "
                      "interaction value; every quantified row on this axis is "
                      "pesticide x pesticide or drug x drug. Queried absence as of "
                      "%s, not an inference"
                      % (sum(1 for s_ in screened
                             if s_["evidence_axis"] == "pesticide_pharma"), RETRIEVED),
            "retrieved_date": RETRIEVED, "limitation": LIMIT_ROW})
    print("\n교차영역(농약 x 의약품) 짝: 행 %d, 그중 값 있는 행 %d"
          % (len(cross), len(cross_valued)))

    for url, code in BLOCKED:
        gaps.append({
            "evidence_axis": "all", "query_label": "host_refusal",
            "query_string": url[:300], "source_db": "HTTP",
            "gap_type": "access_blocked",
            "reason": "%s on %s; a one-day timeout is not a permanent block, "
                      "retry warranted" % (code, RETRIEVED),
            "retrieved_date": RETRIEVED, "limitation": LIMIT_COV})

    # 같은 논문의 같은 값이 여러 질의에서 다시 잡힌다. 한 행으로 합치고
    # 어떤 질의들이 집어 왔는지는 보존한다(질의 중복은 그 자체로 정보다).
    def dedup(rows):
        out, idx = [], {}
        for r in rows:
            # 같은 논문이 EPMC 와 PubMed 양쪽에서 와서 doi 유무만 다를 수 있다.
            # 식별자는 pmid 가 있으면 pmid, 없으면 doi 하나로 본다.
            ident = r.get("pmid") or r.get("doi")
            k = (ident, r.get("metric_name"), r.get("metric_value"),
                 r.get("substance_a"), r.get("substance_b"))
            if k in idx:
                prev = out[idx[k]]
                labs = prev["query_label"].split(" | ")
                if r["query_label"] not in labs:
                    prev["query_label"] = " | ".join(labs + [r["query_label"]])
                continue
            idx[k] = len(out)
            out.append(r)
        return out

    n_before = len(measured)
    measured = dedup(measured)
    rejected = dedup(rejected)
    print("\n중복 제거: 측정행 %d → %d (같은 논문·같은 값이 여러 질의에서 재적중)"
          % (n_before, len(measured)))

    # ------------------------------------------------------------------ 저장
    MCOLS = ["substance_a", "substance_b", "substance_pair_evidence",
             "substance_pair_basis", "substance_detection_scope",
             "substances_detected", "mixture_ratio",
             "endpoint", "species", "species_candidates", "species_basis", "route",
             "interaction_model", "metric_name",
             "metric_value", "metric_operator", "interpretation",
             "interpretation_basis", "has_all_four_arms", "four_arm_basis",
             "value_source", "metric_value_context", "pmid", "doi", "title",
             "journal", "year", "author_string", "evidence_axis", "query_label",
             "source_db", "source_url", "retrieved_date", "limitation"]
    RCOLS = ["rejection_reason"] + MCOLS
    SCOLS = ["evidence_axis", "query_label", "pmid", "doi", "pmcid", "title",
             "journal", "year", "author_string", "retrieval_source",
             "has_abstract", "decision", "decision_reason",
             "n_measured_rows_from_this_record", "source_db", "source_url",
             "retrieved_date", "limitation"]
    CCOLS = ["evidence_axis", "why_this_axis_was_asked", "query_label",
             "query_string_europepmc", "query_string_pubmed",
             "europepmc_hit_count", "pubmed_hit_count", "n_records_retrieved",
             "n_screened_kept", "n_measured_rows", "source_db", "source_url",
             "retrieved_date", "limitation"]
    GCOLS = ["evidence_axis", "query_label", "query_string", "source_db",
             "gap_type", "reason", "source_url", "retrieved_date", "limitation"]
    # 집계 전에 집의 규약대로 source_url 을 채운다(질의는 그 질의의 검색 URL,
    # 개별 논문 건은 그 논문 URL).
    for g in gaps:
        if not g.get("source_url"):
            g["source_url"] = ("https://europepmc.org/search?query="
                               + urllib.parse.quote(g.get("query_string", "")[:300]))

    def dump(name, data, cols):
        p = os.path.join(DATA, name)
        with open(p, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols, restval="", extrasaction="ignore")
            w.writeheader()
            w.writerows(data)
        print("%-42s %5d행" % (name, len(data)))

    print("")
    dump("53_measured_synergy.csv", measured, MCOLS)
    dump("53_synergy_literature_screened.csv", screened, SCOLS)
    dump("53_synergy_coverage.csv", coverage, CCOLS)
    dump("53_measured_synergy_gaps.csv", gaps, GCOLS)
    dump("53_synergy_pair_rejected.csv", rejected, RCOLS)

    # ------------------------------------------------------------------ 요약
    print("\n축별 측정행 / 값이 실제로 붙은 행 / 고유 논문")
    for axis in AXIS_WHY:
        sub = [r for r in measured if r["evidence_axis"] == axis]
        withv = [r for r in sub if r["metric_value"]]
        uniq = {(r["pmid"], r["doi"]) for r in sub}
        print("  %-22s 행 %4d  값있음 %4d  논문 %4d"
              % (axis, len(sub), len(withv), len(uniq)))
    print("\n선별: %d건 중 채택 %d, 탈락 %d"
          % (len(screened),
             sum(1 for s in screened if s["decision"].startswith("kept")),
             sum(1 for s in screened if s["decision"] == "dropped")))
    print("짝 검증 탈락 %d행 (53_synergy_pair_rejected.csv, 사유 보존)"
          % len(rejected))
    print("gap %d개 / HTTP 요청 %d건 / 공개전문 예산 잔여 %d"
          % (len(gaps), NREQ[0], FULLTEXT_BUDGET[0]))
    print("\n사람 벤조+오피오이드 호흡 종점 측정값: %d행" % len(human_resp))
    for r in human_resp:
        print("   %s + %s | %s=%s | PMID %s" % (r["substance_a"], r["substance_b"],
                                                r["metric_name"],
                                                r["metric_value"], r["pmid"]))


FULLTEXT_BUDGET = [MAX_FULLTEXT]

if __name__ == "__main__":
    main()
