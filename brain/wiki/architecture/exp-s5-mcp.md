---
id: exp-s5-mcp
type: experiment
title: 'Spike S5: MCP exposure'
summary: 'Passed with Claude Code: it calls search and read_span and cites returned ids; OpenCode not tested, moved
  to S8.'
status: done
created: 2026-12-02
updated: 2026-12-07
verified: checked
verified_on: 2026-12-07
entities:
- stack-mcp-python-sdk
- stack-claude-code
- brick-mcp-server
sources:
- src-audit-03-refactoring-plan
- src-user-direction-on-spike-s5-and-the-mcp-tools
- src-spike-s5-measurements
tests:
- stack-mcp-python-sdk
- dec-mcp-exposure
verdict: Adopt the MCP Python SDK and the two tools for phase 4; check OpenCode in S8.
decides:
- dec-mcp-exposure
- dec-whole-passages
- lim-mcp-first-search-slow
---

Success criterion: clients call both tools and cite a returned passage_id. Met with Claude Code; the second client (OpenCode with a local model) moves to spike S8 and waits for hardware (q-hardware).

- Server: `src/mcp_server/`, a read-only layer over the engine, no LLM, nothing stored. SDK in the `mcp` dependency group.
- Rankings identical to the engine on 8 questions, over stdio and streamable HTTP (`eval/scripts/check_mcp.py`).
- Claude Code: cited ids all returned by the tools, Bergson quotes verbatim, on two questions and one reading request. This shows that the connection works, not the quality of answers in general.
- Models load in the background so that the client handshake does not wait for them (lim-mcp-first-search-slow).
