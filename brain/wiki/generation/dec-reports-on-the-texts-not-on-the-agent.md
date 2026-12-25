---
id: dec-reports-on-the-texts-not-on-the-agent
type: decision
title: The trace reports on the texts, not on the agent
summary: 'Dissect v6: a hypothesis per question replaces expects; astonishment names what is astonishing
  in the passages, not what surprised the agent.'
status: active
decided_on: 2026-12-24
created: &id001 2026-12-24
updated: *id001
verified: checked
verified_on: 2026-12-24
entities:
- brick-generation-harness
- brick-mcp-server
- ms-phase7-agent-harness
sources:
- src-user-direction-on-a-more-philosophical-dissect
rejected_options:
- a move `test` in place of `astonishment` (the user wanted astonishment kept)
- v5 unchanged, on Opus 5.6 only (it starts there, but against support's advice)
---

## Context

Since 2026-12-22 the API refused dissect on Opus 5.5 (reasoning_extraction). Support blamed instructions that make the model write out its own thinking (task-reword-dissect-past-the-reasoning-extraction-refusal).

## Choice

Agreed with the user on 2026-12-24:

- `hypothesis` replaces `expects`: a claim about the texts, and the kind of passage that would refute it.
- The move `astonishment` keeps its name, at the user's request: it says what the passages make of the hypotheses, then what in them is astonishing in that light. It still rests on a passage, and may raise a question.
- The trace is described as the record of an inquiry, in the skill, the tool descriptions and the server instructions.
- If the API refuses again, go back to support rather than try synonyms.

## Consequences

v5 is frozen in eval/harness/dissect_v5.md, as it stood on 2026-12-22, with the reports corrected after its blind test. Traces already written keep `expects`; run_harness.py reads both names. Amends dec-trace-format and dec-more-philosophical-dissect, whose other choices stand.
