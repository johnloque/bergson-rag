---
id: src-opencode-docs-skills-agents
type: source
title: 'OpenCode docs: skills, MCP, commands, agents'
summary: OpenCode reads SKILL.md from .opencode/.claude/.agents skills, exposes MCP prompts as /server:prompt,
  agents restricted by permission rules.
origin: external
kind: tool_doc
access: https://opencode.ai/docs/skills ; https://opencode.ai/docs/mcp-servers ; https://opencode.ai/docs/commands
  ; https://opencode.ai/docs/agents
consulted_on: 2026-12-04
entities:
- stack-opencode
- brick-generation-harness
---

Read on 2026-12-04 (V2 pages). Skills are loaded by the model through a `skill` tool or by the user with `@id`; no slash command for skills. Server/SDK triggering not covered by these pages.
