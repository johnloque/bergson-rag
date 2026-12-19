---
id: src-user-direction-on-the-trace-format
type: source
title: User direction on the trace format
summary: 'Conversation of 2026-12-17: trace format shown on C01 and validated; calls logged by the server;
  JSON files in beta, SQLite later.'
origin: user
kind: conversation
access: Claude Code session, 2026-12-17
consulted_on: 2026-12-17
entities:
- brick-mcp-server
- brick-generation-harness
---


- Shown the trace format on S9 question C01 (eval/harness/typology_trees.md): relations of the text with passage id, quote and cue, apart from the agent's moves signed as interpretation; question nodes tied to q0.
- Validated naming the first layer `text` rather than `attested`: one agent run with a verified quote and cue is not the ontology's attestation (cue and two agreeing runs).
- Asked for the pros and cons of calls declared by the agent or logged by the server, and of JSON files or the API's SQLite.
- Chose calls logged by the server (trace_id passed to search and read_span), and JSON files in beta, SQLite later.
