# -*- coding: utf-8 -*-
"""
층 63. 사람이 실제로 가지고 있는 **노출 농도**. PBO 와 피레트로이드.

왜 이 레이어가 필요한가
  60 번은 PBO 의 사람 CYP3A4 IC50 을 3,000 nM 로 적고, 그 값이 FDA 가 중등도~
  강력으로 분류한 임상 CYP3A 저해제들의 시험관 역가 범위 **안에** 든다는 것을
  보였다. 그 문장은 지금 **순위 이상의 어떤 것도 아니다.** 이유는 하나다.

      이 프로젝트의 누구도 사람이 PBO 를 **얼마나** 가지고 있는지 모른다.

  농도가 없으면 예측이 없다. IC50 3,000 nM 은 "효소 주변 비결합 농도가
  3,000 nM 일 때 활성이 절반이 된다"는 뜻이고, 사람의 그 농도가 3 nM 인지
  3,000 nM 인지를 모르면 저해가 일어나는지 아닌지를 말할 수 없다. 60 번의
  limitation 이 "human exposure ... is not characterised in this project" 라고
  적어 둔 것이 바로 이 구멍이다. 이 레이어는 그 구멍을 **메우려고 시도하고,
  메워지는 부분과 메워지지 않는 부분을 분리해서 기록한다.**

무엇을 모았는가
  1. 생체모니터링(측정). CDC NHANES 의 요중 피레트로이드 대사체.
     공개 XPT 파일을 받아 **조사가중치로 기하평균과 백분위수를 직접 계산**한다.
     주기별 · 하위집단별로 낸다. CDC 가 발표한 표를 옮긴 것이 아니라 우리가
     1차 파일에서 계산한 값이며, 그 사실을 value_basis 에 적는다.
  2. NHANES 가 PBO 를 쟀는가. 실험실 변수 목록 전체를 받아 문자열로 센다.
     세어 본 결과가 0이면 그 0을 gap 행으로 남긴다. 안 찾은 것과 없는 것은
     다른 진술이다.
  3. 실내/주거 노출(측정). 가정용 살충제 사용 후의 공기 · 표면 wipe · 먼지
     농도. Europe PMC 초록에서 문장 단위로 뽑는다.
  4. 독성동태(측정 또는 모델). 사람 혈장/혈중 PBO 농도, 흡수율, PBPK 파라미터.
  5. 규제기관 노출 평가(**추정치**). US EPA RED PDF 와 WHO PQT/VCP 문서에서
     모델로 산출한 노출량과 MOE. 측정이 아니므로 value_class 를 따로 둔다.

이 레이어가 지키는 구분 — 프로젝트가 이미 한 번 데인 지점들
  - **측정 vs 추정.** EPA 의 0.150195 mg/m3 는 상자모형이 뱉은 공기 농도이지
    누가 공기를 포집해서 잰 값이 아니다. value_class 로 가른다.
  - **분석물 vs 모화합물.** 요중 3-PBA 는 퍼메트린의 농도가 **아니다.**
    퍼메트린 · 사이퍼메트린 · 델타메트린 · 페노트린 등 3-페녹시벤질 기를 가진
    여러 피레트로이드와 3-PBA 자체의 환경 분해물이 모두 같은 하나의 숫자로
    들어온다. analyte_measured 와 parent_attribution 을 분리해 적는다.
    (#166 에서 대사체 AUC 를 모약물 것으로 읽어 6행이 틀렸던 것과 같은 함정)
  - **NHANES 의 URXCB3 은 cis-DCCA 가 아니다.** 변수 설명이
    "cis-3-(2,2-DIBROMOvinyl)-..." 즉 DBCA 이고, 델타메트린의 대사체다.
    cis-DCCA 는 URXCCC 이고 1999-2002 주기에만 있다. 이름이 비슷하다는
    이유로 섞으면 델타메트린 노출을 퍼메트린 노출로 적게 된다.
  - **환경 농도도 요중 농도도 효소 자리의 농도가 아니다.** 모든 행의
    limitation 에 적는다. 이것이 이 레이어의 결론이기도 하다.

접근 차단
  www.cdc.gov(403), www.epa.gov(404), efsa.europa.eu(429),
  efsa.onlinelibrary.wiley.com(403), regulations.gov(403) 은 이 저장소의 urllib
  클라이언트를 거부한다. 우회하지 않았고 gap 행으로 남긴다. 다만 **규제 수치는
  차단되지 않은 1차 PDF**(archive.epa.gov, extranet.who.int)에서 받으므로
  파이프라인 재실행으로 재현된다. 전사한 문구는 받아 온 PDF 본문에 축자로
  들어 있는지 행마다 자동 검증하고, 검증 결과를 text_verified 에 적는다.

출력 (data/, utf-8-sig)
  63_nhanes_biomonitoring.csv          주기 x 분석물 x 하위집단 x 통계량 1행
  63_nhanes_file_inventory.csv         어느 주기에 어느 분석물이 있었는가
  63_indoor_residential_exposure.csv   실내 공기/먼지/표면 측정 농도 (문헌)
  63_toxicokinetics.csv                사람 혈장/흡수/PBPK 후보 레코드 (문헌)
  63_regulatory_exposure_estimates.csv 규제기관 추정 노출량과 MOE (추정치)
  63_literature_screened.csv           질의별 검색 결과 전부 (부재의 근거)
  63_pbo_enzyme_concentration_verdict.csv  효소 자리 농도를 댈 수 있는가
  63_exposure_gaps.csv                 아무것도 못 받은 것 전부와 사유

재개 가능: 응답과 받은 파일을 data/_cache_layer63/ 에 둔다.
"""
import csv
import datetime
import hashlib
import io
import json
import math
import os
import re
import urllib.error
import urllib.parse
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
CACHE = os.path.join(DATA, "_cache_layer63")
RETRIEVED = datetime.date.today().isoformat()
UA = "datamining-coursework/1.0 (python-urllib)"
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest"
NHANES = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/%d/DataFiles/%s"

os.makedirs(CACHE, exist_ok=True)
GAPS = []
NREQ = [0]

# ------------------------------------------------------------- limitation
LIMIT_CORE = (
    "An external or excreted concentration is NOT a concentration at the enzyme. "
    "A urinary metabolite concentration reports what the body has already "
    "conjugated and thrown away; an air, dust or surface concentration reports "
    "what was in the room. Neither is the unbound concentration of the parent "
    "compound at a hepatic CYP active site, which is the only quantity an IC50 "
    "can be compared against. Converting one into the other needs absorbed "
    "fraction, volume of distribution, clearance, plasma protein binding and a "
    "hepatic model, and this layer records which of those exist and which do not."
)
LIMIT_NHANES = (
    "Survey-weighted geometric mean and percentiles computed in this project from "
    "the public NHANES XPT file named in source_url, using the environmental "
    "subsample weight found in that file. This is NOT a CDC-published figure and "
    "will not match the National Report tables exactly: no Taylor-series or "
    "replicate-weight variance was computed, so no confidence interval is given, "
    "and the sampling strata and PSUs (SDMVSTRA/SDMVPSU) are ignored. Values "
    "below the limit of detection are stored by NHANES as LOD/sqrt(2) and are "
    "used as stored; pct_below_lod says how much of the estimate that is. A "
    "geometric mean computed over a cycle where most results are below the LOD "
    "is mostly an artefact of the LOD. " + LIMIT_CORE
)
LIMIT_ANALYTE = (
    "3-phenoxybenzoic acid (3-PBA) is a shared metabolite of several "
    "3-phenoxybenzyl pyrethroids (permethrin, cypermethrin, deltamethrin, "
    "phenothrin, cyphenothrin and others) and is also an environmental "
    "degradation product of those compounds that can be absorbed as such. A 3-PBA "
    "concentration is therefore not the concentration of any single pyrethroid, "
    "and it is not a concentration of a pyrethroid at all. parent_attribution "
    "records what the analyte can and cannot be attributed to."
)
LIMIT_LIT = (
    "This number was read out of a retrieved Europe PMC title/abstract by "
    "sentence-level pattern matching. value_context preserves the sentence so the "
    "extraction can be checked; do not quote a row whose context you have not "
    "read. The abstract states the number but not necessarily the full design, so "
    "the sampling matrix, the time after application and the population are only "
    "as reliable as the sentence. " + LIMIT_CORE
)
LIMIT_REG = (
    "This is a REGULATORY ESTIMATE, not a measurement. The exposure values are "
    "model output (box models of indoor air, standard-assumption dermal transfer, "
    "default body weights and breathing rates) and the reference values are "
    "toxicological points of departure divided by uncertainty factors. Nobody "
    "sampled a person. value_class separates estimate, default_assumption and "
    "reference_value. The quoted wording is verbatim from the PDF named in "
    "source_url and text_verified records whether this script found that wording "
    "in the PDF it downloaded. " + LIMIT_CORE
)
LIMIT_GAP = (
    "A gap row records that a specific query or fetch returned nothing usable, and "
    "why. Absence here is absence in the queried source under the queried terms on "
    "the retrieval date, not absence in the world."
)


