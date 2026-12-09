---
id: dec-weight-of-a-lexical-field-in-a-passage
type: decision
title: Weight of a lexical field in a passage
summary: A field counts each word by its similarity to the seed word times its idf; passages are ranked
  by BM25 over the field.
status: active
created: &id001 2026-12-09
updated: 2026-12-09
verified: unchecked
decided_on: 2026-12-09
rejected_options:
- idf of the whole field (a 50-word field is in most passages, so it hardly discriminates)
- plain tf-idf with division by length (one hit in a very short passage weighs too much)
- a fixed cut at similarity 0.5 alone (arbitrary; idf already lowers frequent words)
- 50 neighbours (past the 20th, function words and unrelated adjectives; similarity falls too slowly for weighting to absorb them)
entities:
- stack-fasttext
- brick-ontology-graph
sources:
- src-user-direction-on-entry-points-and-field-weighting
---

## Context

S10 showed two biases: long passages hold more of any field, and a field of 50 fastText neighbours pulls in frequent concept words (conscience, perception, vérité) that dominate counts.

## Choice

A field holds the seed and its 20 nearest corpus lemmas by fastText similarity. The agent sees them and removes off-topic ones before any count, and may widen the field when a word it expects is missing. Similarity gives no natural cut (possible: 0.71 at the 1st neighbour, 0.51 at the 50th); 20 is the size the user judged, 15 and 16 relevant of 20.

The seed is the word or words the field is built from (lumière for the light field); with several seeds, their mean vector. Each word w of the field weighs `sim(w, seed) * idf(w)`, the seed itself with similarity 1; `idf(w) = log(N / passages containing w)`.

- Rate of a field in a set of passages: sum of `sim * idf * occurrences`, divided by the number of content words.
- Ranking passages from an image: BM25 with the field as the query, each word weighted by its similarity; BM25 saturates repeated words and normalises length gently.
- Fields found from a concept: the over-represented words are grouped by fastText kinship; each group's mean vector is the seed of a field, weighted the same way.

## Alternatives

See rejected options. Same logic of rarity as the passage-to-term links of dec-ppr-propagation.

## Consequences

The over-representation test uses these weighted rates (rule-how-to-read-the-field-over-representation-test). Implemented in eval/scripts/lexical_kinship.py for exp-s10-lexical-kinship.
