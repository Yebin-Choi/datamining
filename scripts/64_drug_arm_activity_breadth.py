# -*- coding: utf-8 -*-
"""
64. 약물 팔의 측정 신경활성 **폭**: 디아제팜 하나를 넘을 수 있는가

58 의 농도가산은 이 프로젝트의 유일한 정량 혼합 진술인데, 약물 쪽은
**디아제팜 한 물질**로 서 있다. 25쌍 전부가 diazepam x 피레트로이드다.
이 층이 묻는 것은 하나다. **32개 약물 중 다른 누구에게 농도-반응
신경활성 측정값이 어디엔가 있는가, 있다면 58 이 먹을 수 있는 모양인가.**

58 은 ICE 의 '신경' 부분집합(23_ice_neuro_endpoints.csv)만 읽는다. 여기서는
ICE 가 돌려준 **전체** 종점 공간(23_ice_all_endpoints.csv, 16,585행 / 30물질)
을 쓴다. 신경 필터가 버린 곳에 쓸 수 있는 역가가 숨어 있는지 보려면 필터
이전으로 돌아가야 한다.

세 가지를 구분해 센다. 섞으면 안 되는 사실들이다(#160 의 교훈).
  - **never_tested**   : 그 assay 에 올라간 적이 없다. 행 자체가 없다.
  - **tested_inactive**: 올라갔고 측정됐고 활성이 아니었다.
  - **tested_active**  : 활성이다. 그 다음에 58 의 가드 넷을 통과하는지 본다.

가설도 같이 시험한다. 32개는 전부 국제통제 물질이다. Tox21/ToxCast 같은
스크리닝 라이브러리는 **상업적으로 조달한** 화합물로 짜이고, 마약류 규제는
조달을 막는다. 약물 팔이 비어 있는 이유가 그것이라면 이 공백은 검색 실패가
아니라 **스크리닝 라이브러리가 만들어지는 방식의 성질**이고, 그것은 고찰에
들어갈 결과다. INCB 황색목록(마약)과 녹색목록(향정신성)으로 갈라 센다.

측정과 모델을 가른다
  ICE 는 assaySource 가 빈 행으로 OPERA/CERAPP/CoMPARA/CATMoS 같은 **QSAR
  예측**과 DART/NTP/IARC 같은 **생체 연구 요약**을 같이 준다. 'ER Pathway
  Model, Antagonist' 에도 ACC 가 붙어 있지만 그건 모델 출력이지 측정이
  아니다. 같은 열에 있다고 같은 등급이 아니다(58 의 가드 3 과 같은 논리).
  assaySource 가 실제 실험실인 행만 측정으로 센다.

출력
  data/64_drug_screening_inventory.csv   32물질 x 스크리닝 상태
  data/64_cross_arm_assay_matrix.csv     양 팔이 같이 오른 assay 와 활성 여부
  data/64_drug_arm_potency_extended.csv  58 이 먹을 수 있는 모양의 확장 역가표
  data/64_candidate_addition_pairs.csv   확장 역가표 위의 농도가산 후보
  data/64_schedule_association.csv       규제 등급 x 스크리닝 여부
  data/64_external_db_breadth.csv        ChEMBL/PubChem 가 넓혀 주는가
  data/64_activity_gaps.csv              공백과 배제, 전부 행으로
"""

import os
import re
import sys
import json
import time
import datetime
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
TODAY = datetime.date.today().isoformat()
CACHE = os.path.join(DATA, "_cache_layer64.json")

ICE_API = "https://ice.ntp.niehs.nih.gov/api/v1/search"
ICE_URL = "https://ice.ntp.niehs.nih.gov/"
ICE_DB = ("NICEATM ICE (Integrated Chemical Environment) over EPA invitroDB v4.2 "
          "(ToxCast + Tox21)")

# 58 이 쓰는 가드 상수. 같은 값을 써야 판정이 비교된다.
CYTOTOX_MARGIN = 2.0
MEASURED_READOUT = "AC50"

# assaySource 가 이 중 하나면 '실제로 측정한 실험실'로 센다. 빈 값은 QSAR
# 예측이거나 생체 연구 요약이다.
REAL_LABS = {
    "Tox21/NCGC", "CCTE Shafer Lab", "CCTE Mundy Lab", "CCTE Labs",
    "Attagene", "Odyssey Thera", "Novascreen", "ACEA Biosciences",
    "CPHEA Stoker and Laws Labs", "Eurofins",
    "CCTE Great Lakes Toxicology and Ecology Division",
    "University of Pittsburgh Johnston Lab",
}

MEA_PREFIX = "CCTE_Shafer_MEA_dev"

# 23 층이 쓴 것과 같은 신경 정규식. 밑줄은 단어문자라 공백으로 바꿔 먹인다.
NEURO = re.compile(
    r"\bneuro\w*|\bneurit\w*|\bneuron\w*|\bsynap\w*|\baxon\w*|\bdendrit\w*|"
    r"\bglia\w*|\bastrocyt\w*|\bmyelin\w*|\bnerve\b|\bbrain\b|\bhN2\b|"
    r"\bhNP1\b|\bNOG\b|\bNFA\b|\bMEA\b|\bgaba\w*|\bopioid\b|\bopr[mkd]1\b|"
    r"\bchrn\w*|\bchrm\d\b|\bdrd\d\b|\bhtr\d\w*|\bslc6a\d\b|"
    r"\bacetylcholinesterase\b|\b\w{0,2}ache\b",
    re.I)
