---
id: src-asai-2024-self-rag
type: source
title: 'Asai et al. 2024: Self-RAG'
summary: The model decides when to retrieve and critiques relevance and support of passages with reflection
  tokens.
origin: external
kind: article
access: https://arxiv.org/abs/2310.11511 (ICLR 2024)
consulted_on: 2026-12-04
entities:
- brick-generation-harness
---

Read on 2026-12-04 (abstract and HTML full text; later sections through a model summary, numbers to check in the PDF). Fine-tuned Llama2 emits retrieve/relevance/support/utility tokens; ASQA citation precision 66.9-70.3. Not reusable as is (training). For us: relevance gate and per-claim support check against read_span.
