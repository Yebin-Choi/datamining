# skill/

The instructions Solar Pro 4 reads to write the report.

**`datamining-final-report/` is the skill to use.** It is the one that produces
`Datamining_report.docx`, and the one installed for opencode. Its name says what it writes,
so `@datamining-final-report` picks it out from the other skills on a machine.

It is the only skill here. An earlier skill, `neuro-mixture-toxicity-report/`, drove the
generation loop used while the report was being developed; it was removed from the
submission so that nothing but the report's own skill is discoverable.

## datamining-final-report

| | |
|---|---|
| `SKILL.md` | The entry point: the reading order, one section per response, the word-bound check, the output file name |
| `reference/01_placement.md` | Section order, figure and table placement, per-section word bounds |
| `reference/02_content.md` | What each section must establish |
| `reference/03_core_sentences.md` | The sentences that must survive unchanged |
| `reference/03b_sentence_slots.md` | For each section, the paragraph each sentence sits in, its character limit, the words it must use and their order |
| `reference/04_keywords.md` | The words to use, and the words never to use |
| `reference/05_predicates.md` | The verb that matches each strength of evidence |
| `reference/06_sentence_form.md` | Tense, voice, sentence shape and length |
| `reference/07_style.md` | Register, and what is banned |
| `reference/08_checklist.md` | Run before declaring the report finished |
| `inputs/facts.json` | Every number the report may state, with its guard and owning section |
| `inputs/*_manifest.json` | Which figure and table goes in which section |
| `inputs/forbidden_phrases.json` | Wording that would overstate the evidence |
| `scripts/build_inputs.py` | Builds `inputs/` from the claim register. Run before generating |
| `scripts/make_docx.py` | Builds the Word file. Needs only `python-docx`, not Microsoft Word |
| `scripts/check_consistency.py` | Checks the skill's files against each other |
| `scripts/install_opencode.py` | Installs the skill where opencode finds it; `--check` proves the copy has not drifted |

One fact lives in one file. Numbers are only in `inputs/facts.json`, lengths only in
`01_placement.md`, terms only in `04_keywords.md`. That is what keeps the files from
disagreeing, and `check_consistency.py` fails if the rule is broken.

The instructions are split because Solar Pro 4 holds one long instruction poorly, and
because a response that tries to write the whole report at once runs past the model's
output limit and is cut off with nothing to announce it.

**Nothing here is edited to fix the report.** The arrangement only means something if the
report is reproducible from these files, so a wrong sentence in the report is a wrong
instruction here.

## Installing for opencode

```
python scripts/install_opencode.py            # into <working folder>/.opencode/skills/
python scripts/install_opencode.py --global   # into ~/.config/opencode/skills/
python scripts/install_opencode.py --check    # the copy still matches the original
```

Run `--check` after any edit here. A copy that has drifted means the model is reading an
older skill than the one in this repository, and nothing else would reveal it.
