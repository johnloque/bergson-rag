---
id: task-retrieval-tool-docs-path-to-each-passage-and-seman
type: task
title: 'Retrieval tool docs: path to each passage and semantic affinity statistics'
summary: Tool docs must make the agent keep how it reached each passage and show, as text and chart, a
  term's semantic affinities across works.
status: todo
priority: p2
created: &id001 2026-12-09
updated: 2026-12-24
entities:
- brick-mcp-server
- brick-graph-channel
- brick-frontend
- stack-fasttext
- stack-bge-m3
- ms-phase7-agent-harness
milestone:
- ms-phase7-agent-harness
---


Decided by the user on 2026-12-09 (src-user-direction-on-the-dissect-skill-draft), for when the documentation of each retrieval tool is written:

- The agent keeps the path by which it reached each passage: the query, and for graph search the concept, thesis, notion or school it went through. The answer can then say why a passage is there.
- Tools that measure semantic affinity give their statistics as text and as a chart, so that the shift of a term's sense between works can be shown (diachronic reading in dec-dissect-skill; vectors in dec-vector-roles).
- The list is open ("etc."): other provenance or statistics may follow.

To settle: which tool returns what (MCP output, a trace, the interface), and the chart's form.

Already in the dissect draft (2026-12-09): the answer lists the path to each passage kept. The tool docs still have to give the agent what it needs to report it.

2026-12-24: `concept_trend`, a tool giving the occurrences of a concept over the works (proposed on 2026-12-08, src-user-direction-on-the-frontend), belongs here for the diachronic reading. What counts as an occurrence, word forms or ontology mentions, is not decided.
