---
id: src-user-direction-2026-12-02
type: source
title: User direction on the agent redesign
summary: 'Conversation of 2026-12-02: agent-based redesign, local generation dropped, document statuses, Q6/Q8 answers.'
origin: user
kind: conversation
access: Claude Code session, 2026-12-02 (memory initialisation)
consulted_on: 2026-12-02
entities: []
---

- Audit documents are all proposals.
- Redesign around an agent such as Claude Code (its own harness) instead of a local model without harness; local generation is definitively dropped.
- The user asked whether a judge and an evaluation framework still add value next to the agent (recorded as q-judge-value-with-agent).
- Frontend kept as phase 8 enriches it, generating through the agent if possible; not a priority.
- Corpus excerpts may go to the hosted agent, including for relation extraction.
- Later the same day: docs/components/ gets one status file per wiki theme; the user asked for a rule keeping
  them in sync, enforced by a hook if possible (rule-component-docs-in-sync).
