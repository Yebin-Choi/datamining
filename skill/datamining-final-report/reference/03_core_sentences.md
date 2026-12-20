# Core sentences: what must survive unchanged, and where each one sits

Why so many: Solar Pro 4 spends its answer budget on reasoning, and a section that
asks for too much at once returns empty rather than short - whole sections have come
back with no text, taking their figure with them. A sentence given here is a sentence
the model does not have to compose, check against the data and fit to a bound, so
fixing them is what keeps long sections arriving at all. And these in particular are
fixed because their wording is load-bearing: the line between what was measured and
what was only recorded sits in a verb, so a paraphrase makes the report claim
something the data does not. `README.md` sets this out in full.

These sentences go into the report as they stand. Every other sentence around them is
your own. A sentence here may not be reworded, because its wording is what keeps its
claim honest: the difference between what was measured and what was only recorded sits
in the verb, and a paraphrase loses it.

Each one is listed under the section it belongs to, with the place it occupies. Put it
there. The position is not decoration: a sentence that bounds a claim has to come after
the claim, and a sentence that states a section's finding has to come where the reader
meets the finding. Write the rest of the section around these.

**Before writing a section, read its entry here.** If the section is not listed, it has
no core sentence and the whole section is yours to write.

## Abstract

> The two arms meet at cytochrome P450, where 10 members are shared, but not at the families that define how each acts: GABA-A subunits are 16 against 0, sodium channels 1 against 8, and structural similarity is low, with a median Tanimoto of 0.102.

Place it in the section's only paragraph, as sentence 3 of 6.

> The combination named here is piperonyl butoxide with CYP3A-substrate depressants: the mechanism is plausible but no interaction between them was measured, so additivity under the regulatory default is what the data support.

Place it in the section's only paragraph, as sentence 5 of 6.

## 1.1 Two substance groups, joined at the gene

> These are the bodies that decide which chemicals are assessed together, so the pairing tested here sits outside every framework retrieved.

Place it in the closing paragraph (2 of 2), as its last sentence (4 of 4).

> The drug arm is 32 depressants on the INCB Yellow or Green List (65th and 36th editions); the insecticide arm is 15 household ingredients.

Place it in the closing paragraph (2 of 2), as its first sentence.

> F1 shows the two substance groups, the 480 cross pairs they form, the two levels at which the arms could meet, and the combination this report nominates.

Place it in the opening paragraph (1 of 2), as that paragraph's only sentence.

## 1.2 Mixture toxicity, additivity and synergy

> Claiming synergy needs four arms: each component alone, the combination, and the null model.

Place it in the section's only paragraph, as its last sentence (3 of 3).

> Under additivity, two substances each below its own threshold can together cross the combined threshold.

Place it in the section's only paragraph, as sentence 2 of 3.

## 1.3 What this study adds

> This study contributes how far the absence of cross-domain synergy was checked.

Place it in the section's only paragraph, as its last sentence (4 of 4).

> US population exposure to pyrethroids rose over two decades and the rise survives the detection-limit confounder (NHANES), so the insecticide arm is not a hypothetical exposure.

Place it in the section's only paragraph, as sentence 3 of 4.

## 2.1 What each database was asked

> CTD was reached through five routes and openFDA through six: a REST endpoint for one record type, a bulk file for another, and a search with its own query vocabulary for a third.

Place it in paragraph 5 of 6, as sentence 2 of 4.

> T1 lists the 20 external sources that carry evidence, one row each, openFDA filling three of them because its three endpoints were asked different questions.

Place it in paragraph 3 of 6, as its first sentence.

> Why so many routes were needed is the point of the table.

Place it in the closing paragraph (6 of 6), as its first sentence.

> The five sedatives are absent from the heatmap because no database returned a record for any of them.

Place it in the opening paragraph (1 of 6), as its last sentence (3 of 3).

> F13 shows the scale each database returned on a log axis; RCSB PDB supplied a structure rather than rows and is not drawn.

Place it in paragraph 2 of 6, as that paragraph's only sentence.

> The 20 sources and 40 routes give the 44 source strings in the evidence table, 4 of which name layers derived here rather than a database.

Place it in paragraph 5 of 6, as sentence 3 of 4.

