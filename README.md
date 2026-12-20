# Shared Neurotoxicity Targets Between Scheduled CNS Depressants and Household Insecticides

Data-mining term project. Every number in the report is produced by the scripts in
`scripts/` from the files in `data/`, and the report itself is written by
**Solar Pro 4** from the instructions in `skill/`.

## What this study asks

Two groups of substances reach the same nervous system by different routes:
internationally scheduled CNS depressant medicines, taken deliberately, and household
insecticide ingredients, met as residue. No authority assesses them together. Do they
converge on the same genes, proteins and pathways; is there a mechanism by which
co-exposure could matter; and does the measured record contain anything that settles it?

The unit of analysis throughout is a **gene, protein, pathway or enzyme reaction shared
across the two arms**. The insecticides are one arm of a comparison, not the subject.

**What this is not.** No experiment in this project mixed the two. Nothing here is an
incidence, a risk, or evidence of causation, and nothing here is clinical advice.

## What the report concludes

Three claims, in descending order of how well the data support them.

1. **Concentration addition is enough to raise a concern.** Combined exposure crosses the
   regulatory default null model for some pairs — a prediction under that model, not a
   measurement.
2. **The two arms converge on shared genes.** Of 480 cross pairs, 338 have a gene on both
   sides, and 247 of those share a gene in the neurotoxicity reference set. Convergence is
   strongest at GABA-A receptor subunits, voltage-gated sodium channels and cytochrome
   P450.
3. **Database diversity is what makes the convergence visible.** No single database
   carries it; 22 databases through 44 access routes each supply a part.

**What was looked for and not found.** No measured cross-domain synergy. Across the whole
literature layer exactly one record pairs a substance from each arm, and hand audit
overturned it. The report states this as a result, not as a gap in effort.

## Folders

| Folder | Contents |
|---|---|
| `data/` | Extracts from each database, one file per question asked. `_manifest.csv` describes every file: source, record unit, and its single most important limitation. `_input_validation.csv` records the per-file checks and which files are excluded. |
| `scripts/` | Collection and analysis scripts, numbered in execution order. The layer number in a filename is the order it runs in. |
| `skill/` | The instructions Solar Pro 4 reads to write the report: `datamining-final-report/`, holding `SKILL.md`, nine reference files read in a fixed order, the four input files that carry every number, and the scripts that assemble and check the document. `opencode.json` at the top of this folder points opencode here, so the skill is found with no setup. |
| `report/` | The deliverable. `Datamining_report.docx` is the Word file that is handed in, with `Datamining_report.pdf` beside it; `report.md` is the Markdown it was rendered from. Also `figures/` (14 PNG used by the report) and `tables/` (5 CSV). The body is 15 pages of the 20 allowed, and the references follow outside that limit. |
| `experiment/` | The working record: design document, attempt log, claim register with verdicts, run logs, and every superseded artefact. |
| `refs/` | The bibliography. |

Four folders under `experiment/` hold work that is **not** part of the submission and must
not be read as if it were: `report_superseded/`, `skill_superseded/`,
`figures_superseded/` and `logs/`. Each carries its own README saying why.

### Scale, as of the last full run

| | |
|---|---|
| Collected files | 258, holding 902,287 rows |
| Evidence table | 68,530 records across 42 relation types; 58,983 usable |
| Databases | 22, reached through 44 access routes |
| Facts available to the report | 92 |

## Running it

```bash
python -m venv .venv
.venv/Scripts/activate          # Windows;  source .venv/bin/activate on macOS/Linux
pip install -r requirements.txt
```

No API key is needed to reproduce the analysis, tables or figures: every collected file is
committed, including the caches. A key is needed only to re-collect FAERS from scratch
(`OPENFDA_API_KEY` — the unkeyed limit of 1,000 requests a day cannot finish it) or to
regenerate the report prose (`UPSTAGE_API_KEY`). See `.env.example`.

Scripts are idempotent and collection scripts resume. Run them in filename order from this
directory, ending with:

```bash
python scripts/99_build_manifest.py     # record what every file now contains
python scripts/09_validate_inputs.py    # then validate it
```

The validation gate runs **after** collection, not before: it reads the manifest that
`99` writes.

## Regenerating the report

The report is generated, not written by hand. **If its prose is wrong, the fix belongs in
the skill, not in the report file.**

The report is written by **Solar Pro 4 reading the skill `datamining-final-report`**. Open
opencode in this folder and call the skill by name:

```
@datamining-final-report
```

`opencode.json` in this folder points opencode at `skill/`, so the skill is found here with
no setup. It writes one section at a time into
`skill/datamining-final-report/sections/`, then builds the document:

```bash
python skill/datamining-final-report/scripts/assemble_report.py
python skill/datamining-final-report/scripts/make_docx.py report.md Datamining_report.docx
```

`assemble_report.py` joins the saved sections in the order the skill gives and **names any
section still missing**, so a run that stops partway is continued, not restarted: call the
skill again and it writes only what is missing.

The settings the skill is written for are at the top of its `SKILL.md`: model `solar-pro-4`,
context `524288`, `reasoning_effort: max`.

The numbers the report may use are fixed in `skill/datamining-final-report/inputs/`
(`facts.json`, `figure_manifest.json`, `table_manifest.json`, `references.json`). Those four
files are the only source of a number, a figure, a table or a citation, and they are built
from `experiment/claims.csv` by `skill/datamining-final-report/scripts/build_inputs.py`.

## Where the detail lives

| Question | File |
|---|---|
| Where did this file come from, and what is wrong with it? | `data/_manifest.csv` |
| What was tried, what failed, and why? | `experiment/attempts_log.md` |
| What is every number in the report, and what qualifies it? | `experiment/claims.csv` |
| What does the report cite? | `refs/bibliography.md` |
| What is the report required to contain? | `skill/datamining-final-report/reference/02_content.md` |
| What must each section's wording and length be? | `skill/datamining-final-report/reference/01_placement.md` |
| Which sentences are fixed word for word, and why? | `skill/datamining-final-report/reference/03_core_sentences.md` |

No unattributed or blog-type source is used. Every bibliography entry carries an issuing
body or an author; entries that could not be attributed were removed rather than left with
a blank field.
