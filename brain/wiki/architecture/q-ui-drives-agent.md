---
id: q-ui-drives-agent
type: question
title: Can the UI make the agent generate?
summary: Can the frontend trigger generation by the agent (e.g. Claude Agent SDK behind the API)?
status: resolved
created: &id001 2026-12-02
updated: 2026-12-03
verified: unchecked
entities:
- brick-frontend
- brick-http-api
- ms-phase8-interface
- stack-claude-code
- stack-opencode
sources:
- src-user-direction-2026-12-02
- src-user-direction-2026-12-03
about:
- brick-frontend
- stack-claude-code
- brick-http-api
default_hypothesis: Unknown; not a priority (dec-keep-frontend-low-priority).
decider: user
blocks:
- ms-phase8-interface
resolved_by:
- dec-opencode-generation-harness
---

Decider: the user. Default hypothesis: Unknown; not a priority (dec-keep-frontend-low-priority).

Resolved on 2026-12-03: the frontend drives an OpenCode headless server (dec-opencode-generation-harness).
