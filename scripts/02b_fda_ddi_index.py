# -*- coding: utf-8 -*-
"""
Layer 2, FDA "Drug Development and Drug Interactions: Table of Substrates,
Inhibitors and Inducers" -> tidy CSV.

Source : https://www.fda.gov/drugs/drug-interactions-labeling/
         drug-development-and-drug-interactions-table-substrates-inhibitors-and-inducers
         page states "Content current as of: 06/05/2023"; retrieved 2026-12-01.
         No downloadable CSV/XLSX/PDF exists, so the 8 HTML tables were transcribed.

One output row = one (table, enzyme_or_transporter, role, agent) triple, i.e. the
multi-agent cells are exploded so the file can be joined on a drug name.
Footnote markers (a)-(j) are kept in `footnotes` and stripped from `agent`.

KNOWN DEFECT, recorded rather than silently fixed:
  the MATE1/MATE-2K row of Table 3-1 is malformed in the page markup; its cells were
  reconstructed from surrounding text. Those rows carry needs_visual_check = True.

Output: ../data/02_fda_ddi_index.csv
"""
import os
import re

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "data")
os.makedirs(OUT, exist_ok=True)

SOURCE_URL = ("https://www.fda.gov/drugs/drug-interactions-labeling/"
              "drug-development-and-drug-interactions-table-substrates-inhibitors-and-inducers")
SOURCE_VERSION = "FDA page content current as of 2023-06-05"
RETRIEVED = "2026-12-01"

TABLES = {
    "1-1": ("Examples of in vitro marker reactions for CYP-mediated metabolism",
            "in_vitro", "marker_reaction"),
    "1-2": ("Examples of in vitro selective inhibitors for CYP-mediated metabolism",
            "in_vitro", "inhibitor"),
    "1-3": ("Examples of in vitro inducers for CYP-mediated metabolism",
            "in_vitro", "inducer"),
    "2-1": ("Examples of clinical index substrates for CYP-mediated metabolism",
            "clinical", "substrate"),
    "2-2": ("Examples of clinical index inhibitors for CYP enzymes",
            "clinical", "inhibitor"),
    "2-3": ("Examples of clinical index inducers for CYP-mediated metabolism",
            "clinical", "inducer"),
    "3-1": ("Examples of in vitro substrates for transporters",
            "in_vitro", "substrate"),
    "3-2": ("Examples of in vitro inhibitors for transporters",
            "in_vitro", "inhibitor"),
}

# table | target (enzyme/transporter) | gene | strength | agents (comma separated)
RAW = """
1-1|CYP1A2||-|7-ethoxyresorufin-O-deethylation, phenacetin O-deethylation
1-1|CYP2B6||-|bupropion hydroxylation, efavirenz hydroxylation
1-1|CYP2C8||-|amodiaquine N-deethylation, paclitaxel 6a-hydroxylation
1-1|CYP2C9||-|diclofenac 4'-hydroxylation, S-warfarin 7-hydroxylation
1-1|CYP2C19||-|S-mephenytoin 4'-hydroxylation
1-1|CYP2D6||-|bufuralol 1'-hydroxylation, dextromethorphan O-demethylation
1-1|CYP3A4/5||-|midazolam 1'-hydroxylation, testosterone 6b-hydroxylation
1-2|CYP1A2||-|alpha-naphthoflavone, furafylline(a)
1-2|CYP2B6||-|clopidogrel(a), sertraline, thiotepa(a), ticlopidine(a)
1-2|CYP2C8||-|gemfibrozil glucuronide(a), montelukast, phenelzine(a)
1-2|CYP2C9||-|sulfaphenazole, tienilic acid(a)
1-2|CYP2C19||-|N-3-benzyl-nirvanol, loratadine, nootkatone, ticlopidine(a)
1-2|CYP2D6||-|paroxetine(a), quinidine
1-2|CYP3A4/5||-|azamulin(a), itraconazole, ketoconazole, troleandomycin(a), verapamil(a)
1-3|CYP1A2||-|omeprazole
1-3|CYP2B6||-|phenobarbital
1-3|CYP2C8||-|rifampicin
1-3|CYP2C9||-|rifampicin
1-3|CYP2C19||-|rifampicin
1-3|CYP3A4/5||-|rifampicin
2-1|CYP1A2||sensitive|caffeine, tizanidine
2-1|CYP2B6||sensitive|
2-1|CYP2C8||sensitive|repaglinide(b)
2-1|CYP2C9||moderately_sensitive|tolbutamide(c), S-warfarin(c)
2-1|CYP2C19||sensitive|lansoprazole(c,d), omeprazole
2-1|CYP2D6||sensitive|desipramine, dextromethorphan, nebivolol
2-1|CYP3A||sensitive|midazolam, triazolam
2-2|CYP1A2||strong|fluvoxamine(a)
2-2|CYP1A2||moderate|
2-2|CYP2B6||strong|
2-2|CYP2B6||moderate|
2-2|CYP2C8||strong|gemfibrozil(c)
2-2|CYP2C8||moderate|clopidogrel(d)
2-2|CYP2C9||strong|
2-2|CYP2C9||moderate|fluconazole(e)
2-2|CYP2C19||strong|fluvoxamine(a)
2-2|CYP2C19||moderate|
2-2|CYP2D6||strong|fluoxetine(f), paroxetine
2-2|CYP2D6||moderate|mirabegron
2-2|CYP3A||strong|clarithromycin(g), itraconazole(g)
2-2|CYP3A||moderate|erythromycin(g), fluconazole(e), verapamil(g)
2-3|CYP1A2||strong|
2-3|CYP1A2||moderate|
2-3|CYP2B6||strong|
2-3|CYP2B6||moderate|rifampin(a)
2-3|CYP2C8||strong|
2-3|CYP2C8||moderate|rifampin(a)
2-3|CYP2C9||strong|
2-3|CYP2C9||moderate|rifampin(a)
2-3|CYP2C19||strong|rifampin(a)
2-3|CYP2C19||moderate|
2-3|CYP3A||strong|carbamazepine(b), phenytoin(c), rifampin(a)
2-3|CYP3A||moderate|
3-1|P-gp|ABCB1|-|digoxin, fexofenadine(a,b,c,d), loperamide, N-methylquinidine (NMQ)(h), quinidine, talinolol, vinblastine(c)
3-1|BCRP|ABCG2|-|2-amino-1-methyl-6-phenylimidazo[4;5-b]pyridine (PhIP), estradiol-17-beta-glucuronide(a,c,e,h), estrone-3-sulfate(a,b,d,f), methotrexate(a,b,c,j), rosuvastatin(a,b,f), prazosin(e), sulfasalazine
3-1|OATP1B1, OATP1B3|SLCO1B1, SLCO1B3|-|cholecystokinin octapeptide (CCK-8)(g), estradiol-17b-glucuronide(a,c,e,i), pitavastatin(e,f,i), pravastatin(b,c,f,i), rosuvastatin(b,f,i), telmisartan(g)
3-1|OAT1|SLC22A6|-|adefovir, p-aminohippurate (PAH), cidofovir, tenofovir
3-1|OAT3|SLC22A8|-|benzylpenicillin, estrone-3-sulfate(a,d,f,i), methotrexate(a,c,i,j), pravastatin(a,c,f,i)
3-1|MATE1, MATE-2K|SLC47A1, SLC47A2|-|creatinine(j), metformin(j), 1-methyl-4-phenylpyridinium (MPP+)(j), tetraethylammonium (TEA)(j)
3-1|OCT2|SLC22A2|-|creatinine(j), metformin(j), tetraethylammonium (TEA)(j)
3-2|P-gp|ABCB1|-|cyclosporine(a,b,c,d), elacridar (GF120918)(a), ketoconazole(a,c,e,f,g), quinidine(c,f,g), valspodar (PSC833), verapamil(c,f,g), zosuquidar (LY335979)
3-2|BCRP|ABCG2|-|elacridar (GF120918)(h), fumitremorgin C (FTC), ko143, novobiocin(c,e)
3-2|OATP1B1, OATP1B3|SLCO1B1, SLCO1B3|-|bromosulfophthalein (BSP)(b,d), cyclosporine(a,b,d,h,i), estrone-3-sulfate(a,b,e), rifampicin(a,d,e,h), rifamycin SV
3-2|OAT1, OAT3|SLC22A6, SLC22A8|-|benzylpenicillin(j), probenecid(c,d)
3-2|MATE1, MATE-2K|SLC47A1, SLC47A2|-|cimetidine(e,f), pyrimethamine(f)
3-2|OCT2|SLC22A2|-|cimetidine(e,g), clonidine(g)
"""