def gap(scope, key, reason, gap_type, source_db, query="", url="", note=""):
    GAPS.append({"scope": scope, "key": key, "query_string": query,
                 "source_db": source_db, "gap_type": gap_type, "reason": reason,
                 "source_url": url, "retrieved_date": RETRIEVED,
                 "retrieval_note": note, "limitation": LIMIT_GAP})


# =========================================================== 네트워크
def fetch(url, fname, binary=True, timeout=300, tries=3):
    """받아서 캐시에 둔다. (로컬경로|None, how)."""
    p = os.path.join(CACHE, fname)
    if os.path.exists(p):
        return p, "cache"
    for i in range(tries):
        NREQ[0] += 1
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                b = r.read()
            if binary:
                open(p, "wb").write(b)
            else:
                open(p, "w", encoding="utf-8").write(b.decode("utf-8", "replace"))
            return p, "network"
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and i < tries - 1:
                import time
                time.sleep(5 * (i + 1))        # 한도를 우회하지 않고 기다린다
                continue
            return None, "http_%d" % e.code
        except Exception as e:
            if i < tries - 1:
                import time
                time.sleep(3 * (i + 1))
                continue
            return None, str(e)[:120]
    return None, "unreachable"


def fetch_json(url, fname, **kw):
    p, how = fetch(url, fname, binary=False, **kw)
    if p is None:
        return None, how
    try:
        return json.load(open(p, encoding="utf-8")), how
    except Exception as e:
        return None, "parse_error:%s" % str(e)[:60]


def strip_tags(t):
    t = re.sub(r"<[^>]{1,60}>", " ", t or "")
    return re.sub(r"\s+", " ", t).strip()


# =========================================================== 1. NHANES
# (주기 라벨, 디렉터리 연도, 파일명, 인구통계 파일명)
NHANES_CYCLES = [
    ("1999-2000", 1999, "LAB26PP", "DEMO"),
    ("2001-2002", 2001, "l26PP_B", "DEMO_B"),
    ("2007-2008", 2007, "UPHOPM_E", "DEMO_E"),
    ("2009-2010", 2009, "UPHOPM_F", "DEMO_F"),
    ("2011-2012", 2011, "UPHOPM_G", "DEMO_G"),
    ("2013-2014", 2013, "UPHOPM_H", "DEMO_H"),
    ("2015-2016", 2015, "UPHOPM_I", "DEMO_I"),
    ("2017-2018", 2017, "UPHOPM_J", "DEMO_J"),
]
# 주기가 있을 법하지만 이 경로에 없는 것. 없다는 것도 기록한다.
NHANES_ABSENT_PROBE = [("2003-2004", 2003, "L26PP_C"), ("2005-2006", 2005, "UPHOPM_D"),
                       ("2019-2020", 2019, "UPHOPM_K"), ("2021-2023", 2021, "UPHOPM_L")]
# 요중 크레아티닌이 살충제 파일에 없는 주기에 쓸 보조 파일
CREAT_FILE = {"2011-2012": (2011, "ALB_CR_G"), "2013-2014": (2013, "ALB_CR_H"),
              "2015-2016": (2015, "ALB_CR_I"), "2017-2018": (2017, "ALB_CR_J")}

# 변수 -> (분석물, 모화합물 귀속, 비고). **라벨 원문을 그대로 확인하고 적었다.**
ANALYTES = {
    "URXOPM": ("3-phenoxybenzoic acid (3-PBA)",
               "shared metabolite of several 3-phenoxybenzyl pyrethroids "
               "(permethrin, cypermethrin, deltamethrin, phenothrin, "
               "cyphenothrin, among others) and also an absorbable environmental "
               "degradate of them; NOT attributable to one parent",
               "project arm ingredients that can produce it: Permethrin, "
               "d-Phenothrin, Cyphenothrin, Zeta-Cypermethrin, alpha-Cypermethrin, "
               "Deltamethrin"),
    "URX4FP": ("4-fluoro-3-phenoxybenzoic acid (4-F-3-PBA)",
               "metabolite of cyfluthrin (and flumethrin); cyfluthrin is NOT an "
               "ingredient of this project's arm",
               "no project arm ingredient produces this analyte"),
    "URXTCC": ("trans-3-(2,2-dichlorovinyl)-2,2-dimethylcyclopropane carboxylic "
               "acid (trans-DCCA)",
               "metabolite of the dichlorovinyl pyrethroids permethrin, "
               "cypermethrin and cyfluthrin; the trans isomer ratio also depends "
               "on the cis/trans composition of the applied product",
               "project arm ingredients that can produce it: Permethrin, "
               "Zeta-Cypermethrin, alpha-Cypermethrin"),
    "URXCCC": ("cis-3-(2,2-dichlorovinyl)-2,2-dimethylcyclopropane carboxylic "
               "acid (cis-DCCA)",
               "metabolite of the dichlorovinyl pyrethroids permethrin, "
               "cypermethrin and cyfluthrin",
               "project arm ingredients that can produce it: Permethrin, "
               "Zeta-Cypermethrin, alpha-Cypermethrin"),
    "URXCB3": ("cis-3-(2,2-dibromovinyl)-2,2-dimethylcyclopropane carboxylic acid "
               "(DBCA)",
               "metabolite of deltamethrin specifically. NOTE: this variable is "
               "frequently mistaken for cis-DCCA because the NHANES short label "
               "reads 'dibromovinyl-dimeth prop carboacid'. It is the DIBROMO "
               "analogue, not the dichloro one. cis-DCCA is URXCCC.",
               "project arm ingredient that produces it: Deltamethrin"),
}
AGE_BINS = [(3, 5, "3-5 y"), (6, 11, "6-11 y"), (12, 19, "12-19 y"),
            (20, 59, "20-59 y"), (60, 150, "60+ y")]
RETH1 = {1: "Mexican American", 2: "Other Hispanic",
         3: "Non-Hispanic White", 4: "Non-Hispanic Black",
         5: "Other Race - Including Multi-Racial"}


def read_xpt(year, fname):
    url = NHANES % (year, fname + ".xpt")
    p, how = fetch(url, "%s.xpt" % fname)
    if p is None:
        return None, how, url
    try:
        return pd.read_sas(p, format="xport"), how, url
    except Exception as e:
        return None, "parse_error:%s" % str(e)[:60], url


def wq(vals, wts, q):
    """가중 백분위수. 가중치 누적이 q 를 넘는 첫 값."""
    o = sorted(zip(vals, wts))
    tot = sum(w for _, w in o)
    if tot <= 0:
        return None
    run = 0.0
    for v, w in o:
        run += w
        if run / tot >= q:
            return v
    return o[-1][0]


def summarise(sub, var, cmt, wcol):
    """한 하위집단, 한 분석물. (통계 dict | None)."""
    d = sub[[var, wcol] + ([cmt] if cmt in sub.columns else [])].dropna(
        subset=[var, wcol])
    d = d[(d[wcol] > 0) & (d[var] > 0)]
    if len(d) < 30:            # 작은 칸은 추정하지 않는다. 숫자를 내는 대신 센다
        return {"n": len(d), "too_small": True}
    v = d[var].astype(float).tolist()
    w = d[wcol].astype(float).tolist()
    sw = sum(w)
    gm = math.exp(sum(wi * math.log(vi) for vi, wi in zip(v, w)) / sw)
    nlod = int((d[cmt] == 1).sum()) if cmt in d.columns else None
    return {"n": len(d), "too_small": False, "gm": gm,
            "p50": wq(v, w, 0.50), "p75": wq(v, w, 0.75),
            "p90": wq(v, w, 0.90), "p95": wq(v, w, 0.95),
            "min": min(v), "max": max(v),
            "n_below_lod": nlod,
            "pct_below_lod": (None if nlod is None else 100.0 * nlod / len(d)),
            "sum_weight": sw}


