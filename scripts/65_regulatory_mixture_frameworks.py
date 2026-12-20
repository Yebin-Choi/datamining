# -*- coding: utf-8 -*-
"""
65. 농도가산 귀무모형의 **규제 근거**: 1차 기관 문서에서 축자 인용으로 받아온다

왜 이 레이어가 필요한가
  58 은 농도가산(dose addition)으로 혼합 임계를 예측하고, 62 는 "Bliss 를 쓰려면
  없는 기울기를 가정해야 한다" 는 이유로 그 선택을 변호한다. 그 변호는 정직하지만
  **자료 가용성 논증**이다. 빠진 것은 "이 물질군과 이런 종점에서 용량가산이
  기본값이라는 것을 어느 기관이 어느 문서에서 말하는가" 이다. 여기서 그것을 받아온다.

  47 은 기관 문서의 **서지정보**만 받았다(제목, DOI, PMID). 그 표는 문서가
  존재한다는 것만 말하고 문서가 무엇을 말하는지는 말하지 못한다. 65 는 전문을
  받아 **축자 문장**을 꺼낸다.

방법 — 인용을 만들지 않는다
  문서마다 (anchor 어구, 앞 글자수, 뒤 글자수) 를 적어 두고, 스크립트가 받아온
  전문에서 그 어구를 **찾아서** 주변을 잘라 낸다. 어구가 없으면 인용이 아니라
  gap 행이 나온다. 즉 이 파일에 적힌 어구 자체가 틀렸다면 인용이 조용히
  지어지는 것이 아니라 공백으로 드러난다.

  축자성의 한계: 받아온 전문에 공백 정규화와 유니코드 하이픈/따옴표 통일을
  적용한 뒤 자른다(EFSA 는 U+2010 하이픈과 nbsp 를 쓴다). 따라서 인용은
  **글자 단위로 원문과 같지는 않다** - 공백과 하이픈 모양이 다를 수 있다.
  모든 행의 limitation 에 적는다.

귀속 규율 (#163 에서 배운 것)
  발행 기관(issuing_body)과 질의한 데이터베이스(source_db)는 **다른 열**이다.
  EFSA 문서를 NCBI PMC 에서 받았으면 source_db 는 NCBI PMC 이고 issuing_body 가
  EFSA 다. 이 프로젝트는 EFSA/WHO 를 source_db 자리에 적은 결함을 이미 한 번
  냈다(47 -> 163). 여기서는 섞지 않는다.

차단 (#169 와 같은 성격)
  downloads.regulations.gov 는 이 저장소의 urllib 클라이언트와 에이전트 웹
  열람 도구 **양쪽에** HTTP 403 을 돌려준다. 우회하지 않는다. EPA 의 피레트로이드
  공통기전 판정문(EPA-HQ-OPP-2008-0489-0006)과 2011년 누적위해평가
  (EPA-HQ-OPP-2011-0746) 원문은 그래서 이 레이어에 **없다**. 대신 그 두 문서를
  인용하는 EPA 자신의 최종 결정문서(permethrin Interim Registration Review
  Decision)에서 축자로 받았고, 차단은 65_framework_gaps.csv 에 날짜와 함께 남겼다.
  efsa.onlinelibrary.wiley.com 도 403 이라 EFSA 원문은 NCBI PMC 의 공개접근
  사본에서 받았다.

이 레이어가 **지지하지 않는 것**
  EPA 의 공통기전군도 EFSA 의 신경계 CAG 도 **살충제/농약 활성물질만**의 틀이다.
  디아제팜 같은 의약품은 어느 쪽 틀에도 들어 있지 않다. 그 부재를 단정하지 않고
  **세어서** 적는다(65_cns_drug_absence_scan.csv): 받아온 1차 문서 전부에서
  benzodiazepine / diazepam / opioid 를 세고, 0 이면 0 이라고 적는다.

출력
  data/65_regulatory_documents.csv      받아온 1차 문서 x 취득 결과
  data/65_framework_statements.csv      축자 인용 (이 레이어의 본체)
  data/65_substance_in_framework.csv    이 프로젝트 물질 x 문서별 언급 횟수
  data/65_cns_drug_absence_scan.csv     CNS 억제제 용어의 문서별 출현 횟수
  data/65_framework_gaps.csv            차단, 어구 미발견, 기록된 부재
캐시 data/_cache_layer65.json           해시, 길이, 용어 집계, 잘라 낸 인용만
                                        (문서 전문은 저장하지 않는다)
"""
import datetime
import hashlib
import io
import json
import os
import re
import sys
import urllib.error
import urllib.request

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
CACHE_PATH = os.path.join(DATA, "_cache_layer65.json")
TODAY = datetime.date.today().isoformat()

UA = "datamining-coursework/1.0 (python-urllib)"
TIMEOUT = 90

QUOTE_LIMIT = (
    "Verbatim from the retrieved document after whitespace normalisation and "
    "unification of Unicode hyphens and quotation marks, so the quote is not "
    "byte-identical to the source file. The quote is the document's own wording; "
    "its application to this project's substances is NOT part of the quote.")

