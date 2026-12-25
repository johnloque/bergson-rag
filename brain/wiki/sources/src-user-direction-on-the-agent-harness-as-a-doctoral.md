---
id: src-user-direction-on-the-agent-harness-as-a-doctoral
type: source
title: User direction on the agent harness as a doctoral student's preliminary work
summary: 'Conversation of 2026-12-17: graph built at query time as the trace of the agent''s reasoning,
  question tree tied to the user''s question, PPR dropped.'
origin: user
kind: conversation
access: Claude Code session, 2026-12-17
consulted_on: 2026-12-17
entities:
- brick-generation-harness
- brick-ontology-graph
- brick-mcp-server
---


- Proposed a new harness for the agent (dissect skill, MCP retrieval, reasoning steps): a typology of queries, from factual to reflective, to choose tools downstream; to be drawn up with Claude.
- The graph is not built in advance over the corpus but at query time: links extracted for a question approach the corpus with a given intent, not in the absolute.
- The agent starts a question tree (restatement, presuppositions, tensions) from a first reading, then loops: new entry points from the retrieval tools (dense search, fastText kinship, co-occurrence with specificity, BGE-M3 token vectors, lookup_terms), relations added to the graph, questions redirected, merged or split.
- The tree must always stay tied to the user's initial question.
- The graph lets the agent trace the path of its reasoning, even when classic search already finds every passage.
- Agreed to drop PPR, after Claude argued that on a small graph built by the agent it mostly returns the seeds and confirms the agent's own links.
- Pointed out that the tools to use must include the two approaches to lexical fields of S10, from an image and from a concept.
- Goal stated: mimic the preliminary work of a doctoral student in philosophy.
- Did not answer whether to record the S9 decision and commit the S9 work.
