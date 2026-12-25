---
id: rule-read-replay-statistics
type: rule
title: How to read the replay statistics
summary: Compare configurations by their paired difference, its interval and its p-value; p above 0.05
  does not prove there is no effect.
status: active
created: &id001 2026-12-07
updated: *id001
verified: checked
verified_on: 2026-12-07
entities:
- brick-retrieval-metrics
sources:
- src-user-direction-on-the-question-set-extension
- src-retrieval-replay-report-n-40
severity: recommended
verification: A claim that one configuration beats another quotes the paired difference, its interval and its p-value.
applies_to:
- brick-retrieval-metrics
derives_from:
- dec-eval-priorities
- src-user-direction-on-the-question-set-extension
---

Implementation: `eval/scripts/stats.py`. The unit is the question; unanswerable ones are excluded.

**Interval** (percentile bootstrap). Questions are redrawn with replacement 9,999 times; the interval holds 95% of the resulting means. It says how far the score could move with other questions of the same kind. It does not cover annotation errors or unjudged passages (counted as irrelevant). To compare two configurations, read the interval of their difference, not whether their two intervals overlap.

**p-value** (two-sided paired permutation test).
- Statistic: the mean D of the per-question differences d_i, not a single d_i.
- Null hypothesis: the two configurations are interchangeable on each question, so each d_i is as likely positive as negative. No normal or Student law is assumed: D follows the law of (1/n) sum(e_i |d_i|), with e_i = +1 or -1 at random, centred on 0. All sign flips are enumerated up to 13 questions, 9,999 are drawn (fixed seed) beyond. Ties (d_i = 0) carry no information.
- Meaning: how often a mean difference at least this large, in either direction, would appear if there were no effect. It is neither the probability that there is no effect nor the size of the effect.
- p >= 0.05: the null hypothesis is not rejected, which does not prove it; the set may be too small to detect the gain. 0.05 is a convention: 0.054 and 0.049 say nearly the same thing.
- The report makes 9 uncorrected comparisons; the strictest correction (Bonferroni) puts the threshold at 0.05 / 9, about 0.006.

Example (first replay on 40 questions, before any pooled judgment; 36 answerable, hybrid to hybrid + rerank, nDCG@10): +0.057 [-0.000, +0.110], p = 0.054, 23 wins, 9 ties, 4 losses. Encouraging by its size and regularity, not established.