PMC_DB = "NCBI PMC open-access full text (E-utilities efetch, db=pmc)"

# ─────────────────────────────────────────────────────────── 1차 문서 정의
# issuing_body 와 source_db 는 끝까지 섞지 않는다.
DOCS = {
    "epa_2000_mixtures_suppl": dict(
        issuing_body="US EPA (Risk Assessment Forum)",
        document_title=("Supplementary Guidance for Conducting Health Risk "
                        "Assessment of Chemical Mixtures"),
        document_identifier="EPA/630/R-00/002",
        issued="2000-08",
        url="https://semspub.epa.gov/work/HQ/100000046.pdf",
        source_db="EPA Superfund document repository (semspub.epa.gov)",
        kind="pdf"),
    "epa_2002_common_mechanism": dict(
        issuing_body="US EPA (Office of Pesticide Programs)",
        document_title=("Guidance on Cumulative Risk Assessment of Pesticide "
                        "Chemicals That Have a Common Mechanism of Toxicity"),
        document_identifier="OPP cumulative risk guidance, January 14, 2002",
        issued="2002-01-14",
        url=("https://www.epa.gov/sites/default/files/2015-07/documents/"
             "guidance_on_common_mechanism.pdf"),
        source_db="EPA website (www.epa.gov)",
        kind="pdf"),
    "epa_2003_cumulative_framework": dict(
        issuing_body="US EPA (Risk Assessment Forum)",
        document_title="Framework for Cumulative Risk Assessment",
        document_identifier="EPA/630/P-02/001F",
        issued="2003-05",
        url=("https://www.epa.gov/sites/default/files/2014-11/documents/"
             "frmwrk_cum_risk_assmnt.pdf"),
        source_db="EPA website (www.epa.gov)",
        kind="pdf"),
    "epa_2006_pyrethrins_red": dict(
        issuing_body="US EPA (Special Review and Reregistration Division)",
        document_title="Reregistration Eligibility Decision for Pyrethrins",
        document_identifier="EPA 738-R-06-004, List B, Case No. 2580",
        issued="2006-06",
        url=("https://www3.epa.gov/pesticides/chem_search/reg_actions/"
             "reregistration/red_PC-069001_7-Jun-06.pdf"),
        source_db="EPA pesticide chemical search (www3.epa.gov)",
        kind="pdf"),
    "epa_2020_permethrin_id": dict(
        issuing_body="US EPA (Pesticide Re-evaluation Division)",
        document_title="Permethrin Interim Registration Review Decision",
        document_identifier=("Case Number 2510, docket EPA-HQ-OPP-2011-0039, "
                             "signed 09/23/2020"),
        issued="2020-09",
        url=("https://www.epa.gov/sites/default/files/2020-10/documents/"
             "permethrin-reg-review-id.pdf"),
        source_db="EPA website (www.epa.gov)",
        kind="pdf"),
    "epa_2011_pyrethroid_news": dict(
        issuing_body="US EPA (Office of Pesticide Programs)",
        document_title=("Pyrethrins/Pyrethroid Cumulative Risk Assessment "
                        "Confirms Safety of Current Uses; Supports "
                        "Consideration of New Uses"),
        document_identifier="OPP pesticide news story, For Release: November 9, 2011",
        issued="2011-11-09",
        url="https://archive.epa.gov/pesticides/news/web/html/pyrethrins.html",
        source_db="EPA web archive (archive.epa.gov)",
        kind="html"),
    "epa_snapshot_pyrethroids_page": dict(
        issuing_body="US EPA (Office of Pesticide Programs)",
        document_title="Pyrethrins and Pyrethroids (Ingredients Used in Pesticide Products)",
        document_identifier=("EPA web page as archived in the 19 January 2017 "
                             "snapshot; no EPA document number"),
        issued="2017-01-19",
        url=("https://19january2017snapshot.epa.gov/ingredients-used-pesticide-"
             "products/pyrethrins-and-pyrethroids_.html"),
        source_db="EPA 19 January 2017 web snapshot (19january2017snapshot.epa.gov)",
        kind="html"),
    "who_ipcs_2009_harmproj7": dict(
        issuing_body="WHO/IPCS (with ILO and UNEP)",
        document_title=("Assessment of Combined Exposures to Multiple Chemicals: "
                        "Report of a WHO/IPCS International Workshop on "
                        "Aggregate/Cumulative Risk Assessment"),
        document_identifier="IPCS Harmonization Project Document No. 7",
        issued="2009",
        url="https://inchem.org/documents/harmproj/harmproj/harmproj7.pdf",
        source_db="IPCS INCHEM (inchem.org)",
        kind="pdf"),
    "efsa_2019_mixtox_guidance": dict(
        issuing_body="EFSA Scientific Committee",
        document_title=("Guidance on harmonised methodologies for human health, "
                        "animal health and ecological risk assessment of combined "
                        "exposure to multiple chemicals"),
        document_identifier="EFSA Journal 2019;17(3):5634, doi:10.2903/j.efsa.2019.5634",
        issued="2019-03",
        url="https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7009070/",
        source_db=PMC_DB,
        pmcid="7009070",
        kind="pmc"),
    "efsa_2019_cag_nervous_system": dict(
        issuing_body="EFSA",
        document_title=("Establishment of cumulative assessment groups of "
                        "pesticides for their effects on the nervous system"),
        document_identifier="EFSA Journal 2019;17(9):5800, doi:10.2903/j.efsa.2019.5800",
        issued="2019-09-17",
        url="https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7009249/",
        source_db=PMC_DB,
        pmcid="7009249",
        kind="pmc"),
    "efsa_2020_cra_acute_nervous": dict(
        issuing_body="EFSA",
        document_title=("Cumulative dietary risk characterisation of pesticides "
                        "that have acute effects on the nervous system"),
        document_identifier="EFSA Journal 2020;18(4):6087, doi:10.2903/j.efsa.2020.6087",
        issued="2020-04-29",
        url="https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7448057/",
        source_db=PMC_DB,
        pmcid="7448057",
        kind="pmc"),
}

