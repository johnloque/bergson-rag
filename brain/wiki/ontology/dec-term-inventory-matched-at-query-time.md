---
id: dec-term-inventory-matched-at-query-time
type: decision
title: Term inventory computed once, matched in the query and the passages
summary: 'Salient nouns and multi-word terms computed once over the corpus without an LLM; at query time they are
  found in the query and in the passages returned.'
status: active
created: &id001 2026-12-17
updated: *id001
decided_on: *id001
verified: checked
verified_on: *id001
entities:
- brick-ontology-graph
- brick-mcp-server
- stack-spacy
sources:
- src-user-direction-on-the-roadmap-after-s9
rejected_options:
- computing keywords anew for each query
- GLiNER (exp-gliner-term-spotting)
---

## Choice

- At ingestion, without an LLM: salient nouns (G2 of a noun in a section against the rest; task-compute-the-termes-from-salient-nouns) and multi-word terms (POS patterns on lemmas, G2 of adjacent words, C-value; task-multi-word-terms-with-their-head-and-modifier-link), each expression linked to its head word and its modifier. The result is a vocabulary, not relations: it is no extraction over the whole corpus (dec-extraction-only-at-query-time).
- At query time nothing is recomputed: the inventory is matched in the user's query and in the passages returned. These matches are the keywords of the agent harness: entry points of lookup_terms, units for co-occurrence and lexical fields, labels for grouping the ends of relations extracted at query time.

## Note

G2 is one test used three ways: a noun in a section against the rest (salient nouns), two words in a sentence (co-occurrence, eval/s9/links.py), two adjacent words (multi-word terms).
