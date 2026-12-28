---
id: dec-sqlite-tracing
type: decision
title: SQLite call tracing with optional OTel export
summary: 'Abandoned: tool_calls and review_events tables, OTel spans. The JSON traces hold the calls; a monitoring page reads them.'
status: abandoned
created: &id001 2026-12-02
updated: 2026-12-28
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

2026-12-28: the user does not mind how the calls are stored, but wants a monitoring page. The JSON traces (dec-trace-format) and the chat tables already hold what it needs: no new table.