# 차단되는 것을 아는 채로 **그래도 시도한다**. 403 이 날짜와 함께 기록되어야
# 보고서가 "재실행으로 재현되지 않는 행" 을 특정할 수 있다.
BLOCKED_ATTEMPTS = [
    dict(doc="EPA pyrethroid common mechanism determination",
         identifier="EPA-HQ-OPP-2008-0489-0006",
         issuing_body="US EPA (Office of Pesticide Programs)",
         url="https://downloads.regulations.gov/EPA-HQ-OPP-2008-0489-0006/content.pdf",
         source_db="regulations.gov document downloads (downloads.regulations.gov)",
         why=("The determination itself that pyrethroids and pyrethrins form a "
              "common mechanism group. EPA's own decision documents cite this "
              "docket id for the grouping; the primary text is only in the docket.")),
    dict(doc="EPA Pyrethrins/Pyrethroid Cumulative Risk Assessment (2011)",
         identifier="EPA-HQ-OPP-2011-0746",
         issuing_body="US EPA (Office of Pesticide Programs)",
         url="https://downloads.regulations.gov/EPA-HQ-OPP-2011-0746-0003/content.pdf",
         source_db="regulations.gov document downloads (downloads.regulations.gov)",
         why=("The cumulative risk assessment itself, which would state the "
              "relative potency factors and the index chemical used for the "
              "pyrethroid group.")),
    dict(doc="EFSA Journal publisher copy of the nervous-system CAG report",
         identifier="doi:10.2903/j.efsa.2019.5800",
         issuing_body="EFSA",
         url="https://efsa.onlinelibrary.wiley.com/doi/10.2903/j.efsa.2019.5800",
         source_db="Wiley Online Library (efsa.onlinelibrary.wiley.com)",
         why=("The publisher-of-record copy. Mitigated: the same article's "
              "open-access full text was retrieved from NCBI PMC instead, and "
              "every EFSA quote in this layer carries NCBI PMC as source_db.")),
]

