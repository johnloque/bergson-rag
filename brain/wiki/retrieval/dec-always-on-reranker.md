---
id: dec-always-on-reranker
type: decision
title: Cross-encoder reranker always on
summary: bge-reranker-v2-m3 rescores 15 fused candidates on every query.
status: active
created: &id001 2026-12-02
updated: 2026-12-06
verified: partial
verified_on: *id001
entities:
- brick-reranking
- stack-bge-reranker
sources:
- src-legacy-roadmap
- src-audit-01-codebase-audit
- src-retrieval-replay-report-n-12-spike-s7
decided_on: 2026-08-16
rejected_options:
- multi-vector scoring (deferred in the legacy roadmap)
- LLM relevance score as default
justified_by:
- exp-reranking-n10
---

Latency is the cost: 8.3 s for 15 candidates natively on long paragraphs (lim-long-paragraphs) with batches of 32; p50 2.5 s, p95 3.1 s for the whole search since dec-rerank-batch-size.