> An access route is one way of asking one database, so a database reached through several routes was asked several different questions.

Place it in paragraph 5 of 6, as its first sentence.

> EFSA and WHO were not queried as databases; their documents arrived through Europe PMC and PubMed.

Place it in paragraph 5 of 6, as its last sentence (4 of 4).

> F2 is a heatmap of how many records each database returned for each substance, grouped by benzodiazepine, opioid and insecticide.

Place it in the opening paragraph (1 of 6), as its first sentence.

> Seven describe the drug arm and three the shared genes and proteins, and not one records the two arms together, which is the negative result of section 4.6 reached by ten more routes.

Place it in paragraph 4 of 6, as its last sentence (2 of 2).

> A cell at zero means that one database returned nothing for that substance, while another database in the same column returned records for it.

Place it in the opening paragraph (1 of 6), as sentence 2 of 3.

## 2.2 How the data were connected

> A gene is carried as its HGNC symbol and a protein as its UniProt accession, so a record from one database meets a record from another only where the two carry the same symbol or the same accession.

Place it in paragraph 2 of 3, as its last sentence (3 of 3).

> Each substance enters from its INCB list entry, is resolved to a PubChem compound identifier, and from there to an InChIKey, which is a fixed string computed from the structure itself and is what the structural comparisons use.

Place it in paragraph 2 of 3, as sentence 2 of 3.

> The evidence table keeps these proposed links apart from the links a database recorded, because only the latter were observed by somebody; almost every cross-domain link in this report is of the first kind, and the report says so at each claim that rests on one.

Place it in the closing paragraph (3 of 3), as its last sentence (3 of 3).

> F3 shows the four join coordinates: InChIKey for structures, PubChem CID carrying a substance to its genes and proteins, HGNC symbol for genes and UniProt accession for proteins.

Place it in the opening paragraph (1 of 3), as that paragraph's only sentence.

## 2.3 The evidence table and its checks

> The full list of checks and verdicts is in `report/tables/T2_verification.csv`.

Place it in the closing paragraph (2 of 2), as sentence 3 of 6.

> The validation gate held three files out of the table: one empty, one whose count columns were all zero while carrying odds ratios, and one whose gene column held the wrong kind of value.

Place it in the closing paragraph (2 of 2), as sentence 2 of 6.

> The literature layer adds Europe PMC and PubMed searches (1,539 screened records) and 25 authority documents from EPA, WHO/IPCS and EFSA.

Place it in the closing paragraph (2 of 2), as sentence 5 of 6.

> A row is one database's assertion, not an independent fact, so a large count is material, not strength of evidence.

Place it in the closing paragraph (2 of 2), as its last sentence (6 of 6).

> F4 shows that C carries most of the volume and A the least, but volume and grade do not line up: the largest relation type holds 5,151 of the 5,586 grade-A records, while the two next largest are graded C and B throughout.

Place it in the opening paragraph (1 of 2), as sentence 2 of 3.

## 3.1 The cross grid and convergence tests

> That is a count of pairs and genes, not a measured combined effect: it says the two substances have been recorded against the same gene, not that anyone put them in one experiment.

Place it in paragraph 2 of 3, as its last sentence (3 of 3).

> The molecules were also compared with each other, to see whether a shared gene could be explained by the two simply looking alike.

Place it in the closing paragraph (3 of 3), as its first sentence.

> Even a high score would mean the molecules resemble each other, not that they act alike, and section 4.2 reports that the scores here are low in any case.

Place it in the closing paragraph (3 of 3), as its last sentence (3 of 3).

> The 48 genes reported for the leading pair in section 4.2 are the subset inside the neurotoxicity reference set, which is why that number is smaller than this scale's maximum of 63.

Place it in the opening paragraph (1 of 3), as its last sentence (2 of 2).

> Of the 32 depressants, 26 have a recorded gene, as do 13 of the 15 insecticides.

Place it in paragraph 2 of 3, as its first sentence.

## 3.2 Null models and regulatory grounding

> Dose addition needs no slope, which is why it is the model these data can carry.

Place it in paragraph 4 of 5, as its last sentence (4 of 4).

