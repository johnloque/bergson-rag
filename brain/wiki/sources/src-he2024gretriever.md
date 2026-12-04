---
id: src-he2024gretriever
type: source
title: 'He et al. 2024: G-Retriever'
summary: 'RAG over textual graphs: retrieves a subgraph (prize-collecting Steiner tree) for graph QA.'
origin: external
kind: article
access: https://arxiv.org/abs/2402.07630 (NeurIPS 2024)
consulted_on: 2026-12-04
entities:
- brick-graph-channel
---

Read on 2026-12-04 (abstract and HTML full text; later sections through a model summary, numbers to check in the PDF). Embedding top-k then prize-collecting Steiner tree subgraph, GNN plus soft prompt (trained); WebQSP Hit@1 70.5 vs 60.8 for top-k triples. For us: return connected evidence bundles with bridge terms.
