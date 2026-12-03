---
id: exp-reranking-n10
type: experiment
title: Reranking comparison on 10 questions
summary: Cross-encoder lifts recall@1 0.40 to 0.90 and MRR 0.61 to 0.90; Q009 still not found.
status: done
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-reranking
- stack-bge-reranker
sources:
- src-eval-results
- src-audit-01-codebase-audit
tests:
- brick-reranking
verdict: Reranking kept always on; figures exploratory by the report's own account.
decides:
- dec-always-on-reranker
---

Report eval_reranking_n10_20260816T122756Z.md.
