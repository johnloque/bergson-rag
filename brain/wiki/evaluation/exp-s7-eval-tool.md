---
id: exp-s7-eval-tool
type: experiment
title: 'Spike S7: evaluation tooling'
summary: Port metrics.py to ranx with bootstrap intervals and paired tests; Phoenix and promptfoo dropped (dec-eval-priorities).
status: planned
created: &id001 2026-12-02
updated: 2026-12-04
verified: partial
verified_on: *id001
entities:
- stack-ranx
- brick-retrieval-metrics
sources:
- src-audit-03-refactoring-plan
- src-user-direction-2026-12-04
tests:
- stack-ranx
- dec-retrieval-first-eval
---

Success: full replay under 5 min, Markdown and SQLite output, no network call.
