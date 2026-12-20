# Skill verification harness

Two tests that must both pass after **any** change to
`skill/neuro-mixture-toxicity-report/` or to `scripts/60_run_solar.py`. They
exist because the previous generation of these scripts lived in a session
scratchpad and was lost, and rebuilding them cost most of a session.

Run from the repository root (`final/`):

```
..\.venv\Scripts\python.exe -I experiment\skill_tests\faithful_draft_test.py
..\.venv\Scripts\python.exe -I experiment\skill_tests\negative_tests.py
```

`faithful_draft_test.py` builds a draft straight from the claim register -
every fact sentence and every guard verbatim, one connective sentence a
section, figures as Markdown image lines, tables as caption lines - and runs
`check()` over it. Almost no prose means almost nothing to criticise, so any
critical issue it reports is a defect in the skill or in a check, not in
writing. It also writes `faithful_draft.md` beside itself, which the negative
tests mutate.

`negative_tests.py` plants one defect at a time and asserts that the matching
check fires. A check that does not fire is worth nothing, and several in this
project did not fire for weeks.

## Expected result, 2026-12-20

| | |
|---|---|
| Faithful draft | 9,705 words against a 10,280 budget; 1 critical, 1 minor |
| Negative tests | 22 fired, 1 baseline noise, 0 missed |

Two issues are **expected** on the faithful draft and are not defects:

* `C28_required_content_near_page_limit` (minor) reports that the facts and
  their guards alone are 9,025 words. That is the finding, not a fault; it is
  what the length levers answer.
* `C31_proportion_read_as_incidence` (critical) fires because the faithful
  draft writes no prose, and the sentence C6 requires in section 4.7 is prose
  the writer composes. `C5e` behaved the same way in the previous generation of
  this harness. A real draft satisfies it;
  `02_structure_and_placement.md` gives the sentence to write.

Run them after the mutation harness too: `negative_tests.py` reads the
`faithful_draft.md` that the first script writes, so run them in that order.
