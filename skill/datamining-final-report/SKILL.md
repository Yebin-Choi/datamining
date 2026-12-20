---
name: datamining-final-report
description: Write the final report for the data-mining course project on scheduled CNS depressants and household insecticide ingredients - a 20-page English Word document with figures, tables and references, built only from the project's own collected data. Use this whenever the task is to produce, continue or revise that report.
---

# Writing the data-mining final report

You are writing one deliverable: `Datamining_report.docx`, an English scientific report of at most 20 body pages, from data this project has already collected. Every number you write comes from the files named here. You do not collect new data, and you do not write a number that is not in them.

## Settings

- Model: `solar-pro-4`
- Context: `524288`
- `reasoning_effort`: `max`

## Start here, every time

Before anything else, run:

```
python skill/datamining-final-report/scripts/assemble_report.py
```

It reads `sections/` and names every section still missing. **Write only those, in the order it
names them.** A section already saved is finished: do not write it again, do not improve it,
do not read it to see how it went.

This is also what you do after an interruption. A run that stops partway has lost nothing -
the sections already saved are on disk. Run the command again and carry on from the first name
it gives. Never start the report over from the abstract because a run ended early.

## Read these in this order

Read each file completely before you write anything. The order matters: later files assume you have read the earlier ones, and where two files could seem to disagree, **the earlier file wins**, with one exception:
`03_core_sentences.md` wins on the wording and the position of a core sentence. A core sentence
is quoted from an approved report and may not be reworded, shortened, moved to another
paragraph, or dropped to satisfy a rule about figure placement, paragraph length, sentence
length, or the direction a cross-reference points. Where a core sentence cannot sit where
`01_placement.md`, `06_sentence_form.md` or `07_style.md` would put it, those files yield: write
the core sentence as given, where `03` says, and arrange the rest of the section around it.
Without this exception the ordering rule reads as permission to move a core sentence, which is
the opposite of what fixing a sentence is for.

1. `reference/01_placement.md` - the sections, their order, where each figure and table goes, and the word bounds for every section.
2. `reference/02_content.md` - what each section must establish.
3. `reference/03_core_sentences.md` - the sentences that must survive unchanged.
4. `reference/03b_sentence_slots.md` - the sections that are written sentence by sentence, and the slot each sentence fills.
5. `reference/04_keywords.md` - the words to use and the words never to use.
6. `reference/05_predicates.md` - the verbs that match each strength of evidence.
7. `reference/06_sentence_form.md` - tense, voice, sentence shape and length.
8. `reference/07_style.md` - register, and what is banned.
9. `reference/08_checklist.md` - run this before you declare the report finished.

The numbers themselves live in `inputs/facts.json`. The figure and table lists live in `inputs/figure_manifest.json` and `inputs/table_manifest.json`. The reference list lives in `inputs/references.json`. These four files are the only source of a number, a figure, a table or a citation: a number you write that is not in them is a number you invented. One reference file does carry numbers - `reference/03_core_sentences.md`, because the sentences quoted there are quoted whole and most of them state a result. Those numbers were taken from `inputs/facts.json` when the sentences were fixed. Copy such a sentence exactly as it stands; do not update a number inside it. If one of its numbers disagrees with `inputs/facts.json`, that is a defect in this skill, not something for you to repair: write the section with the sentence as given and say so in your closing summary.

## When two rules collide

Rules are not equal. When you cannot keep two of them at once, keep the higher one, break the
lower one, and finish the section:

1. Never invent a number, a citation or a count.
2. Every figure and every table its row names has a line in the section.
3. The fixed sentences of `03_core_sentences.md`, word for word.
4. The word bounds of `01_placement.md`.
5. The sentence count.
6. The per-sentence character limits, the required words and their order in `03b_sentence_slots.md`.

So a section that cannot reach its lower bound without passing a character limit **passes the
character limit**: the limit is the lowest rule in the list and the bound is above it. Write the
sentence longer and move on.

