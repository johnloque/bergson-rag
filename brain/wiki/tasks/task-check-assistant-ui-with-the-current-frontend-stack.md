---
id: task-check-assistant-ui-with-the-current-frontend-stack
type: task
title: Check assistant-ui with the current frontend stack
summary: Peer dependencies and a minimal streamed chat with React 19.2, TypeScript 6, Vite 8, Tailwind
  4; then pin versions.
status: done
done_on: 2026-12-25
priority: p2
created: &id001 2026-12-08
updated: 2026-12-25
entities:
- brick-frontend
- stack-assistant-ui
- stack-assistant-stream
- stack-react
- stack-vite
- stack-tailwind
- ms-phase8-interface
milestone:
- ms-phase8-interface
---

First step of dec-assistant-ui-chat-shell: if it fails, the decision is reconsidered before any rewrite.

2026-12-24, throwaway trial outside the repo, no LLM: @assistant-ui/react 0.16.0 with React 19.2.8, Vite 8.2.1, TypeScript 6.0.3 and Tailwind 4.3.3 type-checks, builds and runs. In a static thread, the components of the inquiry render as tool results and as the final message, unchanged, and their clicks come out. The flow of a term needs some 1,190 px: in a narrow thread it scrolls sideways, so it should open in a panel.

Streamed answer tried on 2026-12-25, from FastAPI in the app itself, with the versions pinned exactly: see the results in task-replace-the-chat-shell-with-assistant-ui.
