---
id: dec-store-interface
type: decision
title: Qdrant behind a Store interface
summary: 'Proposed: a Store protocol with Qdrant as reference implementation; LadybugDB only if spike S1 passes.'
status: proposed
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-retrieval-service
- stack-qdrant
- stack-ladybugdb
sources:
- src-audit-03-refactoring-plan
- src-audit-05-open-questions
rejected_options:
- SQLite FTS5 + sqlite-vec + SQLite graph
---

PPR fits in memory at ~2,200 passages, so native graph algorithms in the store are not required.
