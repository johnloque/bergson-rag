---
id: task-record-the-whole-inquiry-in-the-trace
type: task
title: Record the whole inquiry in the trace
summary: 'Words returned by the lexical tools, the word that led to a query, the verdict on each hypothesis
  and the final answer: what the displays need.'
status: todo
priority: p1
created: &id001 2026-12-24
updated: *id001
entities:
- brick-mcp-server
- brick-call-tracing
- brick-generation-harness
- ms-phase7-agent-harness
milestone:
- ms-phase7-agent-harness
---

Asked by the user on 2026-12-24: the record of the inquiry must be complete before it can be displayed. Missing today:

- The words and groups a lexical tool returned: only the call, its arguments and its leads are stored. On C09 two calls of lexical_field were made without a trace_id and are not in the trace at all.
- The word that led to a query. On C09 it can only be guessed by comparing words (through_fields in run_harness.py), with false links: "converti" is taken for "convergence".
- The verdict on each hypothesis (confirmed, refuted, open), found only in the text of the reports.
- The final answer and the passages it cites: written after the trace is closed.

Agreed with the user on 2026-12-24: a query names the words it takes from a lexical call (word and call id), and the server checks that this call returned them. Order agreed too: the mock-up of task-display-the-inquiry first, since it shows what must be recorded.

Proposed, not agreed in detail: a verdict field on the `astonishment` move; the answer added once after the stop. A word already in the agent's mind stays possible: the link says that the word was returned and used, not that it was the cause. No field may ask the agent for its own thinking (dec-reports-on-the-texts-not-on-the-agent); probe the skill after the change.

Found by the mock-up on C09 (2026-12-24):

- "conventionnel" is a weak link: lexical_field gave it without counts, in the group of "système", and it already stood in a passage of the first search.
- Comparing words by their root gave three false links, removed by hand: "conventionnel" and "convergence" for "converti", "convergence" for "convention".
- Five lexical calls had no trace_id, not two: lexical_field on "fictif" (term) and "simultanéité", uses_by_work on "temps réel", "temps spatialisé" and "Einstein".
- The answer cites 14 passages, the agent declares the origin of 10.
- The answer uses q11 and the tension with 1896 (m27), but the move that answers q0 (m33) rests on neither.

Agreed with the user on 2026-12-24, after the mock-up:

- The server refuses a call to a lexical tool that has no trace_id or no question_id.
- A lexical call may say, in a short optional field, what is looked for in the texts with this word. It speaks of the texts, not of the agent (dec-reports-on-the-texts-not-on-the-agent).
- A question may name the lead it starts from (passage and call id), and the server checks that this call returned it. On C09 two extracts of uses_by_work are close to the wording of q1, and nothing records it.
