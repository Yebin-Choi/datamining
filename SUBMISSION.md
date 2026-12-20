# What is in this folder

A copy of everything the project produced, arranged for reading. Nothing here is
the original: `scripts/98_make_submission.py` copies the working tree into
`submission/` and leaves every original where it was.

## Read in this order

| | |
|---|---|
| `report/datamining_report.docx` | **The report.** The deliverable. |
| `report/datamining_report.pdf` | The same, paginated as submitted. |
| `README.md` | What the study asks, and what it concludes. |
| `skill/neuro-mixture-toxicity-report/` | The instructions the report was written from. Seven files. |
| `report/figures/`, `report/tables/` | Every figure and table, as generated. |
| `scripts/` | The pipeline, numbered in the order it runs. |
| `data/` | What the queries returned. |
| `refs/bibliography.md` | Every source collected, cited or not. |
| `experiment/` | The working record: what was tried, what failed, why. |

## How the report was written

The prose is not hand-written and not hand-edited. `scripts/60_run_solar.py`
assembles a prompt from the seven skill files and from
`skill/neuro-mixture-toxicity-report/inputs/facts.json`, which holds one
registered claim per fact with the limit that claim carries, and sends it to
Solar Pro 4 section by section. A `check()` function in that script then reads
the draft back against thirty-odd rules and sends any critical failure to the
model as feedback for another round. A wording problem is a skill problem: it
is fixed by changing the skill and regenerating, never by editing the output.

`experiment/skill_tests/` holds the two tests that must pass after any change
to the skill, and its README gives the expected result.

## What is not copied

Three things, all of them recoverable and none of them results:

* `data/_cache_layer54/`, `data/_cache_layer63/`, `data/_parts/` - 1.05 GB of
  raw query cache, kept so a re-run does not re-query. The parsed results of
  every one of those queries are in `data/`.
* `experiment/logs/` and the `*_superseded/` folders - 44 MB of run logs and
  retired generations. `experiment/attempts_log.md` records in words what each
  one was and why it was retired.
* `__pycache__/` anywhere.

## One file is compressed

`data/06_twosides_pairs.csv` is 128 MB, and GitHub refuses any file over 100 MB.
The copy here is `data/06_twosides_pairs.csv.gz`, byte-for-byte the same file
once unpacked:

```
python -c "import gzip,shutil; shutil.copyfileobj(gzip.open('data/06_twosides_pairs.csv.gz'), open('data/06_twosides_pairs.csv','wb'))"
```

Every script that reads it reads the uncompressed name, so unpack it before
re-running the pipeline. The uncompressed original is in the working tree.
