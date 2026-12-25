---
id: dec-mcp-exposure
type: decision
title: Expose the corpus to the agent through MCP
summary: MCP tools search, read_span, neighbors, list_works; stdio first, bounded results with citation strings.
status: active
created: 2026-12-02
updated: 2026-12-18
verified: partial
verified_on: 2026-12-07
entities:
- brick-mcp-server
- stack-mcp-python-sdk
- stack-claude-code
sources:
- src-audit-03-refactoring-plan
- src-user-direction-on-spike-s5-and-the-mcp-tools
- src-spike-s5-measurements
supersedes:
- dec-mcp-lowest-priority
rejected_options:
- HTTP API only
decided_on: 2026-12-07
justified_by:
- exp-s5-mcp
---

Keep 3-4 tools and k <= 10; result size is set by dec-whole-passages. The trial server has `search` and `read_span`; `neighbors` and `list_works` come in phase 4. Claude Code works over stdio (exp-s5-mcp); the second client, OpenCode, is checked in spike S8.

2026-12-18: the tool list is now that of dec-separate-harness-tools; `neighbors` and `list_works` are dropped.
