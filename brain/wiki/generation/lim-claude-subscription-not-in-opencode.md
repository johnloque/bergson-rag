---
id: lim-claude-subscription-not-in-opencode
type: limitation
title: Claude subscriptions cannot be used through OpenCode
summary: Pro/Max login works only in Claude Code and Claude.ai; Claude subscribers use Claude Code with the MCP server, or an API key.
status: accepted
created: &id001 2026-12-03
updated: *id001
verified: partial
verified_on: *id001
entities:
- stack-opencode
- stack-claude-code
- brick-generation-harness
sources:
- src-anthropic-third-party-harness-ban
- src-anthropic-agent-sdk-plan
affects:
- stack-opencode
severity: medium
origin: inherited
revealed_by:
- src-anthropic-third-party-harness-ban
---

A Pro subscriber can use Claude Code with the Bergson MCP server: Claude Code is part of the plan, and `claude -p` and the Agent SDK signed in with the plan draw from its limits. The app may call Claude Code (`claude -p` or the Agent SDK) with the owner's own plan login for personal use. Distributed to other users, it may not offer claude.ai login unless Anthropic approves (src-anthropic-agent-sdk-plan): they need an API key, or use Claude Code directly. An app that only invokes each user's own Claude Code install is not addressed by the text (unchecked).

Other providers: dec-opencode-providers.
