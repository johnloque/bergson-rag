---
id: src-jiang2023structgpt
type: source
title: 'Jiang et al. 2023: StructGPT'
summary: Iterative reading-then-reasoning interfaces for LLMs over tables, KGs and databases.
origin: external
kind: article
access: https://arxiv.org/abs/2305.09645 (EMNLP 2023)
consulted_on: 2026-12-04
entities:
- brick-mcp-server
---

Read on 2026-12-04 (abstract and HTML full text; later sections through a model summary, numbers to check in the PDF). LLM calls KG interfaces: neighbour relations first, then triples for chosen relations; MetaQA-2hop 31.0 to 93.9; selection errors are 74% of failures. For us: split neighbors into a typed relation list, then quotes for chosen types.
