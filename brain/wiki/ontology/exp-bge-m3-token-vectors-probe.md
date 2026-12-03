---
id: exp-bge-m3-token-vectors-probe
type: experiment
title: BGE-M3 per-token vectors separate senses of a term
summary: 'Probe: last-layer and ColBERT token vectors of durée and image separate Bergson''s sense from
  everyday uses, style controlled; ColBERT wider.'
status: done
created: &id001 2026-12-03
updated: *id001
verified: unchecked
entities:
- brick-ontology-graph
- stack-bge-m3
sources:
- src-user-direction-2026-12-03
tests:
- stack-bge-m3
verdict: 'Usable. Mean of sub-word token vectors per occurrence (pinned revision 5617a9f): Bergson occurrences closer to own centroid 6/6 for both terms; ColBERT cosines Bergson 0.70, everyday 0.57, across 0.45 (hidden: 0.83/0.74/0.70).'
decides:
- dec-semantic-proximity-layer
---

- Setup: 59 occurrences of durée and 22 of image from the Essai chunks, against 6 everyday sentences each. Hidden = last-layer state via transformers; ColBERT = FlagEmbedding's head, normalize(colbert_linear(hidden)), colbert_linear.pt (2.1 MB) shipped in the pinned revision, not downloaded by sentence-transformers.
- Style control: 6 short modern sentences using durée in Bergson's sense sit closer to the corpus centroid (6/6, both vector kinds), so the gap is not only period style or length.
- Limits: two terms, invented control sentences, one work; no in-corpus sense split or diachronic test yet.
