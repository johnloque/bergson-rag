---
id: exp-s7-eval-tool
type: experiment
title: 'Spike S7: evaluation tooling'
summary: Port metrics.py to ranx, try Phoenix or promptfoo half a day each.
status: planned
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- stack-ranx
- brick-retrieval-metrics
sources:
- src-audit-03-refactoring-plan
tests:
- stack-ranx
- dec-retrieval-first-eval
---

Success: full replay under 5 min, Markdown and SQLite output, no network call.
