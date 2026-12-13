---
id: src-user-direction-on-a-reusable-engine-for-the-media
type: source
title: User direction on a reusable engine for the media library
summary: 'Conversation of 2026-12-11: engine to become generic (kb-core), Bergson one corpus among others;
  five changes to make now.'
origin: user
kind: conversation
access: Claude Code session, 2026-12-11
consulted_on: 2026-12-11
entities:
- concept-mediatheque
- brick-mcp-server
---

- Before rerunning S11, the user gave a direction, status proposed: long term, the retrieval engine becomes a generic engine (future `kb-core`), and Bergson's works one corpus among others in the media library, which will accept arbitrary texts (epub, PDF). Not the implementation to target now.
- Extracting the engine into its own repo is triggered by a second consumer, not before.
- Changes to make now: (1) prefix passage ids with the corpus id (`bergson_`); (2) a per-corpus configuration layer (language, linguistic tools, segmentation rules, reference format); (3) a two-level ontology, core media library plus a philosophy extension describing the history of thought in general, not Bergson; (4) author references configurable, MCP tool names and descriptions included; (5) corpus_id kept in the retrieval trace.
- Corpus-specific points named by the user: Snowball stems and fastText lemma vectors depend on the language (dense channel and reranker are multilingual); RRF k, 50 candidates per channel, graph link weights (0.60 / 0.25 / 0.10 / 0.05) and PageRank alpha 0.5 were calibrated on 12 questions and must be re-evaluated per corpus; BM25 idf and the S10 over-representation statistics depend on the reference corpus and must be computed per corpus or collection, so that adding documents does not change Bergson's results; stable paragraph ids relied on a frozen corpus: with user-added texts, ids derive from content and position, reimport is handled, and removing a document cleans Qdrant, BM25 and the graph.
- Agreed the same day: run S11 first with tool texts and skill unchanged, logging the corpus in its call log; then points 1 to 4, in that order.
