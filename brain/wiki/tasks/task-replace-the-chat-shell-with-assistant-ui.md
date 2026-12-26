---
id: task-replace-the-chat-shell-with-assistant-ui
type: task
title: Replace the chat shell with assistant-ui
summary: Threads, composer and streaming on assistant-ui, fed by FastAPI over Assistant Transport; one component
  per retrieval tool.
status: doing
priority: p2
created: &id001 2026-12-08
updated: 2026-12-25
entities:
- brick-frontend
- brick-http-api
- stack-assistant-ui
- stack-assistant-stream
- ms-phase8-interface
milestone:
- ms-phase8-interface
depends_on:
- task-check-assistant-ui-with-the-current-frontend-stack
---

See dec-assistant-ui-chat-shell; FastAPI drives the harness and translates its events (q-agent-loop-location).

Behaviour of the thread: dec-one-thread-where-the-agent-sorts-each-message. The present search screen without an agent stays, as "Chercher des passages".

## Plan of the branch feat/assistant-ui-chat (step 1 done on 2026-12-25)

1. Streaming trial without a paid session: FastAPI replays a recorded or fictitious run with assistant-stream, and assistant-ui shows it. The calls of C09 (t-20261224-e67b047b) came in bursts at about 2, 4, 21, 36 to 41 and 100 s, the whole session at 184 s: a base for a replay. Try here too: stopping, leaving the page and coming back, a remark sent during the inquiry.
2. Pin the versions, show the result to the user, then make dec-assistant-ui-chat-shell active or drop it.
3. The thread: first message, inquiry in progress, finished inquiry with the components of frontend/src/inquiry/ (tree and passage in the side panel; the flow of a term is about 1,190 px wide and opens over the page, not in the thread).
4. The harness behind it (dec-two-generation-backends). A real session costs (1.36 $ for C09): only with the user's agreement.
5. Follow-ups on an inquiry (task-discuss-an-answer-with-the-agent): show the text of the skill and the field of the trace to the user before changing them.

## Plan of the rest of step 3 (agreed with the user, built on 2026-12-25)

On the replay only, no paid session. The form of the reflection does not change, but for its references.

Storage:
- one new table in data/app.db, `chat_messages`, one row per message: conversation, rank, id, role, status, parts (JSON), `trace_id`, date;
- a thread is a row of the present `conversations` table, whose schema does not change; deleting a thread deletes its messages, never the trace;
- `trace_id` sits on the message, not on the thread: a new version of an inquiry will have its own;
- saved on sending, at each event of the agent, at most once a second while the answer is written, and at the end;
- restart of the API during an inquiry: it stops and does not start again by itself (a real one would cost). The thread keeps what was saved, with "Enquête interrompue par un redémarrage du serveur"; a new message starts it again from the beginning.

Existing conversations: none deleted, migrated or changed. On 2026-12-25 the base holds one ("Quel est l'âge du capitaine ?", no passage); the backup of 2026-12-24 is not touched. A conversation without a chat message is an earlier search: it opens in "Chercher des passages" and is listed under "Recherches", apart from "Conversations".

Steps:
1. Base and API: table, saving, state after a restart; `/chat-trial` becomes `/chat`; `GET /conversations` tells the kind of each row. Tests on a temporary base.
2. Pages: `/new` and `/c/:id` become the thread, the present screen moves to `/recherche`, the old address of a search leads there; `/essai-chat` goes, `?vitesse=` stays.
3. Clickable references once the inquiry is finished: the side panel shows the path of the passage, then the question tree. The panel of InquiryPage.tsx is taken out to serve both pages; the flow of a term opens over the page. Form of a reference: rule-form-of-a-passage-reference.
4. Narrow screens (390 and 768 px): sidebar as a drawer, panel over the full screen, flow of a term scrolled sideways; on the thread, /enquetes and the search.
5. Checks in Chrome, with a stop of the API in the middle of an inquiry; then brain/ and docs/; shown to the user before any commit.

