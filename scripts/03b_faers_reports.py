# -*- coding: utf-8 -*-
"""
Layer 3 - individual FAERS report records for the co-reported stratum, COMPLETE CENSUS.

Stratum: every report naming at least one grid opioid AND at least one grid
benzodiazepine / z-drug. That is 151,196 reports, well past openFDA's skip=25000
paging cap, so the stratum is PARTITIONED BY receivedate YEAR. Every yearly partition
is under the cap (largest is 2020 at 12,465), so the union is a census, not a sample.
Partitioning this way avoids silently analysing whatever 25,000 reports the default
sort happens to return first.

Reports whose receivedate falls outside the partition range are counted and reported
as `n_outside_year_partitions` rather than dropped quietly (151,196 total vs 151,177
summed over years when this was sized).

Resumable: each year is written to ../data/_parts/faers_<year>.parquet and skipped on
re-run. Delete a part file to refetch that year.

Limits recorded in the metadata output, not worked around:
  * patientweight is missing in most reports, so allometric body-weight scaling cannot
    be applied; weight is a covariate where present and allometry only justifies
    weight/age stratification.
  * `serious` is the reporter's judgement; seriousness is not severity.
  * An indication is the recorded reason for use, not a confirmed diagnosis.
  * primarysourcecountry matters: the clobazam cells in 03_faers_ao_grid.csv are 100%
    Canadian reports, so country must be a covariate or a stratifier.

Outputs
  ../data/03_faers_reports.parquet    one row per report (deduplicated on safetyreportid)
  ../data/03_faers_reports_meta.csv   run metadata, totals, missingness
"""
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
PARTS = os.path.join(DATA, "_parts")
os.makedirs(PARTS, exist_ok=True)
BASE = "https://api.fda.gov/drug/event.json"
UA = "datamining-coursework/1.0 (python-urllib)"
RETRIEVED = time.strftime("%Y-%m-%d")

PAGE = 100
SKIP_MAX = 25000
SLEEP = 0.28
YEARS = range(2004, 2027)

AO_TERMS = [
    "RESPIRATORY DEPRESSION", "RESPIRATORY ARREST", "RESPIRATORY FAILURE",
    "HYPOVENTILATION", "APNOEA", "COMA", "SOMNOLENCE", "SEDATION",
    "LOSS OF CONSCIOUSNESS", "DEATH", "COMPLETED SUICIDE", "SEIZURE",
]
SERIOUS_FLAGS = [
    "seriousnessdeath", "seriousnesslifethreatening", "seriousnesshospitalization",
    "seriousnessdisabling", "seriousnesscongenitalanomali", "seriousnessother",
]
# ICH E2B age units
AGE_UNIT_TO_YEARS = {"800": 10.0, "801": 1.0, "802": 1 / 12, "803": 1 / 52.18,
                     "804": 1 / 365.25, "805": 1 / 8766.0}
NREQ = [0]


ENV_PATHS = (os.path.join(os.path.dirname(HERE), ".env"),
             os.path.join(os.path.dirname(os.path.dirname(HERE)), "_not_for_upload", ".env"))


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


def call(url, tries=4):
    if KEY:
        url += "&api_key=" + KEY
    for i in range(tries):
        NREQ[0] += 1
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                js = json.loads(r.read().decode("utf-8", "replace"))
            time.sleep(SLEEP)
            return js, 200
        except urllib.error.HTTPError as e:
            if e.code == 404:
                time.sleep(SLEEP)
                return None, 404
            if e.code in (429, 500, 502, 503) and i < tries - 1:
                time.sleep(5 * (i + 1))
                continue
            return None, e.code
        except Exception:
            if i == tries - 1:
                return None, -1
            time.sleep(3 * (i + 1))
    return None, -1


def or_group(names):
    f = "patient.drug.medicinalproduct:"
    return "(" + "+OR+".join(f + urllib.parse.quote('"%s"' % n, safe="")
                             for n in names) + ")"


def age_years(p):
    v, u = p.get("patientonsetage"), p.get("patientonsetageunit")
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    f = AGE_UNIT_TO_YEARS.get(str(u))
    if f is None:
        return None
    y = v * f
    return y if 0 <= y <= 120 else None