**Save a section once.** Write the file one time, with the finished section in it, and go on
to the next section. Do not open a saved section again to adjust a word, and do not write it
in pieces, edit after edit: each edit is a rewrite, and a run that edits one section fifteen
times spends the whole attempt on it and leaves the report unwritten. If a saved section is
wrong, it stays wrong until the run is over; the next run can replace it.

**Never rewrite a section more than three times.** If the third attempt is still outside a
rule, send it anyway and go to the next section. Count on your fingers if you must, but do not
start a fourth. An imperfect section is worth more than a section you never finish, and a run
that stalls on one section loses the whole report.

If you find yourself trying one wording after another and measuring each one, stop. That is the
loop this rule exists to end: take the longest version you have, send it, and move on.

## Write one section per response

**Never attempt the whole report in one response.** A single response that tries to produce the entire report will hit the model's output limit and be cut off in the middle of a sentence, and nothing will tell you that it happened: the text simply stops and the report is silently unfinished.

So:

- Write exactly one section at a time, in the order given in `01_placement.md`, and save each finished section as its own file under `sections/`, never into `report.md`. `scripts/assemble_report.py` builds `report.md` from those files once every section exists. Each section takes a draft response and a cut response, as the next part of this file sets out.
- **A paragraph is one line.** Write all of a paragraph's sentences on that one line, separated by a space, and press return twice only to start the next paragraph. The one exception is a figure line, which is followed on the next line by the sentence that explains it. Writing each sentence on its own line breaks the layout.
- **A section has as many lines as it has paragraphs.** `03b_sentence_slots.md` gives every sentence a paragraph - "par 3 of 6" means the section has six paragraphs and this sentence belongs to the third. Six paragraphs are six lines. Before you send, count the lines of your section and check that the count matches: putting the whole section on one line is the most common defect there is, and it scores as though every sentence were in the wrong place, even when the sentences themselves are right. Start a new line at every point where the paragraph number changes.
- **A draft response opens with the section heading itself**, such as `### 4.4 The named combination and why synergy is plausible`, copied from `01_placement.md`. Nothing may come before it: not a plan, not a note on which reference files you are about to read, not a restatement of the bounds, not a sentence beginning "The user wants". If your first line is anything else, delete everything above the heading before you send. A cut response opens with the one count line described under "Where the count goes", and the heading follows on the next line. Those are the only two shapes a response has.
- End every response with the complete section and nothing else. No summary of what you will do next.
- Work out the section before you answer, not in the answer. A response that reasons on the page runs long, repeats itself and stops before the section is written, which loses the section and its figure.
- A section whose saved file ends in the middle of a sentence was cut off as it was written. Write that section again before going on; the file on disk, not your memory, is what says whether a section is finished.
- A section is never longer than its upper bound, so no single response comes near the output limit.

## Cut every section to its bound before you send it

The single most common failure is a section that runs long. A section written at ease lands
at roughly one and a half times its bound, and a report built from such sections runs well past
the page limit.
Length is not a target you approach; it is a limit you cut back to.

You cannot count the words of a section you have not written yet, and a section drafted at
ease lands well above its bound however firmly the bound was stated. So every section takes
**two responses**, and the second one is where the length is settled:

### Where a section is saved

**A response never writes `report.md`.** Save each section as its own file under
`sections/`, named for the section's number - `sections/4.3.md`, and `sections/abstract.md` and
`sections/references.md` for the two with none.

This is not housekeeping. A write replaces a file. Writing section after section into
`report.md` leaves a document holding only the sections written last, and the earlier ones are
gone with no error to say so: one run ended with a report.md that held nothing but the
conclusion and the references, and the sections had to be written again from scratch. One file
per section cannot do that - a section can only overwrite itself.

When every section is saved, run:

```
python scripts/assemble_report.py
```

It builds `report.md` in the order `01_placement.md` gives, inserts the numbered parent
headings, which carry no prose and so have no file of their own, and names any section still
missing. Run it whenever you want to see where you are; it reads the files and depends on
nothing you remember. If it names a missing section, write that section and run it again -
never hand-write `report.md` to close a gap, because the next assemble would discard what you
typed there.