# ───────────────────────────────────────────── 꺼낼 문장 (anchor 로 찾는다)
# (doc, statement_id, framework_question, anchor, before, after)
EXTRACTS = [
    # --- 용량가산이 왜 기본값인가 -------------------------------------
    ("epa_2000_mixtures_suppl", "epa2000_criterion_similar_vs_different",
     "when_dose_addition_applies",
     "concentration addition (also termed dose addition) applies", 180, 320),
    ("epa_2000_mixtures_suppl", "epa2000_defaults_similar_dissimilar",
     "dose_addition_as_default",
     "For the component chemicals in a mixture that show", 0, 420),
    ("epa_2000_mixtures_suppl", "epa2000_dose_addition_requirements",
     "dose_addition_assumptions",
     "Dose addition is different from response addition because two assumptions are",
     0, 420),
    ("epa_2000_mixtures_suppl", "epa2000_primary_criterion",
     "when_dose_addition_applies",
     "The primary criterion for choosing from dose or response addition", 0, 430),
    ("epa_2000_mixtures_suppl", "epa2000_clone_requirement",
     "dose_addition_assumptions",
     "two chemicals are dose additive if chemical B is functionally a", 60, 480),

    ("epa_2002_common_mechanism", "epa2002_dose_addition_default",
     "dose_addition_as_default",
     "Therefore, dose addition is an Agency default assumption", 540, 240),
    ("epa_2002_common_mechanism", "epa2002_response_addition_footnote",
     "when_dose_addition_does_not_apply",
     "In contrast to dose addition, response addition applies when chemicals act on",
     0, 200),
    ("epa_2002_common_mechanism", "epa2002_recommends_dose_addition",
     "dose_addition_as_default",
     "The guidance recommends use of dose addition for determining the", 0, 330),
    ("epa_2002_common_mechanism", "epa2002_cmg_definition",
     "grouping_criterion",
     "Common Mechanism of Toxicity pertains to two or more pesticide chemicals", 0, 230),
    ("epa_2002_common_mechanism", "epa2002_dose_additivity_definition",
     "dose_addition_as_default",
     "Dose Additivity is the Agency's assumption when evaluating the joint risk of",
     0, 420),

    ("epa_2003_cumulative_framework", "epa2003_similarity_dose_addition",
     "grouping_criterion",
     "Toxicologic Similarity. In the second situation, the stressors are grouped", 0, 430),
    ("epa_2003_cumulative_framework", "epa2003_independence_response_addition",
     "when_dose_addition_does_not_apply",
     "then independence means", 120, 430),
    ("epa_2003_cumulative_framework", "epa2003_no_interaction_definition",
     "dose_addition_as_default",
     # normalise() 가 굽은 따옴표를 곧은 것으로 바꾸므로 anchor 도 곧은 따옴표여야
     # 한다. 첫 판은 U+201C 를 그대로 적어 어구를 못 찾았고, 인용이 지어지는 대신
     # anchor_not_found 로 드러났다. 가드가 작동한 것이다.
     'has selected "dose addition" as the primary "no interaction" definition',
     120, 260),

    # --- 피레트로이드를 공통기전군으로 다루는가 -------------------------
    ("epa_2020_permethrin_id", "epa2020_pyrethroid_cmg",
     "pyrethroid_common_mechanism_group",
     "The Agency has determined that the pyrethroids and pyrethrins share a common",
     0, 460),
    ("epa_2020_permethrin_id", "epa2020_sodium_channel",
     "pyrethroid_mechanism",
     "Permethrin works by keeping sodium channels in neuronal membranes open", 110, 260),
    ("epa_2011_pyrethroid_news", "epa2011_cmg_identified_2009",
     "pyrethroid_common_mechanism_group",
     "In 2009, EPA identified the pyrethroid chemicals as having a common mechanism",
     0, 320),

    # --- PBO 를 규제기관은 어떻게 다루는가 -----------------------------
    ("epa_2006_pyrethrins_red", "epa2006_pbo_not_quantified_human",
     "pbo_synergist_in_regulation",
     "EPA considered the possibility for increased toxicity due to the presence of synergists",
     0, 620),
    ("epa_2006_pyrethrins_red", "epa2006_pbo_aquatic_mixture_toxicity",
     "pbo_synergist_in_regulation",
     "Toxicity tests on the formulated product", 0, 460),
    ("epa_snapshot_pyrethroids_page", "epa_snapshot_synergists_no_effect",
     "pbo_synergist_in_regulation",
     "Most pyrethrins and some pyrethroid products are formulated with synergists",
     0, 300),
    ("efsa_2019_mixtox_guidance", "efsa2019_pbo_full_response_data",
     "pbo_synergist_in_regulation",
     "Relevant synergistic effects with full response data include piperonyl butoxide",
     0, 300),

    # --- WHO/IPCS -----------------------------------------------------
    ("who_ipcs_2009_harmproj7", "whoipcs_tier1_dose_addition_assumed",
     "dose_addition_as_default",
     "there is no evidence of interaction, dose addition is assumed", 330, 180),
    ("who_ipcs_2009_harmproj7", "whoipcs_simple_similar_action",
     "when_dose_addition_applies",
     "Simple similar action refers to chemicals that cause toxicity through a common",
     0, 330),
    ("who_ipcs_2009_harmproj7", "whoipcs_simple_dissimilar_action",
     "when_dose_addition_does_not_apply",
     "Simple dissimilar action is assumed when chemicals cause a common health effect",
     0, 420),

    # --- EFSA ---------------------------------------------------------
    ("efsa_2019_mixtox_guidance", "efsa2019_dose_addition_default",
     "dose_addition_as_default",
     "The Scientific Committee recommends adoption of the mixture assessment concept",
     0, 520),
    ("efsa_2019_mixtox_guidance", "efsa2019_ideal_restriction_same_endpoint",
     "dose_addition_assumptions",
     "the application of dose addition is restricted to toxicity data on the same endpoint",
     120, 480),
    ("efsa_2019_mixtox_guidance", "efsa2019_pragmatic_grouping_grounds",
     "grouping_criterion",
     "this criterion of similar action is often relaxed and the mixture components",
     0, 330),
    # 62 가 재어 놓은 것과 직접 비교되는 진술: 모형 선택이 예측을 얼마나 움직이는가.
    ("efsa_2019_mixtox_guidance", "efsa2019_ca_vs_ia_difference_magnitude",
     "how_far_apart_the_two_models_are",
     "the prediction differences between the two concepts rarely exceed", 0, 400),
    ("efsa_2019_mixtox_guidance", "efsa2019_mechanistically_unjustified",
     "when_dose_addition_does_not_apply",
     "Although it is mechanistically unjustified to apply the dose addition model",
     320, 220),

    ("efsa_2019_cag_nervous_system", "efsa2019_cag_five_effects",
     "nervous_system_cumulative_assessment_group",
     "Cumulative assessment groups of pesticides have been established for five effects",
     0, 330),
    ("efsa_2019_cag_nervous_system", "efsa2019_pyrethroid_vgsc_class",
     "nervous_system_cumulative_assessment_group",
     "Pyrethrins and pyrethroid ester insecticides (bind to the voltage", 0, 560),
    ("efsa_2019_cag_nervous_system", "efsa2019_same_effect_different_moa",
     "when_dose_addition_applies",
     "Although dose addition is expected in principle when chemicals in a mixture act",
     0, 560),
    ("efsa_2019_cag_nervous_system", "efsa2019_cag_scope_active_substances",
     "grouping_criterion",
     "the forthcoming CRAs will be performed using exclusively the active substances",
     0, 330),
    ("efsa_2020_cra_acute_nervous", "efsa2020_cra_under_dose_addition",
     "dose_addition_as_default",
     "The CRAs conducted in this report were carried out under the assumption of dose addition",
     0, 230),
]

