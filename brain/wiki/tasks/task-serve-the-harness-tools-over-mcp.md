---
id: task-serve-the-harness-tools-over-mcp
type: task
title: Serve the harness tools over MCP
summary: list_works, co-occurrence with specificity (inverted index), lexical fields from an image and
  from a concept, lookup_terms.
status: todo
priority: p2
created: &id001 2026-12-17
updated: *id001
entities:
- brick-mcp-server
- stack-fasttext
- ms-phase7-agent-harness
milestone:
- ms-phase7-agent-harness
---


Prototypes: eval/s9/links.py (co-occurrence, G2 over sentences), eval/scripts/lexical_kinship.py (fields both ways, exp-s10-lexical-kinship). Co-occurrence in production: an inverted index from lemma to sentences built at ingestion (dec-cooccurrence-candidate-tool). BGE-M3 token vectors kept (exp-token-vectors-senses-of-a-word held): computed on demand for a term's occurrences, prototype eval/token_senses/run.py.
