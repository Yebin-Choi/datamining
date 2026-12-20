# -*- coding: utf-8 -*-
"""
S5.5, M4 상위 신호가 보고국가 군집의 인공물인지 검사한다.

attempts_log #9 에 적어둔 것: 격자에서 가장 강한 날 신호가 96/96 캐나다 보고였다.
M4 상위 10쌍에 클로바잠이 5개 들어왔으므로, 같은 인공물인지 **먼저** 확인해야 한다.
확인하지 않고 보고서에 상위 쌍을 싣는 것은 아는 결함을 덮는 것이다.

parquet 의 n_opioids/n_benzos 로는 층화할 수 없다(완전일치 분류여서 2/3을 잃는다,
출처 감사 치명-2). 그래서 openFDA 에 직접 묻는다, 쌍 x 반응 x 국가 분포를
count= 로 받는다. 국가는 항 수가 적어 상위 100항 절단에 걸리지 않는다.

판정 기준
  최다 국가 비중 >= 0.80 이면 single_country_dominated 로 표시한다.
  그 쌍의 ROR 은 "그 나라의 보고 관행"과 분리할 수 없으므로, 보고서에서는
  국가 보정 없이 순위를 주장하지 않는다.

출력 ../data/03_faers_country_confounding.csv
"""
import json
import os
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
BASE = "https://api.fda.gov/drug/event.json"
AO = "RESPIRATORY DEPRESSION"
UA = "datamining-coursework/1.0 (python-urllib)"
RETRIEVED = time.strftime("%Y-%m-%d")
CACHE = os.path.join(DATA, "_cache_country.json")
cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
DOMINANCE = 0.80
NREQ = [0]


def countries(o, b):
    key = "%s|%s" % (o, b)
    if key in cache:
        return cache[key]
    q = ('patient.drug.medicinalproduct:"%s" AND patient.drug.medicinalproduct:"%s" '
         'AND patient.reaction.reactionmeddrapt:"%s"' % (o, b, AO))
    url = "%s?search=%s&count=primarysourcecountry.exact" % (
        BASE, urllib.parse.quote(q, safe='":()[]+'))
    for i in range(3):
        NREQ[0] += 1
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                js = json.loads(r.read().decode("utf-8", "replace"))
            out = {d["term"]: d["count"] for d in js.get("results", [])}
            cache[key] = out
            json.dump(cache, open(CACHE, "w", encoding="utf-8"))
            time.sleep(0.3)
            return out
        except urllib.error.HTTPError as e:
            if e.code == 404:
                cache[key] = {}
                return {}
            if e.code in (429, 500, 502, 503) and i < 2:
                time.sleep(5 * (i + 1))
                continue
            raise
    return None


def main():
    sc = pd.read_csv(os.path.join(DATA, "methods_scores.csv"), encoding="utf-8-sig")
    ok = sc[sc.m4_scorable == True].copy()
    print("점수 가능한 쌍 %d건 전부 검사" % len(ok))

    rows = []
    for _, r in ok.sort_values("m4_ror_lo95", ascending=False).iterrows():
        d = countries(r.opioid.lower(), r.benzodiazepine.lower()) or {}
        tot = sum(d.values())
        top, topn = (max(d.items(), key=lambda kv: kv[1]) if d else ("", 0))
        frac = (topn / tot) if tot else None
        flag = bool(frac is not None and frac >= DOMINANCE)
        rows.append({
            "opioid": r.opioid, "benzodiazepine": r.benzodiazepine,
            "pair": r.pair, "m4_ror_lo95": r.m4_ror_lo95, "m4_n": r.m4_n,
            "n_reports_with_country": tot, "n_countries": len(d),
            "top_country": top, "top_country_n": topn,
            "top_country_fraction": (round(frac, 4) if frac is not None else None),
            "single_country_dominated": flag,
            "country_distribution": ";".join(
                "%s=%d" % kv for kv in sorted(d.items(), key=lambda kv: -kv[1])[:6]),
        })

    out = pd.DataFrame(rows)
    out["source_db"] = "openFDA /drug/event.json count=primarysourcecountry.exact"
    out["retrieved_date"] = RETRIEVED
    out["decision_rule"] = (
        "single_country_dominated = the most frequent reporter country holds at least "
        "%.0f%% of the pair's reports for this reaction. For such a pair the ROR cannot "
        "be separated from that country's reporting practice, so this project does not "
        "claim a rank for it without country adjustment." % (DOMINANCE * 100))
    out["key_limitation"] = (
        "primarysourcecountry is missing or 'COUNTRY NOT SPECIFIED' in part of FAERS, "
        "so fractions are over reports that record a country, not over all reports. "
        "A dominated pair is not necessarily a false signal; it is a signal that is "
        "confounded with reporting practice and cannot be ranked against the others.")
    out.to_csv(os.path.join(DATA, "03_faers_country_confounding.csv"),
               index=False, encoding="utf-8-sig")

    n = int(out.single_country_dominated.sum())
    print("\n단일국가 지배 쌍: %d / %d" % (n, len(out)))
    print("\n상위 12쌍의 국가 분포")
    print(out.head(12)[["pair", "m4_ror_lo95", "m4_n", "top_country",
                        "top_country_fraction", "single_country_dominated"]]
          .to_string(index=False))
    print("\n요청 %d회" % NREQ[0])


if __name__ == "__main__":
    main()
