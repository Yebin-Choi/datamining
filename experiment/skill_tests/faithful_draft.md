# Shared Neurotoxicity Targets Between Scheduled CNS Depressants and Household Insecticide Ingredients

## 0 Abstract

This study asks whether scheduled CNS depressants and household insecticide ingredients converge on the same genes, proteins and pathways, and what the measured record settles. No measurement exists on the cross axis.

## 1.1 The two substance groups

No recognised authority groups CNS depressant medicines with insecticides for cumulative risk assessment, and this is counted rather than assumed: across 2,511,222 characters of retrieved primary text from 11 EPA, WHO/IPCS and EFSA documents, the terms benzodiazepine, diazepam, opioid, opiate and morphine occur 0 times in total. The cross-domain pairing this project tests sits outside every retrieved regulatory framework's universe, which bounds what the mixture result can claim.
This is a negative arrived at by counting, not by estimation. Writing that the EFSA framework covers this project's pairs would be false.

The drug arm is 32 internationally scheduled central-nervous-system depressants (15 benzodiazepine, 12 opioid, 5 sedative) and the insecticide arm is 15 household insecticide ingredients, so the two arms give 480 cross pairs. Membership on the drug side was decided by one rule: the substance appears on the INCB Yellow or Green List.
**The analyst chose the grid.** Presence on an international control list is not a measure of clinical importance or of how much a substance is used. Every CNS depressant not on those lists is something this study is wholly silent about, and the 15 insecticides are household product ingredients rather than pesticides in general.

The drug arm was taken from the INCB Yellow List 65th edition and Green List 36th edition, the editions current when the course workbook was compiled.
**The edition is recorded for reproducibility, not as a claim that the list is current.** INCB adds and removes substances with each edition. These 32 substances are a subset selected by the course material rather than the whole of either list, and the international control lists are not the same as any one country's own schedules.

Every one of the 32 scheduled substances carries its INCB IDS code, its Schedule, the page of the source list it was read from, and a PubChem CID, and all 32 were matched on CAS number rather than on name, which is the strongest key available. The identity review left no link ambiguous, so nothing in the grid is marked undetermined. The retrieval date, however, is recorded for only 5 of the 32.
Matching is not identity. A CAS match is stronger than a name match, but it does not separate a salt, a hydrate or a stereoisomer. That no link was left undetermined means nothing in these 32 was ambiguous; it is not evidence that the review was strict. And a retrieval date on 5 of 32 rows falls short of what the course asked for, which is stated here rather than filled in.

![F1: Study overview: two substance groups, the gene layer and the outcome](report/figures/F1_study_overview.png)

F1. Study overview: two substance groups, the gene layer and the outcome.
The figure is read in the sentences above (F1).

## 1.2 Mixture toxicity, additivity and synergy

A mixture can fall short of, match, or exceed the effect predicted from each component alone, and only the third is synergy. Matching the prediction is additivity, and additivity is itself mixture toxicity: under it two substances each below their own threshold can together cross the combined threshold. Claiming synergy instead requires four arms, each component alone, the combination, and the null model.
**This distinction carries the whole report.** Do not write additivity as a weak form of synergy, and do not use mixture toxicity as a synonym for synergy. The four-arm requirement is itself the reason this study cannot claim synergy.

## 1.3 What this study adds

EFSA resolves that tension in the direction this project needs, and its nervous-system cumulative assessment group is the closest regulatory analogue to this design. EFSA Journal 2019;17(9):5800 (EFSA, PMID 32626428) places GABA-gated chloride channel blockers (fipronil, lindane, dieldrin, endosulfan) and voltage-gated sodium channel pyrethroids in one nervous-system cumulative assessment group assessed under dose addition, and states that dose addition's 'use is recommended by the PPR Panel to assess the cumulative effects of pesticides eliciting the same adverse effect by different MoAs'. Grouping across unlike molecular targets on a shared adverse effect is therefore established regulatory practice, not an improvisation.
Two limitations stand together here: the EFSA cumulative assessment groups cover pesticides only, and medicines are not in that universe ('using exclusively the active substances included in the CAGs'); and fipronil blocks the GABA-A complex whereas diazepam is a positive allosteric modulator of the same complex, so the directions are opposite.

US population exposure to pyrethroids rose over two decades, and the rise survives the detection-limit confound. Urinary 3-PBA geometric mean went from 0.292 to 0.778 ug/L between 1999-2000 and 2017-2018 (2.67x), but the share below the limit of detection fell from 28.8% to 3.6% over the same period, which moves a geometric mean on its own. Checked against percentiles that sit far above the detection limit, the trend holds: p75 2.19x and p95 2.31x. The geometric mean's 2.67x is steeper than both, and that difference is the detection limit improving, so the percentiles must be reported alongside it.
3-PBA is shared by several pyrethroids and is also an environmental breakdown product, so it is not the concentration of any one parent compound. The geometric mean is computed here rather than published, ignores strata and sampling units, and carries no confidence interval.

Two different absences were being reported as one, and separating them changes what the Discussion may claim. Layer 53 asked for interactions using interaction-metric vocabulary - synergism ratio, combination index, isobologram - or cytochrome isoform names. Pharmacokinetic papers report AUC, half-life and bioavailability in ordinary prose and name no isoform, so they could not be retrieved by construction. The absence of cross-domain measurement between this project's own two arms is real and survives three well-aimed queries that returned nothing usable; the apparent absence of any mammalian PBO-pharmaceutical interaction was an artefact of the search vocabulary.
This claim records a search failure of this project's own. The discussion must distinguish 'nobody measured it' from 'we did not search with that vocabulary'; writing the second as the first is false.

![F2: Collected records by stage and distinct entity counts](report/figures/F2_collected_volume.png)

F2. Collected records by stage and distinct entity counts.
The figure is read in the sentences above (F2).

## 2.1 What each database was asked

A database's zero is that database's zero, not the substance's. For 12 facts this project relies on, at least one database was queried and returned nothing while another returned rows. The clearest is piperonyl butoxide inhibiting a human CYP: CTD, the FDA DDI table and the openFDA label all return nothing, while ChEMBL and BindingDB both hold measured values.
This is **why** database diversity is needed: not to raise a count, but so that one source's silence is not read as the substance's silence.

EFSA and WHO were never queried as databases. The 25 authority-document rows were retrieved through Europe PMC and PubMed, and EFSA and WHO are their issuing bodies. The evidence table now carries source_db and issuing_body as separate fields.
Attributing a source wrongly degrades data quality under the assignment's own rule. Do not list an organisation among the databases if it was never queried.

