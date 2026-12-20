# Sentence slots: the sections that have to be written sentence by sentence

Most sections are written from `02_content.md` and the bounds alone. The sections
listed here are not. For each one below, the section is a fixed number of sentences
in a fixed order, and every sentence you write has a character limit, the words it
has to use, and the verb it has to be built on.

Rows marked **fixed** are core sentences. They are quoted in `03_core_sentences.md`
and only there; take the wording from that file and put it in the position this
table gives it.

Rows marked **yours** are yours to write. Keep the sentence inside the range under
`limit`, use every word in `must use`, and build the sentence on the verb in `verb`.
The range counts characters, spaces included.

**A range is a floor as well as a ceiling.** A row reading `180-330 chars` wants a
sentence at least as long as the lower figure, not one that merely stays under the
upper. A slot holds the share of the section that was measured into it, and sentences
written far below their floors leave the section short of the lower bound in
`01_placement.md`, with nothing left in the section to make it back. Where a row gives
`<= n chars` with no floor, the slot is a one-clause verdict and a short sentence is
what it wants.

A sentence that needs more room than the ceiling allows is a sentence carrying
something that belongs in the next slot.

The character limit caps one sentence while you draft it. It is never a reason to
cut a section below its lower word bound in `01_placement.md`. That bound is a
floor: a section under it has dropped a result the report owes. Where the two pull
against each other, the word bound wins and the slot gives way.

**An item in `must use` written inside brackets, such as `(openFDA FAERS)`, is a
citation.** Write it exactly as it stands, brackets included, at the point the row
puts it - at the end of the sentence, after the claim it supports. It names an entry
of the References section, and `make_docx.py` turns it into the small numbered marker
the reader sees. A sentence that drops it makes a claim the report cannot source.

Words in `must use` are separated by `+`; a comma inside one of them is part of the
number. A `-` under `verb` means no particular verb is required for that sentence,
and `is (copula)` means the sentence states what something is rather than what it does.

`Paragraph` gives the sentence its place: which paragraph of the section it belongs
to, and which sentence of that paragraph it is. Paragraph numbers count every block
the section holds, so a figure line or a table placeholder takes a paragraph number
of its own. Write the paragraph breaks where this column puts them; a section whose
sentences are correct but whose paragraphs are merged does not read like the report
it is reproducing.

`Must use, in this order` separates the words with `>`. They appear in the sentence
in that order, left to right. Other words go around them as the sentence needs.

`Verb` gives the verb and, in brackets, which word of the sentence it is. Build the
sentence so the verb lands at about that position: a verb pushed to the end turns a
statement of a result into a clause about it.

A figure line or a table placeholder is not a sentence and takes no slot. Place those
as `01_placement.md` says.

## Abstract

Written in this order. `01_placement.md` gives the sentence count.

**Paragraph layout: 1 block - a paragraph of 6 sentences.** Write exactly these blocks, in this order, with a blank line between them. Do not break a paragraph into shorter ones and do not run two of them together.

**A paragraph is one line.** Write the sentences of one paragraph on that single line, one after another, separated by a space. Two rows with the same `par` number are the same paragraph and so go on the same line. Press return twice only when the `par` number changes. Do not end a line inside a paragraph, and do not write each sentence on a line of its own.

| # | Paragraph | | Limit | Must use, in this order | Verb |
|---|---|---|---|---|---|
| 1 | par 1 of 1, sent 1 of 6 | yours | 100-140 chars | Thirty-two > CNS > household | scheduled (word 2) |
| 2 | par 1 of 1, sent 2 of 6 | yours | 90-120 chars | Twenty > 68,530 > 58,983 | reached (word 4) |
| 3 | par 1 of 1, sent 3 of 6 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The two arms meet at cytochrome" | - |
| 4 | par 1 of 1, sent 4 of 6 | yours | 90-130 chars | cross-domain > exists > audit | paired (word 12) |
| 5 | par 1 of 1, sent 5 of 6 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The combination named here is piperonyl" | - |
| 6 | par 1 of 1, sent 6 of 6 | yours | 150-200 chars | age > sex > 1,699 | exist (word 18) |

## 1.1 Two substance groups, joined at the gene

Written in this order. `01_placement.md` gives the sentence count.

**Paragraph layout: 2 blocks - a figure line and the 1 sentence under it, then a paragraph of 4 sentences.** Write exactly these blocks, in this order, with a blank line between them. Do not break a paragraph into shorter ones and do not run two of them together.