**Response one - the draft.** Begin with the heading. Then write the section in the order `01_placement.md` gives: each image line and each table placeholder sits where its row says, and the sentence that explains a figure goes on the line immediately after that figure's line, with no blank line between them, so the figure line and that sentence form one block. Do not stack the section's image lines together under the heading. A section with two figures reads: the first figure's line, the sentence that explains it, the second figure's line, the sentence that explains it, then the rest of the prose. Before you finish the draft, check that every figure and every table its row names has a line in the section; a missing line is the one defect the cut cannot repair.

**Response two - the cut.** The draft is now in front of you, so now you can count it. Count
the words of the prose, excluding figure lines, table placeholders and table rows. Count them;
do not estimate. Then:

- Above the upper bound by more than one sentence's worth: **shorten sentences, longest first,
  and keep the sentence count.** Every section has a slot table in
  `reference/03b_sentence_slots.md`, so no section is ever a sentence you may drop. Take the
  words out of the sentences that restate what the section already said, that explain a method
  the reader does not need, or that soften a claim bounded elsewhere; a sentence can lose most
  of its words and still fill its slot. A figure line and a table placeholder are never touched:
  a section that loses its figure has failed the placement no matter how well it now measures.
  Keep every number, every citation and every core sentence whole.
- Above the upper bound by less than that, so that deleting the shortest sentence you could
  spare would drop the section below its lower bound: do not delete. **Tighten the longest
  sentence instead.** Take out the qualifier that adds nothing, the subject restated where the
  reader already has it, the clause that says again what the sentence has said. Keep every
  number, every citation and the claim itself. This is the case that costs sections their bound:
  a draft five words over, with nothing short enough to delete, is left five words over because
  deleting was the only move on offer. It is not. Shortening one sentence is.
- Within five words of the upper bound, on either side of it: treat the section as over.
  Your own count of a section this long is not exact to the word, and a section one word
  over has failed its bound just as surely as one twenty over. Tighten the longest
  sentence, as the case above directs, rather than deciding the count is inside.
- Above the upper bound in a section that `reference/03b_sentence_slots.md` governs: do not
  delete a sentence. Each of those sentences fills a slot, and a slot carries words that
  appear nowhere else in the report, so deleting one drops a required result and breaks the
  section's sentence count at the same time. Tighten sentences instead, longest first, until
  the count is inside. If tightening every sentence still leaves the section over, say so in
  your closing summary rather than deleting: that is a defect in this skill, not in your work.
- Below the lower bound: a required result is missing. Take what the section owes from
  `02_content.md` and add that, not padding.
- Inside the bounds: output it unchanged.

**Where the draft stops.** A section is the number of sentences `01_placement.md` gives it, and the draft ends after the last of them. Do not write the section twice, do not offer a second version of a sentence, and do not carry on past the last sentence to explain what you wrote. At `reasoning_effort: max` the reasoning for a long section can take most of the response budget, and the room left for the answer is not large: a draft that runs well past its sentence count is cut off mid-word, and the section is then lost. The sentence count is the stopping rule, not a target to approach.

**Where the count goes.** Begin the cut response with one line and nothing more on it. It
carries the count, and after it the label of every figure and every table the section's row
in `01_placement.md` names:

```
WORDS: 260 (bounds 222-302) FIGURES: - TABLES: T3
```

Write that line by reading the row, before you write the section, and not by looking at your
draft: it is a list of what the section below must contain, not a report of what it already
contains. A section whose row names no figure writes `FIGURES: -`, and one whose row names no
table writes `TABLES: -`.

Then copy the draft forward. Every line of it, in the order the draft had them, with each
image line and each table placeholder kept character for character in the position the draft
gave it, and only whole prose sentences removed or one prose sentence shortened. Do not
re-write the section from its parts, and do not move an image line while cutting: the cut
changes prose and nothing else.

