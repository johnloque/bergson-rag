---
id: src-guo2024lightrag
type: source
title: 'Guo et al. 2024: LightRAG'
summary: Graph-indexed RAG with dual-level (local and global) retrieval and incremental updates.
origin: external
kind: article
access: https://arxiv.org/abs/2410.05779
consulted_on: 2026-12-04
entities:
- brick-graph-channel
---

Read on 2026-12-04 (abstract and HTML full text; later sections through a model summary, numbers to check in the PDF). Dual-level keyword retrieval over an LLM-profiled graph; near parity with GraphRAG on LLM-judged win rates; HippoRAG 2 reproduces it at F1 6.6. For us: keep verbatim spans as evidence, not LLM-written profiles.
