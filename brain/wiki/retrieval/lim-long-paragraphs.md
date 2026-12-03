---
id: lim-long-paragraphs
type: limitation
title: Very long paragraphs
summary: '440 chunks exceed 400 words (max 2,279): dense dilution, BM25 length penalty, slow reranker.'
status: open
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-tei-ingestion
- brick-reranking
- brick-dense-retrieval
sources:
- src-audit-01-codebase-audit
affects:
- brick-reranking
- brick-dense-retrieval
severity: medium
origin: observed
---

No max_length passed to the CrossEncoder; effective truncation unverified. 39 chunks under 20 words are heading-only noise.
