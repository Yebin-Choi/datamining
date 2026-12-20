# Why this skill is built the way it is

This file explains the design. It is not an instruction file: a model writing the report
reads `SKILL.md` and the files under `reference/`, in the order `SKILL.md` gives. This
one is for a person deciding whether the skill is sound.

## The problem the design answers

The skill has to make one model produce one particular report, at a particular quality,
from instructions alone. Two measured facts shaped every decision below.

### 1. A section that asks for too much reasoning never comes back

Solar Pro 4's own documentation publishes a 512K context window and a 128K output cap,
and states that **reasoning tokens count toward the completion (output) tokens**. It also
describes this exact failure: "If you set `max_tokens`, leave enough room for the final
answer - otherwise the budget can be consumed by reasoning alone, and the response comes
back with `message.content` set to `null` and a `finish_reason` of `length`."
(console.upstage.ai/docs/capabilities/generate/reasoning)

So when one call has to work out too much at once, the model spends the budget on
reasoning and the section returns **empty, not short**.

One correction belongs here, because the first version of this file blamed the model. The
runs in which section 4.3 came back with no text were run with `max_tokens` set to 48,000
- a ceiling chosen for testing, far below the model's 128K. That ceiling, not the model's
limit, is what those sections hit. No cap is set now. What the measurement does still show is the shape of the problem:
single sections spending 12,129 to 26,869 tokens on reasoning alone, which is budget not
spent on prose, and a cost that rises with how much the section has to work out.

This was measured, not assumed. Across generation runs, per-section reasoning spend:

| Section | Reasoning tokens, mean over runs |
|---|---|
| 4.3 The cytochrome bridge | 24,774 |
| 4.2 Neurotoxicity | 17,382 |
| 4.6 What is absent from the measured record | 15,662 |
| 5 Discussion | 14,037 |

In two separate runs, section 4.3 returned `finish_reason: length` with no text at all,
and the finished report was a figure short because the section that carries that figure
had never been written.

The fix cannot be "reason less" - that is not something an instruction can enforce. What
an instruction can do is **reduce how much the model has to work out in the first place**.
Every sentence given to it verbatim is a sentence it does not have to compose, check
against the data, and fit to a word bound.

### 2. A changed core sentence damages the report more than a changed ordinary one

The sentences that carry a result, bound a claim, or state what the data cannot support
are the ones whose wording does the work. The difference between what was measured and
what was merely recorded sits in a verb; a paraphrase loses it, and the report then says
something the data does not. An ordinary connecting sentence rewritten differently costs
the report almost nothing. These cost it its honesty.

Both facts point the same way: fix the sentences that matter most, and the report both
reproduces more exactly and costs less reasoning to produce.

## What that means in numbers

`reference/03_core_sentences.md` fixes **81 sentences, 2,000 of the report's 3,974 prose
words - 50.3%**. The rest the model writes.

Three limits keep that from becoming a copy rather than a reproduction:

- **No section is more than 55% fixed.** A section given wholesale is not reproduced, and
  it teaches the model nothing about how to write the rest.
- **Every section keeps at least 30 words it must write itself**, measured against its
  lower word bound. Below that, one remaining sentence would have to carry several of the
  section's required contents at once, and it cannot.
- **A sentence quoted as an example in another reference file is never fixed here.** One
  sentence cannot be both "phrase it like this" and "write exactly this".

Which sentences are fixed is not a judgement call. It is measured: `scripts/77_sentence_survival.py` in the repository root
measures, for every sentence of the approved report, how closely the generated report
reproduces it across runs. The sentences that come back least faithfully are the
candidates, and within that, the sections that spend the most reasoning are served first -
because those are the sections that fail to return at all.

## What this costs, stated plainly

Half the report's prose is given rather than written. That is the trade the two facts
above force: a report that reproduces, against a report that is composed more freely and
sometimes arrives a section short. The per-section limits above are what keep the other
half real work, and the figures, tables, numbers, citations, section structure and word
bounds are all still the model's to satisfy.

## Model settings

These matter more than they look, because **two of them do not default to what this skill
needs.**

| Setting | Value | Why |
|---|---|---|
| Context window | `524288` | The published 512K window. The report is built by reading several long reference files, so a short window silently drops the end of them. |
| `reasoning_effort` | `max` | Upstage's docs: "`solar-pro-4` does not reason unless you turn it on: omitting `reasoning_effort` - or sending it as `null` - leaves reasoning off." Values that turn it on: `low`, `medium`, `high`, `xhigh`, `max`. Values that leave it off: `none`, `minimal`. **Omit it and the model does not reason at all.** |

The model itself is `solar-pro-4`, whose alias resolves to `solar-pro-4-260806`.

**There is deliberately no output token cap here.** Setting one is what caused the
truncation described above, and nothing in this skill needs it. The one exception is
opencode, which assumes a 32,000-token output limit for any model not in its own
catalogue; the `limit.output` value in `opencode.example.json` raises that assumption
rather than imposing a limit of our own.

In opencode, the per-model keys are `providers.<id>.models.<id>.limit.context` and
`providers.<id>.models.<id>.settings.reasoningEffort`. Check these key names against the
opencode version in use before relying on them: the older
`provider.<id>.models.<id>.options` form is deprecated, and a key the schema does not
accept makes the whole config fail, which also stops this skill from being discovered.

Nothing in `SKILL.md` or `reference/` sets these. They belong to the environment that runs
the model, not to the instructions the model reads, so they have to be set once by whoever
runs it.

## How the numbers here were produced

Every figure in this file comes from a measured run, not an estimate. The runs live under
`experiment/report_runs/`, one folder each, and each folder keeps the core-sentence list
that run actually used, so a later measurement cannot score a run against a list it never
saw. `experiment/reasoning_cost.json` holds the per-section reasoning means quoted above.
