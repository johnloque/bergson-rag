---
id: dec-sqlite-tracing
type: decision
title: SQLite call tracing with optional OTel export
summary: 'Proposed: tool_calls and review_events tables in service.db; OTel spans with no exporter by default.'
status: proposed
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-call-tracing
- concept-config-hash
sources:
- src-audit-04-evaluation-monitoring
rejected_options:
- Langfuse self-hosted
- JSONL logs
---

Dashboard as a /monitoring route, or Datasette as a zero-code fallback.
