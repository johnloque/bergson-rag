---
id: lim-judge-polarity-blind
type: limitation
title: Local 7B judge blind to polarity
summary: Mistral 7B accepts negated claims as supported; a prompt rule only made it literalist.
status: accepted
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- stack-mistral-7b
- brick-faithfulness-judge
sources:
- src-auto-memory-import
- src-eval-results
- src-audit-02-ontology-proposal
affects:
- stack-mistral-7b
- brick-faithfulness-judge
severity: high
origin: observed
revealed_by:
- exp-judge-baseline-v3
- exp-judge-negation-opt
---

Obsolete with the local judge, kept as a test requirement: any future judge or extractor must pass the negation items of the calibration set (and ES p. 117). Also observed: prose instead of JSON (nan in RAGAS).
