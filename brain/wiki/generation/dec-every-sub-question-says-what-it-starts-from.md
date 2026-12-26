---
id: dec-every-sub-question-says-what-it-starts-from
type: decision
title: Every sub-question says what it starts from
summary: 'Each sub-question names its source in the inquiry: a passage read, a tool result without passage,
  or a partial conclusion of the agent.'
status: active
created: &id001 2026-12-26
updated: 2026-12-27
decided_on: *id001
verified: checked
verified_on: *id001
rejected_options:
- fewer questions in the first plan (the order is mostly respected already, so it would not address the cause)
entities:
- brick-generation-harness
- brick-mcp-server
- brick-frontend
- ms-phase7-agent-harness
sources:
- src-user-direction-on-where-each-sub-question-comes-fr
---

## Context

Measured on the 20 traces of data/traces on 2026-12-26 (140 sub-questions):

- 119 have the origin `skeleton`, 21 `reading`. `skeleton` only says that no source is recorded, not that nothing had been read: every first-level question that has calls of its own comes after calls for q0.
- Below the first level, 33 of 60 had their first call before any call served their parent; 30 of them are the one-question-per-work children of a type 4 question, which the skill asks for. The two traces of 2026-12-26 do not do it.
- Order is not enough: t-20261225-4b8577b5 respects it, and its questions still seem to know the answer. Its query c5 says nearly word for word a sentence of bergson_1907_EC_s3_p58 that no earlier call had returned, though the skill forbids it.
- Last verdict on 59 hypotheses, given by the agent itself: 40 confirmed, 17 partly, 1 open, 1 refuted.

Likely causes, not tested: what the model already knows of Bergson, and a hypothesis asked before the searches.

## Choice

Decided by the user on 2026-12-26: every sub-question starts from one of three things found in the inquiry, and says which:

- a passage;
- a result of a tool that returns no passage (a word, a count, a group of uses);
- a partial conclusion produced by the agent.

The provenance must be clearly visible to the user, for first-level questions as for the others.

## Consequences

Amends dec-trace-format, where only questions of origin `reading` need a `raises` move. The form in the trace, the server checks and the display are to be settled in task-make-the-questions-of-the-tree-follow-from-one-ano. The server can check that the source exists and is older than the question, not that it truly gave rise to it: a source found afterwards remains possible.

2026-12-26, plan approved by the user and built (trace format 3, dissect v8, not yet run):

- One `raises` move per new question, in the same call, resting on one starting point. The kind is deduced by the server, not declared; `origin` and `from_leads` (never used in 20 traces) are dropped. A second mechanism beside `raises` was avoided.
- The interface says "Part de", never "causée par", under each title of the tree and in the thread; old traces say "Provenance non enregistrée".
- Limits on a source found afterwards: one starting point only, older than the question, a note on what in it calls for the question, questions sharing a starting point marked.
- A query that nearly repeats a passage not yet met is marked at display; the agent is not told, so that it does not learn to reword. On 157 recorded queries: 23 marked, about 2 wrongly (read one by one by the agent, not by the user).
- Lead only, not a planned step (user): replay an inquiry without the passage a question names, and see whether the question comes back. It would test causality, which reading a trace cannot.

2026-12-27, trial (exp-dissect-v8-against-v7): answers slightly preferred to v7 on both questions, nothing lost; but the questions are nearly the same. v8 is worth its clarity, it does not free the questions from what the model knows.
