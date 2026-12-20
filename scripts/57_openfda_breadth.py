# -*- coding: utf-8 -*-
"""
Layer 57. openFDA 전체 엔드포인트 표면을 훑어서 혼합 독성 과제에 쓸 자료가
어디에 있는지 확인한다. 47개 물질(CNS 억제제 32 + 가정용 살충제 성분 15)을
모든 엔드포인트에 같은 방식으로 던진다.

왜 하는가
  살충제 쪽 팔(arm)에는 지금 부작용/결과 자료가 하나도 없다. 기전 기록뿐이다.
  openFDA 의 /animalandveterinary/event.json 은 동물용 FAERS 다. 고양이·개의
  피레스로이드 중독은 잘 알려진 현상이고, 동물용 체외구충제는 대부분
  '피프로닐 + S-메토프렌 + 사이페노트린' 같은 복합제다. 즉 '혼합 노출 +
  기록된 결과'가 실제로 들어 있는 유일한 공개 자료원이다. 이것이 최우선 표적이다.

두 가지 기술적 함정 (이미 확인됨)
  1. urllib.parse.urlencode 는 '+AND+' 의 '+' 를 %2B 로 바꾸고 openFDA 는 404 를
     돌려준다. 불리언 질의는 반드시 일반 공백으로 쓴다: search=a:"X" AND b:2
  2. openFDA 는 배열의 하위 필드를 같은 원소로 묶어주지 않는다.
     drug.active_ingredients.name:"PERMETHRIN" AND animal.species:"Cat" 는
     '어떤 약이 퍼메트린' 이고 '동물이 고양이' 라는 뜻이지, 그 약을 그 고양이가
     받았다는 보장이 아니다(한 보고서에 약이 여러 개면 더욱). 그래서 성분별 역할
     판단은 전부 보고서를 내려받아 drug[] 를 원소 단위로 직접 뜯어서 한다.
     질의 문자열로는 절대 판단하지 않는다. 이 한계는 해당 행마다 적어 둔다.

출력 (data/, utf-8-sig)
  57_openfda_endpoint_survey.csv  (엔드포인트 x 물질) 한 행: 도달 여부, 적중 수, 쓸모
  57_vet_adverse_events.csv       동물 유해사례 상세 (원소 단위로 뜯은 결과)
  57_vet_mixture_reports.csv      우리 물질을 둘 이상 담은 보고서 = 혼합 부분집합
  57_openfda_other.csv            나머지 엔드포인트에서 건진 것
  57_openfda_gaps.csv             거부한 엔드포인트, 없는 필드, 없는 물질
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

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
CACHE_PATH = os.path.join(DATA, "_cache_layer57.json")
TODAY = time.strftime("%Y-%m-%d")
UA = "datamining-coursework/1.0 (python-urllib)"

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# ── 키 ───────────────────────────────────────────────────────────────────────
# 00_check_solar.py / _openfda.py 와 같은 방식. 값을 출력하거나 저장하지 않는다.
ENV_PATHS = (os.path.join(PROJ, ".env"),
             os.path.join(os.path.dirname(PROJ), "_not_for_upload", ".env"))


def api_key():
    for p in ENV_PATHS:
        if not os.path.exists(p):
            continue
        for line in open(p, encoding="utf-8-sig"):
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == "OPENFDA_API_KEY":
                v = v.strip().strip('"').strip("'")
                if v:
                    return v
    return os.environ.get("OPENFDA_API_KEY", "").strip()


KEY = api_key()
if not KEY:
    raise SystemExit("OPENFDA_API_KEY not found in final/.env")

# 키가 있으면 분당 240. 초당 3건이면 분당 180 이라 여유가 있다.
SLEEP = 0.34

# ── 캐시 ─────────────────────────────────────────────────────────────────────
# 키는 캐시 열쇠에 들어가지 않는다. 열쇠는 키 없는 URL 이다.
_cache = {}
_cache_dirty = False
if os.path.exists(CACHE_PATH):
    try:
        with io.open(CACHE_PATH, encoding="utf-8") as f:
            _cache = json.load(f)
    except Exception:
        _cache = {}


def save_cache():
    global _cache_dirty
    if not _cache_dirty:
        return
    tmp = CACHE_PATH + ".tmp"
    with io.open(tmp, "w", encoding="utf-8") as f:
        json.dump(_cache, f, ensure_ascii=False)
    if os.path.exists(CACHE_PATH):
        os.remove(CACHE_PATH)
    os.rename(tmp, CACHE_PATH)
    _cache_dirty = False


def get(url, tries=4):
    """키 없는 url 을 받아서 (json|None, status) 를 돌려준다. 404 는 '적중 0' 이다."""
    global _cache_dirty
    if url in _cache:
        c = _cache[url]
        return c.get("js"), c.get("st")
    st = -1
    js = None
    for i in range(tries):
        u = url + ("&" if "?" in url else "?") + "api_key=" + KEY
        try:
            req = urllib.request.Request(u, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                js = json.loads(r.read().decode("utf-8", "replace"))
                st = 200
            break
        except urllib.error.HTTPError as e:
            st = e.code
            if e.code == 404:          # openFDA: 적중 없음
                js = None
                break
            if e.code in (429, 500, 502, 503) and i < tries - 1:
                # 속도 제한이나 서버 오류. 피해가지 않고 기다린다.
                time.sleep(5.0 * (i + 1))
                continue
            js = None
            break
        except Exception as e:
            st = "error:" + str(e)[:80]
            if i == tries - 1:
                js = None
                break
            time.sleep(3.0 * (i + 1))
    _cache[url] = {"js": js, "st": st}
    _cache_dirty = True
    # 보고서 페이지(1000건)가 통째로 들어오므로 캐시 파일이 크다. 매번 다시 쓰면
    # 수집보다 디스크 쓰기가 더 오래 걸린다. 드물게, 단계 끝에서만 쓴다.
    if len(_cache) % 250 == 0:
        save_cache()
    time.sleep(SLEEP)
    return js, st


def total_of(js):
    try:
        return js["meta"]["results"]["total"]
    except Exception:
        return None


# ── 물질 목록 ────────────────────────────────────────────────────────────────
def read_csv(name):
    with io.open(os.path.join(DATA, name), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def load_substances():
    subs = []
    for r in read_csv("01d_identity_all32.csv"):
        nm = (r.get("name_inn") or r.get("requested_name") or "").strip()
        if nm:
            subs.append({"substance": nm.lower(), "arm": "cns_depressant",
                         "klass": (r.get("grid_class") or "").strip()})
    seen = set()
    subs = [s for s in subs if not (s["substance"] in seen or seen.add(s["substance"]))]
    for r in read_csv("44_insecticide_identity.csv"):
        nm = (r.get("ingredient") or "").strip()
        if nm:
            subs.append({"substance": nm, "arm": "insecticide", "klass": "insecticide"})
    return subs


# 질의에 쓸 이름 변형. 괄호·그리스문자 접두를 떼고 통용명을 더한다.
# openFDA 는 자유문자열을 토큰으로 쪼개므로 접두가 붙은 이성질체명은 모체명으로 찾는다.
VARIANTS = {
    "Piperonyl butoxide (PBO)": ["piperonyl butoxide"],
    "Lambda-cyhalothrin": ["lambda-cyhalothrin", "cyhalothrin"],
    "Zeta-Cypermethrin": ["zeta-cypermethrin", "cypermethrin"],
    "α-Cypermethrin": ["alpha-cypermethrin", "cypermethrin"],
    "d-Phenothrin": ["d-phenothrin", "phenothrin", "sumithrin"],
    "Pyrethrins": ["pyrethrins", "pyrethrum extract", "pyrethrum"],
}


def names_for(sub):
    s = sub["substance"]
    if s in VARIANTS:
        return VARIANTS[s]
    return [s.lower()]


# 원소 단위 대조용 정규식. 'permethrin' 이 'cypermethrin' 안에 들어 있고
# 'phenothrin' 이 'cyphenothrin' 안에 들어 있으므로 앞뒤에 영문자가 없을 때만 맞춘다.
MATCH_ALTS = {
    "Piperonyl butoxide (PBO)": ["piperonyl butoxide", "piperonyl-butoxide", "pbo"],
    "Lambda-cyhalothrin": ["lambda-cyhalothrin", "lambda cyhalothrin", "cyhalothrin"],
    "Zeta-Cypermethrin": ["zeta-cypermethrin", "zeta cypermethrin"],
    "α-Cypermethrin": ["alpha-cypermethrin", "alpha cypermethrin"],
    "d-Phenothrin": ["d-phenothrin", "phenothrin", "sumithrin"],
    "Pyrethrins": ["pyrethrins", "pyrethrin", "pyrethrum"],
}


def build_matchers(subs):
    out = {}
    for s in subs:
        alts = MATCH_ALTS.get(s["substance"], [s["substance"].lower()])
        alts = sorted({a.lower() for a in alts}, key=len, reverse=True)
        pat = "(?<![a-z])(?:%s)(?![a-z])" % "|".join(re.escape(a) for a in alts)
        out[s["substance"]] = re.compile(pat, re.I)
    return out


# ── 엔드포인트 표 ────────────────────────────────────────────────────────────
VET = "https://api.fda.gov/animalandveterinary/event.json"
API = "https://api.fda.gov"

NOBIND = ("openFDA 는 배열 하위 필드를 같은 원소로 묶지 않는다. 검색 문자열만으로는 "
          "'이 보고서의 어떤 약이 이 성분' 이라는 것 이상을 말할 수 없다. 성분별 역할은 "
          "보고서를 내려받아 drug[] 를 원소 단위로 뜯어서만 판단했다.")
NODENOM = ("자발보고 자료에는 노출 분모가 없다. 보고 수는 불균형(disproportionality) "
           "진술만 지지하고 발생률이나 위험을 지지하지 않는다.")

# FAERS 의 drugcharacterization. 같은 보고서 안에서도 약마다 다르므로
# 반드시 그 약 원소 자신의 값을 읽어야 한다(한계 2).
ROLE = {"1": "suspect", "2": "concomitant", "3": "interacting"}

# (라벨, URL, 물질 질의 필드, 레코드 단위, 왜 보는가)
ENDPOINTS = [
    ("animalandveterinary/event", VET,
     ["drug.active_ingredients.name", "drug.brand_name"],
     "동물 1건의 자발 유해사례 보고 (VedDRA 반응어 + 종 + 결과 + 영향 동물 수)",
     "동물용 FAERS. 복합 살충제 제품의 노출과 결과가 함께 들어 있다."),
    ("drug/event", API + "/drug/event.json",
     ["patient.drug.activesubstance.activesubstancename", "patient.drug.medicinalproduct"],
     "사람 1건의 자발 유해사례 보고 (FAERS)",
     "이 과제가 이미 많이 쓴 곳. 여기서는 살충제 성분이 FAERS 에 있는지만 새로 본다."),
    ("drug/label", API + "/drug/label.json",
     ["openfda.substance_name", "active_ingredient"],
     "SPL 제품 라벨 1건",
     "이미 02c 에서 씀. 살충제 외용제(퍼메트린 등)의 라벨 유무만 확인."),
    ("drug/ndc", API + "/drug/ndc.json",
     ["active_ingredients.name", "generic_name"],
     "등재된 NDC 포장/제품 1건",
     "이미 28 에서 씀. 살충제 성분의 미국 유통 제형 확인."),
    ("drug/drugsfda", API + "/drug/drugsfda.json",
     ["openfda.substance_name", "products.active_ingredients.name"],
     "Drugs@FDA 신청(application) 1건",
     "이미 28 에서 씀. 승인 시점."),
    ("drug/enforcement", API + "/drug/enforcement.json",
     ["openfda.substance_name", "product_description"],
     "의약품 회수(recall) 1건",
     "회수 사유에 혼합/교차오염/함량오류가 있으면 노출 오분류의 근거가 된다."),
    ("drug/shortages", API + "/drug/shortages.json",
     ["generic_name", "openfda.substance_name"],
     "공급 부족 기록 1건",
     "공급 부족은 대체 처방을 낳아 병용 양상을 바꾼다. 교란 요인 후보."),
    # names.name 은 대소문자를 가린다('Diazepam' 은 되고 'DIAZEPAM' 은 404).
    # 표준명 필드 names.stdName 이 전부 대문자이고 적중도 더 넓다. 그쪽을 쓴다.
    ("other/substance", API + "/other/substance.json",
     ["names.stdName"],
     "GSRS 물질 레코드 1건 (UNII, 구조, 관계, 코드계)",
     "물질 동정의 권위 있는 출처. 이성질체/혼합물 정의와 관계를 담는다."),
    # 이 엔드포인트의 레코드는 substance_name 과 unii 두 칸뿐이다. display_name 은 없다.
    ("other/unii", API + "/other/unii.json",
     ["substance_name"],
     "UNII 1건 (substance_name + unii, 두 칸뿐)",
     "UNII 식별자 확보. 다른 FDA 자료와 묶는 열쇠."),
    ("other/nsde", API + "/other/nsde.json",
     ["proprietary_name"],
     "NSDE 등재 1건 (NDC, 제형, 시판일. 유효성분 필드가 아예 없다)",
     "시판 시작/종료일을 보려 했으나 성분 칸이 없어 우리 47개를 지목할 수 없다."),
    ("other/historicaldocument", API + "/other/historicaldocument.json",
     ["text"],
     "FDA 역사 문서 1건",
     "규제 서사용. 자료로서의 값은 거의 없을 것으로 예상."),
    ("food/event", API + "/food/event.json",
     ["products.name_brand"],
     "식품/건강기능식품 유해사례(CAERS) 1건",
     "식품 경로 노출. 살충제 잔류나 보충제 혼입이 있으면 여기 남는다."),
    ("food/enforcement", API + "/food/enforcement.json",
     ["product_description", "reason_for_recall"],
     "식품 회수 1건",
     "농약 잔류로 인한 식품 회수는 경구 노출 경로의 직접 증거다."),
    ("device/event", API + "/device/event.json",
     ["device.generic_name"],
     "의료기기 유해사례 1건",
     "물질이 아니라 기기 단위 자료. 이 과제와 맞을 가능성이 낮다. 확인용."),
    ("device/recall", API + "/device/recall.json",
     ["product_description"],
     "기기 회수 1건",
     "위와 같음. 확인용."),
    ("tobacco/problem", API + "/tobacco/problem.json",
     ["report_id"],
     "담배제품 문제 보고 1건 (물질명 필드 자체가 없다)",
     "성분 질의가 불가능한지 직접 확인하기 위함."),
]

# 물질별로 전부 돌릴 엔드포인트와, 구조만 확인할 엔드포인트를 나눈다.
PER_SUBSTANCE = {
    "animalandveterinary/event", "drug/enforcement", "drug/shortages",
    "other/substance", "other/unii", "food/event", "food/enforcement",
}
# GSRS 와 UNII 의 이름 칸은 전부 대문자로 저장되어 있고 대소문자를 가린다.
UPPERCASE_QUERY = {"other/substance", "other/unii"}
# 살충제 팔에만 새로 묻는 곳(사람 쪽 엔드포인트는 이미 앞 레이어에서 다 썼다)
INSECTICIDE_ONLY = {"drug/event", "drug/label", "drug/ndc", "drug/drugsfda"}
# 물질 질의가 성립하지 않는 곳. 한 번만 찔러 보고 왜 안 되는지 적는다.
STRUCTURE_ONLY = {"other/historicaldocument", "other/nsde", "device/event",
                  "device/recall", "tobacco/problem"}


def has_path(js, dotted):
    """표본 응답의 첫 레코드에 점으로 이어진 그 칸이 실제로 있는지 본다.

    openFDA 는 존재하지 않는 필드를 물어도 404 를 주므로, 상태코드만으로는
    '그런 칸이 없다' 와 '맞는 것이 없다' 를 구분할 수 없다. 구조를 직접 본다.
    """
    try:
        node = (js.get("results") or [])[0]
    except Exception:
        return False
    for part in dotted.split("."):
        if isinstance(node, list):
            if not node:
                return False
            node = node[0]
        if not isinstance(node, dict) or part not in node:
            return False
        node = node[part]
    return True


def src_url(base, field, name):
    return "%s?search=%s:%s&limit=1" % (
        base, field, urllib.parse.quote('"%s"' % name))


def probe(base, field, name, limit=1):
    url = "%s?search=%s:%s&limit=%d" % (
        base, field, urllib.parse.quote('"%s"' % name, safe=""), limit)
    js, st = get(url)
    return js, st, url


# ── 동물 유해사례 수집 ───────────────────────────────────────────────────────
VET_PAGE = 1000      # openFDA 한 요청 최대
VET_MAX = 4000       # 성분당 최대 내려받을 보고 수 (skip 한계와 예산 안)


def vet_fetch_reports(field, name, cap=VET_MAX):
    """성분 하나로 걸리는 보고서를 내려받는다. (reports, total, first_url)"""
    out, skip, total, first = [], 0, None, None
    while skip < cap:
        url = ("%s?search=%s:%s&limit=%d&skip=%d"
               % (VET, field, urllib.parse.quote('"%s"' % name, safe=""),
                  VET_PAGE, skip))
        if first is None:
            first = url
        js, st = get(url)
        if js is None:
            if total is None:
                total = 0
            break
        if total is None:
            total = total_of(js) or 0
        res = js.get("results") or []
        out.extend(res)
        if len(res) < VET_PAGE:
            break
        skip += VET_PAGE
        if skip >= total:
            break
    return out, (total or 0), first


def ing_names(rep):
    """보고서의 drug[] 를 원소 단위로 펼친다. [(drug_index, brand, ingredient_name)]"""
    rows = []
    for di, d in enumerate(rep.get("drug") or []):
        brand = (d.get("brand_name") or "").strip()
        ai = d.get("active_ingredients") or []
        if not ai:
            rows.append((di, brand, ""))
        for a in ai:
            rows.append((di, brand, (a.get("name") or "").strip()))
    return rows


def vet_row(rep, matchers, subs_by_name):
    """보고서 하나를 뜯어서 한 행으로. 우리 물질이 '어느 drug 원소' 에 있는지까지 적는다."""
    hits = {}            # substance -> set(drug_index)
    all_ing = []
    for di, brand, nm in ing_names(rep):
        if nm:
            all_ing.append(nm)
        hay = (nm + " " + brand)
        for sub, rx in matchers.items():
            if nm and rx.search(hay):
                hits.setdefault(sub, set()).add(di)
    if not hits:
        return None
    animal = rep.get("animal") or {}
    breed = (animal.get("breed") or {}).get("breed_component", "")
    rx_terms, rx_counts = [], 0
    for r in (rep.get("reaction") or []):
        t = r.get("veddra_term_name")
        if t:
            rx_terms.append(t)
        try:
            rx_counts += int(r.get("number_of_animals_affected") or 0)
        except Exception:
            pass
    outcomes = []
    for o in (rep.get("outcome") or []):
        ms = o.get("medical_status")
        if ms:
            outcomes.append("%s(n=%s)" % (ms, o.get("number_of_animals_affected", "?")))
    matched = sorted(hits)
    # 우리 물질이 같은 drug 원소(= 같은 복합 제품)에 있는지, 다른 원소(= 병용 투여)인지
    idxs = [sorted(v) for v in (hits[m] for m in matched)]
    co_formulated = False
    co_administered = False
    if len(matched) >= 2:
        sets = [hits[m] for m in matched]
        for i in range(len(sets)):
            for j in range(i + 1, len(sets)):
                if sets[i] & sets[j]:
                    co_formulated = True
                else:
                    co_administered = True
    # 우리 목록 밖의 공동 성분 = 실제 혼합 상대
    ours_rx = [matchers[m] for m in matched]
    non_project = []
    for nm in all_ing:
        if not any(rx.search(nm) for rx in ours_rx):
            non_project.append(nm)
    arms = sorted({subs_by_name[m]["arm"] for m in matched})
    return {
        "report_id": rep.get("unique_aer_id_number", ""),
        "n_project_substances": len(matched),
        "project_substances": "; ".join(matched),
        "project_arms": "; ".join(arms),
        "cross_arm_report": len(arms) > 1,
        "drug_element_index_per_substance":
            "; ".join("%s=[%s]" % (m, ",".join(str(x) for x in ix))
                      for m, ix in zip(matched, idxs)),
        "n_drug_elements_in_report": len(rep.get("drug") or []),
        "co_formulated_same_product": co_formulated,
        "co_administered_different_products": co_administered,
        "all_active_ingredient_strings": " | ".join(all_ing[:12]),
        "non_project_co_ingredients": "; ".join(sorted(set(non_project))[:12]),
        "species": animal.get("species", ""),
        "breed": breed,
        "gender": animal.get("gender", ""),
        "age": "%s %s" % ((animal.get("age") or {}).get("min", ""),
                          (animal.get("age") or {}).get("unit", "")),
        "number_of_animals_affected": rep.get("number_of_animals_affected", ""),
        "number_of_animals_treated": rep.get("number_of_animals_treated", ""),
        "serious_ae": rep.get("serious_ae", ""),
        "outcome_medical_status": "; ".join(outcomes),
        "n_reaction_terms": len(rx_terms),
        "reaction_terms": "; ".join(rx_terms[:25]),
        "n_animals_in_reaction_terms": rx_counts,
        "primary_reporter": rep.get("primary_reporter", ""),
        "original_receive_date": rep.get("original_receive_date", ""),
        "foreign_or_domestic": rep.get("foreign_or_domestic", ""),
        "source_db": "openFDA /animalandveterinary/event.json (FDA CVM ADE)",
        "source_url": VET + "?search=unique_aer_id_number:"
                      + urllib.parse.quote('"%s"' % rep.get("unique_aer_id_number", "")),
        "retrieved_date": TODAY,
        "limitation": NOBIND + " " + NODENOM
                      + " 성분명 필드는 자유문자열이라 '피프로닐 9.8%/S-메토프렌 8.8%/"
                        "사이페노트린 5.2%' 처럼 복합제 전체가 한 문자열로 들어 있는 경우가 많다. "
                        "제품에 함께 들어 있다는 것이 상승작용의 증거는 아니다.",
    }


# ── 주 흐름 ──────────────────────────────────────────────────────────────────
def dump(name, rows, cols=None):
    p = os.path.join(DATA, name)
    c = cols or (list(rows[0].keys()) if rows else ["note"])
    with io.open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=c, restval="", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print("  wrote %-38s %5d rows" % (name, len(rows)))
    return p


def main():
    subs = load_substances()
    subs_by_name = {s["substance"]: s for s in subs}
    matchers = build_matchers(subs)
    insect = [s for s in subs if s["arm"] == "insecticide"]
    print("물질 %d개 (CNS %d + 살충제 %d), 엔드포인트 %d개"
          % (len(subs), len(subs) - len(insect), len(insect), len(ENDPOINTS)))

    survey, other, gaps = [], [], []

    # ══ 1. 동물 유해사례: 최우선 표적 ═════════════════════════════════════
    print("\n[1] /animalandveterinary/event.json — 보고서를 내려받아 원소 단위로 뜯는다")
    vet_reports = {}      # report_id -> raw
    for s in subs:
        got_total = 0
        used = ""
        for nm in names_for(s):
            reps, tot, url = vet_fetch_reports("drug.active_ingredients.name", nm)
            if tot:
                got_total = max(got_total, tot)
                used = nm
                for r in reps:
                    rid = r.get("unique_aer_id_number")
                    if rid:
                        vet_reports[rid] = r
        survey.append({
            "endpoint": "animalandveterinary/event", "substance": s["substance"],
            "arm": s["arm"], "query_field": "drug.active_ingredients.name",
            "query_name": used or "|".join(names_for(s)),
            "reachable": True, "http_status": 200, "total_hits": got_total,
            "record_unit": ENDPOINTS[0][3],
            "usable_for_project": got_total > 0,
            "why": ("동물 유해사례 보고가 있다. 종·결과·영향 동물 수가 함께 들어 있어 "
                    "살충제 팔에 처음으로 결과 자료를 준다."
                    if got_total else
                    "이 성분으로 걸리는 동물 유해사례 보고가 없다. 동물용 의약품으로 "
                    "등재된 성분만 여기 들어오므로, 없음은 '동물약으로 안 쓰임'이지 "
                    "'무해'가 아니다."),
            "source_db": "openFDA /animalandveterinary/event.json",
            "source_url": src_url(VET, "drug.active_ingredients.name",
                                  used or names_for(s)[0]),
            "retrieved_date": TODAY, "limitation": NOBIND + " " + NODENOM,
        })
        if got_total == 0:
            gaps.append({"kind": "substance_absent",
                         "endpoint": "animalandveterinary/event",
                         "substance": s["substance"], "arm": s["arm"],
                         "field": "drug.active_ingredients.name",
                         "detail": "총 적중 0. 동물용 의약품 성분이 아니다.",
                         "retrieved_date": TODAY})
        print("   %-28s %-14s %6d" % (s["substance"], s["arm"], got_total))
        sys.stdout.flush()
    save_cache()

    print("   내려받은 고유 보고서 %d건. 이제 drug[] 를 원소 단위로 대조한다." % len(vet_reports))
    vet_rows = []
    for rid, rep in vet_reports.items():
        row = vet_row(rep, matchers, subs_by_name)
        if row:
            vet_rows.append(row)
    vet_rows.sort(key=lambda r: (-r["n_project_substances"], r["report_id"]))
    mix_rows = [r for r in vet_rows if r["n_project_substances"] >= 2]

    # ══ 2. 나머지 엔드포인트 ═══════════════════════════════════════════════
    print("\n[2] 나머지 엔드포인트")
    for label, base, fields, unit, why in ENDPOINTS:
        if label == "animalandveterinary/event":
            continue

        if label in STRUCTURE_ONLY:
            # 대표 물질 하나로 찔러서 '필드가 없는 것' 과 '필드는 되는데 적중이 0인 것'
            # 을 구분한다. 둘 다 막다른 길이지만 이유가 다르므로 다르게 적는다.
            js, st, url = probe(base, fields[0], "permethrin")
            js0, st0 = get(base + "?limit=1")
            alive = st0 == 200
            # openFDA 는 '그런 필드가 없다' 와 '적중이 0이다' 에 똑같이 404 를 준다.
            # (확인함: nsde 에 zzz_not_a_field 를 물어도 404, 있는 필드에 없는 값을
            #  물어도 404.) 그래서 HTTP 상태로는 구분할 수 없고, 표본 레코드에
            #  그 칸이 실제로 있는지를 보고 판정한다.
            field_works = has_path(js0, fields[0])
            hits = total_of(js) if js else 0
            if not field_works:
                kind = "field_absent"
                detail = ("엔드포인트는 살아 있으나(총 %s) 표본 레코드에 '%s' 칸이 "
                          "없다. 성분 단위 질의가 성립하지 않는다. openFDA 는 없는 "
                          "필드에도 404 를 주므로 상태코드로는 '적중 0' 과 구분되지 "
                          "않는다. 표본 레코드 구조로 판정했다."
                          % (total_of(js0) if js0 else "?", fields[0]))
                why2 = why + " 확인 결과: 성분명으로 질의할 필드 자체가 없다."
            else:
                kind = "no_substance_hits"
                detail = ("엔드포인트도 '%s' 필드도 살아 있다(총 %s). 대표 물질"
                          "(permethrin)로 적중 %d건. 레코드 단위가 물질이 아니라 "
                          "기기/문서/제품이라 이 과제에 쓸 것이 없다."
                          % (fields[0], total_of(js0) if js0 else "?", hits))
                why2 = why + (" 확인 결과: 필드는 되지만 적중 %d건이고 레코드가 "
                              "물질 단위가 아니라 쓸 수 없다." % hits)
            survey.append({
                "endpoint": label, "substance": "(probe only — permethrin)",
                "arm": "both", "query_field": fields[0], "query_name": "permethrin",
                "reachable": alive, "http_status": st0,
                "total_hits": hits,
                "record_unit": unit, "usable_for_project": False,
                "why": why2,
                "source_db": "openFDA /" + label + ".json",
                "source_url": url, "retrieved_date": TODAY,
                "limitation": "47개 물질 전부를 돌리지 않고 대표 물질 하나로만 확인했다. "
                              "레코드 단위가 물질이 아니다.",
            })
            gaps.append({"kind": kind, "endpoint": label,
                         "substance": "(probe only — permethrin)", "arm": "both",
                         "field": fields[0], "detail": detail,
                         "retrieved_date": TODAY})
            print("   %-28s 구조만 확인 → 막다른 길 (%s, 적중 %d)"
                  % (label, kind, hits))
            continue

        targets = insect if label in INSECTICIDE_ONLY else subs
        if label not in PER_SUBSTANCE and label not in INSECTICIDE_ONLY:
            targets = []
        nonzero = 0
        for s in targets:
            best, best_field, best_name, best_js, best_st, best_url = 0, "", "", None, None, ""
            for field in fields:
                for nm0 in names_for(s):
                    nm = nm0.upper() if label in UPPERCASE_QUERY else nm0
                    js, st, url = probe(base, field, nm, limit=5)
                    t = total_of(js) or 0
                    if t > best:
                        best, best_field, best_name = t, field, nm
                        best_js, best_st, best_url = js, st, url
                    if best:
                        break
                if best:
                    break
            if best:
                nonzero += 1
                # 건질 것이 있으면 57_openfda_other.csv 로
                for rec in (best_js.get("results") or [])[:3]:
                    other.append({
                        "endpoint": label, "substance": s["substance"],
                        "arm": s["arm"], "query_field": best_field,
                        "query_name": best_name, "total_hits": best,
                        "record_summary": summarize(label, rec),
                        "record_unit": unit,
                        "source_db": "openFDA /" + label + ".json",
                        "source_url": best_url, "retrieved_date": TODAY,
                        "limitation": NOBIND if "event" in label else
                                      "등재/회수/식별 기록이다. 노출이나 결과가 아니다.",
                    })
            else:
                gaps.append({"kind": "substance_absent", "endpoint": label,
                             "substance": s["substance"], "arm": s["arm"],
                             "field": "|".join(fields),
                             "detail": "모든 이름 변형에서 적중 0.",
                             "retrieved_date": TODAY})
            survey.append({
                "endpoint": label, "substance": s["substance"], "arm": s["arm"],
                "query_field": best_field or fields[0],
                "query_name": best_name or "|".join(names_for(s)),
                "reachable": True, "http_status": best_st or 404,
                "total_hits": best, "record_unit": unit,
                "usable_for_project": bool(best),
                "why": why if best else (why + " 이 물질로는 적중 0."),
                "source_db": "openFDA /" + label + ".json",
                "source_url": best_url or src_url(base, fields[0], names_for(s)[0]),
                "retrieved_date": TODAY,
                "limitation": (NOBIND + " " + NODENOM) if "event" in label else
                              "등재/회수/식별 기록이다. 노출량도 결과도 아니다.",
            })
        print("   %-28s 물질 %3d개 중 적중 %3d개" % (label, len(targets), nonzero))
        sys.stdout.flush()
        save_cache()

    # ══ 2b. 사람 쪽(FAERS) 살충제 보고의 혼합 부분집합 ═══════════════════════
    # 살충제 팔에는 사람 부작용 자료도 없다고 보고 있었는데 FAERS 에 실제로 있다.
    # 총계만 세면 '어떤 약이 그 성분' 이상을 말할 수 없으므로(한계 2),
    # 보고서를 내려받아 patient.drug[] 를 원소 단위로 뜯는다.
    print("\n[2b] FAERS 살충제 보고를 내려받아 patient.drug[] 를 원소 단위로 뜯는다")
    FA = API + "/drug/event.json"
    faers = {}
    for s in insect:
        for nm in names_for(s):
            skip = 0
            while skip < 3000:
                url = ("%s?search=patient.drug.activesubstance.activesubstancename:%s"
                       "&limit=1000&skip=%d"
                       % (FA, urllib.parse.quote('"%s"' % nm, safe=""), skip))
                js, st = get(url)
                if js is None:
                    break
                res = js.get("results") or []
                for r in res:
                    rid = r.get("safetyreportid")
                    if rid:
                        faers[rid] = r
                if len(res) < 1000:
                    break
                skip += 1000
    print("   내려받은 고유 FAERS 보고서 %d건" % len(faers))
    fa_mix = 0
    for rid, rep in faers.items():
        pat = rep.get("patient") or {}
        hits, strings = {}, []
        roles = {}          # drug_index -> drugcharacterization (그 원소 자신의 값)
        for di, d in enumerate(pat.get("drug") or []):
            act = d.get("activesubstance") or {}
            parts = [d.get("medicinalproduct") or "",
                     (act.get("activesubstancename") or "")
                     if isinstance(act, dict) else ""]
            hay = " ".join(p for p in parts if p)
            if hay:
                strings.append(hay)
            roles[di] = ROLE.get(str(d.get("drugcharacterization") or ""), "unknown")
            for sub, rx in matchers.items():
                if hay and rx.search(hay):
                    hits.setdefault(sub, set()).add(di)
        if len(hits) < 2:
            continue
        matched = sorted(hits)
        arms = sorted({subs_by_name[m]["arm"] for m in matched})
        sets = [hits[m] for m in matched]
        same = any(sets[i] & sets[j] for i in range(len(sets))
                   for j in range(i + 1, len(sets)))
        rxs = [r.get("reactionmeddrapt") for r in (pat.get("reaction") or [])]
        # 각 물질이 '그 원소 자신의' drugcharacterization 으로 무슨 역할이었는지.
        # 이것이 '진짜 의심약' 과 '그냥 병용약 목록에 적힌 것' 을 가르는 유일한 칸이다.
        role_txt = "; ".join(
            "%s=%s" % (m, "/".join(sorted({roles[i] for i in hits[m]})))
            for m in matched)
        any_suspect = any(roles[i] == "suspect"
                          for m in matched for i in hits[m])
        ins_suspect = any(roles[i] == "suspect"
                          for m in matched for i in hits[m]
                          if subs_by_name[m]["arm"] == "insecticide")
        fa_mix += 1
        other.append({
            "endpoint": "drug/event (mixture subset, element-wise)",
            "substance": "; ".join(matched), "arm": "; ".join(arms),
            "query_field": "patient.drug.activesubstance.activesubstancename",
            "query_name": "(union of 15 insecticide ingredients)",
            "total_hits": len(matched),
            "record_summary": ("FAERS %s | 우리 물질 %d개=%s | 팔=%s | 같은 약 원소=%s"
                               " | 역할(원소단위)=%s | 의심약 있음=%s | 살충제가 의심약=%s"
                               " | 약=%s | 반응=%s"
                               % (rid, len(matched), "; ".join(matched),
                                  "; ".join(arms), same, role_txt,
                                  any_suspect, ins_suspect,
                                  " | ".join(strings[:8])[:200],
                                  "; ".join(x for x in rxs if x)[:200])),
            "record_unit": "사람 1건의 자발 유해사례 보고 (FAERS)",
            "source_db": "openFDA /drug/event.json (FAERS)",
            "source_url": FA + "?search=safetyreportid:" + urllib.parse.quote(
                '"%s"' % rid),
            "retrieved_date": TODAY,
            "limitation": NOBIND + " " + NODENOM
                          + " 여기서는 보고서를 내려받아 patient.drug[] 를 원소 단위로 "
                            "대조했으므로 '어떤 약이 어떤 성분인지' 까지는 말할 수 있다. "
                            "그러나 같은 보고서에 함께 적혔다는 것이 상승작용의 증거는 아니다.",
        })
    print("   우리 물질을 둘 이상 담은 FAERS 보고서 %d건" % fa_mix)
    save_cache()

    # ══ 3. 저장 ═══════════════════════════════════════════════════════════
    print("\n[3] 저장")
    dump("57_openfda_endpoint_survey.csv", survey,
         ["endpoint", "substance", "arm", "query_field", "query_name", "reachable",
          "http_status", "total_hits", "record_unit", "usable_for_project", "why",
          "source_db", "source_url", "retrieved_date", "limitation"])
    dump("57_vet_adverse_events.csv", vet_rows)
    dump("57_vet_mixture_reports.csv", mix_rows if mix_rows else [])
    dump("57_openfda_other.csv", other,
         ["endpoint", "substance", "arm", "query_field", "query_name", "total_hits",
          "record_summary", "record_unit", "source_db", "source_url",
          "retrieved_date", "limitation"])
    dump("57_openfda_gaps.csv", gaps,
         ["kind", "endpoint", "substance", "arm", "field", "detail", "retrieved_date"])
    save_cache()

    # ══ 4. 요약 ═══════════════════════════════════════════════════════════
    print("\n=== 동물 유해사례 요약 ===")
    print("우리 물질이 원소 단위로 확인된 보고서: %d건" % len(vet_rows))
    print("그 중 우리 물질을 둘 이상 담은 보고서: %d건" % len(mix_rows))
    from collections import Counter
    sp = Counter(r["species"] for r in vet_rows)
    print("종: " + ", ".join("%s=%d" % kv for kv in sp.most_common(8)))
    oc = Counter()
    for r in vet_rows:
        for o in r["outcome_medical_status"].split("; "):
            if o:
                oc[o.split("(")[0]] += 1
    print("결과: " + ", ".join("%s=%d" % kv for kv in oc.most_common(10)))
    su = Counter()
    for r in vet_rows:
        for m in r["project_substances"].split("; "):
            su[m] += 1
    print("성분별 보고 수: " + ", ".join("%s=%d" % kv for kv in su.most_common(20)))
    cf = sum(1 for r in mix_rows if r["co_formulated_same_product"])
    ca = sum(1 for r in mix_rows if r["co_administered_different_products"])
    print("혼합 보고 중 같은 제품에 공동배합 %d건, 서로 다른 제품으로 병용 %d건" % (cf, ca))
    xa = sum(1 for r in vet_rows if r["cross_arm_report"])
    print("두 팔(CNS+살충제)을 함께 담은 보고서: %d건" % xa)
    print("\n한계: " + NOBIND)


def summarize(label, rec):
    """엔드포인트별로 사람이 읽을 한 줄."""
    g = lambda k, d="": (rec.get(k) or d)
    if label == "drug/enforcement":
        return "회수 | %s | 사유=%s | 분류=%s | 상태=%s" % (
            g("product_description")[:90], g("reason_for_recall")[:90],
            g("classification"), g("status"))
    if label == "food/enforcement":
        return "식품회수 | %s | 사유=%s | 분류=%s" % (
            g("product_description")[:90], g("reason_for_recall")[:90],
            g("classification"))
    if label == "drug/shortages":
        return "공급부족 | %s | 상태=%s | 사유=%s" % (
            g("generic_name"), g("status"), g("shortage_reason"))
    if label == "other/substance":
        nm = [n.get("name") for n in (rec.get("names") or [])][:3]
        unii = ""
        for c in (rec.get("codes") or []):
            if c.get("code_system") in ("FDA UNII", "UNII"):
                unii = c.get("code", "")
        return "GSRS | class=%s | unii=%s | names=%s | relationships=%d" % (
            g("substanceClass"), unii or g("unii"), "; ".join(filter(None, nm)),
            len(rec.get("relationships") or []))
    if label == "other/unii":
        return "UNII %s | %s | rn=%s" % (g("unii"), g("display_name"), g("rn"))
    if label == "other/nsde":
        return "NSDE | %s | 성분=%s | 시판개시=%s | 종료=%s" % (
            g("proprietary_name"), g("active_ingredients")[:60],
            g("marketing_start_date"), g("marketing_end_date"))
    if label == "food/event":
        prods = [p.get("name_brand") for p in (rec.get("products") or [])][:3]
        rxs = (rec.get("reactions") or [])[:6]
        return "CAERS | 제품=%s | 결과=%s | 반응=%s" % (
            "; ".join(filter(None, prods))[:80],
            "; ".join((rec.get("outcomes") or [])[:4]), "; ".join(rxs))
    if label == "drug/event":
        drugs = [d.get("medicinalproduct") for d in
                 ((rec.get("patient") or {}).get("drug") or [])][:5]
        rxs = [r.get("reactionmeddrapt") for r in
               ((rec.get("patient") or {}).get("reaction") or [])][:6]
        return "FAERS %s | 약=%s | 반응=%s" % (
            g("safetyreportid"), "; ".join(filter(None, drugs))[:90],
            "; ".join(filter(None, rxs))[:120])
    if label == "drug/label":
        of_ = rec.get("openfda") or {}
        return "라벨 | %s | 성분=%s | 경로=%s" % (
            "; ".join((of_.get("brand_name") or [])[:2]),
            "; ".join((of_.get("substance_name") or [])[:3]),
            "; ".join((of_.get("route") or [])[:3]))
    if label == "drug/ndc":
        return "NDC | %s | 제형=%s | 경로=%s" % (
            g("generic_name")[:60], g("dosage_form"),
            "; ".join((rec.get("route") or [])[:3]))
    if label == "drug/drugsfda":
        return "Drugs@FDA | app=%s | sponsor=%s" % (
            g("application_number"), g("sponsor_name"))
    return json.dumps(rec, ensure_ascii=False)[:200]


if __name__ == "__main__":
    main()