**A paragraph is one line.** Write the sentences of one paragraph on that single line, one after another, separated by a space. Two rows with the same `par` number are the same paragraph and so go on the same line. Press return twice only when the `par` number changes. Do not end a line inside a paragraph, and do not write each sentence on a line of its own.

| # | Paragraph | | Limit | Must use, in this order | Verb |
|---|---|---|---|---|---|
| 1 | par 1 of 2, sent 1 of 1 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "F1 shows the two substance groups," | - |
| 2 | par 2 of 2, sent 1 of 4 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The drug arm is 32 depressants" | - |
| 3 | par 2 of 2, sent 2 of 4 | yours | 90-130 chars | membership > measure > importance | is (copula) (word 3) |
| 4 | par 2 of 2, sent 3 of 4 | yours | 240-330 chars | 2,511,222 > characters > text | treats (word 5) |
| 5 | par 2 of 2, sent 4 of 4 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "These are the bodies that decide" | - |

## 1.2 Mixture toxicity, additivity and synergy

Written in this order. `01_placement.md` gives the sentence count.

**Paragraph layout: 1 block - a paragraph of 3 sentences.** Write exactly these blocks, in this order, with a blank line between them. Do not break a paragraph into shorter ones and do not run two of them together.

**A paragraph is one line.** Write the sentences of one paragraph on that single line, one after another, separated by a space. Two rows with the same `par` number are the same paragraph and so go on the same line. Press return twice only when the `par` number changes. Do not end a line inside a paragraph, and do not write each sentence on a line of its own.

| # | Paragraph | | Limit | Must use, in this order | Verb |
|---|---|---|---|---|---|
| 1 | par 1 of 1, sent 1 of 3 | yours | 120-170 chars | Additivity > match > components | predicted (word 17) |
| 2 | par 1 of 1, sent 2 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Under additivity, two substances each below" | - |
| 3 | par 1 of 1, sent 3 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Claiming synergy needs four arms: each" | - |

## 1.3 What this study adds

Written in this order. `01_placement.md` gives the sentence count.

**Paragraph layout: 1 block - a paragraph of 4 sentences.** Write exactly these blocks, in this order, with a blank line between them. Do not break a paragraph into shorter ones and do not run two of them together.

**A paragraph is one line.** Write the sentences of one paragraph on that single line, one after another, separated by a space. Two rows with the same `par` number are the same paragraph and so go on the same line. Press return twice only when the `par` number changes. Do not end a line inside a paragraph, and do not write each sentence on a line of its own.

| # | Paragraph | | Limit | Must use, in this order | Verb |
|---|---|---|---|---|---|
| 1 | par 1 of 1, sent 1 of 4 | yours | 210-280 chars | places > blockers > practice > (EFSA, PMID 32626428) | grouping (word 24) |
| 2 | par 1 of 1, sent 2 of 4 | yours | 120-160 chars | limits > fipronil > enhances | remain (word 3) |
| 3 | par 1 of 1, sent 3 of 4 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "US population exposure to pyrethroids rose" | - |
| 4 | par 1 of 1, sent 4 of 4 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "This study contributes how far the" | - |

## 2.1 What each database was asked

Written in this order. `01_placement.md` gives the sentence count.

**Paragraph layout: 6 blocks - a figure line and the 3 sentences under it, then a figure line and the 1 sentence under it, then a table placeholder and the 2 sentences under it, then a table placeholder and the 2 sentences under it, then a paragraph of 4 sentences, then a paragraph of 3 sentences.** Write exactly these blocks, in this order, with a blank line between them. Do not break a paragraph into shorter ones and do not run two of them together.

**A paragraph is one line.** Write the sentences of one paragraph on that single line, one after another, separated by a space. Two rows with the same `par` number are the same paragraph and so go on the same line. Press return twice only when the `par` number changes. Do not end a line inside a paragraph, and do not write each sentence on a line of its own.

