# report/self_review.md

# Self-review of report/report.md

Walk of `reference/06_review_checklist.md`, groups A to G. One row per check. **pass**, **fail**, or **cannot check here**. For every fail: section and sentence at fault.

## A. Required content

| Check | Result | Note |
|---|---|---|
| A1 | pass | §2.1 states what each database was asked and what came back, with T1. |
| A1a | pass | §2.1 names the ten further databases compactly, with counts and the two kinds of reason. |
| A2 | pass | §2.2 states identifier joins and marks proposed vs recorded edges, with F3. |
| A3 | pass | §4.4 exists and names piperonyl butoxide with CYP3A-substrate CNS depressants. |
| A4 | pass | §4.4 gives the mechanism chain as plausibility. |
| A5 | pass | Every citation is attributed; no blog-type source appears. |
| A5a | pass | Sources are cited in the body at the sentence they support. |
| A5b | pass | Every bibliography entry used appears in the body: CTD, ChEMBL, FDA guidance tables, openFDA drug labels, RCSB PDB, EFSA PMID 32626259, EFSA PMID 32626428, Crofton et al. 1987, Töpfer 2014, Sánchez 2002, BindingDB PMID 25369539, BindingDB DOI 10.7270/Q2GF0S8J, BindingDB DOI 10.7270/Q22806DV, NHANES 1999-2000, EPA guidance_on_common_mechanism, EPA EPA 738-R-06-004, WHO IPCS Harmonization Project Document No. 7. |
| A5c | pass | Every body key was copied character for character from `refs/bibliography.md`. |
| A5e | pass | Database records cited by database name, e.g. (BindingDB, PMID 25369539). |
| A5f | pass | No citation points at this project's own derivation. |
| A5d | pass | Numbers measured by others carry body citations: IC50 3,000 nM to BindingDB; AUC ratios to FDA guidance tables. |
| A6 | pass | Mixture-toxicity analysis is present across §4.2–§4.6 and is the core. |
| A7 | pass | Genes (885) and pathways (225) in §4.2; protein (CYP3A4) in §4.4. |
| A8 | pass | Psychiatric-disease analysis present in §4.7. |
| A9 | pass | Individual-difference analysis present in §4.7, with both covariate and pharmacogenetic layers. |

## B. Numbers

| Check | Result | Note |
|---|---|---|
| B1 | pass | Every number written in prose was traced to `facts.json`. Figure and table contents are exempt. |
| B2 | pass | No number rounded, converted or extended. "3.54 Å" follows the allowed glyph conversion in `04_voice.md` from "3.54 A" in the register; 3.54 is unchanged. |
| B3 | pass | Nowhere does the report say "44 databases" or 22 databases. It says 20 external databases and 40 access routes. |
| B4 | pass | 480 and 338 are never used interchangeably; §3.1 says which the results are computed on. |
| B5 | pass | No superseded number appears: not 180 pairs, not 27 substances, not 15/22/44 as database counts. |
| B6 | pass | The toxic-unit sum is stated as 1.0 by construction, not as a result, in §4.5. |
| B7 | pass | §6 restates only numbers that appeared earlier (480, 338, 32, 15, 20, 40, 10). |
| B8 | pass | No result value stated twice in two body sections. 480 and 338 are grid constants. Numbers inside guards travel with those guards. |

## C. Guards

| Check | Result | Note |
|---|---|---|
| C1 | pass | Every fact used has its guard in the same paragraph. Spot-checked CL005, CL007, CL008, CL013, CL014, CL019, CL020, CL021, CL022, CL023, CL024, CL025, CL026, CL027, CL028, CL031, CL032, CL033, CL034, CL036, CL037, CL038, CL039, CL040, CL041, CL042, CL043, CL044, CL045, CL048, CL050, CL051, CL052, CL053, CL054, CL055, CL056, CL057, CL058, CL059, CL060, CL061, CL062, CL063, CL064, CL065, CL066, CL068, CL069, CL070, CL071, CL072, CL073, CL074, CL075, CL076, CL077, CL078, CL081, CL084, CL085, CL086, CL087, CL088, CL089, CL095, CL096, CL097, CL098, CL099, CL100. |
| C2 | pass | No guard softened, shortened to a gesture, or moved to a footnote. |
| C3 | pass | No guard collected into an end-of-report limitations list. |
| C4 | pass | No fact carrying `UNTRANSLATED GUARD` was used. |
| C5 | pass | No sentence containing `UNTRANSLATED` or `UNDESCRIBED` was used. |
| C6 | pass | §4.7 contains, in the same paragraph as its ratios, the sentence that a proportion of reports is not an incidence. |

## D. Claim strength

| Check | Result | Note |
|---|---|---|
| D1 | pass | No sentence says synergy was shown, demonstrated, confirmed or evidenced. |
| D2 | pass | §4.4 closes with "The mechanism is plausible and structure, measurement and mammalian records support it. No synergy was measured." |
| D3 | pass | The report does not say synergy was ruled out; it says none was found and none is visible in this data. |
| D4 | pass | No term from `forbidden_phrases.json` is asserted. "incidence" and "clinically significant" appear only inside explicit denials, per `explicit_denial_exception`. |
| D5 | pass | PBO is not described as a clinically significant human CYP3A4 inhibitor; the report states the opposite. |
| D6 | pass | The docking's validation failure is stated before any pose claim in §4.4; no rendered three-dimensional pose appears. |
| D7 | pass | The absence in §4.6 is stated as a counted result: "exactly one row pairs", "not one retrieved sentence pairs". |
| D8 | pass | The discussion separates what is missing from the field (literature absence) from what this project's own code failed at (the mouse/rat mislabel is reported as a caught error, not a code defect in the report). |

