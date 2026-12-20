# -*- coding: utf-8 -*-
"""
Layer 2 - openFDA /drug/label.json (Structured Product Labeling).

For every substance in ../data/01_incb_targets.csv:
  * count how many SPL records exist for that generic name
  * take the single most recent label (sorted by effective_time desc)
  * store the narrative sections AND the structured `*_table` sections separately

Record unit: one openFDA label record = one SPL document (one labeler's product),
NOT "the drug". Several manufacturers -> several records with different wording.
`spl_record_count` keeps that visible instead of hiding it.

Output: ../data/02_fda_label_sections.csv   one row per (drug, section)
        ../data/02_fda_label_tables.csv     one row per (drug, table-section)
        ../data/02_fda_label_manifest.csv   per-drug record counts and chosen set_id
"""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
UA = "datamining-coursework/1.0 (python-urllib)"
BASE = "https://api.fda.gov/drug/label.json"
RETRIEVED = time.strftime("%Y-%m-%d")

NARRATIVE = [
    "boxed_warning", "indications_and_usage", "contraindications",
    "warnings_and_cautions", "warnings", "adverse_reactions",
    "drug_interactions", "clinical_pharmacology", "overdosage",
    "use_in_specific_populations", "drug_abuse_and_dependence",
    "pharmacogenomics", "nonclinical_toxicology",
]
TABLE_SECTIONS = [
    "drug_interactions_table", "clinical_pharmacology_table",
    "adverse_reactions_table", "use_in_specific_populations_table",
    "dosage_and_administration_table", "spl_medguide_table",
    "warnings_and_cautions_table", "overdosage_table",
]


# INN (INCB workbook) -> name used on US labels. Identity-layer mismatch, not a data gap.
ALIAS = {
    "PETHIDINE": "meperidine",     # INN pethidine = USAN meperidine
}
# Substances with no US SPL record at all (checked under every alias we know).
# Kept here so the report can state the gap instead of leaving blank rows unexplained.
NO_US_LABEL_NOTE = ("no US SPL record under this generic name; "
                    "substance is INCB-scheduled but not US-marketed under this name")


def get(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None            # openFDA uses 404 for "no match"
            if e.code == 429 and i < tries - 1:
                time.sleep(5 * (i + 1))
                continue
            raise
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))
    return None


def flat(v):
    if v is None:
        return ""
    if isinstance(v, list):
        return "\n\n".join(flat(x) for x in v)
    return str(v)


def main():
    tg = pd.read_csv(os.path.join(DATA, "01_incb_targets.csv"))
    drugs = (tg[["name_inn", "grid_role", "pubchem_cid", "ids_code"]]
             .drop_duplicates("name_inn").sort_values(["grid_role", "name_inn"]))

    sec_rows, tbl_rows, man_rows = [], [], []
    for _, d in drugs.iterrows():
        inn = str(d.name_inn).upper()
        name = ALIAS.get(inn, inn).lower()
        q = 'openfda.generic_name:"%s"' % name
        url = ("%s?search=%s&sort=effective_time:desc&limit=1"
               % (BASE, urllib.parse.quote(q, safe=':"')))
        js = get(url)
        time.sleep(0.3)

        if not js or not js.get("results"):
            man_rows.append({"drug": d.name_inn, "grid_role": d.grid_role,
                             "label_name_queried": name,
                             "spl_record_count": 0, "set_id": "", "effective_time": "",
                             "status": NO_US_LABEL_NOTE,
                             "sections_present": "", "tables_present": ""})
            print("  %-18s  0 records" % d.name_inn)
            continue

        total = js["meta"]["results"]["total"]
        rec = js["results"][0]
        keys = sorted(rec.keys())
        tables_present = [k for k in TABLE_SECTIONS if k in rec]

        man_rows.append({
            "drug": d.name_inn, "grid_role": d.grid_role,
            "label_name_queried": name,
            "spl_record_count": total,
            "set_id": rec.get("set_id", ""),
            "effective_time": rec.get("effective_time", ""),
            "status": "ok",
            "sections_present": ";".join(k for k in NARRATIVE if k in rec),
            "tables_present": ";".join(tables_present),
        })

        for s in NARRATIVE:
            if s in rec:
                txt = flat(rec[s])
                sec_rows.append({
                    "drug": d.name_inn, "label_name_queried": name,
                    "grid_role": d.grid_role, "pubchem_cid": d.pubchem_cid, "ids_code": d.ids_code,
                    "set_id": rec.get("set_id", ""),
                    "effective_time": rec.get("effective_time", ""),
                    "section": s, "n_chars": len(txt), "text": txt,
                })
        for s in tables_present:
            txt = flat(rec[s])
            tbl_rows.append({
                "drug": d.name_inn, "label_name_queried": name,
                "grid_role": d.grid_role, "set_id": rec.get("set_id", ""),
                "effective_time": rec.get("effective_time", ""),
                "table_section": s, "n_chars": len(txt),
                "html_or_text": txt,
            })
        print("  %-18s %5d records | sections %2d | tables %d %s"
              % (d.name_inn, total, sum(1 for s in NARRATIVE if s in rec),
                 len(tables_present), ",".join(t.replace("_table", "") for t in tables_present)))

    meta = {"source_db": "openFDA /drug/label.json",
            "source_url": BASE,
            "retrieved_date": RETRIEVED,
            "record_unit": "one SPL document (one labeler's product), not one drug"}

    for rows, fname in ((sec_rows, "02_fda_label_sections.csv"),
                        (tbl_rows, "02_fda_label_tables.csv"),
                        (man_rows, "02_fda_label_manifest.csv")):
        df = pd.DataFrame(rows)
        for k, v in meta.items():
            df[k] = v
        p = os.path.join(DATA, fname)
        df.to_csv(p, index=False, encoding="utf-8-sig")
        print("wrote %-34s %4d rows" % (fname, len(df)))


if __name__ == "__main__":
    main()
