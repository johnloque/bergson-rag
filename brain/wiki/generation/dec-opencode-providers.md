---
id: dec-opencode-providers
type: decision
title: Providers offered through OpenCode
summary: Offer local models, API keys, OpenCode Go/Zen, ChatGPT Plus/Pro, Copilot, GLM and Kimi plans; exclude Claude and Google consumer plans.
status: proposed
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
- src-openai-sign-in-with-chatgpt
- src-github-copilot-opencode
- src-google-antigravity-third-party-bans
- src-zai-glm-coding-plan
- src-kimi-code-third-party
- src-opencode-go-zen
rejected_options:
- let the user connect any OpenCode login, whatever the provider's terms
justified_by:
- src-openai-sign-in-with-chatgpt
- src-github-copilot-opencode
- src-zai-glm-coding-plan
- src-kimi-code-third-party
- lim-claude-subscription-not-in-opencode
---

Allowed (terms checked, as of 2026-12-03): local models (Ollama, LM Studio); any provider through an API key; OpenCode Go and Zen; ChatGPT Plus/Pro through Sign in with ChatGPT; GitHub Copilot Pro, Pro+, Business, Enterprise; Z.ai GLM Coding Plan; Kimi Code.

Excluded: Claude Pro/Max (lim-claude-subscription-not-in-opencode) and Google AI Pro/Ultra through Antigravity or Gemini OAuth (accounts disabled; use an AI Studio key). Unchecked: MiniMax, Mistral Le Chat Pro (a Mistral API key works). Claude models remain reachable through OpenCode with an Anthropic API key, a Copilot plan or Zen credits; Claude Code invocation by the app is q-claude-code-local-invocation. Terms change often: recheck before each release of the interface.