def nhanes_rows():
    rows, inv = [], []
    for cyc, year, pf, df_name in NHANES_CYCLES:
        lab, how, url = read_xpt(year, pf)
        doc_url = NHANES % (year, pf + ".htm")
        if lab is None:
            gap("biomonitoring", "%s %s" % (cyc, pf), how,
                "access_blocked" if how.startswith("http_4") else "fetch_failed",
                "CDC NHANES public data file", url=url)
            inv.append({"cycle": cyc, "nhanes_file": pf, "status": how,
                        "analytes_present": "", "n_rows": "",
                        "weight_variable": "", "creatinine_source": "",
                        "source_db": "CDC NHANES", "source_url": url,
                        "retrieved_date": RETRIEVED, "limitation": LIMIT_NHANES})
            continue
        dem, dhow, durl = read_xpt(year, df_name)
        if dem is None:
            gap("biomonitoring", "%s %s" % (cyc, df_name), dhow, "fetch_failed",
                "CDC NHANES public data file", url=durl)
            continue
        # 가중치: 이 파일 안의 2년 환경 하위표본 가중치를 쓴다. 이름이 주기마다
        # 다르므로 고르지 않고 찾는다(WTSB2YR / WTSC2YR / WTSPP2YR).
        wcands = [c for c in lab.columns
                  if re.fullmatch(r"WTS[A-Z]{0,2}2YR", c)]
        if not wcands:
            gap("biomonitoring", "%s %s" % (cyc, pf),
                "no 2-year environmental subsample weight column in the file; "
                "columns were %s" % ",".join(list(lab.columns)[:12]),
                "no_survey_weight", "CDC NHANES public data file", url=url)
            continue
        wcol = wcands[0]
        keep = [c for c in ["SEQN", "RIAGENDR", "RIDAGEYR", "RIDRETH1"]
                if c in dem.columns]
        m = lab.merge(dem[keep], on="SEQN", how="left")
        # 크레아티닌
        creat_src = ""
        if "URXUCR" in lab.columns:
            creat_src = "%s (URXUCR in the pesticide file)" % pf
        elif cyc in CREAT_FILE:
            cy, cf = CREAT_FILE[cyc]
            cr, chow, curl = read_xpt(cy, cf)
            if cr is not None and "URXUCR" in cr.columns:
                m = m.merge(cr[["SEQN", "URXUCR"]], on="SEQN", how="left")
                creat_src = "%s (URXUCR)" % cf
            else:
                gap("biomonitoring", "%s creatinine" % cyc,
                    chow if cr is None else "no URXUCR column in %s" % cf,
                    "no_creatinine", "CDC NHANES public data file", url=curl)
        else:
            gap("biomonitoring", "%s creatinine" % cyc,
                "no URXUCR in the pesticide file and no mapped albumin/creatinine "
                "file for this cycle", "no_creatinine", "CDC NHANES", url=url)

        present = [v for v in ANALYTES if v in lab.columns]
        inv.append({"cycle": cyc, "nhanes_file": pf, "status": "ok",
                    "analytes_present": "|".join(
                        "%s=%s" % (v, ANALYTES[v][0]) for v in present),
                    "n_rows": len(lab), "weight_variable": wcol,
                    "creatinine_source": creat_src or "none",
                    "source_db": "CDC NHANES public data file",
                    "source_url": doc_url, "retrieved_date": RETRIEVED,
                    "limitation": LIMIT_NHANES})
        for v in ANALYTES:
            if v not in lab.columns:
                gap("biomonitoring", "%s|%s" % (cyc, v),
                    "this analyte is not a variable in %s, so this cycle does not "
                    "measure it" % pf, "analyte_not_measured_in_this_cycle",
                    "CDC NHANES public data file", url=doc_url)
                continue
            analyte, attrib, arm_note = ANALYTES[v]
            cmt = "URD%sLC" % v[3:]
            groups = [("all", "all participants with a result", m)]
            if "RIAGENDR" in m.columns:
                groups += [("sex", "Male", m[m.RIAGENDR == 1]),
                           ("sex", "Female", m[m.RIAGENDR == 2])]
            if "RIDAGEYR" in m.columns:
                for lo, hi, lab_ in AGE_BINS:
                    groups.append(("age", lab_,
                                   m[(m.RIDAGEYR >= lo) & (m.RIDAGEYR <= hi)]))
            if "RIDRETH1" in m.columns:
                for code, lab_ in RETH1.items():
                    groups.append(("race_ethnicity", lab_,
                                   m[m.RIDRETH1 == code]))
            for gkind, glab, sub in groups:
                for unit, col, basis in [
                        ("ug/L urine", v, "as measured"),
                        ("ug/g creatinine", "_cc", "creatinine-corrected")]:
                    if unit.startswith("ug/g"):
                        if "URXUCR" not in sub.columns:
                            continue
                        s2 = sub.copy()
                        s2["_cc"] = s2[v] / s2["URXUCR"] * 100.0
                        sub2 = s2
                    else:
                        sub2 = sub
                    st = summarise(sub2, col, cmt, wcol)
                    if st is None:
                        continue
                    if st["too_small"]:
                        gap("biomonitoring", "%s|%s|%s=%s|%s"
                            % (cyc, v, gkind, glab, unit),
                            "only %d weighted observations with a positive result; "
                            "no estimate computed for a cell this small" % st["n"],
                            "cell_too_small", "CDC NHANES public data file",
                            url=doc_url)
                        continue
                    rows.append({
                        "cycle": cyc, "nhanes_file": pf,
                        "nhanes_variable": v,
                        "analyte_measured": analyte,
                        "analyte_class": "urinary metabolite",
                        "parent_attribution": attrib,
                        "project_arm_link": arm_note,
                        "matrix": "urine",
                        "population": "US civilian non-institutionalised, NHANES "
                                      "environmental subsample",
                        "subgroup_kind": gkind, "subgroup": glab,
                        "unit": unit, "value_basis": basis,
                        "value_class": "measured",
                        "n": st["n"], "sum_survey_weight": round(st["sum_weight"], 1),
                        "geometric_mean": round(st["gm"], 4),
                        "p50": round(st["p50"], 4), "p75": round(st["p75"], 4),
                        "p90": round(st["p90"], 4), "p95": round(st["p95"], 4),
                        "min": round(st["min"], 4), "max": round(st["max"], 4),
                        "n_below_lod": ("" if st["n_below_lod"] is None
                                        else st["n_below_lod"]),
                        "pct_below_lod": ("" if st["pct_below_lod"] is None
                                          else round(st["pct_below_lod"], 1)),
                        "weight_variable": wcol,
                        "computed_by": "this project, from the public XPT file",
                        "source_db": "CDC NHANES %s (%s), public data file"
                                     % (cyc, pf),
                        "source_url": doc_url,
                        "data_file_url": NHANES % (year, pf + ".xpt"),
                        "retrieved_date": RETRIEVED,
                        "limitation": LIMIT_NHANES + " " + LIMIT_ANALYTE,
                    })
    # 있을 법한데 없는 주기
    for cyc, year, pf in NHANES_ABSENT_PROBE:
        url = NHANES % (year, pf + ".htm")
        p, how = fetch(url, "probe_%s.htm" % pf, binary=False, timeout=60, tries=1)
        found = False
        if p is not None:
            t = open(p, encoding="utf-8").read()
            found = "Page Not Found" not in t
        if not found:
            gap("biomonitoring", "%s %s" % (cyc, pf),
                "no such file at the NHANES public data path (%s), so this cycle "
                "has no pyrethroid metabolite file under this name" % (how),
                "cycle_not_available", "CDC NHANES public data file", url=url)
        else:
            gap("biomonitoring", "%s %s" % (cyc, pf),
                "a file exists at this path but was not in the collected cycle "
                "list; it was not mined", "cycle_found_but_not_mined",
                "CDC NHANES public data file", url=url)
    return rows, inv


def nhanes_pbo_probe():
    """NHANES 가 PBO 를 잰 적이 있는가. 변수 목록 전체를 받아 세어 본다."""
    url = ("https://wwwn.cdc.gov/nchs/nhanes/search/variablelist.aspx"
           "?Component=Laboratory")
    p, how = fetch(url, "nhanes_lab_variablelist.html", binary=False, timeout=300)
    if p is None:
        gap("biomonitoring", "piperonyl butoxide in NHANES", how,
            "access_blocked" if how.startswith("http_") else "fetch_failed",
            "CDC NHANES variable list", url=url)
        return None
    t = open(p, encoding="utf-8").read()
    low = t.lower()
    counts = {k: low.count(k) for k in
              ["piperonyl", "butoxide", "synergist", "phenoxybenzoic",
               "dichlorovnl", "dibromovinyl"]}
    n_rows = len(re.findall(r"<tr", t, re.I))
    if counts["piperonyl"] == 0 and counts["butoxide"] == 0:
        gap("biomonitoring", "piperonyl butoxide in NHANES",
            "the complete NHANES Laboratory variable list (%d table rows, %d "
            "characters) contains the string 'piperonyl' %d times and 'butoxide' "
            "%d times, while 'phenoxybenzoic' occurs %d times. NHANES has never "
            "measured piperonyl butoxide or a PBO metabolite in any cycle's "
            "laboratory component. There is therefore no US biomonitoring "
            "geometric mean for PBO to retrieve."
            % (n_rows, len(t), counts["piperonyl"], counts["butoxide"],
               counts["phenoxybenzoic"]),
            "analyte_never_measured", "CDC NHANES variable list", url=url)
    return counts


