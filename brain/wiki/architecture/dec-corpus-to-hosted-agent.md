---
id: dec-corpus-to-hosted-agent
type: decision
title: Corpus excerpts may reach the hosted agent
summary: The service stays local, but excerpts go to the connected agent, including for relation extraction.
status: active
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- stack-claude-code
- brick-ontology-graph
- brick-mcp-server
sources:
- src-user-direction-2026-12-02
- src-audit-05-open-questions
decided_on: *id001
rejected_options:
- local-only extraction
- excerpts for reading only
---

Resolves q-external-model-data. Extraction by the agent goes through a propose_relations tool into the review queue under the same automatic rules (dec-graduated-validation).