NOT_NEURO = re.compile(r"neuropilin|nerve growth factor|\bngf\b|botulinum", re.I)


def rd(name, **kw):
    p = os.path.join(DATA, name)
    if not os.path.exists(p):
        raise SystemExit("없는 파일: %s" % p)
    return pd.read_csv(p, encoding="utf-8-sig", low_memory=False, **kw)


def wr(df, name):
    p = os.path.join(DATA, name)
    df.to_csv(p, index=False, encoding="utf-8-sig")
    return p


def num(s):
    return pd.to_numeric(s, errors="coerce")


# ---------------------------------------------------------------- ICE 재질의
def ice_probe(pairs):
    """23 층이 못 받은 물질만 다시 묻는다. 결과는 캐시한다.

    23 은 tilidine 을 'request_failed / Expecting value' 로 적었는데, 실제
    응답은 평문 'CASRN not found' 였다. 요청이 실패한 것이 아니라 **ICE 재고에
    그 물질이 없는 것**이다. 둘은 다른 사실이다.
    """
    cache = {}
    if os.path.exists(CACHE):
        try:
            with open(CACHE, encoding="utf-8") as f:
                cache = json.load(f)
        except Exception:
            cache = {}
    notes = []
    for name, cas in pairs:
        key = "ice:%s" % cas
        if key in cache:
            notes.append(dict(cache[key], substance=name, casrn=cas,
                              retrieval_note="cached from an earlier run of 64"))
            continue
        got = None
        for attempt in range(4):
            try:
                req = urllib.request.Request(
                    ICE_API + "?" + urllib.parse.urlencode({"chemid": cas}))
                with urllib.request.urlopen(req, timeout=120) as r:
                    raw = r.read().decode("utf-8", "replace")
                try:
                    j = json.loads(raw)
                except ValueError:
                    head = raw.strip().splitlines()[0] if raw.strip() else ""
                    if "not found" in head.lower():
                        got = {"state": "not_in_ice_inventory",
                               "n_endpoints": 0, "n_real_lab": 0,
                               "detail": head[:160]}
                    else:
                        got = {"state": "unparseable_response",
                               "n_endpoints": 0, "n_real_lab": 0,
                               "detail": head[:160]}
                    break
                eps = (j or {}).get("endPoints") or []
                real = sum(1 for e in eps
                           if (e.get("assaySource") or "") in REAL_LABS)
                got = {"state": "in_ice_inventory", "n_endpoints": len(eps),
                       "n_real_lab": real, "detail": ""}
                break
            except Exception as e:
                msg = str(e)
                if "429" in msg and attempt < 3:
                    time.sleep(25.0 * (attempt + 1))
                    continue
                got = {"state": "access_blocked", "n_endpoints": 0,
                       "n_real_lab": 0, "detail": msg[:160]}
                break
        got["retrieval_note"] = ("urllib against the ICE REST API; no web-reading "
                                 "tool was used for this row")
        cache[key] = got
        notes.append(dict(got, substance=name, casrn=cas))
        time.sleep(2.0)
    with open(CACHE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=1)
    return notes


# ------------------------------------------------------------ assay 분류
def classify(assay, endpoint="", source=""):
    """assay 를 영역으로 나눈다. 'MEA 에 값이 있다' 와 'CYP 억제에 값이
    있다' 는 농도가산을 걸기에 전혀 다른 근거다."""
    a = str(assay)
    hay = re.sub(r"[_\-]", " ", a + " " + str(endpoint))
    if str(source) not in REAL_LABS:
        if a.startswith(("OPERA,", "CERAPP,", "CoMPARA,", "CATMoS,", "SEEM3,",
                         "httk,")) or "Pathway Model" in a or \
                a in ("Molecular Weight",):
            return "qsar_or_model_prediction", "model"
        return "in_vivo_or_legacy_summary", "non_assay"
    if a.startswith(MEA_PREFIX):
        return "mea_network_formation_dnt", "measured"
    if a.startswith("CCTE_Mundy"):
        return "neural_progenitor_hci", "measured"
    if "SHH" in a.upper() or "GLI3" in a.upper():
        return "neurodevelopmental_signalling", "measured"
    if re.search(r"hERG|KCNH2", a, re.I):
        return "ion_channel_cardiac", "measured"
    if NEURO.search(hay) and not NOT_NEURO.search(hay):
        return "neuroreceptor_or_enzyme", "measured"
    if re.search(r"p450|CYP\d", a, re.I):
        return "xenobiotic_metabolism_cyp", "measured"
    if re.search(r"DT40", a, re.I):
        return "dna_damage", "measured"
    if re.search(r"viability|_AB$|_LDH$|cytotox", a, re.I):
        return "cytotoxicity", "measured"
    if re.search(r"_AR_|_ER[ab]?_|_GR_|_PR_|_PXR|_TR_|_PPAR|ERR|_AR$|NR_", a):
        return "nuclear_receptor", "measured"
    return "other_measured", "measured"


