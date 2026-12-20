# -*- coding: utf-8 -*-
"""
Layer 3, part 2 - reaction distributions and corrected ROR.

Why this is a separate script: the first pass asked openFDA for `count=...&limit=1000`,
which returns HTTP 403 API_KEY_MISSING without an API key, so every distribution came
back empty and every ROR was computed from zero cells. The pair/single TOTALS from that
run were fine and are reused from 03_faers_pair_counts.csv.

Two facts about the openFDA count endpoint that this script encodes:
  1. Without an API key, a count query may return at most 100 terms. A pair's
     distribution is therefore TRUNCATED to its 100 most-reported terms. When an
     adverse-outcome term does not appear, its count is NOT zero - it is censored
     below the 100th term's count. That is recorded per cell, never silently zeroed.
  2. Returned terms are UPPERCASE MedDRA PTs, so all matching is done upper-case.

The global margin for each adverse-outcome term is fetched explicitly (one query per
term) rather than read off the truncated global distribution, so the ROR denominator
is exact.

Outputs
  ../data/03_faers_reaction_counts.csv  (global|single|pair) x reaction PT x n reports
  ../data/03_faers_pair_counts.csv      rewritten with corrected AO counts and ROR
  ../data/03_faers_ao_global.csv        global report count per adverse-outcome term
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
DATA = os.path.join(os.path.dirname(HERE), "data")
BASE = "https://api.fda.gov/drug/event.json"
UA = "datamining-coursework/1.0 (python-urllib)"
RETRIEVED = time.strftime("%Y-%m-%d")
SLEEP = 0.30
TERM_CAP = 100          # openFDA count limit without an API key

AO_PRIMARY = "RESPIRATORY DEPRESSION"
AO_TERMS = [
    "RESPIRATORY DEPRESSION", "RESPIRATORY ARREST", "RESPIRATORY FAILURE",
    "HYPOVENTILATION", "APNOEA", "COMA", "SOMNOLENCE", "SEDATION",
    "LOSS OF CONSCIOUSNESS", "DEATH", "COMPLETED SUICIDE", "SEIZURE",
    "DRUG INTERACTION", "TOXICITY TO VARIOUS AGENTS", "OVERDOSE",
]
NREQ = [0]


def call(url, tries=5):
    NREQ[0] += 1
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8", "replace")), 200
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None, 404
            if e.code in (429, 500, 502, 503) and i < tries - 1:
                time.sleep(4 * (i + 1))
                continue
            body = ""
            try:
                body = e.read()[:200].decode("utf-8", "replace")
            except Exception:
                pass
            raise SystemExit("HTTP %s on %s\n%s" % (e.code, url, body))
        except Exception:
            if i == tries - 1:
                return None, -1
            time.sleep(2 * (i + 1))
    return None, -1


def q_drug(n):
    return "patient.drug.medicinalproduct:" + urllib.parse.quote('"%s"' % n, safe="")


def q_rx(t):
    return "patient.reaction.reactionmeddrapt:" + urllib.parse.quote('"%s"' % t, safe="")


def dist(search=None):
    """Top-100 reaction distribution. Returns (dict upper-term -> count, floor)."""
    url = BASE + "?count=patient.reaction.reactionmeddrapt.exact"
    if search:
        url += "&search=" + search
    js, st = call(url)
    time.sleep(SLEEP)
    if js is None:
        return ({}, 0) if st == 404 else (None, None)
    d = {r["term"].upper(): r["count"] for r in js.get("results", [])}
    floor = min(d.values()) if len(d) >= TERM_CAP else 0
    return d, floor


def total(search=None):
    url = BASE + "?limit=1" + ("&search=" + search if search else "")
    js, st = call(url)
    time.sleep(SLEEP)
    if js is None:
        return 0 if st == 404 else None
    return js["meta"]["results"]["total"]


def ror(a, b, c, d):
    if min(a, b, c, d) <= 0:
        a, b, c, d = a + .5, b + .5, c + .5, d + .5
    r = (a / b) / (c / d)
    se = math.sqrt(1 / a + 1 / b + 1 / c + 1 / d)
    return r, r * math.exp(-1.96 * se), r * math.exp(1.96 * se)


def key(t):
    return t.lower().replace(" ", "_")


def main():
    pair = pd.read_csv(os.path.join(DATA, "03_faers_pair_counts.csv"))
    glob = pd.read_csv(os.path.join(DATA, "03_faers_global.csv"))
    n_all = int(glob.total_reports_in_database.iloc[0])
    opioids = sorted(pair.opioid.unique())
    benzos = sorted(pair.benzodiazepine.unique())
    print("reusing totals: %d cells, FAERS N=%s" % (len(pair), f"{n_all:,}"))

    rx_rows = []

    # --- exact global margin per AO term ---------------------------------
    ao_global = {}
    for t in AO_TERMS:
        ao_global[t] = total(q_rx(t))
        print("  global %-28s %10s" % (t, f"{ao_global[t]:,}"))
    pd.DataFrame([{"reaction_pt": t, "n_reports_global": n,
                   "pct_of_database": round(100 * n / n_all, 4),
                   "source_db": "openFDA /drug/event.json (FAERS)",
                   "retrieved_date": RETRIEVED} for t, n in ao_global.items()]
                 ).to_csv(os.path.join(DATA, "03_faers_ao_global.csv"),
                          index=False, encoding="utf-8-sig")

    gd, gfloor = dist()
    for t, c in (gd or {}).items():
        rx_rows.append({"level": "global", "drug_a": "", "drug_b": "",
                        "reaction_pt": t, "n_reports": c, "truncated_floor": gfloor})

    # --- singles ----------------------------------------------------------
    for name in opioids + benzos:
        d, fl = dist(q_drug(name))
        for t, c in (d or {}).items():
            rx_rows.append({"level": "single", "drug_a": name, "drug_b": "",
                            "reaction_pt": t, "n_reports": c, "truncated_floor": fl})
        print("  single %-18s %3d terms, floor %6d, %s=%s"
              % (name, len(d or {}), fl, AO_PRIMARY,
                 (d or {}).get(AO_PRIMARY, "<=%d" % fl)))

    # --- pairs ------------------------------------------------------------
    out = []
    for i, (_, row) in enumerate(pair.iterrows()):
        o, bz = row.opioid, row.benzodiazepine
        n_pair = int(row.n_pair_reports)
        rec = {c: row[c] for c in ("opioid", "benzodiazepine", "n_pair_reports",
                                   "n_opioid_reports", "n_benzo_reports")}
        if n_pair == 0:
            rec["n_reaction_terms"] = 0
            rec["dist_truncated"] = False
            rec["truncated_floor"] = 0
            for t in AO_TERMS:
                rec["n_" + key(t)] = 0
                rec["censored_" + key(t)] = False
                for p in ("ror_", "ror_lo_", "ror_hi_"):
                    rec[p + key(t)] = None
            out.append(rec)
            continue

        d, fl = dist(q_drug(o) + "+AND+" + q_drug(bz))
        d = d or {}
        rec["n_reaction_terms"] = len(d)
        rec["dist_truncated"] = len(d) >= TERM_CAP
        rec["truncated_floor"] = fl
        for t, c in d.items():
            rx_rows.append({"level": "pair", "drug_a": o, "drug_b": bz,
                            "reaction_pt": t, "n_reports": c, "truncated_floor": fl})
        for t in AO_TERMS:
            k = key(t)
            present = t in d
            a = d.get(t, 0)
            rec["n_" + k] = a
            # censored = term absent from a truncated top-100 list, so a is unknown but <= floor
            rec["censored_" + k] = bool(not present and rec["dist_truncated"])
            if present:
                b = n_pair - a
                c_ = ao_global[t] - a
                dd = n_all - n_pair - c_
                r, lo, hi = ror(a, b, c_, dd)
                rec["ror_" + k] = round(r, 3)
                rec["ror_lo_" + k] = round(lo, 3)
                rec["ror_hi_" + k] = round(hi, 3)
            else:
                rec["ror_" + k] = None
                rec["ror_lo_" + k] = None
                rec["ror_hi_" + k] = None
        out.append(rec)
        if (i + 1) % 30 == 0:
            print("  pair %3d/%d (%d requests so far)" % (i + 1, len(pair), NREQ[0]))

    pdf = pd.DataFrame(out)
    pdf["source_db"] = "openFDA /drug/event.json (FAERS)"
    pdf["retrieved_date"] = RETRIEVED
    pdf["ao_primary"] = AO_PRIMARY
    pdf["faers_total_reports"] = n_all
    pdf["ror_definition"] = (
        "ROR of the term among this pair's co-reported FAERS reports vs all other reports; "
        "global margin fetched exactly per term; Haldane-Anscombe 0.5 when a cell is 0. "
        "Disproportionality in reporting only - not risk, not incidence, not causality.")
    pdf["truncation_note"] = (
        "Distributions are the top 100 terms (openFDA cap without an API key). "
        "censored_<term>=True means the count is unknown and at or below truncated_floor, "
        "NOT zero.")
    pdf.to_csv(os.path.join(DATA, "03_faers_pair_counts.csv"),
               index=False, encoding="utf-8-sig")

    rdf = pd.DataFrame(rx_rows)
    rdf["source_db"] = "openFDA /drug/event.json (FAERS)"
    rdf["retrieved_date"] = RETRIEVED
    rdf.to_csv(os.path.join(DATA, "03_faers_reaction_counts.csv"),
               index=False, encoding="utf-8-sig")

    k = key(AO_PRIMARY)
    print("\nrequests used: %d" % NREQ[0])
    print("wrote 03_faers_pair_counts.csv      %4d rows" % len(pdf))
    print("wrote 03_faers_reaction_counts.csv %5d rows" % len(rdf))
    print("cells with an observed %s count: %d / %d (censored %d)"
          % (AO_PRIMARY, int((~pdf["censored_" + k] & (pdf["n_" + k] > 0)).sum()),
             len(pdf), int(pdf["censored_" + k].sum())))
    show = pdf[pdf["n_" + k] > 0].nlargest(15, "ror_" + k)
    print("\ntop 15 cells by ROR(%s):" % AO_PRIMARY)
    print(show[["opioid", "benzodiazepine", "n_pair_reports", "n_" + k,
                "ror_" + k, "ror_lo_" + k, "ror_hi_" + k]].to_string(index=False))


if __name__ == "__main__":
    main()
