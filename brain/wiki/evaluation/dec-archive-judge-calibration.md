---
id: dec-archive-judge-calibration
type: decision
title: Archive the judge calibration tooling
summary: 'Proposed: move eval/scripts/judge_* and related tooling to archive/ with a README pointing to results.'
status: superseded
created: &id001 2026-12-02
updated: 2026-12-04
decided_on: 2026-12-04
verified: partial
verified_on: *id001
entities:
- brick-judge-calibration
sources:
- src-audit-01-codebase-audit
- src-audit-03-refactoring-plan
rejected_options:
- delete it
- keep it in place
---

Depends on q-archive-judge-calibration and q-judge-value-with-agent: the calibration set may serve a future judge.
