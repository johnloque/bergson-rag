---
id: dec-mcp-exposure
type: decision
title: Expose the corpus to the agent through MCP
summary: 'Proposed: MCP tools search, read_span, neighbors, list_works; stdio first, bounded results with citation
  strings.'
status: proposed
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-mcp-server
- stack-mcp-python-sdk
- stack-claude-code
sources:
- src-audit-03-refactoring-plan
supersedes:
- dec-mcp-lowest-priority
rejected_options:
- HTTP API only
---

Keep 3-4 tools, k <= 10, spans <= 80 words. Client support is spike exp-s5-mcp.