| # | Paragraph | | Limit | Must use, in this order | Verb |
|---|---|---|---|---|---|
| 1 | par 1 of 6, sent 1 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "F2 is a heatmap of how" | - |
| 2 | par 1 of 6, sent 2 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "A cell at zero means that" | - |
| 3 | par 1 of 6, sent 3 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The five sedatives are absent from" | - |
| 4 | par 2 of 6, sent 1 of 1 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "F13 shows the scale each database" | - |
| 5 | par 3 of 6, sent 1 of 2 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "T1 lists the 20 external sources" | - |
| 6 | par 3 of 6, sent 2 of 2 | yours | 90-120 chars | number > access > question | gives (word 2) |
| 7 | par 4 of 6, sent 1 of 2 | yours | 150-210 chars | grey > bars > F13 | returned (word 8) |
| 8 | par 4 of 6, sent 2 of 2 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Seven describe the drug arm and" | - |
| 9 | par 5 of 6, sent 1 of 4 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "An access route is one way" | - |
| 10 | par 5 of 6, sent 2 of 4 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "CTD was reached through five routes" | - |
| 11 | par 5 of 6, sent 3 of 4 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The 20 sources and 40 routes" | - |
| 12 | par 5 of 6, sent 4 of 4 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "EFSA and WHO were not queried" | - |
| 13 | par 6 of 6, sent 1 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Why so many routes were needed" | - |
| 14 | par 6 of 6, sent 2 of 3 | yours | 200-270 chars | exists > return > values | returns (word 4) |
| 15 | par 6 of 6, sent 3 of 3 | yours | 110-150 chars | source > silence > question | read (word 5) |

## 2.2 How the data were connected

Written in this order. `01_placement.md` gives the sentence count.

**Paragraph layout: 3 blocks - a figure line and the 1 sentence under it, then a paragraph of 3 sentences, then a paragraph of 3 sentences.** Write exactly these blocks, in this order, with a blank line between them. Do not break a paragraph into shorter ones and do not run two of them together.

**A paragraph is one line.** Write the sentences of one paragraph on that single line, one after another, separated by a space. Two rows with the same `par` number are the same paragraph and so go on the same line. Press return twice only when the `par` number changes. Do not end a line inside a paragraph, and do not write each sentence on a line of its own.

| # | Paragraph | | Limit | Must use, in this order | Verb |
|---|---|---|---|---|---|
| 1 | par 1 of 3, sent 1 of 1 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "F3 shows the four join coordinates:" | - |
| 2 | par 2 of 3, sent 1 of 3 | yours | 110-150 chars | join > identifier > names | made (word 4) |
| 3 | par 2 of 3, sent 2 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Each substance enters from its INCB" | - |
| 4 | par 2 of 3, sent 3 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "A gene is carried as its" | - |
| 5 | par 3 of 3, sent 1 of 3 | yours | <= 60 chars | link > record | built (word 5) |
| 6 | par 3 of 3, sent 2 of 3 | yours | 170-230 chars | CNS > ingredient > notes | holds (word 3) |
| 7 | par 3 of 3, sent 3 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The evidence table keeps these proposed" | - |

## 2.3 The evidence table and its checks

Written in this order. `01_placement.md` gives the sentence count.

**Paragraph layout: 2 blocks - a figure line and the 3 sentences under it, then a paragraph of 6 sentences.** Write exactly these blocks, in this order, with a blank line between them. Do not break a paragraph into shorter ones and do not run two of them together.

**A paragraph is one line.** Write the sentences of one paragraph on that single line, one after another, separated by a space. Two rows with the same `par` number are the same paragraph and so go on the same line. Press return twice only when the `par` number changes. Do not end a line inside a paragraph, and do not write each sentence on a line of its own.

| # | Paragraph | | Limit | Must use, in this order | Verb |
|---|---|---|---|---|---|
| 1 | par 1 of 2, sent 1 of 3 | yours | 150-210 chars | grade > association > hit | carries (word 3) |
| 2 | par 1 of 2, sent 2 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "F4 shows that C carries most" | - |
| 3 | par 1 of 2, sent 3 of 3 | yours | 50-70 chars | count > weight > evidence | read (word 7) |
| 4 | par 2 of 2, sent 1 of 6 | yours | 130-180 chars | 258 > 902,287 > types | collected (word 3) |
| 5 | par 2 of 2, sent 2 of 6 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The validation gate held three files" | - |
| 6 | par 2 of 2, sent 3 of 6 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The full list of checks and" | - |
| 7 | par 2 of 2, sent 4 of 6 | yours | 170-230 chars | duplicate > 24,550 > duplicates | leaves (word 13) |
| 8 | par 2 of 2, sent 5 of 6 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The literature layer adds Europe PMC" | - |
| 9 | par 2 of 2, sent 6 of 6 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "A row is one database's assertion," | - |