Ten further external databases were queried and returned substance-matched rows that the report rests no claim on: DDInter 334 interaction pairs, TWOSIDES all 32 depressants matched, SIDER 4.1 640 label side-effect rows, SigCom LINCS 32 depressants carrying signatures, NCBI GEO 32 depressants, ClinicalTrials.gov 5,397 registrations over 29 of the 32 depressants and 570 multi-substance trials, WHO ATC through RxNav 38 class assignments over all 32, UniProt 103 reviewed human proteins, the Human Protein Atlas 44 genes with consensus tissue RNA, and PDBe 464 experimental structures. Every one of them describes the drug arm, and not one records the two arms together: the 184 multi-substance trials cross benzodiazepine and opioid, and no insecticide appears in any of them.
These ten carry no evidence into the evidence table: the 20 external databases and 40 access routes are the count of databases that do carry it, and these ten are not among them. A registration, an annotation and a solved structure are not measurements, and a count matched by name or by search term is a bound rather than a total. SIDER 4.1 is the 2015 distribution, so it predates the 2016 opioid-benzodiazepine boxed warning.

The records come from 20 external databases, reached through 40 different access routes, because several were queried through more than one endpoint.
**The count of databases and the count of access routes are not interchangeable, and a layer computed in this project is not a database.** The evidence table holds 44 distinct source_db strings: 40 of them are external access routes and 4 are derived layers computed here. T1 lists 22 data sources across 45 routes, which is those same 20 external databases on 40 routes, plus this project's derived layer on 4 and the chemical list the course supplied on 1. The report writes 20 and 40. Writing 22 and 44 counts our own derivation and a file the course supplied as databases, and writing 44 as a count of databases inflates the claim further. openFDA is three of the 20 and not one, because T1 splits it into FAERS, the veterinary adverse-event endpoint and the drug labels.

![F3: Substance coverage per source database, by side](report/figures/F3_coverage_by_database.png)

F3. Substance coverage per source database, by side.
The figure is read in the sentences above (F3).

**T1: Source databases, what each was asked and what each contributed**

T1 gives the rows this section reads.

## 2.2 How the sources were joined

Every join between data types is made on an identifier, never on name similarity: substances enter from the INCB list and reach each source through the identifier that source indexes, an InChIKey for a structure, a UniProt accession for a protein and an HGNC symbol for a gene. The evidence table therefore separates two kinds of edge, the ones a database recorded and the ones this analysis proposed by placing two records side by side.
**Do not write an edge this analysis proposed as though a database had recorded it.** Almost every cross-domain link in this study is a proposal: no database records a CNS depressant together with an insecticide ingredient.

![F4: Identifiers used for each join between data types](report/figures/F4_identifier_link_map.png)

F4. Identifiers used for each join between data types.
The figure is read in the sentences above (F4).

## 2.3 What came back

The project collected 258 files holding 902,287 rows, which were reduced to an evidence table of 68,530 records across 42 relation types. 58,983 of those records are usable; the rest carry an explicit exclusion reason, so the difference between the two counts is accounted for rather than lost.
A row is one database's assertion, not one independent fact. A large row count means a large amount of material, not strong evidence.

The two FDA tables were transcribed by hand, and 6 of 6 guards placed on that transcription report ok. Each guard pins a row count or a section tally that would change if the transcription were edited.
**These guards detect a change to the transcription; they do not establish that the first transcription was right.** No independent second transcription was made.

03_faers_pair_counts.csv was excluded because every one of its count columns sums to zero. The file is an artefact of an interrupted run: the counts were never written.
Data that failed a check is excluded data, not deleted data. The exclusion reason belongs in the body text.

In the same file the count columns sum to zero while 45 reporting-odds-ratio columns still carry values, so the ratios were computed before the counts were lost and cannot be reconciled with them.
Data that failed a check is excluded data, not deleted data. The exclusion reason belongs in the body text.

Its reporting odds ratios are out of any usable range, with a median of 107144.9, which is what a ratio becomes when its denominator is zero.
Data that failed a check is excluded data, not deleted data. The exclusion reason belongs in the body text.

In 44_insecticide_ctd.csv the gene column is misaligned in 465 of 637 values, carrying embedded quotes, foreign identifier prefixes or sentence fragments instead of gene symbols, so the column is not read as genes.
Data that failed a check is excluded data, not deleted data. The exclusion reason belongs in the body text.

44_insecticide_ice_endpoints.csv was excluded because it holds no rows: the query returned nothing, and an empty answer is recorded rather than dropped.
Data that failed a check is excluded data, not deleted data. The exclusion reason belongs in the body text.

![F5: Record counts per source database by relation type, and by evidence grade](report/figures/F5_db_relation_histogram.png)

F5. Record counts per source database by relation type, and by evidence grade.
The figure is read in the sentences above (F5).

**T2: Verification checks and their outcomes**

T2 gives the rows this section reads.

## 3.1 The analysis pipeline

26 of the 32 scheduled CNS depressants have at least one gene recorded against them in the evidence table.
This value is a tally of pairs and genes, not a measurement of a combined effect.

13 of the 15 household insecticide ingredients have at least one gene recorded against them.
This value is a tally of pairs and genes, not a measurement of a combined effect.

Restricting the 480 cross pairs to those with a gene on both sides leaves 338 pairs, which is the grid every cross-domain result below is computed on.
This value is a tally of pairs and genes, not a measurement of a combined effect.

247 of those pairs share at least one gene that is in the neurotoxicity reference set.
This value is a tally of pairs and genes, not a measurement of a combined effect.

Structural comparison is Tanimoto similarity over Morgan fingerprints of radius 2 folded to 2048 bits, computed with RDKit from the isomeric SMILES of both arms.
**The fingerprint settings change the answer.** A different radius or bit length gives the same two molecules a different similarity, so these values are comparable only under this setting. Structural similarity is also not similarity of action: a fingerprint match means overlapping substructures, nothing more.

![F6: Shared genes per cross pair across the grid](report/figures/F6_cross_grid.png)

F6. Shared genes per cross pair across the grid.
The figure is read in the sentences above (F6).

## 3.2 The null model

Of the 120 rows in the negative control, 8 are the test arm itself (our_pair_target_reaction). Only the 80 unrelated-partner rows test whether the excess is specific to the combination; the 32 unrelated-reaction rows chose nausea, headache, rash and diarrhoea, which serious-case reports rarely record at all, so that arm measures severity rather than specificity.
Even where the paired comparison holds, it cannot separate synergy from one case duplicated across the manufacturers of CNS depressants.

Bliss independence cannot be computed from these data. It needs the dose-response slope, and ICE reports AC50, ACC, BMD and curve top but no slope. Assuming a Hill slope between 1 and 3 moves the predicted combined effect across a spread of 0.22 to 0.36 of normalised effect, which is larger than the effect being predicted, in every pair examined. Concentration addition requires no slope, which is why it is the null model these data support rather than a preference.
The Bliss figures here are **a sensitivity analysis built on an assumption**, not a result. State them only as the size of that assumption effect on the prediction, never as a measurement.

