---
id: dec-keep-frontend-low-priority
type: decision
title: Keep the frontend, generation through the agent, low priority
summary: The React UI stays and is enriched as phase 8 plans, generating through the agent if feasible; not a priority.
status: active
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-frontend
- stack-claude-code
- stack-cytoscape
sources:
- src-user-direction-2026-12-02
- src-audit-05-open-questions
decided_on: *id001
rejected_options:
- freeze the frontend
- search-and-read-only UI without generation
---

Resolves q-ui-generation. Graph view candidate: Cytoscape.js. Feasibility of driving the agent from the UI is q-ui-drives-agent.
