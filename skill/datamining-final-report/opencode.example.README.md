# About `opencode.example.json`

A starting point, not a drop-in replacement. Read this before copying it over a working
`opencode.json`.

## What it sets, and why each value

| Key | Value | Source of the value |
|---|---|---|
| `model` | `upstage/solar-pro-4` | The model this report was written and measured on. |
| `providers.upstage.models.solar-pro-4.settings.reasoningEffort` | `max` | Upstage documents that `solar-pro-4` does not reason at all unless `reasoning_effort` is set. Omit this and the report is written with no reasoning. |
| `limit.output` | `120000` | **Not a limit we want - a limit we are undoing.** opencode's docs state that for a model not in its catalogue it assumes "A 200,000-token context limit and 32,000-token output limit", and 32,000 is low enough that reasoning alone can consume it and return an empty section with `finish_reason: length`. This value replaces that assumption. The skill itself asks for no output cap. |
| `limit.context` | `524288` | The published 512K context window, written as the exact token count the schema wants. |
| `skills.paths` | `["./skill"]` | What makes this skill discoverable with `@` from the project root. |

## Check these before you trust it

Three of the keys above were taken from opencode's documentation and schema, and the
schema is explicit that a provider may ignore or reject an option it does not know:

- **`package`.** `@opencode/ai/providers/openai-compatible` is the documented value for an
  OpenAI-compatible `/v1/chat/completions` endpoint. The schema itself does not restrict
  this field, so it is documentation, not a guarantee.
- **`settings` versus `options`.** The current schema uses `providers` with `settings`.
  The older `provider` block with `options` is marked deprecated. Which one your install
  accepts depends on its version.
- **`apiKey`.** `{env:UPSTAGE_API_KEY}` reads the key from the environment. Do not paste a
  key into this file. If your opencode version resolves provider keys differently, set the
  environment variable and leave this key out rather than hard-coding one.

A key the schema does not accept makes the **whole config fail**, and a failed config also
stops this skill from being discovered - so if `@datamining-final-report` stops appearing
after you copy this in, the config is the first thing to look at, not the skill.

## The safer way to adopt it

Add the `providers` block to your existing `opencode.json` rather than replacing the file,
keep whatever `skills.paths` you already had working, start opencode, and confirm two
things before generating a report: that the skill is still discoverable, and that a short
test call actually reasons (reasoning tokens greater than zero in the response). If the
reasoning count is zero, `reasoningEffort` did not reach the API, and the report will be
written without it.