EPA, WHO/IPCS and EFSA all name dose addition as the default for mixtures, which is the null model this project uses. EPA's OPP guidance of 14 January 2002, cited as (EPA, guidance_on_common_mechanism), calls it 'an Agency default assumption'; WHO/IPCS Harmonization Project Document No. 7, cited as (WHO, IPCS Harmonization Project Document No. 7), assumes it at tier 1 absent evidence of interaction; EFSA Journal 2019;17(3):5634 (EFSA, PMID 32626259) recommends it 'as a pragmatic and precautious default assumption, unless there are indications that the alternative concept of response addition is more appropriate'. This supplies the grounding that the project previously argued only from what its data could compute.
Quote verbatim and give the document identifier with it. Each row's limitation records that nothing beyond whitespace normalisation was changed.

On EPA's and WHO's own similarity criterion, this project's pair points to the other model. WHO/IPCS states that 'Simple dissimilar action is assumed when chemicals cause a common health effect, but by a different toxic MOA', treated as 'biologically and statistically independent events', which selects response addition; EPA's 2002 guidance says the same. Diazepam acts at GABA-A and pyrethroids at the voltage-gated sodium channel. The model those criteria select is exactly the one this project showed cannot be computed from its data, because ICE reports no dose-response slope. The tension is real and the report carries it rather than hiding it.
Without this claim the choice of null model looks uncritical. Always state it together with EFSA's relaxation criteria.

The direction recorded for each literature row was taken from the retrieved text by pattern matching, and a hand audit showed that matching cannot tell a paper's hypothesis from its result. Of the ten rows whose stored evidence sentence contained a hypothesis verb and no result verb, three were refuted outright and one had no supporting sentence at all, while five were confirmed and one held only with a qualifier. The refuted rows had recorded the opposite of what the paper concluded, in one case reading a study's background note about rodents as its own human result. The audit covered ten of the hundred and nine rows that carry a direction; the remaining ninety-nine are unverified.
Of the 99 unaudited rows nothing is established beyond their supporting sentence carrying a result verb.

Pair validation removed 99 candidate rows whose two substances were only co-mentioned in one abstract rather than tested together. The largest was a 10-fold synergism ratio read as piperonyl butoxide with phenobarbital, which is in fact piperonyl butoxide potentiating a bicycloorthocarboxylate convulsant.
Dropped rows were kept with their reason rather than deleted. Two names appearing in one abstract does not mean the combination was tested.

The verdict on the benzodiazepine effect changes with the null model chosen. Across the 4 null models tested, 2 reach p < 0.05 and 1 reverses direction outright.
The analyst chose the baseline, not the data. That the results diverge is itself the result. The row count (8) is not the model count (4).

**T3: Null models, their requirements and their computability here**

T3 gives the rows this section reads.

## 4.1 Reported co-occurrence

No single database removal destroys the cross-domain result: with each contributing database dropped in turn, pairs sharing a neuro gene fall from the baseline but never to zero. That is the strongest defence of the multi-database design.
But **the ranking is not robust.** Dropping ChEMBL changes which pair ranks first and lowers the maximum overlap from 48 to 14. That convergence exists and which pair leads it are separate claims, and the body text needs this caveat wherever it names the leading pair.

openFDA's veterinary adverse-event endpoint supplies the insecticide arm with outcome data it did not previously have anywhere: 3314 reports naming at least one of the 15 ingredients, in Dog 3020, Cat 207, Cattle 77, of which 159 ended in death or euthanasia, and 158 report two or more ingredients co-formulated in the same product.
These are spontaneous reports with no exposure denominator. A proportion here is a proportion of reports, not an incidence or a risk. The species is not human.

Reports naming two or more ingredients end in death or euthanasia more often than single-ingredient reports (10.8% of 204 versus 4.4% of 3110, 2.45x), and the direction holds in every species with enough reports to compare.
**Do not use this figure as evidence of mixture toxicity.** The two groups are different products, not one product with an ingredient added. Ingredient count is entangled with formulation, concentration and route, and there is no denominator. The negative claim below contradicts this figure directly.

The severity gradient does not survive a controlled comparison. Holding the base active constant and splitting on the presence of piperonyl butoxide, a synergist with no insecticidal activity of its own, the answer reverses between actives: 3 contrasts put PBO worse and 3 do not. The one contrast that reaches significance across all species, permethrin alone 5.6% versus permethrin plus PBO 18.8%, collapses when species is fixed: among dogs there were 0 deaths in 20 permethrin-plus-PBO reports.
When the answer reverses from one base ingredient to the next, the effect is not consistent. This is not proof that no synergy exists; it means none is visible in this data.

## 4.2 Where the two arms meet

The two arms together reach 885 distinct gene symbols.
This value is a tally of pairs and genes, not a measurement of a combined effect.

The neurotoxicity and nervous-system reference set against which those symbols are checked holds 3,305 genes.
This value is a tally of pairs and genes, not a measurement of a combined effect.

225 pathways are annotated on both arms.
This value is a tally of pairs and genes, not a measurement of a combined effect.

TEMAZEPAM and Permethrin share 48 neuro-reference genes, permutation q = 0.0019, the highest of 338 drug x insecticide pairs.
A shared target is not a combined effect. No database records these two substances together, so the link is entirely the analyst's proposal.

The cholinergic bridge is not supported by measurement. Across the four TOX21 acetylcholinesterase antagonist assays, 19 substances were screened and none was called active, on either arm. This is consistent with the chemistry: the ingredient list contains pyrethroids, which act on the voltage-gated sodium channel, and no organophosphate or carbamate.
This is a well-tested negative. It narrows the mechanism onto the sodium channel and GABA axis. 'An assay exists' and 'the substance is active' are different statements.

The two arms do not converge at the target level, and the gene families that define each arm's mechanism are the ones that do not overlap. GABA-A receptor subunits appear 16 times in the drug arm, 0 times in the insecticide arm, and in none of the shared sets. Voltage-gated sodium channels appear 8 times in the insecticide arm against 1 in the drug arm, and exactly one member, SCN3A, reaches a shared set. The overlap that layer 49 counted sits elsewhere.
Writing that sodium channels are also at zero, while leaving out the one SCN3A entry, is an overstatement. And a gene family being absent from an arm means the retrieved records do not mention it, not that no interaction exists.

The shared genes look like screening-panel content rather than shared biology. The 110 genes layer 49 counts as shared are aminergic GPCRs, nuclear receptors and CYPs - the composition of a commercial off-target safety-pharmacology panel - and the databases that supply them are the same on both arms (ChEMBL, PubChem BioAssay). This is the same direction as the composition-conditioned enrichment of 1.295x, which is close to 1.
The same database appearing on both arms is **consistent with** a shared panel but does not establish that the same assay was run. State also that this counts rows, not genes.

The two arms do not converge at the structural level either. Across the 480 cross-domain pairs the Morgan fingerprint Tanimoto similarity has median 0.102 and maximum 0.215, and not one pair reaches 0.4; within the drug arm the maximum is 0.768 and within the insecticide arm 1.000. Every functional group tested is exclusive to one arm except halogen.
Low structural similarity does not establish that targets are not shared. The two arms of this project are joined by gene symbols, not by structure.