# CNS 억제제가 어느 틀에도 없다는 **부재를 세기 위한** 용어
CNS_TERMS = ["benzodiazepine", "diazepam", "opioid", "opiate", "morphine",
             "medicinal product", "pharmaceutical", "human medicine",
             "gaba-a", "gabaa receptor"]

# 이 프로젝트의 물질이 규제 틀 안에 이름으로 들어 있는가.
# 표기가 다른 것은 검색명을 따로 적고 그 사실을 행에 남긴다.
SEARCH_NAME = {
    "Piperonyl butoxide (PBO)": "piperonyl butoxide",
    "\u03b1-Cypermethrin": "alpha-cypermethrin",
    "Zeta-Cypermethrin": "zeta-cypermethrin",
    "Lambda-cyhalothrin": "lambda-cyhalothrin",
    "d-Phenothrin": "d-phenothrin",
}
# 물질명을 찾아볼 문서. 틀을 정의하는 문서만 본다.
MEMBERSHIP_DOCS = ["efsa_2019_cag_nervous_system", "epa_snapshot_pyrethroids_page",
                   "epa_2020_permethrin_id", "epa_2002_common_mechanism",
                   "epa_2003_cumulative_framework", "who_ipcs_2009_harmproj7",
                   "efsa_2019_mixtox_guidance"]


