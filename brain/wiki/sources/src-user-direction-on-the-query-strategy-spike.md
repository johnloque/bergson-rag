---
id: src-user-direction-on-the-query-strategy-spike
type: source
title: User direction on the query strategy spike
summary: 'Conversation of 2026-12-09: the user asked for a spike on how the agent decomposes and restates
  questions.'
origin: user
kind: conversation
access: Claude Code session, 2026-12-09
consulted_on: 2026-12-09
entities:
- brick-generation-harness
---

- No experiment compared how the agent restates or decomposes questions, though the dissect skill was decided (dec-dissect-skill); the user asked for one (exp-s11-agent-query-strategy).
- The user asked whether the agent may iterate over several steps and whether only the final set counts; answered in the protocol: a free variant capped in search calls, measured on a final set of fixed size, with one-step variants to isolate each move.
