---
id: q-diachronic-graph
type: question
title: Should the graph model diachronic semantic drift?
summary: How should traversal take into account that Bergson's terms shift meaning between 1888 and 1934 (intuition before/after 1903, image, durée)?
status: resolved
created: &id001 2026-12-03
updated: *id001
verified: unchecked
entities:
- brick-ontology-graph
- stack-bge-m3
sources:
- src-user-direction-2026-12-03
- src-audit-02-ontology-proposal
about:
- brick-ontology-graph
default_hypothesis: Light version first - each edge keeps the works and dates of its evidence passages, traversal can be restricted or weighted by period, term profiles are computed per work to measure drift, and a concept is split by period only when the texts attest it.
decider: user
resolved_by:
- dec-diachronic-weighting
---

Granularity is coarse (8 works); Bergson's own retrospective readings (PM introduction, 1934) carry an anachronism risk.