## 3.1 The cross grid and convergence tests

Written in this order. `01_placement.md` gives the sentence count.

**Paragraph layout: 3 blocks - a figure line and the 2 sentences under it, then a paragraph of 3 sentences, then a paragraph of 3 sentences.** Write exactly these blocks, in this order, with a blank line between them. Do not break a paragraph into shorter ones and do not run two of them together.

**A paragraph is one line.** Write the sentences of one paragraph on that single line, one after another, separated by a space. Two rows with the same `par` number are the same paragraph and so go on the same line. Press return twice only when the `par` number changes. Do not end a line inside a paragraph, and do not write each sentence on a line of its own.

| # | Paragraph | | Limit | Must use, in this order | Verb |
|---|---|---|---|---|---|
| 1 | par 1 of 3, sent 1 of 2 | yours | 180-250 chars | 338 > shares > cells | draws (word 2) |
| 2 | par 1 of 3, sent 2 of 2 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The 48 genes reported for the" | - |
| 3 | par 2 of 3, sent 1 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Of the 32 depressants, 26 have" | - |
| 4 | par 2 of 3, sent 2 of 3 | yours | 80-110 chars | 247 > 338 > reference | - |
| 5 | par 2 of 3, sent 3 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "That is a count of pairs" | - |
| 6 | par 3 of 3, sent 1 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The molecules were also compared with" | - |
| 7 | par 3 of 3, sent 2 of 3 | yours | 180-250 chars | comparison > Morgan > 1.0 | contain (word 25) |
| 8 | par 3 of 3, sent 3 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Even a high score would mean" | - |

## 3.2 Null models and regulatory grounding

Written in this order. `01_placement.md` gives the sentence count.

**Paragraph layout: 5 blocks - a paragraph of 2 sentences, then a table placeholder and the 1 sentence under it, then a paragraph of 1 sentence, then a paragraph of 4 sentences, then a paragraph of 2 sentences.** Write exactly these blocks, in this order, with a blank line between them. Do not break a paragraph into shorter ones and do not run two of them together.

**A paragraph is one line.** Write the sentences of one paragraph on that single line, one after another, separated by a space. Two rows with the same `par` number are the same paragraph and so go on the same line. Press return twice only when the `par` number changes. Do not end a line inside a paragraph, and do not write each sentence on a line of its own.

| # | Paragraph | | Limit | Must use, in this order | Verb |
|---|---|---|---|---|---|
| 1 | par 1 of 5, sent 1 of 2 | yours | 90-120 chars | model > effect > mixture | expected (word 10) |
| 2 | par 1 of 5, sent 2 of 2 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "It is the baseline a claim" | - |
| 3 | par 2 of 5, sent 1 of 1 | yours | 90-120 chars | model > project > data | lists (word 2) |
| 4 | par 3 of 5, sent 1 of 1 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Three regulators take dose addition, where" | - |
| 5 | par 4 of 5, sent 1 of 4 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The alternative cannot be computed here," | - |
| 6 | par 4 of 5, sent 2 of 4 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Bliss independence needs the slope of" | - |
| 7 | par 4 of 5, sent 3 of 4 | yours | 110-150 chars | 0.22 > 0.36 > answer | Assuming (word 1) |
| 8 | par 4 of 5, sent 4 of 4 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Dose addition needs no slope, which" | - |
| 9 | par 5 of 5, sent 1 of 2 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "A tension remains: WHO/IPCS and EPA" | - |
| 10 | par 5 of 5, sent 2 of 2 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The verdict also depends on the" | - |

## 4.1 What the collection produced

Written in this order. `01_placement.md` gives the sentence count.

**Paragraph layout: 1 block - a paragraph of 2 sentences.** Write exactly these blocks, in this order, with a blank line between them. Do not break a paragraph into shorter ones and do not run two of them together.

**A paragraph is one line.** Write the sentences of one paragraph on that single line, one after another, separated by a space. Two rows with the same `par` number are the same paragraph and so go on the same line. Press return twice only when the `par` number changes. Do not end a line inside a paragraph, and do not write each sentence on a line of its own.

