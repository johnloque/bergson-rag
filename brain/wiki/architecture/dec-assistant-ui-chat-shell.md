---
id: dec-assistant-ui-chat-shell
type: decision
title: Chat shell built on assistant-ui
summary: assistant-ui replaces the hand-built chat shell; the rest of the React SPA stays; FastAPI streams
  to it.
status: proposed
created: &id001 2026-12-08
updated: 2026-12-24
verified: unchecked
entities:
- brick-frontend
- brick-http-api
- brick-generation-harness
- brick-mcp-server
- stack-assistant-ui
- stack-assistant-stream
- stack-react
- stack-vite
- stack-tailwind
- stack-tanstack-query
- stack-fastapi
- stack-opencode
- stack-claude-code
sources:
- src-user-direction-on-the-frontend
rejected_options:
- keep the hand-built chat shell
justified_by:
- src-user-direction-on-the-frontend
---

## Choice

- Chat UI: assistant-ui primitives styled with Tailwind, no component library added. React, TypeScript, Vite, React Router, TanStack Query, Tailwind and the in-house components stay.
- Runtime: Data Stream (`@assistant-ui/react-data-stream`), layered on LocalRuntime. AssistantTransport if the agent state must be streamed; ExternalStoreRuntime if the chat state must live in TanStack Query.
- Backend: a FastAPI endpoint emits the data stream protocol with assistant-stream (`DataStreamResponse`). The agent loop and the MCP client stay in the harness (OpenCode or Claude Code) that FastAPI drives; FastAPI translates its events (q-agent-loop-location).
- Each retrieval tool (search, neighbors, ...) is bound to a React component that renders its result in the chat.
- Only the chat uses assistant-ui. Graph view, review queue and administration are ordinary React Router routes reusing the same components.
- Optional second route: MCP Apps (q-mcp-apps-python-host).
- assistant-ui stores nothing by itself: threads go to our database through its adapters, or to its hosted service (not chosen).

## Why

No streaming, history, accessibility or tool-call rendering to maintain by hand. Any model or client fits behind the backend: Claude now, a local model via OpenCode later (an experimental `@assistant-ui/react-opencode` exists).

## To check at implementation

Compatibility with React 19.2, TypeScript 6, Vite 8 and Tailwind 4 (the documentation examples target Next.js): checked for a static thread on 2026-12-24, streaming not (task-check-assistant-ui-with-the-current-frontend-stack). The library moves fast: pin versions, no automatic upgrades.

Extends dec-keep-frontend-low-priority; the priority does not change.

Taken up on 2026-12-24 from the branch docs/frontend-assistant-ui, which is not merged.
