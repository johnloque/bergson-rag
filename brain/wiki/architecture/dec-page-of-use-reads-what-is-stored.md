---
id: dec-page-of-use-reads-what-is-stored
type: decision
title: The page of use reads what is already stored
summary: 'Page /suivi: one read-only route counts conversations and traces; what was not recorded is said
  so; shares only from 50 passages.'
status: proposed
created: &id001 2026-12-28
updated: *id001
verified: unchecked
entities:
- brick-frontend
- brick-http-api
- brick-call-tracing
- brick-conversation-persistence
sources: []
---

## Context

The user asked on 2026-12-28 for a local page showing how the tool is used (task-monitoring-page, written on the branch of PR #115): own data only, read only, no new table, no library of charts.

## Choice

- `GET /monitoring` counts data/app.db and the JSON traces at each request (src/api/monitoring.py); 0.1 s for 300 inquiries and 420 conversations. The page `/suivi` is linked at the foot of the sidebar.
- Tools, works and trees come from the traces, so from the inquiries alone. Cost and time come from the messages.
- A passage counts once per inquiry and per stage (found by `search`, read by `read_span`, cited in the final answer). The part of a work in the corpus is its share of the passages, not of the words.
- Books drawn as a pile: thickness is the part of the corpus, length is how many times that part, so the area is the share of the passages. Under 50 passages: one square per passage, no share.
- Time of a tool: median, and P95 (nearest rank) from 20 timed calls, asked by the user on 2026-12-28; under 20 it would only be the slowest call.
- What was not recorded (citations and verdicts of the first traces, cost of a stopped agent) is counted apart, never as zero. Replays are left out of cost and endings.
- A message keeps the id of the last inquiry of its thread: it tells an inquiry only while that one has no answer.

## Consequences

- First reading, on the 27 traces of 2026-12-28: Le rire has 1 cited passage of 147 and 2 % of those found, for 10 % of the corpus. Most of these are trials that repeat a few questions, several on Durée et simultanéité: it proves no bias.
- A message written again now keeps its first date (src/api/persistence.py): a thread found interrupted used to be dated anew.
- The archive of the texts holds the built page: readers get this one only from a new archive.
