---
id: dec-hybrid-search-atomic-tool
type: decision
title: Hybrid search stays one atomic tool
summary: The agent's search is the hybrid (BGE-M3 dense plus BM25 on stems, fused, reranked); no BM25-only tool.
status: active
created: &id001 2026-12-17
updated: *id001
decided_on: *id001
verified: checked
verified_on: *id001
entities:
- brick-sparse-bm25
- brick-mcp-server
sources:
- src-user-direction-on-the-roadmap-after-s9
rejected_options:
- BM25 alone on the words of the question as the first entry point of the agent harness
---

## Context

The user's first sketch of the agent harness entered the corpus by BM25 on the question's keywords. The hybrid already holds a BM25 channel, on stems (src/retrieval/hybrid.py), and copes with the gap between the user's words and Bergson's.

## Choice

`search` stays the single search tool of the agent, hybrid and reranked. Other tools (lexical fields, co-occurrence, lookup_terms) give words or sentences, not a second search engine.

## Consequences

exp-s2-bm25-french only tunes the lexical channel inside the hybrid (stems or lemmas), under ms-phase5-text-retrieval; it is no longer a step towards a BM25 tool.