Restating claim 2 rather than strengthening it is what the evidence supports. The two arms share neither target genes nor structure, so the convergence this project reports is convergence at the level of the adverse outcome: two substances that meet nowhere in their chemistry or their annotated targets are nonetheless active on the same measured endpoint. That is precisely the situation concentration addition assumes, and the one EFSA names when it recommends dose addition for substances eliciting the same adverse effect by different modes of action. The mixture claim therefore does not need target convergence, and must not be written as if it had it.
This claim does not weaken the convergence argument; it puts it in its proper place. Writing simply that genes converge is answered at once by the 1.295-fold composition correction and by zero shared GABA receptor subunits.

The gene families that define each arm's own mechanism are the ones that do not overlap: GABA-A receptor subunits, 16 against 0 with 0 shared; voltage-gated sodium channel alpha and beta subunits, 1 against 8 with 1 shared; nicotinic acetylcholine receptor subunits, 1 against 1 with 1 shared.
A gene family being absent from an arm means **the retrieved records do not mention it**, not that the arm has nothing to do with that family. Writing that a family with one shared member is at zero is an overstatement.

![F7: Structural similarity by pair type, and gene-family membership by side](report/figures/F7_convergence_level.png)

F7. Structural similarity by pair type, and gene-family membership by side.
The figure is read in the sentences above (F7).

![F8: Target-set overlap between depressant classes, and records per target](report/figures/F8_neuro_targets.png)

F8. Target-set overlap between depressant classes, and records per target.
The figure is read in the sentences above (F8).

## 4.3 The cytochrome bridge

The cytochrome bridge, which pairs a drug recorded as a substrate with an insecticide recorded against the same isoform, holds 437 rows.
This value is a tally of pairs and genes, not a measurement of a combined effect.

102 of those rows place a recorded inhibitor opposite a recorded substrate, the configuration in which a pharmacokinetic interaction is expected.
This value is a tally of pairs and genes, not a measurement of a combined effect.

In 78 human-record rows covering 45 drug x insecticide pairs, a pyrethroid is curated as decreasing the activity of a CYP isoform for which the drug is a labelled substrate.
The drug-side role is drawn from label sentences and the insecticide-side direction is what CTD records. This is an arrangement of two observations, not a measurement of interaction, and it contains a widening in which a CYP3A label was matched to CYP3A4.

BindingDB holds a measured inhibition constant for piperonyl butoxide against human CYP3A4: IC50 = 3000 nM, matched on an exact InChIKey, in 2 deposited records (DOI:10.7270/Q22806DV, DOI:10.7270/Q2GF0S8J).
This is an in vitro enzyme inhibition concentration. It says nothing about whether a person reaches that concentration at real exposure. Without an exposure estimate it must not be read as the size of an interaction.

The measured CYP3A4 inhibition by piperonyl butoxide meets 9 grid drugs whose labels record them as CYP3A substrates (alprazolam, buprenorphine, fentanyl, hydrocodone, methadone, oxycodone, pethidine, triazolam, zolpidem). Inhibitor and substrate are both present, which is the configuration under which competition for the enzyme is plausible.
This is an arrangement in which the analyst placed two observations side by side. No source measured the result of giving these two substances together. It is plausibility, not a measurement of interaction, and there is no exposure estimate.

Piperonyl butoxide is formulated as a synergist precisely to inhibit cytochrome P450, yet none of its 20 curated rows in the bridge records inhibition; the curated direction is induction. The record is reported as it stands rather than as the formulation purpose would predict.
This record runs against expectation. Do not drop it from the body text.

