---
id: dec-opencode-generation-harness
type: decision
title: OpenCode as generation harness and router for app users
summary: The app generates through OpenCode, which routes to a local model or a cloud subscription the user picks; the repo holds no LLM code.
status: active
created: &id001 2026-12-03
updated: *id001
verified: partial
verified_on: *id001
entities:
- stack-opencode
- brick-generation-harness
- brick-mcp-server
- brick-frontend
- brick-local-generation
- stack-claude-code
sources:
- src-user-direction-2026-12-03
- src-opencode-server-docs
- src-anthropic-third-party-harness-ban
decided_on: *id001
rejected_options:
- Claude Agent SDK behind the API (one provider only)
- direct LiteLLM calls without a harness (no tool loop, the v0 pattern)
- keep the in-repo Ollama pipeline
supersedes:
- dec-drop-local-generation
justified_by:
- src-opencode-server-docs
---

Still dropped from dec-drop-local-generation: the in-repo pipeline (Ollama via LiteLLM, fixed prompts, local judges) and any silent fallback to a hosted API. A local model is back only as the user's explicit choice inside OpenCode.

Conditions: the provider is chosen explicitly and shown in the UI, never switched silently; the headless server allows only the Bergson MCP tools (no shell, no file edits); the retrieval service stays LLM-free (dec-llm-free-retrieval-service). Claude Code keeps connecting directly through MCP. Claude subscriptions are not usable through OpenCode (lim-claude-subscription-not-in-opencode). Whether a local model can run the tool loop is q-local-model-tool-loop.