# =========================================================== 2. 문헌
ARM = ["piperonyl butoxide", "permethrin", "bifenthrin", "prallethrin",
       "etofenprox", "pyrethrin", "deltamethrin", "cyphenothrin", "phenothrin",
       "transfluthrin", "metofluthrin", "imiprothrin", "cypermethrin",
       "lambda-cyhalothrin"]
ANALYTE_TERMS = ARM + ["3-phenoxybenzoic", "3-PBA", "trans-DCCA", "cis-DCCA",
                       "DCCA", "DBCA", "piperonyl"]

QUERIES = [
    # (축, 질의)
    ("indoor_air_dust_surface",
     '("piperonyl butoxide") AND (indoor OR residential OR household OR "in-home") '
     'AND (air OR dust OR wipe OR surface OR carpet)'),
    ("indoor_air_dust_surface",
     '("piperonyl butoxide") AND ("total release fogger" OR "aerosol insecticide" '
     'OR "insecticide spray" OR "space spray" OR "crack and crevice")'),
    ("indoor_air_dust_surface",
     '(permethrin OR bifenthrin OR prallethrin OR etofenprox OR pyrethrins) AND '
     '("house dust" OR "indoor air" OR "surface wipe") AND concentration'),
    ("indoor_air_dust_surface",
     '("pyrethroid") AND ("house dust") AND ("ng/g" OR "mg/kg" OR "ug/g")'),
    ("human_toxicokinetics",
     '("piperonyl butoxide") AND (plasma OR blood OR serum) AND (concentration OR '
     'pharmacokinetic OR toxicokinetic)'),
    ("human_toxicokinetics",
     '("piperonyl butoxide") AND (PBPK OR "physiologically based" OR '
     '"dermal absorption" OR "absorbed fraction" OR bioavailability)'),
    ("human_biomonitoring_pbo",
     '("piperonyl butoxide") AND (urinary OR urine OR biomonitoring) AND (human '
     'OR volunteers OR participants OR children)'),
    ("human_biomonitoring_pyrethroid",
     '("3-phenoxybenzoic acid") AND (urinary OR urine) AND ("geometric mean")'),
    ("human_toxicokinetics",
     '(permethrin OR deltamethrin OR pyrethroid) AND (plasma OR blood) AND '
     '("concentration") AND (human OR volunteers)'),
]

UNIT_RX = (r"(?:ng|ug|\u00b5g|mg|g|pg)\s*/\s*(?:m\s*3|m\u00b3|L|dL|mL|kg|g|cm2|"
           r"cm\u00b2|m2|m\u00b2)|nmol/L|\u00b5mol/L|umol/L|\bnM\b|\b\u00b5M\b|"
           r"\bppm\b|\bppb\b")
VAL_RX = re.compile(r"(?P<v>\d{1,6}(?:[.,]\d{1,4})?)\s*(?P<u>%s)" % UNIT_RX, re.I)
MATRIX = [("indoor air", r"indoor air|air concentration|airborne|air sample"),
          ("house dust", r"house dust|floor dust|settled dust|dust sample"),
          ("surface wipe", r"surface wipe|wipe sample|floor wipe|dislodgeable"),
          ("plasma", r"\bplasma\b"), ("serum", r"\bserum\b"),
          ("whole blood", r"whole blood|\bblood\b"),
          ("urine", r"\burine\b|urinary"),
          ("hand wipe", r"hand wipe|hand rinse"),
          ("food/diet", r"\bdiet\b|dietary|food sample"),
          ("breast milk", r"breast milk|human milk")]
HUMAN_RX = re.compile(r"\bhuman|volunteer|participant|subject|child|children|"
                      r"adult|resident|occupant|infant|women|men\b", re.I)
NONHUMAN_RX = re.compile(r"\brats?\b|\bmice\b|\bmouse\b|\bdogs?\b|in vitro|"
                         r"microsom|\bhepatocyte", re.I)


def sentences(t):
    t = strip_tags(t)
    out = []
    for p in re.split(r"(?<=[a-zA-Z\)\]%])\.(?=\s+[A-Z(])", t):
        p = p.strip()
        if 20 <= len(p) <= 1200:
            out.append(p)
    return out


def matrix_of(s):
    hits = [n for n, rx in MATRIX if re.search(rx, s, re.I)]
    return hits


# ---------------------------------------------------------------------------
# 귀속(attribution) 방어장치.
# 1차 수집을 읽어 보니 네 종류의 오귀속이 들어와 있었다. 전부 "문장 안에
# 분석물 이름이 있고 숫자도 있다" 만으로 받았기 때문이다.
#   (a) "permethrin (95th percentile: 5.9 mg/kg) and cyfluthrin (95th
#       percentile: 34.9 mg/kg)" -> 사이플루트린의 34.9 가 퍼메트린에 붙었다.
#   (b) "cypermethrin and imiprothrin ... (151.25 and 141.25 ug/L" -> 단위가
#       붙은 숫자가 하나뿐이라 다중분석물 가드가 걸리지 않고 둘 다에 붙었다.
#   (c) "All but prallethrin were frequently detected ... below 1000 ng/g"
#       -> 프랄레트린은 **검출되지 않은 쪽**인데 상한값이 붙었다.
#   (d) "2,4-dichlorophenoxyacetic acid (1.06 ug/L), ... 3-phenoxybenzoic acid
#       (...)" -> 2,4-D 의 값이 3-PBA 에 붙었다.
# 네 건 모두 **숫자가 든 절(clause)** 을 보면 사라진다. 60 번이 쓴 것과 같은
# 규칙을 여기에도 둔다. 숫자 뒤에 쉼표가 오는 수(2,4-D / 3,5,6-)를 끊지
# 않도록 쉼표 분할은 뒤에 숫자가 오지 않을 때만 한다.
CLAUSE_SPLIT = re.compile(r",(?!\s*\d)|;|\band\b|\bwhereas\b|\bwhile\b|\bbut\b|"
                          r"\bwhich\b|\bfollowing\b", re.I)
# 단위가 말하는 상(phase)과 matrix 낱말이 말하는 상이 어긋나면 그 짝은 틀렸다.
UNIT_PHASE = [("air", r"^(?:ng|ug|\u00b5g|mg|g|pg)/m(?:3|\u00b3)$"),
              ("solid", r"^(?:ng|ug|\u00b5g|mg|pg)/(?:g|kg)$"),
              ("liquid", r"^(?:ng|ug|\u00b5g|mg|pg)/(?:L|dL|mL)$|^n(?:mol|M)$|"
                         r"^\u00b5(?:mol/L|M)$|^umol/L$"),
              ("areal", r"^(?:ng|ug|\u00b5g|mg)/(?:cm2|cm\u00b2|m2|m\u00b2)$")]
MATRIX_PHASE = {"indoor air": "air", "house dust": "solid",
                "surface wipe": "areal", "hand wipe": "areal",
                "plasma": "liquid", "serum": "liquid", "whole blood": "liquid",
                "urine": "liquid", "breast milk": "liquid",
                "food/diet": "solid"}
REL_BEFORE = [(">", r"(?:more than|greater than|over|exceed\w*|above|up to|"
                    r"at least|\u2265|>=|>)\s*$"),
              ("<", r"(?:less than|below|under|lower than|\u2264|<=|<)\s*$"),
              ("~", r"(?:approximately|about|~|around|roughly|a mean of)\s*$")]


def phase_of_unit(u):
    for name, rx in UNIT_PHASE:
        if re.match(rx, u, re.I):
            return name
    return ""


def clause_span(s, pos):
    cuts = [0] + [m.start() for m in CLAUSE_SPLIT.finditer(s)] + [len(s)]
    cuts = sorted(set(cuts))
    for i in range(len(cuts) - 1):
        if cuts[i] <= pos < cuts[i + 1]:
            return cuts[i], cuts[i + 1]
    return 0, len(s)


def relation_of(s, start):
    before = s[max(0, start - 30):start]
    for r, pat in REL_BEFORE:
        if re.search(pat, before, re.I):
            return r
    return "="


