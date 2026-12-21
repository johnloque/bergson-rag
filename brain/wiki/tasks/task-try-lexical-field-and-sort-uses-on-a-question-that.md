---
id: task-try-lexical-field-and-sort-uses-on-a-question-that
type: task
title: Try lexical_field and sort_uses on a question that calls for them
summary: Neither was called on C01; try a question of type 3 or 9 rather than force them there.
status: todo
priority: p2
created: &id001 2026-12-19
updated: *id001
entities:
- brick-mcp-server
- stack-fasttext
- ms-phase7-agent-harness
milestone:
- ms-phase7-agent-harness
---

From exp-c01-rerun-with-the-harness-tools. What to read in the run is in task-serve-the-harness-tools-over-mcp: for lexical_field, a word that raises a question and opens a passage that counts; for sort_uses, groups named from their contexts, corrected when they follow the form, and a question drawn from them. Question to choose with the user.

2026-12-21: the skill now asks for sort_uses before a move states that a word has several uses or changes sense. lexical_field stays optional.