> It is the baseline a claim of synergy has to beat, so it has to be chosen before anything is measured, and the choice decides what counts as an excess.

Place it in the opening paragraph (1 of 5), as its last sentence (2 of 2).

> A tension remains: WHO/IPCS and EPA assign dissimilar modes of action to response addition, and diazepam (GABA-A) and pyrethroids (sodium channel) differ in mode.

Place it in the closing paragraph (5 of 5), as its first sentence.

> The alternative cannot be computed here, and the reason is worth stating because it bounds the whole of section 4.5.

Place it in paragraph 4 of 5, as its first sentence.

> Bliss independence needs the slope of each substance's dose-response curve, and ICE reports threshold concentrations without a slope.

Place it in paragraph 4 of 5, as sentence 2 of 4.

> Three regulators take dose addition, where one substance acts as a dilution of the other, as that baseline, and this report follows them rather than the data: EPA calls it "an Agency default assumption" (EPA, guidance_on_common_mechanism), WHO/IPCS assumes it at tier 1 where there is no evidence of interaction (WHO, IPCS Harmonization Project Document No. 7), and EFSA recommends it unless response addition fits better (EFSA, PMID 32626259).

Place it in paragraph 3 of 5, as that paragraph's only sentence.

> The verdict also depends on the null model: of 4 tested, 2 reach p < 0.05 and 1 reverses direction.

Place it in the closing paragraph (5 of 5), as its last sentence (2 of 2).

## 4.1 What the collection produced

> Veterinary reports naming two or more ingredients end in death or euthanasia more often than single-ingredient reports (10.8% of 204 against 4.4% of 3,110), but this is not evidence of mixture toxicity: ingredient count is entangled with product, formulation and route.

Place it in paragraph 1 of 1, as sentence 1 of 2.

> The 37 veterinary reports naming both a depressant and an insecticide are not co-exposure evidence either: all are separate products, and the common partners (phenobarbital, diazepam, midazolam) are the standard veterinary treatment for pyrethroid-induced seizures, so the depressant appears because the poisoning was severe.

Place it in paragraph 1 of 1, as sentence 2 of 2.

## 4.2 Neurotoxicity: where the two arms meet and where they do not

> The arms meet at one level only: the metabolic enzyme.

Place it in the closing paragraph (5 of 5), as its last sentence (3 of 3).

> Diazepam acts at GABA-A and pyrethroids at the voltage-gated sodium channel, and the human-side outcome examined here is respiratory depression, with delirium, abuse and suicide among the psychiatric terms in section 4.7.

Place it in paragraph 3 of 5, as sentence 2 of 3.

> F7 shows how far the depressant classes share targets with each other, and which of the 19 neuro-target genes is recorded for each class.

Place it in paragraph 2 of 5, as that paragraph's only sentence.

> The 110 genes counted as shared also resemble a commercial safety-pharmacology panel (aminergic GPCRs, nuclear receptors, CYPs), consistent with the same databases supplying both arms.

Place it in the closing paragraph (5 of 5), as sentence 2 of 3.

> The nervous-system outcomes sit on both sides.

Place it in paragraph 3 of 5, as its first sentence.

> F6 shows low structural similarity across all 480 cross pairs, and mechanism gene families that barely meet: one shared member each for sodium channels and nicotinic receptors, none for GABA-A.

Place it in the opening paragraph (1 of 5), as that paragraph's only sentence.

> Structurally, the 480 cross pairs have median Tanimoto 0.102 and maximum 0.215, none reaching 0.4.

Place it in paragraph 4 of 5, as sentence 4 of 5.

## 4.3 The cytochrome bridge

> In mammals it does operate: 4 papers carry 7 sentences in which a pharmacokinetic parameter moves, 4 of them measured, and PBO raises a co-administered drug's exposure in goats, sheep and mice, in sheep only at 31 mg/kg or more (Töpfer, 2014; Benchaoui, 1996; Kumbhakar, 2016; Sánchez, 2002).

Place it in the closing paragraph (4 of 4), as sentence 3 of 4.

> Turning that potency into a statement about people needs 9 quantities, 2 of them measured and a third available only as a regulatory estimate: there is no measured human PBO concentration, no unbound fraction and no PBPK model, and PBO has never been measured in NHANES.

