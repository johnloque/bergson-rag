---
id: dec-extraction-recall-capture-recapture
type: decision
title: Extraction recall by multi-extractor capture-recapture
summary: 'Recall estimated without human annotation: 3-4 independent heterogeneous extractors, Chao or
  log-linear estimate, plus an accumulation curve.'
status: active
decided_on: 2026-12-04
created: &id001 2026-12-04
updated: *id001
verified: unchecked
entities:
- brick-ontology-graph
- stack-gliner
sources:
- src-user-direction-2026-12-04
- src-gutierrez2024hipporag
rejected_options:
- a canonical list of expected relations written by the user (human bias)
- an exhaustively hand-annotated sample of passages (human bias, cost)
---

Measures recall in spike S4 and phase 6; extraction recall matters because weak extraction collapses graph retrieval (src-gutierrez2024hipporag).

- Run 3-4 independent, heterogeneous extractors on the same passages: two LLM families, two prompts, and one LLM-free extractor (explicit-cue patterns over GLiNER term spans, exp-gliner-term-spotting; GLiNER dropped on 2026-12-17, so another LLM-free extractor is needed).
- A relation is a canonical triple (term, type, term) with its passage, after canonicalisation (dec-schema-canonicalisation-protocol).
- From how many extractors find each relation, estimate the total with a Chao or log-linear estimator, which tolerates correlated extractors; each extractor's recall follows.
- Complement: accumulation curve of distinct relations over repeated runs; saturation and a fitted asymptote give a second estimate.
- Limit: recall is relative to what some extractor can find; relations no extractor sees stay invisible, hence the LLM-free extractor to diversify errors.