def flatten(r, oset, bset):
    p = r.get("patient", {}) or {}
    drugs = p.get("drug", []) or []
    rxs = p.get("reaction", []) or []
    prods = [str(d.get("medicinalproduct", "")).lower() for d in drugs]
    terms = {str(x.get("reactionmeddrapt", "")).upper() for x in rxs}
    # openFDA 의 질의는 토큰 매칭이다. 분류도 같은 규칙으로 해야 질의와 일치한다.
    # 첫 판은 `x in oset` 완전일치였고, 그 결과 "CODEINE PHOSPHATE" 나
    # "ACETAMINOPHEN AND CODEINE" 같은 복합제,염 표기가 질의에는 걸리면서
    # n_opioids=0 으로 분류됐다. 151,153행 중 둘 다 >=1 인 행이 49,260 (32.6%)뿐이
    # 되는 원인이었다. 토큰 단위로 맞춘다.
    def _hits(names):
        hit = set()
        for prod in prods:
            toks = set(re.findall(r"[a-z]+", prod))
            for nm in names:
                if nm in toks or nm in prod:
                    hit.add(nm)
        return sorted(hit)
    ops = _hits(oset)
    bzs = _hits(bset)
    rec = {
        "safetyreportid": r.get("safetyreportid"),
        "products_raw": "|".join(sorted({p for p in prods if p})[:40]),
        "receivedate": r.get("receivedate"),
        "reporttype": r.get("reporttype"),
        "serious": r.get("serious"),
        "companynumb": r.get("companynumb"),
        "primarysourcecountry": r.get("primarysourcecountry"),
        "occurcountry": r.get("occurcountry"),
        "qualification": (r.get("primarysource") or {}).get("qualification"),
        "patientsex": p.get("patientsex"),
        "age_years": age_years(p),
        "patientweight": p.get("patientweight"),
        "n_drugs": len(drugs),
        "n_reactions": len(rxs),
        "n_opioids": len(ops),
        "n_benzos": len(bzs),
        "opioids_present": ";".join(ops),
        "benzos_present": ";".join(bzs),
        "routes": ";".join(sorted({str(d.get("drugadministrationroute"))
                                   for d in drugs if d.get("drugadministrationroute")})),
        "indications": ";".join(sorted({str(d.get("drugindication"))
                                        for d in drugs if d.get("drugindication")})),
        "reactions_all": ";".join(sorted(terms)),
    }
    for f in SERIOUS_FLAGS:
        rec[f] = r.get(f)
    for ao in AO_TERMS:
        rec["ao_" + ao.lower().replace(" ", "_")] = ao in terms
    return rec