def is_neuro_domain(dom):
    return dom in ("mea_network_formation_dnt", "neural_progenitor_hci",
                   "neurodevelopmental_signalling", "neuroreceptor_or_enzyme")


# ------------------------------------------------------------ 가드 (58 과 동일)
def judge(r):
    """58 의 judge 를 글자 그대로 옮긴 것. 판정이 58 과 비교되려면 같아야 한다."""
    call = str(r.get("Call", ""))
    acc = r.get("acc")
    pod = r.get("cytotox_pod")
    readout = str(r.get("Cytotoxicity readout", ""))

    if call.startswith("QC-Omit"):
        return "no", "qc_omit", "ICE flagged this row as failing chemical QC"
    if call.startswith("Flag-Omit"):
        return "no", "flag_omit", "ICE omitted it: curve direction opposes intent"
    if call != "Active":
        return "no", "not_active", "not called active in this assay"
    if acc != acc:
        return "no", "no_acc", "active but the activity concentration (ACC) is empty"
    if pod != pod:
        ctcall = str(r.get("Cytotoxicity call", ""))
        if ctcall == "Inactive":
            return "yes", "cytotox_tested_inactive", (
                "cytotoxicity was measured in the paired assay (%s) and was not "
                "active, so there was no POD to cross"
                % str(r.get("Cytotoxicity source", "")))
        return "no", "cytotox_not_assessed", (
            "no cytotoxicity POD and the call is not Inactive (%r); there is no "
            "basis to say this activity is not cell death" % ctcall)
    if pod < acc * CYTOTOX_MARGIN:
        return "no", "cytotox_first", (
            "cytotoxicity POD %.3f is under %.1fx the activity threshold %.3f; "
            "this 'activity' is not separable from cell death"
            % (pod, CYTOTOX_MARGIN, acc))
    if readout != MEASURED_READOUT:
        return "yes", "cytotox_pod_estimated", (
            "the cytotoxicity POD is an estimate (%s), not a measured AC50; the "
            "precedence judgement rests on a lower grade of evidence" % readout)
    return "yes", "clean", ""


def widen(df, arm):
    """endpoint 가 행으로 쌓여 있다. assay x substance 로 눕힌다 (58 과 같은 방식)."""
    keep = df[df.endpoint.notna()]
    w = keep.pivot_table(index=["substance", "assay"], columns="endpoint",
                         values="value", aggfunc="first").reset_index()
    w.columns.name = None
    src = (keep.dropna(subset=["assay"])
               .groupby(["substance", "assay"]).assay_source
               .agg(lambda s: next((x for x in s if isinstance(x, str) and x), ""))
               .reset_index().rename(columns={"assay_source": "assay_source"}))
    w = w.merge(src, on=["substance", "assay"], how="left")
    w["assay_source"] = w.assay_source.fillna("")
    w["arm"] = arm
    for c in ("ACC", "AC50", "Cytotoxicity POD", "Top of curve", "Call",
              "Cytotoxicity readout", "Cytotoxicity call", "Cytotoxicity source"):
        if c not in w.columns:
            w[c] = pd.NA
    w["acc"] = num(w["ACC"])
    w["ac50"] = num(w["AC50"])
    w["cytotox_pod"] = num(w["Cytotoxicity POD"])
    w["top_of_curve"] = num(w["Top of curve"])
    w["cytotox_margin"] = (w.cytotox_pod / w.acc).round(2)
    dom = w.apply(lambda r: classify(r.assay, "", r.assay_source),
                  axis=1, result_type="expand")
    w["assay_domain"] = dom[0]
    w["measurement_class"] = dom[1]
    w["neuro_relevant"] = w.assay_domain.map(is_neuro_domain)
    v = w.apply(judge, axis=1, result_type="expand")
    w["usable"] = v[0]
    w["guard_verdict"] = v[1]
    w["guard_note"] = v[2]
    # 모델 출력은 활성이든 아니든 58 이 먹으면 안 된다. 가드를 '우회'하는 길이다.
    bad = w.measurement_class != "measured"
    w.loc[bad & (w.usable == "yes"), "guard_note"] = (
        "rejected by 64: assaySource is empty, so this ACC is a QSAR or pathway "
        "model output, not a measurement; 58's guards were written for measured "
        "concentration-response and would be bypassed silently here")
    w.loc[bad & (w.usable == "yes"), "guard_verdict"] = "not_a_measurement"
    w.loc[bad, "usable"] = "no"
    return w


