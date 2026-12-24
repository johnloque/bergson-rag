---
id: task-expose-the-grouping-of-words-around-a-concept-as-a
type: task
title: Expose the grouping of words around a concept as an agent tool
summary: Over-represented words around a concept, grouped by fastText kinship, each group usable as a
  field (S10 judged and met).
status: dropped
priority: p2
created: &id001 2026-12-09
updated: 2026-12-18
entities:
- stack-fasttext
- brick-graph-channel
- brick-ontology-graph
- ms-phase7-agent-harness
milestone:
- ms-phase7-agent-harness
---

Decided by the user on 2026-12-09 (src-user-direction-on-entry-points-and-field-weighting): the grouping is meant to become an agent tool. Example that convinced: around virtuel, groups of perception and body (Matière et mémoire), of obligation and society (Les Deux Sources), of real and actual; each group, with its mean vector as seed, becomes a field to locate per work and to test around possible.

To settle: clustering threshold (0.6 cosine distance, not validated), many single-word groups, place in the MCP tool budget (dec-mcp-exposure).

2026-12-18: dropped as a duplicate, not abandoned: the grouping is the concept mode of lexical_field (dec-separate-harness-tools), under task-serve-the-harness-tools-over-mcp. The clustering threshold is still not validated.