def main():
    tg = pd.read_csv(os.path.join(DATA, "01_incb_targets.csv")).drop_duplicates("name_inn")
    opioids = sorted(tg.loc[tg.grid_role == "opioid", "name_inn"].str.lower())
    benzos = sorted(tg.loc[tg.grid_role == "benzodiazepine_or_zdrug",
                           "name_inn"].str.lower())
    oset, bset = set(opioids), set(benzos)
    search = or_group(opioids) + "+AND+" + or_group(benzos)

    js, st = call(BASE + "?limit=1&search=" + search)
    if js is None:
        raise SystemExit("stratum query failed, HTTP %s" % st)
    n_total = js["meta"]["results"]["total"]
    print("stratum: %s reports | api key: %s"
          % (f"{n_total:,}", "present" if KEY else "NONE"))

    year_counts, incomplete = {}, []
    for y in YEARS:
        part = os.path.join(PARTS, "faers_%d.parquet" % y)
        ys = "%s+AND+receivedate:[%d0101+TO+%d1231]" % (search, y, y)
        js, st = call(BASE + "?limit=1&search=" + ys)
        n_y = 0 if js is None else js["meta"]["results"]["total"]
        year_counts[y] = n_y
        if os.path.exists(part):
            have = len(pd.read_parquet(part))
            print("  %d  %6d reports  (cached %d)" % (y, n_y, have))
            if have < n_y:
                incomplete.append(y)
            continue
        if n_y == 0:
            pd.DataFrame().to_parquet(part)
            print("  %d  %6d reports" % (y, n_y))
            continue
        if n_y > SKIP_MAX:
            print("  %d  %6d reports  !! EXCEEDS skip cap, partition further" % (y, n_y))
            incomplete.append(y)

        rows, skip = [], 0
        while skip < min(n_y, SKIP_MAX):
            js, st = call("%s?limit=%d&skip=%d&search=%s" % (BASE, PAGE, skip, ys))
            if js is None:
                print("    stopped at skip=%d (HTTP %s)" % (skip, st))
                incomplete.append(y)
                break
            res = js.get("results", [])
            if not res:
                break
            rows.extend(flatten(r, oset, bset) for r in res)
            # limit 보다 적게 왔으면 그게 마지막 쪽이다. skip 을 그냥 올리면
            # 빈 응답을 받으러 한 번 더 간다. 무키 한도가 1,000회/일인데
            # 파티션마다 한 번씩 버리면 23회를 버린다.
            if len(res) < PAGE:
                break
            skip += PAGE
        pd.DataFrame(rows).to_parquet(part, index=False)
        print("  %d  %6d reports  -> %d rows (%d requests so far)"
              % (y, n_y, len(rows), NREQ[0]))

    # retrieved_date 는 "이 스크립트를 돌린 날"이 아니라 "이 줄의 바이트가
    # openFDA 에서 실제로 온 날"이어야 한다. 캐시가 있으면 이 단계는 요청을
    # 한 번도 보내지 않으므로, 실행 시각을 찍으면 1년 전에 받은 줄에 오늘
    # 날짜가 붙는다. 파티션 파일이 쓰인 시각을 그 파티션의 수집 시각으로 쓴다.
    frames = []
    for y in YEARS:
        part = os.path.join(PARTS, "faers_%d.parquet" % y)
        if os.path.exists(part):
            d = pd.read_parquet(part)
            if len(d):
                d["partition_year"] = y
                d["retrieved_date"] = time.strftime(
                    "%Y-%m-%d", time.localtime(os.path.getmtime(part)))
                frames.append(d)
    df = pd.concat(frames, ignore_index=True)
    before = len(df)
    df = df.drop_duplicates("safetyreportid")
    df["is_serious"] = df.serious.astype("string").eq("1")
    df["source_db"] = "openFDA /drug/event.json (FAERS)"

    p = os.path.join(DATA, "03_faers_reports.parquet")
    df.to_parquet(p, index=False)

    miss = {c: float(df[c].isna().mean()) for c in
            ("patientsex", "age_years", "patientweight", "primarysourcecountry",
             "qualification", "indications")}
    summed = sum(year_counts.values())
    pd.DataFrame([{
        "source_db": "openFDA /drug/event.json (FAERS)",
        "retrieved_date": RETRIEVED,
        "search_query": urllib.parse.unquote(search),
        "stratum_total_reports": n_total,
        "sum_of_year_partitions": summed,
        "n_outside_year_partitions": n_total - summed,
        "rows_fetched": before,
        "rows_after_dedup": len(df),
        "duplicate_report_ids_removed": before - len(df),
        "years_incomplete": ";".join(str(y) for y in sorted(set(incomplete))),
        "census_complete": not incomplete,
        "requests_used": NREQ[0],
        "pct_missing_sex": round(100 * miss["patientsex"], 2),
        "pct_missing_age": round(100 * miss["age_years"], 2),
        "pct_missing_weight": round(100 * miss["patientweight"], 2),
        "pct_missing_country": round(100 * miss["primarysourcecountry"], 2),
        "pct_missing_reporter_qualification": round(100 * miss["qualification"], 2),
        "pct_missing_indication": round(100 * miss["indications"], 2),
        "caveat": ("No exposure denominator; `serious` is the reporter's judgement, not "
                   "severity; an indication is a recorded reason for use, not a diagnosis; "
                   "reporter country is a confounder, see the Canadian clobazam cluster."),
    }]).to_csv(os.path.join(DATA, "03_faers_reports_meta.csv"),
               index=False, encoding="utf-8-sig")

    print("\nrows %d -> %d after dedup | requests %d | census complete: %s"
          % (before, len(df), NREQ[0], not incomplete))
    print("missing: sex %.1f%% | age %.1f%% | weight %.1f%% | country %.1f%%"
          % (100 * miss["patientsex"], 100 * miss["age_years"],
             100 * miss["patientweight"], 100 * miss["primarysourcecountry"]))
    print("serious: %d (%.1f%%)" % (df.is_serious.sum(), 100 * df.is_serious.mean()))
    print("\nAO frequency in the stratum:")
    for ao in AO_TERMS:
        c = "ao_" + ao.lower().replace(" ", "_")
        print("  %-24s %6d (%.2f%%)" % (ao, df[c].sum(), 100 * df[c].mean()))
    print("\ntop reporter countries:")
    print(df.primarysourcecountry.value_counts().head(8).to_string())
    print("\nwrote %s" % p)


if __name__ == "__main__":
    main()
