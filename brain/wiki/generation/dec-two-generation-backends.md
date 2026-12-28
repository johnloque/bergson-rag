---
id: dec-two-generation-backends
type: decision
title: Two generation backends, OpenCode and Claude Code, side by side
summary: The app drives either OpenCode or the user's own Claude Code through one backend interface; Claude Code is never routed through OpenCode.
status: active
created: &id001 2026-12-03
updated: *id001
verified: partial
verified_on: *id001
entities:
- stack-opencode
- stack-claude-code
- brick-generation-harness
- brick-mcp-server
- brick-frontend
sources:
- src-user-direction-2026-12-03
- src-anthropic-agent-sdk-plan
- src-anthropic-third-party-harness-ban
decided_on: *id001
rejected_options:
- OpenCode only (Claude Pro/Max subscribers left out)
- Claude Code as a provider inside OpenCode (two stacked tool loops, same terms question)
- the app handling claude.ai login itself (not allowed without approval)
justified_by:
- lim-claude-subscription-not-in-opencode
- src-anthropic-agent-sdk-plan
---

Claude Code backend: the app runs the user's installed, self-logged-in Claude Code (`claude -p`, streamed JSON output), with tools limited to the Bergson MCP server, and never handles credentials. Usable now for the owner's personal use; the condition of approval by Anthropic before a distributed release was lifted for v1 on 2026-12-27 (dec-v1-calls-each-reader-s-own-claude-code).

OpenCode backend: every other provider (dec-opencode-providers). Both backends share the conditions of dec-opencode-generation-harness: explicit provider choice shown in the UI, no silent fallback, judge-free citation checks.
