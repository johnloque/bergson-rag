---
id: src-sun2024tog
type: source
title: 'Sun et al. 2024: Think-on-Graph'
summary: LLM agent explores a KG by beam search over relations and entities.
origin: external
kind: article
access: https://arxiv.org/abs/2307.07697 (ICLR 2024)
consulted_on: 2026-12-04
entities:
- brick-graph-channel
- brick-mcp-server
---

Read on 2026-12-04 (abstract and HTML full text; later sections through a model summary, numbers to check in the PDF). LLM agent beam search over relations then entities, width and depth 3; naive top-1 far worse; 8-14 LLM calls per question. For us: bounds for agent traversal through MCP; typed relations make relation pruning cheap.
