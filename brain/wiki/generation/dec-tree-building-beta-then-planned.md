---
id: dec-tree-building-beta-then-planned
type: decision
title: Question trees built level by level in beta, planned under a budget later
summary: 'Beta: tree built level by level, natural stop, hard limit of 40 calls, data collected; production: a priori
  tree pruned under about 20 calls.'
status: active
created: &id001 2026-12-17
updated: *id001
decided_on: *id001
verified: checked
verified_on: *id001
entities:
- brick-generation-harness
- brick-frontend
sources:
- src-user-direction-on-the-typology-of-queries
rejected_options:
- fixed budgets per type before any data (the proposals of eval/harness/typology_trees.md)
- a counter-check left wholly to the agent in beta (it tends to confirm what it found)
---

## Choice

- Beta of the app: the tree is built level by level from the type graph (dec-query-typology-graph); the calls of each question steer the questions of the next level.
- Natural stop: the agent concludes when a level brings no new cited passage and no new question, or all its questions are judged resolved. A hard limit of 40 calls only ensures that it stops; reaching it is written in the trace.
- Counter-check: insertable in any node at the agent's request, unlimited in beta, with at least one per tree.
- Data kept: tree structures (trace tool, dec-api-and-mcp-fronts), the call log, and a light satisfaction signal: one click per answer, an optional comment, and the branches the user digs into in dialogue.
- Production, once the data suffice: an a priori structure and a budget of about 20 calls, under which the agent prunes the tree case by case before launching the questions; counter-checks count in the budget. The data will say whether to keep one adaptive level.

## Consequences

The data serve a decision on a few users, not an optimisation. Budgets per type in eval/harness/typology_trees.md stay indicative.