def range_note(s, start, end):
    """'increased from 4.3 to 70 mg/kg' 의 70 은 중심값이 아니라 범위의 끝이다.
    그대로 인용되면 거짓이 되므로 칸에 적어 둔다."""
    before = s[max(0, start - 36):start]
    after = s[end:end + 18]
    if re.search(r"(?:from\s+)?\d+(?:\.\d+)?\s*(?:to|\u2013|-)\s*$", before):
        return "upper end of a stated range or trend, not a central estimate"
    if re.search(r"^\s*(?:to|\u2013)\s*\d", after):
        return "lower end of a stated range"
    if re.search(r"(?:9[05]|75|50)(?:st|th)\s+percentile[^.]{0,20}$", before, re.I):
        return "a percentile of the distribution, not a central estimate"
    if re.search(r"maximum|highest|peak\s*$", before, re.I):
        return "a maximum, not a central estimate"
    return ""


def extract_lit(axis, rec, query, url):
    """한 레코드 -> 농도행들.

    규칙: 분석물 이름 · 숫자 · 단위가 **같은 절** 안에 있어야 한다. 그리고
    단위가 가리키는 상과 matrix 낱말이 가리키는 상이 일치해야 한다."""
    rows, drops = [], []
    pmid, doi = (rec.get("pmid") or ""), (rec.get("doi") or "")
    if not pmid and not doi:
        return rows, [("", "record_has_no_identifier")]
    title = strip_tags(rec.get("title") or "")
    ab = strip_tags(rec.get("abstractText") or "")
    if not ab:
        return rows, [(title[:120], "no_abstract_retrieved")]
    for s in sentences(title + ". " + ab):
        found = [a for a in ANALYTE_TERMS if re.search(
            r"\b" + re.escape(a), s, re.I)]
        if not found:
            continue
        vals = list(VAL_RX.finditer(s))
        if not vals:
            continue
        mx = matrix_of(s)
        if not mx:
            drops.append((s, "no_sampling_matrix_word_in_the_value_sentence"))
            continue
        if re.search(r"\brespectively\b", s, re.I):
            drops.append((s, "respectively_construction_ambiguous_mapping"))
            continue
        for m in vals:
            ca, cb = clause_span(s, m.start("v"))
            cl = s[ca:cb]
            # (1) 분석물이 숫자와 같은 절에 있어야 한다
            in_clause = [a for a in found
                         if re.search(r"\b" + re.escape(a), cl, re.I)]
            if not in_clause:
                drops.append((s, "analyte_not_in_the_number's_clause"))
                continue
            if len(in_clause) > 1:
                drops.append((s, "two_analytes_in_the_number's_clause_"
                                 "attribution_not_resolvable"))
                continue
            # (2) 부정 문맥("all but prallethrin", "not detected")이면 버린다
            if re.search(r"\ball but\b|\bexcept\b|not detect|non-?detect|"
                         r"\bno\s+\w+\s+was detected", cl, re.I):
                drops.append((s, "the_analyte_is_the_excluded_one_in_this_clause"))
                continue
            unit = re.sub(r"\s+", "", m.group("u"))
            ph = phase_of_unit(unit)
            # (3) 단위의 상과 matrix 낱말의 상이 맞아야 한다. 같은 문장이
            #     먼지 mg/kg 과 공기 ng/m3 을 함께 적는 일이 흔하다.
            mx_ok = [x for x in mx if MATRIX_PHASE.get(x) == ph]
            if ph and not mx_ok:
                drops.append((s, "unit_phase_%s_does_not_match_any_sampling_"
                                 "matrix_named_in_the_sentence" % (ph or "?")))
                continue
            a = in_clause[0]
            rows.append({
                "axis": axis,
                "analyte_measured": a,
                "analyte_class": ("parent compound" if a.lower() in
                                  [x.lower() for x in ARM] else "metabolite"),
                "matrix": "|".join(mx_ok or mx),
                "attribution_basis": "analyte, value and unit in the same clause; "
                                     "unit phase agrees with the sampling matrix",
                "value_number": m.group("v").replace(",", "."),
                "value_unit": unit,
                "value_relation": relation_of(s, m.start("v")),
                "value_range_note": range_note(s, m.start("v"), m.end()),
                "value_raw": m.group(0),
                "value_class": "measured",
                "population_cue": ("human_stated" if HUMAN_RX.search(s) else
                                   ("nonhuman_or_invitro_cue"
                                    if NONHUMAN_RX.search(s) else "not_stated")),
                "study_title": title[:300],
                "journal": rec.get("journalTitle", ""),
                "year": rec.get("pubYear", ""),
                "source_db": "Europe PMC REST (title+abstract)",
                "source_id": "PMID:%s DOI:%s" % (pmid, doi),
                "source_url": ("https://europepmc.org/article/MED/%s" % pmid
                               if pmid else "https://doi.org/%s" % doi),
                "query_string": query, "query_url": url,
                "value_context": s[:900],
                "retrieved_date": RETRIEVED,
                "limitation": LIMIT_LIT,
            })
    return rows, drops


def mine_literature():
    rows, screened = [], []
    for axis, q in QUERIES:
        url = "%s/search?%s" % (EPMC, urllib.parse.urlencode(
            {"query": q, "format": "json", "pageSize": "50",
             "resultType": "core"}))
        js, how = fetch_json(url, "epmc_%s.json" % hashlib.sha1(
            q.encode("utf-8")).hexdigest()[:16], timeout=180)
        if js is None:
            gap("literature", axis, how,
                "access_blocked" if how.startswith("http_4") else "fetch_failed",
                "Europe PMC REST", q, url)
            continue
        hits = int(js.get("hitCount", 0) or 0)
        res = ((js.get("resultList") or {}).get("result") or [])
        got = 0
        for rec in res:
            r2, d2 = extract_lit(axis, rec, q, url)
            rows.extend(r2)
            got += len(r2)
            for s, why in d2:
                gap("extraction", "%s|%s" % (axis, rec.get("pmid", "")), why,
                    "value_not_extracted", "sentence-level extraction",
                    query=s[:300],
                    url="https://europepmc.org/article/MED/%s" % rec.get("pmid", ""))
        screened.append({"axis": axis, "query_string": q, "query_url": url,
                         "hit_count": hits, "records_examined": len(res),
                         "value_rows_extracted": got,
                         "source_db": "Europe PMC REST",
                         "source_url": url, "retrieved_date": RETRIEVED,
                         "limitation": "hit_count is what the index returned for "
                                       "these terms on the retrieval date. Only "
                                       "the first 50 records were examined, so a "
                                       "zero in value_rows_extracted means no "
                                       "value was extractable from those 50 "
                                       "abstracts, not that none exists."})
        if hits == 0:
            gap("literature", axis, "no article matched these terms",
                "no_article_found", "Europe PMC REST", q, url)
        elif got == 0:
            gap("literature", axis,
                "%d articles matched and %d records were examined, but no "
                "abstract carried an analyte name, a number and a concentration "
                "unit in the same sentence with a sampling matrix named"
                % (hits, len(res)), "no_value_in_retrieved_text",
                "Europe PMC REST", q, url)
    # 같은 문장이 여러 레코드에 실려 중복으로 들어온다. 같은 (분석물, 값,
    # 문장) 은 한 번만 센다.
    seen, uniq = set(), []
    for r in rows:
        k = (r["analyte_measured"], r["value_raw"], r["value_context"][:160])
        if k in seen:
            continue
        seen.add(k)
        uniq.append(r)
    if len(uniq) != len(rows):
        gap("extraction", "duplicate value sentences",
            "%d of %d extracted value rows repeated the same analyte, value and "
            "sentence across different Europe PMC records; only the first of each "
            "was kept" % (len(rows) - len(uniq), len(rows)),
            "duplicate_rows_removed", "sentence-level extraction")
    return uniq, screened


