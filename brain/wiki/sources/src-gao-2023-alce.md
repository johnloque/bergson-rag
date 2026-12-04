---
id: src-gao-2023-alce
type: source
title: 'Gao et al. 2023: ALCE'
summary: Benchmark for generating text with citations; citation recall and precision via NLI.
origin: external
kind: article
access: https://arxiv.org/abs/2305.14627 (EMNLP 2023)
consulted_on: 2026-12-04
entities:
- brick-faithfulness-judge
- brick-citation-verification
---

Read on 2026-12-04 (abstract and HTML full text; later sections through a model summary, numbers to check in the PDF). Citation recall and precision checked by an NLI model (TRUE, T5-11B, English); about 50% of ChatGPT/GPT-4 ELI5 answers not fully supported; human-metric kappa 0.70 (recall), 0.53 (precision). For us: both metrics, at most 3 citations per statement, a partial label, multilingual NLI or LLM checker for French.
