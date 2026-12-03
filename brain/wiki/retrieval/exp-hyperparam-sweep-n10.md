---
id: exp-hyperparam-sweep-n10
type: experiment
title: Dense/sparse/RRF sweep on 10 questions
summary: Dense and sparse are complementary; RRF k=1 chosen. Exploratory, n=10.
status: done
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-hybrid-fusion
- brick-dense-retrieval
- brick-sparse-bm25
sources:
- src-eval-results
- src-audit-01-codebase-audit
tests:
- brick-hybrid-fusion
verdict: Sparse alone finds Q001/Q003/Q004 that dense misses in its top 50; dense finds Q006/Q007; keep both, k=1.
decides:
- dec-hybrid-retrieval
- lim-dense-misses-framed-queries
---

Report eval_hyperparam_sweep_n10_20260816T084507Z.md (2026-08-16).
