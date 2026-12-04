---
id: src-llm-judge-long-form-2026
type: source
title: Benchmarking LLM-as-a-judge for long-form output
summary: Reliability of LLM judges on long research reports against expert scores on four axes.
origin: external
kind: article
access: https://arxiv.org/abs/2606.01629
consulted_on: 2026-12-04
entities:
- brick-judge-calibration
---

Read on 2026-12-04 (abstract and HTML full text; later sections through a model summary, numbers to check in the PDF). Chen et al., EMNLP 2026: mean judge accuracy 0.56 (random 0.5), best 0.67; references help, rubric plus reference often worse than reference alone. For us: ablate judge settings on our gold set before trusting a judge.
