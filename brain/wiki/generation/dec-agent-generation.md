---
id: dec-agent-generation
type: decision
title: Generation and interpretation by an agent with its own harness
summary: Answers, chunk explanations and syntheses come from an agent such as Claude Code using the MCP tools.
status: active
created: &id001 2026-12-02
updated: 2026-12-03
verified: partial
verified_on: *id001
entities:
- stack-claude-code
- brick-mcp-server
- brick-chunk-judge
sources:
- src-user-direction-2026-12-02
- src-audit-01-codebase-audit
decided_on: *id001
rejected_options:
- a local model without harness driven by the API
supersedes:
- dec-local-chunk-judge
---

The service stays retrieval-only (dec-llm-free-retrieval-service, proposed). The agent's tool loop replaces the fixed prompt pipeline calibrated for a 7B model.

For users of the app, the harness is OpenCode (dec-opencode-generation-harness); Claude Code connects directly through MCP.
