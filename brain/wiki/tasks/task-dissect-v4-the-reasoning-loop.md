---
id: task-dissect-v4-the-reasoning-loop
type: task
title: 'Dissect v4: the reasoning loop'
summary: Question tree tied to the user's question, query-time extraction, a step that looks for what
  contradicts, an explicit stopping rule.
status: todo
priority: p1
created: &id001 2026-12-17
updated: *id001
entities:
- brick-generation-harness
- ms-phase7-agent-harness
milestone:
- ms-phase7-agent-harness
---


The user's sketch (src-user-direction-on-the-agent-harness-as-a-doctoral): first reading from search, question tree, then a loop that enriches the graph and redirects, merges or splits questions, until it stops. Stopping rule to fix, for instance a round that adds no new cited passage, under a fixed budget. Extraction from eval/s9/extract_prompt.md, given the question.

2026-12-17: tree typed and unfolded from dec-query-typology-graph, built level by level, natural stop and hard limit of 40 calls, counter-check on demand with at least one per tree (dec-tree-building-beta-then-planned).