Of the 32 scheduled CNS depressants in the grid, 11 have at least one measured human AUC ratio that survives a row-by-row audit against its own source sentence. The retrieved set was 48 AUC-ratio rows; 6 were wrong (a Cmax read as an AUC, a 90% confidence interval bound read as a point estimate, two metabolite AUCs read as the parent drug's, a 42-hour plasma concentration read as an AUC) and 3 need a qualifier (two censored bounds, one change the source itself calls non-significant). The remaining 20 grid drugs carry no AUC ratio in any retrieved label or abstract.
This range is the extract as it stood before review, so it still carries pethidine, whose figure is for a metabolite. Only the reviewed values carry a citation.

This layer does not measure any insecticide interaction. Every perpetrator in it is a clinical drug or a food (ritonavir, voriconazole, clarithromycin, grapefruit juice, St John's wort), so the AUC ratios say how far each grid drug's exposure moves when its CYP route is blocked, and nothing about pyrethroids or PBO. They bound the drug arm's susceptibility; they are not evidence of cross-domain synergy.
Carrying this figure over as evidence of mixture toxicity says something the data does not.

Piperonyl butoxide's measured inhibitory potency against human CYP3A4 (median IC50 3,000 nM) places it 10.0 of 21 ranked inhibitors, between nefazodone and clarithromycin, inside the potency range spanned by drugs that FDA classifies as moderate-to-strong clinical CYP3A inhibitors. This is a rank of enzyme-level potency and not a risk statement: human exposure to PBO from household insecticide products is uncharacterised in this project and in every source retrieved, and without a concentration there is no prediction.
Read the ordering only. Converting an IC50 into an AUC ratio needs the unbound concentration at the liver inlet, the victim drug's fraction metabolised by CYP3A, and the inhibition mechanism; PBO has none of the three.

PBO's four CYP3A4 records are all exactly 3,000 nM, and they are not four independent measurements. The two ChEMBL records come from US-9138393-B2 and US-9144538-B2, two 2015 cosmetic-composition patents of one family screening compounds for CYP3A4 inhibition in retinoic-acid skin metabolism, and the two BindingDB records carry only BindingDB dataset DOIs with no primary citation. Four identical round numbers are a sign of one value re-deposited, not of corroboration, so the rank rests on a single screening measurement made for a cosmetics application.
Values that match exactly are usually one measurement deposited twice, so exact agreement here is not independent corroboration.

Two of the 32 grid drugs are themselves regulator-graded CYP perpetrators: clobazam = 2D6 weak inhibitor; phenobarbital = 3A moderate inducer. Phenobarbital's direction is the opposite of the mixture-potentiation story this project set out to test: as a moderate CYP3A inducer it would lower, not raise, the exposure of a co-administered CYP3A substrate.
These two rows were read through a web-reading tool after the regulator's site refused this project's client, so re-running the pipeline does not reproduce them.

The three primary FDA pages that define the strong/moderate/weak interaction bands return HTTP 404 to this repository's own urllib client. The refusals are recorded as access_blocked rather than circumvented, and the definitions were read from the same URLs with an agent web-reading tool, which every such row states in its retrieval_note. A re-run of this pipeline therefore will not reproduce those rows from fda.gov. This is a public regulator's site refusing automated clients, not a defect in this code.
The reason this cannot be reproduced lies with the data source, so it belongs in the discussion. Recording it as a fault in this project's code would be false.

The sentence 'PBO's CYP3A4 inhibition is relevant at human exposure levels' cannot be written, and the reason is a characterised absence rather than a shallow search. Of the 9 quantities that sentence needs, 3 are in hand: the in-vitro IC50, and human exposure as modelled external and systemic doses. Every quantity that would convert one into the other is missing from every retrieved source - no measured human plasma or blood PBO concentration, no plasma unbound fraction, no human pharmacokinetic or PBPK model. A dose in mg/kg/day and an IC50 in nM are not commensurable. Piperonyl butoxide has never been measured in NHANES at all.
A potency ordering is not a statement about exposure relevance. What is missing is the literature itself, not the search for it.

A regulator examined this project's own PBO mechanism and declined to quantify it for human health. EPA 738-R-06-004 (June 2006), cited as (EPA, EPA 738-R-06-004), states: 'In order for synergistic effects to be observed in humans, the synergist must be absorbed at levels sufficient to affect mixed function oxidase enzymes. It is unlikely that these levels would occur based on the registered uses of pyrethrins. Therefore, risk quantification related to pyrethrins toxicity considered only pyrethrins.' The same document does report increased mixture toxicity for aquatic organisms. The refusal is on exposure grounds, not mechanism grounds.
This project's in vitro potency ordering does not overturn that determination. Describing PBO as a clinically significant CYP3A4 inhibitor in humans would set aside a regulator's finding to the contrary.

There is a structural reason, drawn in the molecule rather than inferred from annotation, why piperonyl butoxide is the synergist in this grid. Of the 47 substances across both arms, exactly one carries the methylenedioxyphenyl (benzodioxole) ring that the literature names as the group forming a metabolite-intermediate complex with cytochrome P450 heme iron, and that substance is PBO. No drug in the grid carries it and no other insecticide ingredient does.
A functional group being drawn does not mean the function occurs. EPA reviewed this mechanism and decided not to quantify it at human exposure levels, in (EPA, EPA 738-R-06-004). This project holds no human exposure concentration for PBO. Structure explains a mechanism; it does not establish a risk.

The claim that piperonyl butoxide's synergism is an insect phenomenon does not survive a search in pharmacokinetic vocabulary. Asking Europe PMC for PBO together with half-life, AUC, bioavailability or clearance, and with words of co-administration, yields 4 papers carrying 7 sentences in which a pharmacokinetic parameter moves. Every one of those sentences was read by hand, and 4 of them state a measured result while 3 state a study aim, a piece of background or an implication and were therefore set aside. The surviving sentences show that piperonyl butoxide raises a co-administered drug's exposure in mammals, but the effect is neither uniform nor unconditional, and the report must carry the qualifications rather than a flat statement. In goats, relative bioavailability of parent drug and metabolite together rose more than three-fold, with no significance reported. In sheep, the area under the curve rose significantly, but only at piperonyl butoxide doses at or above 31 mg/kg; the sentence is silent about lower doses, and the inference that they were not significant is this project's, not the source's. In goats again, the area under the curve of the active metabolite rose with P < 0.05, while the parent drug's parameters are not reported at all, so that record says nothing either way about parent exposure. In mice, the partner drug's half-life and its brain concentration both rose, unquantified and without a stated significance - and that is the only record in this project in which a co-administered substance reaches higher concentration inside the central nervous system. No retrieved sentence reports a significant, dose-unconditional rise in parent-drug plasma exposure. The cytochrome inhibition that the structural analysis points to is therefore operative in mammals and not only in insects, which is the claim this layer supports; the shape of the effect is dose-dependent and, in the albendazole case, directed at the metabolite.
Most of these rows pair PBO with a drug outside this grid. The mechanism operates in mammals; no measurement places PBO together with any of this project's 32 CNS depressants, and reporting the two together overstates it. The values were measured by others and read from abstracts, and only the hand-checked rows carry a citation: species, parent compound against metabolite, whether a dose threshold applies and whether significance is stated all vary row by row. An independent review caught this claim describing a mouse result as a rat result.

Cytochrome P450 is the one gene family both arms occupy: 11 members are recorded for the drug arm, 24 for the insecticide arm, and 10 are shared.
**Sharing a gene means both arms engage the same molecule; it is not a measurement that the two substances interact.** And this counts what the retrieved records state, so the fact that one arm is measured far more than the other is carried through untouched.

![F9: Records per cytochrome isoform, and per drug by species](report/figures/F9_cyp_bridge.png)

F9. Records per cytochrome isoform, and per drug by species.
The figure is read in the sentences above (F9).

![F10: Piperonyl butoxide with the benzodioxole group highlighted, against two CYP3A substrates](report/figures/F10_pbo_structure.png)

F10. Piperonyl butoxide with the benzodioxole group highlighted, against two CYP3A substrates.
The figure is read in the sentences above (F10).

## 4.4 The named combination

The docking procedure failed its own validation, so no pose geometry it produced can be trusted. Midazolam was rebuilt from SMILES and redocked into PDB 5TE8, the crystal structure in which midazolam itself is bound, and none of the 9 poses reproduced the crystal pose: the closest was 3.54 A and the CNN-rescored top pose was 5.39 A, against the 2.0 A convention. CNN rescoring moved the top-ranked pose further from the crystal pose, not closer. This is the behaviour expected of a large, promiscuous active site, and it means this layer cannot state where or how any ligand sits.
Using the two claims below without this one is an overstatement. Do not publish a rendered three-dimensional pose, and do not give per-residue distances. Showing the **count** of shared residues is allowed: that is a tally, not a claim about geometry, and it is what F11's second panel shows.

Read across poses rather than from any one of them, the docking orients PBO the way the published mechanism requires. In 8 of 9 poses the atom closest to the heme iron belongs to the methylenedioxyphenyl (benzodioxole) group, at a median 3.41 A, although PBO also carries butoxy and ethoxy tails, a propyl group and a plain aromatic ring that could have faced the iron instead. The crystal midazolam sits 3.39 A from the same iron. The group the docking selects is the one the 1976 mechanism names as forming the metabolite-intermediate complex with heme iron.
This is a consistent orientation, not a measurement that binding occurs. The distances come from a prediction too, so do not argue them to the decimal. Keep this in the same paragraph as the validation-failure claim above.

PBO is placed in the sub-pocket the crystal midazolam occupies. Of the 10 CYP3A4 residues within 4 A of the crystal midazolam, 6 are also within 4 A of the best-scoring PBO pose (ALA305, ALA370, ARG105, GLY481, LEU216, THR309). ALA305 and THR309 lie on the I-helix that forms the catalytic groove over the heme, so the overlap is not confined to the mouth of the cavity. The docking scores also order the two ligands the way the measurements do, PBO weaker than midazolam, which is a consistency check on n = 2 and nothing more.
The CYP3A4 active site is large and accommodates several ligands, so 'both enter the same pocket' is on its own a weak claim. Give the residue count, and state alongside it that the pose may be wrong. The measured co-binding is in 50_bindingdb_affinity.csv, and that is the stronger argument.

![F11: Distance to the heme iron per docked pose, and contact-residue overlap with the crystal pose](report/figures/F11_docking_cyp3a4.png)

F11. Distance to the heme iron per docked pose, and contact-residue overlap with the crystal pose.
The figure is read in the sentences above (F11).

![F12: Substance-pathway links per side, and nervous-system share of shared key events](report/figures/F12_aop_links.png)

F12. Substance-pathway links per side, and nervous-system share of shared key events.
The figure is read in the sentences above (F12).

**T4: Evidence for and against the named combination**

T4 gives the rows this section reads.

## 4.5 Measured neuroactivity

The quantitative mixture prediction cannot be widened beyond diazepam. Re-deriving the pairs from the entire invitroDB endpoint space, rather than the neurotoxicity subset, reproduces the existing set exactly (25 pairs, intersection 25, none added, none lost). Of the 32 scheduled drugs, 15 were never tested in any screening assay, 4 were screened and never called active, 12 are active but fail a guard or are active only outside neurotoxicity endpoints, and 1 is usable.
The strength of this claim is that two independent routes returned the same 25 pairs. Do not write that more would appear with further searching: the whole space was examined.

The bottleneck is the assay battery, not the retrieval. Only 2 of the 32 drugs were ever placed on the multi-electrode-array developmental neurotoxicity battery that the mixture prediction uses: diazepam (19 assays, 5 active) and phenobarbital (19 assays, 0 active, 16 inactive, 3 flagged). Phenobarbital is a tested-and-inactive result in the exact assay the prediction runs on, which is a different and stronger statement than an absence.
'Tested and inactive' and 'never tested' are different findings and are held apart here. Phenobarbital was set aside by a cytochrome assay, not by an MEA result.

Not one of the 117 drug-arm rows with an activity concentration anywhere in invitroDB carries a MEASURED cytotoxicity point of departure: 90 are a median estimate, 24 are an inactive call and 3 are blank, and 0 is an AC50. The insecticide arm has 49 clean verdicts. The guard that separates activity from cytotoxicity is therefore permanently pinned at the lower evidence grade on the drug side, so every mixture number this project reports rests on a drug-side cytotoxicity judgement that is estimated, never measured.
This is a property of the data rather than a failure of this project's code, and it qualifies every number drawn from the MEA layer.

Concentration addition is computable for 159 further pairs across 12 drugs, and none of them is reported as a mixture result. The 15 assays that pass the guards on both arms but are not neurotoxicity endpoints are nuclear-receptor, xenobiotic-metabolism and DNA-damage assays; summing toxic units there predicts a threshold effect on those domains, which is a different claim from this project's neurodevelopmental one. The rows are kept with that warning on each, so the choice is auditable rather than invisible.
Inflating 25 pairs into 159 by substituting a different question is the easiest overstatement to make with this file. Cite it only to show breadth.

ICE holds activity-threshold concentrations (ACC, in uM) for both arms on 5 shared CCTE Shafer MEA developmental-neurotoxicity endpoints, measured in the same assay and the same units: diazepam on the drug side and 6 insecticide ingredients.
An activity concentration cutoff is the assay's threshold for calling a substance active, not a human exposure concentration. The system is primary rat cortical culture, not an adult person.

Across 25 drug x insecticide x endpoint combinations the concentration-addition prediction ranges from 1.079 to 20.86 uM of combined threshold, the lowest being diazepam + Bifenthrin on CCTE_Shafer_MEA_dev_per_network_spike_spike_percent. The two sides are measured within about two orders of magnitude of each other on the same assay: the insecticide-over-diazepam potency ratio spans 0.171 to 23.22, so neither side is uniformly the more potent one. THE TOXIC-UNIT SUM IN THIS FILE IS NOT A RESULT: it is 1.0 in every row because each component is placed at half its own threshold, and 0.5 + 0.5 = 1.0 for any pair of numbers.
**This is a prediction, not a measurement.** No experiment placed these two substances in the same dish. Additivity is the null model, so the figure is **not** evidence of synergy; it states that a mixture effect follows even without synergy. Maximum-effect heights differ by up to 56.4 percentage points, so do not extrapolate above threshold level.

The cytotoxicity guard removes more than it keeps: of 597 potency rows, 413 are excluded, including 54 where cytotoxicity precedes the reported neuro activity and 61 that ICE itself flags as failing chemical QC.
Every exclusion carries a recorded reason; no row was dropped silently.

Only one of the 32 scheduled drugs (diazepam) has a usable MEA threshold, so this quantitative result covers 25 pairs built on a single drug, not the full grid.
Without this limitation the sentence reads as a statement about the whole grid. It concerns one drug.

![F13: Activity threshold concentrations per insecticide against the depressant range, and potency ratios](report/figures/F13_concentration_addition.png)

F13. Activity threshold concentrations per insecticide against the depressant range, and potency ratios.
The figure is read in the sentences above (F13).

## 4.6 The cross-domain absence

The reporting-independence screen, which applies the Bliss formula to co-reporting frequencies rather than to a dose-response curve, leaves 378 pair-by-reaction rows at Benjamini-Hochberg 5%, but what the screen ranks is rarity, not interaction: fold over independence falls as a pair accumulates reports (Spearman rho = -0.773, p = 2e-76), the surviving rows have a median of 606 pair reports against 2,691 across all 3303 rows tested, and the two combinations the FDA gave a boxed warning in 2016 score below independence and are not candidates.
This is the length of a list ordered by rarity, not a count of interactions, and the top of that list collapsed under duplicate reporting.

The two highest-scoring clobazam pairs are not independent of each other. Fingerprinting reports by (reporter country, age, sex), clobazam with hydromorphone has 64 reports naming respiratory depression but only 3 distinct fingerprints, 57 of them CA|11|1; clobazam with methadone has 78 reports and 3 fingerprints, 69 of them CA|11|1. The two pairs share their dominant fingerprint, so the second is not a replication of the first.
Fingerprint grouping is an approximation. Different patients of the same age and sex can be grouped as one case, and that direction is conservative, since it undercounts cases.

After the duplicate-case, within-pair-rank and time-stability gates, 4 of 645 screened rows survive.
Fingerprint grouping is an approximation and a conservative one. Co-reporting in FAERS is still not co-administration.

Even after the pharmacokinetic search, not one retrieved sentence pairs piperonyl butoxide or a pyrethroid with any of this project's 32 scheduled CNS depressants. The partners are anthelmintics, diuretics and other pharmaceuticals outside the grid. The cross-domain gap this project set out to measure is therefore not closed by this layer, and the report must say so rather than letting mammalian evidence for the mechanism stand in for evidence about these substances.
This claim counts absences, so it rests on the grid names matching. An earlier suffix pattern missed 22 of the 32 substances; the 32 are now matched by name directly.

The queries behind this layer are recorded verbatim because the vocabulary is the finding. 6 queries were run, reporting 5,007 hits in total, of which the 40 highest-ranked per query were retrieved and read; ranking is Europe PMC's relevance order, not citation count. A further 6 papers were fetched by identifier because they were already known, and those are marked `targeted_by_pmid` so that they are not mistaken for what the queries found. No query contains an interaction-metric term, which is what separates this layer from layer 53.
hit_count is the total Europe PMC reported; retrieved is the number actually fetched and read. Treating them as the same thing claims papers as read that were never read.

Measured interaction values exist in the literature, but they were measured by others, not here. Of 1539 screened records, 140 rows carry a reported interaction, 50 carry a number, and 29 have all four arms (each substance alone, the combination, and a null model) confirmed from the retrieved text.
This project measured none of these values. Where one paper reports several systems, which value belongs to which pairing was decided by **proximity** in the text, and proximity is not truth. Read metric_value_context before citing.

For a pair inside this project's own 32-substance grid, measured synergy does exist in the literature: midazolam with morphine, rat, isobologram, all four arms present, interaction coefficient 3.70 on the hypnotic endpoint (p<0.0001). The sedative endpoint in the same paper gives 1.56 at p>0.05 and is recorded as a non-significant trend, not as synergy.
The species is rat and the endpoint is sedation and sleep, neither human nor respiratory. What makes it valuable is that both substances are in this project's grid, not that this project measured it.

Across the whole literature layer exactly one row pairs a substance from the insecticide list with one from the scheduled-drug list: deltamethrin with chlordiazepoxide in the rat (Crofton et al., 1987), PMID 2826762, in J Pharmacol Exp Ther 1987. That row does not report additivity. The paper's result sentence reads "Results from the interaction studies indicate dose-addition of the effects of picrotoxin and deltamethrin on motor activity and the ASR. Additivity of dose was not seen with any other combination", and chlordiazepoxide is one of those other combinations. The combination that was additive, deltamethrin with picrotoxin, falls outside this project's grid, because picrotoxin is a GABA-A channel blocker and a convulsant rather than a scheduled CNS depressant. So on the pesticide-pharmaceutical axis this project has no measured interaction at all: not a synergy, and not an additivity either.
This row was first recorded as additivity and propped up the concentration-addition argument, but the stored evidence proved to be the abstract's design sentence. So no sentence may say the only mammalian measurement supports the null model, and none may reverse it into synergy measured: the abstract reports only that the result was not additive and gives no direction. Chlordiazepoxide had no effect on acoustic startle response, so the four arms do not stand at that endpoint.

The 37 veterinary reports naming both a CNS depressant and an insecticide are not evidence of co-exposure toxicity. None is co-formulated; all are separate products, and the most frequent pairings involve phenobarbital, diazepam and midazolam, which are the standard veterinary treatment for pyrethroid-induced seizures.
This is confounding by indication: the CNS depressant is in the report because the poisoning was severe. It is the easiest place in this project to read causation backwards.

The disproportionality screen is a rarity detector, and this is shown on its own data rather than argued: of the 20 combinations with the highest fold over independence, 0 survive deduplication, and the highest surviving fold is 8.78x against a maximum of 50.4x before deduplication.
This is a conclusion within FAERS. It does not mean no synergy exists; it means none is visible in this data.

The clobazam respiratory-depression signal that this project once treated as its leading candidate does not survive. All 12 clobazam pairs fail; the largest, clobazam + hydromorphone at 50.4x, rests on about 14 distinct cases because only 12% of its reports are distinct, and respiratory depression sits at the 64th percentile of that pair's own reaction distribution, below reactions such as epidural lipomatosis and juvenile idiopathic arthritis that mark a single complex case rather than a drug effect.
What was taken for independent replication proved to be the same patient, so this row retires that claim rather than reviving it.

After four gates (at least 20 distinct cases, top decile of the pair's own reaction distribution, persistence across the 2016 boxed warning, and case-level significance) 4 combinations remain: buprenorphine + temazepam / DYSARTHRIA 8.78x; lorazepam + methadone / RESPIRATORY DEPRESSION 2.79x; methadone + midazolam / DELIRIUM 3.98x; oxycodone + pethidine / SEDATION 3.35x. These are candidates for follow-up, not demonstrations of synergy.
Confounding remains even in the 4 surviving signals. The median number of drugs per report is 10.0, 12.5, 29.0 and 38.0, and a third CNS depressant is co-reported in at least 56% of cases. Without four arms this cannot be called synergy.

Public combination-screening resources do not pair this project's substances with each other. Of the 47 study substances, 30 appear in none of the three resources that answered, 14 appear only as candidate assays that are not combination records, and 3 carry a real two-agent combination record; no retrieved combination pairs two study substances with each other.
DrugComb refused the connection, so it is recorded as **unknown**, not as zero. Writing that all four resources returned zero would require another attempt on another day.

The combination data that does exist is in the wrong domain: every retrieved result pairs one study substance with an outside compound (anticancer agents, an acaricide, a PARP inhibitor, cisplatin), and none uses a nervous-system endpoint.
This absence is not a fault in how the query was written: these resources were built for oncology drug pairs. Even so, 'none' means 'none found'.

![F14: Assay results and active share, all targets against shared targets](report/figures/F14_assay_bias.png)

F14. Assay results and active share, all targets against shared targets.
The figure is read in the sentences above (F14).

## 4.7 Individual differences

Reports about men mention the adverse outcome 2.30 times as often as reports about women (1.39% of 58,536 reports against 0.61% of 80,907). Reports that do not record sex mention it more often still, at 2.10%, so the covariate's own absence carries signal.
This is **a difference in reporting frequency, not in incidence.** Spontaneous reports have no denominator, so it must not be read as men experiencing the event more often. Prescribing pattern, reporting behaviour and indication are all mixed into it.

Patient covariates are missing often enough to bias any subgroup reading, and the missingness is not random: body weight is absent from 66% of reports, and the reports that omit it mention the outcome 2.28 times as often as those that record it. 3 of 4 covariates examined show the same pattern.
Informative missingness means **a complete-case analysis is biased.** It does not license the converse, that absence itself marks severity: a reporter may have written more about a severe case, or less.

All 20 psychiatric terms examined are reported disproportionately for the grid substances, led by Drug Abuse (ROR 24.2, 95% CI 23.7 to 24.7), Completed Suicide (ROR 16.7, 95% CI 16.4 to 17.1), Delirium (ROR 7.0, 95% CI 6.7 to 7.4). The 10 clinically unrelated control terms were chosen before the result was seen, and they bound how much of this is reporting practice rather than pharmacology: the control range reaches ROR 3.11.
**A reporting odds ratio is not a risk ratio.** It measures how often two things are written down together in spontaneous reports, and confounding by indication is carried through untouched: people treated for psychiatric illness receive these drugs more often, so part of the signal is the patient population rather than the drug. State alongside it that the negative controls are not zero.

Individual variation has a documented genetic basis on one arm of the pair and not the other: ClinPGx holds 1,699 annotations that name a gene, over 115 genes, for 18 of the 32 scheduled drugs, and none for any of the 15 insecticide ingredients.
The combined individual variability of a pair cannot be assembled from this layer. Insecticide ingredients carry no pharmacogenetic annotation by construction - they are not medicines, not because they have no variants. Do not read variation on one arm as variation of the pair. The raw extract holds 1,756 rows, of which 57 carry no gene symbol; the evidence table and T1 leave those out of the count.

The variation is documented mostly where the drug acts, not only where it is cleared: the most annotated gene is the receptor OPRM1 (250 annotations across 10 drugs), ahead of CYP2D6 (204) and ABCB1 (192). CYP3A4, the isoform the cytochrome bridge runs through, carries 89 annotations across 7 drugs.
A count of annotations is a count of published studies, not an effect size. Ranking genes by annotation volume ranks research attention. How much any variant changes the response is not in this number.

Graded evidence is rare, and exactly one graded annotation reaches the gene this report's mechanism runs through: 9 of the 1,699 annotations carry ClinPGx level 1A or 2A, and the only one of those on CYP3A4 is rs2242480 for Fentanyl, graded 2A for dosage.
Level of evidence is ClinPGx's own grading of the literature, not a regulatory determination - the collected file states this itself. The remaining 1,477 annotations carry no level, so an ungraded annotation must be read neither as absence of evidence nor as evidence.

The regulator's own list stops short of this report's mechanism. The FDA Table of Pharmacogenetic Associations carries 147 associations over 136 drugs. 4 of this grid's drugs appear in it, in 5 rows (Carisoprodol, Clobazam, Codeine, Diazepam), and the genes it names for them are CYP2C19 and CYP2D6 - not CYP3A4.
The regulator does not list a CYP3A4 pharmacogenetic association for these drugs. The individual-difference side of the cytochrome bridge therefore rests on ClinPGx's literature grading alone and must not be written as a regulatory finding. Absence from the list does not mean no association; it means the regulator did not judge one large enough to change therapeutic management.

The widest individual difference is by age: 4.25% of the 3,859 reports about the 0-17 band mention the adverse outcome, against 0.49% of the 11,794 reports about the 75+ band, a ratio of 8.6.
This is **a difference in reporting frequency, not in incidence.** Spontaneous reports have no denominator. The drugs prescribed, the people who report, and the indications all differ by age band: that reports about children mention respiratory depression more often may partly reflect reporting about children being more selective.

Specificity did not appear: 9 of the 10 clinically unrelated control terms are also reported disproportionately, their confidence intervals excluding one, so an odds ratio above one is on its own a property of the comparator rather than of psychiatric outcomes.
**This does not refute the psychiatric signal; it changes the comparator the signal must be read against.** Control terms rising too means reports about this grid are written up more fully than FAERS as a whole, which is why this project treats only the terms above the entire control range as specific. The ten control terms were chosen before the result was seen, but ten is a small number, and judging them clinically unrelated was the analyst's own call.

![F15: Reporting odds ratios by reaction, and outcome mention by patient covariate](report/figures/F15_psych_individual.png)

F15. Reporting odds ratios by reaction, and outcome mention by patient covariate.
The figure is read in the sentences above (F15).

**T5: Prediction model performance by feature set**

T5 gives the rows this section reads.

## 5 Discussion

Controlled-substance scheduling explains the narcotic arm's absence, and only that. Screening coverage is 2 of 11 INCB Yellow List narcotics against 15 of 21 Green List psychotropics (Fisher exact two-sided p = 0.0080, odds ratio 0.089); every invitroDB row the nine unscreened narcotics have is a QSAR prediction or a legacy in-vivo summary. It does NOT explain why diazepam alone reached the neurotoxicity battery: diazepam is Green List too, and eight other benzodiazepines that were screened never reached that battery either.
Scheduling does not account for the MEA gap: at n = 32 scheduling cannot be separated from a molecule's age and its commercial availability.

## 6 Conclusion


### References

Every entry below is cited in the body. `refs/bibliography.md` holds the full list of sources collected, including those no sentence of this report rests on.
## Authority and regulatory documents

Retrieved through Europe PMC and PubMed. EFSA and WHO are the publishers of these documents, not databases this project queried.

- **(EFSA, PMID 32626259)** EFSA Scientific Committee, More SJ, Bampidis V, Benford D, Bennekou SH, Bragard C, Halldorsson TI, Halldorsson TI, Hernández-Jerez AF, Koutsoumanis K, Naegeli H, Schlatter JR, Silano V, Nielsen SS, Sc. (2019). Guidance on harmonised methodologies for human health, animal health and ecological risk assessment of combined exposure to multiple chemicals. *EFSA journal. European Food Safety Authority*. PMID 32626259, DOI 10.2903/j.efsa.2019.5634.
- **(EFSA, PMID 32626428)** European Food Safety Authority (EFSA), Crivellente F, Hart A, Hernandez-Jerez AF, Hougaard Bennekou S, Pedersen R, Terron A, Wolterink G, Mohimont L. (2019). Establishment of cumulative assessment groups of pesticides for their effects on the nervous system. *EFSA journal. European Food Safety Authority*. PMID 32626428, DOI 10.2903/j.efsa.2019.5800.

## Audited and overturned (not evidence)

These rows were audited and overturned: the hand audit found the stored interpretation `refuted` or `unsupported` by the paper's own result sentence. The report rests on none of them as evidence. They are listed only because the report discusses the overturning, and a claim about a paper has to name the paper. The audit record is in `data/53b_interpretation_audit.csv`.

- **(Crofton et al., 1987)** Crofton KM, Reiter LW. (1987). Pyrethroid insecticides and the gamma-aminobutyric acidA receptor complex: motor activity and the acoustic startle response in the rat. *The Journal of pharmacology and experimental therapeutics*. PMID 2826762, DOI 10.1016/s0022-3565(25)39315-8.

## Regulatory and guidance documents

Documents collected in `data/65_regulatory_documents.csv`. The author is the issuing body recorded in that file, and the identifier is the document number the issuer printed on it.

- **(EPA, guidance_on_common_mechanism)** US EPA (Office of Pesticide Programs). (2002). Guidance on Cumulative Risk Assessment of Pesticide Chemicals That Have a Common Mechanism of Toxicity. *EPA website (www.epa.gov)*. OPP cumulative risk guidance, January 14, 2002. https://www.epa.gov/sites/default/files/2015-07/documents/guidance_on_common_mechanism.pdf.
- **(EPA, EPA 738-R-06-004)** US EPA (Special Review and Reregistration Division). (2006). Reregistration Eligibility Decision for Pyrethrins. *EPA pesticide chemical search (www3.epa.gov)*. EPA 738-R-06-004, List B, Case No. 2580. https://www3.epa.gov/pesticides/chem_search/reg_actions/reregistration/red_PC-069001_7-Jun-06.pdf.
- **(WHO, IPCS Harmonization Project Document No. 7)** WHO/IPCS (with ILO and UNEP). (2009). Assessment of Combined Exposures to Multiple Chemicals: Report of a WHO/IPCS International Workshop on Aggregate/Cumulative Risk Assessment. *IPCS INCHEM (inchem.org)*. IPCS Harmonization Project Document No. 7. https://inchem.org/documents/harmproj/harmproj/harmproj7.pdf.