Found while planning:
- short ids are ambiguous: on C09, 6 of the 22 references in the notes of the moves match two works (s5_p22, s5_p8, s3_p14, s6_p26). The passages in `rests_on` settle 3; the other 3, in `sets_aside` notes, stay plain text rather than guessed;
- the text of a passage comes from Qdrant, which did not answer on 2026-12-25: the user agreed to Docker and its container being started;
- to leave the user's servers alone (8000, 5173), test on 8001 and 5174 (`CORS_ORIGINS`, `VITE_API_BASE`) and on a copy of the base (`BERGSON_DB_PATH`);
- until step 4 the main page only replays C09; without a session to replay it says so and points to "Chercher des passages". Recommended: no merge into main before step 4.

## Result of the rest of step 3 (2026-12-25, on the replay)

Built as planned; to be judged by the user. Left in this task: steps 4 and 5 of the branch. Seen in Chrome:
- API killed (kill -9) in the middle of an inquiry: "La connexion a été coupée", then the inquiry shown as interrupted with what was saved; a new message starts it again;
- a normal stop of uvicorn waits for the end of the inquiry while a page follows it: `--timeout-graceful-shutdown 3` ends it in 3 s;
- on C09, the 3 ambiguous short ids left stay as written (s5_p8 twice, s3_p14);
- 390 and 768 px, measured in frames of that width: no page wider than the screen on the thread, /enquetes and the search.

Added, not in the plan: a button "Voir l’arbre des questions" under a finished answer. Not checked: a real phone, a real agent.

## Result of step 4 (2026-12-25, the user's Claude Code behind the chat)

Built: src/api/agent.py, runs.py, guard.py; use in docs/components/architecture.md. Left in this task: step 5. Agreed with the user: the
agent decides from its memory and the message what to do next; after a stop or a failure, a yes/no choice to take the inquiry up.

Seen in Chrome with real sessions (Opus 5.6, medium effort; three processes, about 2.07 $ in all):
- C09 whole: 282 s, 1.72 $ (t-20261225-fa40d2ae). Provisional conclusions came 12 to 16 s before the server accepted them in the
  first group, 3 to 7 s in the second;
- the server refused the first answer (a quotation not word for word): the provisional text disappeared, a corrected one was accepted
  35 s later. The page does not say why the text disappears;
- a follow-up answered from memory, without a new inquiry: 4 s, 0.07 $;
- a remark sent during a search was read 4 s later and opened two questions of its own (t-20261225-09d3796b, left unfinished);
- API killed (kill -9): the agent was gone in 2.4 s, the thread proposed to take the inquiry up; "Non" tried. About 0.29 $ spent, not
  shown on the page: Claude Code gives no cost when it is killed.

Established on Claude Code 2.1.358 with a fake model, no paid session:
- without a guard, `claude -p` goes on to the end of the inquiry when the process that started it is killed;
- a remark sent while the agent writes its last text opens a new turn after it;
- `--resume` works after an interruption and after a kill; the budget cap counts for each process.

Not tried with a real model: "Oui" after a stop or a failure, an inquiry finished after a remark, budget or time reached.

## Result of the streaming trial (2026-12-25, no paid session)

`src/api/chat_trial.py` replayed a recorded trace (since the reflection below, a recorded session: `BERGSON_REPLAY_SESSION`), `frontend/src/routes/ChatTrial.tsx` shows it at `/essai-chat`. No text of the corpus in the repo: the trace is read from data/traces.

Protocol: Assistant Transport (the server owns the thread and streams its state), not Data Stream, which has no resume (documentation of 0.16). Seen in Chrome, trace t-20261224-e67b047b at its own pace:
- steps shown as they come, bursts at 2, 4, 21, 36 to 41 and 99 to 102 s; the pace of the answer is made up;
- stopping ends the run on the server and keeps what was done;
- leaving the page (inside the app, or reload) and coming back: the run went on, the page catches up and follows;
- a remark enters the thread at once, the run goes on under it;
- connection cut: message and a button that takes the run up again (not in the plan, added).

What the library does not do, written by hand:
- a message sent during a run waits for its end, and Enter does nothing: remarks have a route of their own;
- its stop only closes the stream: `onCancel` calls a stop route;
- nothing resumes by itself: the page asks the server, then calls `resumeRun`.

