# Placement: the sections, what sits in them, and how long each runs

This file fixes the shape of the report: section order, heading text, which figure and
table belong to each section, and how long each section runs. Every number below was
measured on a finished report of exactly this shape. A section outside its bounds is a
defect, not a matter of taste: below the lower bound it has dropped a required result,
above the upper bound the document runs past 20 pages.

**Work to the sentence count.** It is the figure to hold in mind while drafting, because
it is the one you can keep without counting words: a section of six sentences lands near
its word count on its own, and a section of twelve never does. Where a section must be
cut, hold the sentence count that `03b_sentence_slots.md` gives the section and shorten the
longest sentences until the words are inside the bound. Deleting a sentence would leave the
section a sentence short of its count, which is the defect this file exists to prevent.

## The heading tree

Write every heading exactly like this, at exactly this depth, in this order. A missing
heading is an immediate failure, and so is a heading at the wrong depth: a subsection
written as `##` instead of `###` flattens the document's structure and the Word file
loses its outline.

```
## Abstract
## 1 Introduction
### 1.1 Two substance groups, joined at the gene
### 1.2 Mixture toxicity, additivity and synergy
### 1.3 What this study adds
## 2 Data
### 2.1 What each database was asked
### 2.2 How the data were connected
### 2.3 The evidence table and its checks
## 3 Methods
### 3.1 The cross grid and convergence tests
### 3.2 Null models and regulatory grounding
## 4 Results
### 4.1 What the collection produced
### 4.2 Neurotoxicity: where the two arms meet and where they do not
### 4.3 The cytochrome bridge
### 4.4 The named combination and why synergy is plausible
### 4.5 What can be quantified: concentration addition
### 4.6 What is absent from the measured record
### 4.7 Individual differences and psychiatric disease
## 5 Discussion
## 6 Conclusion
## References
```

A numbered parent heading such as `## 1 Introduction` carries no prose of its own: it is
the heading line and nothing else, and the writing begins at its first subsection.

## Section by section

Count prose only: figure lines, table placeholders and table rows do not count.

| Section | Depth | Sentences | Words | Lower | Upper | Figures | Tables | Citations |
|---|---|---|---|---|---|---|---|---|
| Abstract | `##` | **6** | 156 | 132 | 180 | - | - | - |
| 1 Introduction | `##` | heading only | | | | - | - | - |
| 1.1 Two substance groups, joined at the gene | `###` | **5** | 139 | 118 | 160 | F1 | - | - |
| 1.2 Mixture toxicity, additivity and synergy | `###` | **3** | 55 | 46 | 64 | - | - | - |
| 1.3 What this study adds | `###` | **4** | 96 | 81 | 111 | - | - | 1 |
| 2 Data | `##` | heading only | | | | - | - | - |
| 2.1 What each database was asked | `###` | **15** | 367 | 311 | 423 | F2, F13 | T1, T6 | - |
| 2.2 How the data were connected | `###` | **7** | 222 | 188 | 256 | F3 | - | - |
| 2.3 The evidence table and its checks | `###` | **9** | 234 | 198 | 270 | F4 | - | - |
| 3 Methods | `##` | heading only | | | | - | - | - |
| 3.1 The cross grid and convergence tests | `###` | **8** | 233 | 198 | 268 | F5 | - | - |
| 3.2 Null models and regulatory grounding | `###` | **10** | 262 | 222 | 302 | - | T3 | 3 |
| 4 Results | `##` | heading only | | | | - | - | - |
| 4.1 What the collection produced | `###` | **2** | 85 | 72 | 98 | - | - | - |
| 4.2 Neurotoxicity: where the two arms meet and where they do not | `###` | **13** | 266 | 226 | 306 | F6, F7 | - | - |
| 4.3 The cytochrome bridge | `###` | **13** | 388 | 329 | 447 | F8 | - | 4 |
| 4.4 The named combination and why synergy is plausible | `###` | **10** | 218 | 185 | 251 | F9 | T4 | - |
| 4.5 What can be quantified: concentration addition | `###` | **9** | 188 | 159 | 217 | F10 | - | - |
| 4.6 What is absent from the measured record | `###` | **8** | 199 | 169 | 229 | F11 | - | 1 |
| 4.7 Individual differences and psychiatric disease | `###` | **16** | 378 | 321 | 435 | F12 | T5 | 2 |
| 5 Discussion | `##` | **16** | 397 | 337 | 457 | F14 | - | - |
| 6 Conclusion | `##` | **5** | 105 | 89 | 121 | - | - | - |

