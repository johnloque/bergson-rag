---
id: src-yamada2021frames
type: source
title: 'Yamada et al. 2021: masked embeddings for frames'
summary: Groups verbs by semantic frame with mostly masked vectors, first within each verb, then across
  verbs.
origin: external
kind: article
access: https://arxiv.org/abs/2105.13466 (ACL 2021)
consulted_on: 2026-12-08
entities:
- brick-ontology-graph
---

Abstract and relevant passages read on 2026-12-08, not the whole article. English FrameNet, verbs only. Purity F-score 73.0 for the best two-step model against 56.0 in one step; the best weight of the masked vector is 0.7 there. One group per verb in the first step is close (70.1). For us: closest work to grouping occurrences across lemmas.
