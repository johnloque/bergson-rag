---
id: task-trace-format-and-the-mcp-tool-that-writes-it
type: task
title: Trace format and the MCP tool that writes it
summary: Graph in two layers (text relations with quotes, agent's moves) and question tree; the server
  checks every quote before storing.
status: done
done_on: 2026-12-17
priority: p1
created: &id001 2026-12-17
updated: *id001
entities:
- brick-mcp-server
- brick-generation-harness
- ms-phase7-agent-harness
milestone:
- ms-phase7-agent-harness
---


From dec-query-time-reasoning-graph and dec-api-and-mcp-fronts: relations the text states, each with passage id and quote, apart from the agent's moves (which question led to which call, which passage raised which tension), signed as interpretation. Nodes of the question tree keep their link to the user's question. The only MCP tool that writes.

2026-12-17: done on feat/trace-tool, as dec-trace-format; checked on C01 against the live index.
