---
id: src-zheng-2024-step-back
type: source
title: 'Zheng et al. 2024: Step-back prompting'
summary: Abstracting a question to its general concept before reasoning improves knowledge-intensive answers.
origin: external
kind: article
access: https://arxiv.org/abs/2310.06117 (ICLR 2024)
consulted_on: 2026-12-04
entities:
- brick-generation-harness
---

Read on 2026-12-04 (abstract and HTML full text; later sections through a model summary, numbers to check in the PDF). Abstraction question first, then reasoning: TimeQA RAG 57.4 to 68.7, MuSiQue 35.5 to 42.6 (PaLM-2L); fixes 20.5% of errors, adds 11.9%. For us: one step-back question in Bergson's vocabulary, retrieved alongside the original wording.
