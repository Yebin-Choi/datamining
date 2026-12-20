# report/

The deliverable. This folder holds only what the report itself uses.

| | |
|---|---|
| `figures/` | 12 figures, F1–F12. Placement is fixed by the skill, not chosen while writing. Three earlier figures were taken out of the report and kept in `experiment/figures_not_in_report/` |
| `tables/` | 5 tables, T1–T5 |
| `self_review.md` | The writing model's own pass over `06_review_checklist.md`, one row per check. Written at the end of the run, before the report is called finished. A row reading **cannot check here** is deliberate: figure resolution, for one, is set when the PNG is written and is not visible in the text |

The report file is written here by `scripts/70_render_report.py`. It is **generated from
the skill**, not written by hand — if its prose is wrong, the fix belongs in
`skill/neuro-mixture-toxicity-report/`, and the report is regenerated.

Every figure and table here is declared in the skill's manifests
(`skill/neuro-mixture-toxicity-report/inputs/figure_manifest.json` and
`table_manifest.json`) with the section it belongs to. A file here that the manifests do
not declare is a mistake; earlier drafts had one, and it was moved to `experiment/`.

Superseded figures and an earlier report of a different study are kept under
`experiment/`, not here, so that this folder can be read as the submission.