Place it in the closing paragraph (4 of 4), as its first sentence.

> How strongly it blocks the human enzyme has been measured: a median IC50 of 3,000 nM, where a smaller number means stronger blocking, ranks it 10.0 of 21 inhibitors, between nefazodone and clarithromycin (ChEMBL, BindingDB, FDA guidance tables).

Place it in paragraph 3 of 4, as sentence 2 of 3.

> If an insecticide ingredient blocks one of these enzymes, a drug cleared by that same enzyme leaves the body more slowly and its effect grows.

Place it in paragraph 2 of 4, as sentence 2 of 5.

> EPA declined to quantify the mechanism for human health on that ground, exposure rather than mechanism (EPA, EPA 738-R-06-004).

Place it in the closing paragraph (4 of 4), as sentence 2 of 4.

> F8 shows records per cytochrome isoform and per drug by species, concentrating the overlap in one family.

Place it in the opening paragraph (1 of 4), as that paragraph's only sentence.

> Every partner in those papers lies outside this grid.

Place it in the closing paragraph (4 of 4), as its last sentence (4 of 4).

## 4.4 The named combination and why synergy is plausible

> The mechanism is plausible and supported by structure, measurement and mammalian records, but synergy was not measured.

Place it in the closing paragraph (5 of 5), as its first sentence.

> Read across poses, PBO's methylenedioxyphenyl group lies nearest the heme iron in 8 of 9 poses (median 3.41 Å; crystal midazolam 3.39 Å), matching the published mechanism, and 6 of the 10 residues within 4 Å of crystal midazolam are also near PBO's best pose.

Place it in paragraph 4 of 5, as sentence 2 of 3.

> What the data reach is the additivity that regulators take as default.

Place it in the closing paragraph (5 of 5), as its last sentence (2 of 2).

> F9 shows that 434 of the 1,150 pathway pairs linked by a shared key event are linked through a nervous-system event, so most of the linked pairs meet outside the nervous system even though that is where both arms act.

Place it in the opening paragraph (1 of 5), as that paragraph's only sentence.

> T4 lists the evidence on each side, with source and strength.

Place it in paragraph 2 of 5, as that paragraph's only sentence.

> Inhibitor and substrate are both present, the configuration under which competition for the enzyme is plausible.

Place it in paragraph 3 of 5, as sentence 2 of 3.

## 4.5 What can be quantified: concentration addition

> This is a prediction under the null model, not a measurement, and no experiment placed the two substances in one dish.

Place it in paragraph 2 of 3, as its last sentence (5 of 5).

> The cytotoxicity guard removes 413 of 597 potency rows.

Place it in the closing paragraph (3 of 3), as its first sentence.

> The prediction cannot extend beyond diazepam: only 2 of 32 drugs were on the MEA battery (diazepam, 5 of 19 assays active; phenobarbital, 0 active), and re-deriving from the whole invitroDB reproduces the same 25 pairs.

Place it in the closing paragraph (3 of 3), as its last sentence (3 of 3).

> None of the 117 drug-side rows carries a measured cytotoxicity point of departure (90 estimated, 24 inactive calls, 3 blank), so every mixture number rests on an estimated drug-side judgement.

Place it in the closing paragraph (3 of 3), as sentence 2 of 3.

## 4.6 What is absent from the measured record

> So the method that would establish synergy is in routine use; it has simply never been pointed at this pairing.

Place it in the closing paragraph (3 of 3), as its last sentence (4 of 4).

> The row does not survive reading: the dose addition that paper reports was seen for picrotoxin, a substance outside this grid.

Place it in paragraph 2 of 3, as sentence 2 of 3.

> The clearest case inside this grid is midazolam with morphine in the rat, synergistic on the hypnotic endpoint (interaction coefficient 3.70, p < 0.0001) though not on the sedative one.

Place it in the closing paragraph (3 of 3), as sentence 3 of 4.

> Measured synergy does exist, measured by others and within one arm rather than across the two.

Place it in the closing paragraph (3 of 3), as its first sentence.

> Of 1,539 screened records, 140 report an interaction, 50 give a number and 29 satisfy all four arms.

