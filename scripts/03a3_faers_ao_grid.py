# -*- coding: utf-8 -*-
"""
Layer 3, part 3 - exact adverse-outcome counts per grid cell, and ROR.

Why not the count endpoint: without an API key openFDA returns at most 100 terms per
count query, and a single opioid's 100th term already sits near 400 reports, so
RESPIRATORY DEPRESSION (12,602 reports across the whole database) falls off the list.
Aggregation therefore cannot see the project's adverse outcome at all. Every cell count
here is an explicit `search=<drug A> AND <drug B> AND <reaction>` query, which uses the
SAME tokenised matching as the pair totals, so numerator and denominator are consistent.

Budget: openFDA allows 240 requests/minute and 1,000/day per IP without an API key.
This script is therefore RESUMABLE: every answer is cached in
../data/_cache_faers_ao.json, cells are visited largest-first, and a rate-limit
response stops the run cleanly instead of corrupting the output. Re-running continues
from the cache. Put a key in final/.env as OPENFDA_API_KEY=... to lift the limit.

Outputs
  ../data/03_faers_ao_grid.csv   one row per (opioid, benzodiazepine, reaction term)
  ../data/03_faers_ao_grid_coverage.csv   which cells are done, which are pending
"""
import json
import math
import os
import time
import urllib.error
import urllib.parse
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
BASE = "https://api.fda.gov/drug/event.json"
UA = "datamining-coursework/1.0 (python-urllib)"
CACHE = os.path.join(DATA, "_cache_faers_ao.json")
# 캐시가 있으면 이 단계는 요청을 한 번도 보내지 않는다. 그런데 실행 시각을
# 찍으면 몇 주 전에 받은 셀에 오늘 날짜가 붙는다. 캐시 파일이 마지막으로
# 쓰인 시각을 수집 시각으로 쓰고, 캐시가 없을 때만 오늘로 본다.
RETRIEVED = (time.strftime("%Y-%m-%d",
                           time.localtime(os.path.getmtime(CACHE)))
             if os.path.exists(CACHE) else time.strftime("%Y-%m-%d"))
SLEEP = 0.28

# The respiratory-depression cluster is the project's adverse outcome.
# SEIZURE and COMPLETED SUICIDE are kept as contrast terms: if every term shows the
# same disproportionality, the signal is about co-reporting, not about this AO.
AO_CLUSTER = ["RESPIRATORY DEPRESSION", "RESPIRATORY ARREST", "RESPIRATORY FAILURE",
              "HYPOVENTILATION", "APNOEA"]
AO_CONTRAST = ["COMA", "DEATH", "SEIZURE", "COMPLETED SUICIDE"]
AO_TERMS = AO_CLUSTER + AO_CONTRAST

MIN_PAIR = int(os.environ.get("MIN_PAIR", "1"))   # visit cells with at least this many reports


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
STOP = {"hit": False, "why": ""}
NREQ = [0]


def q_drug(n):
    return "patient.drug.medicinalproduct:" + urllib.parse.quote('"%s"' % n, safe="")


def q_rx(t):
    return "patient.reaction.reactionmeddrapt:" + urllib.parse.quote('"%s"' % t, safe="")


def total(search):
    """Report count for a search, or None if the run must stop."""
    if STOP["hit"]:
        return None
    url = "%s?limit=1&search=%s" % (BASE, search)
    if KEY:
        url += "&api_key=" + KEY
    for i in range(4):
        NREQ[0] += 1
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                js = json.loads(r.read().decode("utf-8", "replace"))
            time.sleep(SLEEP)
            return js["meta"]["results"]["total"]
        except urllib.error.HTTPError as e:
            if e.code == 404:
                time.sleep(SLEEP)
                return 0                      # openFDA: no matching report
            if e.code in (403, 429):
                STOP["hit"] = True
                STOP["why"] = "HTTP %d - request limit reached (240/min, 1000/day " \
                              "without an API key)" % e.code
                return None
            if e.code in (500, 502, 503) and i < 3:
                time.sleep(5 * (i + 1))
                continue
            STOP["hit"] = True
            STOP["why"] = "HTTP %d" % e.code
            return None
        except Exception as ex:
            if i == 3:
                STOP["hit"] = True
                STOP["why"] = repr(ex)[:120]
                return None
            time.sleep(3 * (i + 1))
    return None


def ror(a, b, c, d):
    corrected = min(a, b, c, d) <= 0
    if corrected:
        a, b, c, d = a + .5, b + .5, c + .5, d + .5
    r = (a / b) / (c / d)
    se = math.sqrt(1 / a + 1 / b + 1 / c + 1 / d)
    return r, r * math.exp(-1.96 * se), r * math.exp(1.96 * se), corrected


