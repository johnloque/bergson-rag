---
id: lim-retrieve-coupled-persistence
type: limitation
title: Retrieval coupled to conversation persistence
summary: POST /retrieve creates a turn before searching; turns store no text and re-read it from Qdrant.
status: treated
created: 2026-12-02
updated: 2026-12-26
verified: partial
verified_on: 2026-12-02
entities:
- brick-http-api
- brick-conversation-persistence
sources:
- src-audit-01-codebase-audit
- src-spike-s5-measurements
affects:
- brick-http-api
- brick-conversation-persistence
severity: high
origin: observed
treated_by:
- dec-interface-around-the-chat
---

The HTTP API has no side-effect-free search; the MCP trial server calls the engine functions directly and stores nothing (exp-s5-mcp). A re-index that changes chunk ids breaks history display. Generation also re-reads dense vectors from Qdrant. Business functions are already callable without FastAPI.

Treated on 2026-12-26 by dec-interface-around-the-chat: `/retrieve` and the turns are removed. The search is served by the MCP server alone, without side effects; an HTTP one waits for ms-phase3-retrieval-service.
