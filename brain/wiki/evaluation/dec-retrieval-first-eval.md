---
id: dec-retrieval-first-eval
type: decision
title: Retrieval-first, judge-free evaluation
summary: 40-question typed YAML set, recall@k, nDCG@10, work coverage, abstention, latency; LLM judges optional.
status: active
decided_on: 2026-12-07
created: &id001 2026-12-02
updated: 2026-12-07
verified: partial
verified_on: *id001
entities:
- concept-question-set
- brick-retrieval-metrics
- stack-ranx
- concept-config-hash
sources:
- src-audit-04-evaluation-monitoring
- src-user-direction-on-the-question-set-extension
rejected_options:
- RAGAS as primary metric
- Phoenix or Langfuse as evaluation platform
---

Regression gate: no loss over 1 item of recall@10 and no p95 rise over 20% on retrieval PRs. Checked by hand from the replay report, not automated yet.
