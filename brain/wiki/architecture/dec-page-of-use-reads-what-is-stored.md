---
id: dec-page-of-use-reads-what-is-stored
type: decision
title: The page of use reads what is already stored
summary: 'Page /suivi: one read-only route counts conversations and traces; what was not recorded is said
  so; conclusions on the books from 10 inquiries and 50 passages.'
status: active
decided_on: 2026-12-29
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
- Counted: every conversation of the sidebar, no more and no less (user, 2026-12-29), and the inquiries they tell, each once (user, 2026-12-28): 22 of the 27 traces were made outside the chat, mostly trials, and weighed on every figure. Replays were left out at first; it hid 25 of the 27 passages read of Durée et simultanéité, and the user did not believe the figure. Their cost and time are not recorded. Deleting a conversation takes its inquiries off the page.
- The word « enquête » stays (user, 2026-12-28), defined once in frontend/src/inquiry/model.ts (`INQUIRY`) and shown on the page and in the guide.
- Tools, works and trees come from the traces, so from the inquiries alone. Cost and time come from the messages.
- A passage counts once per inquiry, as read (its text was given to the agent, by `search` or `read_span`) and as cited. Cited passages are not a subset of those opened by `read_span` (23 of 147 on the 27 traces), but all are among those read in this sense. The part of a work in the corpus is its share of the passages, not of the words.
- Books, final form after three tries (user, 2026-12-29): the height of a book is its part of the corpus; on the left a bar, its share of the passages read, with a vertical line at the share expected; on the right only squares, the passages read in yellow and those cited in blue (one square stands for several when a book has more than 50). Always drawn; under 10 inquiries (user, 2026-12-28) or 50 passages the page concludes nothing in words, since a few inquiries tell what was asked, not what the agent does.
- Names and order of the sections (user, 2026-12-29): Coût et durée des réponses, Volume d’usage, Représentation des ouvrages, Outils appelés, Arbres de questions, Complétion. Each is a sheet of its own.
- The reader chooses the period of every figure (user, 2026-12-28), kept in the address of the page.
- Time of a tool: median, and P95 (nearest rank) from 20 timed calls, asked by the user on 2026-12-28; under 20 it would only be the slowest call.
- What was not recorded (citations and verdicts of the first traces, cost of a stopped agent) is counted apart, never as zero.
- A message keeps the id of the last inquiry of its thread: it tells an inquiry only while that one has no answer.

- Comments of Claude by a button (user, 2026-12-28), one call for all sections, not one at each visit: it costs the reader and sends the figures to Anthropic. Only the figures are sent. The figures and sentences computed by the page stay, so that it works without Claude. No new table: a file beside the sessions of the chat.

## Consequences

- One real trial of the comment (Opus 5.6, low effort, 3 inquiries): 0.05 $, 10 s, prudent, no wrong number seen. It took two replays for messages left without an answer; replays now count as answers, not tried again. Quality with many figures not tried.
- The first reading, on all 27 traces, showed Le rire left aside (1 cited passage of 147); it rested mostly on trials, and says nothing of the use.
- A message written again now keeps its first date (src/api/persistence.py): a thread found interrupted used to be dated anew.
- The archive of the texts holds the built page: readers get this one only from a new archive.
