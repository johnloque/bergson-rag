---
id: dec-stable-passage-ids
type: decision
title: Stable passage ids with content hash and id history
summary: 'Proposed: passage_id = work/section_ord/para_ord, content_sha, id_history table, legacy ids kept.'
status: proposed
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-stable-passage-ids
- concept-passage
sources:
- src-audit-03-refactoring-plan
- src-audit-01-codebase-audit
rejected_options:
- keep sequential _p{n}/_c{n} ids
---

Must precede any ontology (lim-sequential-ids). Migrates the question set and, if wanted, SQLite history.
