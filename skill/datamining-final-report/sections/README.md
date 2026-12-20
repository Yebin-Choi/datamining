# sections/

One file per section of the report. Nothing else.

A section is written in its own response, and it has to be saved before the next
section is written. It is saved **here**, as its own file, and never into
`report.md`: a write replaces a file, so writing section after section into
`report.md` leaves a document holding only the sections written last. That has
already destroyed one run's report, which ended with nothing but the conclusion
and the references.

Name the file after the section's number, as `4.3.md`, and `abstract.md` or
`references.md` for the two that have none. The name is a convenience: the
assembler places a section by the heading written inside the file, so a file
whose first line is `### 4.3 The cytochrome bridge` lands in the right place
whatever it is called.

Write a section once. If you have to redo one, overwrite that one file; no other
file is touched, and nothing you have already written is at risk.

When every section is here, run:

    python scripts/assemble_report.py

It writes `report.md` in the order `reference/01_placement.md` gives, inserts the
numbered parent headings, and names any section still missing.
