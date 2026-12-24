---
id: dec-more-philosophical-dissect
type: decision
title: 'A more philosophical dissect: astonishment, problem, style'
summary: Report of astonishment at each level, tree rooted in a problem, general sub-questions, lexical_field
  for sense and style, answer carried by a thesis.
status: active
decided_on: 2026-12-21
created: &id001 2026-12-21
updated: 2026-12-24
verified: checked
verified_on: 2026-12-21
entities:
- brick-generation-harness
- brick-mcp-server
- ms-phase7-agent-harness
sources:
- src-user-direction-on-a-more-philosophical-dissect
- src-user-direction-on-the-two-modes-of-lexical-field
rejected_options:
- one revision halfway through the tree (replaced by the report at each level)
---

## Context

In the v4 traces of C03, C04 and C08 (exp-harness-against-dissect-v3) many queries are close to a sentence sought from memory, the tree is mostly sorted by work and never reshaped, lexical_field is never called.

## Choice

Agreed with the user; written in the skill on 2026-12-21 (v5, adopted after exp-dissect-v5-against-v4):

1. At each level of the tree, first reading included, a report of astonishment: before reading, what the agent expects and what would deny it; after, what surprised it, what is missing or resists, and whether to keep, reword, merge, drop or open questions. "Nothing changes" is allowed, with a reason taken from the readings.
2. Sub-questions in a general philosophical style, understandable without having read the author, never repeating whole expressions of the texts; a term of the author may appear when it is itself the object of the question.
3. The tree starts from the problem (which difficulty, which distinction solves it); the questions per work come below.
4. lexical_field as soon as the agent wonders about the sense of a term or concept.
5. Attention to the author's writing as a vehicle of sense, with lexical_field to put on the track.
6. An answer carried by a thesis: problem, decisive distinction, consequences, difficulty left; two or three quotes really analysed, the rest stays in the trace.

Unchanged: exact quotes, signed interpretations, counter-check, no author named in the skill.

## Points of attention (settled below)

- A search query is not a sub-question: it may use the author's vocabulary, not a sentence quoted from memory.
- lexical_field gives words and set phrases, not effects of writing: only reading settles a point of style.
- Division of work with sort_uses, which sorts the uses of one word.
- Where the report is written: in the present moves (raises, reshapes, links), or in a new form that changes the server (dec-trace-format).
- Replace rules rather than add: the skill should not grow much. No server check on lexical_field at first, to avoid calls for form's sake.

## Consequences

Freeze the present skill in eval/harness/dissect_v4.md first, then compare it with the new one on C05, C07 or C09, criterion written before.

2026-12-21, written as v5, agreed with the user before writing:

- lexical_field has two jobs. `term`: explore the corpus by synonymy and affinity from the words of the question, a way into the inquiry, a priori, through everyday language. `concept`: discover how a concept is really used and characterise it philosophically by the words the author surrounds it with. lexical_field looks around a word, to open questions; sort_uses looks inside it, before the agent states several uses.
- Limits seen while trying it: a term that fills one work may give nothing, without a warning (comique, 352 occurrences, all in Le Rire); one page can bring a word out (justice around mécanique, 24 times in one passage); some lemmas are wrong; only nouns, verbs and adjectives are counted, so nothing on syntax or rhythm.
- The report has a new form in the trace: `expects` and the move `astonishment` (dec-trace-format).
- Rules replaced: tree unfolded from the types, works on the first level, queries in the author's sentences, attention to style only when asked, answer in five fixed parts. 3,580 words against 3,465.
- v4 is frozen in eval/harness/dissect_v4.md; test rule agreed before any session: eval/harness/comparison_plan_v5.md.

2026-12-24: reworded as v6, the reports bear on the texts (dec-reports-on-the-texts-not-on-the-agent).