Place it in the closing paragraph (3 of 3), as sentence 2 of 4.

> Searching again in pharmacokinetic vocabulary adds nothing, since no retrieved sentence pairs PBO or a pyrethroid with any of the 32 depressants.

Place it in paragraph 2 of 3, as its last sentence (3 of 3).

## 4.7 Individual differences and psychiatric disease

> The genetic basis is documented on one arm only.

Place it in the closing paragraph (5 of 5), as its first sentence.

> Only 9 annotations reach level 1A or 2A, and the single graded CYP3A4 one is rs2242480 for fentanyl (2A, dosage).

Place it in the closing paragraph (5 of 5), as sentence 4 of 6.

> All three models share one limitation, that there is no exposure denominator, dose, indication or outcome ascertainment.

Place it in paragraph 2 of 5, as its last sentence (2 of 2).

> The FDA pharmacogenetic table (147 associations, 136 drugs) lists 4 grid drugs in 5 rows, naming CYP2C19 and CYP2D6, not CYP3A4.

Place it in the closing paragraph (5 of 5), as sentence 5 of 6.

> F12 shows these reflect how reports are written, not how often outcomes occur.

Place it in the opening paragraph (1 of 5), as that paragraph's only sentence.

> An odds ratio above one is not by itself a signal here: 9 of the 10 clinically unrelated control terms chosen before the result are also reported disproportionately, with confidence intervals excluding one, reaching ROR 3.11 and a median of 1.74.

Place it in paragraph 4 of 5, as sentence 2 of 3.

> Against that comparator the psychiatric terms sit higher, with a median of 2.65, and 7 of the 20 exceed every control; a reporting odds ratio is not a risk ratio, and confounding by indication is carried through.

Place it in paragraph 4 of 5, as its last sentence (3 of 3).

> OPRM1 leads (250 annotations across 10 drugs), ahead of CYP2D6 (204) and ABCB1 (192); CYP3A4 has 89 across 7 drugs.

Place it in the closing paragraph (5 of 5), as sentence 3 of 6.

## 5 Discussion

> The assignment asks for hypotheses on detoxification, toxicity mitigation, or the prevention of adverse reactions arising from drug interactions, and this report answers the third as a place to look: the CYP3A4 bridge and the pharmacogenetic layer describe a route by which a co-exposure could produce an adverse reaction, which is what a clinician or a regulator would need to know in order to prevent one.

Place it in paragraph 5 of 6, as its first sentence.

> It involved no handling of any substance, no dosing and no experiment, and nothing in it is a treatment, an antidote, or advice for a real poisoning or a real prescribing decision.

Place it in the closing paragraph (6 of 6), as its last sentence (2 of 2).

> Coverage: one arm is measured far more than the other, so an absent overlap cannot be told apart from an unmeasured one, and dropping ChEMBL alone lowers the top cross pair from 48 shared genes to 14.

Place it in paragraph 3 of 6, as sentence 2 of 6.

> Independence: the potency carrying the mechanism is one measurement deposited four times, and the docking that would place PBO in the enzyme failed its own validation at 3.54 Å against the 2.0 A convention.

Place it in paragraph 3 of 6, as sentence 3 of 6.

> The assay battery: the one quantitative mixture prediction stands on diazepam alone, and the cytotoxicity guard removes 413 of 597 potency rows.

Place it in paragraph 3 of 6, as sentence 5 of 6.

> Exposure: no human PBO concentration, no unbound fraction, no PBPK model.

Place it in paragraph 3 of 6, as sentence 4 of 6.

> Why the measurement is missing is partly explained.

Place it in paragraph 2 of 6, as its first sentence.

## 6 Conclusion

> No cross-domain synergy was measured, and that absence is the firmest finding, reached by 40 access routes rather than by one search.

Place it in the section's only paragraph, as sentence 2 of 5.

---

> Three claims, in descending order of support.

Place it in the section's only paragraph, as its first sentence.

---

> The two arms converge at cytochrome P450, the only family they share by more than a single member, and not at target genes or structure.

Place it in the section's only paragraph, as sentence 3 of 5.

---

---

90 sentences across 17 sections. A section not named above carries none.
