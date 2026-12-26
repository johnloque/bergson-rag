---
id: task-discuss-an-answer-with-the-agent
type: task
title: Discuss an answer with the agent
summary: Follow-ups on an inquiry already made, and complete new versions of its trace; method settled in
  dec-one-thread-where-the-agent-sorts-each-message.
status: todo
priority: p2
created: &id001 2026-12-24
updated: 2026-12-25
entities:
- brick-generation-harness
- brick-mcp-server
- ms-phase7-agent-harness
milestone:
- ms-phase7-agent-harness
---


Asked by the user on 2026-12-24, after reading the C09 answer: some points call for a discussion with the agent rather than a new question. Method open, nothing decided.

Today: dissect closes the trace before it writes the answer, and a closed trace accepts nothing more.

To settle:
- where an objection is recorded: a new trace linked to the first, a trace that can be reopened, or the conversation only;
- what the agent does with it: read the passage again, search anew, correct the answer, or hold its position with a quote; how to avoid giving way out of politeness;
- whether a corrected answer replaces the first or stands next to it;
- how to tell that the discussion helped, without long annotation by the user.

First test case, C09 (trace t-20261224-ac11aa02): is "la « fiction » était le temps homogène, « la même pour tout et pour tous »" a fair rendering of bergson_1896_MM_s5_p39? See the last note of task-make-the-reports-of-astonishment-change-the-tree.

2026-12-24, the user on a first mock-up with a switch between a short exchange and an inquiry: no switch. In a new conversation the agent sorts the question itself (dec-query-typology-graph: type 1 has no tree) and does not start a whole analysis by default. The matter is how to answer and discuss once an inquiry exists. Not settled: the points above.

2026-12-24, settled with the user: dec-one-thread-where-the-agent-sorts-each-message. Left: the text of the skill and the field of the trace (both to show first), the code, and how to tell that the discussion helped.

2026-12-25, settled with the user, replacing the small trace linked to the first: a trace once shown never changes, and a complete new version is made when the tree, a verdict or the answer changes. The trace needs the version and the one it revises, the message that caused it, the origin of each element (taken over, revised, new) and discussion notes. An ambiguous message calls for a request for clarification.
