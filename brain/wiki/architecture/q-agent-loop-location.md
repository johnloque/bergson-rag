---
id: q-agent-loop-location
type: question
title: Who runs the agent loop behind the chat?
summary: The frontend note keeps the agent loop and MCP client in Python; active decisions leave them
  to OpenCode or Claude Code.
status: resolved
created: &id001 2026-12-08
updated: *id001
verified: unchecked
entities:
- brick-generation-harness
- brick-http-api
- stack-opencode
- stack-claude-code
- ms-phase8-interface
sources:
- src-user-direction-on-the-frontend
about:
- brick-generation-harness
- brick-http-api
default_hypothesis: The harness runs the loop; FastAPI only drives it and translates its events.
decider: user
blocks:
- dec-assistant-ui-chat-shell
resolved_by:
- dec-two-generation-backends
---

The frontend note says "the agent loop and the MCP client stay on the Python side". In dec-opencode-generation-harness and dec-two-generation-backends (active), OpenCode or Claude Code runs the loop and calls the MCP server, and the repo holds no LLM code.

Default hypothesis: both hold if "Python side" means "not in the browser". FastAPI starts the chosen harness and translates its event stream into the data stream protocol. A loop written in Python would reverse the two decisions.

Confirmed by the user on 2026-12-08: the harness runs the loop, FastAPI drives it and translates its events. The two decisions stand.

Spike S8 already looks for a streaming format common to both harnesses; the data stream protocol is the target to test.

Taken up on 2026-12-24 from the branch docs/frontend-assistant-ui, which is not merged.
