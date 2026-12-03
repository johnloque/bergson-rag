---
id: exp-s5-mcp
type: experiment
title: 'Spike S5: MCP exposure'
summary: Does the MCP Python SDK work over stdio (and streamable HTTP) with Claude Code and a second client?
status: planned
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- stack-mcp-python-sdk
- stack-claude-code
- brick-mcp-server
sources:
- src-audit-03-refactoring-plan
tests:
- stack-mcp-python-sdk
- dec-mcp-exposure
---

Toy server with search and read_span; success when clients call both tools and cite a returned passage_id.
