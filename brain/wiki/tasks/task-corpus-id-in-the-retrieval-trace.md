---
id: task-corpus-id-in-the-retrieval-trace
type: task
title: Corpus id in the retrieval trace
summary: Every traced call records the corpus_id it searched.
status: done
done_on: 2026-12-18
priority: p2
created: &id001 2026-12-11
updated: 2026-12-18
entities:
- concept-mediatheque
---

Applies to the phase 4 call tracing (task-trace-metrics). The S11 call log records the corpus from 2026-12-11 (exp-s11-agent-query-strategy); earlier lines lack it (dec-retrieval-engine-reusable-for-the-whole-media-libr).

2026-12-18: found done. Each line of the call log has corpus_id (log_call in src/mcp_server/main.py), and each reasoning trace records it once for all its calls (src/trace/service.py).