**Whole report: 3988 words of prose, lower bound 3381, upper bound 4595.**
Work to the per-section figures; this total is the check that they add up.

## Where a figure or a table goes

The figures and tables named in a section's row are that section's, all of them, and
they are not a suggestion. Write every one into the section as you draft it. Nothing
downstream can put a missing figure back: the renderer places images where it finds
image lines and has no list of its own, so a figure left out of the draft is a figure
absent from the finished Word document, and the sentence that explains it then points
at nothing. Count them against the row before you call a section done.

A figure is a markdown image line that carries its own caption, written as the figure's
number, a colon, and the caption text from the table below. The renderer renumbers in
document order, so write the number the table gives and let it correct one if it moves:

```
![F5: Cross grid of 480 depressant-insecticide pairs](report/figures/F5_cross_grid.png)
```

An image line with an empty caption loses the caption altogether: the renderer has
nothing to print under the figure.

A table is a bold placeholder line, and the line is given to you in the table list below:
write it exactly as it stands there. The renderer finds the table by that line and fills
the rows from the CSV, so a line in another shape leaves the document with no table at
that place and nothing to say so. Never type a table's rows yourself: a row you type is a
number you invented.

```
**T1: Source databases, access routes and the question each answered**
```

Put the figure or table where its row below says, and put the sentence that explains a figure goes on the line immediately after that figure's line, with no blank line between them, so the figure line and that sentence form one block.
Leave the blank line only between blocks, never between a figure line and the sentence that explains it. The figure comes first
and the sentence follows it; neither goes at the end of the section. One sentence introduces it and says what it shows. That sentence does not
repeat the caption, and it never claims more than the figure draws. A sentence that
describes the opposite of its own figure is the most damaging defect this report can carry,
so before you write one, check what the figure actually plots: which subset, which
direction, which quantity.

## The figures, in document order

| Figure | Section | What it shows | Placement |
|---|---|---|---|
| F1 | 1.1 | Study overview: two substance groups, the gene layer and the outcome | Place F1 inside section 1.1. The sentence that explains it goes immediately below it, never after a run of other figures. |
| F2 | 2.1 | Records per substance and source database, grouped by substance class | Place F2 inside section 2.1. The sentence that explains it goes immediately below it, never after a run of other figures. |
| F3 | 2.2 | Identifiers used for each join between data types | Place F3 inside section 2.2. The sentence that explains it goes immediately below it, never after a run of other figures. |
| F4 | 2.3 | Record counts per source database by relation type, and by evidence grade | Place F4 inside section 2.3. The sentence that explains it goes immediately below it, never after a run of other figures. |
| F5 | 3.1 | Shared genes per cross pair across the grid, counting genes of any kind; the neurotoxicity reference subset is counted separately in section 4.2 | Place F5 inside section 3.1. The sentence that explains it goes immediately below it, never after a run of other figures. |
| F6 | 4.2 | Structural similarity by pair type, and gene-family membership by side | Place F6 inside section 4.2. The sentence that explains it goes immediately below it, never after a run of other figures. |
| F7 | 4.2 | Target-set overlap between depressant classes, and records per target | Place F7 inside section 4.2. The sentence that explains it goes immediately below it, never after a run of other figures. |
| F8 | 4.3 | Records per cytochrome isoform, and per drug by species | Place F8 inside section 4.3. The sentence that explains it goes immediately below it, never after a run of other figures. |
| F9 | 4.4 | Substance-pathway links per side, and nervous-system share of shared key events | Place F9 inside section 4.4. The sentence that explains it goes immediately below it, never after a run of other figures. |
| F10 | 4.5 | Activity threshold concentrations per insecticide against the depressant range, and potency ratios | Place F10 inside section 4.5. The sentence that explains it goes immediately below it, never after a run of other figures. |
| F11 | 4.6 | Assay results and active share, all targets against shared targets | Place F11 inside section 4.6. The sentence that explains it goes immediately below it, never after a run of other figures. |
| F12 | 4.7 | Reporting odds ratios by reaction, and outcome mention by patient covariate | Place F12 inside section 4.7. The sentence that explains it goes immediately below it, never after a run of other figures. |
| F13 | 2.1 | Database scale: usable records per database, evidence-carrying against queried-only | Place F13 inside section 2.1. The sentence that explains it goes immediately below it, never after a run of other figures. |
| F14 | 5 | What a synergy claim requires, and what these data reach | Place F14 inside section 5. The sentence that explains it goes immediately below it, never after a run of other figures. |

