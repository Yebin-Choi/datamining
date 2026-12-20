# Style and register

## The reader
An intelligent reader from outside the field: a pharmacist, an engineer, a professor in another department. Rules that follow from this:
1. Define a term in the sentence that first uses it, in plain words. "Cytochrome P450 is the enzyme family that clears most drugs from the body." "A null model is the effect a mixture is expected to have if its two substances simply add up and do not interact."
2. Explain a score by its end points: "1.0 is the same set of substructures and 0 is none in common."
3. Say why a step exists: "Every join is made on an identifier and never on name similarity, because two substances with similar names are not the same substance."
4. Use acronyms only after spelling them out once; use the same word for the same thing throughout (an "access route" is always an access route).

## Attitude to its own findings
State the finding, then the bound, in that order, in the same paragraph. Never promote a result. Undercut it with a fact, not a feeling:
- "The toxic-unit sum is 1.0 in every row by construction (0.5 + 0.5), so it is arithmetic, not a result."
- "The rank is weaker than it looks, because the four records hold the same value, deposited twice from cosmetic patents and twice into BindingDB: one screening measurement counted four times."
Also: a negative result is a result ("the report's firmest result is an absence rather than a value"), and a failed check is reported as failed ("The docking failed its own validation").

## Banned, with the alternative
- Filler openers ("It is important to note", "Interestingly"). Open on the subject: "Exactly one row in the whole literature layer pairs an insecticide with a scheduled drug".
- A sentence restating the figure caption. Write the finding the figure supports: "F10 shows the two sides measured within about two orders of magnitude of each other on the same assay."
- Repeating a fact stated in another section. Point to it with the section number: "the negative result of section 4.6".
- An adjective where a number belongs ("substantially higher", "notable"). Write "Reports about men mention it 2.30 times as often as reports about women".
- Stacked hedges ("may perhaps suggest"). Use one verb that fits the evidence: "the ranking is not robust: dropping ChEMBL lowers the maximum from 48 to 14."
- Selling language: "novel", "comprehensive", "important", "remarkably".

## Paragraphs
A paragraph runs 3 to 6 sentences, median about 85 words, rarely over 150. Begin a new paragraph when the subject changes (what was done, what was found, what limits it), not when a length is reached. A section opens with its answer, not with a plan.

## Before and after
| Before (flabby) | After (verbatim) |
|---|---|
| It is important to note that a large number of records should not necessarily indicate strong evidence. | A count of records is never read here as weight of evidence. |
| However, it should be emphasized that none of these represent interactions measured experimentally. | None is a measured interaction. |
| Interestingly, no strong evidence of synergy was found in our extensive search. | No measured cross-domain synergy exists, and the one literature row that paired the two lists was overturned by audit. |
| Men appear to have substantially higher reporting of the outcome than women. | Reports about men mention it 2.30 times as often as reports about women (1.39% of 58,536 against 0.61% of 80,907). |
| The absence of GABA-A on the insecticide side may suggest little overlap, though more research is needed. | Absence from an arm means the retrieved records do not mention a family, not that no interaction exists. |
| These limitations are unfortunate but the study remains valuable. | Each is a gap in what has been measured and published, which is why the report's firmest result is an absence rather than a value. |
| Using many databases was very beneficial. | Database diversity made the negatives readable, because one source's silence is not a substance's silence. |
