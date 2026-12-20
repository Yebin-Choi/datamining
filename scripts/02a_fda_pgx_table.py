# -*- coding: utf-8 -*-
"""
Layer 2, FDA Table of Pharmacogenetic Associations -> CSV.

Source : https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations
         page states "Content current as of: 09/10/2026"; retrieved 2026-12-01.
         The page offers NO downloadable CSV/XLSX/PDF, so the three HTML tables were
         read page-by-page and transcribed here.

PROVENANCE WARNING, carried into the CSV itself:
  drug / gene / affected_subgroup are transcribed labels.
  description_paraphrase is a CONDENSED PARAPHRASE of FDA's wording, not a quotation.
  Any report sentence that needs FDA's exact wording must cite the page, not this file.
  Column `description_status` records this for every row.

Output: ../data/02_fda_pgx_associations.csv
"""
import os
import re

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "data")
os.makedirs(OUT, exist_ok=True)

SOURCE_URL = ("https://www.fda.gov/medical-devices/precision-medicine/"
              "table-pharmacogenetic-associations")
SOURCE_VERSION = "FDA page content current as of 2026-09-10"
RETRIEVED = "2026-12-01"

SECTION_TITLE = {
    1: "Section 1: Data support therapeutic management recommendations",
    2: "Section 2: Data indicate a potential impact on safety or response",
    3: "Section 3: Data demonstrate a potential impact on pharmacokinetic properties only",
}

