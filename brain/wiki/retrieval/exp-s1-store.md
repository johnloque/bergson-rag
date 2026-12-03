---
id: exp-s1-store
type: experiment
title: 'Spike S1: LadybugDB vs Qdrant + SQLite graph'
summary: Does LadybugDB cover French FTS, exact filtered vectors and PPR stably enough to replace Qdrant?
status: planned
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- stack-ladybugdb
- stack-qdrant
- brick-retrieval-service
- concept-ppr
sources:
- src-audit-03-refactoring-plan
tests:
- stack-ladybugdb
- dec-store-interface
---

Keep LadybugDB only if FTS recall@10 >= BM25-Snowball, no recall loss under filter, rebuild < 10 min, active MIT project. Capped at 3 days; otherwise keep Qdrant behind Store.
