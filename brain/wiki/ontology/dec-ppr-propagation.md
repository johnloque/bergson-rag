---
id: dec-ppr-propagation
type: decision
title: Propagation formula of the graph association
summary: PPR restarting from the question, with a fixed share of each step per link type; values are starting
  points for S6.
status: superseded
created: &id001 2026-12-08
updated: 2026-12-17
verified: unchecked
entities:
- brick-graph-channel
- concept-ppr
- brick-ontology-graph
- stack-fasttext
- stack-bge-m3
sources:
- src-user-direction-on-lexical-kinship
- src-gutierrez2024hipporag
- src-user-direction-on-entry-points-and-field-weighting
decided_on: 2026-12-08
rejected_options:
- one global weight per link, without a share per type (numerous links would dominate)
---

`r = a * s + (1 - a) * P^T * r`, repeated until stable; passages are ranked by `r`.

- `s`, the start, depends on the question and shares a total of 1 (revised 2026-12-09): the passages closest to it by the BGE-M3 dense vector; and each term named in the question whose ColBERT vector there is close to its occurrences in Bergson's sense. A sentence vector is never compared with occurrence vectors: the model was not trained for it.
  A word of the question absent from the corpus enters through its fastText neighbours among corpus lemmas, with a low weight; the agent sees them and removes off-topic ones before propagation.
- `a`, the restart: 0.5, the value HippoRAG tuned on 100 examples, where results were rather robust to it.
- `P`, the moves, does not depend on the question. Each link type has a fixed share, so that thousands of computed links cannot drown a few attested ones: `mentionne` 0.60, attested relations 0.25, suggested `apparente_a` 0.10, `proche_de` 0.05. Shares of absent types are redistributed.
- Inside a type: passage to term by rarity, `log(N / passages containing the term)`; term to passage by `log(1 + occurrences)`; word to word by fastText similarity, over the 20 nearest neighbours (revised 2026-12-09 from 50, see dec-weight-of-a-lexical-field-in-a-passage: noise past the 20th). Ten were too few; 20 still loses éclairer, 32nd neighbour of lumière.

The shares and the number of neighbours are the agent's judgement, ordered by how far each link can be trusted, not measured. S6 tests few variants: 40 questions cannot tune many parameters.

The score means "linked to", never "in agreement with": the link types followed are returned with the results. Completes dec-passage-nodes-ppr.

2026-12-16 (dec-ontology-v2-terms-and-affinity): the share of `mentionne` (0.60) covers all of `mentionne`, computed mentions of terms included, that of suggested `apparente_a` (0.10) the suggested `affinite`.

2026-12-16, agreed with the user: term to passage no longer by `log(1 + occurrences)`, which favours long passages, but by BM25 saturation, `tf * (k1 + 1) / (tf + k1 * (1 - b + b * length / mean length))`, length in content words, k1 = 1.2 and b = 0.75 as in dec-weight-of-a-lexical-field-in-a-passage (eval/scripts/lexical_kinship.py). Passage to term stays by rarity.

2026-12-17: superseded by dec-query-time-reasoning-graph, PPR dropped.