# section|drug|gene|affected_subgroup|description_paraphrase
RAW = """
1|Abacavir|HLA-B|*57:01 allele positive|Higher hypersensitivity risk; avoid use in carriers.
1|Abrocitinib|CYP2C19|poor metabolizers|Higher exposure and adverse reaction risk; dose adjustment per labeling.
1|Amifampridine|NAT2|poor metabolizers|Higher exposure and adverse reaction risk; lowest starting dose, monitor.
1|Amifampridine Phosphate|NAT2|poor metabolizers|Higher exposure; lowest starting dose (15 mg/day), monitor.
1|Amikacin|MT-RNR1|m.1555A>G variant carriers|Higher ototoxicity risk; consider non-aminoglycoside alternatives.
1|Amphetamine|CYP2D6|poor metabolizers|May alter exposure and adverse reaction risk; consider lower start dose or alternative.
1|Aripiprazole|CYP2D6|poor metabolizers|Higher exposure and adverse reactions; dose adjustment per labeling.
1|Aripiprazole Lauroxil|CYP2D6|poor metabolizers|Higher exposure; dose adjustment per labeling.
1|Atomoxetine|CYP2D6|poor metabolizers|Higher exposure and adverse reactions; longer titration interval, increase dose if tolerated.
1|Azathioprine|TPMT and/or NUDT15|intermediate or poor metabolizers|Altered active metabolite levels; myelosuppression risk; dose reduction; alternative in poor metabolizers.
1|Belinostat|UGT1A1|*28/*28 (poor metabolizers)|Higher exposure and toxicity; reduce starting dose to 750 mg/m2.
1|Belzutifan|CYP2C19 and/or UGT2B17|poor metabolizers|Higher exposure and adverse reactions (anemia, hypoxia); monitor.
1|Brexpiprazole|CYP2D6|poor metabolizers|Higher exposure; dose adjustment per labeling.
1|Brivaracetam|CYP2C19|intermediate or poor metabolizers|Higher exposure and adverse reactions; consider dose reduction in poor metabolizers.
1|Bupropion and Dextromethorphan|CYP2D6|poor metabolizers|Higher dextromethorphan exposure; one tablet daily (45 mg/105 mg), monitor.
1|Capecitabine|DPYD|partial or complete DPD deficiency|Severe or fatal toxicity risk; avoid in complete deficiency; individualize dose in partial deficiency.
1|Carbamazepine|HLA-B|*15:02 allele positive|Higher severe skin reaction risk; avoid unless benefit outweighs risk.
1|Celecoxib|CYP2C9|poor metabolizers or *3 carriers|Higher exposure; halve starting dose in poor metabolizers; consider alternatives in JRA poor metabolizers.
1|Citalopram|CYP2C19|poor metabolizers|Higher exposure and QT risk; maximum dose 20 mg.
1|Clobazam|CYP2C19|intermediate or poor metabolizers|Higher active metabolite exposure; higher adverse reaction risk in poor metabolizers; dose adjustment.
1|Clopidogrel|CYP2C19|intermediate or poor metabolizers|Lower active metabolite levels and antiplatelet effect; higher cardiovascular risk; consider another P2Y12 inhibitor.
1|Clozapine|CYP2D6|poor metabolizers|Higher exposure; dose reductions may be needed.
1|Codeine|CYP2D6|ultrarapid metabolizers|Higher active metabolite exposure; life-threatening respiratory depression and death; contraindicated under 12.
1|Desflurane|RYR1 and/or CACNA1S|pathogenic variant carriers|Malignant hyperthermia risk; contraindicated in susceptible patients.
1|Deuruxolitinib|CYP2C9|poor metabolizers|Higher exposure and thrombosis risk; contraindicated in poor metabolizers.
1|Deutetrabenazine|CYP2D6|poor metabolizers|Higher exposure and QT risk; maximum dose 36 mg.
1|Donanemab-azbt|APOE|e4/e4 (e4 homozygotes)|Higher ARIA risk; weigh benefit against risk before starting.
1|Doxepin|CYP2C19|intermediate or poor metabolizers|Higher exposure; higher adverse reaction risk in poor metabolizers; dose reduction may be needed.
1|Doxepin|CYP2D6|ultrarapid, intermediate, or poor metabolizers|May alter exposure; poor metabolizers have higher exposure and risk; dose reduction may be needed.
1|Dronabinol|CYP2C9|intermediate or poor metabolizers|May raise exposure and adverse reaction risk; monitor.
1|Eliglustat|CYP2D6|ultrarapid, normal, intermediate, or poor metabolizers|Altered exposure, effect and QT risk; ultrarapid may not reach therapeutic levels; dosing by metabolizer status; strong CYP3A inhibitors contraindicated in intermediate/poor metabolizers.
1|Erdafitinib|CYP2C9|*3/*3 (poor metabolizers)|Higher exposure and adverse reaction risk; monitor.
1|Etrasimod|CYP2C9|intermediate or poor metabolizers|May raise exposure with moderate-strong CYP2C8/CYP3A4 inhibitors; coadministration not recommended in poor metabolizers.
1|Flibanserin|CYP2C19|poor metabolizers|Higher exposure and adverse reaction risk; monitor.
1|Flucytosine|DPYD|complete DPD deficiency|Higher severe toxicity risk; do not use.
1|Flurbiprofen|CYP2C9|poor metabolizers or *3 carriers|Higher exposure; reduced dose in poor metabolizers.
1|Fluorouracil|DPYD|partial or complete DPD deficiency|Severe or fatal toxicity risk; no safe dose in complete deficiency; insufficient data for partial deficiency.
1|Fosphenytoin|CYP2C9|intermediate or poor metabolizers|Higher exposure and CNS toxicity; start at low end of dose range; *3 carriers at severe cutaneous reaction risk.
1|Fosphenytoin|HLA-B|*15:02 allele positive|Higher severe cutaneous reaction risk (SJS/TEN); consider avoiding.
1|Gefitinib|CYP2D6|poor metabolizers|Higher exposure and adverse reaction risk; monitor.
1|Gentamicin|MT-RNR1|m.1555A>G variant carriers|Higher ototoxicity risk; consider alternatives.
1|Iloperidone|CYP2D6|poor metabolizers|Higher exposure and QT risk; reduce dose by 50%.
1|Irinotecan|UGT1A1|*1/*6, *1/*28 (intermediate); *6/*6, *6/*28, *28/*28 (poor)|Higher active metabolite exposure; severe neutropenia and diarrhea risk; reduce starting dose in poor metabolizers.
1|Isoflurane|RYR1 and/or CACNA1S|pathogenic variant carriers|Malignant hyperthermia risk; contraindicated in susceptible patients.
1|Lamotrigine|HLA-B|*15:02 allele positive|Higher severe skin reaction risk; weigh risks and benefits.
1|Lecanemab-irmb|APOE|e4/e4 (e4 homozygotes)|Higher ARIA risk; weigh benefit against risk.
1|Lofexidine|CYP2D6|poor metabolizers|Higher exposure and adverse reactions; monitor orthostatic hypotension and bradycardia.
1|Meclizine|CYP2D6|ultrarapid, intermediate, or poor metabolizers|May alter exposure; monitor.
1|Meloxicam|CYP2C9|poor metabolizers or *3 carriers|Higher exposure; consider dose reduction in poor metabolizers.
1|Metoclopramide|CYP2D6|poor metabolizers|Higher exposure and adverse reaction risk; lower recommended dose.
1|Mercaptopurine|TPMT and/or NUDT15|intermediate or poor metabolizers|Altered active metabolite levels; myelosuppression risk; substantial reductions in poor metabolizers.
1|Milsaperidone|CYP2D6|poor metabolizers|Higher exposure and QT risk; reduce dose by 50%.
1|Mivacurium|BCHE|intermediate or poor metabolizers|Higher exposure; prolonged neuromuscular blockade; avoid in poor metabolizers.
1|Nateglinide|CYP2C9|poor metabolizers|Higher exposure and hypoglycemia risk; dose reduction and closer monitoring.
1|Neomycin|MT-RNR1|m.1555A>G variant carriers|Higher ototoxicity risk; consider alternatives.
1|Oliceridine|CYP2D6|poor metabolizers|Higher exposure; respiratory depression and sedation risk; may need less frequent dosing.
1|Pantoprazole|CYP2C19|intermediate or poor metabolizers|Higher exposure; consider dose reduction in poor metabolizer children; no adult adjustment.
1|Phenytoin|CYP2C9|intermediate or poor metabolizers|Higher exposure and CNS toxicity; *3 carriers at severe cutaneous reaction risk; consider avoiding.
1|Phenytoin|HLA-B|*15:02 allele positive|Higher severe cutaneous reaction risk; consider avoiding.
1|Pimozide|CYP2D6|poor metabolizers|Higher exposure; dose caps by weight/age; no increase before 14 days.
1|Piroxicam|CYP2C9|intermediate or poor metabolizers|Higher exposure; consider dose reduction in poor metabolizers.
1|Pitolisant|CYP2D6|poor metabolizers|Higher exposure; use lowest starting dose.
1|Plazomicin|MT-RNR1|m.1555A>G variant carriers|Higher ototoxicity risk; consider alternatives.
1|Propafenone|CYP2D6|poor metabolizers|Higher exposure and arrhythmia risk; avoid in poor metabolizers taking a CYP3A4 inhibitor.
1|Sacituzumab Govitecan-hziy|UGT1A1|*28/*28 (poor metabolizers)|Higher exposure and neutropenia risk; monitor.
1|Sevoflurane|RYR1 and/or CACNA1S|pathogenic variant carriers|Malignant hyperthermia risk; contraindicated in susceptible patients.
1|Siponimod|CYP2C9|intermediate or poor metabolizers|Higher exposure; genotype-based dosing; not for *3/*3.
1|Streptomycin|MT-RNR1|m.1555A>G variant carriers|Higher ototoxicity risk; consider alternatives.
1|Succinylcholine|BCHE|intermediate or poor metabolizers|Higher exposure and prolonged blockade; avoid in poor metabolizers; test dose and slow infusion.
1|Succinylcholine|RYR1 and/or CACNA1S|pathogenic variant carriers|Malignant hyperthermia risk; contraindicated in susceptible patients.
1|Tacrolimus|CYP3A5|intermediate or normal metabolizers|Lower exposure and target attainment; higher rejection risk; adjust dose by trough levels.
1|Tetrabenazine|CYP2D6|poor metabolizers|Higher exposure; maximum single dose 25 mg, maximum 50 mg/day.
1|Thioguanine|TPMT and/or NUDT15|intermediate or poor metabolizers|Altered active metabolite levels; myelosuppression risk; reduced dosing in poor metabolizers.
1|Thioridazine|CYP2D6|poor metabolizers|Higher exposure and QT risk; contraindicated in poor metabolizers.
1|Tobramycin|MT-RNR1|m.1555A>G variant carriers|Higher ototoxicity risk; consider alternatives.
1|Tramadol|CYP2D6|ultrarapid metabolizers|Higher active metabolite exposure including breast milk; respiratory depression and death risk; contraindicated under 12 and after tonsillectomy/adenoidectomy in adolescents; breastfeeding not recommended.
1|Valbenazine|CYP2D6|poor metabolizers|Higher active metabolite exposure and QT risk; 40 mg once daily for poor metabolizers.
1|Venlafaxine|CYP2D6|poor metabolizers|Altered parent and metabolite levels; consider dose reduction.
1|Vortioxetine|CYP2D6|poor metabolizers|Higher exposure; maximum dose 10 mg.
1|Warfarin|CYP2C9|intermediate or poor metabolizers|Altered exposure and dose requirements; select initial dose using clinical and genetic factors; INR-guided adjustment.
1|Warfarin|CYP4F2|V433M variant carriers|May affect dose requirements; INR-guided adjustment.
1|Warfarin|VKORC1|-1639G>A variant carriers|Altered dose requirements; select initial dose using clinical and genetic factors; INR-guided adjustment.
2|Aficamten|CYP2C9|poor metabolizers|Higher exposure and heart failure risk; titration and monitoring already account for genotype.
2|Allopurinol|HLA-B|*58:01 allele positive|Higher severe skin reaction risk.
2|Carbamazepine|HLA-A|*31:01 allele positive|Higher severe skin reaction risk; weigh risk and benefit.
2|Carvedilol|CYP2D6|poor metabolizers|Higher exposure and dizziness risk.
2|Cevimeline|CYP2D6|poor metabolizers|May raise adverse reaction risk; use with caution.
2|Codeine|CYP2D6|poor metabolizers|Lower active metabolite exposure; possibly reduced efficacy.
2|Efavirenz|CYP2B6|poor metabolizers|Higher exposure; neurotoxicity and QT risk.
2|Ethanol (Dehydrated Alcohol)|ALDH2|*2 carriers|Higher acetaldehyde accumulation and toxicity.
2|Isoniazid|Nonspecific (NAT)|poor metabolizers|May raise exposure and adverse reaction risk.
2|Lapatinib|HLA-DRB1|*07:01 allele positive|Higher hepatotoxicity risk; monitor liver tests regardless of genotype.
2|Lapatinib|HLA-DQA1|*02:01 allele positive|Higher hepatotoxicity risk; monitor liver tests regardless of genotype.
2|Mavacamten|CYP2C19|intermediate or poor metabolizers|Higher exposure and heart failure risk; titration and monitoring account for genotype.
2|Nilotinib|UGT1A1|*28/*28 (poor metabolizers)|Higher hyperbilirubinemia risk.
2|Oxcarbazepine|HLA-B|*15:02 allele positive|Higher severe skin reaction risk; weigh risks.
2|Pazopanib|HLA-B|*57:01 allele positive|May raise liver enzyme elevation risk; monitor liver tests regardless of genotype.
2|Pazopanib|UGT1A1|*28/*28 (poor metabolizers)|Higher hyperbilirubinemia risk.
2|Perphenazine|CYP2D6|poor metabolizers|Higher exposure and adverse reaction risk.
2|Procainamide|Nonspecific (NAT)|poor metabolizers|Altered parent and metabolite levels; may raise adverse reaction risk.
2|Seladelpar|CYP2C9|poor metabolizers|May raise exposure and adverse reactions with moderate-strong CYP3A4 inhibitors.
2|Simvastatin|SLCO1B1|521 TC or 521 CC (intermediate or poor function transporters)|Higher exposure and myopathy risk; higher risk at 80 mg.
2|Sulfamethoxazole and Trimethoprim|Nonspecific (NAT)|poor metabolizers|May raise adverse reaction risk.
2|Sulfasalazine|Nonspecific (NAT)|poor metabolizers|Higher metabolite exposure and adverse reaction risk.
2|Tolterodine|CYP2D6|poor metabolizers|Higher exposure and QT risk.
2|Tramadol|CYP2D6|poor metabolizers|Lower active metabolite exposure; possibly reduced efficacy.
2|Voriconazole|CYP2C19|intermediate or poor metabolizers|Higher exposure; may raise adverse reaction risk.
3|Amitriptyline|CYP2D6|ultrarapid, intermediate, or poor metabolizers|May alter exposure.
3|Amoxapine|CYP2D6|ultrarapid, intermediate, or poor metabolizers|May alter exposure.
3|Atorvastatin|SLCO1B1|521 CC (poor function transporters)|Higher exposure.
3|Avatrombopag|CYP2C9|intermediate or poor metabolizers|Higher exposure.
3|Carisoprodol|CYP2C19|poor metabolizers|Higher exposure; use with caution.
3|Clomipramine|CYP2D6|ultrarapid, intermediate, or poor metabolizers|May alter exposure.
3|Darifenacin|CYP2D6|poor metabolizers|Higher exposure.
3|Desipramine|CYP2D6|ultrarapid, intermediate, or poor metabolizers|May alter exposure.
3|Dexlansoprazole|CYP2C19|intermediate or poor metabolizers|Higher exposure.
3|Diazepam|CYP2C19|poor metabolizers|May affect exposure.
3|Dolutegravir|UGT1A1|poor metabolizers|Higher exposure.
3|Donepezil|CYP2D6|ultrarapid or poor metabolizers|Altered exposure.
3|Elagolix|SLCO1B1|521 CC (poor function transporters)|Higher exposure.
3|Escitalopram|CYP2C19|ultrarapid, intermediate, or poor metabolizers|May alter exposure.
3|Esomeprazole|CYP2C19|poor metabolizers|Higher exposure.
3|Fesoterodine|CYP2D6|poor metabolizers|Higher active metabolite exposure.
3|Flecainide|CYP2D6|poor metabolizers|Higher exposure.
3|Fluvoxamine|CYP2D6|poor metabolizers|Higher exposure; use with caution.
3|Galantamine|CYP2D6|poor metabolizers|Higher exposure; titrate by tolerability.
3|Hydralazine|Nonspecific (NAT)|poor metabolizers|Higher exposure.
3|Ibuprofen|CYP2C9|poor metabolizers or *3 carriers|May raise exposure.
3|Imipramine|CYP2D6|ultrarapid, intermediate, or poor metabolizers|May alter exposure.
3|Lansoprazole|CYP2C19|poor metabolizers|Higher exposure.
3|Metoprolol|CYP2D6|poor metabolizers|Higher exposure.
3|Mirabegron|CYP2D6|poor metabolizers|Higher exposure.
3|Nebivolol|CYP2D6|poor metabolizers|May raise exposure.
3|Nortriptyline|CYP2D6|ultrarapid, intermediate, or poor metabolizers|May alter exposure.
3|Omeprazole|CYP2C19|intermediate or poor metabolizers|Higher exposure.
3|Paroxetine|CYP2D6|ultrarapid, intermediate, or poor metabolizers|May alter exposure.
3|Propranolol|CYP2D6|poor metabolizers|May affect exposure.
3|Protriptyline|CYP2D6|poor metabolizers|Higher exposure.
3|Rabeprazole|CYP2C19|poor metabolizers|Higher exposure.
3|Raltegravir|UGT1A1|*28/*28 (poor metabolizers)|Higher exposure.
3|Risperidone|CYP2D6|poor metabolizers|Altered parent and metabolite exposure.
3|Rosuvastatin|SLCO1B1|521 CC (poor function transporters)|Higher exposure.
3|Tamoxifen|CYP2D6|intermediate or poor metabolizers|Lower active metabolite exposure; efficacy impact not well established.
3|Tamsulosin|CYP2D6|poor metabolizers|Higher exposure; predicted from CYP2D6 inhibitor experience; use with caution.
3|Trimipramine|CYP2D6|ultrarapid, intermediate, or poor metabolizers|May alter exposure.
3|Trospium and Xanomeline|CYP2D6|ultrarapid, intermediate, or poor metabolizers|Alters xanomeline exposure.
3|Viloxazine|CYP2D6|poor metabolizers|May raise exposure.
"""