# ------------------------------------------------------------ 본체
def main():
    print("64. 약물 팔의 측정 신경활성 폭\n")
    gaps = []

    ident = rd("01d_identity_all32.csv")
    ident["substance_key"] = ident.requested_name.str.strip().str.lower()
    n32 = len(ident)

    drug_raw = rd("23_ice_all_endpoints.csv")
    ins_raw = rd("46_insecticide_ice_all.csv")

    # ---- 1. 23 층이 못 받은 물질을 다시 묻는다 -------------------------------
    have = set(drug_raw.substance.str.lower().unique())
    missing = [(r.requested_name, str(r.cas_incb).strip())
               for r in ident.itertuples()
               if r.substance_key not in have]
    print("1. 23 층이 ICE 에서 못 받은 물질 %d개를 다시 묻는다" % len(missing))
    probes = ice_probe([(n, c) for n, c in missing if re.match(r"^\d{2,7}-\d{2}-\d$", c)])
    probe_state = {}
    for p in probes:
        probe_state[p["substance"].strip().lower()] = p
        print("   %-28s %-12s %s (종점 %d, 실측실험실 %d)"
              % (p["substance"], p["casrn"], p["state"], p["n_endpoints"],
                 p["n_real_lab"]))
        if p["state"] == "access_blocked":
            gt = "access_blocked"
        elif p["state"] == "in_ice_inventory" and p["n_real_lab"] == 0:
            # ICE 재고에는 있는데 실측 행이 0 이다. 재고에 있다는 것과 시험됐다는
            # 것은 다른 사실이라 여기서 섞으면 안 된다.
            gt = "in_inventory_never_tested"
        else:
            gt = p["state"]
        gaps.append({
            "stage": "ice_inventory", "substance": p["substance"],
            "assay": "", "arm": "drug",
            "gap_type": gt,
            "detail": p["detail"] or (
                "ICE returned %d endpoints, %d of them from a real screening lab"
                % (p["n_endpoints"], p["n_real_lab"])),
            "retrieval_note": p["retrieval_note"],
            "source_db": ICE_DB, "source_url": ICE_API})
    for n, c in missing:
        if not re.match(r"^\d{2,7}-\d{2}-\d$", str(c)):
            gaps.append({
                "stage": "ice_inventory", "substance": n, "assay": "",
                "arm": "drug", "gap_type": "no_casrn",
                "detail": "no CASRN on the identity row, so ICE cannot be queried",
                "retrieval_note": "", "source_db": ICE_DB, "source_url": ICE_API})

    # ---- 2. 32물질 x 스크리닝 상태 ------------------------------------------
    D = widen(drug_raw, "drug")
    I = widen(ins_raw, "insecticide")

    real = drug_raw[drug_raw.assay_source.isin(REAL_LABS)]
    mea = drug_raw[drug_raw.assay.astype(str).str.startswith(MEA_PREFIX)]
    mea_call = mea[mea.endpoint == "Call"]

    inv = []
    for r in ident.itertuples():
        k = r.substance_key
        dsub = drug_raw[drug_raw.substance.str.lower() == k]
        rsub = real[real.substance.str.lower() == k]
        msub = mea_call[mea_call.substance.str.lower() == k]
        wsub = D[(D.substance.str.lower() == k) & (D.measurement_class == "measured")]
        pr = probe_state.get(k)

        if dsub.empty and pr is None:
            in_ice, n_ep, n_real = "unknown", 0, 0
        elif dsub.empty:
            in_ice = "yes" if pr["state"] == "in_ice_inventory" else "no"
            n_ep, n_real = pr["n_endpoints"], pr["n_real_lab"]
        else:
            in_ice, n_ep, n_real = "yes", len(dsub), len(rsub)

        calls = msub.value.value_counts().to_dict()
        act = wsub[wsub.Call == "Active"]
        act_acc = act[act.acc.notna()]
        usable = wsub[wsub.usable == "yes"]
        usable_neuro = usable[usable.neuro_relevant]

        if n_real == 0:
            state = "never_tested"
            why = ("no invitroDB row from any real screening lab; every ICE row "
                   "for this substance is a QSAR prediction or a legacy in vivo "
                   "summary" if in_ice == "yes"
                   else "not in the ICE / invitroDB chemical inventory at all")
        elif act_acc.empty:
            state = "tested_inactive"
            why = ("screened in %d invitroDB rows and never called active with an "
                   "activity concentration" % n_real)
        elif usable.empty:
            state = "tested_active_fails_guard"
            why = ("active with an ACC in %d assays, but every one is rejected by "
                   "58's guards (%s)" % (len(act_acc),
                                         ", ".join(sorted(set(act_acc.guard_verdict)))))
        elif usable_neuro.empty:
            state = "tested_active_fails_guard"
            why = ("%d assays pass 58's guards, but none is a neurotoxicity "
                   "endpoint (domains: %s); concentration addition on these would "
                   "be a different claim from the project's"
                   % (len(usable), ", ".join(sorted(set(usable.assay_domain)))))
        else:
            state = "usable"
            why = "%d guard-passing neuro assays" % len(usable_neuro)

        inv.append({
            "substance": r.requested_name, "grid_class": r.grid_class,
            "substance_class": r.substance_class, "incb_list": r.incb_list,
            "schedule": r.schedule, "casrn": r.cas_incb,
            "in_ice_inventory": in_ice,
            "n_ice_rows_total": n_ep,
            "n_ice_rows_real_lab": n_real,
            "screened_in_any_invitrodb_assay": "yes" if n_real else "no",
            "n_mea_dnt_assays_tested": int(len(msub)),
            "mea_active": int(calls.get("Active", 0)),
            "mea_inactive": int(calls.get("Inactive", 0)),
            "mea_flag_or_qc_omit": int(sum(v for k2, v in calls.items()
                                           if "Omit" in str(k2))),
            "n_assays_active_with_acc": int(len(act_acc)),
            "n_assays_passing_58_guards": int(len(usable)),
            "n_neuro_assays_passing_58_guards": int(len(usable_neuro)),
            "screening_state": state,
            "state_reason": why,
            "source_db": ICE_DB, "source_url": ICE_URL,
            "retrieved_date": TODAY,
            "retrieval_note": ("committed 23_ice_all_endpoints.csv (urllib against "
                               "the ICE REST API); no web-reading tool was used"),
            "limitation": (
                "'never tested' is a statement about invitroDB coverage as ICE "
                "exposes it, not about the world's literature. A substance absent "
                "here may still have published concentration-response data in a "
                "format these guards cannot check."),
        })
    inv = pd.DataFrame(inv)
    p1 = wr(inv, "64_drug_screening_inventory.csv")

    print("\n2. 32물질 스크리닝 상태")
    for k, v in inv.screening_state.value_counts().items():
        print("     %-28s %d" % (k, v))
    print("   ICE 재고 안: %d / %d" % ((inv.in_ice_inventory == "yes").sum(), n32))
    print("   invitroDB 실측 assay 에 한 번이라도 오른 물질: %d / %d"
          % ((inv.screened_in_any_invitrodb_assay == "yes").sum(), n32))
    print("   MEA DNT 배터리에 오른 물질: %d / %d"
          % ((inv.n_mea_dnt_assays_tested > 0).sum(), n32))
    for r in inv[inv.n_mea_dnt_assays_tested > 0].itertuples():
        print("     %-16s assay %d  활성 %d  비활성 %d  Omit %d"
              % (r.substance, r.n_mea_dnt_assays_tested, r.mea_active,
                 r.mea_inactive, r.mea_flag_or_qc_omit))

    # ---- 3. 규제 등급 x 스크리닝 여부 ---------------------------------------
    sa = []
    for col in ("incb_list", "substance_class", "grid_class", "schedule"):
        for lev, g in inv.groupby(col):
            sa.append({"split": col, "level": lev, "n_substances": len(g),
                       "n_screened": int((g.screened_in_any_invitrodb_assay
                                          == "yes").sum()),
                       "n_never_tested": int((g.screening_state
                                              == "never_tested").sum()),
                       "n_in_mea": int((g.n_mea_dnt_assays_tested > 0).sum())})
    sa = pd.DataFrame(sa)
    sa["pct_screened"] = (100.0 * sa.n_screened / sa.n_substances).round(1)

    # 황색(마약) vs 녹색(향정신성) 2x2
    y = inv[inv.incb_list == "yellow"]
    g_ = inv[inv.incb_list == "green"]
    tab = [[int((y.screened_in_any_invitrodb_assay == "yes").sum()),
            int((y.screened_in_any_invitrodb_assay == "no").sum())],
           [int((g_.screened_in_any_invitrodb_assay == "yes").sum()),
            int((g_.screened_in_any_invitrodb_assay == "no").sum())]]
    try:
        from scipy.stats import fisher_exact
        orr, pv = fisher_exact(tab)
        ftxt = "Fisher exact two-sided p=%.4g, odds ratio=%.3f" % (pv, orr)
    except Exception as e:
        ftxt = "fisher not computed: %s" % e
    sa["test_2x2_yellow_vs_green"] = ""
    sa.loc[sa.index[0], "test_2x2_yellow_vs_green"] = (
        "yellow(narcotic) screened %d / not %d; green(psychotropic) screened "
        "%d / not %d; %s" % (tab[0][0], tab[0][1], tab[1][0], tab[1][1], ftxt))
    for c, v in (("source_db", "INCB Yellow/Green List via 01d_identity_all32.csv "
                               "crossed with " + ICE_DB),
                 ("source_url", ICE_URL), ("retrieved_date", TODAY),
                 ("retrieval_note", "derived from committed files; no new retrieval"),
                 ("limitation",
                  "INCB list membership is a proxy for procurement difficulty, not "
                  "a measurement of it. Tox21 library composition was not read "
                  "directly; this is an association over 32 substances, and with "
                  "n=32 the test is underpowered to separate scheduling from the "
                  "age and commercial status of each molecule.")):
        sa[c] = v
    p2 = wr(sa, "64_schedule_association.csv")
    print("\n3. 규제 등급 가설")
    print("   %s" % sa.loc[sa.index[0], "test_2x2_yellow_vs_green"])
    for r in sa[sa.split == "incb_list"].itertuples():
        print("     %-8s n=%-3d 스크린됨 %-3d (%.0f%%)  MEA %d"
              % (r.level, r.n_substances, r.n_screened, r.pct_screened, r.n_in_mea))
    for r in sa[sa.split == "grid_class"].itertuples():
        print("     %-16s n=%-3d 스크린됨 %-3d (%.0f%%)"
              % (r.level, r.n_substances, r.n_screened, r.pct_screened))

    # ---- 4. 확장 역가표 (58 이 먹을 수 있는 모양) ----------------------------
    ext = D[(D.measurement_class == "measured") & (D.Call == "Active")
            & D.acc.notna()].copy()
    cols = ["substance", "assay", "arm", "assay_source", "assay_domain",
            "measurement_class", "neuro_relevant", "Call", "ACC", "AC50",
            "BMD", "Cytotoxicity POD", "Cytotoxicity readout",
            "Cytotoxicity call", "Cytotoxicity source", "Top of curve",
            "acc", "ac50", "cytotox_pod", "top_of_curve", "cytotox_margin",
            "usable", "guard_verdict", "guard_note"]
    for c in cols:
        if c not in ext.columns:
            ext[c] = pd.NA
    ext = ext[cols]
    ext["consumable_by_58"] = ext.apply(
        lambda r: "yes" if (r.usable == "yes" and r.neuro_relevant)
        else ("yes_non_neuro_domain" if r.usable == "yes" else "no"), axis=1)
    ext["source_db"] = ICE_DB
    ext["source_url"] = ICE_URL
    ext["retrieved_date"] = TODAY
    ext["retrieval_note"] = ("committed 23_ice_all_endpoints.csv (urllib against "
                             "the ICE REST API); no web-reading tool was used")
    ext["limitation"] = (
        "ACC is the concentration at which that assay's own activity cutoff is "
        "crossed, not a human exposure, and ACCs from different assays are not "
        "interchangeable. Rows outside the MEA developmental-neurotoxicity "
        "battery are not neurotoxicity endpoints: a concentration-addition sum "
        "over a CYP or nuclear-receptor endpoint is a statement about that "
        "endpoint, not about network activity in neurons.")
    p3 = wr(ext, "64_drug_arm_potency_extended.csv")
    print("\n4. 확장 역가표 %d행 (측정 + Active + ACC 있음)" % len(ext))
    print("   58 가드 통과: %d행 / 물질 %d개"
          % ((ext.usable == "yes").sum(),
             ext[ext.usable == "yes"].substance.nunique()))
    print("   그 중 신경 영역: %d행 / 물질 %d개"
          % ((ext.consumable_by_58 == "yes").sum(),
             ext[ext.consumable_by_58 == "yes"].substance.nunique()))
    print("   영역별 (가드 통과분):")
    for k, v in ext[ext.usable == "yes"].assay_domain.value_counts().items():
        print("     %-34s %d" % (k, v))

    # ---- 5. 양 팔이 같이 오른 assay ------------------------------------------
    Dm = D[D.measurement_class == "measured"]
    Im = I[I.measurement_class == "measured"]
    mat = []
    for assay in sorted(set(Dm.assay) | set(Im.assay)):
        dd = Dm[Dm.assay == assay]
        ii = Im[Im.assay == assay]
        da = dd[(dd.Call == "Active") & dd.acc.notna()]
        ia = ii[(ii.Call == "Active") & ii.acc.notna()]
        du = dd[dd.usable == "yes"]
        iu = ii[ii.usable == "yes"]
        dom, _ = classify(assay, "", (dd.assay_source.iloc[0] if len(dd)
                                      else ii.assay_source.iloc[0]))
        mat.append({
            "assay": assay, "assay_domain": dom,
            "neuro_relevant": is_neuro_domain(dom),
            "n_drugs_tested": dd.substance.nunique(),
            "n_drugs_active_with_acc": da.substance.nunique(),
            "n_drugs_passing_guards": du.substance.nunique(),
            "drugs_passing_guards": "; ".join(sorted(du.substance.unique())),
            "n_insecticides_tested": ii.substance.nunique(),
            "n_insecticides_active_with_acc": ia.substance.nunique(),
            "n_insecticides_passing_guards": iu.substance.nunique(),
            "both_arms_tested": bool(len(dd) and len(ii)),
            "both_arms_usable": bool(len(du) and len(iu)),
        })
    mat = pd.DataFrame(mat)
    for c, v in (("source_db", ICE_DB), ("source_url", ICE_URL),
                 ("retrieved_date", TODAY),
                 ("retrieval_note", "derived from committed ICE extracts"),
                 ("limitation",
                  "'tested on both arms' is necessary but not sufficient for "
                  "concentration addition: the two arms must also be active, pass "
                  "the cytotoxicity and QC guards, and reach comparable maximal "
                  "effects.")):
        mat[c] = v
    p4 = wr(mat, "64_cross_arm_assay_matrix.csv")
    print("\n5. 양 팔 교차 assay 행렬 %d행" % len(mat))
    print("   양 팔 모두 시험된 assay: %d" % mat.both_arms_tested.sum())
    print("   양 팔 모두 가드 통과: %d (그 중 신경 %d)"
          % (mat.both_arms_usable.sum(),
             int((mat.both_arms_usable & mat.neuro_relevant).sum())))
    for r in mat[mat.both_arms_usable & mat.neuro_relevant].itertuples():
        print("     [신경] %-52s 약물: %s"
              % (r.assay[:52], r.drugs_passing_guards))
    for r in mat[mat.both_arms_usable & ~mat.neuro_relevant].itertuples():
        print("     [비신경/%s] %-34s 약물: %s"
              % (r.assay_domain[:18], r.assay[:34], r.drugs_passing_guards))

    # ---- 6. 확장 역가표 위의 농도가산 후보 ----------------------------------
    rows = []
    ok_d = Dm[Dm.usable == "yes"]
    ok_i = Im[Im.usable == "yes"]
    for assay in sorted(set(ok_d.assay) & set(ok_i.assay)):
        dom, _ = classify(assay, "", ok_d[ok_d.assay == assay].assay_source.iloc[0])
        for a in ok_d[ok_d.assay == assay].itertuples():
            for b in ok_i[ok_i.assay == assay].itertuples():
                ca, cb = a.acc, b.acc
                gap = None
                if a.top_of_curve == a.top_of_curve and b.top_of_curve == b.top_of_curve:
                    gap = round(abs(abs(a.top_of_curve) - abs(b.top_of_curve)), 1)
                rows.append({
                    "assay": assay, "assay_domain": dom,
                    "neuro_relevant": is_neuro_domain(dom),
                    "already_in_58": (dom == "mea_network_formation_dnt"),
                    "drug": a.substance, "insecticide": b.substance,
                    "drug_acc_uM": round(ca, 4),
                    "insecticide_acc_uM": round(cb, 4),
                    "null_model": "concentration addition (Loewe), threshold level",
                    "predicted_mixture_threshold_total_uM":
                        round(1.0 / (0.5 / ca + 0.5 / cb), 4),
                    "drug_conc_at_half_own_threshold_uM": round(ca / 2.0, 4),
                    "insecticide_conc_at_half_own_threshold_uM": round(cb / 2.0, 4),
                    "toxic_unit_sum_at_those_two": 1.0,
                    "drug_cytotox_margin": a.cytotox_margin,
                    "insecticide_cytotox_margin": b.cytotox_margin,
                    "drug_guard": a.guard_verdict,
                    "insecticide_guard": b.guard_verdict,
                    "max_effect_gap_pct": gap,
                    "evidence_grade":
                        "prediction_from_two_single_substance_measurements",
                })
    add = pd.DataFrame(rows)
    if not add.empty:
        add["interpretation_warning"] = add.apply(
            lambda r: ("" if r.neuro_relevant else
                       "NOT a neurotoxicity endpoint. Adding toxic units here "
                       "predicts a threshold effect on %s, which is not the "
                       "project's neurodevelopmental claim and must not be "
                       "reported as one." % r.assay_domain), axis=1)
        for c, v in (("source_db", ICE_DB), ("source_url", ICE_URL),
                     ("retrieved_date", TODAY),
                     ("retrieval_note", "derived from committed ICE extracts"),
                     ("limitation",
                      "A prediction, not a measurement: nobody mixed these two "
                      "substances. Concentration addition assumes comparable "
                      "maximal effects; where max_effect_gap_pct is large the "
                      "prediction holds only at the activity threshold. Neither "
                      "concentration is a human exposure.")):
            add[c] = v
        add = add.sort_values(["neuro_relevant", "assay",
                               "predicted_mixture_threshold_total_uM"],
                              ascending=[False, True, True])
    p5 = wr(add, "64_candidate_addition_pairs.csv")
    print("\n6. 농도가산 후보 %d쌍" % len(add))
    if not add.empty:
        print("   신경 영역 %d쌍 / 약물 %s"
              % (int(add.neuro_relevant.sum()),
                 ", ".join(sorted(add[add.neuro_relevant].drug.unique()))))
        print("   58 이 이미 쓰는 MEA 쌍: %d" % int(add.already_in_58.sum()))
        nn = add[~add.neuro_relevant]
        print("   비신경 영역 %d쌍 / 약물 %d개 (%s)"
              % (len(nn), nn.drug.nunique(), ", ".join(sorted(nn.drug.unique()))))

    # ---- 7. 외부 DB 가 넓혀 주는가 ------------------------------------------
    ebd = []

    def shared_block(db, dcol, icol, dfs, ifs, keyname, note):
        dk = set()
        for f, c in dfs:
            dk |= set(rd(f)[c].dropna().astype(str))
        ik = set()
        for f, c in ifs:
            ik |= set(rd(f)[c].dropna().astype(str))
        return {"source_db": db, "key_unit": keyname,
                "n_keys_drug_arm": len(dk), "n_keys_insecticide_arm": len(ik),
                "n_keys_shared": len(dk & ik), "note": note}

    ebd.append(shared_block(
        "ChEMBL (mechanism + activity)", None, None,
        [("04_chembl_targets.csv", "assay_chembl_id")],
        [("45_insecticide_chembl.csv", "assay_chembl_id")],
        "assay_chembl_id",
        "ChEMBL assay ids are shared across arms, but ChEMBL activities carry no "
        "paired cytotoxicity POD, no ICE QC call and no curve top, so none of "
        "58's four guards can be evaluated. A potency handed to 58 from here "
        "would bypass all four silently."))
    ebd.append(shared_block(
        "PubChem BioAssay", None, None,
        [("04_pubchem_assays.csv", "aid"), ("04d_tox21_neuro_assays.csv", "aid")],
        [("45_insecticide_assays.csv", "aid")],
        "PubChem AID",
        "The AIDs shared across arms are overwhelmingly the same Tox21 assays ICE "
        "already exposes, but PubChem's assaysummary gives AC50/Potency without "
        "the paired cytotoxicity POD, the QC call or the curve top. It is the same "
        "measurement, less well annotated, so it widens nothing and loses guards."))
    ebd = pd.DataFrame(ebd)
    for c, v in (("source_url",
                  "https://www.ebi.ac.uk/chembl/ ; "
                  "https://pubchem.ncbi.nlm.nih.gov/"),
                 ("retrieved_date", TODAY),
                 ("retrieval_note",
                  "computed from the project's committed ChEMBL and PubChem "
                  "extracts; no new retrieval was made for this row"),
                 ("limitation",
                  "Sharing an assay identifier is not sharing a comparable "
                  "potency: ChEMBL and PubChem mix binding affinity with "
                  "functional potency and do not report the cytotoxicity, QC and "
                  "max-effect fields 58 needs.")):
        ebd[c] = v
    p6 = wr(ebd, "64_external_db_breadth.csv")
    print("\n7. 외부 DB")
    for r in ebd.itertuples():
        print("   %-32s %-18s 약물 %5d / 살충제 %5d / 공유 %4d"
              % (r.source_db, r.key_unit, r.n_keys_drug_arm,
                 r.n_keys_insecticide_arm, r.n_keys_shared))

    # ---- 8. 공백을 전부 행으로 ----------------------------------------------
    for r in inv.itertuples():
        if r.screening_state == "usable":
            continue
        gaps.append({
            "stage": "drug_arm_breadth", "substance": r.substance, "assay": "",
            "arm": "drug", "gap_type": r.screening_state,
            "detail": r.state_reason, "retrieval_note": r.retrieval_note,
            "source_db": ICE_DB, "source_url": ICE_URL})
    # MEA 배터리: 물질 x assay 단위로 '한 번도 안 올랐다' 를 남긴다
    mea_assays = sorted(set(a for a in drug_raw.assay.astype(str).unique()
                            if a.startswith(MEA_PREFIX)))
    tested_pairs = set(zip(mea_call.substance.str.lower(), mea_call.assay))
    for r in ident.itertuples():
        for a in mea_assays:
            if (r.substance_key, a) in tested_pairs:
                continue
            gaps.append({
                "stage": "mea_battery", "substance": r.requested_name,
                "assay": a, "arm": "drug", "gap_type": "never_tested",
                "detail": "no invitroDB row for this substance in this assay; it "
                          "was not screened, which is different from being "
                          "screened and inactive",
                "retrieval_note": "", "source_db": ICE_DB, "source_url": ICE_URL})
    for r in mea_call.itertuples():
        if str(r.value) == "Active":
            continue
        gaps.append({
            "stage": "mea_battery", "substance": r.substance, "assay": r.assay,
            "arm": "drug",
            "gap_type": ("tested_inactive" if str(r.value) == "Inactive"
                         else "tested_" + str(r.value).lower().replace("-", "_")),
            "detail": "screened in this assay and the ICE call was %r" % r.value,
            "retrieval_note": "", "source_db": ICE_DB, "source_url": ICE_URL})
    # 확장 역가표에서 가드에 걸린 것
    for r in D[(D.usable == "no") & (D.Call == "Active") & D.acc.notna()].itertuples():
        gaps.append({
            "stage": "guard", "substance": r.substance, "assay": r.assay,
            "arm": "drug", "gap_type": r.guard_verdict, "detail": r.guard_note,
            "retrieval_note": "", "source_db": ICE_DB, "source_url": ICE_URL})

    gp = pd.DataFrame(gaps)
    gp["retrieved_date"] = TODAY
    gp["limitation"] = ("An absence is a result. never_tested, tested_inactive and "
                        "a guard rejection are three different facts and are kept "
                        "in three different gap_type values.")
    p7 = wr(gp, "64_activity_gaps.csv")
    print("\n8. 공백/배제 %d행" % len(gp))
    for k, v in gp.gap_type.value_counts().items():
        print("     %-28s %d" % (k, v))

    print("\n저장:\n  %s" % "\n  ".join([p1, p2, p3, p4, p5, p6, p7]))

    # ---- 9. 한 줄 결론 -------------------------------------------------------
    neu = add[add.neuro_relevant] if not add.empty else add
    drugs_neuro = sorted(neu.drug.unique()) if len(neu) else []
    print("\n결론: 신경 종점 위에서 농도가산을 걸 수 있는 약물 = %s"
          % (", ".join(drugs_neuro) or "없음"))

    # 58 과 대조한다. 64 는 전체 종점 공간에서 출발했으므로, 58 의 신경
    # 부분집합 위에서 **같은 쌍**이 나와야 한다. 다르면 둘 중 하나가 틀렸다.
    f58 = os.path.join(DATA, "58_mea_concentration_addition.csv")
    if os.path.exists(f58):
        old = pd.read_csv(f58, encoding="utf-8-sig")
        a = set(zip(old.assay, old.drug, old.insecticide))
        b = set(zip(neu.assay, neu.drug, neu.insecticide)) if len(neu) else set()
        print("대조 58: 58 의 쌍 %d, 64 의 신경 쌍 %d, 일치 %d, 64 에만 %d, "
              "58 에만 %d" % (len(a), len(b), len(a & b), len(b - a), len(a - b)))
        if a != b:
            print("  경고: 두 경로가 같은 쌍을 내지 않는다. 가드나 필터가 어긋났다.")
    else:
        print("대조 58: 58 의 산출물이 없어 대조하지 못했다 (58 을 먼저 돌려라)")


if __name__ == "__main__":
    main()
