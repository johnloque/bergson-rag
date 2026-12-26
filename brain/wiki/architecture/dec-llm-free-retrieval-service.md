---
id: dec-llm-free-retrieval-service
type: decision
title: LLM-free local retrieval service, sole index writer
summary: 'Proposed: a local service that alone writes the index, exposes MCP and HTTP, and needs no LLM to run.'
status: proposed
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-retrieval-service
- brick-mcp-server
- brick-http-api
sources:
- src-audit-03-refactoring-plan
- src-audit-01-codebase-audit
rejected_options:
- keep retrieval inside the conversational FastAPI routes
---

Requires a pure search(). Since 2026-12-26 the existing API no longer searches (dec-interface-around-the-chat): only the MCP server has to delegate to it.
