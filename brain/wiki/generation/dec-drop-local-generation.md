---
id: dec-drop-local-generation
type: decision
title: Drop local LLM generation
summary: No local model generates answers or judges; the hosted Mistral fallback goes with it.
status: superseded
created: &id001 2026-12-02
updated: 2026-12-03
verified: partial
verified_on: *id001
entities:
- brick-local-generation
- brick-chunk-judge
- brick-faithfulness-judge
- stack-ollama
- stack-mistral-7b
- stack-mistral-nemo
- stack-mistral-api
sources:
- src-user-direction-2026-12-02
decided_on: *id001
rejects:
- stack-ollama
- stack-mistral-7b
- stack-mistral-nemo
- stack-mistral-api
rejected_options:
- keep local generation as an optional UI mode
supersedes:
- dec-local-llm-generation
---

Code removal is task-remove-local-generation. Whether a stronger, separate judge is still worth having is q-judge-value-with-agent.

Superseded on 2026-12-03 by dec-opencode-generation-harness: the in-repo pipeline stays dropped, but a local model may generate again through OpenCode at the user's explicit choice.
