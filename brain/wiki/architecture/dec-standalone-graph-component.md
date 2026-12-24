---
id: dec-standalone-graph-component
type: decision
title: Inquiry and graph views as standalone components
summary: The views of an inquiry take its data as props and emit clicks; no router, request or state shared
  with the app.
status: active
decided_on: 2026-12-24
created: &id001 2026-12-08
updated: 2026-12-24
verified: unchecked
entities:
- brick-frontend
- brick-graph-channel
sources:
- src-user-direction-on-the-frontend
rejected_options:
- Cytoscape.js for the flow of a term (draws on a canvas, few nodes, long texts)
justified_by:
- src-user-direction-on-the-frontend
---

- Input: the trace (dec-trace-format) and, apart, what the API computes for its display (src/trace/view.py).
- Output: one event per click (a passage, a term, questions); the host fetches, navigates and decides where to show.
- No dependency on the rest of the app: the same components stand on a page or in an assistant-ui thread (dec-assistant-ui-chat-shell).

Agreed with the user on 2026-12-24 and applied in frontend/src/inquiry/ (task-display-the-inquiry). The flow of a term is HTML and SVG, not Cytoscape.js: fixed columns, long texts, few nodes, usable from the keyboard. Cytoscape.js stays the candidate for a real graph (dec-keep-frontend-low-priority).

First written on 2026-12-08 for the graph component alone, on the branch docs/frontend-assistant-ui, which is not merged.
