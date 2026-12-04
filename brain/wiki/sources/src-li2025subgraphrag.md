---
id: src-li2025subgraphrag
type: source
title: 'Li, Miao and Li 2025: SubgraphRAG'
summary: 'Simple is effective: lightweight subgraph retrieval then LLM reasoning for KG-based RAG.'
origin: external
kind: article
access: https://arxiv.org/abs/2410.20724 (ICLR 2025)
consulted_on: 2026-12-04
entities:
- brick-graph-channel
---

Read on 2026-12-04 (abstract and HTML full text; later sections through a model summary, numbers to check in the PDF). LLM-free MLP triple scorer with directional distance encoding, top-K triples to one LLM call; WebQSP 90.1; summary reports PPR not reliably helping (to check). For us: a trained scorer on reviewed relations as a second channel; test PPR, do not assume it.