# =========================================================== 3. 규제 추정치
# archive.epa.gov 와 extranet.who.int 는 이 클라이언트를 거부하지 않는다.
# 따라서 아래 수치는 **파이프라인 재실행으로 재현된다.** 인용 문구는 받아 온
# PDF 본문에 축자로 들어 있는지 아래에서 자동 검증한다(text_verified).
REG_PDFS = {
    "epa_pbo_red_2006": (
        "US EPA, Piperonyl Butoxide (PBO) Reregistration Eligibility Decision, "
        "July 2006",
        "https://archive.epa.gov/pesticides/reregistration/web/pdf/"
        "piperonyl_red.pdf"),
    "who_pbo_gra_2021": (
        "WHO Prequalification Unit - Vector Control Products Assessment, Generic "
        "risk assessment - Human Health: PIPERONYL BUTOXIDE (CAS 51-03-6), a "
        "synergist in insecticide-treated nets, 8 June 2021",
        "https://extranet.who.int/prequal/sites/default/files/document_files/"
        "WHO_VCP_GRA%20_ITN-PIPERONYL-BUTOXIDE.pdf"),
    "epa_permethrin_red_2009": (
        "US EPA, Permethrin Reregistration Eligibility Decision, revised May 2009",
        "https://archive.epa.gov/pesticides/reregistration/web/pdf/"
        "permethrin-red-revised-may2009.pdf"),
    "epa_pyrethrins_red_2006": (
        "US EPA, Pyrethrins Reregistration Eligibility Decision, July 2006",
        "https://archive.epa.gov/pesticides/reregistration/web/pdf/"
        "pyrethrins_red.pdf"),
}
# (문서키, 물질, 수량, 값, 단위, value_class, 대상군/시나리오, 검증할 축자 문구)
REG_VALUES = [
    # ---- PBO, EPA 2006 RED: 사람이 받는다고 **모델이 계산한** 양
    ("epa_pbo_red_2006", "Piperonyl butoxide",
     "residential bystander inhalation dose, outdoor misting system, 1-min spray",
     "0.010728", "mg/kg/day", "estimate", "adult bystander", "0.010728"),
    ("epa_pbo_red_2006", "Piperonyl butoxide",
     "residential bystander inhalation dose, outdoor misting system, 1-min spray",
     "0.0210273", "mg/kg/day", "estimate", "toddler bystander", "0.0210273"),
    ("epa_pbo_red_2006", "Piperonyl butoxide",
     "modelled indoor/outdoor air concentration, outdoor misting system, 1-min "
     "spray", "0.150195", "mg/m3", "estimate",
     "air into which bystanders are assumed to breathe", "0.150195"),
    ("epa_pbo_red_2006", "Piperonyl butoxide",
     "residential post-application inhalation dose, indoor metered release device, "
     "single chamber, 0.18 air changes per hour", "0.081", "mg/kg/day", "estimate",
     "adult", "0.081"),
    ("epa_pbo_red_2006", "Piperonyl butoxide",
     "residential post-application inhalation dose, indoor metered release device, "
     "single chamber, 0.18 air changes per hour", "0.313", "mg/kg/day", "estimate",
     "children", "0.313"),
    ("epa_pbo_red_2006", "Piperonyl butoxide",
     "margin of exposure range, indoor residential metered release devices "
     "(target MOE 300)", "12 to 240", "MOE (unitless)", "estimate",
     "residential, short- and intermediate-term",
     "The PBO short- and intermediate-term MOEs for indoor residential metered "
     "release devices range from 12 to 240"),
    ("epa_pbo_red_2006", "Piperonyl butoxide",
     "chronic dietary exposure, food and drinking water", "0.0075", "mg/kg/day",
     "estimate", "general US population", "0.0075"),
    ("epa_pbo_red_2006", "Piperonyl butoxide",
     "acute dietary exposure, 99.9th percentile, food and drinking water",
     "1.2296", "mg/kg/day", "estimate", "children 1-2 years", "1.2296"),
    ("epa_pbo_red_2006", "Piperonyl butoxide", "chronic reference dose (cPAD)",
     "0.16", "mg/kg/day", "reference_value", "general population",
     "Chronic RfD = 0.16 mg/kg/day"),
    ("epa_pbo_red_2006", "Piperonyl butoxide",
     "inhalation absorption rate used in the assessment", "100", "percent",
     "default_assumption", "all populations", "inhalation absorption rate = 100"),
    ("epa_pbo_red_2006", "Piperonyl butoxide",
     "dermal exposure assessment", "not assessed", "n/a", "default_assumption",
     "all populations",
     "Dermal exposures were not assessed because no adverse effects were seen at "
     "the highest dose tested"),
    # ---- PBO, WHO 2021: 흡수율과 추정 전신노출량
    ("who_pbo_gra_2021", "Piperonyl butoxide",
     "measured human dermal absorption, forearm and scalp (Wester et al. 1994)",
     "2.1 and 8.3", "percent of applied dose", "measured",
     "human volunteers, in vivo dermal application",
     "The dermal absorption of PBO after application to the forearm skin and "
     "scalp was 2.1% and 8.3%"),
    ("who_pbo_gra_2021", "Piperonyl butoxide",
     "oral absorption default used in the assessment", "100",
     "percent", "default_assumption", "all populations",
     "Oral absorption (default = 100%)"),
    ("who_pbo_gra_2021", "Piperonyl butoxide",
     "estimated total systemic exposure, sleeping under a PBO-treated net",
     "4.233", "ug/kg bw/day", "estimate", "adults", "4.233"),
    ("who_pbo_gra_2021", "Piperonyl butoxide",
     "estimated total systemic exposure, sleeping under a PBO-treated net",
     "17.649", "ug/kg bw/day", "estimate", "toddlers", "17.649"),
    ("who_pbo_gra_2021", "Piperonyl butoxide",
     "estimated total systemic exposure, sleeping under a PBO-treated net",
     "20.863", "ug/kg bw/day", "estimate", "infants", "20.863"),
    ("who_pbo_gra_2021", "Piperonyl butoxide",
     "acceptable daily intake adopted as the long-term reference value",
     "0.16", "mg/kg bw/day", "reference_value", "general population",
     "0.16 mg/kg bw/day"),
    ("who_pbo_gra_2021", "Piperonyl butoxide",
     "acute oral point of departure selected by US EPA (2017)", "500",
     "mg/kg bw/day", "reference_value", "general population",
     "500 mg/kg bw/day"),
    ("who_pbo_gra_2021", "Piperonyl butoxide",
     "elimination half-life reported by JMPR", "1.5", "days",
     "measured", "not stated in the sentence",
     "The estimated half-life for PBO was 1.5 days"),
    # ---- 피레트로이드
    ("epa_permethrin_red_2009", "Permethrin",
     "dermal absorption factor used in the assessment", "5.7", "percent",
     "default_assumption", "all populations", "5.7%"),
    ("epa_permethrin_red_2009", "Permethrin",
     "acute dietary exposure, food and drinking water", "0.039416", "mg/kg/day",
     "estimate", "infants under 1 year", "0.039416"),
    ("epa_permethrin_red_2009", "Permethrin",
     "chronic population-adjusted dose (cPAD)", "0.25", "mg/kg/day",
     "reference_value", "general population", "cPAD= 0.25 mg/kg/day"),
    ("epa_pyrethrins_red_2006", "Pyrethrins",
     "acute population-adjusted dose (aPAD)", "0.07", "mg/kg/day",
     "reference_value", "general population", "0.07 mg/kg/day"),
    ("epa_pyrethrins_red_2006", "Pyrethrins",
     "chronic population-adjusted dose (cPAD)", "0.044", "mg/kg/day",
     "reference_value", "general population", "0.044 mg/kg/day"),
]
# urllib 이 거부당하는 것을 확인하고 기록할 호스트
BLOCKED_PROBE = [
    ("CDC National Report on Human Exposure to Environmental Chemicals",
     "https://www.cdc.gov/exposurereport/index.html"),
    ("US EPA piperonyl butoxide ingredient page",
     "https://www.epa.gov/ingredients-used-pesticide-products/piperonyl-butoxide"),
    ("US EPA PBO Draft Human Health Risk Assessment for Registration Review "
     "(2017), docket EPA-HQ-OPP-2010-0498-0021",
     "https://downloads.regulations.gov/EPA-HQ-OPP-2010-0498-0021/content.pdf"),
    ("US EPA PBO Occupational and Residential Exposure Assessment for "
     "Registration Review (2017), docket EPA-HQ-OPP-2010-0498-0022",
     "https://downloads.regulations.gov/EPA-HQ-OPP-2010-0498-0022/content.pdf"),
    ("EFSA Journal article endpoint",
     "https://efsa.onlinelibrary.wiley.com/doi/10.2903/j.efsa.2013.3487"),
]


def pdf_text(key):
    title, url = REG_PDFS[key]
    p, how = fetch(url, "%s.pdf" % key, timeout=300)
    if p is None:
        gap("regulatory", title, how,
            "access_blocked" if how.startswith("http_4") else "fetch_failed",
            "regulatory primary document (PDF)", url=url)
        return None, how, url, ""
    try:
        import pymupdf
    except Exception as e:
        gap("regulatory", title, "pymupdf not importable: %s" % str(e)[:60],
            "no_pdf_text_extractor", "regulatory primary document (PDF)", url=url)
        return None, "no_extractor", url, ""
    d = pymupdf.open(p)
    t = re.sub(r"\s+", " ", " ".join(pg.get_text() for pg in d))
    sha = hashlib.sha256(open(p, "rb").read()).hexdigest()
    return t, how, url, "%s pages=%d sha256=%s" % (os.path.basename(p),
                                                   d.page_count, sha[:32])


