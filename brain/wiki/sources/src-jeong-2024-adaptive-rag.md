---
id: src-jeong-2024-adaptive-rag
type: source
title: 'Jeong et al. 2024: Adaptive-RAG'
summary: Picks no, single or multi-step retrieval from a classifier of question complexity.
origin: external
kind: article
access: https://arxiv.org/abs/2403.14403 (NAACL 2024)
consulted_on: 2026-12-04
entities:
- brick-generation-harness
---

Read on 2026-12-04 (abstract and HTML full text; later sections through a model summary, numbers to check in the PDF). A T5 classifier routes queries to no, single or multi-step retrieval: GPT-3.5 F1 50.91 at 1.46 s/query vs multi-step 50.87 at 3.33 s; classifier accuracy about 55%. For us: explicit triage in the skill, default to the richer path when unsure.
