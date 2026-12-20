# Checklist: run this before you call the report finished

Work through every item and state its result. An item you cannot check is a failed item, not a passed one. When something fails, fix it and run the whole list again, because a fix in one section often breaks a count in another.

## A. The document is complete and was not cut off

1. Every section is saved as its own file under `sections/`, and `python scripts/assemble_report.py` ran and reported no missing section, no unplaced file, no section claimed by two files, and no missing or misshapen figure or table. Report its output in full. If it named anything, that is a failed item: write the section and run it again, and never hand-write `report.md`, which the next assemble would discard.
1a. All eight level-two headings are present in the assembled `report.md`, in the order `01_placement.md` gives, and so is every subsection under them.
2. No section ends mid-sentence. Read the last sentence of each section: if one stops without a full stop, that response was truncated and the section must be rewritten.
3. The reference list is present, after the body, and every `(key)` in the body matches an entry in it.
4. `python scripts/make_docx.py report.md Datamining_report.docx` ran after the assemble, and
    `Datamining_report.docx` exists with that exact name and opens. Its printed counts match
    the manifests: 14 figures and 5 tables. A count short of those means a figure line or a
    table placeholder was dropped or written in the wrong shape, and the document is missing
    that figure or table with nothing in it to say so.

## B. Length

5. Every section is inside its word bounds. State the count and the bounds for each; do not state a count you did not take.
6. The prose total is inside the whole-report bounds.
7. The body is at most 20 pages. References are outside that limit.

## C. Numbers

8. Every number in the body appears in `inputs/facts.json`. Check them one at a time. A number that is not there was invented, and inventing one is the worst defect this report can have.
9. A count stated in the text agrees with the table or figure it points at. Where the text says a table lists twenty of something, the table has twenty rows.
10. No table row was typed by hand. Every table is a placeholder line whose rows the builder reads from its CSV.
11. No citation, DOI or PMID was invented. Every citation label names an entry of
    `inputs/references.json`, and a label that names nothing there is left unnumbered in the
    finished document with nothing to announce the failure.
11a. The report ends with its References section: the lead paragraph, then every entry of
    `inputs/references.json` in the order given, each as `- **(label)** entry`, none
    rewritten, none added, none dropped. The section was written, not assumed: check that it
    is there, because nothing downstream adds it and it is a graded item in its own right.
11b. Each section carries the number of citations its row in `01_placement.md` gives.

## D. Figures and tables

12. Every figure and table named in `01_placement.md` is present, and nothing else is.
13. Each one sits in the section that file assigns it, immediately after the paragraph that first uses it.
14. **Each introducing sentence describes what its figure actually draws.** Check the figure itself, not your memory of it: the right quantity, the right direction, the right subset. A sentence saying most of something when the figure shows few is the defect a grader finds first.
15. No introducing sentence repeats its caption.
16. No `T<n>:` placeholder text survives in the built document.

## E. Claims

17. Every claim carries a verb of the right strength for its evidence grade, by `05_predicates.md`. An annotation is never written as a measurement, a correlation never as a mechanism, a count never as weight of evidence.
18. Every absence is written as an absence from the records, not as proof that the thing does not exist.
19. No two sections make the same point. Where a result must be referred to again, the later mention points back and does not restate it.
    The 5 Discussion roll-up is the one exception, as `02_content.md` sets out.
20. No section contradicts another. The conclusion in particular says the same thing as the results it rests on, in the same order of strength.

## F. Words

21. The terms in `04_keywords.md` appear in the form that file gives, and the terms it bans do not appear at all.
22. The writing follows `06_sentence_form.md` and `07_style.md`: no first person, no rhetorical questions, no filler openers, no adjective standing in for a number.
23. Every term a reader outside the field would not know is explained where it first appears.

## G. Last

24. Run `python scripts/check_report.py`. It checks the finished report against the manifests and `inputs/references.json`: the headings, truncation, every figure and its caption, every table placeholder, numbers that appear in no input file, forbidden phrases, first person, how many reference entries the body cites, and any citation label that names no entry. Report its output in full and fix whatever it fails.

25. Run `python scripts/check_consistency.py`. It compares the skill's own files against each other and against the manifests. Report its output in full.

**Neither script passing means the report is done.** They check what a machine can count. They cannot tell whether a caption describes the figure it sits under, whether a predicate matches the strength of its evidence, whether an absence is written as an absence of records, or whether two sections say the same thing twice - and each script ends by printing its own list of what it cannot check. Items 1 to 23 are not covered by running them. On a real run a model worked through this list and reported all of it as passing while the body was writing in the first person and citing none of its twenty references; the scripts found both in a second. Report what you checked, not what you intended to check, and where an item says to state a count, state the count you took.
