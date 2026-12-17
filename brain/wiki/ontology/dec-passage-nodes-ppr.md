---
id: dec-passage-nodes-ppr
type: decision
title: Passage nodes and IDF weighting in the PPR graph
summary: 'Default graph channel: passages are PPR nodes linked to every term they mention, seeded by dense
  score, with IDF-like node weighting.'
status: abandoned
decided_on: 2026-12-04
created: &id001 2026-12-04
updated: 2026-12-17
verified: unchecked
entities:
- brick-graph-channel
- concept-ppr
- brick-ontology-graph
- stack-bge-m3
sources:
- src-user-direction-2026-12-04
- src-gutierrez2024hipporag
rejected_options:
- PPR over concept relations only, passages as evidence afterwards (kept as S6 comparison)
---

Amends brick-graph-channel. Default: passages are nodes of the PPR graph, linked by `mentions` edges to every term they contain (not only to relations they evidence), and they can be seeded by their dense score against the query, so text and graph signals meet in one propagation (HippoRAG 2 reports about +6 R@5 from passage nodes; src-gutierrez2024hipporag). Seeds and propagation are weighted by an IDF-like node specificity, so frequent generic terms spread less mass.

The earlier plan (PPR over validated concept relations only, passages returned as evidence afterwards) stays as the comparison variant in spike S6 (exp-s6-ppr). PPR itself is tested against simple baselines (text only, direct neighbours), since some papers report no reliable gain.

Formula and weights: dec-ppr-propagation.

2026-12-17: abandoned with PPR (dec-query-time-reasoning-graph).
