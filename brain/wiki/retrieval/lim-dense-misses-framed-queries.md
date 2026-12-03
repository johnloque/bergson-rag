---
id: lim-dense-misses-framed-queries
type: limitation
title: Dense channel misses framed queries
summary: BGE-M3 alone misses Q001, Q003, Q004 in its top 50 where BM25 ranks them 1st or 2nd.
status: open
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-dense-retrieval
- stack-bge-m3
sources:
- src-audit-01-codebase-audit
- src-eval-results
affects:
- brick-dense-retrieval
- stack-bge-m3
severity: medium
origin: observed
revealed_by:
- exp-hyperparam-sweep-n10
---

Hypotheses: long-paragraph dilution, framing noise ("Bergson", "thèse", "image"), encoder truncation. Tested by exp-s3-dense.
