---
id: src-trivedi-2023-ircot
type: source
title: 'Trivedi et al. 2023: IRCoT'
summary: Interleaves chain-of-thought steps with retrieval for multi-step questions.
origin: external
kind: article
access: https://arxiv.org/abs/2212.10509 (ACL 2023)
consulted_on: 2026-12-04
entities:
- brick-generation-harness
---

Read on 2026-12-04 (abstract and HTML full text; later sections through a model summary, numbers to check in the PDF). Retrieval query = last reasoning sentence, up to 8 steps and 15 paragraphs; retrieval up to +21 points, QA up to +15; no gain when the model already knows the answer. For us: interleaved search, bounded total, dedupe across calls, no-retrieval baseline.
