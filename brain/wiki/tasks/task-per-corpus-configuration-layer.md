---
id: task-per-corpus-configuration-layer
type: task
title: Per-corpus configuration layer
summary: 'One configuration per corpus: language, linguistic tools, segmentation rules, reference format.'
status: doing
priority: p2
created: 2026-12-11
updated: 2026-12-14
entities:
- concept-mediatheque
---

Holds what dec-retrieval-engine-reusable-for-the-whole-media-libr lists as corpus-specific: language, stemmer, lexical vectors, segmentation, reference format, and the retrieval parameters to recalibrate per corpus.

Includes the MCP texts that still name the author (server name, instructions, citation format, tool descriptions), taken over from task-configurable-author-references-mcp-tool-texts-incl. Rerun S11 variant D afterwards to check that nothing is lost.

2026-12-14: MCP texts done. src/corpora/<id>.toml (loaded by src/corpus.py for CORPUS_ID) gives the author, citation author, language and example passage id; the server name is the corpus id. Rendered texts are unchanged for Bergson (only a stray line break in the search description is gone), so S11 D needs no rerun. Left: language tools, segmentation, reference format beyond the author, retrieval parameters, the Qdrant collection name and the work table (src/works.py).