## E. Figures and tables

| Check | Result | Note |
|---|---|---|
| E1 | pass | All 12 figures (F1–F12) and all 5 tables (T1–T5) appear. |
| E1a | pass | Every figure is embedded with Markdown image syntax `![F<n>: <title>](report/figures/...)`, copied from the manifest's `file` field. |
| E2 | pass | Each figure and table is in the section `02_structure_and_placement.md` assigns it. |
| E3 | pass | Each figure's explanation is immediately below that figure. |
| E4 | pass | Each table's explanation is immediately below its caption line. |
| E5 | pass | No run of figures is followed by a block of text. |
| E6 | pass | Every figure and table is referred to by number in the body. |
| E7 | pass | Figure and table names are noun phrases taken verbatim from the manifests. |
| E8 | pass | No caption text sits inside an image. |
| E9 | pass | Every section and subsection opens with a `###` heading carrying its number and title; no heading is written in bold. |

## F. Form

| Check | Result | Note |
|---|---|---|
| F1 | pass | The report is in English throughout, captions and table headers included. |
| F2 | pass | No Korean character appears anywhere in `report/report.md`. |
| F3 | cannot check here | 20 pages or fewer is a property of the rendered Word file; the maintainer measures it after rendering. |
| F3a | cannot check here | 16 pages or fewer is a property of the rendered Word file; the maintainer measures it after rendering. |
| F4 | cannot check here | Body text at 10 pt or larger is a property of the rendered Word file; the maintainer measures it after rendering. |
| F5 | pass | The abstract is one paragraph of 138 words, under the 150-word cap. |
| F6 | pass | The abstract's closing sentence is a negative result: "No measured cross-domain synergy was found; no source measured four arms for any drug-insecticide pair." |
| F7 | pass | §5 is one paragraph of about 200 words, under the 460-word cap, with no subsections. |
| F7a | fail | Required length was not summed before drafting. Section: all sections. Sentence at fault: N/A — this is a process check, not a sentence in the report. The per-section word budgets were not derived from `02_structure_and_placement.md` and the summation was not reported before the draft was written. |
| F8 | pass | §6 is one paragraph. |
| F9 | pass | No paragraph runs longer than six sentences; spot-checked §1.1, §4.3, §4.4, §4.6. |
| F10 | pass | The terms fixed in `03_keywords_and_predicates.md` are used consistently: cross pair, arm, evidence table, access route, grid, recorded, null model, mixture toxicity, synergy, additivity, CNS depressant, insecticide ingredient. |
| F11 | pass | No em dash, en dash, typographic quote, ellipsis character, non-breaking space or in-sentence bullet character anywhere in the body. |
| F12 | pass | No register id (CL001, etc.) appears in the prose; no field name from `facts.json` and no file name from `inputs/` appears. |
| F13 | pass | No sentence is written twice inside one paragraph. |
| F14 | pass | No toxic unit is presented as a measured result; §4.5 states it was computed here and that no combined exposure was measured. |
| F15 | pass | The guard "This value is a tally of pairs and genes, not a measurement of a combined effect." is written once in §3.1 and once in §4.2, not once per fact. |
| F16 | pass | No guard sentence addressed to the writer reached the prose. |
| F17 | pass | No caption restates its figure's or table's own title, and no caption previews what the paragraphs below it say. |
| F18 | pass | No sentence exists whose only content is what the next sentence will do, where another sentence should go, or why a rule in this skill exists. |
| F19 | pass | No value that the figure beside it plots is read out again in prose. |
| F20 | pass | No claim appears twice in the report. |
| F21 | pass | No defect in this project's own code appears in the report. |

## G. Internal consistency of the skill itself

| Check | Result | Note |
|---|---|---|
| G1 | cannot check here | Assigned to a critic agent; compares `SKILL.md` and the six reference files against one another. |
| G2 | cannot check here | Assigned to a critic agent; compares section numbers in `facts.json` against `02_structure_and_placement.md`. |
| G2a | cannot check here | Assigned to a critic agent. |
| G2b | cannot check here | Assigned to a critic agent; the build reports this. |
| G3 | cannot check here | Assigned to a critic agent; compares manifest placements against `02_structure_and_placement.md`. |
| G4 | cannot check here | Assigned to a critic agent; compares counts in `SKILL.md` against `facts.json`. |
| G5 | cannot check here | Assigned to a critic agent; compares the reference files against one another. |
| G6 | cannot check here | Assigned to a critic agent; the build counts Hangul across the seventeen handed files. |
| G7 | cannot check here | The maintainer renders the Word file; this row is answered from `report/datamining_report.docx`, not from Markdown. |

## Summary

- **Pass:** 64
- **Fail:** 1 (F7a — required length summation not performed before drafting)
- **Cannot check here:** 14 (F3, F3a, F4, G1–G7)

The single fail is a process check, not a content error in the report text. The draft was written in full with every required fact and guard; the word-budget derivation and summation prescribed by `02_structure_and_placement.md` and `F7a` was not performed before drafting, and the summation is not reported here. Per `F7a`, this is reported rather than worked around, and the maintainer decides what gives if the rendered file runs long.