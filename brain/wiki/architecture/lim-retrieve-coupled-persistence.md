---
id: lim-retrieve-coupled-persistence
type: limitation
title: Retrieval coupled to conversation persistence
summary: POST /retrieve creates a turn before searching; turns store no text and re-read it from Qdrant.
status: open
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-http-api
- brick-conversation-persistence
sources:
- src-audit-01-codebase-audit
affects:
- brick-http-api
- brick-conversation-persistence
severity: high
origin: observed
---

No side-effect-free search exists for an MCP tool; a re-index that changes chunk ids breaks history display. Generation also re-reads dense vectors from Qdrant. Business functions are already callable without FastAPI.
