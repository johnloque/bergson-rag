---
id: lim-sequential-ids
type: limitation
title: Sequential paragraph and chunk ids
summary: Ids _p{n}/_c{n} shift after any inserted or removed paragraph, invalidating gold set, history and graph.
status: open
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-tei-ingestion
- concept-passage
sources:
- src-audit-01-codebase-audit
affects:
- brick-tei-ingestion
severity: high
origin: observed
---

No id depends on content; chunk ids also change with the chunking strategy. Proposed fix: dec-stable-passage-ids.