def main():
    pair = pd.read_csv(os.path.join(DATA, "03_faers_pair_totals.csv"))
    glob = pd.read_csv(os.path.join(DATA, "03_faers_global.csv"))
    aog = pd.read_csv(os.path.join(DATA, "03_faers_ao_global.csv"))
    n_all = int(glob.total_reports_in_database.iloc[0])
    gmarg = dict(zip(aog.reaction_pt, aog.n_reports_global))
    missing = [t for t in AO_TERMS if t not in gmarg]
    if missing:
        raise SystemExit("global margin missing for: %s" % missing)

    cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    print("api key: %s | cache entries: %d | MIN_PAIR=%d"
          % ("present" if KEY else "NONE (1000 req/day)", len(cache), MIN_PAIR))

    cells = (pair[pair.n_pair_reports >= MIN_PAIR]
             .sort_values("n_pair_reports", ascending=False))
    todo = [(o, b, t) for o, b in zip(cells.opioid, cells.benzodiazepine)
            for t in AO_TERMS if "%s|%s|%s" % (o, b, t) not in cache]
    print("cells %d x terms %d = %d queries, %d already cached, %d to fetch"
          % (len(cells), len(AO_TERMS), len(cells) * len(AO_TERMS),
             len(cells) * len(AO_TERMS) - len(todo), len(todo)))

    done_now = 0
    for o, b, t in todo:
        n = total(q_drug(o) + "+AND+" + q_drug(b) + "+AND+" + q_rx(t))
        if n is None:
            break
        cache["%s|%s|%s" % (o, b, t)] = n
        done_now += 1
        if done_now % 40 == 0:
            json.dump(cache, open(CACHE, "w", encoding="utf-8"))
            print("  fetched %d/%d (%d requests)" % (done_now, len(todo), NREQ[0]))
    json.dump(cache, open(CACHE, "w", encoding="utf-8"))
    if STOP["hit"]:
        print("STOPPED: %s" % STOP["why"])

    # --- assemble ---------------------------------------------------------
    npair = {(o, b): int(n) for o, b, n in
             zip(pair.opioid, pair.benzodiazepine, pair.n_pair_reports)}
    nop = dict(zip(pair.opioid, pair.n_opioid_reports))
    nbz = dict(zip(pair.benzodiazepine, pair.n_benzo_reports))

    rows = []
    for (o, b), n_pair in npair.items():
        for t in AO_TERMS:
            k = "%s|%s|%s" % (o, b, t)
            if k not in cache:
                continue
            a = int(cache[k])
            rec = {"opioid": o, "benzodiazepine": b, "reaction_pt": t,
                   "ao_group": "respiratory_cluster" if t in AO_CLUSTER else "contrast",
                   "n_pair_reports": n_pair,
                   "n_opioid_reports": int(nop[o]), "n_benzo_reports": int(nbz[b]),
                   "n_pair_with_reaction": a,
                   "pct_of_pair_reports": round(100 * a / n_pair, 3) if n_pair else None,
                   "n_reaction_global": int(gmarg[t]),
                   "faers_total_reports": n_all}
            if n_pair > 0:
                r, lo, hi, corr = ror(a, n_pair - a, gmarg[t] - a,
                                      n_all - n_pair - (gmarg[t] - a))
                rec.update({"ror": round(r, 3), "ror_lo95": round(lo, 3),
                            "ror_hi95": round(hi, 3),
                            "zero_cell_corrected": corr,
                            "signal": bool(lo > 1 and a >= 3)})
            else:
                rec.update({"ror": None, "ror_lo95": None, "ror_hi95": None,
                            "zero_cell_corrected": None, "signal": False})
            rows.append(rec)

    df = pd.DataFrame(rows)
    df["source_db"] = "openFDA /drug/event.json (FAERS)"
    df["retrieved_date"] = RETRIEVED
    df["ror_definition"] = (
        "ROR = odds of this MedDRA PT among reports naming both drugs, over the odds "
        "among all other FAERS reports. Signal = lower 95% bound > 1 and at least 3 "
        "reports. Disproportionality in REPORTING only: FAERS has no exposure "
        "denominator, so this is neither incidence nor risk nor evidence of causality.")
    p = os.path.join(DATA, "03_faers_ao_grid.csv")
    df.to_csv(p, index=False, encoding="utf-8-sig")

    cov = (df.groupby(["opioid", "benzodiazepine"]).size()
           .rename("terms_done").reset_index())
    cov = pair[["opioid", "benzodiazepine", "n_pair_reports"]].merge(
        cov, on=["opioid", "benzodiazepine"], how="left").fillna({"terms_done": 0})
    cov["terms_expected"] = len(AO_TERMS)
    cov["complete"] = cov.terms_done >= len(AO_TERMS)
    cov["stopped_reason"] = STOP["why"]
    cov.to_csv(os.path.join(DATA, "03_faers_ao_grid_coverage.csv"),
               index=False, encoding="utf-8-sig")

    print("\nrequests this run: %d | rows: %d | cells complete: %d/%d"
          % (NREQ[0], len(df), int(cov.complete.sum()), len(cov)))
    rd = df[df.reaction_pt == "RESPIRATORY DEPRESSION"]
    if not rd.empty:
        print("\nRESPIRATORY DEPRESSION - top 15 cells by ROR (n>=3):")
        print(rd[rd.n_pair_with_reaction >= 3].nlargest(15, "ror")[
            ["opioid", "benzodiazepine", "n_pair_reports", "n_pair_with_reaction",
             "pct_of_pair_reports", "ror", "ror_lo95", "ror_hi95"]].to_string(index=False))
    print("\nwrote %s" % p)


if __name__ == "__main__":
    main()
