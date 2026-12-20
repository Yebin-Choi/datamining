# Keywords: the vocabulary of the report

Use these terms in exactly this form. Never swap in a synonym for variety.

## 1. Domain terms, with the form to use

- **depressant**: a scheduled CNS depressant, a drug on the INCB Yellow or Green List. Write "32 depressants", "the drug arm". Not "downer", "sedative drug", "narcotic" (except the list names "Yellow List narcotics").
- **insecticide ingredient**: one of the 15 household active ingredients. Write "the insecticide arm". "Pesticide" appears only when quoting a regulator ("cumulative assessment groups of pesticides") or to say "the 15 ingredients are not pesticides in general".
- **arm**: one of the two substance groups. "Both arms", "absent from an arm".
- **cross pair**: one depressant with one insecticide ingredient (480 in all). The set is "the cross grid". "Cross-domain" describes links and claims that span the arms.
- **evidence grade**: every record carries one. A = "an association a regulator recognises", B = "a curated mechanism", C = "a single measurement or screening hit". Write "grade-A records", "graded C". The grades are never merged.
- **access route**: "one way of asking one database". Distinct from a source: "20 sources and 40 routes".
- **usable records**: records that passed the validation gate; every exclusion has a recorded reason.
- **evidence table**: the table of records; "relation type" is its category column.
- **null model**: "the effect a mixture is expected to have if its two substances simply add up". Models: dose addition, concentration addition, response addition, Bliss independence.
- **additivity** is the baseline; **synergy** is only an effect that exceeds it. A synergy claim "needs four arms".
- **toxic-unit sum**: 1.0 by construction.
- **cytochrome bridge**: the shared cytochrome P450 family, the one level where the arms meet. Isoforms are written CYP3A4.
- **named combination**: "piperonyl butoxide with CYP3A-substrate depressants". Spell it out once, then "PBO".
- **reporting odds ratio** (ROR), **spontaneous reports**, "no denominator".
- **structural similarity**: Tanimoto over Morgan fingerprints.
- **neurotoxicity reference set**; **key events**; **pharmacogenetic annotations**.

## 2. Terms refused: do not write X, write Y

- Not "the data show a link", write "A cross-domain link is built, not read off a record".
- Not "the two share a mechanism", write "it says the two substances have been recorded against the same gene, not that anyone put them in one experiment".
- Not "the genes interact", write "a count of pairs and genes, not a measured combined effect".
- Not "a count of records proves", write "a large count is material, not strength of evidence".
- Not "similar molecules act alike", write "the molecules resemble each other, not that they act alike".
- Not "incidence" or "risk", write "differences in reporting frequency, not incidence"; "a reporting odds ratio is not a risk ratio".
- Not "docking shows binding", write "consistency checks, not evidence of binding".
- Not "predicted synergy", write "a prediction under the null model, not a measurement".
- Not "the sum of 1.0 confirms additivity", write "so it is arithmetic, not a result".
- Not "no interaction exists", write "the retrieved records do not mention a family, not that no interaction exists".
- Not "the database has no data, so none exists", write "One source's silence is read here as that source's silence and nothing more".
- Not "clinically important", write "Control-list membership is not a measure of clinical importance".

## 3. Identifiers and resources, spelled exactly

- Join keys: "InChIKey for structures, PubChem CID", "HGNC symbol for genes and UniProt accession for proteins". Citations carry "PMID" and "DOI".
- Lists: "INCB Yellow or Green List".
- Databases: ChEMBL, BindingDB, CTD, ClinPGx, Europe PMC, PubMed, openFDA (FAERS, drug labels), FDA guidance tables, RCSB PDB (PDB 5TE8), NHANES, TOX21, ICE, invitroDB, "CCTE Shafer MEA".
- Authorities: EPA, "WHO/IPCS", EFSA. Cited as "(EFSA, PMID 32626428)", "(Töpfer, 2014)".
- Tools: RDKit. Gene and enzyme symbols: SCN3A, OPRM1, CYP2D6, ABCB1, CYP3A4, CYP2C19. Receptor: GABA-A. Variant: rs2242480.
- Units: "nM", "uM", "3.54 Å". Table and figure labels: "T1", "F4". "the 2.0 A convention"
  keeps its bare A: there the letter names the convention, not a distance.

## 4. First use

Explain a term in plain words the first time, for a reader outside the field, then use it bare. The explanation is a clause, not a paragraph.

- "Cytochrome P450 is the enzyme family that clears most drugs from the body."
- "an InChIKey, which is a fixed string computed from the structure itself".
- "A null model is the effect a mixture is expected to have if its two substances simply add up and do not interact."
