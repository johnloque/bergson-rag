---
id: task-try-lexical-field-and-sort-uses-on-a-question-that
type: task
title: Lead the agent to use lexical_field
summary: Never called in four isolated v4 runs (C01, C03, C04, C08); change the skill so that it opens questions
  the agent did not have.
status: done
done_on: 2026-12-21
priority: p1
created: &id001 2026-12-19
updated: 2026-12-21
entities:
- brick-mcp-server
- stack-fasttext
- ms-phase7-agent-harness
milestone:
- ms-phase7-agent-harness
---

From exp-c01-rerun-with-the-harness-tools. What to read in the run is in task-serve-the-harness-tools-over-mcp: for lexical_field, a word that raises a question and opens a passage that counts; for sort_uses, groups named from their contexts, corrected when they follow the form, and a question drawn from them. Question to choose with the user.

2026-12-21: the skill now asks for sort_uses before a move states that a word has several uses or changes sense. lexical_field stays optional.

2026-12-21: sort_uses was called on C04 and C03 (exp-harness-against-dissect-v3), so that half is done; lexical_field never, on questions chosen to call for it. The user wants the skill to lead to it more, to make the work more philosophical. How: to agree with the user.

2026-12-21: Direction agreed: lexical_field as soon as the sense of a term is in question, and for the style of the author (dec-more-philosophical-dissect, points 4 and 5).

2026-12-21: Written in the skill (v5): `term` on the words of the question before the first search, `concept` on the concepts it turns on, both as soon as a sense is in question. To measure in the test of eval/harness/comparison_plan_v5.md.

2026-12-21: Done: called in both modes on C07 and C05 (exp-dissect-v5-against-v4). What it brings is not established; to follow with task-trace-metrics.
