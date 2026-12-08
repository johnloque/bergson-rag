---
id: dec-ppr-propagation
type: decision
title: Propagation formula of the graph association
summary: PPR restarting from the question, with a fixed share of each step per link type; values are starting
  points for S6.
status: active
created: &id001 2026-12-08
updated: *id001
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
decided_on: 2026-12-08
rejected_options:
- one global weight per link, without a share per type (numerous links would dominate)
---

`r = a * s + (1 - a) * P^T * r`, repeated until stable; passages are ranked by `r`.

- `s`, the start, depends on the question: the passages and terms closest to it by BGE-M3 share a total of 1.
- `a`, the restart: 0.5, the value HippoRAG tuned on 100 examples, where results were rather robust to it.
- `P`, the moves, does not depend on the question. Each link type has a fixed share, so that thousands of computed links cannot drown a few attested ones: `mentionne` 0.60, attested relations 0.25, suggested `apparente_a` 0.10, `proche_de` 0.05. Shares of absent types are redistributed.
- Inside a type: passage to term by rarity, `log(N / passages containing the term)`; term to passage by `log(1 + occurrences)`; word to word by fastText similarity, over the 50 nearest neighbours. Ten were too few: éclairer is the 32nd neighbour of lumière.

The shares and the number of neighbours are the agent's judgement, ordered by how far each link can be trusted, not measured. S6 tests few variants: 40 questions cannot tune many parameters.

The score means "linked to", never "in agreement with": the link types followed are returned with the results. Completes dec-passage-nodes-ppr.
