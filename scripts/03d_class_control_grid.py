# -*- coding: utf-8 -*-
"""세 계열 31종의 모든 쌍 x 신경,호흡 결과어 격자.

왜 이것이 필요한가
  기존 분석은 오피오이드 x 벤조 180쌍과 호흡억제뿐이었다. 그래서 두 가지를
  물을 수 없었다.
    1. 호흡억제 말고 **신경독성** 은 어떤가 (경련, 혼수, 섬망, 실조 ...).
    2. 오피오이드+벤조가 **특별한가**, 아니면 중추를 누르는 약 아무 둘이나
       같아 보이는가.
  두 번째가 핵심이다. 대조군 없이 "이 조합이 위험하다" 고 말하면, 사실은
  "중추억제제는 다 그렇다" 일 수도 있다. 계열 내 쌍과 다른 계열 간 쌍을
  같은 자를 대고 재야 그 말을 할 수 있다.

설계
  31종 = 오피오이드 12 + 벤조,Z약물 15 + 진정,해리 4 (01b 가 자료로 고름)
  465쌍 = 31종에서 둘을 고르는 모든 경우. 계열 내 쌍도 포함한다.
  20개 결과어 = 호흡 5 + 신경 12 + 대조 3

기록 단위
  FAERS 한 건 = 자발보고 한 건. 환자 수도 피해 건수도 아니다. 노출 분모가
  없으므로 발생률이 아니라 **비례보고비(ROR)** 만 말할 수 있다.

출력
  data/03d_class_singles.csv     물질 단독 보고 수
  data/03d_class_pair_totals.csv 쌍별 동시 보고 수
  data/03d_class_ao_grid.csv     쌍 x 결과어 x ROR
"""
import itertools
import json
import math
import os
import sys
import time

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _openfda as of

DATA = of.DATA
CACHE = os.path.join(DATA, "_cache_class_grid.json")
RETRIEVED = time.strftime("%Y-%m-%d")

AO_RESP = ["RESPIRATORY DEPRESSION", "RESPIRATORY ARREST", "RESPIRATORY FAILURE",
           "HYPOVENTILATION", "APNOEA"]
AO_NEURO = ["COMA", "SEIZURE", "SOMNOLENCE", "SEDATION", "LOSS OF CONSCIOUSNESS",
            "DELIRIUM", "ENCEPHALOPATHY", "COGNITIVE DISORDER", "ATAXIA",
            "DYSARTHRIA", "MYOCLONUS", "DRUG WITHDRAWAL SYNDROME"]
AO_CONTRAST = ["DEATH", "COMPLETED SUICIDE", "OVERDOSE"]
AO_TERMS = AO_RESP + AO_NEURO + AO_CONTRAST
GROUP = ({t: "respiratory" for t in AO_RESP})
GROUP.update({t: "neurotoxicity" for t in AO_NEURO})
GROUP.update({t: "contrast" for t in AO_CONTRAST})

MIN_PAIR = 10          # 쌍 보고가 이보다 적으면 결과어를 묻지 않는다


def ror(a, b, c, d):
    corrected = min(a, b, c, d) <= 0
    if corrected:
        a, b, c, d = a + .5, b + .5, c + .5, d + .5
    r = (a / b) / (c / d)
    se = math.sqrt(1 / a + 1 / b + 1 / c + 1 / d)
    return r, r * math.exp(-1.96 * se), r * math.exp(1.96 * se), corrected


def load_cache():
    return json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}


def save_cache(c):
    json.dump(c, open(CACHE, "w", encoding="utf-8"))


