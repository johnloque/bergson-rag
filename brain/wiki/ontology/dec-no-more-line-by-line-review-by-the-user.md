---
id: dec-no-more-line-by-line-review-by-the-user
type: decision
title: No more line by line review by the user
summary: 'The user''s verdicts of 2026-12-16 are the last: validation rests on mechanical checks and agreement
  between runs, with no review queue.'
status: active
decided_on: 2026-12-16
created: &id001 2026-12-16
updated: *id001
verified: unchecked
entities:
- brick-ontology-graph
- concept-graduated-validation
- ms-phase6-ontology
sources:
- src-user-direction-on-ending-line-by-line-review
rejected_options:
- a weekly review queue
- asking the user to grade every S9 result
---

## Context

About 85 lines reviewed by hand over three runs (exp-s4-extraction); the user will not do it again ("too much time already").

## Choice

Decided by the user: no further sheet of verdicts, no queue of lines to review.

Agreed by the user as its consequence: a line is attested when it passes the mechanical checks (verbatim words, types, modes), carries a cue and is found by two independent runs; found by one run, it is only suggested. On claude-3: 18 right of 20 for lines found by both runs, 7 of 9 for the others. Too few to prove the gap.

The user can still correct an error they come across (patches.jsonl), without any duty to look for them.

## Consequences

- Precision can no longer be measured on new passages by the user. The reviewed lines stay as a regression set: any change of schema or prompt is re-run on their passages.
- The polarity traps are no longer sent to a person: without agreement and an explicit cue, they are only suggested.
- The quote always comes with the relation, so a wrong line is seen when it is read.
- In S9 the user's part is kept to a few comparisons (exp-s9-graph-queries).