| # | Paragraph | | Limit | Must use, in this order | Verb |
|---|---|---|---|---|---|
| 1 | par 1 of 1, sent 1 of 2 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Veterinary reports naming two or more" | - |
| 2 | par 1 of 1, sent 2 of 2 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The 37 veterinary reports naming both" | - |

## 4.2 Neurotoxicity: where the two arms meet and where they do not

Written in this order. `01_placement.md` gives the sentence count.

**Paragraph layout: 5 blocks - a figure line and the 1 sentence under it, then a figure line and the 1 sentence under it, then a paragraph of 3 sentences, then a paragraph of 5 sentences, then a paragraph of 3 sentences.** Write exactly these blocks, in this order, with a blank line between them. Do not break a paragraph into shorter ones and do not run two of them together.

**A paragraph is one line.** Write the sentences of one paragraph on that single line, one after another, separated by a space. Two rows with the same `par` number are the same paragraph and so go on the same line. Press return twice only when the `par` number changes. Do not end a line inside a paragraph, and do not write each sentence on a line of its own.

| # | Paragraph | | Limit | Must use, in this order | Verb |
|---|---|---|---|---|---|
| 1 | par 1 of 5, sent 1 of 1 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "F6 shows low structural similarity across" | - |
| 2 | par 2 of 5, sent 1 of 1 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "F7 shows how far the depressant" | - |
| 3 | par 3 of 5, sent 1 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The nervous-system outcomes sit on both" | - |
| 4 | par 3 of 5, sent 2 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Diazepam acts at GABA-A and pyrethroids" | - |
| 5 | par 3 of 5, sent 3 of 3 | yours | 110-150 chars | 885 > 225 > pathways | reach (word 4) |
| 6 | par 4 of 5, sent 1 of 5 | yours | <= 40 chars | convergence | is (copula) (word 3) |
| 7 | par 4 of 5, sent 2 of 5 | yours | 160-220 chars | subunits > channels > SCN3A | appear (word 3) |
| 8 | par 4 of 5, sent 3 of 5 | yours | 80-110 chars | TOX21 > acetylcholinesterase > assays | screened (word 5) |
| 9 | par 4 of 5, sent 4 of 5 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Structurally, the 480 cross pairs have" | - |
| 10 | par 4 of 5, sent 5 of 5 | yours | 80-110 chars | Absence > retrieved > family | means (word 5) |
| 11 | par 5 of 5, sent 1 of 3 | yours | 150-200 chars | temazepam > permethrin > permutation | lowers (word 23) |
| 12 | par 5 of 5, sent 2 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The 110 genes counted as shared" | - |
| 13 | par 5 of 5, sent 3 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The arms meet at one level" | - |

## 4.3 The cytochrome bridge

Written in this order. `01_placement.md` gives the sentence count.

**Paragraph layout: 4 blocks - a figure line and the 1 sentence under it, then a paragraph of 5 sentences, then a paragraph of 3 sentences, then a paragraph of 4 sentences.** Write exactly these blocks, in this order, with a blank line between them. Do not break a paragraph into shorter ones and do not run two of them together.

**A paragraph is one line.** Write the sentences of one paragraph on that single line, one after another, separated by a space. Two rows with the same `par` number are the same paragraph and so go on the same line. Press return twice only when the `par` number changes. Do not end a line inside a paragraph, and do not write each sentence on a line of its own.

| # | Paragraph | | Limit | Must use, in this order | Verb |
|---|---|---|---|---|---|
| 1 | par 1 of 4, sent 1 of 1 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "F8 shows records per cytochrome isoform" | - |
| 2 | par 2 of 4, sent 1 of 5 | yours | 60-80 chars | P450 > family > body | clears (word 8) |
| 3 | par 2 of 4, sent 2 of 5 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "If an insecticide ingredient blocks one" | - |
| 4 | par 2 of 4, sent 3 of 5 | yours | 240-330 chars | members > assay > curation | reach (word 12) |
| 5 | par 2 of 4, sent 4 of 5 | yours | 180-250 chars | 437 > 102 > inhibitor | gives (word 16) |
| 6 | par 2 of 4, sent 5 of 5 | yours | <= 40 chars | None > interaction | is (copula) (word 2) |
| 7 | par 3 of 4, sent 1 of 3 | yours | 190-260 chars | products > insects > induction | added (word 3) |
| 8 | par 3 of 4, sent 2 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "How strongly it blocks the human" | - |
| 9 | par 3 of 4, sent 3 of 3 | yours | 150-200 chars | rank > value > patents | looks (word 7) |
| 10 | par 4 of 4, sent 1 of 4 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Turning that potency into a statement" | - |
| 11 | par 4 of 4, sent 2 of 4 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "EPA declined to quantify the mechanism" | - |
| 12 | par 4 of 4, sent 3 of 4 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "In mammals it does operate: 4" | - |
| 13 | par 4 of 4, sent 4 of 4 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Every partner in those papers lies" | - |

