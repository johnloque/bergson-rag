---
id: lim-sequential-ids
type: limitation
title: Sequential paragraph and chunk ids
summary: Ids _p{n}/_c{n} shift after any inserted or removed paragraph, invalidating gold set, history and graph.
status: treated
created: 2026-12-02
updated: 2026-12-13
verified: partial
verified_on: 2026-12-02
entities:
- brick-tei-ingestion
- concept-passage
sources:
- src-audit-01-codebase-audit
affects:
- brick-tei-ingestion
severity: high
origin: observed
treated_by:
- dec-stable-passage-ids
---

No id depends on content; chunk ids also change with the chunking strategy. Treated on 2026-12-13 by
dec-stable-passage-ids: numbering restarts in each section, so a shift stays within one section, and the id
history records it.
