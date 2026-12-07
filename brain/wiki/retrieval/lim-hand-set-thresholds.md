---
id: lim-hand-set-thresholds
type: limitation
title: Hand-set confidence thresholds
summary: Retrieval-confidence tiers in confidence.py were set by hand from 3-4 items.
status: open
created: &id001 2026-12-02
updated: 2026-12-07
verified: checked
verified_on: 2026-12-07
entities:
- brick-reranking
- brick-frontend
sources:
- src-audit-01-codebase-audit
- src-retrieval-replay-report-n-40
affects:
- brick-reranking
severity: low
origin: observed
---

The lowest tier (best rerank score under 0.28), read as abstention on 40 questions, flags all 4 unanswerable ones (0.002 to 0.037) but also 5 of 36 answerable ones (0.118 to 0.222). The cut looks too high; 4 unanswerable questions are too few to set a new one. The engine itself never abstains: it only shows the tier.
