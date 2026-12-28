---
id: lim-mcp-first-search-slow
type: limitation
title: Slow first MCP search
summary: The first search after the server starts waits 10 to 14 s for the models; later ones take about 3 s.
status: open
created: 2026-12-07
updated: 2026-12-28
verified: checked
entities:
- brick-mcp-server
- brick-ml-service
sources:
- src-spike-s5-measurements
affects:
- brick-mcp-server
severity: low
origin: observed
revealed_by:
- exp-s5-mcp
verified_on: 2026-12-07
---

Over stdio each client session starts its own server and loads the models again. Two ways out, not tested here: point the server at the native ML service (`ML_SERVICE_URL`, already supported by the engine), or keep one HTTP server running.

2026-12-28: the native ML service and `ML_SERVICE_URL` are removed; one HTTP server kept running (`make mcp`) is the way out in use.
