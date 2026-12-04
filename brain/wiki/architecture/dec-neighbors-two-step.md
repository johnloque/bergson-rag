---
id: dec-neighbors-two-step
type: decision
title: Two-step neighbors tool
summary: neighbors first returns relation types with counts, then quotes only for the types the agent
  picks (types parameter).
status: active
decided_on: 2026-12-04
created: &id001 2026-12-04
updated: *id001
verified: unchecked
entities:
- brick-mcp-server
- brick-graph-channel
sources:
- src-user-direction-2026-12-04
- src-jiang2023structgpt
rejected_options:
- one call returning every relation with its quotes
---

Amends dec-mcp-exposure. `neighbors(term)` returns the relation types around a node with counts (for example `pole_de` x4, `exprime` x6, `critique` x2); `neighbors(term, types=[...])` then returns those relations with their quotes. In StructGPT, selection errors are 74% of failures (src-jiang2023structgpt); the two steps keep the context small and make the agent's choice visible in traces.
