---
id: dec-vector-roles
type: decision
title: Roles and storage of the vectors
summary: BGE-M3 for meaning in context, fastText for general kinship; the graph keeps links drawn from
  vectors, never the vectors.
status: active
created: &id001 2026-12-08
updated: 2026-12-09
verified: unchecked
entities:
- stack-bge-m3
- stack-fasttext
- stack-qdrant
- brick-ontology-graph
- brick-graph-channel
sources:
- src-user-direction-on-lexical-kinship
- src-user-direction-on-entry-points-and-field-weighting
decided_on: 2026-12-08
rejected_options:
- vectors stored in the graph
- a table of word positions
- automatic expansion of every query
---

| Vector | Answers | Storage |
|---|---|---|
| BGE-M3, one per passage | which passages speak of this | Qdrant, current collection |
| BGE-M3, one per occurrence of the ontology terms | where is the word used in this sense | Qdrant, second collection, after S4 |
| fastText, one per lemma | which words are related in general | one small file loaded in memory |

- When the graph is built, vectors create the links that do not depend on the question (`proche_de`, suggested `apparente_a`). At query time BGE-M3 gives the entry points and their weights (dec-ppr-propagation): dense vectors for passages, ColBERT vectors to check that a term named in the question is used in Bergson's sense. Before a structured query, fastText turns a word into a list of words.
- Scores of the two models are never compared: use them in turn, or fuse rankings.
- The normal search is not expanded with neighbours; kinship is a separate tool for the agent.
- Frequencies come from `mentionne` links with counts, concordances from the lemma files.
- All of it is derived from the corpus, rebuilt by script, outside git. Upper bound for the occurrences: 243,000 nouns, verbs and adjectives, about 500 MB at half precision.
