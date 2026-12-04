---
id: src-zheng-2023-mt-bench
type: source
title: 'Zheng et al. 2023: Judging LLM-as-a-judge'
summary: MT-Bench and Chatbot Arena; documents position, verbosity and self-enhancement biases of LLM
  judges.
origin: external
kind: article
access: https://arxiv.org/abs/2306.05685 (NeurIPS 2023 Datasets and Benchmarks)
consulted_on: 2026-12-04
entities:
- brick-judge-calibration
---

Read on 2026-12-04 (abstract and HTML full text; later sections through a model summary, numbers to check in the PDF). GPT-4 judge agrees with experts 85% (humans 81%); position consistency 65%; self-preference about +10 points (GPT-4), +25 (Claude-v1); reference answers cut math failures 70% to 15%. For us: show cited passages to the judge, swap positions, avoid same-family judge without measuring it.
