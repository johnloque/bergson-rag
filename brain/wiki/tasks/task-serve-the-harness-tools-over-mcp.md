---
id: task-serve-the-harness-tools-over-mcp
type: task
title: Serve the harness tools over MCP
summary: uses_by_work, lexical_field, cooccurrence and sort_uses, as four separate tools; uses_by_work first.
status: todo
priority: p1
created: &id001 2026-12-17
updated: 2026-12-18
entities:
- brick-mcp-server
- stack-fasttext
- ms-phase7-agent-harness
milestone:
- ms-phase7-agent-harness
---


Prototypes: eval/s9/links.py (co-occurrence, G2 over sentences), eval/scripts/lexical_kinship.py (fields both ways, exp-s10-lexical-kinship). Co-occurrence in production: an inverted index from lemma to sentences built at ingestion (dec-cooccurrence-candidate-tool). BGE-M3 token vectors kept (exp-token-vectors-senses-of-a-word held): computed on demand for a term's occurrences, prototype eval/token_senses/run.py.

2026-12-18, p1 (src-user-direction-on-the-dissect-v4-run-on-c01): search alone missed three useful passages on C01: bergson_1896_MM_s4_p3, bergson_1907_EC_s3_p58, bergson_1932_2S_s4_p21. Once tools are served, rerun C01 and see whether they bring them back. The uses of a word by work tell a type 4 question which works to open.

2026-12-18: scope and gaps with the prototypes in dec-separate-harness-tools.

2026-12-18, order agreed with the user: uses_by_work, cooccurrence, the inventory of expressions (task-multi-word-terms-with-their-head-and-modifier-link), lexical_field, sort_uses. An expression such as élan vital counts as one term.
