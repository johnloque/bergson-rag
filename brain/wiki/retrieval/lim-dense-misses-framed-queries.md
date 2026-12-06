---
id: lim-dense-misses-framed-queries
type: limitation
title: Dense channel misses some framed queries
summary: BGE-M3 alone misses Q003 in its top 50 (BM25 ranks it 1st) and ranks Q009 39th; Q001 and Q004, missed in August, are found.
status: open
created: &id001 2026-12-02
updated: 2026-12-06
verified: checked
verified_on: 2026-12-06
entities:
- brick-dense-retrieval
- stack-bge-m3
sources:
- src-audit-01-codebase-audit
- src-eval-results
- src-retrieval-replay-report-n-12-spike-s7
- src-user-direction-on-spike-s7-results
affects:
- brick-dense-retrieval
- stack-bge-m3
severity: medium
origin: observed
revealed_by:
- exp-hyperparam-sweep-n10
---

First gold passage, dense channel, August sweep to 2026-12-06: Q001 >50 to 3, Q002 33 to 1, Q003 >50 to >50, Q004 >50 to 1, Q009 32 to 39. The chunking changed in between (one chunk per paragraph); its share in the gain was not isolated.

Dense alone now finds 10 of 12 questions in its top 10, so the success criterion of exp-s3-dense (8 of 12) is already met without any variant: raise it before running the spike.

Hypotheses for the remaining misses: long-paragraph dilution, framing noise ("Bergson", "thèse", "image"), encoder truncation. Tested by exp-s3-dense.