def main():
    tgt = pd.read_csv(os.path.join(DATA, "01_incb_targets.csv"))
    third = pd.read_csv(os.path.join(DATA, "01b_third_class.csv"))
    subs = []
    for _, r in tgt.iterrows():
        nm = str(r.name_inn).lower().strip()
        if nm and nm != "nan":
            subs.append((nm, "opioid" if r.grid_role == "opioid" else "benzodiazepine"))
    for _, r in third.iterrows():
        subs.append((str(r["name"]).lower().strip(), "sedative"))
    subs = sorted(set(subs))
    role = dict(subs)
    names = [n for n, _ in subs]
    print("물질 %d종: 오피오이드 %d / 벤조 %d / 진정 %d"
          % (len(names), sum(1 for r in role.values() if r == "opioid"),
             sum(1 for r in role.values() if r == "benzodiazepine"),
             sum(1 for r in role.values() if r == "sedative")))

    cache = load_cache()
    print("캐시 %d건, 스레드 %d, 초당 %.1f건" % (len(cache), of.WORKERS, of.RATE))

    # --- 1. 전체 보고 수와 결과어 전역 주변값 --------------------------------
    n_all = of.total()
    gm = of.pmap(lambda t: of.total(of.q_rx(t)), AO_TERMS, label="전역")
    gmarg = dict(zip(AO_TERMS, gm))
    bad = [t for t, v in gmarg.items() if not v]
    if bad:
        raise SystemExit("FAERS 에 없는 결과어: %s" % bad)
    print("DB 전체 %s건, 결과어 %d개 확인" % (format(n_all, ","), len(AO_TERMS)))

    # --- 2. 단독 보고 수 ----------------------------------------------------
    need = [n for n in names if ("solo|" + n) not in cache]
    if need:
        vals = of.pmap(lambda n: of.total(of.q_sub(n)), need, label="단독")
        for n, v in zip(need, vals):
            if v is not None:
                cache["solo|" + n] = v
        save_cache(cache)
    solo = {n: cache.get("solo|" + n, 0) for n in names}

    # --- 3. 쌍 동시 보고 수 -------------------------------------------------
    pairs = list(itertools.combinations(names, 2))
    need = [p for p in pairs if ("pair|%s|%s" % p) not in cache]
    print("쌍 %d개 중 %d개 수집" % (len(pairs), len(need)))
    if need:
        vals = of.pmap(lambda p: of.total(of.q_sub(p[0]) + "+AND+" + of.q_sub(p[1])),
                       need, label="쌍")
        for p, v in zip(need, vals):
            if v is not None:
                cache["pair|%s|%s" % p] = v
        save_cache(cache)
    npair = {p: cache.get("pair|%s|%s" % p, 0) for p in pairs}

    # --- 4. 쌍 x 결과어 -----------------------------------------------------
    cells = [p for p in pairs if npair[p] >= MIN_PAIR]
    todo = [(a, b, t) for a, b in cells for t in AO_TERMS
            if ("ao|%s|%s|%s" % (a, b, t)) not in cache]
    print("격자 %d쌍 x %d결과어 = %d칸, 수집 %d건 (약 %d분)"
          % (len(cells), len(AO_TERMS), len(cells) * len(AO_TERMS), len(todo),
             round(len(todo) / of.RATE / 60)))
    if todo:
        def get(x):
            a, b, t = x
            return of.total(of.q_sub(a) + "+AND+" + of.q_sub(b) + "+AND+" + of.q_rx(t))
        vals = of.pmap(get, todo, label="격자")
        for (a, b, t), v in zip(todo, vals):
            if v is not None:
                cache["ao|%s|%s|%s" % (a, b, t)] = v
        save_cache(cache)

    # --- 5. 조립 ------------------------------------------------------------
    rows = []
    for a, b in cells:
        for t in AO_TERMS:
            k = "ao|%s|%s|%s" % (a, b, t)
            if k not in cache:
                continue
            na = int(cache[k])
            n_p = int(npair[(a, b)])
            g = int(gmarg[t])
            # 2x2: 이 쌍의 보고 중 결과어가 있는 것 vs 나머지 DB
            A, B = na, n_p - na
            C, D = g - na, n_all - n_p - (g - na)
            r, lo, hi, corr = ror(A, B, C, D)
            cp = "-".join(sorted([role[a], role[b]]))
            rows.append({
                "drug_a": a, "drug_b": b,
                "class_a": role[a], "class_b": role[b],
                "class_pair": cp,
                "same_class": role[a] == role[b],
                "reaction_pt": t, "ao_group": GROUP[t],
                "n_pair_reports": n_p,
                "n_a_reports": int(solo[a]), "n_b_reports": int(solo[b]),
                "n_pair_with_reaction": na,
                "pct_of_pair_reports": round(100.0 * na / n_p, 3) if n_p else None,
                "n_reaction_global": g, "faers_total_reports": n_all,
                "ror": round(r, 4), "ror_lo95": round(lo, 4), "ror_hi95": round(hi, 4),
                "zero_cell_corrected": corr,
                "signal": bool(lo > 1 and na >= 3),
                "source_db": "openFDA FAERS",
                "source_url": "https://api.fda.gov/drug/event.json",
                "retrieved_date": RETRIEVED,
                "ror_definition": ("reporting odds ratio of the term within reports "
                                   "naming both drugs, against the rest of FAERS; "
                                   "Haldane-Anscombe 0.5 when a cell is zero"),
                "limitation": ("spontaneous reports with no exposure denominator; "
                               "disproportionality only, never incidence or risk"),
            })
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(DATA, "03d_class_ao_grid.csv"),
               index=False, encoding="utf-8-sig")

    pd.DataFrame([{"substance": n, "grid_class": role[n], "n_reports": int(solo[n]),
                   "source_db": "openFDA FAERS", "retrieved_date": RETRIEVED}
                  for n in names]).to_csv(
        os.path.join(DATA, "03d_class_singles.csv"), index=False, encoding="utf-8-sig")

    pd.DataFrame([{"drug_a": a, "drug_b": b, "class_a": role[a], "class_b": role[b],
                   "class_pair": "-".join(sorted([role[a], role[b]])),
                   "same_class": role[a] == role[b],
                   "n_pair_reports": int(npair[(a, b)]),
                   "scored": npair[(a, b)] >= MIN_PAIR, "min_pair_reports": MIN_PAIR,
                   "source_db": "openFDA FAERS", "retrieved_date": RETRIEVED}
                  for a, b in pairs]).to_csv(
        os.path.join(DATA, "03d_class_pair_totals.csv"), index=False, encoding="utf-8-sig")

    print("\n격자 %d행" % len(out))
    print(out.groupby(["class_pair", "ao_group"]).signal.mean().round(3).to_string())


if __name__ == "__main__":
    main()
