---
id: task-record-the-whole-inquiry-in-the-trace
type: task
title: Record the whole inquiry in the trace
summary: 'Words returned by the lexical tools, the word that led to a query, the verdict on each hypothesis
  and the final answer: what the displays need.'
status: done
priority: p1
created: &id001 2026-12-24
updated: *id001
done_on: 2026-12-24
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

Done on 2026-12-24 (branch feat/complete-trace): fields in dec-trace-format, dissect v7. On the C09 page, the rule for quotes finds the passage of all 22 and the 14 passages cited; `left_out` finds q11 under q0 and q9 under q3. Two short trials (t-20261224-a6ca7ead, t-20261224-22b8f549), no refusal. To watch: the agent declares some of the words it takes up, not all ("physicien" was not), and no question has declared a lead.

C09 in full with v7 (t-20261224-e67b047b, Opus 5.6): 184 s, 1.36 $, no refused call. 4 lexical calls, all traced; a verdict on each of the 11 questions, one report judging four; answer recorded, same text as the one given, 16 passages cited; `left_out` empty throughout. No `from_words`, no `from_leads`. Hence `repeated_words`, noted by the server: on this trace it finds the words of c2 in four queries (c6, c12, c18, c19).
