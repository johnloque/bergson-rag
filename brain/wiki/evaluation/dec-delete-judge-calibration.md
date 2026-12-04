---
id: dec-delete-judge-calibration
type: decision
title: Delete the judge calibration tooling
summary: Judge calibration, prompt variants and RAGAS scripts deleted on 2026-12-04, not archived; git
  history keeps them for a future judge.
status: active
created: &id001 2026-12-04
updated: *id001
decided_on: *id001
verified: unchecked
entities:
- brick-judge-calibration
sources: []
supersedes:
- dec-archive-judge-calibration
rejected_options:
- archive it under archive/ with a README
- keep it in place
---

## Context

task-remove-local-generation removed every LLM call from the repo; the calibration tooling only served the
local faithfulness judge.

## Choice

The user chose the full removal: calibration set, frozen judge, judge and prompt selection scripts, prompt
variants and RAGAS evaluation are deleted.

## Alternatives

Archiving under archive/ kept dead code in the tree for a judge that may never return.

## Consequences

q-judge-value-with-agent stays open: a future judge can restore the calibration set from git history.