## 4.4 The named combination and why synergy is plausible

Written in this order. `01_placement.md` gives the sentence count.

**Paragraph layout: 5 blocks - a figure line and the 1 sentence under it, then a table placeholder and the 1 sentence under it, then a paragraph of 3 sentences, then a paragraph of 3 sentences, then a paragraph of 2 sentences.** Write exactly these blocks, in this order, with a blank line between them. Do not break a paragraph into shorter ones and do not run two of them together.

**A paragraph is one line.** Write the sentences of one paragraph on that single line, one after another, separated by a space. Two rows with the same `par` number are the same paragraph and so go on the same line. Press return twice only when the `par` number changes. Do not end a line inside a paragraph, and do not write each sentence on a line of its own.

| # | Paragraph | | Limit | Must use, in this order | Verb |
|---|---|---|---|---|---|
| 1 | par 1 of 5, sent 1 of 1 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "F9 shows that 434 of the" | - |
| 2 | par 2 of 5, sent 1 of 1 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "T4 lists the evidence on each" | - |
| 3 | par 3 of 5, sent 1 of 3 | yours | 160-220 chars | CYP3A > alprazolam > buprenorphine | substrates (word 17) |
| 4 | par 3 of 5, sent 2 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Inhibitor and substrate are both present," | - |
| 5 | par 3 of 5, sent 3 of 3 | yours | 60-80 chars | source > exposure > estimate | measured (word 3) |
| 6 | par 4 of 5, sent 1 of 3 | yours | 130-180 chars | redocking > 5TE8 > 2.0 | failed (word 3) |
| 7 | par 4 of 5, sent 2 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Read across poses, PBO's methylenedioxyphenyl group" | - |
| 8 | par 4 of 5, sent 3 of 3 | yours | <= 60 chars | consistency > checks > binding | are (copula) (word 2) |
| 9 | par 5 of 5, sent 1 of 2 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The mechanism is plausible and supported" | - |
| 10 | par 5 of 5, sent 2 of 2 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "What the data reach is the" | - |

## 4.5 What can be quantified: concentration addition

Written in this order. `01_placement.md` gives the sentence count.

**Paragraph layout: 3 blocks - a figure line and the 1 sentence under it, then a paragraph of 5 sentences, then a paragraph of 3 sentences.** Write exactly these blocks, in this order, with a blank line between them. Do not break a paragraph into shorter ones and do not run two of them together.

**A paragraph is one line.** Write the sentences of one paragraph on that single line, one after another, separated by a space. Two rows with the same `par` number are the same paragraph and so go on the same line. Press return twice only when the `par` number changes. Do not end a line inside a paragraph, and do not write each sentence on a line of its own.

| # | Paragraph | | Limit | Must use, in this order | Verb |
|---|---|---|---|---|---|
| 1 | par 1 of 3, sent 1 of 1 | yours | 80-110 chars | F10 > orders > magnitude | shows (word 2) |
| 2 | par 2 of 3, sent 1 of 5 | yours | 130-180 chars | ICE > thresholds > CCTE | holds (word 2) |
| 3 | par 2 of 3, sent 2 of 5 | yours | 120-170 chars | concentration-addition > 1.079 > 20.86 | ranges (word 11) |
| 4 | par 2 of 3, sent 3 of 5 | yours | 50-70 chars | ratio > 0.171 > 23.22 | spans (word 5) |
| 5 | par 2 of 3, sent 4 of 5 | yours | 80-110 chars | sum > 1.0 > 0.5 | is (copula) (word 4) |
| 6 | par 2 of 3, sent 5 of 5 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "This is a prediction under the" | - |
| 7 | par 3 of 3, sent 1 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The cytotoxicity guard removes 413 of" | - |
| 8 | par 3 of 3, sent 2 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "None of the 117 drug-side rows" | - |
| 9 | par 3 of 3, sent 3 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The prediction cannot extend beyond diazepam:" | - |