# ───────────────────────────────────────────────────────────── 보조 함수
def load_cache():
    if os.path.exists(CACHE_PATH):
        with open(CACHE_PATH, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_cache(c):
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(c, f, ensure_ascii=False, indent=1, sort_keys=True)


def normalise(s):
    """공백 정규화 + 유니코드 하이픈/따옴표 통일. 인용의 축자성 한계가 여기서 생긴다."""
    s = s.replace("\u00a0", " ")
    for ch in "\u00ad\u2010\u2011\u2012\u2013\u2014\u2212":
        s = s.replace(ch, "-")
    s = s.replace("\u2019", "'").replace("\u2018", "'")
    s = s.replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", s).strip()


def http_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    r = urllib.request.urlopen(req, timeout=TIMEOUT)
    return r.status, r.read()


def html_to_text(b):
    t = b.decode("utf-8", "replace")
    t = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", t)
    t = re.sub(r"(?is)<[^>]+>", " ", t)
    import html as _html
    return _html.unescape(t)


def pdf_to_text(b):
    from pdfminer.high_level import extract_text   # pdfminer.six
    return extract_text(io.BytesIO(b))


def fetch_doc(key, meta):
    """전문을 받아 (정규화 텍스트, status, 받은 바이트의 sha256) 를 돌려준다.

    변경 감시는 **받은 바이트**의 해시로 한다. 추출 텍스트의 해시로 하면 안 된다 -
    pdfminer 는 수식 안의 아래첨자 글리프 순서를 실행마다 다르게 내놓는 경우가
    있어(EPA/630/R-00/002 의 식 (3-3) 에서 A1/A2 가 뒤바뀐다) 같은 파일인데도
    텍스트 해시가 달라진다. 바이트가 같으면 같은 문서다. anchor 위치는
    두 추출에서 동일했으므로 인용 자체는 흔들리지 않는다.
    """
    if meta["kind"] == "pmc":
        url = ("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
               "?db=pmc&id=%s&retmode=xml&tool=dswu-datamining-final" % meta["pmcid"])
    else:
        url = meta["url"]
    try:
        status, raw = http_get(url)
    except urllib.error.HTTPError as e:
        return None, "HTTP %d" % e.code, ""
    except Exception as e:                                 # 타임아웃, DNS 등
        return None, type(e).__name__, ""
    raw_sha = hashlib.sha256(raw).hexdigest()

    try:
        if meta["kind"] == "pdf":
            text = pdf_to_text(raw)
        elif meta["kind"] == "pmc":
            text = re.sub(r"(?is)<[^>]+>", " ", raw.decode("utf-8", "replace"))
            import html as _html
            text = _html.unescape(text)
        else:
            text = html_to_text(raw)
    except ImportError:
        return None, "pdfminer_missing", ""
    except Exception as e:
        return None, "extract_" + type(e).__name__, ""

    return normalise(text), "HTTP %s" % status, raw_sha


def cut(text, anchor, before, after):
    """anchor 를 찾아 주변을 자른다. 단어 중간에서 끊기지 않게 공백까지 민다."""
    i = text.find(anchor)
    if i < 0:
        return None, -1
    a = max(0, i - before)
    b = min(len(text), i + len(anchor) + after)
    if a > 0:
        j = text.find(" ", a)
        a = j + 1 if 0 <= j < i else a
    if b < len(text):
        j = text.rfind(" ", i, b)
        b = j if j > i else b
    return text[a:b].strip(), i


# ─────────────────────────────────────────────────────────────── 본체
def main():
    print("65. 혼합 위해평가의 규제 근거\n")
    cache = load_cache()
    texts, docrows, gaps = {}, [], []

    # 1. 1차 문서 취득
    for key, meta in DOCS.items():
        text, status, raw_sha = fetch_doc(key, meta)
        retrieval_note = "pipeline urllib client (python-urllib), live fetch"
        entry = cache.get(key)

        if text is None:
            if entry:
                # 캐시에는 전문이 없다. 집계와 인용만 들어 있다.
                retrieval_note = ("live fetch failed on this run (%s); figures and "
                                  "quotes served from the committed cache "
                                  "data/_cache_layer65.json" % status)
                gaps.append(dict(stage="fetch", gap_type="live_fetch_failed",
                                 document=meta["document_title"],
                                 identifier=meta["document_identifier"],
                                 issuing_body=meta["issuing_body"],
                                 source_db=meta["source_db"],
                                 source_url=meta["url"], retrieved_date=TODAY,
                                 detail="%s; cached extraction reused" % status,
                                 retrieval_note=retrieval_note))
            else:
                gaps.append(dict(stage="fetch", gap_type="access_blocked",
                                 document=meta["document_title"],
                                 identifier=meta["document_identifier"],
                                 issuing_body=meta["issuing_body"],
                                 source_db=meta["source_db"],
                                 source_url=meta["url"], retrieved_date=TODAY,
                                 detail=("%s and no cached extraction exists, so "
                                         "this document contributes nothing to "
                                         "this run" % status),
                                 retrieval_note="pipeline urllib client; not circumvented"))
            docrows.append(dict(doc_key=key, fetch_status=status, n_chars=0,
                                sha256="", **{k: v for k, v in meta.items()
                                              if k not in ("kind", "pmcid")}))
            print("   %-32s %s" % (key, status))
            continue

        texts[key] = text
        sha = raw_sha
        prev = (entry or {}).get("sha256")
        if prev and prev != sha:
            gaps.append(dict(stage="fetch", gap_type="document_text_changed",
                             document=meta["document_title"],
                             identifier=meta["document_identifier"],
                             issuing_body=meta["issuing_body"],
                             source_db=meta["source_db"], source_url=meta["url"],
                             retrieved_date=TODAY,
                             detail=("the sha256 of the bytes served for this "
                                     "document differs from the cached one "
                                     "(%s -> %s); the quotes below come from "
                                     "today's copy" % (prev[:12], sha[:12])),
                             retrieval_note=retrieval_note))
        cache[key] = dict(sha256=sha, n_chars=len(text), status=status,
                          fetched=TODAY, terms={}, substances={}, quotes={})
        docrows.append(dict(doc_key=key, fetch_status=status, n_chars=len(text),
                            sha256=sha, **{k: v for k, v in meta.items()
                                           if k not in ("kind", "pmcid")}))
        print("   %-32s %s  %d chars" % (key, status, len(text)))

    # 2. 차단되는 것을 아는 채로 시도하고 날짜와 함께 기록한다
    print("\n차단 확인 (우회하지 않는다):")
    for b in BLOCKED_ATTEMPTS:
        try:
            status, raw = http_get(b["url"])
            detail = ("HTTP %s, %d bytes: the block recorded on earlier runs did "
                      "NOT recur. This row is kept so the change is visible; the "
                      "document is still not extracted by this layer."
                      % (status, len(raw)))
            gap_type = "access_recovered_not_extracted"
        except urllib.error.HTTPError as e:
            detail = "HTTP %d on %s" % (e.code, TODAY)
            gap_type = "access_blocked"
        except Exception as e:
            detail = "%s on %s" % (type(e).__name__, TODAY)
            gap_type = "access_blocked"
        print("   %-14s %s" % (b["identifier"], detail.split(":")[0]))
        gaps.append(dict(stage="fetch", gap_type=gap_type, document=b["doc"],
                         identifier=b["identifier"], issuing_body=b["issuing_body"],
                         source_db=b["source_db"], source_url=b["url"],
                         retrieved_date=TODAY,
                         detail="%s. What it would have contributed: %s"
                                % (detail, b["why"]),
                         retrieval_note=("pipeline urllib client; bot detection and "
                                         "rate limits were not circumvented")))

    # 3. 축자 인용
    print("\n축자 인용:")
    stmts = []
    for doc, sid, question, anchor, before, after in EXTRACTS:
        meta = DOCS[doc]
        if doc not in texts:
            cached = (cache.get(doc) or {}).get("quotes", {}).get(sid)
            if cached:
                stmts.append(dict(
                    statement_id=sid, framework_question=question,
                    issuing_body=meta["issuing_body"],
                    document_title=meta["document_title"],
                    document_identifier=meta["document_identifier"],
                    document_issued=meta["issued"], anchor_phrase=anchor,
                    verbatim_quote=cached["quote"], char_offset=cached["offset"],
                    source_db=meta["source_db"], source_url=meta["url"],
                    retrieved_date=TODAY, limitation=QUOTE_LIMIT,
                    retrieval_note=("served from the committed cache "
                                    "data/_cache_layer65.json; the live fetch "
                                    "failed on this run")))
                continue
            gaps.append(dict(stage="extract", gap_type="document_unavailable",
                             document=meta["document_title"], identifier=sid,
                             issuing_body=meta["issuing_body"],
                             source_db=meta["source_db"], source_url=meta["url"],
                             retrieved_date=TODAY,
                             detail="the document was not retrieved, so this "
                                    "statement has no quote",
                             retrieval_note="pipeline urllib client"))
            continue

        quote, off = cut(texts[doc], anchor, before, after)
        if quote is None:
            gaps.append(dict(stage="extract", gap_type="anchor_not_found",
                             document=meta["document_title"], identifier=sid,
                             issuing_body=meta["issuing_body"],
                             source_db=meta["source_db"], source_url=meta["url"],
                             retrieved_date=TODAY,
                             detail=("the anchor phrase %r is not in the retrieved "
                                     "text, so NO quote is written for this "
                                     "statement" % anchor),
                             retrieval_note="pipeline urllib client"))
            continue
        cache[doc]["quotes"][sid] = dict(quote=quote, offset=off)
        stmts.append(dict(
            statement_id=sid, framework_question=question,
            issuing_body=meta["issuing_body"],
            document_title=meta["document_title"],
            document_identifier=meta["document_identifier"],
            document_issued=meta["issued"], anchor_phrase=anchor,
            verbatim_quote=quote, char_offset=off,
            source_db=meta["source_db"], source_url=meta["url"],
            retrieved_date=TODAY, limitation=QUOTE_LIMIT,
            retrieval_note="pipeline urllib client (python-urllib), live fetch"))

    st = pd.DataFrame(stmts)
    print("   %d행 / 요청 %d건" % (len(st), len(EXTRACTS)))
    if not st.empty:
        for k, v in st.framework_question.value_counts().items():
            print("     %-42s %d" % (k, v))

    # 4. CNS 억제제 용어의 부재를 **세어서** 적는다
    scan = []
    for key, text in texts.items():
        low = text.lower()
        counts = {t: low.count(t) for t in CNS_TERMS}
        cache[key]["terms"] = counts
        for t, n in counts.items():
            scan.append(dict(
                document_title=DOCS[key]["document_title"],
                document_identifier=DOCS[key]["document_identifier"],
                issuing_body=DOCS[key]["issuing_body"], term=t, n_occurrences=n,
                document_n_chars=len(text),
                source_db=DOCS[key]["source_db"], source_url=DOCS[key]["url"],
                retrieved_date=TODAY,
                limitation=("A term count over the retrieved text. Zero means the "
                            "string does not occur in this document, not that the "
                            "issuing body has no view on the substance class. "
                            "Case-insensitive substring match on normalised text."),
                retrieval_note="pipeline urllib client (python-urllib), live fetch"))
    sc = pd.DataFrame(scan)

    # 부재는 단정하지 않고 집계에서 끌어낸다
    if not sc.empty:
        drug_terms = ["benzodiazepine", "diazepam", "opioid", "opiate", "morphine"]
        d = sc[sc.term.isin(drug_terms)]
        total = int(d.n_occurrences.sum())
        gaps.append(dict(
            stage="absence", gap_type="no_authority_grouping_found",
            document="all %d primary documents retrieved by this layer" % len(texts),
            identifier="; ".join(sorted(
                DOCS[k]["document_identifier"] for k in texts)),
            issuing_body="US EPA; WHO/IPCS; EFSA",
            source_db="; ".join(sorted({DOCS[k]["source_db"] for k in texts})),
            source_url="", retrieved_date=TODAY,
            detail=("Searched for benzodiazepine, diazepam, opioid, opiate and "
                    "morphine across %d characters of retrieved primary text: %d "
                    "occurrences in total. No retrieved framework places CNS "
                    "depressants and insecticides in one assessment group; EPA's "
                    "common mechanism group and EFSA's nervous-system CAGs are "
                    "defined over pesticide chemicals / active substances only."
                    % (int(sc.drop_duplicates('document_identifier')
                             .document_n_chars.sum()), total)),
            retrieval_note=("computed from the term scan in "
                            "65_cns_drug_absence_scan.csv, not asserted")))

    # 5. 이 프로젝트의 물질이 틀 안에 이름으로 있는가
    mem = []
    subs = []
    for f, arm in (("46_insecticide_ice_neuro.csv", "insecticide"),
                   ("23_ice_neuro_endpoints.csv", "drug")):
        p = os.path.join(DATA, f)
        if os.path.exists(p):
            s = pd.read_csv(p, encoding="utf-8-sig", low_memory=False)
            subs += [(x, arm, f) for x in sorted(s.substance.dropna().unique())]
        else:
            gaps.append(dict(stage="membership", gap_type="input_file_missing",
                             document=f, identifier="", issuing_body="",
                             source_db="", source_url="", retrieved_date=TODAY,
                             detail="substance list unavailable, so the %s arm is "
                                    "not checked against the frameworks" % arm,
                             retrieval_note=""))
    for name, arm, src in subs:
        needle = SEARCH_NAME.get(name, name).lower()
        renamed = name if needle != name.lower() else ""
        for key in MEMBERSHIP_DOCS:
            if key not in texts:
                continue
            n = texts[key].lower().count(needle)
            mem.append(dict(
                substance=name, arm=arm, substance_list_file=src,
                search_name=needle, search_name_differs_from_substance=bool(renamed),
                document_title=DOCS[key]["document_title"],
                document_identifier=DOCS[key]["document_identifier"],
                issuing_body=DOCS[key]["issuing_body"],
                n_occurrences=n, named_in_document=bool(n),
                source_db=DOCS[key]["source_db"], source_url=DOCS[key]["url"],
                retrieved_date=TODAY,
                limitation=("Being named in a document is not membership of an "
                            "assessment group: a substance can be named in a "
                            "reference list, a use table or an exclusion. Read the "
                            "quote rows for what the grouping statement actually "
                            "says. A count of 0 means the name as spelled here "
                            "does not occur."),
                retrieval_note="pipeline urllib client (python-urllib), live fetch"))
    mm = pd.DataFrame(mem)
    if not mm.empty:
        for key in MEMBERSHIP_DOCS:
            g = mm[mm.document_identifier == DOCS[key]["document_identifier"]]
            if len(g):
                cache.setdefault(key, {}).setdefault("substances", {})
                cache[key]["substances"] = {r.substance: int(r.n_occurrences)
                                            for _, r in g.iterrows()}

    # 6. 쓰기
    dr = pd.DataFrame(docrows)
    for c, v in (("retrieved_date", TODAY),
                 ("limitation", ("One row per primary document this layer tried to "
                                 "retrieve. sha256 is of the bytes served, not of "
                                 "the extracted text: pdfminer orders subscript "
                                 "glyphs inside displayed equations differently "
                                 "between runs, so a text hash would change while "
                                 "the file did not. n_chars counts the normalised "
                                 "text the extraction produced, which depends on "
                                 "the PDF text layer, not on the page count.")),
                 ("retrieval_note", "pipeline urllib client (python-urllib)")):
        dr[c] = v
    dr = dr.rename(columns={"url": "source_url"})
    dr.to_csv(os.path.join(DATA, "65_regulatory_documents.csv"),
              index=False, encoding="utf-8-sig")
    st.to_csv(os.path.join(DATA, "65_framework_statements.csv"),
              index=False, encoding="utf-8-sig")
    sc.to_csv(os.path.join(DATA, "65_cns_drug_absence_scan.csv"),
              index=False, encoding="utf-8-sig")
    mm.to_csv(os.path.join(DATA, "65_substance_in_framework.csv"),
              index=False, encoding="utf-8-sig")
    gp = pd.DataFrame(gaps)
    if "limitation" not in gp.columns:
        gp["limitation"] = ""
    gp["limitation"] = ("A gap is a result. Blocked access, a missing anchor and a "
                        "documented absence are three different things and carry "
                        "three different gap_type values.")
    gp.to_csv(os.path.join(DATA, "65_framework_gaps.csv"),
              index=False, encoding="utf-8-sig")
    save_cache(cache)

    print("\n물질 x 문서 언급 %d행" % len(mm))
    if not mm.empty:
        named = mm[mm.named_in_document]
        print("   이름이 등장하는 (물질, 문서) 조합: %d" % len(named))
        for key in MEMBERSHIP_DOCS:
            ident = DOCS[key]["document_identifier"]
            g = named[named.document_identifier == ident]
            if len(g):
                print("     %-46s %s" % (key, ", ".join(sorted(g.substance))))
    print("\n용어 집계 %d행" % len(sc))
    if not sc.empty:
        s = sc.groupby("term").n_occurrences.sum().sort_values(ascending=False)
        print("   " + "  ".join("%s=%d" % (k, v) for k, v in s.items()))
    print("\n공백/차단 %d행" % len(gp))
    for k, v in gp.gap_type.value_counts().items():
        print("     %-34s %d" % (k, v))


if __name__ == "__main__":
    main()
