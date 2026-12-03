---
id: rule-fast-tests-no-processed-data
type: rule
title: Fast tests never read data/processed
summary: data/processed is gitignored, so CI has none of it; fast tests build their own fixtures under tmp_path.
status: active
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities: []
sources: &id002
- src-auto-memory-import
severity: mandatory
verification: pytest -m 'not slow' passes with data/processed/chunks moved aside (to the scratchpad), then restored.
applies_to:
- project
derives_from: *id002
---

A test reading DEFAULT_CHUNKS_DIR passed locally and failed in CI (PR #58, 2026-10-09).