## 4.6 What is absent from the measured record

Written in this order. `01_placement.md` gives the sentence count.

**Paragraph layout: 3 blocks - a figure line and the 1 sentence under it, then a paragraph of 3 sentences, then a paragraph of 4 sentences.** Write exactly these blocks, in this order, with a blank line between them. Do not break a paragraph into shorter ones and do not run two of them together.

**A paragraph is one line.** Write the sentences of one paragraph on that single line, one after another, separated by a space. Two rows with the same `par` number are the same paragraph and so go on the same line. Press return twice only when the `par` number changes. Do not end a line inside a paragraph, and do not write each sentence on a line of its own.

| # | Paragraph | | Limit | Must use, in this order | Verb |
|---|---|---|---|---|---|
| 1 | par 1 of 3, sent 1 of 1 | yours | 210-290 chars | F11 > 2.1 > 0.0 | shows (word 2) |
| 2 | par 2 of 3, sent 1 of 3 | yours | 120-170 chars | deltamethrin > chlordiazepoxide > Crofton > (Crofton et al., 1987) | et (word 23) |
| 3 | par 2 of 3, sent 2 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The row does not survive reading:" | - |
| 4 | par 2 of 3, sent 3 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Searching again in pharmacokinetic vocabulary adds" | - |
| 5 | par 3 of 3, sent 1 of 4 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Measured synergy does exist, measured by" | - |
| 6 | par 3 of 3, sent 2 of 4 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Of 1,539 screened records, 140 report" | - |
| 7 | par 3 of 3, sent 3 of 4 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The clearest case inside this grid" | - |
| 8 | par 3 of 3, sent 4 of 4 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "So the method that would establish" | - |

## 4.7 Individual differences and psychiatric disease

Written in this order. `01_placement.md` gives the sentence count.

**Paragraph layout: 5 blocks - a figure line and the 1 sentence under it, then a table placeholder and the 2 sentences under it, then a paragraph of 4 sentences, then a paragraph of 3 sentences, then a paragraph of 6 sentences.** Write exactly these blocks, in this order, with a blank line between them. Do not break a paragraph into shorter ones and do not run two of them together.

**A paragraph is one line.** Write the sentences of one paragraph on that single line, one after another, separated by a space. Two rows with the same `par` number are the same paragraph and so go on the same line. Press return twice only when the `par` number changes. Do not end a line inside a paragraph, and do not write each sentence on a line of its own.

