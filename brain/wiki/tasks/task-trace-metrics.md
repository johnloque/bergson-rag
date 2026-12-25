---
id: task-trace-metrics
type: task
title: Judge-free trace metrics for MCP sessions
summary: Calls and rounds per question, repeated queries, share of cited ids returned by a tool call,
  fuzzy check of quotes against the corpus.
status: todo
priority: p1
created: &id001 2026-12-04
updated: 2026-12-24
entities:
- brick-call-tracing
- brick-mcp-server
- ms-phase4-mcp-server
milestone:
- ms-phase4-mcp-server
---

Proportions get Wilson intervals; traces come from brick-call-tracing JSONL (dec-eval-priorities).

2026-12-18: the traces of `write_trace` (dec-trace-format) now give the calls per question and check quotes and their passages when written. Left: the metrics themselves, computed over traces and the JSONL log.

2026-12-24, agreed with the user: our own script over the JSON traces, no framework. The metrics are specific to the project (exact quotes, passages read or set aside, questions opened by a reading, works covered) and would have to be coded in any case. Langfuse is too heavy next to the 6.3 GB server; Phoenix (SQLite, Elastic License 2.0) is the candidate if a need appears. Look again if the beta brings several users, or if slowness or cost must be diagnosed call by call. Tokens and cost are not in the traces: run_harness.py records the cost of test sessions, and Claude Code can export them through OpenTelemetry. From search summaries; neither tool was installed.
