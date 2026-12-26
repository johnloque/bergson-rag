---
id: dec-interface-around-the-chat
type: decision
title: The interface is built around the chat
summary: The search without an agent goes, screens and routes; a guide and the sources stay beside the
  chat; an inquiry opens from its conversation or by its address.
status: active
created: &id001 2026-12-26
updated: *id001
decided_on: *id001
verified: partial
verified_on: *id001
entities:
- brick-frontend
- brick-http-api
- brick-conversation-persistence
sources:
- src-user-direction-after-trying-the-chat
rejected_options:
- keep the search without an agent as a secondary tool
- keep a list of the inquiries in the sidebar
- keep GET /traces, /retrieve and the turns without a screen that uses them
---

## Context

Once the chat was accepted, the user asked that every other screen be removed or rethought, then approved the plan, the texts and the mock-up on 2026-12-26 (data/harness/guide-maquette.html, out of git).

## Choice

- Sidebar: new conversation, Guide, Sources, conversations. Gone: "Chercher des passages", "Recherches", "Enquêtes", "Réglages", "Présentation", "Guide d'utilisation", and the routes `/retrieve`, `/confidence-preview`, `/turns/*`, `/chunks/*/neighbors`, `GET /conversations/{id}`, `GET /traces`.
- `/enquetes/:id` stays, and no page links to it. C09 is in no conversation: `/enquetes/t-20261224-e67b047b`.
- What the interface says of a tool is written once, in frontend/src/inquiry/tools.ts. The trace tool is named "Trace".
- No text of the guide supposes that a conversation of the database is known (user, 2026-12-26): an example says where it comes from.
- Tables of the former search stay on disk, unread; a conversation without a message is not listed.

## Consequences

- The HTTP API no longer searches (lim-retrieve-coupled-persistence); `make smoke-test` searches through the MCP server.
- src/retrieval/confidence.py stays: the replay of the evaluation reads it.
- The examples of the tools were computed on the index on 2026-12-26: check them again if the corpus or a tool changes.
- The user finds the guide fit for a first version, and is not sure it is friendly enough.
