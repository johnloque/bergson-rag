---
id: src-user-direction-on-entry-points-and-field-weighting
type: source
title: User direction on entry points and field weighting
summary: 'Conversation of 2026-12-09: ColBERT term entry, fastText use at query time, field weighting
  by similarity and idf with BM25, permutation test.'
origin: user
kind: conversation
access: Claude Code session, 2026-12-09
consulted_on: 2026-12-09
entities:
- stack-fasttext
- stack-bge-m3
- brick-graph-channel
- brick-ontology-graph
---

- Asked whether comparing a question vector with vectors of occurrences makes sense; agreed it does not (dense sentence vector against token vectors). Validated instead: passages are the only entry by meaning, a term named in the question enters if its ColBERT vector in the question is close to its occurrences in Bergson's sense.
- Agreed on fastText at query time: it turns a word into a list of words before a structured query, and is a separate kinship tool for the agent; the normal search is never expanded.
- Proposed a tf-idf normalisation over fields instead of single terms. Validated the agent's version: idf per word inside the field, weighted by similarity to the seed word, passages ranked by BM25 over the field.
- Validated the principle of the over-representation test (same works, weighted rates, permutation on passages within each work, bootstrap interval, Benjamini-Hochberg over the concepts). Asked for it to be written down, to be explained again regularly.
- Validated fastText entry points for query words absent from the corpus: their nearest corpus lemmas enter with a low weight, the agent removes off-topic ones before propagation, the normal search is never expanded.
- Found the example of groups around virtuel very strong, the continuation of what the user's master's thesis tried to show. Design choices fixed until further notice; the grouping is meant to become an agent tool. Asked to rebuild the S10 report with all of it.
