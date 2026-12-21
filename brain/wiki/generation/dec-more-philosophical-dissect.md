---
id: dec-more-philosophical-dissect
type: decision
title: 'A more philosophical dissect: astonishment, problem, style'
summary: Report of astonishment at each level, tree rooted in a problem, general sub-questions, lexical_field
  for sense and style, answer carried by a thesis.
status: active
decided_on: 2026-12-21
created: &id001 2026-12-21
updated: *id001
verified: checked
verified_on: 2026-12-21
entities:
- brick-generation-harness
- brick-mcp-server
- ms-phase7-agent-harness
sources:
- src-user-direction-on-a-more-philosophical-dissect
rejected_options:
- one revision halfway through the tree (replaced by the report at each level)
---

## Context

In the v4 traces of C03, C04 and C08 (exp-harness-against-dissect-v3) many queries are close to a sentence sought from memory, the tree is mostly sorted by work and never reshaped, lexical_field is never called.

## Choice

Agreed with the user, not written in the skill yet:

1. At each level of the tree, first reading included, a report of astonishment: before reading, what the agent expects and what would deny it; after, what surprised it, what is missing or resists, and whether to keep, reword, merge, drop or open questions. "Nothing changes" is allowed, with a reason taken from the readings.
2. Sub-questions in a general philosophical style, understandable without having read the author, never repeating whole expressions of the texts; a term of the author may appear when it is itself the object of the question.
3. The tree starts from the problem (which difficulty, which distinction solves it); the questions per work come below.
4. lexical_field as soon as the agent wonders about the sense of a term or concept.
5. Attention to the author's writing as a vehicle of sense, with lexical_field to put on the track.
6. An answer carried by a thesis: problem, decisive distinction, consequences, difficulty left; two or three quotes really analysed, the rest stays in the trace.

Unchanged: exact quotes, signed interpretations, counter-check, no author named in the skill.

## Points of attention (the assistant's, to settle with the change)

- A search query is not a sub-question: it may use the author's vocabulary, not a sentence quoted from memory.
- lexical_field gives words and set phrases, not effects of writing: only reading settles a point of style.
- Division of work with sort_uses, which sorts the uses of one word.
- Where the report is written: in the present moves (raises, reshapes, links), or in a new form that changes the server (dec-trace-format).
- Replace rules rather than add: the skill should not grow much. No server check on lexical_field at first, to avoid calls for form's sake.

## Consequences

Freeze the present skill in eval/harness/dissect_v4.md first, then compare it with the new one on C05, C07 or C09, criterion written before.
