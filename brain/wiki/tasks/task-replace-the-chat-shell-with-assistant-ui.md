---
id: task-replace-the-chat-shell-with-assistant-ui
type: task
title: Replace the chat shell with assistant-ui
summary: Threads, composer and streaming on assistant-ui, fed by a FastAPI data stream endpoint; one component
  per retrieval tool.
status: todo
priority: p2
created: &id001 2026-12-08
updated: 2026-12-24
entities:
- brick-frontend
- brick-http-api
- stack-assistant-ui
- stack-assistant-stream
- ms-phase8-interface
milestone:
- ms-phase8-interface
depends_on:
- task-check-assistant-ui-with-the-current-frontend-stack
---

See dec-assistant-ui-chat-shell; FastAPI drives the harness and translates its events (q-agent-loop-location).
