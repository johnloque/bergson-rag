---
id: q-mcp-apps-python-host
type: question
title: Can MCP Apps widgets run with a Python host?
summary: Do ui:// widgets render in the app with a Python backend, and can they call server tools? No
  reference example.
status: open
created: &id001 2026-12-08
updated: *id001
verified: unchecked
entities:
- brick-frontend
- brick-mcp-server
- stack-assistant-ui
sources:
- src-user-direction-on-the-frontend
about:
- brick-frontend
- brick-mcp-server
default_hypothesis: Not needed at first; widgets are React components bound to the tools.
decider: user
---

MCP Apps (`ui://` resources) would render the same widgets in Claude Desktop and in the app. The app then needs a host route, written in Python, that accepts only read-resource, tools/call, resources/read and resources/list, with authentication, rate limiting and a per-tool allowlist.

Unverified: rendering with a Python backend, and tool calls from a widget to the server. Optional, so it does not block phase 8.

Taken up on 2026-12-24 from the branch docs/frontend-assistant-ui, which is not merged.