def regulatory_rows():
    rows = []
    texts = {}
    for k in REG_PDFS:
        t, how, url, stamp = pdf_text(k)
        texts[k] = (t, url, stamp)
    for key, subst, qty, val, unit, vclass, pop, quote in REG_VALUES:
        title, url = REG_PDFS[key]
        t, u, stamp = texts.get(key, (None, url, ""))
        if t is None:
            gap("regulatory", "%s | %s" % (subst, qty),
                "the source PDF for this value could not be retrieved, so the "
                "value is not recorded", "source_pdf_unavailable",
                "regulatory primary document (PDF)", url=url)
            continue
        ok = re.sub(r"\s+", " ", quote) in t
        if not ok:
            gap("regulatory", "%s | %s" % (subst, qty),
                "the quoted wording was NOT found verbatim in the PDF text this "
                "script extracted; the row is kept but flagged",
                "quote_not_verified_in_pdf",
                "regulatory primary document (PDF)", query=quote[:300], url=url)
        rows.append({
            "substance": subst, "quantity": qty,
            "value": val, "unit": unit,
            "value_class": vclass,
            "population_or_scenario": pop,
            "is_a_measurement": ("yes" if vclass == "measured" else "no"),
            "verbatim_quote_checked": quote[:300],
            "text_verified": ("yes, found verbatim in the PDF this script "
                              "downloaded" if ok else
                              "NO - not found in the extracted PDF text"),
            "document_title": title,
            "document_fingerprint": stamp,
            "source_db": "regulatory primary document (PDF), retrieved by this "
                         "project's urllib client",
            "source_url": u, "retrieved_date": RETRIEVED,
            "retrieval_note": "Retrieved directly by the pipeline. No web-reading "
                              "tool was used for this row, so a pipeline re-run "
                              "reproduces it.",
            "limitation": LIMIT_REG,
        })
    # 거부당하는 호스트를 실제로 확인하고 적는다
    for label, url in BLOCKED_PROBE:
        p, how = fetch(url, "blocked_%s" % hashlib.sha1(
            url.encode()).hexdigest()[:12], binary=False, timeout=60, tries=1)
        if p is None:
            gap("regulatory", label,
                "this host returned %s to this project's urllib client; not "
                "circumvented" % how,
                "access_blocked" if how.startswith("http_") else "fetch_failed",
                "regulatory web document", url=url)
        else:
            gap("regulatory", label,
                "the fetch succeeded on the retrieval date; it was not mined by "
                "this layer", "fetched_but_not_mined", "regulatory web document",
                url=url)
    return rows


# =========================================================== 4. 판정
def verdict_rows(bio, lit, reg):
    """효소 자리의 PBO 농도를 댈 수 있는가. 못 대면 무엇이 없어서인가."""
    pbo_plasma = [r for r in lit
                  if "piperonyl" in r["analyte_measured"].lower()
                  and re.search(r"plasma|serum|whole blood", r["matrix"], re.I)
                  and r["population_cue"] == "human_stated"]
    pbo_air = [r for r in lit if "piperonyl" in r["analyte_measured"].lower()
               and re.search(r"indoor air|house dust|surface wipe", r["matrix"],
                             re.I)]
    pbo_urine_nhanes = [r for r in bio if "piperonyl" in
                        r["analyte_measured"].lower()]
    absorbed = [r for r in reg if r["substance"] == "Piperonyl butoxide"
                and "absorption" in r["quantity"].lower()]
    dose = [r for r in reg if r["substance"] == "Piperonyl butoxide"
            and r["value_class"] == "estimate"
            and r["unit"] in ("mg/kg/day", "ug/kg bw/day")]
    # 주의: analyte_measured 에 "3-PBA" 부분일치를 쓰면 4-F-3-PBA(사이플루트린
    # 대사체)까지 끌려온다. 변수명으로 고른다.
    pyr_3pba = [r for r in bio if r["nhanes_variable"] == "URXOPM"
                and r["subgroup"] == "all participants with a result"
                and r["unit"].startswith("ug/L")]
    gm_range = ("%.3f-%.3f ug/L" % (min(r["geometric_mean"] for r in pyr_3pba),
                                    max(r["geometric_mean"] for r in pyr_3pba))
                if pyr_3pba else "none")

    Q = []

    def q(name, needed_for, have, what, src, missing=""):
        Q.append({"quantity": name, "needed_for": needed_for,
                  "does_this_project_have_it": have,
                  "what_we_have": what, "evidence_rows": src,
                  "what_is_missing": missing,
                  "retrieved_date": RETRIEVED,
                  "source_db": "aggregate of the 63_* files",
                  "source_url": "", "limitation": LIMIT_CORE})

    q("PBO human CYP3A4 IC50",
      "the x-axis of the comparison: the concentration at which PBO halves CYP3A4 "
      "activity", "yes",
      "3,000 nM, from data/60_cyp_inhibitor_potency.csv. Note entry #167: the four "
      "records are one cosmetic-screening measurement re-deposited, not four "
      "independent reproductions.",
      "60_cyp_inhibitor_potency.csv / 60_pbo_vs_clinical_inhibitors.csv")
    q("PBO concentration in human blood or plasma",
      "the y-axis: what a human actually carries, in the same units as the IC50",
      ("yes" if pbo_plasma else "NO"),
      ("%d retrieved sentences report a PBO plasma/serum/blood concentration in a "
       "human" % len(pbo_plasma)) if pbo_plasma else
      "nothing. No retrieved abstract reports a measured human plasma, serum or "
      "whole-blood PBO concentration.",
      "63_toxicokinetics.csv / 63_literature_screened.csv",
      "" if pbo_plasma else
      "a measured human plasma or blood PBO concentration, in ng/mL or nM, from "
      "any exposed population. Without it there is no number to compare with "
      "3,000 nM.")
    q("PBO unbound fraction in human plasma (fu)",
      "an IC50 from a microsomal assay applies to the UNBOUND concentration; the "
      "total plasma concentration must be multiplied by fu", "NO",
      "nothing. No retrieved source reports a human plasma protein binding or "
      "unbound fraction for PBO.",
      "63_exposure_gaps.csv",
      "the human plasma unbound fraction of PBO. Even a measured total plasma "
      "concentration could not be compared with the IC50 without it.")
    q("PBO human biomonitoring (urinary) concentration", "a population exposure "
      "marker that could anchor a reverse-dosimetry estimate",
      ("yes" if pbo_urine_nhanes else "NO"),
      "nothing from NHANES: the complete NHANES Laboratory variable list contains "
      "no 'piperonyl' and no 'butoxide' variable in any cycle. PBO has never been "
      "an NHANES analyte.",
      "63_exposure_gaps.csv (analyte_never_measured) / 63_nhanes_file_inventory.csv",
      "a urinary PBO or PBO-metabolite concentration in a population sample.")
    q("PBO concentration in indoor air, dust or on surfaces",
      "the external concentration a household insecticide user is exposed to",
      ("yes, measured" if pbo_air else "only modelled"),
      ("%d retrieved sentences report a measured PBO concentration in indoor air, "
       "house dust or a surface wipe" % len(pbo_air)) if pbo_air else
      "no MEASURED indoor concentration was extracted. What exists is US EPA's "
      "MODELLED air concentration of 0.150195 mg/m3 for a 1-minute outdoor "
      "misting spray, which is box-model output, not a sampled air concentration.",
      "63_indoor_residential_exposure.csv / 63_regulatory_exposure_estimates.csv",
      "" if pbo_air else
      "a measured (sampled and analysed) PBO air, dust or surface concentration "
      "following consumer product use.")
    q("PBO absorbed fraction in humans",
      "converting an external dose into an internal dose",
      ("yes" if absorbed else "NO"),
      ("measured human dermal absorption 2.1% (forearm) and 8.3% (scalp), Wester "
       "et al. 1994 as quoted by WHO PQT/VCP 2021; oral absorption taken as 100% "
       "by default; inhalation absorption taken as 100% by default (US EPA 2006). "
       "Only the dermal figures are measurements."),
      "63_regulatory_exposure_estimates.csv")
    q("PBO estimated internal (systemic) dose in humans",
      "the closest thing to an internal exposure that exists",
      ("yes, as an ESTIMATE" if dose else "NO"),
      ("regulatory model output only: US EPA 2006 estimates 0.0107 (adult) and "
       "0.0210 (toddler) mg/kg/day inhaled from an outdoor misting system and "
       "0.081-0.313 mg/kg/day from an indoor metered-release device; WHO 2021 "
       "estimates 4.2 (adults) to 20.9 (infants) ug/kg bw/day systemic from "
       "sleeping under a PBO-treated net. All are model output under default "
       "assumptions, and none is a concentration."),
      "63_regulatory_exposure_estimates.csv",
      "these are DOSES (mg/kg/day), not CONCENTRATIONS (nM). A dose cannot be "
      "compared with an IC50.")
    q("human PBO pharmacokinetic model (clearance, volume of distribution, PBPK)",
      "the only route from a dose in mg/kg/day to a plasma concentration in nM",
      "NO",
      "nothing. No retrieved source gives a human clearance, volume of "
      "distribution or PBPK parameter set for PBO. The only kinetic number found "
      "is an elimination half-life of 1.5 days attributed to JMPR, which on its "
      "own cannot produce a concentration.",
      "63_toxicokinetics.csv / 63_exposure_gaps.csv",
      "human clearance and volume of distribution, or a validated human PBPK "
      "model. This is the single missing link: with the EPA/WHO dose estimates "
      "and a human PBPK model, a predicted plasma Cmax in nM could be computed "
      "and placed next to 3,000 nM. Without it, no.")
    q("pyrethroid internal exposure in humans",
      "the same question for the pyrethroid side of the arm",
      "metabolite only",
      "NHANES urinary 3-PBA geometric means across %d cycles span %s for the "
      "whole sample. 3-PBA is a shared metabolite of several pyrethroids and an "
      "environmental degradate of them; it is not a concentration of permethrin, "
      "bifenthrin, prallethrin, etofenprox or pyrethrins, and it is not a parent "
      "pyrethroid concentration at all."
      % (len({r["cycle"] for r in pyr_3pba}), gm_range),
      "63_nhanes_biomonitoring.csv")

    answered = [x for x in Q if x["does_this_project_have_it"] == "yes"]
    Q.append({
        "quantity": "VERDICT: can this project write the sentence 'PBO's CYP3A4 "
                    "inhibition is relevant at human exposure levels'?",
        "needed_for": "the Discussion",
        "does_this_project_have_it": "NO",
        "what_we_have": (
            "%d of the %d quantities the sentence needs are in hand. The IC50 "
            "(3,000 nM) is in hand and the external and dose-level exposure side "
            "is in hand as regulatory model output. What is absent is every "
            "quantity that would convert one into the other: no measured human "
            "plasma or blood PBO concentration, no plasma unbound fraction, and "
            "no human pharmacokinetic or PBPK model. The comparison therefore "
            "cannot be made in either direction - a dose in mg/kg/day and an IC50 "
            "in nM are not commensurable."
            % (len(answered), len(Q))),
        "evidence_rows": "all 63_* files",
        "what_is_missing": (
            "a measured human plasma PBO concentration (or a human PBPK model "
            "that converts the EPA/WHO dose estimates into one), plus the human "
            "plasma unbound fraction. The sentence that CAN be written is the "
            "narrower one: PBO inhibits human CYP3A4 in vitro at a potency inside "
            "the range spanned by clinically classified moderate-to-strong CYP3A "
            "inhibitors, and human exposure to PBO is documented only as modelled "
            "external and systemic DOSES, never as a concentration, so whether "
            "that potency is reached in a human is unknown and not merely "
            "unmeasured by us."),
        "retrieved_date": RETRIEVED,
        "source_db": "aggregate of the 63_* files", "source_url": "",
        "limitation": LIMIT_CORE})
    return Q


