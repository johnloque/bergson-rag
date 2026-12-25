---
id: src-user-direction-on-the-roadmap-after-s9
type: source
title: User direction on the roadmap after S9
summary: 'Conversation of 2026-12-17: extraction over the whole corpus removed; hybrid search kept as
  one atomic tool, no BM25 alone.'
origin: user
kind: conversation
access: Claude Code session, 2026-12-17
consulted_on: 2026-12-17
entities:
- brick-ontology-graph
- brick-sparse-bm25
- brick-mcp-server
---


- Shown a proposed roadmap where phase 7 (agent harness) is the main track and phase 6 is reduced to terms and schema.
- Asked to remove extraction over the whole corpus from the roadmap.
- Hybrid search (BGE-M3 dense plus BM25 on stems, reranked) stays one atomic tool; BM25 alone is no longer considered.
- Dropped GLiNER; asked whether basic n-grams suffice for multi-word terms.
- Approved a test of BGE-M3 token vectors on the senses of one word before any index.
- Asked what phases 3 and 4 are, what GLiNER is, and whether BGE-M3 token vectors stay relevant now.
- Validated the split between API and MCP, the agent writing its trace through an MCP tool included.
- Asked in which context multi-word terms would be used.
- Asked to keep a link between single-word terms and the multi-word terms that contain them; agreed to put multi-word terms and these links in phase 6.
- Agreed to start phase 7 without waiting for phases 3 and 4.
- Asked for the C-value and G2 to be explained; validated the principle: salient nouns and multi-word terms, computed once, are found in the query and in the passages returned.