| # | Paragraph | | Limit | Must use, in this order | Verb |
|---|---|---|---|---|---|
| 1 | par 1 of 5, sent 1 of 1 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "F12 shows these reflect how reports" | - |
| 2 | par 2 of 5, sent 1 of 2 | yours | 210-290 chars | ROC > AUC > 0.7892 | reach (word 5) |
| 3 | par 2 of 5, sent 2 of 2 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "All three models share one limitation," | - |
| 4 | par 3 of 5, sent 1 of 4 | yours | 150-200 chars | Age > 75+ > 8.6 > (openFDA FAERS) | is (copula) (word 2) |
| 5 | par 3 of 5, sent 2 of 4 | yours | 90-120 chars | men > 2.30 > women | mention (word 4) |
| 6 | par 3 of 5, sent 3 of 4 | yours | 80-110 chars | differences > frequency > incidence | are (copula) (word 2) |
| 7 | par 3 of 5, sent 4 of 4 | yours | 110-150 chars | Body > weight > 2.28 | mention (word 12) |
| 8 | par 4 of 5, sent 1 of 3 | yours | 130-180 chars | 24.2 > 16.7 > 7.0 | examined (word 5) |
| 9 | par 4 of 5, sent 2 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "An odds ratio above one is" | - |
| 10 | par 4 of 5, sent 3 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Against that comparator the psychiatric terms" | - |
| 11 | par 5 of 5, sent 1 of 6 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The genetic basis is documented on" | - |
| 12 | par 5 of 5, sent 2 of 6 | yours | 90-130 chars | ClinPGx > 1,699 > 115 > (ClinPGx) | holds (word 2) |
| 13 | par 5 of 5, sent 3 of 6 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "OPRM1 leads (250 annotations across 10" | - |
| 14 | par 5 of 5, sent 4 of 6 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Only 9 annotations reach level 1A" | - |
| 15 | par 5 of 5, sent 5 of 6 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The FDA pharmacogenetic table (147 associations," | - |
| 16 | par 5 of 5, sent 6 of 6 | yours | 100-140 chars | cytochrome > bridge > finding | rests (word 9) |

## 5 Discussion

Written in this order. `01_placement.md` gives the sentence count.

**Paragraph layout: 6 blocks - a figure line and the 1 sentence under it, then a paragraph of 3 sentences, then a paragraph of 6 sentences, then a paragraph of 2 sentences, then a paragraph of 2 sentences, then a paragraph of 2 sentences.** Write exactly these blocks, in this order, with a blank line between them. Do not break a paragraph into shorter ones and do not run two of them together.

**A paragraph is one line.** Write the sentences of one paragraph on that single line, one after another, separated by a space. Two rows with the same `par` number are the same paragraph and so go on the same line. Press return twice only when the `par` number changes. Do not end a line inside a paragraph, and do not write each sentence on a line of its own.

| # | Paragraph | | Limit | Must use, in this order | Verb |
|---|---|---|---|---|---|
| 1 | par 1 of 6, sent 1 of 1 | yours | 120-160 chars | F14 > claim > project | holds (word 14) |
| 2 | par 2 of 6, sent 1 of 3 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Why the measurement is missing is" | - |
| 3 | par 2 of 6, sent 2 of 3 | yours | 130-180 chars | Controlled-substance > scheduling > accounts | screened (word 14) |
| 4 | par 2 of 6, sent 3 of 3 | yours | 180-240 chars | phenobarbital > neurotoxicity > battery | reached (word 15) |
| 5 | par 3 of 6, sent 1 of 6 | yours | 60-80 chars | limitations > bound > kinds | are (copula) (word 9) |
| 6 | par 3 of 6, sent 2 of 6 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Coverage: one arm is measured far" | - |
| 7 | par 3 of 6, sent 3 of 6 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Independence: the potency carrying the mechanism" | - |
| 8 | par 3 of 6, sent 4 of 6 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Exposure: no human PBO concentration, no" | - |
| 9 | par 3 of 6, sent 5 of 6 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The assay battery: the one quantitative" | - |
| 10 | par 3 of 6, sent 6 of 6 | yours | 190-260 chars | denominator > hand > 109 | found (word 32) |
| 11 | par 4 of 6, sent 1 of 2 | yours | <= 50 chars | None > defect > retrieval | is (copula) (word 4) |
| 12 | par 4 of 6, sent 2 of 2 | yours | 100-140 chars | gap > result > value | measured (word 9) |
| 13 | par 5 of 6, sent 1 of 2 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The assignment asks for hypotheses on" | - |
| 14 | par 5 of 6, sent 2 of 2 | yours | <= 40 chars | countermeasure | measured (word 4) |
| 15 | par 6 of 6, sent 1 of 2 | yours | <= 60 chars | analysis > data > literature | is (copula) (word 2) |
| 16 | par 6 of 6, sent 2 of 2 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "It involved no handling of any" | - |

## 6 Conclusion

Written in this order. `01_placement.md` gives the sentence count.

**Paragraph layout: 1 block - a paragraph of 5 sentences.** Write exactly these blocks, in this order, with a blank line between them. Do not break a paragraph into shorter ones and do not run two of them together.

**A paragraph is one line.** Write the sentences of one paragraph on that single line, one after another, separated by a space. Two rows with the same `par` number are the same paragraph and so go on the same line. Press return twice only when the `par` number changes. Do not end a line inside a paragraph, and do not write each sentence on a line of its own.

| # | Paragraph | | Limit | Must use, in this order | Verb |
|---|---|---|---|---|---|
| 1 | par 1 of 1, sent 1 of 5 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "Three claims, in descending order of" | - |
| 2 | par 1 of 1, sent 2 of 5 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "No cross-domain synergy was measured, and" | - |
| 3 | par 1 of 1, sent 3 of 5 | **fixed** | - | the sentence in `03_core_sentences.md` that begins "The two arms converge at cytochrome" | - |
| 4 | par 1 of 1, sent 4 of 5 | yours | 180-250 chars | combinations > sum > 1.0 | states (word 23) |
| 5 | par 1 of 1, sent 5 of 5 | yours | 90-120 chars | diversity > negatives > silence | made (word 3) |

