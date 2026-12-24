---
id: dec-api-and-mcp-fronts
type: decision
title: API and MCP, two thin fronts over one service; trace written through MCP
summary: 'One LLM-free retrieval service; MCP for agents, HTTP /v1 for the interface; the agent writes its trace
  through one MCP tool that checks quotes.'
status: active
created: &id001 2026-12-17
updated: *id001
decided_on: *id001
verified: checked
verified_on: *id001
entities:
- brick-mcp-server
- brick-retrieval-service
- brick-generation-harness
- brick-frontend
sources:
- src-user-direction-on-the-roadmap-after-s9
rejected_options:
- deriving the trace from the agent's final text
- logic of its own in either front
---

## Context

The agent harness (dec-query-time-reasoning-graph) produces a trace: a graph per question and a question tree. It needs a home that can be checked and shown.

## Choice

- One retrieval service, with no LLM, no FastAPI and no conversation store (dec-llm-free-retrieval-service): search, read_span, works, and the harness tools to come.
- Two thin fronts call the same functions. MCP serves agents: Claude Code directly, and the app's agent backend (dec-two-generation-backends). HTTP `/v1` serves the React interface: passages, works, conversations, display of the trace.
- The API generates nothing: interface, then API, then agent backend, then MCP, then service.
- The agent writes its trace through one MCP tool, the only one that writes. The server checks each quote word for word against its passage id before storing; the API stores and shows it.

## Consequences

The MCP tool list of dec-mcp-exposure grows with the harness tools and the trace tool; `neighbors` over a corpus-wide graph has no object any more (dec-extraction-only-at-query-time).
