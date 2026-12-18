---
id: src-user-direction-on-the-harness-tools
type: source
title: User direction on the harness tools
summary: 'Conversation of 2026-12-18: five separate tools rather than one survey, MCP kept as the agent''s
  front, leads told apart from passages read.'
origin: user
kind: conversation
access: Claude Code session, 2026-12-18
consulted_on: 2026-12-18
entities:
- brick-mcp-server
- brick-generation-harness
---


- Asked whether MCP is the best front for tokens and latency, against an HTTP API, a CLI or programmatic tool calling.
- Rejected a single `survey` tool: the agent must choose its tools by need, and the trace must show which signal served.
- Validated five separate tools, and leads (ids with short extracts) told apart from passages read.
- Worded the question each tool answers (dec-separate-harness-tools).
- Then merged `lookup_terms` into `lexical_field`, which keeps its two entries (term, concept), and validated the boundary with `uses_by_work`: a total count only, nothing by work.
