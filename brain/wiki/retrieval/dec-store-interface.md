---
id: dec-store-interface
type: decision
title: Qdrant behind a Store interface
summary: Qdrant stays the text store, isolated behind a Store protocol in phase 3; LadybugDB only a candidate for the graph.
status: active
decided_on: 2026-12-08
created: 2026-12-02
updated: 2026-12-08
verified: checked
verified_on: 2026-12-08
entities:
- brick-retrieval-service
- stack-qdrant
- stack-ladybugdb
sources:
- src-audit-03-refactoring-plan
- src-audit-05-open-questions
- src-spike-s1-measurements
- src-user-direction-on-spike-s1-and-the-store
rejected_options:
- SQLite FTS5 + sqlite-vec + SQLite graph
- LadybugDB now (exp-s1-store)
justified_by:
- exp-s1-store
---

LadybugDB ranks as well as Qdrant, but its word index silently misses rows after a crash and the project is young (exp-s1-store). It stays a candidate for structured graph queries, next to Qdrant (exp-s9-graph-queries). Keep the protocol to the operations the engine needs.

PPR fits in memory at ~2,200 passages (about 8 ms), so native graph algorithms in the store are not required.