FOOT_RE = re.compile(r"\(([a-j](?:\s*,\s*[a-j])*)\)\s*$")


def split_agents(cell):
    """Split on commas that separate agents, not commas inside '(a,b)' or '[4;5-b]'."""
    out, depth, buf = [], 0, ""
    for ch in cell:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(buf.strip())
            buf = ""
        else:
            buf += ch
    if buf.strip():
        out.append(buf.strip())
    return [a for a in out if a]


def main():
    rows = []
    for line in RAW.strip().splitlines():
        tbl, target, gene, strength, cell = (p.strip() for p in line.split("|"))
        caption, context, role = TABLES[tbl]
        agents = split_agents(cell)
        needs_check = (tbl == "3-1" and target.startswith("MATE"))
        if not agents:
            rows.append({
                "table": tbl, "table_caption": caption, "context": context, "role": role,
                "target": target, "gene": gene, "strength": strength,
                "agent": "", "footnotes": "",
                "cell_status": "EMPTY, FDA lists no example for this cell",
                "needs_visual_check": needs_check,
            })
            continue
        for a in agents:
            m = FOOT_RE.search(a)
            fn = m.group(1).replace(" ", "") if m else ""
            name = FOOT_RE.sub("", a).strip()
            rows.append({
                "table": tbl, "table_caption": caption, "context": context, "role": role,
                "target": target, "gene": gene, "strength": strength,
                "agent": name, "footnotes": fn,
                "cell_status": "ok",
                "needs_visual_check": needs_check,
            })

    df = pd.DataFrame(rows)
    df.insert(0, "claim_id", ["FDADDI-%03d" % (i + 1) for i in range(len(df))])
    df["source_db"] = "FDA Drug Development and Drug Interactions table"
    df["source_url"] = SOURCE_URL
    df["source_version"] = SOURCE_VERSION
    df["retrieved_date"] = RETRIEVED
    df["note"] = ("Index agents only. Absence here does NOT mean a drug lacks that CYP role; "
                  "FDA lists index/probe agents for DDI study design, not a drug inventory.")

    path = os.path.join(OUT, "02_fda_ddi_index.csv")
    df.to_csv(path, index=False, encoding="utf-8-sig")

    print("rows: %d (incl. %d empty cells)" % (len(df), (df.cell_status != "ok").sum()))
    print(df.groupby("table").size().to_string())
    print("\nCYP2D6 / CYP2C19 / CYP3A clinical index agents:")
    sel = df[(df.context == "clinical") & (df.agent != "")
             & df.target.isin(["CYP2D6", "CYP2C19", "CYP3A"])]
    for _, r in sel.iterrows():
        print("   %-8s %-10s %-20s %s" % (r.target, r.role, r.strength, r.agent))
    print("\nwrote: %s" % path)


if __name__ == "__main__":
    main()
