---
id: exp-s6-ppr
type: experiment
title: 'Spike S6: PPR on a minimal LLM-free graph'
summary: 'Closed without being run. Question: does propagation over a co-occurrence and mention graph help relational and multi-work questions?'
status: done
created: &id001 2026-12-02
updated: 2026-12-17
verified: partial
verified_on: *id001
entities:
- concept-ppr
- brick-graph-channel
sources:
- src-audit-03-refactoring-plan
tests:
- brick-graph-channel
verdict: Not run; PPR dropped with the graph over the whole corpus (dec-query-time-reasoning-graph).
decides:
- dec-query-time-reasoning-graph
---

Success: work coverage@10 +1 of 6 items without recall@10 loss; otherwise the graph channel waits for phase 6.

Since 2026-12-03 also compares traversal with and without proximity edges and labelled distinction paths (dec-semantic-proximity-layer).

Since 2026-12-08 the formula and starting values are those of dec-ppr-propagation. The restart values of the close and exploratory modes are set here (dec-ppr-modes). Few variants: restart, share of computed links, number of fastText neighbours.

2026-12-17: not run. PPR is dropped (dec-query-time-reasoning-graph); the graph is built for each question.