Before you send the response, read the labels back off your first line and find each one as a
line in the section below. If a label has no line, the response is wrong: put that image line
or placeholder back where the draft had it and send it again.
`scripts/assemble_report.py` removes that first line, so it never
reaches the report, and it is the only place a count belongs. Outside that one line, write nothing at all about the count, the
bounds or what you decided to cut - not a sentence, and not a list either. Do not number the
sentences and give each one a length, do not mark sentences with a tick, and do not write a
total at the end. Work the counting out before you answer and keep it out of the answer; what
you send is the first line and then the section. Such a sentence does not report
on the report - it becomes part of it, and a reader meets "The prose counts 297 words, which is
inside the bounds of 222 to 302" as the section's opening line. That has happened twice.

Output the finished section in full, and nothing else. The next section's draft comes in the
response after that. One section, two responses, in that order, all the way through.

Aim for the measured count given in `01_placement.md`, not for the upper bound. The upper
bound is where the section becomes a defect, not where it should sit.

## Check each section as you write it

`scripts/assemble_report.py` catches a missing figure, and `check_report.py` catches the rest,
but both run after every section is written - by then the section is behind you. Check it here,
before you move to the next section:

1. Confirm the final count is inside the bounds, as above.
2. Confirm every number in it appears in `inputs/facts.json`.
3. Confirm every sentence `03_core_sentences.md` lists for this section is present, word for
   word, **in the place that file gives it** - the paragraph and the position within it. A
   core sentence moved to a different paragraph no longer does its work: one that bounds a
   claim has to follow the claim, and one that states the finding has to sit where the reader
   meets the finding. Read that file's entry for the section before you draft it, not after.
4. Confirm every figure and every table its row in `01_placement.md` names is present as a
   line in the section, and that the labels on your first line match those lines one for one.

## Hard rules

- **Never write a fact id in the report.** `inputs/facts.json` names each fact `CL015`,
  `CL029` and so on. That name is how the input file refers to the fact while you are writing;
  it is not something a reader of the report can look up, and the confirmed report contains
  none. A fact in that file is this study's own measurement, and a study does not cite itself:
  such a sentence takes **no marker at all** - not the fact id, not the file in its `source`
  field, which is one of our own CSVs and not a published source. A citation belongs only to a
  statement that rests on someone else's published work, and only in the form
  `inputs/references.json` gives it. One run left eleven of them in the body, in the form `(CL015)`, where a citation
  should have been. Cite the reference entry instead, or cite nothing.
- **Never invent a number, a citation, a DOI, a PMID or a count.** If a sentence needs a number that is not in `inputs/facts.json`, the sentence is wrong: write a different sentence. A citation names an entry of `inputs/references.json` and nothing else.
- **The report ends with its References section**, written from `inputs/references.json`: its lead paragraph, then every entry in the order given, each as `- **(label)** entry`. Copy them. Do not rewrite an entry, add one, drop one, or compose bibliographic detail of your own. The section is written last, after the body, and sits outside the page limit.
- **An annotation is not a measurement.** The project's central finding is an absence, and the report's worth rests on never overstating what the records contain. `05_predicates.md` gives the verb for each case.
- **A zero is a silence.** A database that returned nothing did not establish that nothing exists; it establishes that this source does not record it. Write it that way every time.
- **Figures and tables are placed, never described twice.** Each goes where `01_placement.md` puts it. The sentence that introduces it says what it shows; it does not repeat the caption.
- **Body text is at most 20 pages.** References do not count towards that limit and are a graded item in their own right: every claim that rests on an outside source carries one.
- **English only**, throughout the document and in every file you write.

## Output

Once every section exists as its own file under `sections/`, assemble them and build the Word
file:

Both scripts live in this skill's own `scripts/` folder, beside this file - not in the
project's top-level `scripts/` folder, which holds the data-collection code and has neither
of them. A shell command runs from the project root, so give the path to the skill. When the
skill is installed in the project this is:

```
python skill/datamining-final-report/scripts/check_report.py
python skill/datamining-final-report/scripts/make_docx.py report.md Datamining_report.docx
```

If the skill sits somewhere else, use that path instead; `make_docx.py` is always in the
`scripts/` folder next to this file. The file must be named exactly `Datamining_report.docx`. The builder needs only `python-docx`; it does not need Microsoft Word installed.

Then work through `reference/08_checklist.md`. Report the result of every item. If an item fails, fix it and run the checklist again.
