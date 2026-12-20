# -*- coding: utf-8 -*-
"""
Layer 3, FAERS report counts from openFDA /drug/event.json.

Builds the opioid x benzodiazepine grid and, for every cell, the full MedDRA PT
reaction distribution (one `count=` request returns up to 1000 terms at once).

Record unit: one FAERS record = one SPONTANEOUS ADVERSE EVENT REPORT, not one patient
and not one case of harm. There is NO denominator of exposed patients anywhere in
FAERS, so nothing here supports an incidence or a risk prediction. Counts support
only disproportionality statements ("reported more often together than expected
under independence"), which is what the ROR columns are for.

Outputs
  ../data/03_faers_pair_counts.csv      opioid x benzo: n_pair, n_a, n_b, ROR per AO term
  ../data/03_faers_single_counts.csv    each drug alone, for the 2x2 margins
  ../data/03_faers_reaction_counts.csv  (drug or pair) x reaction PT x n reports
  ../data/03_faers_global.csv           database total + global reaction distribution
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

# Adverse outcomes of interest. AO_PRIMARY is the project's fixed AO.
AO_PRIMARY = "Respiratory depression"
AO_TERMS = [
    "Respiratory depression", "Respiratory arrest", "Respiratory failure",
    "Hypoventilation", "Apnoea", "Coma", "Somnolence", "Sedation",
    "Loss of consciousness", "Death", "Completed suicide", "Seizure",
    "Drug interaction", "Toxicity to various agents", "Overdose",
]


def q_drug(name):
    return 'patient.drug.medicinalproduct:' + urllib.parse.quote('"%s"' % name, safe="")


def q_rx(term):
    return 'patient.reaction.reactionmeddrapt:' + urllib.parse.quote('"%s"' % term, safe="")


def call(url, tries=5):
    """Returns (json, http_status). openFDA answers 404 when the search matches nothing."""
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
            return None, e.code
        except Exception:
            if i == tries - 1:
                return None, -1
            time.sleep(2 * (i + 1))
    return None, -1


def total(search=None):
    url = BASE + "?limit=1" + ("&search=" + search if search else "")
    js, st = call(url)
    time.sleep(SLEEP)
    if js is None:
        return 0 if st == 404 else None
    return js["meta"]["results"]["total"]


def reaction_dist(search=None):
    url = (BASE + "?count=patient.reaction.reactionmeddrapt.exact&limit=1000"
           + ("&search=" + search if search else ""))
    js, st = call(url)
    time.sleep(SLEEP)
    if js is None:
        return {} if st == 404 else None
    return {r["term"]: r["count"] for r in js.get("results", [])}


def ror(a, b, c, d):
    """Reporting odds ratio with 95% CI; Haldane-Anscombe 0.5 correction when a cell is 0."""
    if min(a, b, c, d) == 0:
        a, b, c, d = a + .5, b + .5, c + .5, d + .5
    r = (a / b) / (c / d)
    se = math.sqrt(1 / a + 1 / b + 1 / c + 1 / d)
    return r, r * math.exp(-1.96 * se), r * math.exp(1.96 * se)


def main():
    tg = pd.read_csv(os.path.join(DATA, "01_incb_targets.csv"))
    tg = tg.drop_duplicates("name_inn")
    opioids = sorted(tg.loc[tg.grid_role == "opioid", "name_inn"].str.lower())
    benzos = sorted(tg.loc[tg.grid_role == "benzodiazepine_or_zdrug", "name_inn"].str.lower())
    print("grid: %d opioids x %d benzodiazepines = %d cells"
          % (len(opioids), len(benzos), len(opioids) * len(benzos)))

    rx_rows = []

    # --- global margins ---------------------------------------------------
    n_all = total()
    g_dist = reaction_dist() or {}
    print("FAERS total reports: %s  | global reaction terms returned: %d"
          % (f"{n_all:,}", len(g_dist)))
    pd.DataFrame([{"source_db": "openFDA /drug/event.json (FAERS)",
                   "retrieved_date": RETRIEVED,
                   "total_reports_in_database": n_all,
                   "note": ("No exposure denominator exists in FAERS. "
                            "Counts support disproportionality only, never incidence.")}]
                 ).to_csv(os.path.join(DATA, "03_faers_global.csv"),
                          index=False, encoding="utf-8-sig")
    for t, c in g_dist.items():
        rx_rows.append({"level": "global", "drug_a": "", "drug_b": "",
                        "reaction_pt": t, "n_reports": c})

    # --- single drugs -----------------------------------------------------
    singles = {}
    srows = []
    for name in opioids + benzos:
        n = total(q_drug(name))
        dist = reaction_dist(q_drug(name)) or {}
        singles[name] = n
        role = "opioid" if name in opioids else "benzodiazepine_or_zdrug"
        srows.append({"drug": name, "grid_role": role, "n_reports": n,
                      "n_reaction_terms": len(dist),
                      "n_%s" % AO_PRIMARY.lower().replace(" ", "_"):
                          dist.get(AO_PRIMARY, 0)})
        for t, c in dist.items():
            rx_rows.append({"level": "single", "drug_a": name, "drug_b": "",
                            "reaction_pt": t, "n_reports": c})
        print("  single %-18s %8s reports, %4d terms, %s=%d"
              % (name, f"{n:,}", len(dist), AO_PRIMARY, dist.get(AO_PRIMARY, 0)))
    sdf = pd.DataFrame(srows)
    sdf["source_db"] = "openFDA /drug/event.json (FAERS)"
    sdf["retrieved_date"] = RETRIEVED
    sdf.to_csv(os.path.join(DATA, "03_faers_single_counts.csv"),
               index=False, encoding="utf-8-sig")

    # --- pairs ------------------------------------------------------------
    prows = []
    for i, o in enumerate(opioids):
        for bz in benzos:
            s = q_drug(o) + "+AND+" + q_drug(bz)
            n_pair = total(s)
            dist = reaction_dist(s) or {}
            rec = {"opioid": o, "benzodiazepine": bz,
                   "n_pair_reports": n_pair,
                   "n_opioid_reports": singles[o],
                   "n_benzo_reports": singles[bz],
                   "n_reaction_terms": len(dist)}
            for t, c in dist.items():
                rx_rows.append({"level": "pair", "drug_a": o, "drug_b": bz,
                                "reaction_pt": t, "n_reports": c})
            # ROR of each AO term WITHIN the co-reported stratum
            for ao in AO_TERMS:
                a = dist.get(ao, 0)
                b = n_pair - a
                c_ = g_dist.get(ao, 0) - a
                d = n_all - n_pair - c_
                key = ao.lower().replace(" ", "_")
                rec["n_" + key] = a
                if n_pair > 0 and c_ >= 0 and d > 0:
                    r, lo, hi = ror(a, b, c_, d)
                    rec["ror_" + key] = round(r, 3)
                    rec["ror_lo_" + key] = round(lo, 3)
                    rec["ror_hi_" + key] = round(hi, 3)
                else:
                    rec["ror_" + key] = None
                    rec["ror_lo_" + key] = None
                    rec["ror_hi_" + key] = None
            prows.append(rec)
        print("  pairs done for opioid %d/%d: %s" % (i + 1, len(opioids), o))

    pdf = pd.DataFrame(prows)
    pdf["source_db"] = "openFDA /drug/event.json (FAERS)"
    pdf["retrieved_date"] = RETRIEVED
    pdf["ao_primary"] = AO_PRIMARY
    pdf["ror_definition"] = ("ROR of the reaction term among co-reported pair reports vs "
                            "all other reports in FAERS; Haldane-Anscombe 0.5 when a cell is 0. "
                            "Disproportionality only, not risk or incidence.")
    pdf.to_csv(os.path.join(DATA, "03_faers_pair_counts.csv"),
               index=False, encoding="utf-8-sig")

    rdf = pd.DataFrame(rx_rows)
    rdf["source_db"] = "openFDA /drug/event.json (FAERS)"
    rdf["retrieved_date"] = RETRIEVED
    rdf.to_csv(os.path.join(DATA, "03_faers_reaction_counts.csv"),
               index=False, encoding="utf-8-sig")

    print("\nwrote 03_faers_pair_counts.csv      %4d rows" % len(pdf))
    print("wrote 03_faers_single_counts.csv    %4d rows" % len(sdf))
    print("wrote 03_faers_reaction_counts.csv %5d rows" % len(rdf))
    k = "n_" + AO_PRIMARY.lower().replace(" ", "_")
    print("\ntop 12 cells by %s reports:" % AO_PRIMARY)
    print(pdf.nlargest(12, k)[["opioid", "benzodiazepine", "n_pair_reports", k,
                               "ror_" + k.replace("n_", ""), ]].to_string(index=False))


if __name__ == "__main__":
    main()