# Phenotype flags are derived mechanically from affected_subgroup text,
# so the derivation is auditable rather than hand-assigned.
PHENO = [("ultrarapid", "UM"), ("normal metabolizer", "NM"),
         ("intermediate", "IM"), ("poor", "PM")]

RESP_RE = re.compile(r"respiratory depression", re.I)


def main():
    rows = []
    for line in RAW.strip().splitlines():
        parts = line.split("|")
        assert len(parts) == 5, line
        sec, drug, gene, sub, desc = (p.strip() for p in parts)
        flags = [code for key, code in PHENO if key in sub.lower()]
        rows.append({
            "claim_id": "",
            "source_db": "FDA Table of Pharmacogenetic Associations",
            "source_url": SOURCE_URL,
            "source_version": SOURCE_VERSION,
            "retrieved_date": RETRIEVED,
            "section": int(sec),
            "section_title": SECTION_TITLE[int(sec)],
            "drug": drug,
            "gene": gene,
            "affected_subgroup": sub,
            "phenotypes": ";".join(flags),
            "is_cyp": gene.startswith("CYP"),
            "mentions_respiratory_depression": bool(RESP_RE.search(desc)),
            "description_paraphrase": desc,
            "description_status": ("PARAPHRASE - not FDA verbatim wording; "
                                   "cite the FDA page for exact text"),
        })

    df = pd.DataFrame(rows)
    df["claim_id"] = ["FDAPGX-%03d" % (i + 1) for i in range(len(df))]
    path = os.path.join(OUT, "02_fda_pgx_associations.csv")
    df.to_csv(path, index=False, encoding="utf-8-sig")

    print("rows: %d  (section 1/2/3 = %d/%d/%d)" % (
        len(df), *(int((df.section == s).sum()) for s in (1, 2, 3))))
    print("distinct drugs: %d   distinct genes: %d" % (df.drug.nunique(), df.gene.nunique()))
    print("CYP2D6 rows: %d   CYP2C19 rows: %d"
          % ((df.gene == "CYP2D6").sum(), (df.gene == "CYP2C19").sum()))
    print("rows naming respiratory depression:")
    for _, r in df[df.mentions_respiratory_depression].iterrows():
        print("   s%d  %-14s %-8s %s" % (r.section, r.drug, r.gene, r.affected_subgroup))
    print("\nour grid drugs found in the table:")
    grid = os.path.join(OUT, "01_incb_targets.csv")
    if os.path.exists(grid):
        tg = pd.read_csv(grid)
        names = {n.upper() for n in tg.name_inn.dropna()}
        hit = df[df.drug.str.upper().isin(names)]
        if hit.empty:
            print("   (none)")
        for _, r in hit.iterrows():
            print("   s%d  %-14s %-8s %s" % (r.section, r.drug, r.gene, r.affected_subgroup))
    print("\nwrote: %s" % path)


if __name__ == "__main__":
    main()
