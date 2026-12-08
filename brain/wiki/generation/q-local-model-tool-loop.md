---
id: q-local-model-tool-loop
type: question
title: Can a local model run the MCP tool loop?
summary: Which local model, on the available hardware, calls search/read_span correctly and cites returned passage
  ids?
status: open
created: 2026-12-03
updated: 2026-12-07
verified: unchecked
entities:
- stack-opencode
- brick-generation-harness
- brick-mcp-server
- ms-phase0-spikes
- ms-phase8-interface
sources:
- src-user-direction-2026-12-03
- src-user-direction-on-spike-s5-and-the-mcp-tools
about:
- stack-opencode
- brick-generation-harness
default_hypothesis: A 7B model is too weak (v0 lesson on Mistral 7B); a recent mid-size model with tool calling
  may suffice. To measure in spike S8 with the judge-free citation checks.
decider: measurement (spike S8)
blocks:
- ms-phase8-interface
---

Linked to q-hardware.

Waits for the planned Mac mini with 48 GB (q-hardware). The tools exist since exp-s5-mcp; compare whole passages with shorter results if the context is small (dec-whole-passages).
