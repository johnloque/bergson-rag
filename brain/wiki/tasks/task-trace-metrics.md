---
id: task-trace-metrics
type: task
title: Judge-free trace metrics for MCP sessions
summary: Calls and rounds per question, repeated queries, share of cited ids returned by a tool call,
  fuzzy check of quotes against the corpus.
status: todo
priority: p1
created: &id001 2026-12-04
updated: 2026-12-18
entities:
- brick-call-tracing
- brick-mcp-server
- ms-phase4-mcp-server
milestone:
- ms-phase4-mcp-server
---

Proportions get Wilson intervals; traces come from brick-call-tracing JSONL (dec-eval-priorities).

2026-12-18: the traces of `write_trace` (dec-trace-format) now give the calls per question and check quotes and their passages when written. Left: the metrics themselves, computed over traces and the JSONL log.
