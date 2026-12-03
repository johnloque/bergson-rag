---
id: rule-measured-experiments
type: rule
title: Retrieval changes are measured on an exp/ branch first
summary: A retrieval or prompt change becomes the baseline only after a measured comparison on the question set.
status: active
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities: []
sources: &id002
- src-contributing
- src-legacy-roadmap
- src-audit-03-refactoring-plan
severity: recommended
verification: The PR of a retrieval change links a replay report compared with the current baseline.
applies_to:
- project
derives_from: *id002
---

One branch per variant, metrics in the PR. The audit adds frozen questions to avoid overfitting.
