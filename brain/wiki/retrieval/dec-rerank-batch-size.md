---
id: dec-rerank-batch-size
type: decision
title: Reranker batch size configurable, default 1
summary: RERANK_BATCH_SIZE sets how many pairs the cross-encoder scores at once; 1 by default instead of 32.
status: active
created: 2026-12-06
updated: 2026-12-06
verified: checked
verified_on: 2026-12-06
entities:
- brick-reranking
- brick-ml-service
- stack-bge-reranker
sources:
- src-user-direction-on-spike-s7-results
decided_on: 2026-12-06
rejected_options:
- batch size 32 (previous default), slowed by padding to the longest paragraph
- half precision, which changed the order of one question out of 12
justified_by:
- exp-s7-eval-tool
- lim-long-paragraphs
---

Reranker alone, 12 questions with 15 candidates, M1 Pro: 88.8 s at 32, 39.3 s at 4, 29.5 s at 1; GPU memory 8.7 GB at 32, 3.3 GB at 1. Same order on all questions, scores within 6e-8. Measured on this machine only: a larger value may be better on a big GPU.

p95 of hybrid + rerank stays at 3.1 s, above the 1.5 s target of ms-phase3-retrieval-service.
