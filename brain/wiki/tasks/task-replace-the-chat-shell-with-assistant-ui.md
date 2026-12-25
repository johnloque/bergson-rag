---
id: task-replace-the-chat-shell-with-assistant-ui
type: task
title: Replace the chat shell with assistant-ui
summary: Threads, composer and streaming on assistant-ui, fed by a FastAPI data stream endpoint; one component
  per retrieval tool.
status: todo
priority: p2
created: &id001 2026-12-08
updated: 2026-12-25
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

Behaviour of the thread: dec-one-thread-where-the-agent-sorts-each-message. The present search screen without an agent stays, as "Chercher des passages".

## Plan of the branch feat/assistant-ui-chat (2026-12-24, nothing coded)

1. Streaming trial without a paid session: FastAPI replays a recorded or fictitious run with assistant-stream, and assistant-ui shows it. The calls of C09 (t-20261224-e67b047b) came in bursts at about 2, 4, 21, 36 to 41 and 100 s, the whole session at 184 s: a base for a replay. Try here too: stopping, leaving the page and coming back, a remark sent during the inquiry.
2. Pin the versions, show the result to the user, then make dec-assistant-ui-chat-shell active or drop it.
3. The thread: first message, inquiry in progress, finished inquiry with the components of frontend/src/inquiry/ (tree and passage in the side panel; the flow of a term is about 1,190 px wide and opens over the page, not in the thread).
4. The harness behind it (dec-two-generation-backends). A real session costs (1.36 $ for C09): only with the user's agreement.
5. Follow-ups on an inquiry (task-discuss-an-answer-with-the-agent): show the text of the skill and the field of the trace to the user before changing them.

Material, untracked, never to be committed (real passages): data/harness/chat-mockup (`python3 -m http.server 8766 --bind 127.0.0.1` in its dist folder, screens ?ecran=1 to 4; main.tsx and mock.css are its source) and data/harness/assistant-ui-trial (static thread, assistant-ui 0.16.0, useExternalStoreRuntime).

Seen on the mock-up:
- it predates the versions of a trace (decided on 2026-12-25): it shows a correction under the first answer, no longer wanted;
- the question tree is crushed in the narrow side panel: let the status go under the title (rules `.panel.is-beside .inq-*` in mock.css); not in the app yet;
- an inquiry in progress must list each child under its parent, not in the order of ids;
- narrow screens were never checked, neither here nor on /enquetes.

The assistant-ui and frontend-design skills installed by the user in .claude/skills, with .agents/ and skills-lock.json, are left untracked on purpose.
