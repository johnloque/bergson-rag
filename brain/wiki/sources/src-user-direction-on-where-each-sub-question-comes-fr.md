---
id: src-user-direction-on-where-each-sub-question-comes-fr
type: source
title: User direction on where each sub-question comes from
summary: 'Messages of 2026-12-26: sub-questions seem to know their answer in advance; each must say what
  it starts from, a passage, a tool result or a partial conclusion.'
origin: user
kind: conversation
access: Claude Code session, 2026-12-26
consulted_on: 2026-12-26
entities:
- brick-generation-harness
- brick-frontend
- ms-phase7-agent-harness
---

After the path of a term was rebuilt, in order:

1. The sub-questions give the impression that the agent knows in advance what it will find, instead of asking spontaneous questions. How to explain it?
2. On the proposal "less plan": the user believed that sub-questions were written only once the results for the parent question were in. If not, why?
3. Decision: a starting point in the texts, or in the results of the tools that return no passage, or in a partial conclusion produced by the agent; in every case each sub-question must clearly show this provenance.
