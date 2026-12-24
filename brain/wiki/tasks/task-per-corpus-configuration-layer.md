---
id: task-per-corpus-configuration-layer
type: task
title: Per-corpus configuration layer
summary: 'One configuration per corpus: language, linguistic tools, segmentation rules, reference format.'
status: doing
priority: p2
created: 2026-12-11
updated: 2026-12-24
entities:
- concept-mediatheque
---

Holds what dec-retrieval-engine-reusable-for-the-whole-media-libr lists as corpus-specific: language, stemmer, lexical vectors, segmentation, reference format, and the retrieval parameters to recalibrate per corpus.

Includes the MCP texts that still name the author (server name, instructions, citation format, tool descriptions), taken over from task-configurable-author-references-mcp-tool-texts-incl. Rerun S11 variant D afterwards to check that nothing is lost.

2026-12-24: MCP texts done, redone on main from a branch of 2026-12-14 written before the lexical tools. src/corpora/<id>.toml, read by src/corpus.py for CORPUS_ID, gives the author, citation author, language and example passage id; the server name is the corpus id. What the agent reads is unchanged for Bergson but for line breaks in the search description, so S11 D needs no rerun. Left: linguistic tools (lexical index, fastText vectors, "general French" in lexical_field), segmentation, reference format beyond the author, retrieval parameters, the Qdrant collection name and the work table (src/works.py).
