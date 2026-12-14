---
id: dec-retrieval-engine-reusable-for-the-whole-media-libr
type: decision
title: Retrieval engine reusable for the whole media library
summary: 'Proposed: the engine becomes generic (future kb-core), Bergson one corpus among others; extraction
  into its own repo only when a second consumer comes.'
status: proposed
created: &id001 2026-12-11
updated: *id001
verified: unchecked
entities:
- concept-mediatheque
- brick-mcp-server
- brick-stable-passage-ids
- concept-passage
sources:
- src-user-direction-on-a-reusable-engine-for-the-media
---

## Context

Bergson-RAG is the test bench of the media library (concept-mediatheque), which will take arbitrary texts (epub, PDF). Several parts assume one frozen French corpus (src-user-direction-on-a-reusable-engine-for-the-media).

## Choice

Long-term goal, not the implementation to target now: the retrieval engine becomes generic (future `kb-core`) and Bergson's works one corpus among others. The engine moves to its own repo only when a second consumer needs it. Changes now: task-prefix-passage-ids-with-the-corpus-id, task-per-corpus-configuration-layer, task-two-level-ontology-core-and-philosophy, task-configurable-author-references-mcp-tool-texts-incl, task-corpus-id-in-the-retrieval-trace.

## Alternatives

Extracting the engine now, before a second consumer shows what is really shared.

## Consequences

- Per corpus: Snowball stems and fastText lemma vectors follow its language; the dense channel and the reranker are multilingual.
- Re-evaluated on each new corpus: RRF k, 50 candidates per channel, graph link weights and PageRank alpha (dec-hybrid-retrieval). The user states they were calibrated on 12 questions; the question set now has 40.
- BM25 idf and the S10 over-representation statistics are computed per corpus or collection, so that adding documents does not change Bergson's results.
- Ids derive from content and position, reimport is handled, removing a document cleans Qdrant, BM25 and the graph (dec-stable-passage-ids, lim-sequential-ids). Partly answers q-mediatheque-scope (which sources), not when.
- The dissect skill and the MCP tool texts name Bergson (dec-dissect-skill, dec-mcp-exposure); S11 runs with them unchanged. Since 2026-12-11 the skill no longer does (S11 variant E).