Fragile or not shown:
- that a real agent reads a remark on the way, or stops at once: the replay only proves the transport. To try with the harness (step 4);
- streams are in memory, one process; the threads are in the database since step 3;
- `useAssistantTransportRuntime` is marked alpha, and the message converter `unstable_`; both sit in one file;
- the documentation announces a change of the default wire format: the protocol is named explicitly;
- 58 s without an event in C09: a keepalive goes out every 15 s, not tried behind a proxy;
- the page of the chat weighs 176 kB compressed, loaded apart (the rest of the app: 154 kB);

## The user on the trial (2026-12-25)

- Accepted: the wait and its silences, a remark on the way, the stop, the run that goes on during navigation.
- Asked: the detail of the searches is very useful, but must sit inside the flow of the agent's reflection, not in a list apart.

What the recorded C09 session holds for it: its thinking blocks are empty (their text was not kept), and it says one sentence before the answer. The reflection is in the `write_trace` calls: hypotheses and questions (1, 22, 35 s), then astonishments, verdicts and answers (22, 99, 143, 148 s), in batches after the readings. `looking_for` was filled in one call. The stored trace does not time questions nor moves; the session does.

Form agreed on 2026-12-25, built on the replay of C09, to be judged by the user before the rest of step 3: one narrative. First the type of question identified, as a step, like a tool call, not in the body of the answer. Then, for each question: the question, the hypothesis, its searches on one line each (detail on click), what is found, the verdict. In time the dissect skill is to be adjusted (a reason for each search, at least): its text is shown to the user first.

How it is built: `src/api/reflection.py` reads the stream of `claude -p` (stream-json), here the recorded C09 v7 session, and writes the state of the thread; `frontend/src/components/Reflection.tsx` shows it. The same reader is meant for a live session, not tried. A `write_trace` is shown once the server accepted it. After a remark, a question met again is taken up under it. No text of a passage is sent, only its reference.

Structure asked by the user on 2026-12-25: what depends on a question is set back under it. Sub-questions stand inside their question; the conclusion of a question, and the findings written once its sub-questions were at work, come after them. The moves are in the margin (Je m'attends à, Je cherche, Je trouve, Je conclus), the verdict facing the question.

Asked next, the same day: the reflection is folded from the start, with a line telling how far it has got and what the agent is at; each kind of tool has its ground (search pine, reading saffron, words vermilion, in two shades); a question without its conclusion shows "Conclusion à venir" while the inquiry goes on.

Earlier conclusions (the user chose the first way on 2026-12-25, to be built at step 4; it needs a paid session, asked for beforehand). Measured on C09 v7: the last reading ends at 58 s, the next write_trace comes at 100 s with 5 answers; the following one takes from 109 to 144 s and carries 5 more. The wait is the writing of one long call (about 9,000 characters), not the searches. Two ways, not tried: read the call while it is written (`claude -p --include-partial-messages`), showing it as provisional until the server accepts it, no change of the skill; or have the skill write per question rather than per level (its step 6), at the price of more turns, to be measured, and its text shown to the user first.

Seen on C09: findings come in batches and complete blocks already scrolled past; the whole reflection is several screens long before the answer; the notes hold short ids of passages (s5_p22), not clickable yet; the state proxy of assistant-stream refuses to be held or iterated over across a change.

Material, untracked, never to be committed (real passages): data/harness/chat-mockup (`python3 -m http.server 8766 --bind 127.0.0.1` in its dist folder, screens ?ecran=1 to 4; main.tsx and mock.css are its source) and data/harness/assistant-ui-trial (static thread, assistant-ui 0.16.0, useExternalStoreRuntime).

Seen on the mock-up:
- it predates the versions of a trace (decided on 2026-12-25): it shows a correction under the first answer, no longer wanted;
- the question tree is crushed in the narrow side panel: let the status go under the title (rules `.panel.is-beside .inq-*` in mock.css); not in the app yet;
- an inquiry in progress must list each child under its parent, not in the order of ids;
- narrow screens were never checked, neither here nor on /enquetes.

The assistant-ui and frontend-design skills installed by the user in .claude/skills, with .agents/ and skills-lock.json, are left untracked on purpose.

## The user on real conversations (2026-12-26)

Very satisfied, far above their expectations: steps 3 and 4 are accepted. Their remarks each have a task (src-user-direction-after-trying-the-chat).
