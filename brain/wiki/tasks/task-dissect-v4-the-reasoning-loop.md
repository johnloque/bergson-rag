---
id: task-dissect-v4-the-reasoning-loop
type: task
title: 'Dissect v4: the reasoning loop'
summary: Question tree tied to the user's question, query-time extraction, a step that looks for what
  contradicts, an explicit stopping rule.
status: done
done_on: 2026-12-18
priority: p1
created: &id001 2026-12-17
updated: 2026-12-18
entities:
- brick-generation-harness
- ms-phase7-agent-harness
milestone:
- ms-phase7-agent-harness
---


The user's sketch (src-user-direction-on-the-agent-harness-as-a-doctoral): first reading from search, question tree, then a loop that enriches the graph and redirects, merges or splits questions, until it stops. Stopping rule to fix, for instance a round that adds no new cited passage, under a fixed budget. Extraction from eval/s9/extract_prompt.md, given the question.

2026-12-17: tree typed and unfolded from dec-query-typology-graph, built level by level, natural stop and hard limit of 40 calls, counter-check on demand with at least one per tree (dec-tree-building-beta-then-planned).

2026-12-17: skill v4 written (.claude/skills/dissect/SKILL.md; v3 frozen in eval/harness/dissect_v3.md). Run on C01
against the live MCP server over HTTP: 7 calls, two levels, two counter-checks, natural stop, 17 relations and
14 moves, every write accepted at first try (trace t-20261217-99b78e13, data/traces/).

2026-12-18: closed with the user's two rules added (src-user-direction-on-the-dissect-v4-run-on-c01): type 4 opens one child per work where the notion appears; every returned passage is used or set aside with a reason, enforced by the server at stop. Both rules are covered by the skill text and unit tests, not yet by a real run: C01 is rerun only once other tools are served (task-serve-the-harness-tools-over-mcp).
