---
id: src-zaratiana2023gliner
type: source
title: 'Zaratiana et al. 2023: GLiNER'
summary: Compact bidirectional-encoder NER that scores spans (up to 12 tokens) against free-text entity
  types, zero-shot, no generation.
origin: external
kind: article
access: https://arxiv.org/abs/2311.08526
consulted_on: 2026-12-04
entities:
- brick-ontology-graph
---

Read on 2026-12-04 (abstract and HTML full text; later sections through a model summary, numbers to check in the PDF). DeBERTa-v3 span scorer; zero-shot OOD F1 60.9 (0.3B) vs ChatGPT 47.5; multilingual variant 32.9 on MultiCoNER; French not evaluated; checkpoint licences to check. For us: LLM-free local candidate term spotting, multi-word spans; not relation extraction.
