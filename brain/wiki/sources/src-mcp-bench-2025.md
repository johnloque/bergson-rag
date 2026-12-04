---
id: src-mcp-bench-2025
type: source
title: 'MCP-Bench: tool-using agents via MCP servers'
summary: Judge scores task completion, tool selection rationale and planning; permutes rubric axes to
  curb order bias.
origin: external
kind: article
access: https://arxiv.org/abs/2508.20453
consulted_on: 2026-12-04
entities:
- brick-mcp-server
- brick-judge-calibration
---

Read on 2026-12-04 (abstract and HTML full text; later sections through a model summary, numbers to check in the PDF). Wang et al.: 28 MCP servers, 104 tasks; rule-based trace checks (tool name, schema, success) plus LLM judge averaged over 5 shuffled rubric orders. For us: trace metrics (calls, rounds, repeats) and share of citations traced to a returned chunk.
