# experiment/

What this project did, and what it got wrong. The analysis outputs themselves are in
`data/`; the figures the report uses are in `report/figures/`.

| File | What it is |
|---|---|
| `attempts_log.md` | The record of attempts and mistakes, one numbered row each. It holds what was fixed **and what was not** |
| `claims.csv` | Every claim this repository makes. Each carries its evidence file, a guard saying how the claim could be overstated, and how to recompute it |
| `claims_summary.csv` | Counts by source, kind and verdict |
| `claim_verdicts_*.csv` | Verdicts written by the critic. The claim register does not write here |
| `report_design.md` | The report design: sections, and which figure and table goes where |
| `design_ko.md` | The Korean design document |
| `critic_protocol_ko.md` | The standard the claims are re-examined against |
| `per_file_provenance.csv` | Source provenance one row per collected file, all 258. Supporting evidence for database diversity; too long for the report body |
| `logs/` | Per-layer run records |

## Not part of the submission

Three folders hold work that has been replaced. They are kept rather than deleted, because
the assignment asks for the record of attempts — but **they must not be read as the
submission**, and each carries its own README saying so.

| Folder | Why it is here |
|---|---|
| `report_superseded/` | An earlier report of a **different study** (12 opioids × 15 benzodiazepines, 180 pairs, respiratory depression). Reading it as the submission would describe the wrong project |
| `skill_superseded/` | Fifteen earlier versions of the skill, kept so the revisions can be read as a diff |
| `figures_superseded/` | Figures from earlier drafts, replaced after review |

## Reading order

1. `attempts_log.md` first. There is more here about what went wrong than about what came out.
2. Then the rows of `claims.csv` whose `claim_kind` is `negative` — the things that were
   **not** found, which are the largest group in this project.
3. Then `measurement` and `derived`.

## One caution

The `guard` column in `claims.csv` is not decoration. It records how each claim could be
overstated, and it is meant to be read before the claim it qualifies, not after.