# =========================================================== 출력
def dump(name, data, cols):
    p = os.path.join(DATA, name)
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, restval="", extrasaction="ignore")
        w.writeheader()
        w.writerows(data)
    print("%-44s %6d행" % (name, len(data)))


BCOLS = ["cycle", "nhanes_file", "nhanes_variable", "analyte_measured",
         "analyte_class", "parent_attribution", "project_arm_link", "matrix",
         "population", "subgroup_kind", "subgroup", "unit", "value_basis",
         "value_class", "n", "sum_survey_weight", "geometric_mean", "p50", "p75",
         "p90", "p95", "min", "max", "n_below_lod", "pct_below_lod",
         "weight_variable", "computed_by", "source_db", "source_url",
         "data_file_url", "retrieved_date", "limitation"]
ICOLS = ["cycle", "nhanes_file", "status", "analytes_present", "n_rows",
         "weight_variable", "creatinine_source", "source_db", "source_url",
         "retrieved_date", "limitation"]
LCOLS = ["axis", "analyte_measured", "analyte_class", "matrix",
         "attribution_basis", "value_number", "value_unit", "value_relation",
         "value_range_note", "value_raw", "value_class", "population_cue",
         "study_title", "journal", "year", "source_db", "source_id",
         "source_url", "query_string", "query_url", "value_context",
         "retrieved_date", "limitation"]
SCOLS = ["axis", "query_string", "query_url", "hit_count", "records_examined",
         "value_rows_extracted", "source_db", "source_url", "retrieved_date",
         "limitation"]
RCOLS = ["substance", "quantity", "value", "unit", "value_class",
         "population_or_scenario", "is_a_measurement", "verbatim_quote_checked",
         "text_verified", "document_title", "document_fingerprint", "source_db",
         "source_url", "retrieved_date", "retrieval_note", "limitation"]
VCOLS = ["quantity", "needed_for", "does_this_project_have_it", "what_we_have",
         "what_is_missing", "evidence_rows", "source_db", "source_url",
         "retrieved_date", "limitation"]
GCOLS = ["scope", "key", "query_string", "source_db", "gap_type", "reason",
         "source_url", "retrieved_date", "retrieval_note", "limitation"]


def main():
    print("[1/4] NHANES 요중 피레트로이드 대사체 (공개 XPT -> 가중 기하평균)")
    bio, inv = nhanes_rows()
    print("  생체모니터링 행 %d / 주기 %d" % (len(bio), len(inv)))
    print("  NHANES 가 PBO 를 쟀는가 ->", nhanes_pbo_probe())

    print("\n[2/4] Europe PMC: 실내 농도 · 사람 독성동태")
    lit, screened = mine_literature()
    print("  문헌 농도행 %d / 질의 %d" % (len(lit), len(screened)))

    print("\n[3/4] 규제기관 1차 PDF (추정치) + 차단 호스트 확인")
    reg = regulatory_rows()
    print("  규제 수치행 %d" % len(reg))

    print("\n[4/4] 판정: 효소 자리의 PBO 농도를 댈 수 있는가")
    ver = verdict_rows(bio, lit, reg)

    indoor = [r for r in lit if r["axis"] == "indoor_air_dust_surface"]
    tk = [r for r in lit if r["axis"] != "indoor_air_dust_surface"]

    print("")
    dump("63_nhanes_biomonitoring.csv", bio, BCOLS)
    dump("63_nhanes_file_inventory.csv", inv, ICOLS)
    dump("63_indoor_residential_exposure.csv", indoor, LCOLS)
    dump("63_toxicokinetics.csv", tk, LCOLS)
    dump("63_regulatory_exposure_estimates.csv", reg, RCOLS)
    dump("63_literature_screened.csv", screened, SCOLS)
    dump("63_pbo_enzyme_concentration_verdict.csv", ver, VCOLS)
    dump("63_exposure_gaps.csv", GAPS, GCOLS)

    # ------------------------------------------------------------- 요약
    print("\n== 요중 3-PBA 기하평균, 전체 표본, ug/L ==")
    for r in sorted([x for x in bio if x["nhanes_variable"] == "URXOPM"
                     and x["subgroup"] == "all participants with a result"
                     and x["unit"].startswith("ug/L")],
                    key=lambda x: x["cycle"]):
        print("  %-10s GM %6.3f  p95 %7.3f  n=%4d  <LOD %s%%"
              % (r["cycle"], r["geometric_mean"], r["p95"], r["n"],
                 r["pct_below_lod"]))
    print("  분석물 주의: 3-PBA 는 여러 피레트로이드가 공유하는 대사체이고 "
          "환경 분해물이기도 하다. 어느 한 모화합물의 농도가 아니다.")

    print("\n== PBO: 사람에서 얻은 것과 못 얻은 것 ==")
    for r in ver:
        if r["quantity"].startswith("VERDICT"):
            continue
        print("  [%-13s] %s" % (r["does_this_project_have_it"], r["quantity"]))
    v = [r for r in ver if r["quantity"].startswith("VERDICT")][0]
    print("\n== 판정 ==")
    print("  " + re.sub(r"(.{96}) ", r"\1\n  ", v["what_we_have"]))
    print("\n  무엇이 필요한가:")
    print("  " + re.sub(r"(.{96}) ", r"\1\n  ", v["what_is_missing"]))

    bad = [r for r in reg if not r["text_verified"].startswith("yes")]
    print("\nPDF 축자 검증 실패 %d / %d행" % (len(bad), len(reg)))
    print("HTTP 요청 %d건 / gap %d행" % (NREQ[0], len(GAPS)))


if __name__ == "__main__":
    main()
