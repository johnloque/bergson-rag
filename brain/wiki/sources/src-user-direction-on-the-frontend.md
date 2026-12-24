---
id: src-user-direction-on-the-frontend
type: source
title: User direction on the frontend
summary: 'Design note of 2026-12-08: chat shell on assistant-ui, boundaries of the graph component, visualisations
  computed by the backend.'
origin: user
kind: document
access: Pasted in a Claude Code session, 2026-12-08
consulted_on: 2026-12-08
entities:
- brick-frontend
- stack-assistant-ui
- stack-assistant-stream
---

Status given by the user: proposed, not implemented. Its technical claims about assistant-ui come from the note and were not checked here.

- Chat shell on assistant-ui, the rest of the frontend kept (dec-assistant-ui-chat-shell).
- Graph component isolated from the app (dec-standalone-graph-component).
- Visualisations: data from a backend tool, drawing by the frontend (dec-backend-computed-visualisations).
- Same session: the harness runs the agent loop (q-agent-loop-location); `concept_trend` is an MCP tool for every client. The limit of 6 tools set then is out of date: seven are served (dec-separate-harness-tools).
- MCP Apps as an optional second route (q-mcp-apps-python-host).
