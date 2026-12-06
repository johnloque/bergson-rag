---
id: src-user-direction-on-spike-s7-results
type: source
title: User direction on spike S7 results
summary: 'Conversation of 2026-12-06: S7 outcome recorded, reranker batch size configurable with default
  1.'
origin: user
kind: conversation
access: Claude Code session, 2026-12-06
consulted_on: 2026-12-06
entities:
- brick-reranking
- brick-retrieval-metrics
---

- Validated recording the S7 outcome: ranx for metrics only, scipy for intervals and tests.
- Decided to make the reranker batch size configurable, with 1 as default (dec-rerank-batch-size).
- Measured in the session (M1 Pro, 16 GB): the ranx p-values of lim-ranx-fisher-not-reproducible and the batch-size benchmark of dec-rerank-batch-size.
- Asked to correct lim-dense-misses-framed-queries; dense ranks re-measured at depth 50 on the 12 questions.
