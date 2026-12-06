---
id: task-bootstrap-intervals
type: task
title: Bootstrap intervals and paired tests in the retrieval replay
summary: Per-question recall@10, nDCG@10, MRR; bootstrap CI on means and on paired differences between
  configurations; paired permutation tests.
status: done
priority: p1
created: &id001 2026-12-04
updated: 2026-12-06
done_on: 2026-12-06
entities:
- brick-retrieval-metrics
- stack-ranx
- ms-phase1-eval-baseline
milestone:
- ms-phase1-eval-baseline
---

Unit of resampling is the question. Report each metric with its 95% interval and every configuration comparison as a paired difference with its interval (dec-eval-priorities).
