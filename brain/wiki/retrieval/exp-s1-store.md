---
id: exp-s1-store
type: experiment
title: 'Spike S1: LadybugDB vs Qdrant + SQLite graph'
summary: LadybugDB ranks as well as Qdrant, but its word index silently misses rows after a crash and its PPR does
  not load on macOS arm64.
status: done
created: 2026-12-02
updated: 2026-12-08
verified: checked
verified_on: 2026-12-08
entities:
- stack-ladybugdb
- stack-qdrant
- brick-retrieval-service
- concept-ppr
sources:
- src-audit-03-refactoring-plan
- src-spike-s1-measurements
- src-ladybugdb-repository-and-documentation
tests:
- stack-ladybugdb
- dec-store-interface
verdict: The four measurable criteria are met, stability and PPR are not; Qdrant stays, behind a Store
  interface.
decides:
- dec-store-interface
---

Criteria set beforehand: word search recall@10 at least equal to BM25-Snowball, no recall loss under filter, rebuild under 10 min, active MIT project. All met (encoding excluded, it does not depend on the store). The question also asked for stability and PPR:

- After a kill, rows written since the last checkpoint are in the table but absent from the word index, with no error (upstream issue 1241, reproduced). Rebuilding the index repairs it.
- `GDS_PPR` exists but the `algo` extension does not load on macOS arm64 (issue 1190). PPR in memory takes about 8 ms, so this does not block the graph channel.
- A `?` in a word query is a wildcard: strip punctuation, or recall@10 falls from 0.861 to 0.139.
- Extensions are downloaded separately and removed from the server for older releases (issue 1706): keep a copy.

What it would bring: no server to run, passages and graph in one file. Rerun `eval/scripts/compare_stores.py` when the blind-reviewed grades are in `questions.yaml`.