Where a core sentence in `03_core_sentences.md` is the sentence that introduces the
figure, the figure goes immediately after **that sentence**, in the place `03` gives it,
even where that splits a paragraph: the core sentence keeps its position and the rule
above yields to it. The figure line itself is never what yields - it moves, it does not
go away.

## The tables, in document order

| Table | Section | The line to write, exactly | Placement |
|---|---|---|---|
| T1 | 2.1 | `**T1: Source databases, access routes and the question each answered**` | Place T1 inside section 2.1, with its explanation immediately below it. |
| T3 | 3.2 | `**T3: Null models, their requirements and their computability here**` | Place T3 inside section 3.2, with its explanation immediately below it. |
| T4 | 4.4 | `**T4: Evidence for and against the named combination**` | Place T4 inside section 4.4, with its explanation immediately below it. |
| T5 | 4.7 | `**T5: Prediction model performance by feature set**` | Place T5 inside section 4.7, with its explanation immediately below it. |
| T6 | 2.1 | `**T6: Databases queried that returned rows the report rests no claim on**` | Place T6 inside section 2.1, with its explanation immediately below it. |

## Citations

Write a citation as the reference list's own label for that source, in parentheses.
A label is whatever the list calls the entry: an author and a year, a database name, or
an agency with a document number. Several sources for one sentence go inside one pair of
parentheses, separated by semicolons or commas:

```
(ClinPGx)
(Benchaoui, 1996)
(Crofton et al., 1987)
(EFSA, PMID 32626259)
(Töpfer, 2014; Benchaoui, 1996; Kumbhakar, 2016)
(ChEMBL, BindingDB, FDA guidance tables)
```

Do not number them yourself. The renderer replaces each parenthesis with a superscript
number and renumbers the reference list to match. It matches on the label, so a label that
names no entry in the list is left in the finished document as plain parentheses, with
nothing to announce the failure. Every label must appear in the reference list, written
there as `- **(Benchaoui, 1996)** ` followed by the full entry.

The Citations column of the section table says how many entries of the reference list the
confirmed report cites in that section. A dash means none: the section rests on this
project's own measurements, and a citation there would be decoration. Where the column
gives a number, that many of the section's claims come from outside work and each needs
its label. Do not spread citations evenly to look thorough, and do not leave a borrowed
claim bare.

The References section itself is given to you: `inputs/references.json` holds the lead
paragraph and every entry, in order. Write them out as they stand, each as
`- **(label)** entry`. The label in a body citation is the label there, which is why a
citation can never be composed: there is nothing to compose.

Every claim resting on a source outside this project's own data carries a citation. Not
every listed source is cited: some are discussed rather than drawn from, and the
References section says how many of each. References sit after the body, do not count
towards the 20 pages, and are graded in their own right.
