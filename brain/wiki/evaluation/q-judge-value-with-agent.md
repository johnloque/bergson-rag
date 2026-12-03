---
id: q-judge-value-with-agent
type: question
title: Value of a judge and evaluation framework next to the agent
summary: Does an independent judge and evaluation framework still add value when an agent generates?
status: open
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-citation-guardrails
- brick-citation-verification
- brick-faithfulness-judge
- brick-retrieval-metrics
sources:
- src-user-direction-2026-12-02
- src-audit-04-evaluation-monitoring
about:
- brick-citation-verification
- brick-citation-guardrails
- brick-faithfulness-judge
- brick-retrieval-metrics
default_hypothesis: 'Yes in three layers: judge-free retrieval metrics (core), deterministic citation checks, optional
  stronger judge separate from the generating agent, tested on the calibration set.'
decider: user
blocks:
- dec-archive-judge-calibration
---

Decider: the user. Default hypothesis: Yes in three layers: judge-free retrieval metrics (core), deterministic citation checks, optional stronger judge separate from the generating agent, tested on the calibration set.
