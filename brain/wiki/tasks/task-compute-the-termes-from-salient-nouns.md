---
id: task-compute-the-termes-from-salient-nouns
type: task
title: Compute the Termes from salient nouns
summary: Nouns with G2 >= 50 and a rate at least 3 times the rest become Termes, as agreed on 2026-12-16;
  script outside eval.
status: todo
priority: p2
created: &id001 2026-12-17
updated: 2026-12-26
entities:
- brick-ontology-graph
- ms-phase6-ontology
milestone:
- ms-phase6-ontology
---


Agreed on 2026-12-16 (dec-ontology-v2-terms-and-affinity): log-likelihood against the rest of the corpus, starting threshold 50 and rate ratio 3 (287 nouns then; 302 with the majority lemma table of eval/s9). Needed by lexical_field, which marks the author's Termes, and by the grouping of extracted ends.

Computed once at ingestion; at query time matched in the query and the passages returned (dec-term-inventory-matched-at-query-time).

2026-12-18: the expressions are computed (src/lexicon/expressions.py). Matching both vocabularies in the query and the passages returned is not coded.

2026-12-26: from p1 to p2, no present need asks for it (dec-the-schema-serves-the-trace-only).
